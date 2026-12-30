// Option+Tab: Zens Vorschau-Übersicht der Tabs nach letzter Nutzung.
// Q schliesst darin den ausgewählten Tab.
// Ctrl+Tab: nächster Workspace. Mit Shift jeweils rückwärts.
import { setDefault, restoreDefault } from "chrome://arcify/content/prefs.sys.mjs";
import { watchWindows } from "chrome://arcify/content/windows.sys.mjs";

const DEFAULTS = {
  "browser.ctrlTab.sortByRecentlyUsed": true,
  "zen.ctrlTab.show-pending-tabs": true, // welche davon offen sind, sagt isOpen
  "browser.ctrlTab.maxPreviews": 49, // mehr lässt Zen nicht zu
};

// Offen heißt wie in Zens Seitenleiste: jeder normale Tab, auch wenn er noch
// nicht geladen ist, aber angepinnte nur, wenn sie benutzt werden.
function isOpen(tab) {
  if (!tab.pinned || !tab.hasAttribute("pending")) {
    return true;
  }
  // Von Zen bei knappem Speicher entladen, nicht von Hand geschlossen.
  return !!tab._lastUnloaded;
}

const tabLists = new WeakMap();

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
  // Bei nur einem anderen offenen Tab öffnet auch Zen keine Übersicht.
  const others = ctrlTab.tabList.filter(tab => !tab.selected);
  if (others.length == 1) {
    gBrowser.selectedTab = others[0];
  } else if (others.length > 1) {
    ctrlTab.open();
    if (backwards) {
      ctrlTab._selectedIndex = ctrlTab.tabPreviewCount - 1;
    }
  }
}

const closing = new WeakSet();

async function closeSelected(event) {
  const win = event.currentTarget;
  const { ctrlTab, gBrowser } = win;
  const index = ctrlTab.previews.indexOf(ctrlTab.selected);
  const tab = ctrlTab.previews[index]?._tab;
  if (!tab || closing.has(tab)) {
    return;
  }
  closing.add(tab);
  try {
    const browser = tab.linkedBrowser;
    // Nicht geladene Tabs haben keine Seite, die antworten könnte.
    const loaded = !tab.hasAttribute("pending");
    if (loaded && browser.isRemoteBrowser && browser.hasBeforeUnload) {
      const { permitUnload } = await browser.asyncPermitUnload("dontUnload");
      if (!permitUnload) {
        // Ungespeicherte Eingaben: Seite zeigen, dort fragt Zen nach.
        ctrlTab.close();
        gBrowser.selectedTab = tab;
      }
    }
    if (tab.pinned) {
      // Wie Cmd+W: Angepinnte Tabs schlafen legen statt löschen.
      if (loaded) {
        await win.gZenPinnedTabManager.onCloseTabShortcut(event, tab);
      }
      if (!tab.selected) {
        ctrlTab.detachTab(tab);
      }
    } else {
      gBrowser.removeTab(tab);
    }
    // Zen wechselt eventuell den Tab, das nähme der Übersicht den Fokus.
    await new Promise(resolve => win.setTimeout(resolve, 0));
    if (ctrlTab.panel.state == "open") {
      ctrlTab.updatePreviews();
      const last = ctrlTab.tabPreviewCount - 1;
      ctrlTab.previews[Math.min(index, last)]?.focus();
    }
  } finally {
    closing.delete(tab);
  }
}

function onKeyDown(event) {
  if (
    event.keyCode == event.DOM_VK_Q &&
    event.altKey &&
    !event.metaKey &&
    !event.ctrlKey &&
    event.currentTarget.ctrlTab.panel.state == "open"
  ) {
    consume(event);
    if (!event.repeat) {
      closeSelected(event).catch(console.error);
    }
    return;
  }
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
  const tabList = Object.getOwnPropertyDescriptor(win.ctrlTab, "tabList");
  if (!tabList?.get || !tabList.configurable) {
    throw new Error("ctrlTab.tabList fehlt");
  }
  tabLists.set(win, tabList);
  Object.defineProperty(win.ctrlTab, "tabList", {
    ...tabList,
    get() {
      return tabList.get.call(this).filter(isOpen);
    },
  });
  // Vor der Webseite, sonst käme die Taste dort zuerst an.
  win.addEventListener("keydown", onKeyDown, true);
  win.addEventListener("keyup", onKeyUp, true);
}

function removeWindow(win) {
  if (!tabLists.has(win)) {
    return;
  }
  Object.defineProperty(win.ctrlTab, "tabList", tabLists.get(win));
  tabLists.delete(win);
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
