// Settings, Apps, Dispatcharr (DASH-228): Dispatcharr set up from Starboard, so nobody signs in to it. Starboard makes
// its admin and a key for itself, adds the person's IPTV playlist and guide, makes channels from the playlist and adds
// Dispatcharr to Jellyfin as an HDHomeRun tuner with its guide. Starboard's own Live TV stays the Live TV of every
// install; Dispatcharr is the add-on for paid IPTV (DASH-222).

function dpDone(lines) {
  // What was done, beside the control that was used (settings pattern 2), else to screen readers.
  SharedComponents.savedHere(null, (lines || []).filter(Boolean).join(". ") || "Saved");
}

async function dpSend(path, method, body, control) {
  try {
    const out = await api(path, { method, body });
    dpDraw(out.state, control?.id);
    dpDone(out.done);
    return out;
  } catch (err) { problem(err.message, control); return null; }
}

function dpConnect(s) {
  const pw = el("input", { class: "input", type: "password", id: "dp-password", autocomplete: "current-password" });
  const go = el("button", { type: "submit", class: "btn btn--primary", id: "dp-connect" }, icon("link"), "Set up Dispatcharr");
  const form = el("form", { class: "form-stack", novalidate: true },
    field("Your Starboard password", pw, { required: true,
      hint: "Dispatcharr's admin is admin, with this password, as in your other apps. Starboard then keeps a key for Dispatcharr, not the password." }),
    el("div", { class: "actions" }, go));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    setError(pw, "");
    if (!pw.value) { setError(pw, NEED_PASSWORD); pw.focus(); return; }
    go.disabled = true;
    try {
      const out = await api("/api/dispatcharr/connect", { method: "POST", body: { password: pw.value } });
      dpDraw(out.state, "dp-kind-m3u");
      dpDone(out.done);
    } catch (err) {
      if (err.status === 401 || err.status === 429) { setError(pw, err.message); pw.focus(); }
      else problem(err.message, go);
    } finally { go.disabled = false; }
  });
  return section("dp-connect", "Set up Dispatcharr", `Dispatcharr is installed at ${s.address}. Starboard makes its admin and a key for itself.`, form);
}

// Your IPTV source (DASH-856): drawn by the shared settings renderer from Dispatcharr's schema. The addresses and the
// Xtream Codes password ask for Starboard's password before they are saved (the owner's rule for addresses and secrets).
// After a save, Channels and Jellyfin are drawn again from the answer; the form stays, so focus stays on Save changes.
function dpSource(s) {
  const holder = el("div", { class: "stack-4", "aria-busy": "true" }, SharedComponents.wait("Loading your IPTV source"));
  const status = s.source && s.source.message
    ? notice(s.source.status === "error" ? "warning" : "info", "What Dispatcharr says about your playlist", s.source.message) : null;
  schemaForm({ app: "dispatcharr", page: "source", heading: 2, id: "dp", what: "save your IPTV source",
    onSaved: async (out) => {
      if (out.done?.length) SharedComponents.say(out.done.join(". "));  // the saved note beside Save says Saved; this says what was done
      const now = await api("/api/dispatcharr").catch(() => null);
      if (now) { $("#dp-channels")?.replaceWith(dpChannels(now)); $("#dp-jellyfin")?.replaceWith(dpJellyfin(now)); }
    } })
    .then((form) => { holder.removeAttribute("aria-busy"); holder.replaceChildren(...[status, form].filter(Boolean)); })
    .catch((e) => { holder.removeAttribute("aria-busy"); holder.replaceChildren(notice("danger", "Your IPTV source could not be read", e.message)); });
  return holder;
}

function dpChannels(s) {
  const facts = el("dl", { class: "facts" }, ...[["Streams in your playlist", s.streams], ["Channels in Dispatcharr", s.channels]]
    .flatMap(([k, v]) => [el("dt", { text: k }), el("dd", { text: String(v) })]));
  let action = null;
  if (s.source && !s.channels) {
    const make = el("button", { type: "button", class: "btn", id: "dp-make" }, icon("list-plus"), "Make channels");
    make.addEventListener("click", async () => { make.disabled = true; await dpSend("/api/dispatcharr/channels", "POST", {}, make); make.disabled = false; });
    action = el("div", { class: "actions" }, make);
  }
  const say = !s.source ? "Add your IPTV source first."
    : s.channels ? "Choose and order channels in Dispatcharr, Channels. Jellyfin shows what Dispatcharr offers."
      : `Jellyfin shows channels, not streams. Make channels turns up to ${s.most_channels} streams into channels; choose fewer in Dispatcharr later.`;
  const out = section("dp-channels", "Channels", say, facts, action);
  out.id = "dp-channels";
  return out;
}

function dpJellyfin(s) {
  const j = s.jellyfin || {};
  let body;
  if (j.connected === null) {
    body = notice("info", "Jellyfin is not connected to Starboard", "Add Jellyfin's API key in Settings, Apps, Manage apps, then come back here.");
  } else if (j.connected) {
    body = notice("success", "Jellyfin has Dispatcharr", "As an HDHomeRun tuner, with Dispatcharr's guide linked to it. Watch in Jellyfin, Live TV.");
  } else {
    const add = el("button", { type: "button", class: "btn", id: "dp-jellyfin" }, icon("tv"), "Add to Jellyfin");
    add.addEventListener("click", async () => { add.disabled = true; await dpSend("/api/dispatcharr/jellyfin", "POST", {}, add); add.disabled = false; });
    body = el("div", { class: "stack-2" },
      el("p", { text: j.tuner ? "Jellyfin has the tuner but not the guide yet." : "Jellyfin does not have Dispatcharr yet. Saving your source adds it." }),
      el("div", { class: "actions" }, add));
  }
  const out = section("dp-jellyfin", "Jellyfin", "Dispatcharr as a tuner in Jellyfin, with its guide.", body);
  out.id = "dp-jellyfin";
  return out;
}

function dpDraw(s, focusId) {
  const box = $("#dispatcharr-sections");
  box.removeAttribute("aria-busy");
  if (!s.installed) {
    box.replaceChildren(section("dp-none", "Dispatcharr is not installed", null,
      notice("info", "Add Dispatcharr in Your install", "It is an add-on for paid IPTV. Starboard's own Live TV needs no add-on.",
        el("a", { class: "btn", href: "/settings-install.html" }, "Your install"))));
    return;
  }
  if (!s.connected) { box.replaceChildren(dpConnect(s)); return; }
  const others = s.others?.length ? el("p", { class: "small muted", text: `Dispatcharr also has sources you added yourself: ${s.others.join(", ")}. Starboard leaves them as they are.` }) : null;
  box.replaceChildren(...[dpSource(s), dpChannels(s), dpJellyfin(s), others].filter(Boolean));
  if (focusId) document.getElementById(focusId)?.focus();
}

async function startDispatcharr() {
  try { dpDraw(await api("/api/dispatcharr")); }
  catch (e) {
    $("#dispatcharr-sections").removeAttribute("aria-busy");
    $("#dispatcharr-sections").replaceChildren(notice("warning", "Dispatcharr did not answer", e.message));
  }
}
