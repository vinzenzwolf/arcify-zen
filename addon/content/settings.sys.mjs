// Daten für die Einstellungsseite.
import { AddonManager } from "resource://gre/modules/AddonManager.sys.mjs";
import { ContextualIdentityService } from "moz-src:///toolkit/components/contextualidentity/ContextualIdentityService.sys.mjs";
import {
  getRestricted,
  publicContainers,
  setAllowed as setRule,
} from "chrome://arcify/content/isolation.sys.mjs";
import { updateAll } from "chrome://arcify/content/bar.sys.mjs";
import { status } from "chrome://arcify/content/main.sys.mjs";

export async function getState() {
  const win = Services.wm.getMostRecentWindow("navigator:browser");
  const spaces = win?.gZenWorkspaces?.getWorkspaces() ?? [];
  const containers = publicContainers().map(id => ({
    id,
    name: id
      ? ContextualIdentityService.getUserContextLabel(id)
      : "Ohne Container",
    spaces: spaces
      .filter(s => (s.containerTabId || 0) == id)
      .map(s => s.name),
  }));
  const addons = (await AddonManager.getAddonsByTypes(["extension"]))
    .filter(a => !a.isSystem && !a.isBuiltin && !a.hidden)
    .filter(a => a.id != "arcify-zen@local")
    .map(a => ({
      id: a.id,
      name: a.name,
      active: a.isActive,
      restricted: getRestricted(a.id),
    }));
  return { status: { ...status }, containers, addons };
}

export async function setAllowed(id, container, allowed) {
  await setRule(id, container, allowed);
  updateAll();
}
