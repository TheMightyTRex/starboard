/* settings-form: a part of the shared components. Load it after components.js and parts/error-summary.js, parts/secret-field.js, parts/schedule.js, parts/settings-fields.js, parts/people-grid.js, on the pages that use it.
 * Made by tools/parts.py from components.js in github.com/TheMightyTRex/design-system: change it there, not here. */
(() => {
  const S = window.SharedComponents;
  const { focusable, announcer, toast, copyText, sprite, escapeHtml, num, fold, andList, say, ownStatus, notice, setupMenus } = S.kit;
  const { showErrors, clearErrors, setFieldError, setupSecrets, scheduleWords, nextRun, setupSchedules, windowWords, setupTimeWindows, setupPairs, pairsValue, pairsErrors, setupTestFields, setupDependents, peopleGrid, peopleValue, setupPeopleGrids } = S;

  /* Settings form (19 December 2026, DASH-855): one settings schema drawn as a page section, with the rules in
     DESIGN-SYSTEM.md 9.1 and the mapping in 9.2. settingsForm({ schema, values, save, test, gate, restart, browse, id })
     returns the section. The schema is the control plan's (platform.md, section 2): { schema, id, title, about, help,
     groups: [{ id, title, about, advanced, test, save, fields: [{ key, kind, label, hint, help, required, default, min, max,
     pattern, max_length, unit, choices, advanced, show_if, needs_restart, gate, test, cost }] }] }. values is { key:
     value }, a secret as { set: true }. save(changes, { group }) returns a promise of { ok, errors: [{ key, message }],
     message, restart_needed }. test({ key, group, values }) returns { ok, message, key }. gate(kind, { group, keys })
     returns a promise of true to go on (the app asks for its password). restart() restarts the app (restartNotice).
     browse(key) returns a promise of a folder path. heading is the level of each group's heading (2); showTitle draws
     the schema's title and about line one level above. Put the section in the page, then it is ready. A group of choices saves each change at once; a group with entered
     text saves with Save changes; a secret saves on its own. LIBRARY.md, Settings form, has the rest. */
  const FORM_GROUP_KINDS = ["text", "number", "address", "list", "pairs", "people"];
  let settingsFormCount = 0;
  function settingsForm({ schema, values = {}, save = async () => ({ ok: true }), test = null, gate = async () => true, restart = null, browse = null, id = "", heading = 2, showTitle = false }) {
    const lib = window.SharedComponents;
    const fid = id || `sf-${schema.id ? schema.id.replace(/[^\w-]/g, "-") : ++settingsFormCount}`;
    const make = (tag, props = {}, ...kids) => {
      const node = Object.assign(document.createElement(tag), props);
      node.append(...kids.flat().filter((k) => k != null && k !== false));
      return node;
    };
    const named = (el, attrs) => { Object.entries(attrs).forEach(([k, v]) => v != null && el.setAttribute(k, v)); return el; };
    const root = make("div", { className: "settings-form", id: fid });
    root.dataset.schema = schema.id || "";
    const tell = ownStatus(root);
    const fieldId = (group, key) => `f-${fid}-${group}-${key}`.replace(/[^\w-]/g, "-");
    // A field's hint line: its own hint, then needs restart and cost (DESIGN-SYSTEM.md 9.1, rules 11 and 14).
    const hintFor = (f, cid) => {
      const words = [f.hint, f.needs_restart === "app" ? "Takes effect when the app restarts." : ""].filter(Boolean).join(" ");
      const out = [];
      if (words) out.push(make("p", { className: "hint", id: `${cid}-hint`, textContent: words }));
      if (f.cost) out.push(make("p", { className: "setting__cost", id: `${cid}-cost`, textContent: f.cost }));
      if (f.help) out.push(make("p", { className: "small" }, make("a", { href: `#help-${f.help}`, className: "settings-form__help", textContent: `More about ${f.label.toLowerCase()}` })));
      return out;
    };
    const describedBy = (f, cid) => [f.hint || f.needs_restart === "app" ? `${cid}-hint` : "", f.cost ? `${cid}-cost` : ""].filter(Boolean).join(" ") || null;
    const box = (cls, f, cid, control, extra = []) => {
      const wrap = make("div", { className: `field ${cls}` }, make("label", { className: "field__label", htmlFor: cid, textContent: f.label },
        f.required ? named(make("span", { className: "field__required", textContent: "*" }), { "aria-hidden": "true" }) : null), hintFor(f, cid), control, extra);
      return wrap;
    };
    const setBox = (f, cid, legend, body) => make("fieldset", { className: "settings-form__set" },
      make("legend", { className: "field__label", textContent: legend }), hintFor(f, cid), body);
    const read = new Map(); // key: () => value, for every field drawn
    const write = new Map(); // key: (value) => void
    const controlOf = new Map(); // key: the element focus goes to and errors tie to

    // One field's control, by its kind. inSave is true in a group that saves with Save changes.
    function draw(f, g, inSave) {
      const cid = fieldId(g.id, f.key);
      const v = values[f.key] ?? f.default;
      const desc = describedBy(f, cid);
      const input = (type, extra = {}) => named(make("input", { className: "input", id: cid, type, ...extra }), { "aria-describedby": desc, required: f.required ? "" : null });
      let node;
      switch (f.kind) {
        case "switch": {
          const c = named(make("input", { type: "checkbox", id: cid, checked: v === true }), { "aria-describedby": desc });
          if (inSave) {
            node = make("div", { className: "field" }, make("label", { className: "check" }, c, make("span", { className: "check__text", textContent: f.label })), hintFor(f, cid));
          } else {
            c.setAttribute("role", "switch");
            node = make("div", { className: "setting" }, make("div", { className: "setting__text" }, make("label", { className: "setting__label", htmlFor: cid, textContent: f.label }), hintFor(f, cid)),
              make("div", { className: "setting__control" }, make("label", { className: "switch" }, make("span", { className: "visually-hidden", textContent: f.label }), c), lib.savedSlot(`${cid}-saved`)));
          }
          read.set(f.key, () => c.checked);
          write.set(f.key, (x) => (c.checked = x === true));
          controlOf.set(f.key, c);
          break;
        }
        case "choice": {
          const choices = f.choices || [];
          if (choices.length <= 5) {
            const radios = choices.map((ch, i) => {
              const r = named(make("input", { type: "radio", name: cid, id: i ? `${cid}-${i}` : cid, value: ch.value, checked: ch.value === v }), {});
              return make("label", { className: "check" }, r, make("span", { className: "check__text" }, ch.label, ch.hint ? make("span", { className: "hint", textContent: ch.hint }) : null));
            });
            node = setBox(f, cid, f.label, make("div", { className: "settings-form__choices" }, radios, inSave ? null : lib.savedSlot(`${cid}-saved`)));
            const all = () => [...node.querySelectorAll("input[type=radio]")];
            read.set(f.key, () => all().find((r) => r.checked)?.value ?? null);
            write.set(f.key, (x) => all().forEach((r) => (r.checked = r.value === x)));
            controlOf.set(f.key, node.querySelector("input"));
          } else {
            const sel = named(make("select", { className: "select", id: cid }, choices.map((ch) => make("option", { value: ch.value, textContent: ch.label, selected: ch.value === v }))), { "aria-describedby": desc });
            node = box("", f, cid, sel, inSave ? [] : [lib.savedSlot(`${cid}-saved`)]);
            read.set(f.key, () => sel.value);
            write.set(f.key, (x) => (sel.value = x));
            controlOf.set(f.key, sel);
          }
          break;
        }
        case "choices": {
          const on = new Set(v || []);
          node = setBox(f, cid, f.label, make("div", { className: "settings-form__choices" }, (f.choices || []).map((ch, i) =>
            make("label", { className: "check" }, make("input", { type: "checkbox", id: i ? `${cid}-${i}` : cid, value: ch.value, checked: on.has(ch.value) }), make("span", { className: "check__text", textContent: ch.label }))),
            inSave ? null : lib.savedSlot(`${cid}-saved`)));
          const all = () => [...node.querySelectorAll("input[type=checkbox]")];
          read.set(f.key, () => all().filter((c) => c.checked).map((c) => c.value));
          write.set(f.key, (x) => all().forEach((c) => (c.checked = (x || []).includes(c.value))));
          controlOf.set(f.key, node.querySelector("input"));
          break;
        }
        case "text": case "number": case "address": {
          const c = input(f.kind === "number" ? "text" : "text", { value: v ?? "", spellcheck: f.kind === "text", autocomplete: "off" });
          if (f.kind === "number") c.inputMode = "numeric";
          if (f.max_length) c.maxLength = f.max_length;
          node = box("", f, cid, f.unit ? make("span", { className: "input-unit" }, c, make("span", { className: "input-unit__unit", textContent: f.unit })) : c);
          read.set(f.key, () => (f.kind === "number" ? (c.value.trim() === "" ? null : Number(c.value)) : c.value.trim()));
          write.set(f.key, (x) => (c.value = x ?? ""));
          controlOf.set(f.key, c);
          break;
        }
        case "time": {
          const c = input("time", { value: v || "" });
          node = box("", f, cid, c, inSave ? [] : [lib.savedSlot(`${cid}-saved`)]);
          read.set(f.key, () => c.value);
          write.set(f.key, (x) => (c.value = x || ""));
          controlOf.set(f.key, c);
          break;
        }
        case "secret": {
          const c = input("password", { autocomplete: "new-password", spellcheck: false });
          const sf = make("div", { className: "secret-field" }, make("span", { className: "secret-field__state", id: `${cid}-state` }), c,
            make("button", { type: "button", className: "btn" }), f.required ? null : make("button", { type: "button", className: "btn btn--quiet" }));
          sf.dataset.secret = "";
          sf.dataset.saved = v && v.set ? "set" : "not-set";
          sf.dataset.name = f.label;
          sf.children[2].dataset.secretReplace = "";
          if (sf.children[3]) sf.children[3].dataset.secretClear = "";
          node = box("", f, cid, sf);
          sf.addEventListener("secret-change", (event) => {
            const done = event.detail.later();
            (async () => {
              if (!(await gate(f.gate === "app-admin" ? "app-admin" : "password", { group: g.id, keys: [f.key] }))) return done(false, `The ${f.label} was not changed`);
              const r = await Promise.resolve(save({ [f.key]: event.detail.clear ? { clear: true } : { value: event.detail.value } }, { group: g.id })).catch(() => ({ ok: false }));
              done(r.ok !== false, r.errors?.[0]?.message || r.message);
              if (r.ok !== false && r.restart_needed) showRestart(g);
            })();
          });
          read.set(f.key, () => undefined); // a secret never goes with the group's Save
          write.set(f.key, () => {});
          controlOf.set(f.key, sf.children[2]);
          break;
        }
        case "list": {
          const withHint = { ...f, hint: `${f.hint ? `${f.hint} ` : ""}Put a comma between each one.` };
          const c = named(make("input", { className: "input", id: cid, type: "text", value: (v || []).join(", "), spellcheck: false, autocomplete: "off" }), { "aria-describedby": describedBy(withHint, cid) });
          node = box("", withHint, cid, c);
          read.set(f.key, () => c.value.split(",").map((x) => x.trim()).filter(Boolean));
          write.set(f.key, (x) => (c.value = (x || []).join(", ")));
          controlOf.set(f.key, c);
          break;
        }
        case "pairs": {
          const [k, val] = f.columns || ["Name", "Value"];
          const rows = (v || []).map((p) => make("tr", { className: "pairs__row" }, [p.key, p.value].map((x, i) => make("td", {}, make("input", { className: `input ${i ? "pairs__value" : "pairs__key"}`, type: "text", value: x ?? "", autocomplete: "off", spellcheck: false })))));
          const pb = make("div", { className: "pairs", id: cid },
            make("table", { className: "pairs__table" }, make("caption", { textContent: f.label }),
              make("thead", {}, make("tr", {}, make("th", { scope: "col", textContent: k }), make("th", { scope: "col", textContent: val }), make("th", { scope: "col" }, make("span", { className: "visually-hidden", textContent: "Actions" })))),
              make("tbody", {}, rows)),
            make("p", { className: "pairs__empty", textContent: `No ${f.label.toLowerCase()} yet.`, hidden: true }),
            make("div", { className: "pairs__foot" }, make("button", { type: "button", className: "btn", innerHTML: sprite("plus") })));
          pb.dataset.pairs = "";
          pb.dataset.noun = f.noun || "row";
          pb.querySelector(".pairs__foot button").dataset.pairsAdd = "";
          pb.querySelector(".pairs__foot button").append(`Add a ${pb.dataset.noun}`);
          node = make("div", { className: "field" }, hintFor(f, cid), pb);
          read.set(f.key, () => pairsValue(pb));
          write.set(f.key, () => {});
          controlOf.set(f.key, pb.querySelector("input") || pb.querySelector("[data-pairs-add]"));
          break;
        }
        case "people": {
          const grid = peopleGrid({ caption: f.label, rights: f.rights || [], people: f.people || [], value: v || {}, id: cid });
          node = make("div", { className: "field" }, hintFor(f, cid), grid);
          read.set(f.key, () => peopleValue(grid));
          write.set(f.key, () => {});
          controlOf.set(f.key, grid.querySelector("input"));
          break;
        }
        case "window": {
          const w = v || {};
          const days = make("div", { className: "schedule__days" }, [1, 2, 3, 4, 5, 6, 0].map((d) => make("label", { className: "schedule__day" },
            make("input", { type: "checkbox", value: String(d), checked: (w.days || [0, 1, 2, 3, 4, 5, 6]).includes(d) }),
            make("span", {}, named(make("span", { textContent: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][d] }), { "aria-hidden": "true" }), make("span", { className: "visually-hidden", textContent: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][d] })))));
          days.dataset.scheduleDays = "";
          const from = make("input", { className: "input", type: "time", id: cid, value: w.from || "" });
          const to = make("input", { className: "input", type: "time", id: `${cid}-to`, value: w.to || "" });
          from.dataset.windowFrom = "";
          to.dataset.windowTo = "";
          const said = make("strong");
          said.dataset.windowWords = "";
          node = make("fieldset", { className: "time-window" }, make("legend", { textContent: f.label }), hintFor(f, cid),
            make("div", { className: "schedule__row" }, make("div", { className: "field" }, make("label", { className: "field__label", htmlFor: cid, textContent: "From" }), from),
              make("div", { className: "field" }, make("label", { className: "field__label", htmlFor: `${cid}-to`, textContent: "To" }), to)),
            make("fieldset", {}, make("legend", { textContent: "Days" }), days),
            named(make("p", { className: "schedule__words" }, make("span", {}, said)), { role: "status" }), inSave ? null : lib.savedSlot(`${cid}-saved`));
          node.dataset.timeWindow = "";
          read.set(f.key, () => ({ from: from.value, to: to.value, days: [...days.querySelectorAll("input:checked")].map((d) => Number(d.value)) }));
          write.set(f.key, (x) => { from.value = x?.from || ""; to.value = x?.to || ""; days.querySelectorAll("input").forEach((d) => (d.checked = (x?.days || []).includes(Number(d.value)))); });
          controlOf.set(f.key, from);
          break;
        }
        case "folder": {
          const c = input("text", { value: v || "", spellcheck: false, autocomplete: "off" });
          const pick = make("button", { type: "button", className: "btn", innerHTML: sprite("folder-open") }, "Browse", make("span", { className: "visually-hidden", textContent: ` for ${f.label.toLowerCase()}` }));
          pick.hidden = !browse;
          pick.addEventListener("click", async () => {
            const path = await browse?.(f.key);
            if (path) { c.value = path; c.dispatchEvent(new Event("change", { bubbles: true })); }
            pick.focus();
          });
          node = box("", f, cid, make("div", { className: "test-field__row" }, c, pick), inSave ? [] : [lib.savedSlot(`${cid}-saved`)]);
          read.set(f.key, () => c.value.trim());
          write.set(f.key, (x) => (c.value = x || ""));
          controlOf.set(f.key, c);
          break;
        }
        default: { // custom, schedule and order: the app fills the slot with its own part, named by the key
          node = make("div", { className: "settings-form__custom", id: cid });
          node.dataset.custom = f.key;
          node.dataset.kind = f.kind;
          read.set(f.key, () => undefined);
          write.set(f.key, () => {});
          controlOf.set(f.key, node);
        }
      }
      node.dataset.key = f.key;
      // A field that can be tested on its own: Test beside it (DESIGN-SYSTEM.md 9.1, rule 12).
      if (f.test && test && controlOf.get(f.key)?.tagName === "INPUT") {
        const c = controlOf.get(f.key);
        const run = make("button", { type: "button", className: "btn", innerHTML: sprite("plug") }, "Test", make("span", { className: "visually-hidden", textContent: ` ${f.label}` }));
        run.dataset.testRun = "";
        const row = make("div", { className: "test-field__row" });
        c.replaceWith(row);
        row.append(c, run);
        node.classList.add("test-field");
        node.dataset.testField = "";
        node.dataset.name = f.label;
        node.append(make("p", { className: "tested" }));
        node.addEventListener("test-run", async (event) => {
          const r = await Promise.resolve(test({ key: f.key, group: g.id, values: { [f.key]: read.get(f.key)() } })).catch(() => ({ ok: false }));
          event.detail.done(r.ok !== false, r.message);
        });
      }
      return node;
    }

    // Restart where it is needed: the notice in the group, after a save that says so (rule 11).
    function showRestart(g) {
      const sec = root.querySelector(`[data-group="${g.id}"]`);
      if (!sec || sec.querySelector(".restart-notice")) return;
      const n = restartNotice({ app: schema.app || "the app", run: restart });
      const foot = sec.querySelector(".settings-form__foot");
      if (foot) foot.before(n);
      else sec.append(n);
      tell(`Restart needed. ${n.querySelector(".notice__title").textContent}`);
    }

    // At once: each change is saved alone; the saved note shows beside it; a failure puts the old value back and
    // shows the field's error, with focus kept on the control (rules 3 and 13).
    const nowGroup = (g, sec) => {
      const last = new Map(g.fields.map((f) => [f.key, read.get(f.key)?.()]));
      sec.addEventListener("change", async (event) => {
        const fieldBox = event.target.closest("[data-key]");
        const f = fieldBox && g.fields.find((x) => x.key === fieldBox.dataset.key);
        if (!f || f.kind === "secret" || read.get(f.key)() === undefined) return;
        const value = read.get(f.key)();
        const c = controlOf.get(f.key);
        if (f.gate && f.gate !== "none" && !(await gate(f.gate, { group: g.id, keys: [f.key] }))) {
          write.get(f.key)(last.get(f.key));
          return tell(`${f.label} not changed`);
        }
        const r = await Promise.resolve(save({ [f.key]: value }, { group: g.id })).catch(() => ({ ok: false }));
        if (r.ok === false) {
          write.get(f.key)(last.get(f.key));
          setFieldError(c, r.errors?.[0]?.message || r.message || `${f.label} was not saved. It is back as it was`);
          return;
        }
        setFieldError(c, "");
        last.set(f.key, value);
        const note = fieldBox.querySelector(".saved-note");
        if (note) lib.savedNote(note);
        if (r.restart_needed) showRestart(g);
      });
    };

    // With Save changes: one bar at the group's foot (rule 4). The count of changes, Save never inactive, Discard
    // puts the saved values back, the error summary on a failure (rule 13), Test checks what is on screen (rule 12).
    const saveGroup = (g, sec) => {
      const keys = g.fields.filter((f) => f.kind !== "secret" && f.kind !== "custom").map((f) => f.key);
      let saved = Object.fromEntries(keys.map((k) => [k, JSON.stringify(read.get(k)())]));
      const count = make("span", { className: "save-bar__text" });
      const saveBtn = make("button", { type: "submit", className: "btn btn--primary", textContent: "Save changes" });
      const discard = make("button", { type: "button", className: "btn btn--quiet", textContent: "Discard changes" });
      const note = lib.savedSlot(`${sec.id}-saved`);
      const tested = make("p", { className: "tested", id: `${sec.id}-tested` });
      named(tested, { role: "status" });
      const testBtn = g.test && test ? make("button", { type: "button", className: "btn", innerHTML: sprite("plug") }, "Test") : null;
      const bar = named(make("div", { className: "save-bar settings-form__foot" }, saveBtn, testBtn, discard, count, note), { role: "group", "aria-label": `Save ${g.title}` });
      const changed = () => keys.filter((k) => JSON.stringify(read.get(k)()) !== saved[k]);
      const update = () => {
        const n = changed().length;
        count.textContent = n ? lib.plural(n, "unsaved change") : "";
        sec.dataset.dirty = n ? "true" : "false";
      };
      const errorsFor = (list) => list.map((e) => ({ field: controlOf.get(e.key)?.id || keys[0], message: e.message }));
      const check = () => {
        const errs = [];
        g.fields.forEach((f) => {
          const x = read.get(f.key)?.();
          if (f.kind === "pairs") return errs.push(...pairsErrors(sec.querySelector(`#${CSS.escape(fieldId(g.id, f.key))}`)).map((e) => ({ key: f.key, message: e.message, field: e.field })));
          if (x === undefined || sec.querySelector(`[data-key="${f.key}"]`)?.closest("[hidden]")) return;
          const empty = x === null || x === "" || (Array.isArray(x) && !x.length);
          if (f.required && empty) errs.push({ key: f.key, message: `Enter ${f.label.toLowerCase()}` });
          else if (f.kind === "number" && !empty && (Number.isNaN(x) || (f.min != null && x < f.min) || (f.max != null && x > f.max)))
            errs.push({ key: f.key, message: f.min != null && f.max != null ? `Enter ${f.label.toLowerCase()} from ${f.min} to ${f.max}` : `Enter ${f.label.toLowerCase()} as a number` });
          else if (f.pattern && !empty && !new RegExp(`^(?:${f.pattern})$`).test(x)) errs.push({ key: f.key, message: `Enter ${f.label.toLowerCase()} in the form the hint gives` });
        });
        return errs;
      };
      const form = sec.querySelector("form");
      sec.addEventListener("input", () => { update(); note.hidden = true; tested.replaceChildren(); tested.removeAttribute("data-tone"); });
      sec.addEventListener("change", update);
      sec.addEventListener("pairs-change", update);
      sec.addEventListener("people-change", update);
      discard.addEventListener("click", () => {
        keys.forEach((k) => write.get(k)(JSON.parse(saved[k] ?? "null")));
        clearErrors(form);
        update();
        tell(`Changes to ${g.title} discarded`);
        saveBtn.focus();
      });
      testBtn?.addEventListener("click", async () => {
        const errs = check();
        if (errs.length) return showErrors(form, errs.map((e) => ({ field: e.field || controlOf.get(e.key).id, message: e.message })));
        testBtn.setAttribute("aria-busy", "true");
        tested.replaceChildren(lib.wait(`Testing ${g.title.toLowerCase()}`));
        const r = await Promise.resolve(test({ group: g.id, values: Object.fromEntries(keys.map((k) => [k, read.get(k)()])) })).catch(() => ({ ok: false }));
        testBtn.removeAttribute("aria-busy");
        tested.dataset.tone = r.ok === false ? "danger" : "success";
        tested.innerHTML = sprite(r.ok === false ? "circle-alert" : "circle-check");
        tested.append(make("span", { textContent: r.message || (r.ok === false ? "The test did not pass" : "The test passed") }));
        if (r.ok === false && r.key && controlOf.get(r.key)) {
          const a = make("a", { href: `#${controlOf.get(r.key).id}`, textContent: `Change ${g.fields.find((f) => f.key === r.key)?.label.toLowerCase()}` });
          a.addEventListener("click", (e) => { e.preventDefault(); controlOf.get(r.key).focus(); });
          tested.append(a);
        }
      });
      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const list = changed();
        if (!list.length) {
          clearErrors(form);
          return tell("Nothing to save");
        }
        const errs = check();
        if (errs.length) return showErrors(form, errs.map((e) => ({ field: e.field || controlOf.get(e.key).id, message: e.message })));
        const gated = g.fields.filter((f) => list.includes(f.key) && f.gate && f.gate !== "none");
        const kind = gated.some((f) => f.gate === "app-admin") ? "app-admin" : "password";
        if (gated.length && !(await gate(kind, { group: g.id, keys: gated.map((f) => f.key) }))) return tell(`${g.title}: not saved`);
        saveBtn.setAttribute("aria-busy", "true");
        const r = await Promise.resolve(save(Object.fromEntries(list.map((k) => [k, read.get(k)()])), { group: g.id })).catch(() => ({ ok: false, message: "The app did not answer. Your changes are still here. Try again" }));
        saveBtn.removeAttribute("aria-busy");
        if (r.ok === false) {
          if (r.errors?.length) return showErrors(form, errorsFor(r.errors));
          clearErrors(form);
          const n = notice("danger", `${g.title} was not saved`, r.message || "Your changes are still here. Try again", { alert: true });
          sec.querySelector(".settings-form__problem")?.remove();
          n.classList.add("settings-form__problem");
          bar.before(n);
          return;
        }
        clearErrors(form);
        sec.querySelector(".settings-form__problem")?.remove();
        saved = Object.fromEntries(keys.map((k) => [k, JSON.stringify(read.get(k)())]));
        update();
        lib.savedNote(note);
        saveBtn.focus();
        if (r.restart_needed) showRestart(g);
      });
      update();
      return [tested, bar];
    };

    // The page: the title and its line, then each group as a section (rule 1). Advanced fields and groups go behind
    // More settings (rule 7); a show_if field follows its control (rule 8).
    // The page's own heading is the app's (rule 1); with showTitle the schema's title is drawn one level above the groups.
    if (showTitle && schema.title) root.append(make("div", { className: "settings-form__head" }, make(`h${heading - 1}`, { id: `${fid}-h`, textContent: schema.title }), schema.about ? make("p", { className: "muted", textContent: schema.about }) : null));
    const more = make("div", { className: "more" });
    const moreRows = [];
    for (const g of schema.groups || []) {
      // save: "group" asks for Save changes even with choices only: a form that makes something new (DASH-864).
      const inSave = g.save === "group" || g.fields.some((f) => FORM_GROUP_KINDS.includes(f.kind));
      const sec = named(make("section", { className: "settings-section settings-form__group", id: `${fid}-${g.id}` }), { "aria-labelledby": `${fid}-${g.id}-h` });
      sec.dataset.group = g.id;
      sec.dataset.save = inSave ? "group" : "now";
      const form = make("form", { className: "settings-form__fields", noValidate: true, id: `${fid}-${g.id}-form` });
      sec.append(make("div", { className: "settings-section__head" }, make(`h${heading}`, { id: `${fid}-${g.id}-h`, textContent: g.title }), g.about ? make("p", { className: "small muted", textContent: g.about }) : null), form);
      for (const f of g.fields) {
        const node = draw(f, g, inSave);
        if (f.advanced && !g.advanced) {
          node.dataset.more = "";
          node.id ||= `${fieldId(g.id, f.key)}-row`;
          moreRows.push(node);
        }
        if (f.show_if) {
          const dep = make("div", { className: "dependent" }, node);
          dep.dataset.dependsOn = controlOf.get(f.show_if.key)?.id || "";
          const word = (x) => (x === true ? "on" : x === false ? "off" : String(x));
          if ("not" in f.show_if) dep.dataset.dependsNot = word(f.show_if.not);
          else if ("value" in f.show_if) dep.dataset.dependsValue = word(f.show_if.value);
          form.append(dep);
        } else form.append(node);
      }
      if (inSave) form.append(...saveGroup(g, sec));
      else nowGroup(g, sec);
      if (g.advanced) {
        sec.dataset.more = "";
        moreRows.push(sec);
      }
      root.append(sec);
    }
    if (moreRows.length) {
      const sw = make("input", { type: "checkbox" });
      sw.setAttribute("role", "switch");
      sw.dataset.moreSwitch = "";
      more.append(make("div", { className: "more__switch" }, make("label", { className: "switch" }, make("span", { textContent: "Show more settings" }), sw)));
      // The switch goes before the first group that has a field behind it; each such field stays in its own place.
      const first = moreRows[0].closest(".settings-form__group") || moreRows[0];
      first.before(more);
      // A field behind More settings stays in its group; the switch finds it by data-more anywhere in the form.
      more.dataset.ready = "";
      const say = ownStatus(more);
      const apply = (told) => {
        const withProblem = moreRows.filter((r) => r.querySelector("[aria-invalid=true]"));
        moreRows.forEach((r) => { r.hidden = !sw.checked && !withProblem.includes(r); });
        sw.setAttribute("aria-controls", moreRows.map((r) => r.id).join(" "));
        if (told) say(sw.checked ? `More settings shown: ${moreRows.length}` : "More settings hidden");
      };
      sw.addEventListener("change", () => apply(true));
      apply(false);
    }
    root.addEventListener("click", (event) => {
      const a = event.target.closest(".settings-form__help");
      if (a) root.dispatchEvent(new CustomEvent("settings-help", { detail: { topic: a.getAttribute("href").slice(6) } }));
    });
    lib.setup(root);
    return root;
  }

  /* Restart where it is needed (DASH-470, rule 11): restartNotice({ app, run }) gives the warning notice with
     "Restart <app>". It asks first, in place, with focus on Cancel; then run() restarts the app and the notice says
     what happens in its polite status. At the end it is a success notice and focus moves to it. A failure is an
     error beside the button, which works again. */
  function restartNotice({ app = "the app", run = null }) {
    const lib = window.SharedComponents;
    const title = `Restart ${app} to use the new settings`;
    const go = Object.assign(document.createElement("button"), { type: "button", className: "btn btn--primary", textContent: `Restart ${app}` });
    const status = Object.assign(document.createElement("p"), { className: "small" });
    status.setAttribute("role", "status");
    const n = notice("warning", title, `Restarting stops what ${app} is doing for a minute or so. Nothing restarts by itself.`, { actions: go, after: status });
    n.classList.add("restart-notice");
    n.removeAttribute("role");
    go.hidden = !run;
    go.addEventListener("click", () => {
      if (go.getAttribute("aria-disabled") === "true" || n.querySelector(".restart-notice__ask")) return;
      const yes = Object.assign(document.createElement("button"), { type: "button", className: "btn btn--primary", textContent: `Restart ${app} now` });
      const no = Object.assign(document.createElement("button"), { type: "button", className: "btn btn--quiet", textContent: "Cancel" });
      const ask = document.createElement("div");
      ask.className = "restart-notice__ask actions";
      ask.append(yes, no);
      go.after(ask);
      go.hidden = true;
      no.focus();
      const back = () => { ask.remove(); go.hidden = false; go.focus(); };
      no.addEventListener("click", back);
      ask.addEventListener("keydown", (e) => { if (e.key === "Escape") back(); });
      yes.addEventListener("click", async () => {
        ask.remove();
        go.hidden = false;
        go.setAttribute("aria-disabled", "true");
        go.focus();
        status.textContent = `${app} is restarting`;
        const r = await Promise.resolve(run()).catch(() => ({ ok: false }));
        go.removeAttribute("aria-disabled");
        if (r && r.ok === false) {
          status.textContent = r.message || `${app} did not restart. Try again`;
          return;
        }
        const done = notice("success", `${app} restarted`, "It uses the new settings now.", { tabindex: -1 });
        n.replaceWith(done);
        done.focus();
        lib.say(`${app} restarted and answers again`);
      });
    });
    return n;
  }

  Object.assign(S, { settingsForm, restartNotice });
})();
