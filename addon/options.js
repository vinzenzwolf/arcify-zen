"use strict";

const LABELS = {
  isolation: "Plugin-Trennung",
  keys: "Option+Tab und Ctrl+Tab",
  overview: "Aussehen der Tab-Übersicht",
  bar: "Plugin-Leiste",
  recent: "Ctrl+T-Liste",
};

function cell(tag, text, small) {
  const el = document.createElement(tag);
  el.textContent = text;
  if (small) {
    const note = document.createElement("small");
    note.textContent = small;
    el.append(note);
  }
  return el;
}

async function render() {
  const { status, containers, addons } = await browser.arcifyZen.getState();

  const broken = Object.keys(LABELS).filter(k => status[k] != "ok");
  const warning = document.getElementById("warning");
  warning.hidden = !broken.length;
  warning.textContent = `Ausgefallen, vermutlich nach einem Zen-Update: ${broken
    .map(k => LABELS[k])
    .join(", ")}`;

  const head = document.createElement("tr");
  head.append(
    cell("th", "Plugin"),
    ...containers.map(c =>
      c.spaces.length
        ? cell("th", c.spaces.join(", "), c.name)
        : cell("th", c.name)
    )
  );
  document.querySelector("thead").replaceChildren(head);

  document.querySelector("tbody").replaceChildren(
    ...addons.map(addon => {
      const row = document.createElement("tr");
      row.append(cell("th", addon.name, addon.active ? "" : "deaktiviert"));
      for (const c of containers) {
        const box = document.createElement("input");
        box.type = "checkbox";
        box.checked = !addon.restricted.includes(c.id);
        box.setAttribute(
          "aria-label",
          `${addon.name} in ${c.spaces.join(", ") || c.name}`
        );
        box.addEventListener("change", async () => {
          box.disabled = true;
          try {
            await browser.arcifyZen.setAllowed(addon.id, c.id, box.checked);
          } finally {
            await render();
          }
        });
        const td = document.createElement("td");
        td.append(box);
        row.append(td);
      }
      return row;
    })
  );
}

render();
