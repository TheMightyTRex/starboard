/* settings-patterns: a part of the shared components. Load it after components.js, on the pages that use it.
 * Made by tools/parts.py from components.js in github.com/TheMightyTRex/design-system: change it there, not here. */
(() => {
  const S = window.SharedComponents;
  const { focusable, announcer, toast, copyText, sprite, escapeHtml, num, fold, andList, say, ownStatus, notice, setupMenus } = S.kit;

  /* Settings patterns (DASH-701). One Reset for every field that inherits, a level that hides until it is needed, a
     sticky result preview and a workspace of task-named sections. Each box is set up once (data-ready) and speaks
     through its own role="status" region. The undo after a Reset uses the toast (or, with data-undo="status", a
     status line). LIBRARY.md, Settings patterns, has the rules. */
  function setupSettingsPatterns(root = document) {
    const tell = (box, selector) => (text) => { const r = box.querySelector(selector); if (r) r.textContent = text; };
    const read = (f) => (f.type === "checkbox" ? String(f.checked) : f.value);
    const write = (f, v) => { if (f.type === "checkbox") f.checked = v === "true"; else f.value = v; f.dispatchEvent(new Event("change", { bubbles: true })); };
    const shown = (f) => (f.tagName === "SELECT" ? f.selectedOptions[0]?.textContent.trim() : f.type === "checkbox" ? (f.checked ? "on" : "off") : f.value);

    // Inherit row: data-inherited-label ("Pack default"), data-inherited-origin (default, group), data-default-value,
    // and optionally data-override-label ("Channel override") so editing the field marks it as an override.
    root.querySelectorAll(".inherit-row[data-inherited-label]").forEach((row) => {
      if (row.dataset.ready) return;
      row.dataset.ready = "1";
      const reset = row.querySelector(".inherit-reset"), chip = row.querySelector(".chip");
      const label = row.querySelector("label[for]");
      const field = document.getElementById(row.dataset.field || label?.htmlFor || "");
      const name = row.dataset.fieldName || label?.textContent.trim().toLowerCase() || "field";
      const say = tell(row.parentElement, ".inherit-status");
      if (reset && !reset.querySelector(".visually-hidden")) { // the name always holds the field name
        const hidden = document.createElement("span");
        hidden.className = "visually-hidden";
        hidden.textContent = ` ${name}`;
        reset.append(hidden);
      }
      const mark = (origin, text) => {
        row.dataset.origin = origin;
        if (chip) { chip.dataset.origin = origin; chip.removeAttribute("data-tone"); chip.textContent = text; }
        if (reset) reset.hidden = origin !== "override";
      };
      const undoBox = row.parentElement.querySelector(".inherit-undo");
      field?.addEventListener("input", () => {
        if (row.dataset.origin === "override" || !row.dataset.overrideLabel) return;
        mark("override", row.dataset.overrideLabel);
        say(`${name} now overrides the ${row.dataset.inheritedLabel.toLowerCase()}.`);
      });
      reset?.addEventListener("click", () => {
        const before = field ? read(field) : "", beforeText = chip?.textContent || "";
        if (field && row.dataset.defaultValue !== undefined) write(field, row.dataset.defaultValue);
        mark(row.dataset.inheritedOrigin || "default", row.dataset.inheritedLabel);
        field?.focus();
        say(`Reset ${name} to ${row.dataset.inheritedLabel.toLowerCase()}.`);
        if (row.dataset.undo === "off" || !field) return;
        const undo = () => {
          write(field, before);
          mark("override", beforeText);
          say(`Restored ${name}.`);
          setTimeout(() => field.focus());
          if (undoBox) undoBox.hidden = true;
        };
        const message = `Reset ${name} to ${row.dataset.inheritedLabel.toLowerCase()}`;
        if (row.dataset.undo === "status" && undoBox) {
          undoBox.hidden = false;
          undoBox.replaceChildren(message + ". ");
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "btn btn--quiet";
          btn.textContent = `Undo reset of ${name}`;
          btn.addEventListener("click", undo);
          undoBox.append(btn);
        } else toast(message, { tone: "info", action: { label: "Undo", run: undo } });
      });
    });

    // Level that hides until needed: data-level-count on a box, data-level-min="2" on the parts that need two or more,
    // data-label-one and data-label-many on words that change with the count. A control with data-level-source sets it.
    root.querySelectorAll("[data-level-count]").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const say = tell(box, ".settings-levels__status");
      const apply = (count, announce) => {
        box.dataset.levelCount = String(count);
        box.querySelectorAll("[data-level-min]").forEach((el) => { el.hidden = count < Number(el.dataset.levelMin); });
        box.querySelectorAll("[data-label-one]").forEach((el) => { if (el.dataset.origin !== "override") el.textContent = count > 1 ? el.dataset.labelMany : el.dataset.labelOne; });
        box.querySelectorAll("[data-inherited-label-one]").forEach((row) => {
          row.dataset.inheritedLabel = count > 1 ? row.dataset.inheritedLabelMany : row.dataset.inheritedLabelOne;
          row.dataset.inheritedOrigin = count > 1 ? "group" : "default";
          const chip = row.querySelector(".chip");
          if (chip && row.dataset.origin !== "override") chip.dataset.origin = row.dataset.inheritedOrigin;
        });
        if (announce) say(count > 1 ? `${count} in use. The extra level is shown.` : "Only one in use. The extra level is hidden.");
      };
      const source = box.querySelector("[data-level-source]");
      source?.addEventListener("change", () => apply(Number(source.value) || 1, true));
      apply(Number(source?.value || box.dataset.levelCount) || 1, false);
    });

    // Sticky preview: data-preview-text="slot" fills [data-preview-slot="slot"]; data-preview-set="size" sets data-size on the preview body.
    root.querySelectorAll(".settings-layout").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const body = box.querySelector(".settings-preview__body"), say = tell(box, ".settings-preview__status");
      const send = (c) => {
        if (c.dataset.previewText) box.querySelectorAll(`[data-preview-slot="${c.dataset.previewText}"]`).forEach((el) => { el.textContent = c.value || el.dataset.empty || ""; });
        if (c.dataset.previewSet && body) body.dataset[c.dataset.previewSet] = read(c);
      };
      box.querySelectorAll("[data-preview-text], [data-preview-set]").forEach(send);
      let timer;
      const onChange = (e) => {
        const c = e.target.closest?.("[data-preview-text], [data-preview-set]");
        if (!c) return;
        send(c);
        clearTimeout(timer);
        timer = setTimeout(() => say(`Preview updated: ${document.querySelector(`label[for="${c.id}"]`)?.textContent.trim() || "a setting"} is now ${shown(c)}.`), 500);
      };
      box.addEventListener("input", onChange);
      box.addEventListener("change", onChange);
    });

    // Workspace: task-named sections. The tree folds into a Sections button on a narrow page.
    root.querySelectorAll(".settings-workspace").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const leaves = [...box.querySelectorAll(".side-tree__leaf[data-section]")];
      const panels = leaves.map((l) => document.getElementById(l.dataset.section));
      panels.forEach((p) => { if (p) p.tabIndex = -1; });
      leaves.forEach((leaf, i) => leaf.addEventListener("click", (e) => {
        e.preventDefault();
        leaves.forEach((l, j) => { if (j === i) l.setAttribute("aria-current", "page"); else l.removeAttribute("aria-current"); if (panels[j]) panels[j].hidden = j !== i; });
        panels[i]?.focus();
      }));
      const menu = box.querySelector(".settings-workspace__menu"), wide = window.matchMedia("(min-width: 52rem)");
      if (menu) { const fit = () => { menu.open = wide.matches; }; fit(); wide.addEventListener("change", fit); }
    });
  }

  Object.assign(S, { setupSettingsPatterns });
  S.addSetup(setupSettingsPatterns);
})();
