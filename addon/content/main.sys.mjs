// Jede Funktion wird einzeln geladen und gestartet. Ändert Zen etwas
// Internes, fällt nur die betroffene Funktion aus.
const FEATURES = ["isolation", "keys", "overview", "bar", "recent"];

export const status = {};
const running = [];

export function start() {
  for (const name of FEATURES) {
    let feature;
    const fail = error => {
      status[name] = String(error);
      console.error(`Arcify Zen: ${name} ist aus`, error);
      if (name == "isolation") {
        warn();
      }
    };
    try {
      feature = ChromeUtils.importESModule(
        `chrome://arcify/content/${name}.sys.mjs`
      )[name];
      status[name] = "ok";
      feature.start(fail);
      running.push(feature);
    } catch (error) {
      fail(error);
      try {
        feature?.stop();
      } catch {}
    }
  }
}

export function stop() {
  for (const feature of running.splice(0).reverse()) {
    try {
      feature.stop();
    } catch (error) {
      console.error(error);
    }
  }
}

// Die Trennung ist sicherheitsrelevant, ihr Ausfall darf nicht still bleiben.
function warn() {
  try {
    Cc["@mozilla.org/alerts-service;1"]
      .getService(Ci.nsIAlertsService)
      .showAlertNotification(
        "",
        "Arcify Zen: Plugin-Trennung ist aus",
        "Nach einem Zen-Update funktioniert die Trennung nicht mehr. " +
          "Passwort-Plugins können in allen Workspaces aktiv sein."
      );
  } catch (error) {
    console.error(error);
  }
}
