globalThis.seen = [];
// Der Test liest das Mitgeschnittene über den Titel des Knopfs.
const push = seen.push.bind(seen); seen.push = x => { push(x); browser.action.setTitle({ title: JSON.stringify(seen) }); };
browser.runtime.onMessage.addListener(m => { seen.push("msg " + m); });
browser.webNavigation.onCommitted.addListener(d => { seen.push("nav " + d.url); });
browser.webRequest.onBeforeRequest.addListener(d => { seen.push("req " + d.url); }, { urls: ["*://*/*"] });
browser.tabs.onUpdated.addListener((i, c, t) => { if (c.url) seen.push("tab " + c.url); });
browser.scripting.registerContentScripts([{ id: "dyn", js: ["dynamic.js"], matches: ["*://*/*"], allFrames: true, runAt: "document_start" }]).catch(() => {});
