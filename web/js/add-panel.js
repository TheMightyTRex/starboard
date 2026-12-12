// The Add slide-out (moved here 12 November 2026 so Search and Discover share it): quality, folder and, for books,
// ebook or audiobook; Follow for a radio show. r is a lookup row: {kind, key, title, year, detail, image, overview}.
// Media types (DASH-756, DASH-757, 12 December 2026): the slide-out, its button and the toast name the type and the
// place it goes, and a same name of another type in the results is said, with Add the artist instead.

// What each type is called, its icon, where it goes and what Reelix then wants. Search's tags and groups use it too.
const MEDIA_TYPE = {
  films: { one: "film", tag: "Film", group: "Films", many: "films", icon: "film", place: "Films", page: "library-films.html",
    note: "Adds to Films.", finds: "a video file", wants: "One film. It appears on Wanted, Films until it is found.", arrives: "It appears in Films" },
  tv: { one: "series", tag: "Series", group: "Series", many: "series", icon: "tv", place: "TV", page: "library-tv.html",
    note: "Adds to TV.", finds: "a video file for each episode", wants: "Every episode, old and new. Episodes appear on Wanted, TV until they are found.", arrives: "Its episodes appear in TV" },
  music: { one: "artist", tag: "Music artist", group: "Music artists", many: "music artists", icon: "mic", place: "Music", page: "library-music.html",
    note: "Adds to Music.", finds: "the audio files of every album", wants: "Every album by this artist, old and new. Albums appear on Wanted, Music.", arrives: "Albums appear in Music and on Wanted, Music" },
  books: { one: "book", tag: "Book", group: "Books and audiobooks", many: "books and audiobooks", icon: "book-open", place: "Books", page: "library-books.html",
    note: "Adds to Books, Audiobooks or both.", finds: "an ebook or audiobook file", wants: "This book as an ebook, an audiobook or both. It appears on Wanted, Books or Wanted, Audiobooks until it is found.", arrives: "It appears there" },
  audiobooks: { one: "audiobook", tag: "Audiobook", group: "Audiobooks", many: "audiobooks", icon: "headphones", place: "Audiobooks", page: "library-audiobooks.html",
    note: "Adds to Audiobooks.", finds: "an audiobook file", wants: "This audiobook. It appears on Wanted, Audiobooks until it is found.", arrives: "It appears in Audiobooks" },
  radio: { one: "radio show", tag: "Radio show", group: "Radio shows", many: "radio shows", icon: "radio", place: "Radio", page: "library-radio.html",
    note: "Follows in Radio.", finds: "the episodes you choose", wants: "The episodes you choose in Get. They appear in Radio as they are found.", arrives: "Its episodes appear in Radio" },
};
const mediaType = (kind) => MEDIA_TYPE[kind] || MEDIA_TYPE.films;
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
  const ids = { p: "add-profile", f: "add-folder", s: "add-search", e: "add-error", fe: "add-ebook", fa: "add-audiobook", fo: "add-follow" };
  const profile = el("select", { class: "select", id: ids.p }, el("option", { text: "Loading…" }));
  const folder = el("select", { class: "select", id: ids.f }, el("option", { text: "Loading…" }));
  const search = el("input", { type: "checkbox", id: ids.s, checked: true });
  const ebook = el("input", { type: "checkbox", id: ids.fe, checked: !r.audiobook });  // Discover, Audiobooks: audiobook only
  const audio = el("input", { type: "checkbox", id: ids.fa, checked: true });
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
  const placeChanged = () => { submitText.textContent = submitWords(); goesTo.textContent = `Library, ${place()}`; };
  ebook.addEventListener("change", placeChanged);
  audio.addEventListener("change", placeChanged);
  const fields = radio
    ? [el("div", { class: "field" }, el("label", { for: ids.fo, text: "Get" }), follow)]
    : [el("div", { class: "field" }, el("label", { for: ids.p, text: "Quality" }), profile),
      el("div", { class: "field" }, el("label", { for: ids.f, text: "Folder" }), folder),
      r.kind === "books" ? el("fieldset", {}, el("legend", { text: "Get it as" }),
        el("label", { class: "check", for: ids.fe }, ebook, el("span", { class: "check__text", text: "Ebook" })),
        el("label", { class: "check", for: ids.fa }, audio, el("span", { class: "check__text", text: "Audiobook" }))) : null,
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
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    error.textContent = "";
    const options = radio ? { follow: follow.value } : {
      profile_id: Number(profile.value) || null, folder_id: Number(folder.value) || null, search: search.checked,
      formats: [ebook.checked ? "ebook" : "", audio.checked ? "audiobook" : ""].filter(Boolean),
    };
    if (r.kind === "books" && !options.formats.length) { error.textContent = "Choose ebook, audiobook or both"; submit.disabled = false; return; }
    try {
      const where = place();
      await api("/api/library/add", { method: "POST", body: { kind: r.kind, key: r.key, options } });
      panel.close();
      r.added = true;  // Search's filters draw the row again: it stays Added (DASH-301)
      const added = chip(radio ? "Following in Radio" : `Added to ${where}`, "success");
      button.replaceWith(added);
      // The toast names the type and the place, with a way to open it.
      const page = r.kind === "books" && where === "Audiobooks" ? MEDIA_TYPE.audiobooks.page : t.page;
      toast(radio ? `Following the radio show ${r.title} in Radio` : `Added the ${t.one} ${r.title} to ${where}`,
        { detail: `${r.kind === "books" ? `It appears in ${where}` : t.arrives} within a few minutes.`,
          action: { label: `Open ${where === "Books and Audiobooks" ? "Books" : where}`, run: () => location.assign(`/${page}`) } });
      added.closest("li")?.querySelector("h4")?.setAttribute("tabindex", "-1");
      added.closest("li")?.querySelector("h4")?.focus();
    } catch (e) {
      error.textContent = e.message;
      submit.disabled = false;
    }
  });
  if (!radio) {
    api(`/api/library/add-options?kind=${r.kind}`).then((o) => {
      profile.replaceChildren(...o.profiles.map((p) => el("option", { value: p.id, text: p.name })));
      folder.replaceChildren(...o.folders.map((f) => el("option", { value: f.id, text: f.free ? `${f.path} (${formatBytes(f.free)} free)` : f.path })));
      if (!o.folders.length) { error.textContent = `Reelix has no folder for ${t.many} yet. Add one in Settings, Reelix.`; return; }
      submit.disabled = false;
    }).catch((e) => { error.textContent = e.message; });
  }
  return panel;
}
