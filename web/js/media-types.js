// Media types (DASH-836, 16 December 2026): the one list of Films, TV, Music, Radio, Books and Audiobooks that every page
// uses, and the way a plug-in's own type is told apart from them. The core block below is written from
// starboard/media-types.json by tools/media_types_sync.py (a test fails when they differ); a plug-in's types come from
// GET /api/media-types, asked once, and only by a page that meets a type it does not know.
/* CORE */
const MEDIA_CORE = [
  {"id": "films", "label": "Film", "plural": "Films", "area": "Films", "icon": "film", "page": "library-films.html", "wanted": "wanted-films.html", "one": "film", "many": "films", "group": "Films", "note": "Adds to Films.", "finds": "a video file", "wants": "One film. It appears on Wanted, Films until it is found.", "arrives": "It appears in Films", "capabilities": ["library", "discover", "search", "add", "wanted", "upcoming", "downloads", "site_search"]},
  {"id": "tv", "label": "Series", "plural": "Series", "area": "TV", "icon": "tv", "page": "library-tv.html", "wanted": "wanted-tv.html", "one": "series", "many": "series", "group": "Series", "note": "Adds to TV.", "finds": "a video file for each episode", "wants": "Every episode, old and new. Episodes appear on Wanted, TV until they are found.", "arrives": "Its episodes appear in TV", "capabilities": ["library", "discover", "search", "add", "wanted", "upcoming", "downloads", "site_search"]},
  {"id": "music", "label": "Music artist", "plural": "Music artists", "area": "Music", "icon": "mic", "page": "library-music.html", "wanted": "wanted-music.html", "one": "artist", "many": "music artists", "group": "Music artists", "note": "Adds to Music.", "finds": "the audio files of every album", "wants": "Every album by this artist, old and new. Albums appear on Wanted, Music.", "arrives": "Albums appear in Music and on Wanted, Music", "capabilities": ["library", "discover", "search", "add", "wanted", "upcoming", "downloads", "site_search"]},
  {"id": "radio", "label": "Radio show", "plural": "Radio shows", "area": "Radio", "icon": "radio", "page": "library-radio.html", "wanted": "", "one": "radio show", "many": "radio shows", "group": "Radio shows", "note": "Follows in Radio.", "finds": "the episodes you choose", "wants": "The episodes you choose in Get. They appear in Radio as they are found.", "arrives": "Its episodes appear in Radio", "capabilities": ["library", "discover", "search", "add", "upcoming", "downloads"]},
  {"id": "books", "label": "Book", "plural": "Books", "area": "Books", "icon": "book-open", "page": "library-books.html", "wanted": "wanted-books.html", "one": "book", "many": "books and audiobooks", "group": "Books and audiobooks", "note": "Adds to Books, Audiobooks or both.", "finds": "an ebook or audiobook file", "wants": "This book as an ebook, an audiobook or both. It appears on Wanted, Books or Wanted, Audiobooks until it is found.", "arrives": "It appears there", "capabilities": ["library", "discover", "search", "add", "wanted", "upcoming", "downloads", "site_search"]},
  {"id": "audiobooks", "label": "Audiobook", "plural": "Audiobooks", "area": "Audiobooks", "icon": "headphones", "page": "library-audiobooks.html", "wanted": "wanted-audiobooks.html", "one": "audiobook", "many": "audiobooks", "group": "Audiobooks", "note": "Adds to Audiobooks.", "finds": "an audiobook file", "wants": "This audiobook. It appears on Wanted, Audiobooks until it is found.", "arrives": "It appears in Audiobooks", "capabilities": ["library", "discover", "search", "add", "wanted", "downloads", "site_search"]},
];
/* END CORE */

// Words other parts of Starboard use for the same type (a Reelix kind, a Sonarr kind, a wanted kind).
const MEDIA_ALIAS = { film: "films", movie: "films", series: "tv", episode: "tv", artist: "music", album: "music", book: "books", ebook: "books",
  audiobook: "audiobooks" };
const mediaCore = (id) => MEDIA_CORE.find((t) => t.id === (MEDIA_ALIAS[id] || id));
const mediaPlugin = [];   // [{id, label, plural, area, icon, capabilities, core: false, plugin}] once loaded
let mediaPlugged = null;  // the one request

// A type the page does not know: its words from its id, a generic icon, no capabilities. Never breaks a filter or a list.
function mediaGeneric(id) {
  const word = String(id || "other").replace(/[-_]+/g, " ").trim();
  const label = word ? word[0].toUpperCase() + word.slice(1) : "Other";
  return { id: String(id || ""), label, plural: label, area: label, icon: "puzzle", capabilities: [], core: false, plugin: "",
    one: word.toLowerCase(), tag: label, group: label, many: word.toLowerCase(), place: label, page: "", wanted: "",
    note: "", finds: "files", wants: `This ${word.toLowerCase()}.`, arrives: "It appears there" };
}

// The type for an id: a core type (also by the words above), then a plug-in's, then a generic one.
function mediaType(id) {
  const c = mediaCore(id);
  if (c) return { ...c, tag: c.label, group: c.group, place: c.area };
  const p = mediaPlugin.find((t) => t.id === id);
  if (p) return { ...mediaGeneric(id), ...p, tag: p.label, group: p.plural, place: p.area, one: p.label.toLowerCase(), many: p.plural.toLowerCase() };
  if (!mediaPlugged) loadMediaTypes();  // an id the page does not know: ask once, so the next draw has the plug-in's words
  return mediaGeneric(id);
}

// Asks for the plug-ins' types once (the answer is kept for the page). Callers redraw when it resolves; a failure leaves
// the generic words in place.
function loadMediaTypes() {
  if (!mediaPlugged) {
    mediaPlugged = fetch("/api/media-types", { credentials: "same-origin" }).then((r) => (r.ok ? r.json() : { items: [] }))
      .then((d) => { mediaPlugin.splice(0, mediaPlugin.length, ...(d.items || []).filter((t) => !t.core)); return mediaPlugin; })
      .catch(() => mediaPlugin);
  }
  return mediaPlugged;
}
