// Ruft add(win) für jedes offene und künftige Browserfenster auf.
// Gibt eine Funktion zurück, die remove(win) für alle aufruft und aufhört.
const STARTED = "browser-delayed-startup-finished";

export function watchWindows(add, remove) {
  const windows = new Set();
  const onWindow = win => {
    if (windows.has(win) || !win.gZenWorkspaces) {
      return;
    }
    windows.add(win);
    win.addEventListener("unload", () => windows.delete(win), { once: true });
    add(win);
  };
  Services.obs.addObserver(onWindow, STARTED);
  for (const win of Services.wm.getEnumerator("navigator:browser")) {
    if (win.gBrowserInit?.delayedStartupFinished) {
      onWindow(win);
    }
  }
  return () => {
    Services.obs.removeObserver(onWindow, STARTED);
    windows.forEach(remove);
    windows.clear();
  };
}
