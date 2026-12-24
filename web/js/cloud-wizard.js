// Connect a cloud service (DASH-452, TheMightyTRexUK, 16 November 2026): a wizard in a slide-out, opened from Copies off
// this computer. Six steps on the shared wizard part (DASH-630): choose a service, sign in, choose the folder, test, how many
// to keep, then Check your answers with Change and the save. The services and their fields come
// from /cloud-services.json through the server (one list for both). Rules: design system WIZARD.md, section 9, Signing
// in to an outside service. Nothing is saved until the last step; closing part way ends the sign-in on the server (its
// helper container goes) and focus goes back to the button that opened it.

function minutesLeft(seconds) {
  if (seconds == null) return "";
  const m = Math.ceil(seconds / 60);
  return seconds < 60 ? "Less than a minute left" : `${m} ${m === 1 ? "minute" : "minutes"} left`;
}

// Pasting the address back (28 November 2026, owner: "can you pull the url automatically at all?"). The browser checks the
// address the way check_answer in starboard/cloud_connect.py does, so one that is right goes on by itself, from the
// Paste from the clipboard button or from a paste into the box. Anything else is left in the box to read and change,
// and Continue sends it as before. The address is never written to the page's text, the console or a message: it goes
// only to the server, and it is not kept in the box after it has been used.
const SIGNIN_CODE = /^[A-Za-z0-9._~/+=!*()$,;:@-]{1,2048}$/;  // CODE_RE on the server

function signinAnswer(text, link) {
  const t = String(text || "").trim();
  if (!t || t.length > 4096 || /[ \t\r\n<>"'`\\]/.test(t)) return false;
  let u;
  let state = "";
  try { u = new URL(/^https?:\/\//.test(t) ? t : `http://${t}`); state = new URL(link).searchParams.get("state") || ""; } catch { return false; }
  if (u.protocol !== "http:" || !["127.0.0.1", "localhost"].includes(u.hostname) || u.port !== "53682" || u.pathname !== "/" || u.username || u.hash) return false;
  const keys = [...u.searchParams.keys()];
  if (new Set(keys).size !== keys.length || u.searchParams.get("error")) return false;
  return !!state && u.searchParams.get("state") === state && SIGNIN_CODE.test(u.searchParams.get("code") || "");
}

// The paste box's helpers: a right address pasted into the box goes on by itself; the returned button (null when this
// browser cannot read the clipboard) does the same from the clipboard. send(text) submits; say(words) is the status line.
function pasteSignin({ input, link, send, say }) {
  input.addEventListener("paste", (e) => {
    const text = e.clipboardData?.getData("text") || "";
    if (!signinAnswer(text, link)) return;  // an ordinary paste: read it, change it, then Continue
    e.preventDefault();
    send(text);
  });
  if (!navigator.clipboard?.readText) return null;
  const button = el("button", { type: "button", class: "btn", id: `${input.id}-clipboard`, text: "Paste from the clipboard" });
  button.addEventListener("click", async () => {
    let text = "";
    try { text = await navigator.clipboard.readText(); } catch {
      say("Your browser did not let Starboard read the clipboard. Select the box, then paste with Ctrl+V, or Command+V on a Mac.");
      input.focus();
      return;
    }
    if (signinAnswer(text, link)) { send(text); return; }
    if (text.trim()) {
      input.value = text.trim();  // for the person to read and change; Continue sends it
      say("Pasted into the box. It is not the address this sign-in ends on, so check it, then select Continue.");
    } else say("The clipboard is empty. Copy the address from the browser's address bar, then select Paste from the clipboard.");
    input.focus();
  });
  return button;
}

function spelt(code) { return `Code: ${String(code).replace(/-/g, "").split("").join(", ")}`; }

function qrSvg(qr, label) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", `0 0 ${qr.size} ${qr.size}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", label);
  svg.setAttribute("shape-rendering", "crispEdges");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", qr.path);  // made by the server's QR encoder: only M, h, v and z with numbers
  svg.append(path);
  return svg;
}

function labelledCopy(text, what, copied) {
  const b = el("button", { type: "button", class: "btn copy-btn--label" }, icon("copy"), "Copy", el("span", { class: "visually-hidden", text: ` ${what}` }));
  b.addEventListener("click", async () => { const ok = await copyText(text); (ok ? toast : problem)(ok ? copied : `Could not copy. It is ${text}`); });
  return b;
}

function testChecks(test, running) {
  const steps = test?.steps || [["folder", "Reach the folder"], ["write", "Write a small test file"], ["read", "Read it back"], ["remove", "Remove it"]].map(([id, label]) => ({ id, label, done: false }));
  let failedShown = false;
  return el("ul", { class: "test-checks", "aria-label": "The test" }, steps.map((s) => {
    let state = s.done ? "done" : "waiting";
    if (!s.done && test && !test.ok && !failedShown && !running) { state = "failed"; failedShown = true; }
    const words = { done: "Done", failed: "Did not work", waiting: running ? "Waiting" : "Not tried" }[state];
    return el("li", { "data-state": state }, icon({ done: "circle-check", failed: "circle-alert", waiting: "circle" }[state], 20),
      el("span", { text: s.label }), el("span", { class: "test-checks__state", text: words }));
  }));
}

// The result of a test in words, the sign-in problem told apart ("SIGNIN|...": the page offers Sign in again).
function testWords(error) {
  const text = String(error || "");
  return { signin: text.startsWith("SIGNIN|"), text: text.replace(/^SIGNIN\|/, "") };
}

async function cloudWizard({ opener = document.activeElement, startAt = "service", serviceId = null, folder = "", dest = null, onSaved } = {}) {
  let list;
  try { list = await api("/api/backup/cloud/services"); } catch (e) { problem(e.message, opener); return; }
  const services = list.services;
  const st = { service: services.find((s) => s.id === serviceId) || null, way: list.last_way === "phone" ? "phone" : "browser", sess: null, signedIn: false,
    folder: folder || "starboard-backups", folders: null, folderChoice: folder ? "existing" : "new", tested: "", saved: false, closed: false, timer: 0, last: "" };
  // The shared wizard (part wizard-steps, docs/WIZARD.md sections 10 and 14): Continue, Back and Cancel in the slide-out's foot,
  // a history entry for each step while it is open, Check your answers with Change, and the error summary on a step.
  const next = el("button", { type: "button", class: "btn btn--primary", "data-wizard-act": "next", id: "cloud-next", text: "Continue" });
  const finish = el("button", { type: "button", class: "btn btn--primary", "data-wizard-act": "finish", id: "cloud-save-go", hidden: true });
  const back = el("button", { type: "button", class: "btn", "data-wizard-act": "back", hidden: true, text: "Back" });
  const cancel = el("button", { type: "button", class: "btn btn--quiet", "data-closes": true, text: "Cancel" });
  let box = null;
  const panel = sidePanel({ title: "Connect a cloud service", opener, wide: true, body: [], foot: [next, finish, back, cancel], onClose: () => {
    st.closed = true;
    clearTimeout(st.timer);
    if (box) SharedComponents.leaveWizards(box);
    if (!st.saved && st.sess) { api("/api/backup/cloud/cancel", { method: "POST" }).catch(() => {}); announce("Closed: nothing was saved"); }
  } });
  panel.foot.id = "cloud-wizard-foot";
  panel.layer.dataset.wizard = "cloud";

  const svc = () => st.service;
  const phoneOffered = () => !!(svc()?.signin === "oauth" && svc()?.phone);
  const testKey = () => `${st.sess?.id || ""}|${st.folder}`;
  const tested = () => !!st.tested && st.tested === testKey();
  const errors = (step, list) => SharedComponents.showErrors(step, list);

  const step = (id, title, question, nodes, extra = {}) => el("section", { class: "wizard__step", id: `cloud-step-${id}`, "data-step": id, "data-title": title, hidden: id !== "service", ...extra },
    el("h3", { class: "wizard__q", id: `cloud-q-${id}`, tabindex: "-1", text: question }), ...nodes);
  const holder = (id) => el("div", { class: "stack-4", id });

  // Step 1: choose a service -------------------------------------------------------------------------------------
  const cards = el("fieldset", { class: "option-cards option-cards--row", id: "cloud-services" }, el("legend", { class: "visually-hidden", text: "Cloud service" }),
    services.map((s) => el("label", { class: "option-card" },
      el("input", { type: "radio", name: "cloud-service", id: `cloud-service-${s.id}`, value: s.id, checked: s.id === svc()?.id, "data-label": s.name }),
      el("strong", { text: s.name }), el("small", { text: s.line }))));
  const sService = step("service", "Service", "Where should the copies go?", [
    el("p", { text: "Starboard copies each new full backup there and keeps the newest few. The backups are encrypted with your backup password before they leave this computer." }), cards],
  { "data-required": "", "data-error": "Choose a service" });
  // Step 2: sign in; 3: the folder; 4: the test; 5: how many to keep; then Check your answers -----------------------------
  const signinBox = holder("cloud-signin");
  const sSignin = step("signin", "Sign-in", "Sign in", [signinBox]);
  const folderBox = holder("cloud-folder");
  const sFolder = step("folder", "Folder", "Choose the folder", [folderBox]);
  const testBox = holder("cloud-test");
  const sTest = step("test", "Connection test", "Test the connection", [
    el("p", { text: "Starboard makes the folder if it is not there, writes a small file, reads it back and removes it, so a backup copy will work." }), testBox]);
  const keep = el("input", { class: "input input--narrow", id: "cloud-keep", type: "number", min: "1", max: "50", value: String(list.keep || 5), inputmode: "numeric", "aria-describedby": "cloud-keep-hint" });
  const keepHint = el("span", { class: "hint", id: "cloud-keep-hint" });
  const sKeep = step("keep", "Backups to keep", "How many backups should stay there?", [
    el("div", { class: "field" }, el("label", { for: "cloud-keep", text: "Keep the newest" }), keepHint, keep)]);
  const mine = el("input", { class: "input", id: "cloud-password", type: "password", autocomplete: "current-password", "aria-describedby": "cloud-password-hint" });
  const sCheck = el("section", { class: "wizard__step wizard__check", id: "cloud-step-check", "data-step": "check", hidden: true },
    el("h3", { class: "wizard__q", id: "cloud-q-check", tabindex: "-1", text: "Check your answers" }),
    el("div", { class: "field" }, el("label", { for: "cloud-password", text: "Your Starboard password" }),
      el("span", { class: "hint", id: "cloud-password-hint", text: "Asked each time where the copies go changes." }), mine),
    el("p", { class: "small muted", text: "After saving, each new full backup is copied there. Test connection on the page checks it again at any time." }));
  const progress = el("div", { class: "wizard-progress meter" },
    el("div", { class: "meter__label" }, el("span", { class: "wizard__count" }), el("span", { class: "numeric" })),
    el("div", { class: "progress", role: "progressbar", "aria-label": "Connect a cloud service" }, el("span")));
  // The help opens in a new tab: a second slide-out would close this one (and end the sign-in).
  const help = el("div", { class: "help-links" }, helpCentreLink("topics/copy-backups-to-a-cloud-service.md", "Help with this step"));
  box = el("div", { class: "wizard panel-wizard stack-4", "data-wizard": "cloud", "data-mode": "new", "data-foot": "cloud-wizard-foot", "data-review": "Check your answers", "data-finish": "Save" },
    progress, sService, sSignin, sFolder, sTest, sKeep, sCheck, help);
  panel.setBody([box]);
  const goTo = (name, thenCheck) => box.wizardGoTo(name, thenCheck);
  const at = () => box.querySelector(".wizard__step:not([hidden])")?.dataset.step;

  function errorNotice(text, actions = []) {
    return el("div", { class: "notice", "data-tone": "danger", role: "alert", id: "cloud-error", tabindex: "-1" }, icon("circle-alert"),
      el("div", { class: "notice__body" }, el("span", { class: "notice__title", text: "That did not work" }), el("p", { text })), ...actions);
  }
  // A part of a step drawn again: focus that was in it goes to the step's heading, never to the page.
  function redraw(holderNode, nodes, heading) {
    const had = holderNode.contains(document.activeElement);
    holderNode.replaceChildren(...nodes.filter(Boolean));
    if (had && !panel.layer.contains(document.activeElement)) heading.focus({ preventScroll: true });
  }

  // Step 2: sign in -------------------------------------------------------------------------------------------------
  async function startSignin() {
    clearTimeout(st.timer);
    st.signedIn = false;
    st.sess = { state: "starting" };
    st.last = "";
    drawSignin();
    try {
      st.sess = await api("/api/backup/cloud/start", { method: "POST", body: { service: svc().id, way: st.way, dest } });
    } catch (e) {
      st.sess = { state: "failed", error: e.message };
    }
    if (st.closed) return;
    drawSignin(true);
    follow();
  }
  function signedIn(words) {
    st.signedIn = true;
    const s = svc();
    sSignin.dataset.answer = s.signin === "oauth" ? (st.sess?.account ? `Signed in as ${st.sess.account}` : `Signed in${st.way === "phone" ? " on your phone" : " in this browser"}`)
      : s.signin === "paste" ? "Your own rclone.conf" : "With the details you entered";
    announce(words);
    if (at() === "signin") goTo("folder");
    else drawSignin(true);
  }
  function follow() {
    clearTimeout(st.timer);
    if (st.closed || !st.sess || !["starting", "link", "checking", "phone"].includes(st.sess.state)) return;
    st.timer = setTimeout(() => whenVisible(async () => {
      try { st.sess = await api("/api/backup/cloud/session"); } catch { /* ask again */ }
      if (st.closed) return;
      if (st.sess.state === "signed-in") {
        signedIn(st.way === "phone" && svc().signin === "oauth" ? `Approved on your phone. Signed in to ${svc().name}` : `Signed in to ${svc().name}`);
        return;
      }
      drawSignin(st.sess.state !== st.last);
      follow();
    }), st.sess.state === "phone" ? 2000 : 1500);
  }

  let sendSignin = null;  // what Continue does on the sign-in step: send the pasted address, or check the details
  function drawSignin(changed = true) {
    const s = svc();
    const sess = st.sess || { state: "none" };
    const h = $("#cloud-q-signin");
    h.textContent = s.signin === "oauth" ? `Sign in to ${s.name}` : s.signin === "paste" ? "Paste your own rclone remote" : `Connect to ${s.name}`;
    // Only the time left changes while waiting: the step is not drawn again, so focus and the pasted address stay.
    if (!changed && $("#cloud-time-left")) { $("#cloud-time-left").textContent = minutesLeft(sess.seconds_left); return; }
    st.last = sess.state;
    sendSignin = null;
    const parts = [];
    if (st.signedIn) {
      const again = el("button", { type: "button", class: "btn", id: "cloud-signin-again", text: "Sign in again" });
      again.addEventListener("click", () => { cancelSession(); stepSignin(); });
      parts.push(notice("success", "Signed in", `${sSignin.dataset.answer}. Continue to choose the folder.`), el("p", {}, again));
    } else if (s.signin === "oauth") {
      parts.push(el("p", { text: `Sign in with ${s.name}'s own page. Starboard never receives your password: ${s.name} gives it a key for your files, which it keeps on this computer only.` }));
      if (phoneOffered()) parts.push(wayCards());
      if (sess.state === "starting") parts.push(waiting("Getting the sign-in ready…", sess.seconds_left));
      else if (sess.state === "link") parts.push(linkCard(sess));
      else if (sess.state === "checking") parts.push(waiting(`Checking the sign-in with ${s.name}…`, sess.seconds_left));
      else if (sess.state === "phone") parts.push(phoneCard(sess));
      else if (sess.state === "failed" || sess.state === "expired") {
        const again = el("button", { type: "button", class: "btn", id: "cloud-try-again", text: "Try again" });
        again.addEventListener("click", startSignin);
        parts.push(errorNotice(sess.error || "The sign-in did not finish.", [again]));
      }
    } else parts.push(detailsForm(s));
    redraw(signinBox, parts, h);
    if (sess.state === "failed" || sess.state === "expired") $("#cloud-error")?.focus();
  }

  function wayCards() {
    const ways = [["phone", "Complete on the phone", "Scan a QR code and sign in on your phone. Starboard waits by itself."],
      ["browser", "Complete in this browser", "Open the sign-in page here. If Starboard cannot move on by itself, paste back the address it ends on."]];
    const cardsBox = el("fieldset", { class: "option-cards option-cards--row", id: "cloud-way" }, el("legend", { class: "field__label", text: "How do you want to sign in?" }),
      ways.map(([v, title, line]) => el("label", { class: "option-card" },
        el("input", { type: "radio", name: "cloud-way", value: v, checked: st.way === v }), el("strong", { text: title }), el("small", { text: line }))));
    cardsBox.addEventListener("change", (e) => {
      st.way = e.target.value;
      startSignin().then(() => $(`input[name=cloud-way][value=${st.way}]`)?.focus());
    });
    return cardsBox;
  }

  function waiting(words, seconds) {
    return el("div", { class: "signin-wait" },
      el("div", { class: "signin-wait__words" }, el("span", { role: "status", id: "cloud-wait-words", text: words }),
        el("span", { class: "muted", id: "cloud-time-left", text: minutesLeft(seconds) })),
      el("div", { class: "progress progress--busy", role: "progressbar", "aria-label": words.replace(/…$/, ""), "aria-valuetext": "Waiting" }, el("span")));
  }

  function linkCard(sess) {
    const s = svc();
    const auto = sess.capture === "auto";
    const paste = el("input", { class: "input", id: "cloud-answer", spellcheck: "false", autocomplete: "off", inputmode: "url", "aria-describedby": "cloud-answer-hint cloud-paste-status" });
    const status = el("p", { class: "small", id: "cloud-paste-status", role: "status" });
    const say = (words) => { status.textContent = words; };
    const open = el("li", {}, el("p", { text: `Open ${s.name}'s sign-in page, sign in and allow Starboard to use your files.` }),
      el("p", {}, el("a", { class: "btn", id: "cloud-open-signin", href: sess.link, target: "_blank", rel: "noopener noreferrer" },
        icon("external-link"), "Open the sign-in page", el("span", { class: "visually-hidden", text: ` for ${s.name} (opens in a new tab)` }))));
    const finishLine = auto
      ? el("li", {}, el("p", { text: "Finish every check the service asks for, such as a code from your phone or approving the sign-in in an app. Your browser then shows Go back to Starboard, and this page moves on by itself." }))
      : el("li", {}, el("p", { text: "Finish every check the service asks for, such as a code from your phone or approving the sign-in in an app. Your browser then shows a page that does not load, such as This site cannot be reached. That is expected: its address holds the answer. It starts like this:" }),
        el("code", { class: "signin-example", text: "http://127.0.0.1:53682/?state=…&code=…" }));
    let clipboard = null;
    const field = el("div", { class: "field" }, el("label", { for: "cloud-answer", text: "Paste that whole address" }),
      el("span", { class: "hint", id: "cloud-answer-hint", text: "From the browser's address bar. It goes only to this sign-in, which then ends." }), paste, status);
    const card = el("div", { class: "signin-card" }, el("ol", { class: "signin-steps" }, open, finishLine,
      el("li", {}, auto ? el("p", { text: "Only if your browser shows a page that does not load, such as This site cannot be reached, copy its whole address. It starts http://127.0.0.1:53682/ or http://localhost:53682/." }) : null, field)),
    sess.capture_note ? el("p", { class: "small", id: "cloud-capture-note", text: `${sess.capture_note}.` }) : null,
    auto ? el("p", { class: "small muted", text: "Why this works by itself: this page is open on the same computer as Starboard. The service sends its answer straight to the sign-in helper, which listens only on this computer and only for these minutes." })
      : el("p", { class: "small muted", text: "Why: the sign-in answers an address on the computer that asked for it. Starboard runs in its own container, so you carry the answer across." }),
    waitingLine(sess, auto));
    let sending = false;
    // text: the address, from the box (Continue) or from a right-looking paste (by itself).
    const send = async (text = paste.value, byItself = false) => {
      if (sending) return;
      SharedComponents.clearErrors(sSignin);
      say("");
      if (!String(text).trim()) { errors(sSignin, [{ field: "cloud-answer", message: "Paste the address from the browser's address bar" }]); return; }
      sending = true;
      next.disabled = true;
      if (clipboard) clipboard.disabled = true;
      if (byItself) say("Address found. Sending it to the sign-in.");
      try {
        st.sess = await api("/api/backup/cloud/answer", { method: "POST", body: { id: st.sess.id, address: text } });
        paste.value = "";  // used: it is not kept in the box
        next.disabled = false;
        announce(`Checking the sign-in with ${s.name}`);
        drawSignin(true);
        follow();
      } catch (e) {
        sending = false;
        next.disabled = false;
        if (clipboard) clipboard.disabled = false;
        if (e.data && "field" in e.data) { say(""); errors(sSignin, [{ field: "cloud-answer", message: e.message }]); }  // the address itself: said beside the field
        else { st.sess = await api("/api/backup/cloud/session").catch(() => ({ state: "failed", error: e.message })); drawSignin(true); }
      }
    };
    sendSignin = () => send();
    paste.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); send(); } });
    clipboard = pasteSignin({ input: paste, link: sess.link, send: (text) => send(text, true), say });
    if (clipboard) field.insertBefore(el("p", {}, clipboard), status);
    return card;
  }
  function waitingLine(sess, auto = false) {
    return el("p", { class: "small muted" }, auto ? el("span", { role: "status", id: "cloud-waiting-words", text: "Starboard is waiting for you to sign in. " }) : null,
      el("span", { id: "cloud-time-left", text: minutesLeft(sess.seconds_left) }), ". After that, select Try again for a new sign-in.");
  }

  function phoneCard(sess) {
    const page = sess.page.replace(/^https:\/\//, "");
    return el("div", { class: "signin-card" },
      el("div", { class: "qr-card" },
        el("figure", { class: "qr-card__code" }, qrSvg(sess.qr, `QR code for ${page}`)),
        el("div", { class: "qr-card__text" },
          el("p", { text: "Scan the QR code with your phone's camera, or open this page on any device:" }),
          el("p", {}, el("span", { class: "address" }, el("a", { href: sess.page, target: "_blank", rel: "noopener noreferrer" }, page,
            el("span", { class: "visually-hidden", text: " (opens in a new tab)" })), copyButton(sess.page, "the address"))),
          el("p", { text: `Enter this code there, then sign in and allow Starboard to use your files in ${svc().name}:` }),
          el("div", { class: "device-code" }, el("span", { class: "device-code__chars", "aria-label": spelt(sess.user_code), text: sess.user_code }),
            el("span", { class: "device-code__actions" }, labelledCopy(sess.user_code, "the code", "Code copied"))))),
      waiting("Waiting for you to sign in on your phone…", sess.seconds_left),
      el("p", { class: "small muted", text: "Starboard moves on by itself when you have allowed it. You can close the phone's page after that." }));
  }

  function detailsForm(s) {
    const form = el("div", { class: "form-stack", id: "cloud-details" });
    const inputs = {};
    if (s.signin === "paste") {
      inputs.remote = el("input", { class: "input", id: "cloud-f-remote", spellcheck: "false", autocomplete: "off", placeholder: "mycloud:starboard-backups", "aria-describedby": "cloud-f-remote-hint" });
      inputs.config = el("textarea", { class: "input", id: "cloud-f-config", rows: "6", spellcheck: "false", autocomplete: "off", "aria-describedby": "cloud-f-config-hint" });
      form.append(
        el("div", { class: "field" }, el("label", { for: "cloud-f-remote", text: "Remote and folder" }), el("span", { class: "hint", id: "cloud-f-remote-hint", text: "As name:folder, the remote's name as it is in your rclone.conf." }), inputs.remote),
        el("div", { class: "field" }, el("label", { for: "cloud-f-config", text: "The remote's part of rclone.conf" }),
          el("span", { class: "hint", id: "cloud-f-config-hint", text: "The lines from [name] to the next [ ]. The command rclone config file shows where rclone.conf is. Kept by Starboard only." }), inputs.config));
    } else {
      for (const f of s.fields) {
        const id = `cloud-f-${f.id}`;
        let input;
        if (f.kind === "choice") {
          input = el("select", { class: "select", id }, f.choices.map(([v, t]) => el("option", { value: v, text: t })));
        } else {
          input = el("input", { class: "input", id, type: f.kind === "secret" ? "password" : "text", spellcheck: "false",
            autocomplete: f.kind === "secret" ? "new-password" : f.kind === "user" ? "username" : "off", value: f.default || "",
            inputmode: f.kind === "port" ? "numeric" : f.kind === "url" ? "url" : null, required: f.required });
        }
        if (f.hint) input.setAttribute("aria-describedby", `${id}-hint`);
        inputs[f.id] = input;
        // (optional) on a field that may be left, never an asterisk (WIZARD.md section 3)
        form.append(el("div", { class: "field" }, el("label", { for: id }, f.label, f.required ? null : el("span", { class: "muted", text: " (optional)" })),
          f.hint ? el("span", { class: "hint", id: `${id}-hint` , text: f.hint }) : null, input));
      }
    }
    // Enter in a box does what Continue does
    form.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); next.click(); } });
    sendSignin = async () => {
      SharedComponents.clearErrors(sSignin);
      $("#cloud-error")?.remove();
      const missing = s.signin === "paste" ? [] : s.fields.filter((f) => f.required && !inputs[f.id].value.trim()).map((f) => ({ field: `cloud-f-${f.id}`, message: `Enter ${f.label.toLowerCase()}` }));
      if (missing.length) { errors(sSignin, missing); return; }
      next.disabled = true;
      const values = Object.fromEntries(Object.entries(inputs).map(([k, i]) => [k, i.value]));
      try {
        if (!st.sess?.id) st.sess = await api("/api/backup/cloud/start", { method: "POST", body: { service: s.id, dest } });
        announce("Checking the details with rclone");
        st.sess = await api("/api/backup/cloud/details", { method: "POST", body: { id: st.sess.id, values } });
        next.disabled = false;
        signedIn(`Details accepted for ${s.name}`);
      } catch (err) {
        next.disabled = false;
        const field = err.data?.field;
        if (field && inputs[field]) errors(sSignin, [{ field: inputs[field].id, message: err.message }]);
        else { form.after(errorNotice(err.message)); $("#cloud-error").focus(); }
      }
    };
    return form;
  }

  function cancelSession() {
    clearTimeout(st.timer);
    if (st.sess?.id) api("/api/backup/cloud/cancel", { method: "POST" }).catch(() => {});
    st.sess = null;
    st.signedIn = false;
    st.tested = "";
    delete sSignin.dataset.answer;
  }

  function stepSignin() {
    if (svc().signin === "oauth") { if (!phoneOffered()) st.way = "browser"; startSignin(); }
    else { st.sess = null; st.signedIn = false; drawSignin(true); }
  }

  // Step 3: choose the folder -----------------------------------------------------------------------------------------
  async function drawFolder() {
    clearTimeout(st.timer);
    const s = svc();
    $("#cloud-q-folder").textContent = `Where in ${s.name}?`;
    const name = el("input", { class: "input", id: "cloud-new-folder", value: st.folderChoice === "new" ? st.folder : "starboard-backups", spellcheck: "false", autocomplete: "off", "aria-describedby": "cloud-new-folder-hint" });
    const listBox = el("div", { id: "cloud-folder-list" }, waiting(`Reading the folders in ${s.name}…`, null));
    redraw(folderBox, [s.folder_note ? el("p", { text: s.folder_note }) : null,
      el("fieldset", { class: "stack-3", id: "cloud-folder-choice" }, el("legend", { class: "field__label", text: "Folder for the backups" }),
        el("label", { class: "check" }, el("input", { type: "radio", name: "cloud-folder", value: "", "data-new": "1", checked: st.folderChoice === "new" }),
          el("span", { class: "check__text" }, "Make a new folder (recommended)", el("span", { class: "check__hint", text: "Keeps the backups apart from your other files." }))),
        el("div", { class: "field" }, el("label", { for: "cloud-new-folder", text: "Name of the new folder" }),
          el("span", { class: "hint", id: "cloud-new-folder-hint", text: "Letters, numbers, spaces, dots and dashes, with / between folders." }), name),
        listBox)], $("#cloud-q-folder"));
    name.addEventListener("input", () => { const r = folderBox.querySelector("input[data-new]"); if (r) r.checked = true; });
    name.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); next.click(); } });
    try {
      const got = await api("/api/backup/cloud/folders", { method: "POST", body: { id: st.sess.id } });
      st.folders = got.folders;
      if (!listBox.isConnected) return;
      listBox.replaceChildren(...(got.folders.length ? [el("p", { class: "small muted", text: `Or use a folder that is there already (${got.folders.length}):` }),
        ...got.folders.map((f) => el("label", { class: "check" }, el("input", { type: "radio", name: "cloud-folder", value: f, checked: st.folderChoice === "existing" && st.folder === f }),
          el("span", { class: "check__text", text: f })))] : [el("p", { class: "small muted", text: `${s.name} has no folders Starboard can open.` })]));
    } catch (e) {
      const w = testWords(e.message);
      listBox.replaceChildren(el("p", { class: "small muted", text: `Starboard could not list the folders: ${w.text}. A new folder still works.` }),
        w.signin ? signinAgainButton() : null);
    }
  }
  function folderAnswer() {
    const chosen = folderBox.querySelector("input[name=cloud-folder]:checked");
    const isNew = !chosen || chosen.dataset.new;
    const value = isNew ? $("#cloud-new-folder").value.trim().replace(/^\/+|\/+$/g, "") : chosen.value;
    if (isNew && !value) { errors(sFolder, [{ field: "cloud-new-folder", message: "Enter a name for the new folder" }]); return false; }
    st.folder = value;
    st.folderChoice = isNew ? "new" : "existing";
    sFolder.dataset.answer = isNew ? `${value} (a new folder)` : value;
    return true;
  }

  function signinAgainButton() {
    const b = el("button", { type: "button", class: "btn", id: "cloud-signin-again", text: "Sign in again" });
    b.addEventListener("click", () => { cancelSession(); goTo("signin"); });
    return b;
  }

  // Step 4: test -------------------------------------------------------------------------------------------------------
  let testing = 0;
  async function runTest() {
    const mine = ++testing;
    const s = svc();
    const where = `${s.name}, ${st.folder}`;
    st.tested = "";
    delete sTest.dataset.answer;
    const status = el("p", { role: "status", id: "cloud-test-status", text: `Testing ${where}…` });
    const checks = el("div", { id: "cloud-test-box", class: "stack-3" }, testChecks(null, true));
    const again = el("button", { type: "button", class: "btn", id: "cloud-test-again", text: "Test again", disabled: true });
    again.addEventListener("click", runTest);
    redraw(testBox, [status, checks, el("p", {}, again)], $("#cloud-q-test"));
    next.disabled = true;
    try {
      st.sess = await api("/api/backup/cloud/test", { method: "POST", body: { id: st.sess.id, folder: st.folder } });
    } catch (e) {
      st.sess = { ...st.sess, test: { ok: false, error: e.message } };
    }
    if (st.closed || mine !== testing) return;
    next.disabled = false;
    const t = st.sess.test || { ok: false };
    again.disabled = false;
    const w = testWords(t.error);
    checks.replaceChildren(testChecks(t, false), t.ok
      ? notice("success", "Connected", `Starboard can write to ${where}.${t.free != null ? ` ${formatBytes(t.free)} free there.` : ""}`)
      : el("div", { class: "notice", "data-tone": "danger", id: "cloud-error", tabindex: "-1" }, icon("circle-alert"),
        el("div", { class: "notice__body" }, el("span", { class: "notice__title", text: "The test did not work" }), el("p", { text: w.text })),
        w.signin ? signinAgainButton() : null));
    status.textContent = t.ok ? `Connected: Starboard can write to ${where}` : `The test did not work: ${w.text}`;
    status.className = "visually-hidden";  // said once; the checks and the notice show it
    if (t.ok) { st.tested = testKey(); sTest.dataset.answer = `Passed${t.free != null ? `, ${formatBytes(t.free)} free` : ""}`; }
    if (at() === "test") (t.ok ? next : $("#cloud-error"))?.focus();
  }

  // Each step's own check before Continue moves on (the part's wizard-next) -----------------------------------------------
  box.addEventListener("wizard-next", (e) => {
    const { step: name, toCheck } = e.detail;
    const stop = () => e.preventDefault();
    if (name === "service") {
      const v = cards.querySelector("input:checked")?.value;
      if (st.service?.id !== v) {
        cancelSession();
        st.service = services.find((s) => s.id === v);
        st.folderChoice = "new";
        st.folder = "starboard-backups";
        delete sFolder.dataset.answer;
        if (toCheck) { stop(); goTo("signin"); }
      }
      return;
    }
    if (name === "signin" && !st.signedIn) {
      stop();
      if (sendSignin) sendSignin();
      else announce(`Starboard is waiting for the sign-in to ${svc().name}. It moves on by itself.`);
      return;
    }
    if (name === "folder" && !folderAnswer()) { stop(); return; }
    if (name === "test" && !tested()) {
      stop();
      // No answer to point at: the test's own result says what went wrong, with Test again or Sign in again
      if ($("#cloud-test-again")?.disabled) announce("The test is still running"); else $("#cloud-error")?.focus();
      return;
    }
    if (name === "keep") {
      const n = Number(keep.value);
      if (!Number.isInteger(n) || n < 1 || n > 50) { stop(); errors(sKeep, [{ field: "cloud-keep", message: "Give a number from 1 to 50" }]); return; }
      sKeep.dataset.answer = `The newest ${n}`;
    }
    // Going to Check your answers with the folder or the sign-in changed since the test: test again first, then the answers
    if (toCheck && name !== "test" && !tested()) { stop(); goTo(st.signedIn ? "test" : "signin", true); }
  });
  // What each step does when it is shown, by Continue, Back, Change or the browser's Back
  box.addEventListener("wizard-step", (e) => {
    const name = e.detail.step;
    if (name !== "signin") clearTimeout(st.timer);
    if (name === "signin") { if (!st.sess || (!st.signedIn && ["failed", "expired"].includes(st.sess.state))) stepSignin(); else { drawSignin(true); follow(); } }
    if (name === "folder") drawFolder();
    if (name === "test" && !tested()) runTest();
    if (name === "keep") keepHint.textContent = `How many full backups stay in ${svc()?.name || "the service"}. Older ones there are removed. From 1 to 50.`;
    if (name === "check") {
      if (!sKeep.dataset.answer) sKeep.dataset.answer = `The newest ${keep.value}`;
      const word = `Copy backups to ${svc().name}`;
      box.dataset.finish = word;
      finish.textContent = word;
    }
  });
  box.addEventListener("wizard-finish", async () => {
    const s = svc();
    SharedComponents.clearErrors(sCheck);
    const n = Number(keep.value);
    if (!mine.value) { errors(sCheck, [{ field: "cloud-password", message: NEED_PASSWORD }]); return; }
    finish.disabled = true;
    try {
      await api("/api/backup/cloud/save", { method: "POST", body: { id: st.sess.id, keep: n, password: mine.value } });
      st.saved = true;
      panel.close();
      announce(`Saved: each new full backup is copied to ${s.name}, ${st.folder}`);
      onSaved?.();
    } catch (err) {
      finish.disabled = false;
      if (err.status === 401 || err.status === 429 || /password/i.test(err.message)) errors(sCheck, [{ field: "cloud-password", message: err.message }]);
      else { sCheck.querySelector("#cloud-error")?.remove(); mine.closest(".field").after(errorNotice(err.message)); $("#cloud-error").focus(); }
    }
  });

  SharedComponents.setupWizards(panel.body);
  if (startAt === "signin" && st.service) goTo("signin"); else $("#cloud-q-service")?.focus();
}
