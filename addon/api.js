"use strict";

/* global ExtensionAPI, Services, ChromeUtils, Cc, Ci */

// Einstiegspunkt im Browserprozess. Macht addon/content als
// chrome://arcify/content/ erreichbar und startet die Funktionen.
this.arcifyZen = class extends ExtensionAPI {
  onStartup() {
    const { rootURI } = this.extension;
    this.chromeHandle = Cc["@mozilla.org/addons/addon-manager-startup;1"]
      .getService(Ci.amIAddonManagerStartup)
      .registerChrome(Services.io.newURI("manifest.json", null, rootURI), [
        ["content", "arcify", "content/"],
      ]);
    this.main = ChromeUtils.importESModule(
      "chrome://arcify/content/main.sys.mjs"
    );
    this.main.start();
  }

  onShutdown(isAppShutdown) {
    if (isAppShutdown) {
      return;
    }
    this.main?.stop();
    this.chromeHandle?.destruct();
  }

  getAPI() {
    const { getState, setAllowed } = ChromeUtils.importESModule(
      "chrome://arcify/content/settings.sys.mjs"
    );
    return { arcifyZen: { getState, setAllowed } };
  }
};
