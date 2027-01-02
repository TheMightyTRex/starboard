// The Add slide-out (moved here 12 November 2026 so Search and Discover share it): quality, folder and, for books,
// ebook or audiobook; Follow for a radio show. r is a lookup row: {kind, key, title, year, detail, image, overview}.
// Media types (DASH-756, DASH-757, 12 December 2026): the slide-out, its button and the toast name the type and the
// place it goes, and a same name of another type in the results is said, with Add the artist instead.

// What each type is called, its icon, where it goes and what Reelix then wants: media-types.js (DASH-836), the one list.
const withArticle = (words) => `${/^[aeiou]/i.test(words) ? "an" : "a"} ${words}`;

// The media type tag: the type's icon and word (design system part media-types).
function typeTag(kind) {
  const t = mediaType(kind);
  return el("span", { class: "tag tag--type" }, icon(t.icon, 14), t.tag);
}

function smallCover(src, title, className = "cover cover--result") {
  const box = el("div", { class: className, "aria-hidden": "true" });
  if (src) {
    const img = el("img", { src, alt: "", loading: "lazy", decoding: "async" });
    img.addEventListener("error", () => img.replaceWith(el("span", { class: "lib-cover-title", text: title })), { once: true });
    box.append(img);
  } else box.append(el("span", { class: "lib-cover-title", text: title }));
  return box;
}

// opts.other: a result of another type with the same name ({ item, opener }), offered as "Add the artist instead".
function addPanel(r, button, opts = {}) {
  const radio = r.kind === "radio";
  const kind = r.kind === "books" && r.audiobook ? "audiobooks" : r.kind;
  const t = mediaType(kind);
  const ids = { p: "add-profile", f: "add-folder", ap: "add-audio-profile", af: "add-audio-folder", say: "add-say", s: "add-search", e: "add-error", fe: "add-ebook", fa: "add-audiobook", fo: "add-follow" };
  const profile = el("select", { class: "select", id: ids.p }, el("option", { text: "Loading the profiles" }));
  const folder = el("select", { class: "select", id: ids.f }, el("option", { text: "Loading the folders" }));
  const audioProfile = el("select", { class: "select", id: ids.ap }, el("option", { text: "Loading the profiles" }));
  const audioFolder = el("select", { class: "select", id: ids.af }, el("option", { text: "Loading the folders" }));
  const search = el("input", { type: "checkbox", id: ids.s, checked: true });
  // Reelix may hold the book in one format already (r.have, DASH-1032): that tick is off and fixed, and only the other is added.
  const ebook = el("input", { type: "checkbox", id: ids.fe, checked: r.have ? r.have === "audiobook" : !r.audiobook, disabled: r.have === "ebook" });  // Discover, Audiobooks: audiobook only
  const audio = el("input", { type: "checkbox", id: ids.fa, checked: r.have ? r.have === "ebook" : true, disabled: r.have === "audiobook" });
  const follow = el("select", { class: "select", id: ids.fo }, el("option", { value: "all", text: "Every episode, old and new" }),
    el("option", { value: "from_now_on", text: "New episodes only" }));
  const error = el("p", { class: "field-error", id: ids.e, role: "alert" });
  // A book goes to Books, Audiobooks or both, as ticked; every other type has one place.
  const place = () => (r.kind !== "books" ? t.place
    : ebook.checked && audio.checked ? "Books and Audiobooks" : audio.checked && !ebook.checked ? "Audiobooks" : "Books");
  const submitWords = () => (radio ? "Follow the show in Radio" : `Add the ${t.one} to ${place()}`);
  const submitText = document.createTextNode(submitWords());
  const submit = el("button", { type: "submit", form: "add-form", class: "btn btn--primary", disabled: !radio }, icon(radio ? "radio" : "plus"), submitText);
  const goesTo = el("dd", { text: `Library, ${place()}` });
  const facts = el("dl", { class: "facts" }, el("dt", { text: "Goes to" }), goesTo, el("dt", { text: "Reelix wants" }), el("dd", { text: t.wants }));
  // A book has a quality and a folder for each format (DASH-1005): the ticks show the ebook's, the audiobook's or both, and a
  // status line says so for a screen reader. Focus stays on the tick that was changed.
  const books = r.kind === "books";
  const ebookLabel = el("label", { for: ids.p, text: "Quality" });
  const ebookFolderLabel = el("label", { for: ids.f, text: "Folder" });
  const audioLabel = el("label", { for: ids.ap, text: "Audiobook quality" });
  const audioFolderLabel = el("label", { for: ids.af, text: "Audiobook folder" });
  const ebookFields = [el("div", { class: "field" }, ebookLabel, profile), el("div", { class: "field" }, ebookFolderLabel, folder)];
  const audioFields = [el("div", { class: "field" }, audioLabel, audioProfile), el("div", { class: "field" }, audioFolderLabel, audioFolder)];
  const say = el("p", { class: "visually-hidden", id: ids.say, role: "status" });
  let loaded = null;
  const sync = (announce) => {
    const both = ebook.checked && audio.checked;
    ebookFields.forEach((f) => { f.hidden = books && !ebook.checked; });
    audioFields.forEach((f) => { f.hidden = !books || !audio.checked; });
    ebookLabel.textContent = both ? "Ebook quality" : "Quality";
    ebookFolderLabel.textContent = both ? "Ebook folder" : "Folder";
    audioLabel.textContent = both ? "Audiobook quality" : "Quality";
    audioFolderLabel.textContent = both ? "Audiobook folder" : "Folder";
    if (announce) say.textContent = both ? "Showing the quality and folder for the ebook and for the audiobook" : audio.checked ? "Showing the audiobook quality and folder" : ebook.checked ? "Showing the ebook quality and folder" : "Choose ebook, audiobook or both";
    if (!loaded) return;
    const missing = books ? [ebook.checked && !loaded.folders.length ? "ebooks" : "", audio.checked && !loaded.audio_folders.length ? "audiobooks" : ""].filter(Boolean) : (loaded.folders.length ? [] : [t.many]);
    error.textContent = missing.length ? `Reelix has no folder for ${missing.join(" or ")} yet. Add one in Settings, Reelix.` : "";
    submit.disabled = missing.length > 0;
  };
  const placeChanged = () => { submitText.textContent = submitWords(); goesTo.textContent = `Library, ${place()}`; sync(true); };
  ebook.addEventListener("change", placeChanged);
  audio.addEventListener("change", placeChanged);
  const fields = radio
    ? [el("div", { class: "field" }, el("label", { for: ids.fo, text: "Get" }), follow)]
    : [...ebookFields, ...(books ? audioFields : []),
      r.kind === "books" ? el("fieldset", {}, el("legend", { text: "Get it as" }),
        el("label", { class: "check", for: ids.fe }, ebook, el("span", { class: "check__text", text: "Ebook" })),
        el("label", { class: "check", for: ids.fa }, audio, el("span", { class: "check__text", text: "Audiobook" })), say) : null,
      el("label", { class: "check", for: ids.s }, search, el("span", { class: "check__text", text: "Start searching for it now" }))];
  const form = el("form", { id: "add-form", class: "media-panel-section", novalidate: true }, ...fields.filter(Boolean), error);
  // Another type with the same name in these results: say what this one is, and offer the other (DASH-757).
  const other = opts.other;
  let instead = null;
  if (other) {
    const o = mediaType(other.item.kind);
    instead = el("button", { type: "button", class: "btn" }, icon(o.icon), other.item.kind === "radio" ? "Follow the radio show instead" : `Add the ${o.one} instead`);
    instead.addEventListener("click", () => addPanel(other.item, other.opener?.isConnected ? other.opener : button));
  }
  const title = radio ? `Follow the radio show ${r.title}` : `Add the ${t.one} ${r.title}`;
  const panel = sidePanel({
    title, opener: button,
    body: [el("div", { class: "side-panel__lead" }, smallCover(r.image, r.title, "cover"),
      el("div", { class: "media-panel-lead__text" }, el("h3", { text: r.year ? `${r.title} (${r.year})` : r.title }),
        el("div", { class: "row__meta" }, typeTag(kind), r.detail || ""))),
    other ? notice("warning", `This is ${withArticle(t.tag.toLowerCase())}`,
      `It goes to ${t.place} and Reelix finds ${t.finds}. ${other.item.title} is also ${withArticle(mediaType(other.item.kind).tag.toLowerCase())} in these results.`, instead) : null,
    facts,
    r.overview ? el("p", { text: r.overview }) : null, form].filter(Boolean),
    foot: [submit, el("button", { type: "button", class: "btn btn--quiet", "data-closes": true, text: "Cancel" })],
  });
  let refused = null;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    submitText.textContent = "Adding";  // the state while Reelix answers (DASH-1030)
    form.setAttribute("aria-busy", "true");
    error.textContent = "";
    const options = radio ? { follow: follow.value, image: r.image, detail: r.detail } : {
      image: r.image, detail: r.detail, ...(r.have && r.library_id ? { book_id: r.library_id } : {}),
      profile_id: Number(profile.value) || null, folder_id: Number(folder.value) || null, search: search.checked,
      ...(books && audio.checked ? { audio_profile_id: Number(audioProfile.value) || null, audio_folder_id: Number(audioFolder.value) || null } : {}),
      formats: [ebook.checked ? "ebook" : "", audio.checked ? "audiobook" : ""].filter(Boolean),
    };
    if (r.kind === "books" && !options.formats.length) { error.textContent = "Choose ebook, audiobook or both"; submit.disabled = false; submitText.textContent = submitWords(); form.removeAttribute("aria-busy"); return; }
    try {
      const where = place();
      await api("/api/library/add", { method: "POST", body: { kind: r.kind, key: r.key, options } });
      panel.close();
      r.added = true;  // Search's filters draw the row again: it stays Added (DASH-301)
      const added = chip(radio ? "Following in Radio" : `Added to ${where}`, "success");
      button.replaceWith(added);
      // The toast names the type and the place, with a way to open it.
      const page = r.kind === "books" && where === "Audiobooks" ? mediaType("audiobooks").page : t.page;
      toast(radio ? `Following the radio show ${r.title} in Radio` : `Added the ${t.one} ${r.title} to ${where}`,
        { detail: radio ? "Its episodes appear in Radio as Reelix finds them." : `It shows in ${where === "Books and Audiobooks" ? "Books and in Audiobooks" : where} now, marked Waiting for Reelix until Reelix has it. Then it shows as Wanted until a file arrives.`,
          action: { label: `Open ${where === "Books and Audiobooks" ? "Books" : where}`, run: () => location.assign(`/${page}`) } });
      added.closest("li")?.querySelector("h4")?.setAttribute("tabindex", "-1");
      added.closest("li")?.querySelector("h4")?.focus();
    } catch (e) {
      // A refusal is said in a notice above the form, not only in the small line under it (DASH-1036).
      error.textContent = "";
      refused?.remove();
      refused = notice("warning", `Reelix could not add ${r.title}`, e.message);
      form.before(refused);
      refused.setAttribute("role", "alert");
      submit.disabled = false;
      submitText.textContent = submitWords();
      form.removeAttribute("aria-busy");
    }
  });
  sync(false);
  if (!radio) {
    api(`/api/library/add-options?kind=${r.kind}`).then((o) => {
      const opt = (p) => el("option", { value: p.id, text: p.name });
      const folderOpt = (f) => el("option", { value: f.id, text: f.free ? `${f.path} (${formatBytes(f.free)} free)` : f.path });
      profile.replaceChildren(...o.profiles.map(opt));
      folder.replaceChildren(...o.folders.map(folderOpt));
      audioProfile.replaceChildren(...(o.audio_profiles || []).map(opt));
      audioFolder.replaceChildren(...(o.audio_folders || []).map(folderOpt));
      loaded = { folders: o.folders, audio_folders: o.audio_folders || [] };
      sync(false);
    }).catch((e) => { error.textContent = e.message; });
  }
  return panel;
}
