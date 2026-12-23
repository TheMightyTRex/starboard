// Settings, Clean-up rules (DASH-867, batch A6): Janitorr's age rules from Starboard (starboard/janitorr.py). Janitorr
// deletes files, so the page starts from safety: preview only until the person says otherwise, a preview that lists
// exactly what Janitorr's own dry run would remove, and removing for real only after a fresh preview, with Reelix's
// recycle bin set, the words of what will happen and Starboard's password (the shared settings form's gates).
// The rules change in a slide-out with the shared settings form (as the A1 changes that need words do).

const JN_BOX = "#janitorr-sections";

function jnPreviewTable(p) {
  const rows = [
    ...p.films.map((f, i) => ({ key: `f${i}`, name: listName({ name: f.name }), cells: { what: "The film's file", where: f.path } })),
    ...p.seasons.map((s, i) => ({ key: `s${i}`, name: listName({ name: `${s.name}, season ${s.season}` }),
      cells: { what: `${s.episodes} episode${s.episodes === 1 ? "" : "s"}`, where: s.path } })),
  ];
  return dataListTable({ caption: "What the rules would remove", nameLabel: "Film or season", single: true,
    columns: [{ key: "what", label: "What goes" }, { key: "where", label: "Folder" }], rows });
}

const jnCount = (n, noun) => `${n} ${noun}${n === 1 ? "" : "s"}`;

function jnWhen(iso) {
  try { return new Date(iso).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" }); } catch { return iso; }
}

async function jnDraw({ focus = "", said = null } = {}) {
  const box = $(JN_BOX);
  let s;
  try { s = await api("/api/janitorr"); }
  catch (e) { box.removeAttribute("aria-busy"); box.replaceChildren(notice("danger", "The clean-up rules could not be read", e.message)); return; }
  box.removeAttribute("aria-busy");
  const status = el("div", { class: "stack-2", role: "status", "aria-live": "polite", id: "jn-said", tabindex: "-1" });
  const say = (tone, title, text) => status.replaceChildren(notice(tone, title, text));
  if (said) say(...said);
  if (!s.installed) {
    const go = el("a", { class: "btn", href: "/settings-plugins.html" }, icon("plug"), "Your plug-ins");
    box.replaceChildren(status, notice("info", "Janitorr is not installed",
      "There is no Janitorr on this server, so there are no rules to set. The Library clean-up plug-in does the same job and moves files to a holding folder.", go));
    return;
  }

  // What Janitorr does now, said first, with anything that needs putting right.
  const acting = s.mode === "act";
  const bin = s.recycle_bin;
  const head = acting
    ? notice("warning", "Janitorr removes files", `It moves what the rules find into Reelix's recycle bin${bin?.path ? ` (${bin.path})` : ""}, at once and then every hour.`)
    : notice("info", "Preview only", "Janitorr works out what the rules would remove and removes nothing.");
  const problems = (s.problems || []).map((p) => notice("warning", "Something to put right", p));
  if (bin && !bin.path) problems.push(notice("warning", "Reelix has no recycle bin", "Set one in Settings, Reelix, Files, so anything Janitorr removes can be put back. Until then Janitorr stays on preview only."));

  // The rules, in words, and Change the rules (the slide-out).
  const change = el("button", { type: "button", class: "btn", id: "jn-change" }, icon("pencil"), "Change the rules");
  change.addEventListener("click", () => {
    const panel = sidePanel({ title: "Change the clean-up rules", opener: change, wide: true, body: [el("p", { class: "muted", text: "Reading the rules…" })] });
    schemaForm({ app: "janitorr", page: "rules", heading: 3, id: "jn-rules", what: "change the clean-up rules",
      onSaved: (out) => {
        setTimeout(() => panel.close(), 0);
        setTimeout(() => jnDraw({ focus: "#jn-change", said: ["success", "Saved", (out.done || []).join(". ")] }), 30);
      } })
      .then((form) => panel.setBody([form]))
      .catch((err) => panel.setBody([notice("warning", "The rules could not be read", err.message)]));
  });
  const rules = section("jn-rules-now", "Rules", "Counted from when each film or season came in to Reelix.",
    el("dl", { class: "facts" }, ...s.words.flatMap(([k, v]) => [el("dt", { text: k }), el("dd", { text: v })])), el("div", { class: "btn-row" }, change));

  // The preview: Make a preview, and what the last one found.
  const make = el("button", { type: "button", class: "btn btn--primary", id: "jn-make" }, icon("eye"), "Make a preview");
  make.addEventListener("click", async () => {
    make.disabled = true;
    make.setAttribute("aria-busy", "true");
    // Nothing else changes while Janitorr works out the preview: Remove files waits for its words.
    $$(`${JN_BOX} section`).forEach((sec) => { if (!sec.contains(make)) sec.inert = true; });
    say("info", "Making a preview", "Janitorr is working out what the rules would remove. This takes about a minute.");
    try {
      await api("/api/janitorr/preview", { method: "POST" });
      const p = (await api("/api/janitorr")).preview || {};
      const n = (p.films?.length || 0) + (p.seasons?.length || 0);
      await jnDraw({ focus: "#jn-found-h", said: p.complete
        ? ["success", "Preview ready", n ? `${jnCount(p.films.length, "film")} and ${jnCount(p.seasons.length, "season")} would go. Nothing was removed.` : "Nothing would go. Nothing was removed."]
        : ["warning", "The preview did not finish", p.problem || "Janitorr stopped early."] });
    } catch (e) {
      say("danger", "No preview", e.message);
      $$(`${JN_BOX} section`).forEach((sec) => { sec.inert = false; });
      make.disabled = false;
      make.removeAttribute("aria-busy");
      make.focus();
    }
  });
  const p = s.preview;
  const found = [];
  if (p) {
    const n = p.films.length + p.seasons.length;
    found.push(el("h3", { id: "jn-found-h", tabindex: "-1", text: p.complete ? `Found ${n === 1 ? "1 thing" : `${n} things`} to remove` : "The last preview did not finish" }));
    found.push(el("p", { class: "small muted", text: `Made ${jnWhen(p.at)}${p.free != null ? `, with ${p.free}% of the media folder free` : ""}.${s.preview_fresh ? "" : " The rules changed since, or it is more than a day old: make a new one before Janitorr may remove files."}` }));
    if (!p.complete) found.push(notice("warning", "Janitorr said", p.problem || "It stopped early."));
    if (n) found.push(jnPreviewTable(p));
    else if (p.complete) found.push(el("p", { text: "Nothing reaches the rules yet." }));
    if (p.kept?.length) found.push(el("p", { class: "small", text: `Kept because a torrent still shares them: ${p.kept.join(", ")}.` }));
    if (p.more) found.push(el("p", { class: "small muted", text: `And ${p.more} more, not listed here.` }));
  } else {
    found.push(el("p", { class: "muted", text: "No preview yet." }));
  }
  const previewSection = section("jn-preview", "Preview", "Runs a copy of Janitorr once, on preview only, and lists exactly what it would remove. Nothing is changed.",
    el("div", { class: "btn-row" }, make), ...found);

  // What Janitorr does: preview only or remove files. The form's gates ask first and then for the password.
  let mode;
  try {
    mode = await schemaForm({ app: "janitorr", page: "mode", heading: 3, id: "jn-mode", what: "change what Janitorr does",
      // After the gates, focus goes back to the choice now made (the page is drawn again with the new state).
      onSaved: (out) => setTimeout(() => jnDraw({ focus: '[aria-labelledby="jn-mode-h"] input[type=radio]:checked', said: ["success", "Done", (out.done || []).join(". ")] }), 30) });
  } catch (e) { mode = notice("warning", "What Janitorr does could not be read", e.message); }
  const modeSection = section("jn-mode", "Removing files", "Removing files needs a preview of the same rules from the last day, Reelix's recycle bin and your password.", mode);

  box.replaceChildren(status, head, ...problems, rules, previewSection, modeSection);
  if (focus) ($(focus) || $("#jn-said"))?.focus();
}

startPage().then(() => jnDraw());
