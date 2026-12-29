// Plugin-Leiste: Zens Kachelreihe unter der URL dauerhaft zeigen und je
// Workspace nur die erlaubten Plugins einblenden.
import { CustomizableUI } from "moz-src:///browser/components/customizableui/CustomizableUI.sys.mjs";
import { getRestricted } from "chrome://arcify/content/isolation.sys.mjs";
import {
  setDefault,
  restoreDefault,
} from "chrome://arcify/content/prefs.sys.mjs";
import { watchWindows } from "chrome://arcify/content/windows.sys.mjs";

const THRESHOLD = "zen.view.overflow-webext-toolbar-threshold";
const PLACED = "arcify.bar.placed";
const ESSENTIALS_DONE = "arcify.essentials.converted";
const SHEET = "chrome://arcify/content/bar.css";
const HIDDEN = "arcify-hidden";

// Fenster -> Listener für den Workspace-Wechsel
const windows = new Map();

// Jedes Plugin wird einmal in die Leiste gelegt. Wer es danach von Hand
// entfernt, behält seine Wahl.
function place(widgetId) {
  if (!widgetId.endsWith("-browser-action")) {
    return;
  }
  const placed = Services.prefs.getStringPref(PLACED, "").split("\n");
  if (placed.includes(widgetId)) {
    return;
  }
  if (
    CustomizableUI.getPlacementOfWidget(widgetId)?.area ==
    CustomizableUI.AREA_ADDONS
  ) {
    CustomizableUI.addWidgetToArea(widgetId, CustomizableUI.AREA_NAVBAR);
  }
  Services.prefs.setStringPref(
    PLACED,
    [...placed, widgetId].filter(Boolean).join("\n")
  );
}

// Zen legt neu installierte Plugins neben die Fensterknöpfe statt in die
// Kachelreihe.
function tidy(win) {
  const { document, gZenVerticalTabsManager } = win;
  const list = document.getElementById("zen-overflow-extensions-list");
  if (
    !list ||
    !gZenVerticalTabsManager?._hasSetSingleToolbar ||
    document.documentElement.hasAttribute("customizing")
  ) {
    return;
  }
  for (const id of CustomizableUI.getWidgetIdsInArea(
    CustomizableUI.AREA_NAVBAR
  )) {
    const node = id.endsWith("-browser-action")
      ? document.getElementById(id)
      : null;
    if (node && node.parentElement != list) {
      list.append(node);
    }
  }
}

function update(win) {
  tidy(win);
  const spaces = win.gZenWorkspaces;
  if (!spaces?.workspaceEnabled) {
    return;
  }
  const container =
    spaces.getActiveWorkspaceFromCache()?.containerTabId || 0;
  for (const node of win.document.querySelectorAll("[data-extensionid]")) {
    node.toggleAttribute(
      HIDDEN,
      getRestricted(node.getAttribute("data-extensionid")).includes(container)
    );
  }
}

export function updateAll() {
  [...windows.keys()].forEach(update);
}

async function convertEssentials(win) {
  if (Services.prefs.getBoolPref(ESSENTIALS_DONE, false)) {
    return;
  }
  Services.prefs.setBoolPref(ESSENTIALS_DONE, true);
  await win.gZenWorkspaces.promiseInitialized;
  for (const tab of [...win.gBrowser.tabs]) {
    if (tab.hasAttribute("zen-essential")) {
      win.gZenPinnedTabManager.removeEssentials(tab, false);
    }
  }
}

function addWindow(win) {
  const onSwitch = () => update(win);
  windows.set(win, onSwitch);
  win.windowUtils.loadSheetUsingURIString(SHEET, win.windowUtils.AUTHOR_SHEET);
  win.gZenWorkspaces.addChangeListeners(onSwitch);
  win.addEventListener("unload", () => windows.delete(win), { once: true });
  update(win);
  if (win.toolbar.visible && !win.gZenWorkspaces.privateWindowOrDisabled) {
    convertEssentials(win).catch(console.error);
  }
}

function removeWindow(win) {
  win.gZenWorkspaces.removeChangeListeners(windows.get(win));
  windows.delete(win);
  win.windowUtils.removeSheetUsingURIString(
    SHEET,
    win.windowUtils.AUTHOR_SHEET
  );
  for (const node of win.document.querySelectorAll(`[${HIDDEN}]`)) {
    node.removeAttribute(HIDDEN);
  }
}

// Erst wenn Zen den Knopf fertig eingebaut hat.
const updateSoon = () => Services.tm.dispatchToMainThread(updateAll);

const listener = {
  onWidgetAfterCreation(widgetId) {
    place(widgetId);
    updateSoon();
  },
  onWidgetAdded: updateSoon,
};

let unwatch = null;

export const bar = {
  start() {
    setDefault(THRESHOLD, 0);
    CustomizableUI.addListener(listener);
    CustomizableUI.getWidgetIdsInArea(CustomizableUI.AREA_ADDONS).forEach(
      place
    );
    unwatch = watchWindows(addWindow, removeWindow);
  },
  stop() {
    restoreDefault(THRESHOLD);
    CustomizableUI.removeListener(listener);
    unwatch?.();
    unwatch = null;
  },
};
