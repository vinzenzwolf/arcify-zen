// Ctrl+T bei leerer Eingabe: offene Tabs des Workspace nach letzter Nutzung,
// danach kürzlich geschlossene.
import {
  UrlbarProvider,
  UrlbarUtils,
} from "moz-src:///browser/components/urlbar/UrlbarUtils.sys.mjs";
import { UrlbarShared } from "chrome://browser/content/urlbar/UrlbarShared.mjs";
import { UrlbarResult } from "chrome://browser/content/urlbar/UrlbarResult.mjs";
import { ProvidersManager } from "moz-src:///browser/components/urlbar/UrlbarProvidersManager.sys.mjs";
import { SessionStore } from "moz-src:///browser/components/sessionstore/SessionStore.sys.mjs";
import { BrowserWindowTracker } from "resource:///modules/BrowserWindowTracker.sys.mjs";

const NAME = "ArcifyRecentTabs";
const MIN_CLOSED = 3;

const isWeb = url => /^https?:/.test(url);

export function collect(win, max) {
  const { gBrowser, gZenWorkspaces } = win;
  const space = gZenWorkspaces.activeWorkspace;
  const seen = new Set();
  const isNew = (url, ctx) => {
    const key = `${ctx} ${url}`;
    return !seen.has(key) && seen.add(key);
  };

  const open = [...gBrowser.tabs]
    .filter(
      tab =>
        !tab.selected &&
        !tab.closing &&
        !tab.hasAttribute("zen-empty-tab") &&
        (tab.hasAttribute("zen-essential") ||
          tab.getAttribute("zen-workspace-id") == space)
    )
    .sort((a, b) => b.lastAccessed - a.lastAccessed)
    .map(tab => ({
      open: true,
      url: tab.linkedBrowser.currentURI.spec,
      title: tab.label,
      userContextId: tab.userContextId || 0,
    }))
    .filter(t => isWeb(t.url) && isNew(t.url, t.userContextId));

  const closed = SessionStore.getClosedTabDataForWindow(win)
    .filter(({ state }) => !state.zenWorkspace || state.zenWorkspace == space)
    .sort((a, b) => b.closedAt - a.closedAt)
    .map(({ state, title }) => {
      const entry = state.entries[(state.index || state.entries.length) - 1];
      return {
        open: false,
        url: entry?.url ?? "",
        title: title || entry?.title || "",
        userContextId: state.userContextId || 0,
      };
    })
    .filter(t => isWeb(t.url) && isNew(t.url, t.userContextId));

  const closedCount = Math.min(
    closed.length,
    Math.max(MIN_CLOSED, max - open.length)
  );
  return [
    ...open.slice(0, max - closedCount),
    ...closed.slice(0, closedCount),
  ];
}

function toResult(tab) {
  const payload = {
    url: tab.url,
    title: tab.title,
    icon: UrlbarShared.getIconForUrl(tab.url),
  };
  if (!tab.open) {
    return new UrlbarResult({
      type: UrlbarShared.RESULT_TYPE.URL,
      source: UrlbarShared.RESULT_SOURCE.HISTORY,
      payload,
    });
  }
  payload.userContext = UrlbarUtils.getUserContextData(tab.userContextId);
  return new UrlbarResult({
    type: UrlbarShared.RESULT_TYPE.TAB_SWITCH,
    source: UrlbarShared.RESULT_SOURCE.TABS,
    payload,
  });
}

class RecentTabsProvider extends UrlbarProvider {
  #results = new WeakMap();

  get name() {
    return NAME;
  }

  get type() {
    return UrlbarShared.PROVIDER_TYPE.PROFILE;
  }

  // Die Liste entsteht schon hier: Schlägt das fehl oder ist sie leer, bleibt
  // der Anbieter inaktiv und Zen zeigt seine eigene Liste.
  async isActive(context) {
    if (
      context.isPrivate ||
      context.searchString ||
      context.restrictSource ||
      context.restrictInSearchMode()
    ) {
      return false;
    }
    try {
      const win = BrowserWindowTracker.getTopWindow();
      const results = collect(win, context.maxResults).map(toResult);
      this.#results.set(context, results);
      return !!results.length;
    } catch (error) {
      console.error("Arcify Zen: Ctrl+T-Liste", error);
      return false;
    }
  }

  // Vor Zens "häufig besucht" (Priorität 1).
  getPriority() {
    return 2;
  }

  async startQuery(context, addCallback) {
    for (const result of this.#results.get(context) ?? []) {
      addCallback(this, result);
    }
  }
}

let provider = null;

export const recent = {
  start() {
    provider = new RecentTabsProvider();
    ProvidersManager.getInstanceForSap("urlbar").registerProvider(provider);
  },
  stop() {
    if (provider) {
      ProvidersManager.getInstanceForSap("urlbar").unregisterProvider(provider);
      provider = null;
    }
  },
};
