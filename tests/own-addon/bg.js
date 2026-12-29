// Der Test liest das Ergebnis aus storage.local.
const out = { updated: [] };
const save = () => browser.storage.local.set({ out });
browser.tabs.onUpdated.addListener((id, c) => { if (c.url) { out.updated.push(c.url); save(); } });
browser.runtime.onMessage.addListener(async (_m, sender) => {
  out.senderTab = !!sender.tab;
  out.getOwn = await browser.tabs.get(sender.tab?.id ?? -1).then(t => t.url, e => "FEHLER " + e.message);
  save();
});
browser.runtime.onInstalled.addListener(async () => {
  await browser.tabs.create({ url: "page.html" });
  await browser.tabs.create({ url: "http://127.0.0.1:PORT/vomplugin" });
  setTimeout(async () => { out.query = (await browser.tabs.query({})).map(t => t.url); save(); }, 4000);
});
