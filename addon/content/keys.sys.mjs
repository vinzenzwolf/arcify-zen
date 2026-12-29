// Option+Tab: Zens Vorschau-Übersicht der Tabs nach letzter Nutzung.
// Ctrl+Tab: nächster Workspace. Mit Shift jeweils rückwärts.
import { setDefault, restoreDefault } from "chrome://arcify/content/prefs.sys.mjs";
import { watchWindows } from "chrome://arcify/content/windows.sys.mjs";

const DEFAULTS = {
  "browser.ctrlTab.sortByRecentlyUsed": true,
  "zen.ctrlTab.show-pending-tabs": true, // auch schlafende Tabs
  "browser.ctrlTab.maxPreviews": 14,
};

function consume(event) {
  event.preventDefault();
  event.stopImmediatePropagation();
}

function stepTabs(win, backwards) {
  const { ctrlTab, gBrowser } = win;
  if (ctrlTab.isOpen) {
    ctrlTab.advanceFocus(!backwards);
    return;
  }
  // Für zwei Tabs öffnet auch Zen keine Übersicht.
  const tabs = gBrowser.visibleTabs;
  if (tabs.length == 2) {
    gBrowser.selectedTab = tabs.find(tab => !tab.selected);
  } else if (tabs.length > 2) {
    ctrlTab.open();
    if (backwards) {
      ctrlTab._selectedIndex = ctrlTab.tabPreviewCount - 1;
    }
  }
}

function onKeyDown(event) {
  if (event.key != "Tab" || event.metaKey) {
    return;
  }
  const win = event.currentTarget;
  if (event.altKey && !event.ctrlKey) {
    consume(event);
    stepTabs(win, event.shiftKey);
  } else if (
    event.ctrlKey &&
    !event.altKey &&
    !win.gZenWorkspaces.privateWindowOrDisabled
  ) {
    consume(event);
    // Gehaltene Taste würde durch alle Workspaces rasen.
    if (!event.repeat) {
      win.gZenWorkspaces
        .changeWorkspaceShortcut(event.shiftKey ? -1 : 1)
        .catch(console.error);
    }
  }
}

function onKeyUp(event) {
  const { ctrlTab } = event.currentTarget;
  if (event.key == "Alt" && ctrlTab.isOpen) {
    consume(event);
    ctrlTab.pick();
  }
}

function addWindow(win) {
  for (const fn of ["open", "pick", "advanceFocus"]) {
    if (typeof win.ctrlTab?.[fn] != "function") {
      throw new Error(`ctrlTab.${fn} fehlt`);
    }
  }
  if (typeof win.gZenWorkspaces.changeWorkspaceShortcut != "function") {
    throw new Error("changeWorkspaceShortcut fehlt");
  }
  // Vor der Webseite, sonst käme die Taste dort zuerst an.
  win.addEventListener("keydown", onKeyDown, true);
  win.addEventListener("keyup", onKeyUp, true);
}

function removeWindow(win) {
  win.removeEventListener("keydown", onKeyDown, true);
  win.removeEventListener("keyup", onKeyUp, true);
}

let unwatch = null;

export const keys = {
  start(onProblem) {
    for (const [name, value] of Object.entries(DEFAULTS)) {
      setDefault(name, value);
    }
    unwatch = watchWindows(win => {
      try {
        addWindow(win);
      } catch (error) {
        onProblem(error);
      }
    }, removeWindow);
  },
  stop() {
    unwatch?.();
    unwatch = null;
    Object.keys(DEFAULTS).forEach(restoreDefault);
  },
};
