// A plug-in's setup wizard (plug-in API 1.42, DASH-1041): the shared wizard in a slide-out, drawn from the plug-in's manifest by
// Starboard, so a resting plug-in stays resting. Each step tests itself before Continue; a failed test shows why and offers Continue
// anyway; closing the slide-out loses nothing, because each answered step is saved. Loaded by plugins.js only when a plug-in has one,
// after plugin-pages.js (the wizard and its parts) and common.js (el, icon, api, sidePanel, announce, notice).
const PluginSetup = (() => {
  const base = (id) => `/api/plugins/${encodeURIComponent(id)}/setup`;
  const STATE = { not_started: "Not set up yet", in_progress: "Started, not finished", done: "Set up", skipped: "Skipped for now" };
  const CHECK = { true: ["Passed", "success", "circle-check", "passed"], false: ["Did not pass", "danger", "circle-alert", "failed"] };

  // The plain-word results of a test: the same list the add a site wizard uses (part site-checks).
  const checkList = (rows, label = "Test results") => el("ul", { class: "check-list", "aria-label": label }, rows.map((r) => {
    const [word, tone, ic, state] = CHECK[!!r.ok];
    return el("li", { "data-state": state }, icon(ic), el("div", {}, el("strong", { text: r.name }), el("small", { text: r.message || word })), el("span", { class: "chip", "data-tone": tone, text: word }));
  }));

  const words = (s) => (s.source === "detected" ? "Starboard found this for you. Change it if it is not right."
    : s.source === "shared" ? `${s.owner_name} already has this, so it is filled in.` : s.source === "current" ? "This is how it is now." : "");

  const open = async (p, opener, done) => {
    await loadScript("/js/plugin-pages.js");
    await PluginPages.ensure();
    if (!document.querySelector('link[href="/css/parts/site-checks.css"]')) document.head.append(el("link", { rel: "stylesheet", href: "/css/parts/site-checks.css" }));
    let data;
    try { data = await api(base(p.id)); } catch (e) { toast(e.message); return; }
    const status = el("div", { role: "status", "aria-live": "polite", class: "stack-2" });
    const panel = sidePanel({ title: data.title, wide: true, opener, body: [status], foot: [], onClose: () => done?.() });
    panel.foot.id = "setup-wizard-foot";
    const ctx = { p: { id: p.id }, s: { key: "setup" }, level: 3, problem: (m, at) => { status.replaceChildren(notice("danger", "There is a problem", m)); (at || status).focus?.(); },
      post: () => api(`${base(p.id)}/finish`, { method: "POST", body: {} }), reload: () => { panel.close?.(); open(p, opener, done); } };
    const layout = PluginPages.wizard(ctx, { ...data, steps: data.steps.map((s) => ({ ...s, hint: [s.hint, words(s)].filter(Boolean).join(" ") })) });
    const box = layout.querySelector(".wizard");
    const wfoot = box.querySelector(".wizard__foot");
    box.dataset.foot = panel.foot.id;
    panel.foot.hidden = false;
    panel.foot.append(...wfoot.childNodes);
    wfoot.remove();
    const skipAll = el("button", { type: "button", class: "btn btn--quiet", text: "Skip set-up for now" });
    skipAll.addEventListener("click", async () => {
      try { const r = await api(`${base(p.id)}/skip`, { method: "POST", body: {} }); announce(r.said); panel.close?.(); } catch (e) { ctx.problem(e.message, skipAll); }
    });
    panel.foot.append(skipAll);
    // Who a step belongs to: a step for a plug-in this one needs says so, so the person knows where it is saved.
    box.querySelectorAll(".wizard__step[data-step]").forEach((sec) => {
      const st = data.steps.find((s) => s.id === sec.dataset.step);
      if (st && st.owner !== p.id) sec.querySelector(".wizard__q")?.before(el("p", { class: "small muted", text: `${st.owner_name} needs this, and it is saved for ${st.owner_name}.` }));
    });
    panel.body.append(layout);
    PluginPages.settle(layout);  // the wizard part wires its steps, progress and buttons once it is in the page
    let failed = "";
    box.addEventListener("wizard-next", async (e) => {
      const sec = box.querySelector(`.wizard__step[data-step="${CSS.escape(e.detail.step)}"]`);
      const st = data.steps.find((s) => s.id === e.detail.step);
      if (!st || !sec) return;
      e.preventDefault();
      const inputs = [...sec.querySelectorAll("input, select")].filter((c) => (c.type !== "radio" && c.type !== "checkbox") || c.checked);
      const vals = inputs.map((c) => c.value);
      const answer = st.kind === "multi" ? vals : (vals[0] ?? "");
      const next = box.querySelector("[data-wizard-act='next']") || panel.foot.querySelector("[data-wizard-act='next']");
      next.disabled = true;
      status.replaceChildren(el("p", { class: "muted", text: "Checking" }));
      try {
        const r = await api(`${base(p.id)}/step`, { method: "POST", body: { step: st.id, answer, anyway: failed === st.id } });
        next.disabled = false;
        if (r.ok) { failed = ""; status.replaceChildren(...(r.checks.length ? [checkList(r.checks)] : [])); box.wizardNext(); return; }
        failed = st.id;
        status.replaceChildren(notice("warning", "That did not pass", r.said), checkList(r.checks));
        next.textContent = "Continue anyway";
        announce(r.said);
      } catch (err) { next.disabled = false; ctx.problem(err.message, next); }
    });
    box.addEventListener("wizard-step", () => { failed = ""; status.replaceChildren(); const n = panel.foot.querySelector("[data-wizard-act='next']"); if (n) n.textContent = "Continue"; });
    return panel;
  };

  // On the plug-in's page: where set-up stands and the button for it (and the offer after a first install).
  const section = (p, redraw) => {
    const s = p.setup;
    if (!s?.has) return null;
    const label = s.state === "done" ? "Run setup again" : s.state === "in_progress" ? "Continue set-up" : "Set up";
    const go = el("button", { type: "button", class: "btn", text: label });
    go.addEventListener("click", async () => {
      if (s.state === "done") { try { await api(`${base(p.id)}/reset`, { method: "POST", body: {} }); } catch (e) { toast(e.message); return; } }
      open(p, go, redraw);
    });
    const offer = s.state === "not_started" && s.run_on_install;
    const later = el("button", { type: "button", class: "btn btn--quiet", text: "Later" });
    later.addEventListener("click", async () => { try { await api(`${base(p.id)}/skip`, { method: "POST", body: {} }); redraw(); } catch (e) { toast(e.message); } });
    return el("div", { class: "stack-2", "data-setup": s.state },
      el("p", { class: "small" }, el("strong", { text: "Set-up: " }), `${STATE[s.state] || ""}${s.state === "in_progress" ? `, ${s.answered} of ${s.steps} steps answered` : ""}`),
      offer ? notice("info", "Set this up now?", "A short wizard fills in what this plug-in needs, using what Starboard can find out.") : null,
      el("div", { class: "actions" }, go, offer ? later : null));
  };
  return { open, section, checkList };
})();
