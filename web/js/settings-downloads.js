// Settings, Downloads: the VPN, Usenet, download hours, speed limits and each download app's own settings.

// Settings, Downloads (DASH-226): the VPN (provider, connection, key; the location has its own block), the Usenet provider's server with
// Test, and download hours. The same words as the set-ups (web/setup-answers.json). Each is its own level 2 page
// (DASH-390). Download hours is one page since DASH-779; its old General address opens it.
async function startDownloadsSettings() {
  const root = $("#downloads-sections");
  $("#usenet-section")?.append(usenetProviders());  // DASH-779: the one place for Usenet providers
  if (partsOf(root)?.includes("dl-speed")) { await speedLimitsPage(root); return; }  // DASH-578
  if (partsOf(root)?.includes("dl-qbittorrent")) { await appSettingsPage(root, "qbittorrent", "downloads", "qBittorrent"); return; }  // DASH-861
  if (!wants(root, "dl-vpn") && !wants(root, "dl-usenet")) {
    root.replaceChildren(...onlyParts(root, [downloadHoursSection("dl-hours")]));
    root.removeAttribute("aria-busy");
    return;
  }
  let d;
  try { d = await api("/api/downloads/settings"); } catch (e) { root.replaceChildren(notice("danger", "Could not read the download settings", e.message)); root.removeAttribute("aria-busy"); return; }
  // DASH-861: with SABnzbd or NZBGet saved with its key, Usenet is the app's own page: its folders, then its news servers
  // (with Test) and categories on the shared parts. Without the key, the provider's server form below, as the set-ups ask.
  if (partsOf(root)?.includes("dl-usenet") && d.usenet.id) {
    const ov = await api(`/api/shared/${encodeURIComponent(d.usenet.id)}`).catch(() => null);
    if (ov?.ready) {
      await appSettingsPage(root, d.usenet.id, "folders", d.usenet.app);
      const shared = $("#usenet-shared");  // in the page from the start, so its sections join the page's tabs
      shared.setAttribute("aria-busy", "true");
      await drawSharedPages(shared, d.usenet.id);
      return;
    }
  }
  const words = await setupWords();
  const parts = [];
  if (d.vpn.on) {
    const provider = el("input", { class: "input", value: d.vpn.provider, spellcheck: "false", autocomplete: "off", id: "dl-vpn-provider" });
    const type = el("select", { class: "select", id: "dl-vpn-type" }, [["wireguard", "WireGuard"], ["openvpn", "OpenVPN"]].map(([v, t]) => el("option", { value: v, text: t, selected: d.vpn.type === v })));
    const key = el("input", { class: "input", type: "password", autocomplete: "off", id: "dl-vpn-key" });
    const address = el("input", { class: "input", autocomplete: "off", placeholder: "ends with /32", id: "dl-vpn-address" });
    const user = el("input", { class: "input", autocomplete: "off", id: "dl-vpn-user" });
    const password = el("input", { class: "input", type: "password", autocomplete: "current-password", id: "dl-vpn-pw" });
    // Only the fields for the chosen connection, as in the set-ups.
    const addressField = field("WireGuard address", address, { hint: "Only when it changed; leave it empty to keep it." });
    const userField = field("OpenVPN user name", user, { hint: "Leave it empty to keep the one there is." });
    const showType = () => { addressField.hidden = type.value !== "wireguard"; userField.hidden = type.value !== "openvpn"; };
    type.addEventListener("change", showType);
    showType();
    const save = el("button", { type: "button", class: "btn btn--primary" }, "Save and restart the VPN");
    const said = el("div", { "aria-live": "polite" });
    save.addEventListener("click", async () => {
      if (!password.value) { setError(password, NEED_PASSWORD); password.focus(); return; }
      save.disabled = true;
      const vpn = { provider: provider.value.trim().toLowerCase(), type: type.value };
      if (type.value === "wireguard") Object.assign(vpn, { wireguard_private_key: key.value.trim(), wireguard_addresses: address.value.trim() });
      else Object.assign(vpn, { openvpn_user: user.value.trim(), openvpn_password: key.value.trim() });
      try {
        const r = await api("/api/downloads/vpn", { method: "POST", body: { password: password.value, vpn } });
        password.value = ""; key.value = "";
        said.replaceChildren(notice("success", "Saved", r.said), ...(r.command ? [el("pre", { class: "code-block", text: r.command })] : []));
      } catch (e) { said.replaceChildren(notice("danger", "Not saved", e.message)); }
      finally { save.disabled = false; }
    });
    parts.push(section("dl-vpn", "VPN", "Downloads go through your VPN, so your internet provider can tell only that you use a VPN.",
      el("div", { class: "form-stack" },
        field("VPN provider", provider, { hint: "As Gluetun's list writes it, such as surfshark or protonvpn." }), field("Connection", type),
        field(d.vpn.has_secret ? "New WireGuard key or OpenVPN password" : "WireGuard key or OpenVPN password", key, { hint: d.vpn.has_secret ? "Leave it empty to keep the one there is." : "" }),
        addressField, userField,
        field("Your Starboard password", password, { required: true, hint: "Saving restarts the VPN, and the apps that go through it, for a moment." })),
      el("div", { class: "actions" }, save), said, vpnRunBlock(), d.vpn.location ? vpnLocationBlock(d) : null, vpnRemoveBlock()));
  } else if (wants(root, "dl-vpn") && d.vpn.state?.installed && d.vpn.state?.downloads) {
    parts.push(await vpnAddSection(d));
  }
  if (d.usenet.app) {
    const w = words.usenet;
    const inputs = { host: el("input", { class: "input", id: "dl-u-host", autocomplete: "off", spellcheck: "false" }), ssl: el("input", { type: "checkbox", checked: true }),
      port: el("input", { class: "input", inputmode: "numeric", value: "563", id: "dl-u-port" }), username: el("input", { class: "input", id: "dl-u-user", autocomplete: "off" }),
      password: el("input", { class: "input", type: "password", id: "dl-u-pw", autocomplete: "new-password" }), connections: el("input", { class: "input", inputmode: "numeric", value: "8", id: "dl-u-conn" }) };
    const server = () => ({ host: inputs.host.value.trim(), ssl: inputs.ssl.checked, port: inputs.port.value.trim(), username: inputs.username.value.trim(),
      password: inputs.password.value, connections: inputs.connections.value.trim() });
    const said = el("div", { "aria-live": "polite" });
    const test = el("button", { type: "button", class: "btn" }, w.test);
    test.addEventListener("click", async () => {
      said.replaceChildren(el("p", { class: "small muted", text: "Testing…" }));
      const r = await api("/api/setup/test-usenet", { method: "POST", body: { server: server() } });
      said.replaceChildren(r.ok ? notice("success", "It works", r.message) : notice("danger", "It did not work", r.message));
    });
    const add = el("button", { type: "button", class: "btn btn--primary" }, `Add it to ${d.usenet.app}`);
    add.addEventListener("click", async () => {
      add.disabled = true;
      try { said.replaceChildren(notice("success", "Saved", (await api("/api/downloads/usenet", { method: "POST", body: { server: server() } })).said)); }
      catch (e) { said.replaceChildren(notice("danger", "Not saved", e.message)); }
      finally { add.disabled = false; }
    });
    parts.push(section("dl-usenet", "Usenet provider", `${d.usenet.app} downloads from your Usenet provider's server.`,
      el("p", { class: "small", text: d.usenet.servers.length ? `In ${d.usenet.app} now: ${d.usenet.servers.join(", ")}.` : `${d.usenet.app} has no server yet.` }),
      el("div", { class: "form-stack" }, el("p", { class: "small muted", text: w.server_intro }),
        field(w.host, inputs.host, { hint: w.host_hint }), el("label", { class: "check" }, inputs.ssl, el("span", { text: w.ssl })),
        field(w.port, inputs.port, { hint: w.port_hint }), field(w.username, inputs.username), field(w.password, inputs.password),
        field(w.connections, inputs.connections, { hint: w.connections_hint })),
      el("div", { class: "actions" }, add, test), said));
  }
  if (wants(root, "dl-hours")) parts.push(downloadHoursSection("dl-hours"));
  const yourInstall = el("a", { href: "/settings-install.html", text: "Settings, Your install" });
  if (!d.vpn.on && d.vpn.state?.downloads) { /* the VPN section says it: No VPN, with Add a VPN */ }
  else if (!d.vpn.on && wants(root, "dl-vpn") && partsOf(root)) parts.unshift(notice("info", "No VPN yet", el("span", {}, "Your install has no VPN. Add one in ", yourInstall, ".")));
  else if (!d.usenet.app && wants(root, "dl-usenet") && partsOf(root)) parts.unshift(notice("info", "No Usenet app yet", el("span", {}, "Your install has no Usenet app. Add one in ", yourInstall, ".")));
  else if (!d.vpn.on && !d.usenet.app && !d.vpn.state?.downloads) parts.unshift(notice("info", "Nothing to set here yet", "Your install has no VPN and no Usenet app. Add them in Settings, Your install."));
  root.replaceChildren(...onlyParts(root, parts));
  root.removeAttribute("aria-busy");
}

// DASH-440: an install without a VPN adds one here, with the details the set-ups ask for and the same checks. Starboard
// adds Gluetun, moves the download apps behind it, and points Reelix at them; nothing is sent until Add the VPN.
async function vpnAddSection(d) {
  const w = (await setupWords()).novpn;
  let providers = [];
  try { providers = (await (await fetch("/vpn-providers.json", { cache: "no-cache" })).json()).providers || []; } catch { /* typed instead */ }
  const provider = el("select", { class: "select", id: "dl-vpn-add-provider" }, el("option", { value: "", text: "Choose your VPN provider" }),
    providers.map((v) => el("option", { value: v.id, text: v.name })), el("option", { value: "other", text: "Another one that Gluetun supports" }));
  const other = el("input", { class: "input", id: "dl-vpn-add-other", autocomplete: "off", spellcheck: "false" });
  const otherField = field("Its name, as Gluetun's list writes it", other, { hint: "Enter it in lower case, such as mullvad." });
  const type = el("select", { class: "select", id: "dl-vpn-add-type" }, [["wireguard", "WireGuard"], ["openvpn", "OpenVPN"]].map(([v, t]) => el("option", { value: v, text: t })));
  const inputs = {
    wireguard_private_key: el("input", { class: "input", type: "password", autocomplete: "off", id: "dl-vpn-add-key" }),
    wireguard_addresses: el("input", { class: "input", autocomplete: "off", placeholder: "ends with /32", id: "dl-vpn-add-address" }),
    openvpn_user: el("input", { class: "input", autocomplete: "off", id: "dl-vpn-add-user" }),
    openvpn_password: el("input", { class: "input", type: "password", autocomplete: "off", id: "dl-vpn-add-ovpn" }),
  };
  const countries = el("input", { class: "input", placeholder: "such as Netherlands", id: "dl-vpn-add-countries" });
  const password = el("input", { class: "input", type: "password", autocomplete: "current-password", id: "dl-vpn-add-pw" });
  const wg = el("div", { class: "form-stack" },
    field("WireGuard private key", inputs.wireguard_private_key, { required: true, hint: "On your provider's site, make a WireGuard configuration. Copy the PrivateKey line." }),
    field("WireGuard address", inputs.wireguard_addresses, { required: true, hint: "The Address line from the same configuration, ending /32." }));
  const ovpn = el("div", { class: "form-stack" },
    field("OpenVPN user name", inputs.openvpn_user, { required: true, hint: "Your provider's OpenVPN or service user name." }),
    field("OpenVPN password", inputs.openvpn_password, { required: true }));
  const show = () => { otherField.hidden = provider.value !== "other"; wg.hidden = type.value !== "wireguard"; ovpn.hidden = type.value !== "openvpn"; };
  provider.addEventListener("change", show);
  type.addEventListener("change", show);
  show();
  const form = el("div", { class: "form-stack", id: "dl-vpn-add", hidden: true },
    field("VPN provider", provider, { required: true }), otherField, field("Connection", type, { hint: "WireGuard is quicker and simpler. Use OpenVPN only if your provider has no WireGuard." }),
    wg, ovpn, field("Countries", countries, { hint: "Optional. A nearby country is fastest." }),
    field("Your Starboard password", password, { required: true, hint: "Adding the VPN restarts the download apps behind it, for a moment." }),
    el("p", { class: "small muted", text: "These go in the .env file on this computer only, never in Starboard's settings or its logs." }));
  const said = el("div", { "aria-live": "polite" });
  const add = el("button", { type: "button", class: "btn btn--primary", "aria-expanded": "false", "aria-controls": "dl-vpn-add" }, icon("shield-check"), w.add);
  add.addEventListener("click", async () => {
    if (form.hidden) {
      form.hidden = false;
      add.setAttribute("aria-expanded", "true");
      add.lastChild.textContent = "Add the VPN";
      provider.focus();
      return;
    }
    [provider, other, password, ...Object.values(inputs)].forEach((c) => setError(c, ""));
    const p = provider.value === "other" ? other.value.trim().toLowerCase() : provider.value;
    if (!provider.value) { setError(provider, "Choose your VPN provider"); provider.focus(); return; }
    if (!/^[a-z0-9 _-]{2,40}$/.test(p)) { setError(other, "Enter your VPN provider's name, such as mullvad"); other.focus(); return; }
    const need = type.value === "wireguard" ? ["wireguard_private_key", "wireguard_addresses"] : ["openvpn_user", "openvpn_password"];
    for (const k of need) if (!inputs[k].value.trim()) { setError(inputs[k], "Enter this from your VPN provider"); inputs[k].focus(); return; }
    if (type.value === "wireguard" && !/\/\d{1,3}$/.test(inputs.wireguard_addresses.value.trim())) { setError(inputs.wireguard_addresses, "Enter the address with its /32 at the end"); inputs.wireguard_addresses.focus(); return; }
    if (!password.value) { setError(password, NEED_PASSWORD); password.focus(); return; }
    add.disabled = true;
    const vpn = { provider: p, type: type.value, countries: countries.value.trim(), ...Object.fromEntries(need.map((k) => [k, inputs[k].value.trim()])) };
    try {
      const r = await api("/api/downloads/vpn", { method: "POST", body: { password: password.value, vpn } });
      password.value = ""; Object.values(inputs).forEach((i) => { i.value = ""; });
      said.replaceChildren(notice("success", "VPN added", r.said), ...(r.command ? [el("pre", { class: "code-block", text: r.command })] : []));
    } catch (e) { said.replaceChildren(notice("danger", "Not added", e.message)); }
    finally { add.disabled = false; }
  });
  return section("dl-vpn", "VPN", "No VPN: downloads use your home internet address.", headChip("No VPN", "muted"),
    el("p", { class: "small", text: w.reminder }),
    el("p", { class: "small muted", text: "Adding one installs Gluetun, sends qBittorrent and the Usenet app through it, and points Reelix at them. The VPN is recommended." }),
    form, el("div", { class: "actions" }, add), said);
}

// Location (DASH-678): where the VPN connects to. Gluetun picks a server from the country, city or region it is told,
// out of the list built into it; it has no way to change that while it runs, so a change starts it again, and the apps
// behind it. The list and the search for the quickest place are asked for only when Choose a location is pressed, never
// when this page opens. Progress is said in one polite status, asked every 3 seconds only while the change happens.
const sleepFor = (ms) => new Promise((res) => setTimeout(res, ms));

function vpnLocationBlock(d) {
  const heading = el("h3", { id: "dl-vpn-loc-h", text: "Location" });
  const nowText = el("span", { id: "dl-vpn-now" });
  const showNow = (place) => { nowText.textContent = place ? `Location now: ${place}.` : "No location chosen: your VPN provider picks the server."; };
  showNow(d.vpn.place);
  const status = el("div", { class: "stack-2", id: "dl-vpn-loc-status", role: "status", "aria-live": "polite" });
  const body = el("div", { class: "form-stack", id: "dl-vpn-loc-body", hidden: true });
  const open = el("button", { type: "button", class: "btn", "aria-expanded": "false", "aria-controls": "dl-vpn-loc-body" }, icon("globe"), "Choose a location");
  let loaded = false;
  open.addEventListener("click", async () => {
    const show = body.hidden;
    body.hidden = !show;
    open.setAttribute("aria-expanded", String(show));
    if (!show || loaded) return;
    loaded = true;
    status.replaceChildren(el("p", { class: "small muted", text: "Getting the list of places from the VPN app…" }));
    let r;
    try { r = await api("/api/downloads/vpn/locations"); } catch (e) { loaded = false; status.replaceChildren(notice("danger", "Could not get the list", e.message)); return; }
    status.replaceChildren();
    if (!r.supported) { body.replaceChildren(el("p", { class: "small muted", text: `The location cannot be changed here. ${r.reason}.` })); return; }
    body.replaceChildren(...vpnLocationForm(r, { status, showNow }));
  });
  return el("div", { class: "stack-2 vpn-location", role: "group", "aria-labelledby": "dl-vpn-loc-h" }, heading,
    el("p", { class: "small muted" }, nowText), el("div", { class: "actions" }, open), body, status);
}

function vpnLocationForm(r, { status, showNow }) {
  const label = (o) => (o.city ? `${o.city}${o.group ? `, ${o.group}` : ""}` : o.group);
  const select = el("select", { class: "select", id: "dl-vpn-loc" });
  const named = r.selected && (r.selected.group || r.selected.city) ? label(r.selected) : r.now;
  select.append(el("option", { value: "keep", text: `${named || "No place chosen"} (now)` }));
  if (named) select.append(el("option", { value: "any", text: "Any place: the provider picks" }));
  const groups = new Map();
  for (const o of r.options) { if (!groups.has(o.group)) groups.set(o.group, []); groups.get(o.group).push(o); }
  for (const [group, list] of groups) {
    const host = group ? select.appendChild(el("optgroup", { label: group })) : select;
    for (const o of list) host.append(el("option", { value: JSON.stringify([o.group, o.city]), text: o.city ? o.city : `All of ${group}` }));
  }
  const best = el("button", { type: "button", class: "btn", id: "dl-vpn-best" }, icon("zap"), "Find best connection");
  const found = el("div", { class: "stack-2", id: "dl-vpn-best-out" });
  const password = el("input", { class: "input", type: "password", autocomplete: "current-password", id: "dl-vpn-loc-pw" });
  const apply = el("button", { type: "button", class: "btn btn--primary", id: "dl-vpn-loc-apply" }, "Change location");
  const pick = (g, c) => {
    select.value = JSON.stringify([g, c]);
    select.focus();
    say(`${label({ group: g, city: c })} is chosen in the list. Change location applies it.`);
  };
  const say = (text) => status.replaceChildren(el("p", { class: "small", text }));

  best.addEventListener("click", async () => {
    best.setAttribute("aria-disabled", "true");
    found.replaceChildren();
    say("Finding the quickest place. This takes up to 20 seconds.");
    try {
      const b = await api("/api/downloads/vpn/best", { method: "POST", body: {} });
      if (!b.measured) { status.replaceChildren(notice("info", "Could not measure", `${b.reason}. Choose a place from the list.`)); return; }
      if (!b.best.length) { status.replaceChildren(notice("info", "No answers", `None of ${b.asked} servers answered, so none is quicker than another. Many providers ignore these checks. Choose a place from the list.`)); return; }
      const top = b.best[0];
      say(`Quickest to reach: ${label(top)}, ${top.ms} milliseconds. ${b.answered} of ${b.asked} servers answered.`);
      found.replaceChildren(el("p", { class: "small muted", text: "This is how quickly each VPN server answers from this server. It is not how fast downloads will be, and your provider may have a better server that does not answer." }),
        el("ol", { class: "rows" }, b.best.map((o) => {
          const use = el("button", { type: "button", class: "btn btn--compact" }, "Choose this", el("span", { class: "visually-hidden", text: ` place: ${label(o)}` }));
          use.addEventListener("click", () => pick(o.group, o.city));
          return el("li", { class: "row row--no-lead" }, el("div", {}, el("div", { class: "row__title", text: label(o) }), el("div", { class: "row__meta num", text: `${o.ms} ms` })), el("div", { class: "row__side" }, use));
        })));
    } catch (e) { status.replaceChildren(notice("danger", "Could not find the quickest place", e.message)); }
    finally { best.removeAttribute("aria-disabled"); }
  });

  apply.addEventListener("click", async () => {
    setError(select, ""); setError(password, "");
    if (select.value === "keep") { setError(select, "Choose a different place from the one now"); select.focus(); return; }
    if (!password.value) { setError(password, NEED_PASSWORD); password.focus(); return; }
    const [group, city] = select.value === "any" ? ["", ""] : JSON.parse(select.value);
    const where = select.value === "any" ? "any place" : label({ group, city });
    const words = [`The VPN will connect to ${where}.`,
      "To do this the VPN restarts, and so do the apps that download through it. Downloads stop for about a minute, then carry on.",
      ...(r.port_forwarding ? ["Not every server supports port forwarding, so the forwarded port may change."] : [])];
    if (!(await confirmDialog({ title: "Restart the VPN to change its location?", alert: true, confirm: "Restart and change location", cancel: "Cancel",
      message: words.map((t) => el("p", { text: t })) }))) return;
    apply.setAttribute("aria-disabled", "true");
    try {
      const out = await api("/api/downloads/vpn/location", { method: "POST", body: { password: password.value, understood: true, group, city } });
      password.value = "";
      showNow(select.value === "any" ? "" : label({ group, city }));
      if (out.command) { status.replaceChildren(notice("success", "Saved", out.said), el("pre", { class: "code-block", text: out.command })); return; }
      await vpnFollowChange(status, where);
    } catch (e) { status.replaceChildren(notice("danger", "Not changed", e.message)); }
    finally { apply.removeAttribute("aria-disabled"); }
  });
  return [field("Location", select, { hint: "From the list your VPN app has for your provider." }),
    el("div", { class: "actions" }, best), found,
    field("Your Starboard password", password, { required: true, hint: "Changing the location restarts the VPN and the apps behind it." }),
    el("div", { class: "actions" }, apply)];
}

// After a location change: first the apps start again (the job Starboard keeps), then wait until the VPN says it is
// connected. One small request every 3 seconds, for up to 4 minutes, and only now. Each step is said in the polite status.
async function vpnFollowChange(status, where) {
  const say = (text) => status.replaceChildren(el("p", { class: "small", text }));
  const until = Date.now() + 240000;
  say("Saved. Restarting the VPN and the apps behind it. Downloads wait until it is back.");
  for (;;) {
    await sleepFor(3000);
    const j = await api("/api/stack/job").catch(() => ({}));
    if (j.finished) {
      if (j.ok === false) { status.replaceChildren(notice("danger", "The apps did not all start", "The details follow. Your old place is not restored: choose one again, or start the apps from the dashboard."), el("pre", { class: "code-block", text: j.log || "" })); return; }
      break;
    }
    if (Date.now() > until) { status.replaceChildren(notice("warning", "Still restarting", "This is taking longer than usual. The dashboard shows when the VPN is connected.")); return; }
  }
  say("The VPN has restarted. Waiting for it to connect.");
  while (Date.now() < until) {
    await sleepFor(3000);
    const t = await api("/api/transfer?fresh=1").catch(() => null);
    const v = t?.vpn?.[0];
    if (v?.state === "connected" || (v?.running && !v.state)) {
      const at = [v.city, v.country].filter(Boolean).join(", ");
      status.replaceChildren(notice("success", "Connected", at ? `The VPN is connected to ${at}.` : `The VPN is connected. It does not say where, but you asked for ${where}.`));
      return;
    }
  }
  status.replaceChildren(notice("warning", "Not connected yet", "The VPN has not connected after four minutes. Check the VPN card on the dashboard, and System, Logs for Gluetun."));
}

// Remove the VPN (DASH-440): the same warning as the set-ups, then Gluetun goes and the download apps run on their
// own network with their own ports. Cancel is the default.
// Start and stop the VPN (DASH-861). Stopping is a kill switch: the apps behind the VPN have no internet until it starts
// again, so it asks first and needs the password; the server holds both rules. Gluetun is asked once when the page opens
// and after each press, never on a timer. What changed is said in words, read back from Gluetun.
function vpnRunBlock() {
  const status = el("p", { class: "small", role: "status", id: "dl-vpn-run-status", text: "Asking Gluetun…" });
  const button = el("button", { type: "button", class: "btn", id: "dl-vpn-run", hidden: true });
  let running = null;
  const show = (r) => {
    running = r.running;
    status.textContent = r.said || `${r.words}.`;
    button.replaceChildren(icon(running ? "power" : "play"), running ? "Stop the VPN" : "Start the VPN");
    button.className = running ? "btn btn--danger" : "btn";
    button.hidden = false;
  };
  api("/api/downloads/vpn/run").then(show).catch((e) => { status.textContent = e.message; });
  button.addEventListener("click", async () => {
    const body = { run: !running };
    if (running) {
      if (!(await confirmDialog({ title: "Stop the VPN?", confirm: "Stop the VPN", danger: true, careful: true,
        message: "The apps that go through the VPN, such as qBittorrent, have no internet until you start it again. They never use your own address instead." }))) { button.focus(); return; }
      const pw = passwordInput("dl-vpn-run-pw");
      if (!(await confirmDialog({ title: NEED_PASSWORD, confirm: "Continue", message: "Stopping the VPN needs your password again. Starboard checks it and keeps nothing.", fields: [passwordField(pw)] })) || !pw.value) { button.focus(); return; }
      Object.assign(body, { confirmed: true, password: pw.value });
    }
    button.disabled = true;
    status.textContent = running ? "Stopping the VPN…" : "Starting the VPN…";
    try { show(await api("/api/downloads/vpn/run", { method: "POST", body })); }  // the status line is the live region
    catch (e) { status.textContent = e.message; }
    finally { button.disabled = false; button.focus(); }
  });
  return el("div", { class: "stack-2 vpn-run" }, el("h3", { id: "dl-vpn-run-h", text: "Start and stop" }),
    el("p", { class: "small muted", text: "Stop the VPN to stop every download that goes through it at once. Start it again here." }), status,
    el("div", { class: "actions" }, button));
}

function vpnRemoveBlock() {
  const password = el("input", { class: "input", type: "password", autocomplete: "current-password", id: "dl-vpn-remove-pw" });
  const said = el("div", { "aria-live": "polite" });
  const remove = el("button", { type: "button", class: "btn btn--danger", "aria-haspopup": "dialog" }, "Remove the VPN");
  remove.addEventListener("click", async () => {
    setError(password, "");
    if (!password.value) { setError(password, NEED_PASSWORD); password.focus(); return; }
    const w = (await setupWords()).novpn;
    if (!(await noVpnWarning({ title: w.remove_title, confirm: w.remove_confirm }))) return;
    remove.disabled = true;
    try {
      const r = await api("/api/downloads/vpn/remove", { method: "POST", body: { password: password.value, understood: true } });
      password.value = "";
      said.replaceChildren(notice("success", "VPN removed", r.said), ...(r.command ? [el("pre", { class: "code-block", text: r.command })] : []));
    } catch (e) { said.replaceChildren(notice("danger", "Not removed", e.message)); }
    finally { remove.disabled = false; }
  });
  return el("div", { class: "stack-2 vpn-remove" }, el("h3", { id: "dl-vpn-remove-h", text: "Remove the VPN" }),
    el("p", { class: "small muted", text: "Downloads would then use your home internet address. Not recommended." }),
    el("div", { class: "form-stack" }, field("Your Starboard password", password, { required: true })),
    el("div", { class: "actions" }, remove), said);
}


// Speed limits (DASH-578): qBittorrent's and NZBGet's limits, set here so nobody has to use their own pages. A number
// applies when you leave it and says "Saved" beside itself (Settings pattern 2); the switch applies at once. The page
// asks each app once when it opens and again only when a person changes something.
const SPEED_HINT = "Kilobytes a second. 0 means no limit. 1,000 is about 1 megabyte a second, enough for one film in HD to stream.";

function speedNumber(row, key, label, id) {
  const input = el("input", { class: "input", id, type: "number", min: "0", step: "1", value: String(row[key]) });
  let was = input.value;
  input.addEventListener("change", async () => {
    setError(input, "");
    if (input.value.trim() === "" || !/^\d+$/.test(input.value.trim())) {
      setError(input, "Give a whole number of kilobytes a second. 0 means no limit"); input.value = was; return;
    }
    try {
      const r = await api(`/api/speed-limits/${encodeURIComponent(row.id)}`, { method: "POST", body: { [key]: Number(input.value) } });
      was = input.value = String(r[key]);
      SharedComponents.savedHere(null, "Saved");
    } catch (e) { input.value = was; setError(input, e.message); }
  });
  return field(label, unitInput(input, "KB/s"), { hint: SPEED_HINT });
}

function speedSection(row) {
  const base = `dl-speed-${row.id}`;
  const parts = [speedNumber(row, "down", "Download limit", `${base}-down`)];
  if (row.kind === "torrent") {
    parts.push(speedNumber(row, "up", "Upload limit", `${base}-up`));
    const alt = el("input", { type: "checkbox", id: `${base}-alt` });
    alt.checked = !!row.alt;
    let was = alt.checked;
    alt.addEventListener("change", async () => {
      try {
        const r = await api(`/api/speed-limits/${encodeURIComponent(row.id)}`, { method: "POST", body: { alt: alt.checked } });
        was = alt.checked = !!r.alt;
        SharedComponents.savedHere(null, "Saved");
      } catch (e) { alt.checked = was; problem(e.message, alt); }
    });
    parts.push(switchRow("Use the alternative speed limits", "The second pair of limits you set in qBittorrent, often used for the daytime.", alt));
  }
  return section(base, row.name, row.kind === "torrent" ? "The limits for every torrent together." : "The limit for every download together.",
    el("div", { class: "form-stack" }, ...parts));
}

async function speedLimitsPage(root) {
  let d;
  try { d = await api("/api/speed-limits"); }
  catch (e) { root.replaceChildren(notice("danger", "Could not read the speed limits", e.message)); root.removeAttribute("aria-busy"); return; }
  const nodes = d.items.map(speedSection);
  for (const e of d.errors) nodes.push(notice("warning", `${e.name} did not answer`, `${e.message}. Check that it is running, then open this page again.`));
  if (!nodes.length) {
    nodes.push(notice("info", "No download app with a key yet",
      "Add qBittorrent or NZBGet, with its API key, in Manage apps. Its speed limits then appear here.",
      el("a", { class: "btn", href: "/settings.html", text: "Open Manage apps" })));
  }
  root.replaceChildren(...nodes);
  root.removeAttribute("aria-busy");
}

// A download app's own settings (DASH-861, batch A2), drawn by the shared settings renderer from its schema
// (starboard/settings_schemas/<app>.<page>.json); every change is written into the app and read back. The app's categories
// and its Version row are the shared parts below (data-shared-app). Folders are paths inside the app's container.
async function appSettingsPage(root, app, page, name) {
  let form;
  try { form = await schemaForm({ app, page, heading: 2, id: `dl-${app}`, folderApp: app, what: `change ${name}'s settings` }); }
  catch (e) {
    root.replaceChildren(notice("warning", `${name}'s settings could not be read`, `${e.message}. Check that it is running and has its API key in Manage apps, then open this page again.`,
      el("a", { class: "btn", href: "/settings.html", text: "Open Manage apps" })));
    root.removeAttribute("aria-busy");
    return;
  }
  root.replaceChildren(form);
  root.removeAttribute("aria-busy");
}
