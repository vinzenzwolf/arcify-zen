// Aussehen der Tab-Übersicht: feste Kartenmaße und graue Flächen statt leerer Bilder.
// Der Rest steht in overview.css.
import { watchWindows } from "chrome://arcify/content/windows.sys.mjs";

const SHEET = "chrome://arcify/content/overview.css";
const BLANK = "arcify-blank";
const DEFAULT_ICON = "chrome://global/skin/icons/defaultFavicon.svg";
const PER_ROW = 5;
// Zen rechnet daraus Fensterbreite (x 1,25 je Spalte) und -höhe.
const CARD = { canvasWidth: 200, canvasHeight: 145 };
const RETRY_MS = 5000;

const originals = new Map();

// Einfarbige Bilder entstehen, wenn Zen eine Seite zu früh aufnimmt.
function isPlain(win, image) {
  const canvas = win.document.createElementNS(
    "http://www.w3.org/1999/xhtml",
    "canvas"
  );
  canvas.width = 32;
  canvas.height = 20;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(image, 0, 0, 32, 20);
  const { data } = ctx.getImageData(0, 0, 32, 20);
  for (let i = 4; i < data.length; i++) {
    if (Math.abs(data[i] - data[i % 4]) > 4) {
      return false;
    }
  }
  return true;
}

function addWindow(win) {
  const { ctrlTab, tabPreviews } = win;
  const { updatePreview, open, previewsPerRow } = ctrlTab;
  const observed = new WeakSet();
  const retried = new WeakMap();

  const check = preview => {
    const image = preview._canvas.firstElementChild;
    const tab = preview._tab;
    if (!tab) {
      return;
    }
    let blank = true;
    try {
      blank =
        !image ||
        image.classList.contains("ctrlTab-placeholder") ||
        isPlain(win, image);
    } catch (error) {
      console.error(error);
    }
    preview.toggleAttribute(BLANK, blank);

    const loaded =
      tab.linkedBrowser.browsingContext && !tab.hasAttribute("pending");
    if (
      blank &&
      loaded &&
      image &&
      !image.classList.contains("ctrlTab-placeholder") &&
      Date.now() - (retried.get(tab) ?? 0) > RETRY_MS
    ) {
      retried.set(tab, Date.now());
      tab.__thumbnail = null;
      tabPreviews.capture(tab, false).then(fresh => {
        if (fresh && preview._tab == tab) {
          preview._canvas.replaceChildren(fresh);
        }
      }, console.error);
    }
  };

  ctrlTab.updatePreview = function (preview, tab) {
    updatePreview.call(this, preview, tab);
    if (!preview._canvas || !tab) {
      return;
    }
    preview._favicon.setAttribute("src", tab.image || DEFAULT_ICON);
    if (!observed.has(preview)) {
      observed.add(preview);
      new win.MutationObserver(() => check(preview)).observe(preview._canvas, {
        childList: true,
      });
    }
    check(preview);
  };
  ctrlTab.open = function () {
    // Der aktuelle Tab hat sich seit der letzten Aufnahme meist verändert.
    win.gBrowser.selectedTab.__thumbnail = null;
    return open.call(this);
  };
  ctrlTab.previewsPerRow = PER_ROW;
  for (const [name, value] of Object.entries(CARD)) {
    delete ctrlTab[name];
    Object.defineProperty(ctrlTab, name, {
      configurable: true,
      get: () => value,
      set() {},
    });
  }
  // Agent-Ebene, damit das Aussehen auch neben Mods gleich bleibt.
  win.windowUtils.loadSheetUsingURIString(SHEET, win.windowUtils.AGENT_SHEET);
  originals.set(win, { updatePreview, open, previewsPerRow });
}

function removeWindow(win) {
  Object.keys(CARD).forEach(name => delete win.ctrlTab[name]);
  Object.assign(win.ctrlTab, originals.get(win));
  originals.delete(win);
  win.windowUtils.removeSheetUsingURIString(SHEET, win.windowUtils.AGENT_SHEET);
}

let unwatch = null;

export const overview = {
  start(onProblem) {
    unwatch = watchWindows(win => {
      if (
        typeof win.ctrlTab?.updatePreview != "function" ||
        typeof win.tabPreviews?.capture != "function"
      ) {
        onProblem(new Error("ctrlTab.updatePreview fehlt"));
        return;
      }
      addWindow(win);
    }, win => originals.has(win) && removeWindow(win));
  },
  stop() {
    unwatch?.();
    unwatch = null;
  },
};
