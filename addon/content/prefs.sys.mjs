// Zens Standardwerte ändern, ohne eigene Einstellungen zu überschreiben.
// Ohne das Add-on gilt wieder Zens Standard.
const branch = Services.prefs.getDefaultBranch("");
const previous = new Map();

export function setDefault(name, value) {
  if (typeof value == "boolean") {
    previous.set(name, branch.getBoolPref(name));
    branch.setBoolPref(name, value);
  } else {
    previous.set(name, branch.getIntPref(name));
    branch.setIntPref(name, value);
  }
}

export function restoreDefault(name) {
  const value = previous.get(name);
  if (typeof value == "boolean") {
    branch.setBoolPref(name, value);
  } else if (typeof value == "number") {
    branch.setIntPref(name, value);
  }
  previous.delete(name);
}
