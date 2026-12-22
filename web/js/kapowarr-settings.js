// Settings, Apps, Kapowarr (DASH-863): Kapowarr's Comic Vine API key and its download app, drawn by the shared settings
// renderer from Kapowarr's schema (settings-schema.js, starboard/settings_schemas/kapowarr.comics.json). The key is a
// secret, so saving it asks for Starboard's password; Kapowarr checks it with Comic Vine and keeps it. Nothing is read
// from Kapowarr until this page opens, and nothing runs at rest.

async function startKapowarr() {
  const box = $("#kapowarr-sections");
  try {
    const form = await schemaForm({ app: "kapowarr", page: "comics", heading: 2, id: "kp", what: "change Kapowarr",
      onSaved: (out) => { if (out.done?.length) SharedComponents.say(out.done.join(". ")); } });
    box.replaceChildren(form);
  } catch (e) {
    box.replaceChildren(section("kp-none", "Kapowarr", null, notice(e.status === 404 ? "info" : "warning",
      e.status === 404 ? "Kapowarr is not ready here" : "Kapowarr did not answer", e.message,
      e.status === 404 ? el("a", { class: "btn", href: "/settings-install.html" }, "Your install") : null)));
  } finally { box.removeAttribute("aria-busy"); }
}
