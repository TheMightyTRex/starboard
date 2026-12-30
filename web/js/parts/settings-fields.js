/* settings-fields: a part of the shared components. Load it after components.js and parts/error-summary.js, on the pages that use it.
 * Made by tools/parts.py from components.js in github.com/TheMightyTRex/design-system: change it there, not here. */
(() => {
  const S = window.SharedComponents;
  const { focusable, announcer, toast, copyText, sprite, escapeHtml, num, fold, andList, say, ownStatus, notice, setupMenus } = S.kit;
  const { showErrors, clearErrors, setFieldError } = S;

  /* Fields for settings pages (19 December 2026, DASH-855): the key and value list, the test connection field and the
     dependent field group. LIBRARY.md, Settings fields, has the rules. Each box is set up once and speaks through its
     own polite region (ownStatus), so it is heard inside a dialog too. */

  /* Key and value list: .pairs[data-pairs] holding a table (.pairs__table) whose header cells name the two columns,
     rows of two inputs (.pairs__key, .pairs__value) and an Add button ([data-pairs-add]). data-noun names one row
     ("mapping"); data-ordered adds Move up and Move down. Each input is named by its column and row ("Remote path, row
     2"); Remove is named by its key ("Remove /downloads"). Add puts a new row at the end and moves focus to its first
     field; Remove moves focus to the next row's first field, or to Add when it was the last. Each change is said
     politely and fires pairs-change with { pairs: [{ key, value }] }. pairsValue(box) gives the rows;
     pairsErrors(box) gives [{ field, message }] for showErrors: a row with a value and no key, and a key used twice. */
  function pairsValue(box) {
    return [...box.querySelectorAll("tbody tr.pairs__row")].map((tr) => ({ key: tr.querySelector(".pairs__key").value.trim(), value: tr.querySelector(".pairs__value").value }))
      .filter((p) => p.key || p.value);
  }
  function pairsErrors(box) {
    const heads = [...box.querySelectorAll("thead th")].map((th) => th.textContent.trim());
    const first = new Map();
    const errors = [];
    box.querySelectorAll("tbody tr.pairs__row").forEach((tr, i) => {
      const key = tr.querySelector(".pairs__key");
      const value = tr.querySelector(".pairs__value");
      const k = key.value.trim();
      if (!k && value.value.trim()) errors.push({ field: key.id, message: `Enter the ${heads[0].toLowerCase()} in row ${i + 1}` });
      else if (k && first.has(k)) errors.push({ field: key.id, message: `Row ${i + 1} has the same ${heads[0].toLowerCase()} as row ${first.get(k)}. Change one of them` });
      if (k && !first.has(k)) first.set(k, i + 1);
    });
    return errors;
  }
  let pairsCount = 0;
  function setupPairs(root = document) {
    root.querySelectorAll(".pairs[data-pairs]").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const id = box.id || `pairs-${++pairsCount}`;
      box.id = id;
      const body = box.querySelector("tbody");
      const add = box.querySelector("[data-pairs-add]");
      const empty = box.querySelector(".pairs__empty");
      const table = box.querySelector(".pairs__table");
      const heads = [...box.querySelectorAll("thead th")].map((th) => th.textContent.trim());
      const noun = box.dataset.noun || "row";
      const ordered = box.hasAttribute("data-ordered");
      const tell = ownStatus(box);
      let made = 0;
      const rows = () => [...body.querySelectorAll("tr.pairs__row")];
      const sendChange = () => box.dispatchEvent(new CustomEvent("pairs-change", { detail: { pairs: pairsValue(box) } }));
      const button = (icon, words, hiddenWords, action) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "btn btn--quiet";
        b.dataset.pairsAction = action;
        b.innerHTML = sprite(icon);
        b.append(words, Object.assign(document.createElement("span"), { className: "visually-hidden", textContent: hiddenWords }));
        return b;
      };
      const rowName = (tr, i) => tr.querySelector(".pairs__key").value.trim() || `row ${i + 1}`;
      // Names, ids and the buttons follow each row's place and key, so every name stays true after a move or a removal.
      const name = () => {
        const list = rows();
        list.forEach((tr, i) => {
          const key = tr.querySelector(".pairs__key");
          const value = tr.querySelector(".pairs__value");
          if (!key.id) key.id = `${id}-k${++made}`;
          if (!value.id) value.id = `${id}-v${made}`;
          key.setAttribute("aria-label", `${heads[0]}, row ${i + 1}`);
          value.setAttribute("aria-label", `${heads[1]}, row ${i + 1}`);
          let cell = tr.querySelector(".pairs__actions");
          if (!cell) {
            cell = tr.appendChild(document.createElement("td"));
            cell.className = "pairs__actions";
          }
          if (!cell.querySelector("[data-pairs-action=remove]")) {
            cell.replaceChildren(...[ordered && button("arrow-up", "", "", "up"), ordered && button("arrow-down", "", "", "down"), button("trash-2", "Remove", "", "remove")].filter(Boolean));
          }
          const who = rowName(tr, i);
          cell.querySelectorAll("[data-pairs-action]").forEach((b) => {
            const what = { up: "Move up", down: "Move down", remove: "Remove" }[b.dataset.pairsAction];
            b.querySelector(".visually-hidden").textContent = b.dataset.pairsAction === "remove" ? ` ${who}` : `${what} ${who}`;
            if (b.dataset.pairsAction === "up") b.setAttribute("aria-disabled", String(i === 0));
            if (b.dataset.pairsAction === "down") b.setAttribute("aria-disabled", String(i === list.length - 1));
          });
        });
        table.hidden = !list.length;
        if (empty) empty.hidden = Boolean(list.length);
      };
      const newRow = () => {
        const tr = document.createElement("tr");
        tr.className = "pairs__row";
        for (const cls of ["pairs__key", "pairs__value"]) {
          const td = tr.appendChild(document.createElement("td"));
          td.dataset.label = cls === "pairs__key" ? heads[0] : heads[1];
          const input = td.appendChild(document.createElement("input"));
          input.className = `input ${cls}`;
          input.type = "text";
          input.autocomplete = "off";
          input.spellcheck = false;
        }
        return tr;
      };
      rows().forEach((tr) => tr.querySelectorAll("td").forEach((td, i) => { if (i < 2) td.dataset.label = heads[i]; }));
      name();
      add?.addEventListener("click", () => {
        const tr = newRow();
        body.append(tr);
        name();
        tr.querySelector("input").focus();
        tell(`${noun[0].toUpperCase()}${noun.slice(1)} added as row ${rows().length}`);
      });
      body.addEventListener("click", (event) => {
        const b = event.target.closest("[data-pairs-action]");
        if (!b) return;
        const tr = b.closest("tr");
        const list = rows();
        const i = list.indexOf(tr);
        const who = rowName(tr, i);
        if (b.dataset.pairsAction === "remove") {
          const next = list[i + 1] || null;
          tr.remove();
          name();
          (next?.querySelector("input") || add)?.focus();
          tell(`Removed ${who}. ${window.SharedComponents.plural(rows().length, noun)} left`);
        } else {
          if (b.getAttribute("aria-disabled") === "true") return;
          const up = b.dataset.pairsAction === "up";
          if (up) list[i - 1].before(tr);
          else list[i + 1].after(tr);
          name();
          b.focus();
          tell(`${who} moved to row ${rows().indexOf(tr) + 1} of ${rows().length}`);
        }
        sendChange();
      });
      body.addEventListener("change", () => { name(); sendChange(); });
    });
  }

  /* Test connection field: .test-field[data-test-field] with a field (label, hint, input), a Test button
     ([data-test-run]) beside the input and an empty .tested result under it. Test sets aria-busy and says "Testing";
     focus stays on Test. The app listens for test-run, which carries { value, done(ok, message) }, and calls done when
     it knows. The result shows with .tested in a polite status; a failure also marks the field and offers a link that
     moves focus to it. */
  function setupTestFields(root = document) {
    root.querySelectorAll(".test-field[data-test-field]").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const input = box.querySelector("input, select");
      const run = box.querySelector("[data-test-run]");
      let result = box.querySelector(".tested");
      if (!result) {
        result = document.createElement("p");
        result.className = "tested";
        box.append(result);
      }
      result.setAttribute("role", "status");
      if (!result.id) result.id = `${input.id}-tested`;
      // The button's own words are its first text: Test while idle, Testing while busy. A hidden name after it stays.
      let words = [...run.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim());
      if (!words) words = run.appendChild(document.createTextNode("Test"));
      const idle = words.textContent;
      let busy = false;
      const done = (ok, message) => {
        busy = false;
        run.removeAttribute("aria-busy");
        words.textContent = idle;
        result.dataset.tone = ok ? "success" : "danger";
        result.innerHTML = sprite(ok ? "circle-check" : "circle-alert");
        result.append(Object.assign(document.createElement("span"), { textContent: message || (ok ? "Connected" : "Could not connect") }));
        if (!ok) {
          const link = Object.assign(document.createElement("a"), { href: `#${input.id}`, textContent: `Change the ${(box.dataset.name || "address").toLowerCase()}` });
          link.addEventListener("click", (event) => {
            event.preventDefault();
            input.focus();
          });
          result.append(link);
        }
        setFieldError(input, ok ? "" : message || "Could not connect");
      };
      run.addEventListener("click", () => {
        if (busy) return;
        busy = true;
        run.setAttribute("aria-busy", "true");
        words.textContent = "Testing";
        result.removeAttribute("data-tone");
        result.replaceChildren(window.SharedComponents.wait(`Testing the ${(box.dataset.name || "connection").toLowerCase()}`));
        const heard = box.dispatchEvent(new CustomEvent("test-run", { cancelable: true, detail: { value: input.value, done } }));
        if (heard) setTimeout(() => busy && done(false, "Nothing answered the test"), Number(box.dataset.timeout || 30000));
      });
    });
  }

  /* Dependent field group: [data-depends-on="<id of the controlling field>"] with data-depends-value="x" (shown when
     the field is x), data-depends-not="x" (shown unless it is x) or neither (shown when a box is ticked or a field is
     not empty). The controlling field gets aria-controls; the group shows and hides in place after it, its fields keep
     their values, and the change is said ("2 more settings shown"). Never the only way to a setting that matters. */
  function setupDependents(root = document) {
    const groups = [...root.querySelectorAll("[data-depends-on]")].filter((g) => !g.dataset.ready);
    const by = new Map();
    groups.forEach((g) => {
      g.dataset.ready = "1";
      const control = (root.querySelector && root.querySelector(`#${CSS.escape(g.dataset.dependsOn)}`)) || document.getElementById(g.dataset.dependsOn);
      if (!control) return;
      if (!by.has(control)) by.set(control, []);
      by.get(control).push(g);
    });
    by.forEach((list, control) => {
      const ids = new Set((control.getAttribute("aria-controls") || "").split(" ").filter(Boolean));
      list.forEach((g, i) => { if (!g.id) g.id = `${control.id}-group-${i + 1}`; ids.add(g.id); });
      control.setAttribute("aria-controls", [...ids].join(" "));
      const box = control.closest(".field, .setting, fieldset") || control.parentElement;
      const tell = ownStatus(box);
      // Radios are found next to the control, so a form not yet in the page works too.
      const near = control.closest("form, fieldset") || document;
      const value = () => (control.type === "checkbox" ? (control.checked ? "on" : "off") : control.type === "radio" ? near.querySelector(`input[name="${control.name}"]:checked`)?.value || "" : control.value);
      const apply = (told) => {
        const v = value();
        let shown = 0, hid = 0;
        list.forEach((g) => {
          const want = "dependsValue" in g.dataset ? v === g.dataset.dependsValue : "dependsNot" in g.dataset ? v !== g.dataset.dependsNot : v && v !== "off";
          const count = g.querySelectorAll("input, select, textarea").length || 1;
          if (want === !g.hidden) return;
          g.hidden = !want;
          if (want) shown += count;
          else hid += count;
        });
        if (!told) return;
        if (shown) tell(`${window.SharedComponents.plural(shown, "more setting", "more settings")} shown`);
        else if (hid) tell(`${window.SharedComponents.plural(hid, "setting")} hidden`);
      };
      const watch = control.type === "radio" ? near.querySelectorAll(`input[name="${control.name}"]`) : [control];
      watch.forEach((c) => c.addEventListener("change", () => apply(true)));
      apply(false);
    });
  }
  function setupSettingsFields(root = document) {
    setupPairs(root);
    setupTestFields(root);
    setupDependents(root);
  }

  Object.assign(S, { setupPairs, pairsValue, pairsErrors, setupTestFields, setupDependents });
  S.addSetup(setupSettingsFields);
})();
