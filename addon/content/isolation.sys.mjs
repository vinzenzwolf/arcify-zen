// Plugins auf Container beschränken.
//
// Gecko sperrt mit extensions.userContextIsolation.* Tabs und Anfragen, aber
// nicht die Seitenskripte. Die Engine kann Skripte per
// originAttributesPatterns beschränken; dieses Modul setzt den Wert.
import { Extension, Management } from "resource://gre/modules/Extension.sys.mjs";
import { AddonManager } from "resource://gre/modules/AddonManager.sys.mjs";
import { ContextualIdentityService } from "moz-src:///toolkit/components/contextualidentity/ContextualIdentityService.sys.mjs";
import { watchWindows } from "chrome://arcify/content/windows.sys.mjs";

const ENABLED = "extensions.userContextIsolation.enabled";
const SEEDED = "arcify.rules.seeded";
const restrictedPref = id => `extensions.userContextIsolation.${id}.restricted`;

const APPLE_PASSWORDS = "password-manager-firefox-extension@apple.com";
const ONE_PASSWORD = "{d634138d-c276-4fc8-924b-40a0ea21d284}";

export function publicContainers() {
  return [
    0,
    ...ContextualIdentityService.getPublicIdentities().map(
      c => c.userContextId
    ),
  ];
}

export function getRestricted(id) {
  try {
    const list = JSON.parse(
      Services.prefs.getStringPref(restrictedPref(id), "[]")
    );
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

export async function setAllowed(id, container, allowed) {
  const restricted = new Set(getRestricted(id));
  if (allowed) {
    restricted.delete(container);
  } else {
    restricted.add(container);
  }
  Services.prefs.setStringPref(
    restrictedPref(id),
    JSON.stringify([...restricted])
  );
  await reload(id);
}

// Ein Neuladen des Plugins ersetzt seine Skripte in allen Prozessen.
async function reload(id) {
  const addon = await AddonManager.getAddonByID(id);
  if (addon?.isActive) {
    await addon.reload();
  }
}

// Erlaubnisliste für die Engine, oder null ohne Einschränkung.
function patternsFor(id) {
  const restricted = getRestricted(id);
  if (!restricted.length) {
    return null;
  }
  return publicContainers()
    .filter(c => !restricted.includes(c))
    .map(userContextId => ({ userContextId }));
}

// Startregeln, einmalig: Apple Passwörter nicht in "Work", 1Password nur dort.
function seedRules() {
  if (Services.prefs.getBoolPref(SEEDED, false)) {
    return;
  }
  const work = ContextualIdentityService.getPublicIdentities().find(
    c => c.name == "Work"
  );
  if (!work) {
    return;
  }
  const others = publicContainers().filter(c => c != work.userContextId);
  for (const [id, list] of [
    [APPLE_PASSWORDS, [work.userContextId]],
    [ONE_PASSWORD, others],
  ]) {
    if (!Services.prefs.prefHasUserValue(restrictedPref(id))) {
      Services.prefs.setStringPref(restrictedPref(id), JSON.stringify(list));
    }
  }
  Services.prefs.setBoolPref(SEEDED, true);
}

let original = null;

// Plugins, die vor Arcify Zen gestartet sind, haben ihre Skripte schon
// unbeschränkt verteilt.
function isStale(extension) {
  const scripts = extension.getSharedData("")?.contentScripts;
  return (
    !!patternsFor(extension.id) &&
    (!extension.userContextIsolation ||
      !!scripts?.some(s => !s.originAttributesPatterns))
  );
}

// Ein Plugin sieht seine eigenen Seiten immer, auch wenn ihr Container
// gesperrt ist. Sonst scheitert zum Beispiel die Einrichtung von 1Password.
const freshOwnTabs = new WeakMap();

function isOwnPage(extension, nativeTab) {
  const url = nativeTab.linkedBrowser?.currentURI?.spec ?? "";
  return (
    url.startsWith(extension.baseURL) ||
    // Gerade erst vom Plugin geöffnet, die Adresse steht noch aus.
    (url == "about:blank" && freshOwnTabs.get(nativeTab) == extension.id)
  );
}

let tabProto = null;
let originalTab = null;
let report = console.error;

function guardTabs(extension) {
  const manager = extension.tabManager;
  if (tabProto || !manager) {
    return;
  }
  for (const fn of ["wrapTab", "canAccessTab"]) {
    if (typeof manager[fn] != "function") {
      report(new Error(`TabManager.${fn} fehlt`));
      return;
    }
  }
  tabProto = Object.getPrototypeOf(manager);
  const { wrapTab, canAccessTab } = tabProto;
  originalTab = { wrapTab, canAccessTab };
  tabProto.canAccessTab = function (nativeTab) {
    return (
      canAccessTab.call(this, nativeTab) ||
      (this.extension.canAccessWindow(nativeTab.documentGlobal) &&
        isOwnPage(this.extension, nativeTab))
    );
  };
  // tabs.onUpdated prüft in Gecko den Container nicht und verrät so Adressen
  // gesperrter Tabs. Ohne Tab-Objekt verschickt Gecko das Ereignis nicht.
  tabProto.wrapTab = function (nativeTab) {
    return this.extension.canAccessContainer(nativeTab.userContextId) ||
      isOwnPage(this.extension, nativeTab)
      ? wrapTab.call(this, nativeTab)
      : null;
  };
}

// Zen öffnet Tabs von Plugins immer ohne Container. Ist das Plugin dort
// gesperrt, kommt der Tab stattdessen in einen erlaubten Container. Das gilt
// auch für eigene Seiten: Die Anmeldung von 1Password lädt im selben Tab die
// Webseite und wartet dort auf das Plugin.
function addTabInAllowedContainer(win, addTab, url, options = {}, ...rest) {
  const policy = options.triggeringPrincipal?.addonPolicy;
  const own = !!policy && String(url).startsWith(policy.getURL(""));
  if (
    policy &&
    options.userContextId === undefined &&
    !options.openWindowInfo &&
    getRestricted(policy.id).includes(0)
  ) {
    const allowed = patternsFor(policy.id).map(p => p.userContextId);
    const current =
      win.gZenWorkspaces.getActiveWorkspaceFromCache()?.containerTabId || 0;
    if (allowed.length) {
      options = {
        ...options,
        userContextId: allowed.includes(current) ? current : allowed[0],
      };
    }
  }
  const tab = addTab.call(win.gBrowser, url, options, ...rest);
  if (own && tab) {
    freshOwnTabs.set(tab, policy.id);
  }
  return tab;
}

function addWindow(win) {
  const { addTab } = win.gBrowser;
  win.gBrowser.addTab = (...args) =>
    addTabInAllowedContainer(win, addTab, ...args);
}

function removeWindow(win) {
  delete win.gBrowser.addTab;
}

let unwatch = null;

function onReady(_event, extension) {
  guardTabs(extension);
  if (extension.type == "extension" && isStale(extension)) {
    reload(extension.id).catch(console.error);
  }
}

function onContainerCreated() {
  // Neue Container gehören zur Erlaubnisliste bereits beschränkter Plugins.
  for (const { extension } of WebExtensionPolicy.getActiveExtensions()) {
    if (extension && patternsFor(extension.id)) {
      reload(extension.id).catch(console.error);
    }
  }
}

// Ohne Arcify Zen wäre die Trennung nur halb. Die Regeln selbst bleiben
// gespeichert, falls Arcify Zen wieder installiert wird.
const addonListener = {
  onUninstalling(addon) {
    if (addon.id == "arcify-zen@local") {
      Services.prefs.clearUserPref(ENABLED);
    }
  },
};

export const isolation = {
  name: "isolation",

  start(onProblem) {
    report = onProblem;
    const proto = Extension.prototype;
    for (const fn of ["serialize", "updateContentScripts", "getSharedData"]) {
      if (typeof proto[fn] != "function") {
        throw new Error(`Extension.${fn} fehlt`);
      }
    }
    original = {
      serialize: proto.serialize,
      updateContentScripts: proto.updateContentScripts,
    };
    // Im Manifest deklarierte Skripte.
    proto.serialize = function () {
      const data = original.serialize.call(this);
      const patterns = patternsFor(this.id);
      if (patterns && data.contentScripts) {
        data.contentScripts = data.contentScripts.map(script => ({
          ...script,
          originAttributesPatterns: patterns,
        }));
      }
      return data;
    };
    // Zur Laufzeit registrierte Skripte. Dieselben Objekte gehen danach per
    // Nachricht an die laufenden Prozesse.
    proto.updateContentScripts = function () {
      const patterns = patternsFor(this.id);
      if (patterns) {
        for (const options of this.registeredContentScripts.values()) {
          options.originAttributesPatterns = patterns;
        }
      }
      return original.updateContentScripts.call(this);
    };

    Services.prefs.setBoolPref(ENABLED, true);
    seedRules();

    unwatch = watchWindows(addWindow, removeWindow);
    AddonManager.addAddonListener(addonListener);
    Management.on("ready", onReady);
    Services.obs.addObserver(
      onContainerCreated,
      "contextual-identity-created"
    );
    for (const { extension } of WebExtensionPolicy.getActiveExtensions()) {
      if (extension?.state == "Startup: Complete") {
        onReady("ready", extension);
      }
    }
  },

  stop() {
    if (!original) {
      return;
    }
    Object.assign(Extension.prototype, original);
    original = null;
    if (tabProto) {
      Object.assign(tabProto, originalTab);
      tabProto = null;
    }
    unwatch?.();
    unwatch = null;
    AddonManager.removeAddonListener(addonListener);
    Management.off("ready", onReady);
    Services.obs.removeObserver(
      onContainerCreated,
      "contextual-identity-created"
    );
  },
};
