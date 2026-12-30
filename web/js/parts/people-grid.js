/* people-grid: a part of the shared components. Load it after components.js, on the pages that use it.
 * Made by tools/parts.py from components.js in github.com/TheMightyTRex/design-system: change it there, not here. */
(() => {
  const S = window.SharedComponents;
  const { focusable, announcer, toast, copyText, sprite, escapeHtml, num, fold, andList, say, ownStatus, notice, setupMenus } = S.kit;

  /* People and permission grid (19 December 2026, DASH-855): people down the side, rights across the top, a check box in
     each cell, saved with one Save. A real table with a caption: each box is named "Can download: Sam"; the box in a
     column's heading ticks the whole column ("Can download: everyone") and the box in a row's heading the whole row
     ("Every right: Sam"), each mixed when some are ticked. A whole row or column is said politely. Under 40rem each
     person is a card. peopleGrid({ caption, rights: [{ key, label }], people: [{ id, name }], value: { id: [keys] },
     id }) builds it; peopleValue(box) gives { id: [keys] } back, and people-change fires with it. */
  let peopleCount = 0;
  function peopleGrid({ caption, rights = [], people = [], value = {}, id = "" }) {
    const gid = id || `people-${++peopleCount}`;
    const box = document.createElement("div");
    box.className = "people-grid";
    box.id = gid;
    box.dataset.peopleGrid = "";
    const table = box.appendChild(document.createElement("table"));
    table.className = "people-grid__table";
    table.createCaption().textContent = caption || "People and what they can do";
    const tick = (name, props = {}) => {
      const input = document.createElement("input");
      input.type = "checkbox";
      input.setAttribute("aria-label", name);
      Object.entries(props).forEach(([k, v]) => (input.dataset[k] = v));
      const wrap = document.createElement("label");
      wrap.className = "people-grid__tick";
      wrap.append(input);
      return wrap;
    };
    const headRow = table.createTHead().insertRow();
    const corner = document.createElement("th");
    corner.scope = "col";
    corner.textContent = "Person";
    headRow.append(corner);
    rights.forEach((r) => {
      const th = document.createElement("th");
      th.scope = "col";
      th.append(Object.assign(document.createElement("span"), { className: "people-grid__right", textContent: r.label }), tick(`${r.label}: everyone`, { column: r.key }));
      headRow.append(th);
    });
    const body = table.createTBody();
    people.forEach((p) => {
      const tr = body.insertRow();
      tr.dataset.person = p.id;
      const th = document.createElement("th");
      th.scope = "row";
      th.append(Object.assign(document.createElement("span"), { className: "people-grid__name", textContent: p.name }), tick(`Every right: ${p.name}`, { row: p.id }));
      tr.append(th);
      rights.forEach((r) => {
        const td = tr.insertCell();
        td.dataset.label = r.label;
        const t = tick(`${r.label}: ${p.name}`, { right: r.key });
        t.firstChild.checked = (value[p.id] || []).includes(r.key);
        td.append(t);
      });
    });
    return box;
  }
  function peopleValue(box) {
    const out = {};
    box.querySelectorAll("tbody tr[data-person]").forEach((tr) => {
      out[tr.dataset.person] = [...tr.querySelectorAll("input[data-right]:checked")].map((i) => i.dataset.right);
    });
    return out;
  }
  function setupPeopleGrids(root = document) {
    root.querySelectorAll(".people-grid[data-people-grid]").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const tell = ownStatus(box);
      const cells = (sel) => [...box.querySelectorAll(`tbody input[data-right]${sel}`)];
      const mark = (all, list) => {
        const on = list.filter((i) => i.checked).length;
        all.checked = list.length > 0 && on === list.length;
        all.indeterminate = on > 0 && on < list.length;
      };
      const sync = () => {
        box.querySelectorAll("thead input[data-column]").forEach((c) => mark(c, cells(`[data-right="${c.dataset.column}"]`)));
        box.querySelectorAll("tbody input[data-row]").forEach((r) => mark(r, [...r.closest("tr").querySelectorAll("input[data-right]")]));
      };
      box.addEventListener("change", (event) => {
        const t = event.target;
        const people = box.querySelectorAll("tbody tr").length;
        if (t.dataset.column) {
          cells(`[data-right="${t.dataset.column}"]`).forEach((i) => (i.checked = t.checked));
          const right = t.closest("th").querySelector(".people-grid__right").textContent;
          tell(`${right}: ${t.checked ? "ticked" : "cleared"} for all ${people} people`);
        } else if (t.dataset.row) {
          const tr = t.closest("tr");
          tr.querySelectorAll("input[data-right]").forEach((i) => (i.checked = t.checked));
          tell(`Every right ${t.checked ? "ticked" : "cleared"} for ${tr.querySelector(".people-grid__name").textContent}`);
        }
        sync();
        box.dispatchEvent(new CustomEvent("people-change", { detail: { value: peopleValue(box) } }));
      });
      sync();
    });
  }

  Object.assign(S, { peopleGrid, peopleValue, setupPeopleGrids });
  S.addSetup(setupPeopleGrids);
})();
