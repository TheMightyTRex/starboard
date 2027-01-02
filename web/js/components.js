/*
 * Shared component behaviour (version 1, 2 November 2026). Plain JavaScript, no libraries.
 * Starboard can use it as it is. Each part
 * below says what the behaviour must be, so every app keeps to it.
 */
(() => {
  const focusable =
    'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

  /* Count badge: set a .count-badge from a number. 0 or less hides it; over 99 shows "99+". The words ("waiting")
     go in the link's hidden text, so "Queue, 3 waiting" is one name. { attention: true } marks "needs you". */
  function countBadge(badge, count, { label = "", attention = false } = {}) {
    const n = Math.max(0, Math.floor(Number(count) || 0));
    badge.hidden = n === 0;
    badge.dataset.state = n === 0 ? "none" : attention ? "attention" : n > 99 ? "over" : "count";
    const shown = n > 99 ? "99+" : String(n);
    badge.innerHTML = "";
    const visible = document.createElement("span");
    visible.setAttribute("aria-hidden", "true");
    visible.textContent = shown;
    const hidden = document.createElement("span");
    hidden.className = "visually-hidden";
    hidden.textContent = `, ${n > 99 ? "more than 99" : n}${label ? ` ${label}` : ""}`;
    badge.append(visible, hidden);
    return badge;
  }

  /* Menu: a button with aria-haspopup="menu" and aria-controls. Opens with focus on the first item;
     Arrow keys, Home and End move; Escape closes and returns focus to the button; a press outside
     closes it; choosing an item closes it. */
  function setupMenus(root = document) {
    root.querySelectorAll('[aria-haspopup="menu"][aria-controls]').forEach((button) => {
      if (button.dataset.ready) return;
      button.dataset.ready = "1";
      const menu = document.getElementById(button.getAttribute("aria-controls"));
      const items = () => [...menu.querySelectorAll('[role^="menuitem"]:not([disabled])')];
      const close = (refocus = true) => {
        menu.hidden = true;
        button.setAttribute("aria-expanded", "false");
        if (refocus) button.focus();
      };
      const open = () => {
        menu.hidden = false;
        // A menu inside a shelf that scrolls sideways is fixed over the page, under its button.
        if (menu.hasAttribute("data-fixed")) {
          const r = button.getBoundingClientRect();
          menu.style.top = `${r.bottom + 4}px`;
          menu.style.left = `${Math.max(8, Math.min(r.right - menu.offsetWidth, innerWidth - menu.offsetWidth - 8))}px`;
        }
        button.setAttribute("aria-expanded", "true");
        items()[0]?.focus();
      };
      menu.hidden = true;
      button.setAttribute("aria-expanded", "false");
      button.addEventListener("click", () => (menu.hidden ? open() : close()));
      button.addEventListener("keydown", (event) => {
        if (event.key === "ArrowDown" && menu.hidden) {
          event.preventDefault();
          open();
        }
      });
      menu.addEventListener("keydown", (event) => {
        const list = items();
        const at = list.indexOf(document.activeElement);
        const go = (index) => list[(index + list.length) % list.length]?.focus();
        if (event.key === "Escape") close();
        else if (event.key === "ArrowDown") go(at + 1);
        else if (event.key === "ArrowUp") go(at - 1);
        else if (event.key === "Home") go(0);
        else if (event.key === "End") go(list.length - 1);
        else if (event.key === "Tab") close(false);
        else return;
        event.preventDefault();
      });
      menu.addEventListener("click", (event) => {
        const item = event.target.closest('[role^="menuitem"]');
        if (!item) return;
        if (item.getAttribute("role") === "menuitemradio") {
          menu
            .querySelectorAll('[role="menuitemradio"]')
            .forEach((radio) => radio.setAttribute("aria-checked", String(radio === item)));
        }
        close();
      });
      document.addEventListener("pointerdown", (event) => {
        if (!menu.hidden && !menu.contains(event.target) && !button.contains(event.target))
          close(false);
      });
    });
  }

  /* Slide-out and phone menu: a layer opened by a button with data-opens="<id>". Focus moves to the
     close button; Tab stays inside; Escape, the close button and a press on the backdrop close it,
     and focus goes back to the button that opened it. The page behind cannot scroll and is inert (cannot be
     reached by keyboard, pointer or screen reader), except toasts and live regions, so a message still gets through.
     A button with data-autofocus inside the panel takes focus first. */
  function setupLayers(root = document) {
    root.querySelectorAll("[data-opens]").forEach((opener) => {
      if (opener.dataset.ready) return;
      opener.dataset.ready = "1";
      opener.addEventListener("click", () => openLayer(opener.dataset.opens, opener));
    });
  }
  function openLayer(id, opener, onClose, canClose) {
    const layer = typeof id === "string" ? document.getElementById(id) : id;
    if (!layer) return () => {};
    layer.closeLayer?.(false); // already open: start again
    layer.hidden = false;
    opener?.setAttribute("aria-expanded", "true");
    document.body.classList.add("is-layer-open");
    const inerted = [];
    for (const child of document.body.children) {
      if (child !== layer && !child.contains(layer) && !child.inert && !child.matches(".toasts, [aria-live], [role=status], [role=alert]")) {
        child.inert = true;
        inerted.push(child);
      }
    }
    const panel = layer.querySelector("[role=dialog], nav, aside") || layer;
    if (!panel.hasAttribute("tabindex")) panel.setAttribute("tabindex", "-1");
    (panel.querySelector("[data-autofocus]") || panel.querySelector("[data-closes]") || panel.querySelector(focusable) || panel)?.focus();
    const onKey = (event) => {
      if (event.key === "Escape") return close();
      if (event.key !== "Tab") return;
      const list = [...panel.querySelectorAll(focusable)].filter((el) => el.offsetParent);
      if (!list.length) {
        event.preventDefault();
        panel.focus();
        return;
      }
      const first = list[0];
      const last = list[list.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    const onClick = (event) => {
      if (event.target.closest("[data-closes]") || event.target.classList.contains("side-panel-backdrop")) close();
    };
    function close(refocus = true) {
      if (refocus !== false && canClose && canClose() === false) return; // the part asks first (canClose), then closes itself
      layer.hidden = true;
      layer.closeLayer = null;
      inerted.forEach((child) => { child.inert = false; });
      if (!document.querySelector(".side-panel-layer:not([hidden])")) {
        document.body.classList.remove("is-layer-open");
      }
      opener?.setAttribute("aria-expanded", "false");
      layer.removeEventListener("keydown", onKey);
      layer.removeEventListener("click", onClick);
      if (refocus && opener?.isConnected) opener.focus();
      onClose?.();
    }
    layer.addEventListener("keydown", onKey);
    layer.addEventListener("click", onClick);
    layer.closeLayer = close;
    return close;
  }

  /* Ask dialog (DASH-711): a decision that must be made before going on. Says what will happen; resolves true or false.
     askDialog({ title, message: words or [nodes], confirm: "Remove", cancel: "Cancel", danger, careful, alert, fields: [nodes], onClose })
     careful: starts on Cancel without the danger colour, for a choice that costs something but harms nothing.
     alert: an alert dialog (a warning that needs an answer), announced with its words; focus starts on Cancel.
     Focus starts on the first field it asks for; otherwise on Cancel for a danger choice (and for a danger choice with
     a tick to agree to), so Enter never does the harm by mistake; otherwise on the main button. Escape cancels.
     Focus goes back to what opened it; onClose(opener) runs after, for an app that finds a control drawn again. */
  let askCount = 0;
  function askDialog({ title, message, confirm = "Continue", cancel = "Cancel", danger = false, careful = false, fields = [], alert = false, onClose = null }) {
    return new Promise((resolve) => {
      const id = `ask-${++askCount}-${Date.now()}`;
      const make = (tag, attrs = {}, ...kids) => {
        const n = document.createElement(tag);
        for (const [k, v] of Object.entries(attrs)) if (v !== false && v != null) n.setAttribute(k, v === true ? "" : v);
        n.append(...kids.flat(Infinity).filter((k) => k != null && k !== false));
        return n;
      };
      const close = make("button", { type: "button", class: "icon-btn", value: "cancel", "data-dialog-close": true, "aria-label": `Close ${title}` });
      close.innerHTML = sprite("x").replace('class="i"', 'class="i i-lg"');
      const heading = make("h2", { class: "panel-header__title", id }); heading.textContent = title;
      const words = typeof message === "string" ? make("p") : message;
      if (typeof message === "string") words.textContent = message;
      const ok = make("button", { type: "submit", value: "ok", class: danger ? "btn btn--primary btn--danger" : "btn btn--primary" }); ok.textContent = confirm;
      const no = make("button", { type: "submit", value: "cancel", formnovalidate: true, class: "btn" }); no.textContent = cancel;
      const form = make("form", { method: "dialog" },
        make("div", { class: "panel-header" }, heading, close),
        make("div", { class: "dialog__body", id: `${id}-body` }, words, fields),
        make("div", { class: "dialog__foot" }, ok, no));
      const dialog = make("dialog", { class: "dialog", "aria-labelledby": id, ...(alert ? { role: "alertdialog", "aria-describedby": `${id}-body` } : {}) }, form);
      const opener = document.activeElement;
      let result = false;
      form.addEventListener("submit", (e) => { result = e.submitter?.value === "ok"; });
      close.addEventListener("click", () => dialog.close());
      dialog.addEventListener("close", () => {
        dialog.remove();
        if (opener?.isConnected) opener.focus();
        resolve(result);
        if (onClose) setTimeout(() => onClose(opener), 0);
      });
      document.body.append(dialog);
      dialog.showModal();
      const start = (danger && form.querySelector('input[type="checkbox"]') ? no : null) || form.querySelector("input, select, textarea") || (danger || careful || alert ? no : ok);
      start?.focus();
    });
  }

  /* Dialog: a native <dialog> opened with showModal() by a button with data-dialog="<id>". The
     browser keeps focus inside; Escape closes; focus returns to the button that opened it, even when
     several buttons open the same dialog. With data-close-outside (help, never a dialog with fields),
     a press on the dimmed page outside it closes it too. */
  function setupDialogs(root = document) {
    root.querySelectorAll("[data-dialog]").forEach((opener) => {
      if (opener.dataset.ready) return;
      opener.dataset.ready = "1";
      const dialog = document.getElementById(opener.dataset.dialog);
      if (!dialog) return;
      opener.addEventListener("click", () => {
        dialog.opener = opener;
        dialog.showModal();
      });
      if (dialog.dataset.ready) return;
      dialog.dataset.ready = "1";
      dialog.addEventListener("close", () => dialog.opener?.focus());
      dialog.querySelectorAll("[data-closes]").forEach((el) =>
        el.addEventListener("click", () => dialog.close()),
      );
      if (dialog.hasAttribute("data-close-outside")) {
        dialog.addEventListener("click", (event) => {
          if (event.target !== dialog) return;
          const box = dialog.getBoundingClientRect();
          const inside = event.clientX >= box.left && event.clientX <= box.right &&
            event.clientY >= box.top && event.clientY <= box.bottom;
          if (!inside) dialog.close();
        });
      }
    });
  }

  /* Search buttons: data-search-open on a button names the header search form (aria-controls). Where the
     box is visible (computers), the button moves focus into it. Where it is hidden (phones), the button
     opens it as a row under the header; Escape, or a press outside, closes it and returns focus. */
  // Search icon (owner, 12 November 2026: "add the search icon to all searches, make it the default"): every
  // input type="search" gets a Search button with the icon, at the right inside the box. In a form it submits the
  // form; a box that filters as you type gets a button that searches now (Enter's "search" event) and keeps focus.
  // Boxes added later (slide-outs, dialogs) get theirs too. A box can opt out with data-no-search-icon.
  const SEARCH_ICON = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>';
  function addSearchIcon(input) {
    if (input.dataset.searchIcon || input.hasAttribute("data-no-search-icon")) return;
    input.dataset.searchIcon = "1";
    const parent = input.parentElement;
    if (!parent || parent.querySelector(":scope > .search-field__btn")) return;  // it has one already (the header's)
    let box = parent;
    if (!parent.classList.contains("search-box") && !(parent.classList.contains("search-field") && parent.children.length <= 2)) {
      box = document.createElement("span");
      box.className = "search-box";
      parent.insertBefore(box, input);
      box.append(input);
    } else {
      box.classList.add("search-box");
    }
    const form = input.form;
    const words = input.getAttribute("aria-label") || (input.labels && input.labels[0] && input.labels[0].textContent.trim()) || "";
    const button = document.createElement("button");
    button.type = form ? "submit" : "button";
    button.className = "search-field__btn";
    button.innerHTML = SEARCH_ICON;
    const label = document.createElement("span");
    label.className = "visually-hidden";
    label.textContent = words && /^search/i.test(words) ? words : "Search";
    button.append(label);
    if (!form) {
      button.addEventListener("click", () => {
        input.focus();
        input.dispatchEvent(new Event("search", { bubbles: true }));
        input.dispatchEvent(new Event("input", { bubbles: true }));
      });
    }
    box.append(button);
  }
  let searchWatch = null;
  function setupSearchIcons(root = document) {
    root.querySelectorAll('input[type="search"]').forEach(addSearchIcon);
    if (searchWatch || !document.body) return;
    searchWatch = new MutationObserver((changes) => {
      for (const c of changes) {
        for (const n of c.addedNodes) {
          if (n.nodeType !== 1) continue;
          if (n.matches('input[type="search"]')) addSearchIcon(n);
          else if (n.querySelector) n.querySelectorAll('input[type="search"]').forEach(addSearchIcon);
        }
      }
    });
    searchWatch.observe(document.body, { childList: true, subtree: true });
  }

  function setupSearch(root = document) {
    setupSearchIcons(root);
    root.querySelectorAll("[data-search-open]").forEach((button) => {
      if (button.dataset.ready) return;
      button.dataset.ready = "1";
      const form = document.getElementById(button.getAttribute("aria-controls"));
      const header = form?.closest(".site-header");
      const input = form?.querySelector("input");
      if (!form || !header || !input) return;
      const close = (refocus) => {
        if (!header.classList.contains("is-search-open")) return;
        header.classList.remove("is-search-open");
        document.querySelectorAll(`[data-search-open][aria-controls="${form.id}"]`).forEach((b) =>
          b.setAttribute("aria-expanded", "false"),
        );
        if (refocus) (form.searchOpener || button).focus();
      };
      button.addEventListener("click", () => {
        form.searchOpener = button;
        if (form.offsetParent === null) {
          header.classList.add("is-search-open");
          button.setAttribute("aria-expanded", "true");
        }
        input.focus();
      });
      if (!form.dataset.searchReady) {
        form.dataset.searchReady = "1";
        form.addEventListener("keydown", (event) => {
          if (event.key === "Escape") close(true);
        });
        document.addEventListener("pointerdown", (event) => {
          if (!form.contains(event.target) && !event.target.closest("[data-search-open]")) close(false);
        });
      }
    });
  }

  /* Side menu (DASH-943). Groups are <details name="side-nav">, so the browser keeps one open at a time. Here: fold to icons
     only (the choice is kept in localStorage under the key in data-fold-key, and the root element carries side-nav-folded;
     an inline script in the page head can set the class before the first paint), the search button of a folded menu
     unfolds it first, and on phones the Menu button opens the menu as a drawer (focus moves in and stays in, Escape or a
     press on the backdrop closes it and focus returns to the button). */
  function setupSideNav(root = document) {
    root.querySelectorAll("[data-side-nav]").forEach((nav) => {
      if (nav.dataset.ready) return;
      nav.dataset.ready = "1";
      const html = document.documentElement;
      const key = nav.dataset.foldKey || "side-nav-folded";
      const fold = nav.querySelector("[data-side-nav-fold]");
      const search = nav.querySelector(".side-nav__search");
      const setFolded = (on, save) => {
        html.classList.toggle("side-nav-folded", on);
        if (fold) {
          fold.setAttribute("aria-expanded", String(!on));
          fold.setAttribute("title", on ? "Open the menu" : "Fold the menu");
          const words = fold.querySelector(".visually-hidden");
          if (words) words.textContent = on ? "Open the menu" : "Fold the menu";
        }
        if (save) {
          try { localStorage.setItem(key, on ? "1" : "0"); } catch (e) { /* private mode: it lasts for this page only */ }
        }
      };
      let saved = null;
      try { saved = localStorage.getItem(key); } catch (e) { /* ignore */ }
      // A demo of the menu inside a page (a live example) must not take over the page's own menu: it keeps its own fold
      // choice only when pressed, and it never takes the Menu button.
      const demo = !!nav.closest(".g-demo");
      if (!demo) setFolded(saved === "1");
      fold?.addEventListener("click", () => setFolded(!html.classList.contains("side-nav-folded"), true));
      search?.addEventListener("submit", (event) => {
        const input = search.querySelector("input");
        if (html.classList.contains("side-nav-folded") && !input.value.trim()) {
          event.preventDefault();
          setFolded(false, true);
          input.focus();
        }
      });
      const backdrop = document.querySelector("[data-side-nav-backdrop]");
      const opener = document.querySelector("[data-side-nav-open]");
      if (!opener || demo) return;
      const drawer = matchMedia("(max-width: 720px)");
      const close = (refocus = true) => {
        if (!html.classList.contains("side-nav-open")) return;
        html.classList.remove("side-nav-open");
        opener.setAttribute("aria-expanded", "false");
        if (backdrop) backdrop.hidden = true;
        document.removeEventListener("keydown", onKey, true);
        if (refocus) opener.focus();
      };
      const onKey = (event) => {
        if (event.key === "Escape") { event.stopPropagation(); close(); return; }
        if (event.key !== "Tab") return;
        const items = [...nav.querySelectorAll("a[href], button, input, summary")].filter((n) => (n.checkVisibility ? n.checkVisibility({ contentVisibilityAuto: true, visibilityProperty: true }) : n.offsetParent !== null)); // links in a closed group are skipped, not focusable
        if (!items.length) return;
        const first = items[0], last = items[items.length - 1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
      };
      opener.addEventListener("click", () => {
        html.classList.add("side-nav-open");
        opener.setAttribute("aria-expanded", "true");
        if (backdrop) backdrop.hidden = false;
        document.addEventListener("keydown", onKey, true);
        (nav.querySelector(".side-nav__search input") || nav.querySelector("a[href]"))?.focus();
      });
      backdrop?.addEventListener("click", () => close());
      nav.addEventListener("click", (event) => { if (event.target.closest("a[href]")) close(false); });
      drawer.addEventListener("change", (event) => { if (!event.matches) close(false); });
    });
  }

  /* Phone menu sections fold open; the section you are in starts open. */
  function setupFolds(root = document) {
    root.querySelectorAll(".phone-menu__section > button[aria-controls]").forEach((button) => {
      if (button.dataset.ready) return;
      button.dataset.ready = "1";
      button.addEventListener("click", () => {
        const list = document.getElementById(button.getAttribute("aria-controls"));
        const open = button.getAttribute("aria-expanded") !== "true";
        button.setAttribute("aria-expanded", String(open));
        list.hidden = !open;
      });
    });
  }

  /* Filter chips toggle aria-pressed. Help buttons show and hide their text. */
  function setupToggles(root = document) {
    root.querySelectorAll(".filter-chip").forEach((chip) => {
      if (chip.dataset.ready) return;
      chip.dataset.ready = "1";
      chip.addEventListener("click", () =>
        chip.setAttribute("aria-pressed", String(chip.getAttribute("aria-pressed") !== "true")),
      );
    });
    root.querySelectorAll(".help > button[aria-controls]").forEach((button) => {
      if (button.dataset.ready) return;
      button.dataset.ready = "1";
      const text = document.getElementById(button.getAttribute("aria-controls"));
      text.hidden = true;
      button.addEventListener("click", () => {
        text.hidden = !text.hidden;
        button.setAttribute("aria-expanded", String(!text.hidden));
      });
      button.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
          text.hidden = true;
          button.setAttribute("aria-expanded", "false");
        }
      });
    });
  }

  /* Copy: copies data-copy and says so in a toast (data-copied names it, such as "Address copied").
     Browsers only open the clipboard to https and localhost, and home servers are often plain http,
     so when it is refused, copy from a hidden text box instead. */
  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      const box = document.createElement("textarea");
      box.value = text;
      box.setAttribute("readonly", "");
      box.className = "visually-hidden";
      const back = document.activeElement;
      document.body.append(box);
      box.select();
      let done = false;
      try {
        done = document.execCommand("copy");
      } catch {
        done = false;
      }
      box.remove();
      back?.focus();
      return done;
    }
  }
  /* Go back (DASH-697): a button with data-history-back goes to the page before this one, and is hidden when there
     is none (a page opened in a new tab). It is a button, never a javascript: link. */
  function setupHistoryBack(root = document) {
    root.querySelectorAll("[data-history-back]").forEach((button) => {
      if (button.dataset.ready) return;
      button.dataset.ready = "1";
      if (history.length < 2) button.hidden = true;
      button.addEventListener("click", () => history.back());
    });
  }
  function setupCopy(root = document) {
    root.querySelectorAll("[data-copy]").forEach((button) => {
      if (button.dataset.ready) return;
      button.dataset.ready = "1";
      button.addEventListener("click", async () => {
        const text = button.dataset.copy;
        if (await copyText(text)) toast(button.dataset.copied || "Copied to the clipboard", { detail: button.dataset.copied ? text : undefined });
        else toast("Your browser did not allow copying", { tone: "warning", detail: `Select the text and copy it instead: ${text}` });
      });
    });
  }
  /* Toast (option C): toast("Follow saved", { detail, tone, action: { label, run } }).
     Tones: "success" (the default), "info", "warning" and "danger" (an error). Up to three stack in the
     corner, newest at the bottom; a new one pushes out the oldest that is not an error. Success and
     information stay 5 seconds (10 with an action), a warning 10, and an error until it is closed. Each
     waits while the pointer or keyboard focus is on it. Errors are read out at once (role="alert"), the
     rest politely (role="status"). Shortcuts: toast.error(message, options), toast.warning(...).
     Returns a function that closes it. Settings pages use savedNote() for success instead. */
  // Icons come from the page's own sprite (<use href="#i-name">) unless the app names a sprite file:
  // data-sprite="/icons/sprite.svg" on this script tag, or window.SharedComponentsSprite (Starboard sets it).
  const scriptSprite = document.currentScript?.dataset.sprite || "";
  // Words from an app or the page, made safe to put inside HTML.
  const escapeHtml = (text) =>
    String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const sprite = (name) =>
    `<svg class="i" aria-hidden="true" focusable="false"><use href="${window.SharedComponentsSprite || scriptSprite}#i-${name}"/></svg>`;
  const TONES = {
    success: { icon: "circle-check", time: 5000 },
    info: { icon: "info", time: 5000 },
    warning: { icon: "triangle-alert", time: 10000 },
    danger: { icon: "circle-alert", time: 0 },
  };
  function announcer(id, role) {
    let region = document.getElementById(id);
    if (!region) {
      region = document.createElement("div");
      region.id = id;
      region.className = "visually-hidden";
      region.setAttribute("role", role);
      document.body.append(region);
    }
    return region;
  }
  function toast(message, options = {}) {
    let stack = document.getElementById("toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.id = "toast-stack";
      stack.className = "toasts";
      document.body.append(stack);
    }
    const tone = TONES[options.tone] ? options.tone : "success";
    const item = document.createElement("div");
    item.className = "toast";
    item.dataset.tone = tone;
    item.innerHTML = `${sprite(TONES[tone].icon)}<span class="toast__text"><span class="toast__title"></span></span>`;
    item.querySelector(".toast__title").textContent = message;
    if (options.detail) {
      const detail = document.createElement("span");
      detail.className = "toast__detail";
      detail.textContent = options.detail;
      item.querySelector(".toast__text").append(detail);
    }
    if (options.action) {
      const action = document.createElement("button");
      action.type = "button";
      action.className = "btn btn--quiet btn--compact toast__action";
      action.textContent = options.action.label;
      action.addEventListener("click", () => {
        options.action.run?.();
        close();
      });
      item.append(action);
    }
    const shut = document.createElement("button");
    shut.type = "button";
    shut.className = "icon-btn icon-btn--bare toast__close";
    shut.setAttribute("aria-label", `Close message: ${message}`);
    shut.innerHTML = sprite("x");
    shut.addEventListener("click", () => close());
    item.append(shut);
    stack.append(item);
    while (stack.children.length > 3)
      (stack.querySelector('.toast:not([data-tone="danger"])') || stack.firstElementChild).remove();

    // Read out through a separate region, so the toast's own buttons stay out of the announcement.
    const region = announcer(tone === "danger" ? "toast-alert" : "toast-status", tone === "danger" ? "alert" : "status");
    region.textContent = "";
    setTimeout(() => (region.textContent = [message, options.detail].filter(Boolean).join(". ")), 50);

    let left = tone === "danger" ? 0 : Math.max(TONES[tone].time, options.action ? 10000 : 0);
    let started = Date.now();
    let timer = left ? setTimeout(close, left) : null;
    const pause = () => {
      if (!timer) return;
      clearTimeout(timer);
      timer = null;
      left -= Date.now() - started;
    };
    const resume = () => {
      if (!left || timer || item.matches(":hover, :focus-within")) return;
      started = Date.now();
      timer = setTimeout(close, Math.max(left, 2000));
    };
    item.addEventListener("pointerenter", pause);
    item.addEventListener("focusin", pause);
    item.addEventListener("pointerleave", resume);
    item.addEventListener("focusout", () => setTimeout(resume));
    function close() {
      clearTimeout(timer);
      const hadFocus = item.contains(document.activeElement);
      item.remove();
      if (hadFocus) document.querySelector("main")?.focus();
    }
    return close;
  }
  toast.error = (message, options = {}) => toast(message, { ...options, tone: "danger" });
  toast.warning = (message, options = {}) => toast(message, { ...options, tone: "warning" });

  /* Saved note (option D): savedNote(note) shows "Saved at 16:31" in a .saved-note beside the button that
     saved, and hides it at the next change in the same form or settings section. */
  function savedNote(note, text) {
    if (typeof note === "string") note = document.getElementById(note);  // a note found by its id, as a page drawn again keeps it
    if (!note) return;
    const now = new Date();
    const time = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
    note.setAttribute("role", "status");
    note.innerHTML = `${sprite("circle-check")}<span></span>`;
    note.querySelector("span").textContent = text || `Saved at ${time}`;
    note.hidden = false;
    const scope = note.closest("form, .settings-section") || document;
    const hide = () => {
      note.hidden = true;
      scope.removeEventListener("input", hide);
      scope.removeEventListener("change", hide);
    };
    scope.addEventListener("input", hide);
    scope.addEventListener("change", hide);
  }

  /* The note's place: savedSlot(id) is the empty .saved-note to put beside a button (hidden until savedNote(id, text) or
     savedHere(id, text) shows it). One way to make it and one way to show it, on every settings page. */
  function savedSlot(id) {
    const note = document.createElement("span");
    note.className = "saved-note";
    if (id) note.id = id;
    note.hidden = true;
    return note;
  }
  /* One saved notice (DASH-705): savedHere(where, text, options) says "Saved at 16:31" in a .saved-note.
     where is the note itself or its id (a note made with savedSlot), or nothing: then the note goes beside the control
     used last in a settings section (within 15 seconds), or, when that control was drawn again after the save, beside
     the same control drawn again, else at the foot of its section. A choice card or a tick in a group says it under the
     group. With no such control the words go to the polite status region instead, unless options.quiet, which only
     reports false (an app's toast uses that, so a success on a settings page says itself beside the control).
     options.page: the selector of a page where settings save as you go (default .page--settings). Returns true when a
     note was shown. savedNote is the same function for a note or an id. */
  const CONTROLS = "button, input, select, textarea";
  let lastControl = null;
  for (const type of ["click", "change"]) {
    document.addEventListener(type, (e) => {
      const control = e.target.closest?.(CONTROLS);
      // A confirm dialog closes before its answer comes, so the button that opened it stays the one in use.
      if (control && !control.closest(".toasts, dialog.dialog")) lastControl = { control, at: Date.now(), sectionHead: control.closest(".settings-section")?.getAttribute("aria-labelledby") || null };
    }, true);
  }
  /* The control used last ({ control, at, sectionHead }), for an app that puts an error beside it. */
  const lastUsed = () => lastControl;
  function besideLast(page) {
    if (!document.querySelector(page) || !lastControl || Date.now() - lastControl.at > 15000) return null;
    let { control, sectionHead } = lastControl;
    if (!control.isConnected) {  // drawn again after the save: focus is on the same control drawn again
      const now = document.activeElement;
      if (now?.matches?.(CONTROLS) && now.closest(".settings-section")?.getAttribute("aria-labelledby") === sectionHead) control = now;
    }
    let spot = null;
    if (control.isConnected && control.getClientRects().length && !control.closest(".side-panel, dialog")) {
      const holder = control.closest(".setting__control, .actions, .inline-save, .switch, .field, fieldset, .option-cards") || control;
      spot = holder.classList.contains("switch") && holder.closest(".setting__control") ? holder.closest(".setting__control") : holder;
    } else if (sectionHead) {
      const sec = document.getElementById(sectionHead)?.closest(".settings-section");
      if (!sec) return null;
      spot = [...sec.querySelectorAll(".actions")].pop() || sec.querySelector(".settings-section__head");
    }
    if (!spot) return null;
    const inside = spot.matches(".setting__control, .actions, .settings-section__head");
    let note = inside ? spot.querySelector(":scope > .saved-note") : spot.nextElementSibling?.matches(".saved-note") ? spot.nextElementSibling : null;
    if (!note) {
      note = savedSlot();
      if (inside) spot.append(note); else spot.after(note);
    }
    return note;
  }
  function savedHere(where, text, options = {}) {
    if (where) { savedNote(where, text); return true; }
    const note = besideLast(options.page || ".page--settings");
    if (note) { savedNote(note, text === "Saved" ? "" : text); return true; }
    if (!options.quiet) say(text || "Saved");
    return false;
  }

  /* Display and accessibility: theme, text size and reading aids are classes on <html>. Inputs carry
     data-display="theme|text|motion|contrast|underline|spacing|shadows" (shadows: a switch that sets data-shadows="off" on <html>). Light is the default (owner, 18 November 2026);
     theme "system" (Match device) sets data-theme to the device's choice and follows it when it changes.
     Reduce motion is a switch, or radios valued "device" (follows the device), "on" (always still) and
     "off" (full movement, even when the device asks for less). A form with data-display-save="<key>" keeps the choices in
     this browser and restores them; a [data-display-reset] button inside it, or one anywhere with
     data-display-reset="<key>", goes back to the defaults written in the markup. An app that saves to the person's account leaves data-display-save off. */
  /* Whether to keep still: Reduce motion On (pref-motion) always; Off (pref-motion-off) never, even when the device
     asks for less movement; Match device (neither class) follows the device (DASH-437). Every movement in the
     library asks this, never the media query alone. */
  const motionStill = () => {
    const html = document.documentElement;
    if (html.classList.contains("pref-motion")) return true;
    if (html.classList.contains("pref-motion-off")) return false;
    return Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);
  };
  /* The theme on <html>: light, dark, soft-dark, or the device's choice for "system". Exported as SharedComponents.applyTheme. */
  const darkQuery = window.matchMedia?.("(prefers-color-scheme: dark)");
  let followDevice = false;
  function applyTheme(value) {
    const html = document.documentElement;
    followDevice = value === "system";
    // "soft-dark" is Dark with a softer set of colours (DASH-716): data-theme stays "dark" and data-dark="soft" is added.
    html.dataset.theme = followDevice ? (darkQuery?.matches ? "dark" : "light") : value === "dark" || value === "soft-dark" ? "dark" : "light";
    if (value === "soft-dark") html.dataset.dark = "soft";
    else delete html.dataset.dark;
  }
  darkQuery?.addEventListener?.("change", () => followDevice && applyTheme("system"));
  function applyDisplay(input) {
    const html = document.documentElement;
    const kind = input.dataset.display;
    if (input.type === "radio" && !input.checked) return;
    if (kind === "theme") applyTheme(input.value);
    if (kind === "text")
      ["125", "150", "175"].forEach((size) =>
        html.classList.toggle(`pref-text-${size}`, input.value === size),
      );
    if (kind === "motion" && input.type === "radio") {
      html.classList.toggle("pref-motion", input.value === "on");
      html.classList.toggle("pref-motion-off", input.value === "off");
    }
    else if (kind === "shadows") {
      if (input.checked) html.dataset.shadows = "off";
      else delete html.dataset.shadows;
    }
    else if (["contrast", "spacing", "motion", "underline"].includes(kind))
      html.classList.toggle(`pref-${kind}`, input.checked);
  }
  function setupDisplay(root = document) {
    root.querySelectorAll("[data-display]").forEach((input) => {
      if (input.dataset.ready) return;
      input.dataset.ready = "1";
      input.addEventListener("change", () => applyDisplay(input));
    });
    root.querySelectorAll("[data-display-save]").forEach((form) => {
      if (form.dataset.displayReady) return;
      form.dataset.displayReady = "1";
      const key = form.dataset.displaySave;
      const inputs = [...form.querySelectorAll("[data-display]")];
      const save = () => {
        const prefs = {};
        for (const el of inputs) {
          if (el.type === "radio" && el.checked) prefs[el.dataset.display] = el.value;
          if (el.type === "checkbox") prefs[el.dataset.display] = el.checked;
        }
        try {
          localStorage.setItem(key, JSON.stringify(prefs));
        } catch {}
      };
      let prefs = {};
      try {
        prefs = JSON.parse(localStorage.getItem(key) || "{}");
      } catch {}
      for (const el of inputs) {
        const value = prefs[el.dataset.display];
        if (value === undefined) continue;
        if (el.type === "radio") el.checked = el.value === value;
        if (el.type === "checkbox") el.checked = value;
      }
      inputs.forEach(applyDisplay);
      form.addEventListener("change", save);
      const reset =
        form.querySelector("[data-display-reset]") ||
        document.querySelector(`[data-display-reset="${key}"]`);
      reset?.addEventListener("click", () => {
        for (const el of inputs) el.checked = el.defaultChecked;
        try {
          localStorage.removeItem(key);
        } catch {}
        inputs.forEach(applyDisplay);
      });
    });
  }

  /* Shelf (UX-30): a .shelf-scroller with a .shelf-track and two .shelf-edge arrows. An edge shows
     only when there are more books that way; each arrow press moves one screen less one cover (a jump
     with reduced motion); tabbing to a book scrolls it fully into view. */
  function setupShelves(root = document) {
    root.querySelectorAll(".shelf-scroller").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const track = box.querySelector(".shelf-track");
      const start = box.querySelector(".shelf-edge--start");
      const end = box.querySelector(".shelf-edge--end");
      const update = () => {
        const from = Math.abs(track.scrollLeft);  // from the start edge: scrollLeft counts back from 0 when the row reads right to left
        start.hidden = from <= 2;
        end.hidden = from + track.clientWidth >= track.scrollWidth - 2;
      };
      box.addEventListener("click", (event) => {
        const arrow = event.target.closest(".shelf-arrow");
        if (!arrow) return;
        const first = track.firstElementChild;
        const gap = parseFloat(getComputedStyle(track).columnGap) || 0;
        const step = Math.max(track.clientWidth - (first ? first.getBoundingClientRect().width + gap : 0), 100);
        const still = motionStill();
        const way = getComputedStyle(track).direction === "rtl" ? -1 : 1;
        track.scrollBy({ left: way * (arrow.closest(".shelf-edge--start") ? -1 : 1) * step, behavior: still ? "instant" : "smooth" });
      });
      track.addEventListener("focusin", (event) => event.target.closest(".shelf-track > *")?.scrollIntoView({ block: "nearest", inline: "nearest" }));
      track.addEventListener("scroll", update, { passive: true });
      new ResizeObserver(update).observe(track);
      update();
    });
  }

  /* A to Z jump list (.az-jump). Letters come from the sort title ("The Expanse" under E, "Émile" under E,
     "24" under #): azLetter(title). azJump(nav, letters, noun) draws # and A to Z into the nav, with the letters
     not in the Set shown but not choosable, named "M, no books" from the noun (or the nav's data-noun), or
     "M, none" without one. The row is one Tab stop: Arrow keys, Home and End move between
     the letters that have titles, Enter jumps. A jump scrolls to the heading (#letter-a) and moves focus to it.
     When the heading is not on the page yet (a wall that shows 40 at a time), the nav fires a cancelable
     "az-jump" event with detail.letter: the app shows more, then calls azGo(nav, letter). The letter in
     view gets aria-current="location". */
  const AZ = ["#", ..."ABCDEFGHIJKLMNOPQRSTUVWXYZ"];
  const ARTICLES = /^(the|a|an)\s+/i;
  function azLetter(title) {
    const first = String(title || "").trim().replace(ARTICLES, "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/^[^\p{L}\p{N}]+/u, "").charAt(0).toUpperCase();
    return first >= "A" && first <= "Z" ? first : "#";
  }
  const azId = (letter) => (letter === "#" ? "letter-num" : `letter-${letter.toLowerCase()}`);
  function azJump(nav, letters, noun = nav.dataset.noun) {
    const list = nav.querySelector("ol") || nav.appendChild(document.createElement("ol"));
    list.replaceChildren(...AZ.map((letter) => {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.className = "az-jump__letter";
      a.textContent = letter;
      a.dataset.letter = letter;
      if (letters.has(letter)) a.href = `#${azId(letter)}`;
      else {
        a.setAttribute("aria-disabled", "true");
        a.setAttribute("role", "link");
        a.setAttribute("aria-label", `${letter === "#" ? "Numbers" : letter}, ${noun ? `no ${noun}` : "none"}`);
      }
      li.append(a);
      return li;
    }));
    setupAzJump(nav.parentNode || document);
  }
  function azGo(nav, letter) {
    const heading = document.getElementById(azId(letter));
    if (!heading) return false;
    const still = motionStill();
    if (!heading.hasAttribute("tabindex")) heading.setAttribute("tabindex", "-1");
    heading.scrollIntoView({ block: "start", behavior: still ? "instant" : "smooth" });
    heading.focus({ preventScroll: true });
    azCurrent(nav, letter);
    return true;
  }
  function azCurrent(nav, letter) {
    nav.querySelectorAll(".az-jump__letter").forEach((a) => {
      if ((a.dataset.letter || a.textContent.trim()) === letter) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    });
  }
  function setupAzJump(root = document) {
    const navs = root.matches?.(".az-jump") ? [root] : root.querySelectorAll(".az-jump");
    navs.forEach((nav) => {
      const live = () => [...nav.querySelectorAll(".az-jump__letter[href]")];
      const rove = (target) => live().forEach((a) => a.setAttribute("tabindex", a === target ? "0" : "-1"));
      rove(nav.querySelector('.az-jump__letter[aria-current="location"][href]') || live()[0]);
      if (nav.dataset.ready) return;
      nav.dataset.ready = "1";
      nav.addEventListener("keydown", (event) => {
        const list = live();
        const at = list.indexOf(document.activeElement);
        if (at < 0) return;
        const go = { ArrowRight: at + 1, ArrowDown: at + 1, ArrowLeft: at - 1, ArrowUp: at - 1, Home: 0, End: list.length - 1 }[event.key];
        if (go === undefined) return;
        event.preventDefault();
        const next = list[Math.max(0, Math.min(list.length - 1, go))];
        rove(next);
        next.focus();
        next.scrollIntoView({ block: "nearest", inline: "nearest" });
      });
      nav.addEventListener("click", (event) => {
        const a = event.target.closest(".az-jump__letter");
        if (!a) return;
        event.preventDefault();
        if (!a.hasAttribute("href")) return;
        rove(a);
        const letter = a.dataset.letter || a.textContent.trim();
        if (azGo(nav, letter)) return;
        nav.dispatchEvent(new CustomEvent("az-jump", { bubbles: true, cancelable: true, detail: { letter } }));
      });
      // The letter in view: the last heading above the middle of the screen.
      let raf = 0;
      const track = () => {
        raf = 0;
        const line = nav.getBoundingClientRect().bottom + 8;
        const headings = [...document.querySelectorAll(".wall-letter[id^='letter-']")];
        let current = headings[0] || null; // at the top of a wall, its first letter
        headings.forEach((h) => {
          if (h.getBoundingClientRect().top <= line + 40) current = h;
        });
        const letter = current ? (current.id === "letter-num" ? "#" : current.id.slice(7).toUpperCase()) : null;
        if (letter && nav.querySelector('[aria-current="location"]')?.textContent.trim() !== letter) azCurrent(nav, letter);
      };
      addEventListener("scroll", () => { raf ||= requestAnimationFrame(track); }, { passive: true });
      raf = requestAnimationFrame(track);
    });
  }

  /* Sortable list (UX-51): rows put in order, such as qualities best first. Each row has Move up and Move down
     buttons (the keyboard and screen reader way, and the way on a phone), and a handle to drag with a mouse or a
     finger. A row can be a marker, such as "Stop upgrading here", moved the same way. Each move says where the row is
     now, keeps the keyboard on the button pressed, and sends a "sortable-change" event with the new order (each
     row's data-value) for the app to save. Buttons are never disabled: at an end they say so instead. */
  function sortableLabel(row) {
    return (row.querySelector(".sortable__label")?.textContent || row.textContent).trim();
  }
  function sortableMoved(list, row, said) {
    const rows = [...list.querySelectorAll(":scope > .sortable__row")];
    const where = rows.indexOf(row) + 1;
    announcer("sortable-status", "status").textContent = said || `${sortableLabel(row)}: ${where} of ${rows.length}`;
    list.dispatchEvent(new CustomEvent("sortable-change", { bubbles: true, detail: { order: rows.map((r) => r.dataset.value), moved: row.dataset.value } }));
  }
  function sortableMove(list, row, by) {
    const sibling = by < 0 ? row.previousElementSibling : row.nextElementSibling;
    if (!sibling || !sibling.classList.contains("sortable__row")) {
      announcer("sortable-status", "status").textContent = `${sortableLabel(row)} is already ${by < 0 ? "first" : "last"}`;
      return;
    }
    if (by < 0) sibling.before(row);
    else sibling.after(row);
    sortableMoved(list, row);
  }
  function setupSortables(root = document) {
    root.querySelectorAll(".sortable").forEach((list) => {
      if (list.dataset.ready) return;
      list.dataset.ready = "1";
      list.addEventListener("click", (event) => {
        const button = event.target.closest("[data-move]");
        if (!button || !list.contains(button)) return;
        sortableMove(list, button.closest(".sortable__row"), button.dataset.move === "up" ? -1 : 1);
        button.focus();
      });
      // Dragging by the handle: the row follows the pointer and settles between the rows either side.
      let dragging = null;
      list.addEventListener("pointerdown", (event) => {
        const handle = event.target.closest(".sortable__handle");
        if (!handle || !list.contains(handle) || event.button > 0) return;
        dragging = handle.closest(".sortable__row");
        dragging.classList.add("is-dragging");
        handle.setPointerCapture(event.pointerId);
        event.preventDefault();
      });
      list.addEventListener("pointermove", (event) => {
        if (!dragging) return;
        const rows = [...list.querySelectorAll(":scope > .sortable__row:not(.is-dragging)")];
        const after = rows.find((r) => { const box = r.getBoundingClientRect(); return event.clientY < box.top + box.height / 2; });
        if (after) { if (dragging.nextElementSibling !== after) after.before(dragging); }
        else if (list.lastElementChild !== dragging) list.append(dragging);
      });
      const drop = () => {
        if (!dragging) return;
        dragging.classList.remove("is-dragging");
        sortableMoved(list, dragging);
        dragging = null;
      };
      list.addEventListener("pointerup", drop);
      list.addEventListener("pointercancel", drop);
    });
  }

  /* Load more as the end comes into view (UX-52): infinite scroll that keeps a real Show more button.
     SharedComponents.loadMore(box, { load, items, noun, pageSize, auto, maxAuto, said }) wires one .load-more:
     - The button is always there and always works: keyboard and screen reader users, a setting that asks for the
       button, Reduce motion, a browser without IntersectionObserver, and a page whose script failed all use it.
       Pressing it moves focus to the first new item, so reading carries on there.
     - Otherwise one IntersectionObserver per list watches the box (no scroll handlers) and loads the next page as
       the box comes within 600px of the screen. Focus stays where it was.
     - After maxAuto pages in a row (3) it stops and waits for the button, so the footer stays in reach; the button
       starts a new run. reset() starts again (a new search, a filter or an A to Z jump).
     - While loading, a visible line says "Loading the next 40"; then a polite status says "40 more shown".
     load() fetches and adds the next page and returns how many it added (0 or nothing: nothing more, or busy).
     items: a selector or a function giving the list's items, to find the first new one after Show more.
     auto: true, false or a function read each time (such as the person's setting). Returns { more, reset, destroy }. */
  function loadMoreFocus(item) {
    if (!item) return;
    const to = item.matches("a[href], button") ? item : item.querySelector("a[href]") || item.querySelector("button") || item; // the title link first
    if (!to.matches("a[href], button, input, select, textarea, [tabindex]")) to.setAttribute("tabindex", "-1");
    to.focus();
  }
  function loadMore(box, options = {}) {
    if (!box) return null;
    box._loadMore?.destroy();
    const button = box.matches("button") ? box : box.querySelector("button");
    const holder = box.matches("button") ? box.parentNode : box;
    const size = options.pageSize || 40;
    const maxAuto = options.maxAuto ?? 3;
    const noun = options.noun ? ` ${options.noun}` : "";
    const said = options.said || ((n) => `${n.toLocaleString("en-GB")} more${noun} shown`);
    const items = () => [...(typeof options.items === "function" ? options.items() : options.items ? document.querySelectorAll(options.items) : [])];
    let line = holder?.querySelector(":scope > .load-more__status");
    if (!line && holder) {
      line = document.createElement("p");
      line.className = "load-more__status";
      line.hidden = true;
      if (button) button.before(line);
      else holder.append(line);
    }
    const show = (text) => {
      if (!line) return;
      line.textContent = text || "";
      line.hidden = !text;
    };
    const tell = (words) => {
      const region = announcer("load-more-status", "status");
      region.textContent = "";
      setTimeout(() => (region.textContent = words), 50);
    };
    let busy = false;
    let run = 0;
    let paused = false;
    let watch = null;
    const shown = () => box.isConnected && !box.hidden && !box.closest("[hidden]");
    const autoOn = () => (typeof options.auto === "function" ? options.auto() : options.auto !== false) && !motionStill();
    const look = () => {
      if (!watch) return;
      watch.unobserve(box);
      watch.observe(box);
    };

    async function more(byButton) {
      if (busy || !shown()) return 0;
      busy = true;
      const before = items().length;
      button?.setAttribute("aria-disabled", "true"); // not disabled, so focus stays on it
      show(`Loading the next ${size.toLocaleString("en-GB")}${noun}`);
      let n = 0;
      try {
        n = Number(await options.load?.()) || 0;
      } catch {
        busy = false;
        paused = true;
        button?.removeAttribute("aria-disabled");
        show(`The next ${size.toLocaleString("en-GB")}${noun} could not be loaded. Select Show more to try again.`);
        tell(`The next ${size.toLocaleString("en-GB")}${noun} could not be loaded`);
        return 0;
      }
      busy = false;
      button?.removeAttribute("aria-disabled");
      show("");
      if (!n) return 0;
      let words = said(n);
      if (byButton) {
        run = 0;
        paused = false;
        loadMoreFocus(items()[before]);
      } else {
        run += 1;
        if (run >= maxAuto && shown()) {
          paused = true;
          show("Paused here so you can reach the end of the page");
          words += ". Paused here so you can reach the end of the page";
        }
      }
      tell(words);
      if (!paused) look(); // still near the end (a short page, a tall screen): look again, with no scroll handler
      return n;
    }
    const onClick = (event) => {
      event.preventDefault();
      if (button.getAttribute("aria-disabled") !== "true") more(true);
    };
    button?.addEventListener("click", onClick);
    if ("IntersectionObserver" in window) {
      watch = new IntersectionObserver((seen) => {
        if (!paused && !busy && seen.some((s) => s.isIntersecting) && autoOn()) more(false);
      }, { rootMargin: options.rootMargin || "0px 0px 600px 0px" });
      watch.observe(box);
    }
    const handle = {
      more: () => more(true),
      reset() {
        run = 0;
        paused = false;
        show("");
        look();
      },
      destroy() {
        watch?.disconnect();
        button?.removeEventListener("click", onClick);
        delete box._loadMore;
      },
      get paused() {
        return paused;
      },
    };
    box._loadMore = handle;
    return handle;
  }

  /* Side tree (.side-tree): the folding side menu is details and summary, so it needs no script. This only makes
     sure the page you are on is shown: its area and group open, and the link in view inside a menu that scrolls
     (only the menu scrolls, never the page). */
  function setupSideTrees(root = document) {
    root.querySelectorAll(".side-tree").forEach((tree) => {
      if (tree.dataset.ready) return;
      tree.dataset.ready = "1";
      const here = tree.querySelector('a[aria-current="page"]');
      if (!here) return;
      for (let d = here.closest("details"); d; d = d.parentElement.closest("details")) d.open = true;
      const box = tree.closest("[data-side-scroll]") || tree;
      if (box.scrollHeight > box.clientHeight) box.scrollTop = here.offsetTop - box.offsetTop - box.clientHeight / 3;
    });
  }

  /* Problem solver (.solver[data-solver]): with no script, the whole tree of questions is a nested list of links.
     With it, one question at a time: each answer that leads to another question is a button, each that leads to an
     article is a link. The new question's heading takes the focus and a polite message says which question it is;
     Back returns to the last question with the focus on the answer chosen; Start again goes back to the first. */
  function setupSolvers(root = document) {
    root.querySelectorAll(".solver[data-solver]").forEach((solver) => {
      if (solver.dataset.ready) return;
      solver.dataset.ready = "1";
      const tree = solver.querySelector(".solver__node");
      if (!tree) return;
      const live = announcer("solver-announcer", "status");
      const step = document.createElement("div");
      step.className = "solver__step";
      const path = [];
      const show = (node, focusChoice) => {
        step.replaceChildren();
        const depth = path.length + 1;
        const progress = document.createElement("p");
        progress.className = "solver__progress";
        progress.textContent = `Question ${depth}`;
        const h = document.createElement("h2");
        h.tabIndex = -1;
        h.textContent = node.querySelector(":scope > .solver__question").textContent;
        const list = document.createElement("ul");
        list.className = "solver__options";
        let again = null;
        node.querySelectorAll(":scope > .solver__answers > li").forEach((li, i) => {
          const item = document.createElement("li");
          const link = li.querySelector(":scope > a");
          const next = li.querySelector(":scope > .solver__node");
          if (next) {
            const b = document.createElement("button");
            b.type = "button";
            b.className = "btn";
            b.textContent = li.querySelector(":scope > .solver__choice").textContent;
            b.addEventListener("click", () => { path.push([node, i]); show(next); });
            item.append(b);
            if (focusChoice === i) again = b;
          } else if (link) {
            const a = link.cloneNode(true);
            a.className = "btn";
            item.append(a);
            if (focusChoice === i) again = a;
          }
          list.append(item);
        });
        const nav = document.createElement("div");
        nav.className = "solver__nav";
        if (path.length) {
          const back = document.createElement("button");
          back.type = "button";
          back.className = "btn btn--quiet";
          back.textContent = "Back";
          back.addEventListener("click", () => { const [prev, i] = path.pop(); show(prev, i); });
          const restart = document.createElement("button");
          restart.type = "button";
          restart.className = "btn btn--quiet";
          restart.textContent = "Start again";
          restart.addEventListener("click", () => { path.length = 0; show(tree); });
          nav.append(back, restart);
        }
        step.append(progress, h, list, nav);
        if (focusChoice !== undefined && again) again.focus();
        else if (solver.classList.contains("is-live")) h.focus();
        if (solver.classList.contains("is-live")) {
          live.textContent = "";
          setTimeout(() => { live.textContent = `Question ${depth}: ${h.textContent}`; }, 50);
        }
      };
      tree.hidden = true;
      solver.append(step);
      show(tree);
      solver.classList.add("is-live");
    });
  }

  /* Header fit (DASH-437): the header gives way in steps when its items do not fit, instead of cutting menu items off
     or squeezing the search box to a few letters. Each step is tried only while something still does not fit:
       1. the search box becomes the Search button (.site-header.is-search-folded), opening it as a row under the header;
       2. Help and Display show their icons only (.is-actions-compact);
       3. a level 1 menu in the bar moves into the Menu button's slide-out (.is-crowded), as on phones.
     A level 2 menu (.site-header__tabs) is the tabs part: what does not fit moves to More. It measures again whenever
     anything in the header changes size: the window, the text size or spacing chosen in Display, a name arriving
     after the page loads, the font loading. One ResizeObserver, no timers. */
  const HEADER_STEPS = ["is-search-folded", "is-actions-compact", "is-crowded"];
  function fitHeader(header) {
    if (!header || header.classList.contains("is-search-open")) return;
    const bar = header.querySelector(".site-header__bar");
    const main = bar?.querySelector(":scope > .tabs");
    const input = bar?.querySelector(".site-header__search input");
    const shown = (e) => !!e && e.getClientRects().length > 0;
    const overflows = (e) => shown(e) && e.scrollWidth > e.clientWidth + 1;
    const narrow = () => shown(input) && input.clientWidth < Math.max(150, 6 * parseFloat(getComputedStyle(input).fontSize));
    const fits = () => !overflows(main) && !overflows(bar) && !narrow();
    header.classList.remove(...HEADER_STEPS);
    const steps = HEADER_STEPS.map((step) => () => header.classList.add(step));
    for (const step of steps) {
      if (fits()) break;
      step();
    }
  }
  function setupHeaderFit(root = document) {
    root.querySelectorAll(".site-header").forEach((header) => {
      if (header.dataset.fitReady) return;
      header.dataset.fitReady = "1";
      let queued = false;
      const fit = () => {
        if (queued) return;
        queued = true;
        requestAnimationFrame(() => { queued = false; fitHeader(header); });
      };
      const watch = new ResizeObserver(fit);
      const bar = header.querySelector(".site-header__bar");
      if (bar) [bar, ...bar.children].forEach((e) => watch.observe(e));
      header.querySelectorAll(".site-header__actions > *").forEach((e) => watch.observe(e));
      document.fonts?.ready.then(fit);
      fitHeader(header);
    });
  }

  /* ---- Added on 20 November 2026: log viewer, tabs, combobox, sparkline and gauge, pagination, error summary,
     secret field, schedule picker, tag input, popover and alerts, page banner, tooltip and command palette. Each
     part waits until it is on the page, and listens only while it is open. LIBRARY.md has the rules.

     Parts (22 November 2026, Starboard DASH-507): a region from "part: name" to "/part" can be left out of this
     file and loaded as its own file, only on the pages that use it. tools/parts.py makes the two forms from this one
     source: the core (this file without the parts) and parts/name.js for each. A part reaches the helpers below
     through SharedComponents.kit, adds its own set-up with SharedComponents.addSetup, and puts what it exports on
     SharedComponents. A line that ends "// part" belongs to the parts and is left out of the core.
     LIBRARY.md, Parts, has the rules. ---- */
  const num = (n) => Number(n).toLocaleString("en-GB");
  const fold = (s) => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const andList = (list) => (list.length < 2 ? list.join("") : `${list.slice(0, -1).join(", ")} and ${list[list.length - 1]}`);
  /* Counts and clock times in words. plural(3, "disk") is "3 disks"; plural(1, "series", "series") is "1 series"; the
     words may be one array, plural(n, ["film", "films"]). The number has its thousands separator (1,250 files).
     clock(date) is the time of day as 14:05, the same everywhere; with no date it is now. */
  const plural = (n, one, many) => {
    const [single, several] = Array.isArray(one) ? one : [one, many || `${one}s`];
    return `${num(n)} ${Number(n) === 1 ? single : several}`;
  };
  const clock = (when = new Date()) => formatWhen(when, "time");
  /* Dates and times, one standard (DASH-601, 25 December 2026). formatWhen(when, style, options): when is a Date, an ISO
     string or milliseconds. The names are written here, not by the browser, so every browser says the same.
     time 14:05 · day 26 Nov · dayTime Thu 26 Nov, 14:05 · date 26 November 2026 · weekday Thursday 26 November ·
     month November 2026 · at "at 14:05", "yesterday at 21:04", "on 26 Nov at 14:05" (after a word such as Checked) ·
     ago "30 seconds ago", "2 hours ago", "yesterday at 21:04", then dayTime: only where a page already says ago.
     day, dayTime and weekday add the year only when it is not this year. options: seconds (14:05:09 in time and
     dayTime), now (the moment to count from, for tests). An empty or wrong date gives "". */
  const WHEN_DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const WHEN_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  function formatWhen(when, style = "dayTime", options = {}) {
    if (when == null || when === "") return "";
    const d = new Date(when);
    if (Number.isNaN(d.getTime())) return "";
    const now = options.now == null ? new Date() : new Date(options.now);
    const two = (n) => String(n).padStart(2, "0");
    const time = `${two(d.getHours())}:${two(d.getMinutes())}${options.seconds ? `:${two(d.getSeconds())}` : ""}`;
    const year = d.getFullYear() === now.getFullYear() ? "" : ` ${d.getFullYear()}`;
    const month = WHEN_MONTHS[d.getMonth()];
    const day = `${d.getDate()} ${month.slice(0, 3)}${year}`;
    const sameDay = (a, b) => a.toDateString() === b.toDateString();
    const yesterday = sameDay(d, new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1));
    if (style === "time") return time;
    if (style === "day") return day;
    if (style === "date") return `${d.getDate()} ${month} ${d.getFullYear()}`;
    if (style === "weekday") return `${WHEN_DAYS[d.getDay()]} ${d.getDate()} ${month}${year}`;
    if (style === "month") return `${month} ${d.getFullYear()}`;
    if (style === "at") return sameDay(d, now) ? `at ${time}` : yesterday ? `yesterday at ${time}` : `on ${day} at ${time}`;
    if (style === "ago") {
      const secs = Math.max(0, Math.round((now - d) / 1000));
      if (secs < 5) return "a moment ago";
      if (secs < 60) return `${secs} seconds ago`;
      if (secs < 3600) return `${plural(Math.round(secs / 60), "minute")} ago`;
      if (secs < 86400 && sameDay(d, now)) return `${plural(Math.round(secs / 3600), "hour")} ago`;
      if (secs < 172800 && yesterday) return `yesterday at ${time}`;
    }
    return `${WHEN_DAYS[d.getDay()].slice(0, 3)} ${day}, ${time}`;
  }
  /* Check now and the checked line (DASH-601): checkNow({ id, className, words }) returns the button that asks again
     (the refresh icon and "Check now"; a plug-in says the same). checkedLine(when, { lower }) is "Checked at 14:05",
     "Checked yesterday at 21:04" or "Checked on 26 Nov at 14:05"; lower starts it "checked", for the end of a line. */
  function checkNow(options = {}) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = options.className || "btn";
    if (options.id) button.id = options.id;
    button.innerHTML = `${sprite("refresh-cw")}<span>${escapeHtml(options.words || "Check now")}</span>`;
    return button;
  }
  const checkedLine = (when, options = {}) => `${options.lower ? "c" : "C"}hecked ${formatWhen(when, "at", options)}`;
  /* Say something through the shared polite region (or the alert region when urgent). Never put a secret in it. */
  function say(text, urgent = false) {
    const region = announcer(urgent ? "toast-alert" : "toast-status", urgent ? "alert" : "status");
    region.textContent = "";
    setTimeout(() => (region.textContent = text), 50);
  }
  // A part's own polite region, inside it, so it is still heard inside a modal dialog.
  function ownStatus(box) {
    let region = box.querySelector(":scope > .visually-hidden[role='status']");
    if (!region) {
      region = document.createElement("p");
      region.className = "visually-hidden";
      region.setAttribute("role", "status");
      box.append(region);
    }
    return (text) => {
      region.textContent = "";
      setTimeout(() => (region.textContent = text), 50);
    };
  }

  /* Tabs that do not fit: .tabs.tabs--overflow holds a .tabs__list of .tabs__tab (buttons with role="tab" in a
     tablist, or links in nav.tabs--links). Those that do not fit are hidden and listed in a "More" menu after the
     last one; the current tab inside it makes More current. Arrow keys, Home and End move across the visible tabs
     and More; Enter, Space or Down on More opens the menu. It fits again when the width or text size changes. */
  let tabsMoreCount = 0;
  function setupTabsOverflow(root = document) {
    root.querySelectorAll(".tabs--overflow").forEach((box) => {
      const list = box.querySelector(".tabs__list");
      if (!list || box.dataset.overflowReady) return;
      box.dataset.overflowReady = "1";
      const asTabs = list.getAttribute("role") === "tablist";
      const bar = document.createElement("div");
      bar.className = "tabs__bar";
      list.before(bar);
      bar.append(list);
      const id = `tabs-more-${++tabsMoreCount}`;
      const more = document.createElement("div");
      more.className = "tabs__more menu-wrap";
      more.hidden = true;
      more.innerHTML = `<button class="tabs__tab tabs__more-btn" type="button" aria-haspopup="menu" aria-controls="${id}" tabindex="-1"><span>More</span><span class="visually-hidden"></span>${sprite("chevron-down")}</button><div class="menu" id="${id}" role="menu" aria-label="More tabs" hidden></div>`;
      bar.append(more);
      const button = more.querySelector("button");
      const menu = more.querySelector(".menu");
      setupMenus(more);
      const tabs = () => [...list.querySelectorAll(".tabs__tab")];
      const current = (tab) => tab.getAttribute("aria-selected") === "true" || tab.getAttribute("aria-current") === "page";
      const visible = () => tabs().filter((tab) => !tab.hidden);
      // A tab the page itself hides (a plug-in that is not added) stays hidden and is not counted; the tabs this folds into More
      // are marked data-tabs-folded, so they can be put back before measuring.
      function fit() {
        tabs().forEach((tab) => { if (tab.dataset.tabsFolded) { tab.hidden = false; delete tab.dataset.tabsFolded; } });
        tabs().forEach((tab) => { tab.style.maxWidth = ""; tab.style.boxSizing = ""; tab.style.overflow = ""; tab.style.textOverflow = ""; });
        const all = tabs().filter((tab) => !tab.hidden);
        more.hidden = true;
        const gap = parseFloat(getComputedStyle(list).columnGap) || 0;
        const widths = all.map((tab) => tab.getBoundingClientRect().width);
        const total = widths.reduce((sum, w) => sum + w, 0) + gap * Math.max(0, all.length - 1);
        let keep = all.length;
        if (total > bar.clientWidth + 0.5) {
          more.hidden = false;
          const room = bar.clientWidth - more.getBoundingClientRect().width - gap;
          keep = 0;
          let used = 0;
          for (const w of widths) {
            used += (keep ? gap : 0) + w;
            if (used > room) break;
            keep += 1;
          }
          keep = Math.max(keep, 1);
          if (keep === 1 && widths[0] > room) {  // one tab wider than the room shortens with an ellipsis rather than running under More (DASH-1004)
            const first = all[0];
            first.style.maxWidth = `${Math.max(room, 0)}px`; first.style.boxSizing = "border-box"; first.style.overflow = "hidden"; first.style.textOverflow = "ellipsis";
          }
          all.forEach((tab, i) => { if (i >= keep) { tab.hidden = true; tab.dataset.tabsFolded = "1"; } });
        }
        const hiddenTabs = all.filter((tab) => tab.dataset.tabsFolded);
        menu.replaceChildren(...hiddenTabs.map((tab) => {
          const item = document.createElement(asTabs ? "button" : "a");
          item.setAttribute("role", asTabs ? "menuitemradio" : "menuitem");
          if (asTabs) {
            item.type = "button";
            item.setAttribute("aria-checked", String(current(tab)));
            item.addEventListener("click", () => tab.click());
          } else {
            item.href = tab.getAttribute("href");
            if (current(tab)) item.setAttribute("aria-current", "page");
          }
          [...tab.childNodes].forEach((node) => item.append(node.cloneNode(true)));
          item.querySelectorAll("[id]").forEach((el) => el.removeAttribute("id"));
          return item;
        }));
        const inMore = hiddenTabs.some(current);
        button.toggleAttribute("data-current", inMore);
        button.querySelector(".visually-hidden").textContent = inMore ? " (holds the current tab)" : "";
        if (asTabs) {
          // One Tab stop for the list: the chosen tab, or More when the chosen tab is inside it.
          button.tabIndex = inMore ? 0 : -1;
          if (inMore) all.forEach((tab) => { tab.tabIndex = -1; });
        } else {
          button.tabIndex = 0;
        }
        watch.takeRecords();  // what this changed is not a reason to measure again
      }
      const stops = () => (more.hidden ? visible() : [...visible(), button]);
      box.addEventListener("keydown", (event) => {
        const row = stops();
        const at = row.indexOf(document.activeElement);
        if (at < 0 || !["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
        const inList = document.activeElement !== button;
        const wraps = (event.key === "ArrowRight" && (at === row.length - 1 || (!more.hidden && document.activeElement === visible().at(-1)))) || (event.key === "ArrowLeft" && at === 0) || event.key === "End";
        // In a tablist, setupTabs moves between its own tabs; this takes the moves that reach More or wrap.
        if (asTabs && inList && !wraps) return;
        const to = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: row.length - 1 }[event.key];
        event.preventDefault();
        event.stopPropagation();
        const target = row[(to + row.length) % row.length];
        target.focus();
        if (asTabs && target !== button && box.dataset.activation !== "manual") target.click();
      }, true);
      box.addEventListener("tabs-change", fit);
      // A page shows or hides a tab, renames one or marks another current: measure again.
      const watch = new MutationObserver(fit);
      watch.observe(list, { attributes: true, attributeFilter: ["hidden", "aria-current"], subtree: true, childList: true, characterData: true });
      if (window.ResizeObserver) { const size = new ResizeObserver(fit); size.observe(bar); size.observe(list); }
      else addEventListener("resize", fit);
      // The text size and spacing choices change a tab's width though the bar's stays the same: measure again when they change (DASH-1004).
      let lastClass = document.documentElement.className, refit = 0;
      new MutationObserver(() => {
        const now = document.documentElement.className;
        if (now === lastClass) return;
        lastClass = now; cancelAnimationFrame(refit); refit = requestAnimationFrame(fit);
      }).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
      fit();
    });
  }

  /* Page banner: pageBanner(title, { text, tone, action: { label, run } }) shows one message for the whole app under
     the header, until it is closed with the function it returns (when the connection is back, or after the
     restart). Tones: info, success, warning and danger; danger is read out at once, the rest politely. */
  const BANNER_ICONS = { info: "info", success: "circle-check", warning: "triangle-alert", danger: "circle-alert" };
  function pageBanner(title, options = {}) {
    let banner = document.getElementById("app-banner");
    if (!banner) {
      banner = document.createElement("div");
      banner.id = "app-banner";
      banner.className = "page-banner";
      const header = document.querySelector(".site-header");
      if (header) header.after(banner);
      else document.body.prepend(banner);
    }
    const tone = BANNER_ICONS[options.tone] ? options.tone : "info";
    banner.dataset.tone = tone;
    banner.innerHTML = `${sprite(BANNER_ICONS[tone])}<p class="page-banner__text"><strong></strong> <span></span></p>`;
    banner.querySelector("strong").textContent = title;
    banner.querySelector("p span").textContent = options.text || "";
    if (options.action) {
      const actions = document.createElement("div");
      actions.className = "page-banner__actions";
      const button = document.createElement("button");
      button.type = "button";
      button.className = "btn";
      button.textContent = options.action.label;
      button.addEventListener("click", () => options.action.run?.());
      actions.append(button);
      banner.append(actions);
    }
    banner.hidden = false;
    say([title, options.text].filter(Boolean).join(" "), tone === "danger");
    return () => {
      banner.hidden = true;
      banner.replaceChildren();
    };
  }

  /* Waiting mark builder: wait(words, options) returns the .wait line (the ring, then the words) for a short wait, so a
     page never writes a plain "Loading…". Say what is loading ("Loading the releases"). options: status (true puts
     role="status" on the words, for words that change), id. A busy button needs no builder: aria-busy="true". */
  function wait(words, options = {}) {
    const box = document.createElement("span");
    box.className = "wait";
    if (options.id) box.id = options.id;
    const mark = document.createElement("span");
    mark.className = "wait__mark";
    mark.setAttribute("aria-hidden", "true");
    const text = document.createElement("span");
    text.textContent = words;
    if (options.status) text.setAttribute("role", "status");
    box.append(mark, text);
    return box;
  }

  /* Notice builder: notice(tone, title, text, options) returns a .notice, so every page draws one in the same way.
     tone: success, info (no data-tone), warning, danger or muted; one icon each. text is words or nodes, and may be
     left out. options: actions (a button or link, or an array, in the third column), after (nodes under the text),
     icon (another icon name), alert (role="alert", for an error that blocks; the default is role="status"), id,
     tabindex, heading ("h3": the title is a heading). */
  const NOTICE_ICONS = { success: "circle-check", info: "info", warning: "triangle-alert", danger: "circle-alert", muted: "info" };
  function notice(tone, title, text, options = {}) {
    const box = document.createElement("div");
    box.className = "notice";
    if (tone && tone !== "info") box.dataset.tone = tone;
    box.setAttribute("role", options.alert ? "alert" : "status");
    if (options.id) box.id = options.id;
    if (options.tabindex != null) box.tabIndex = options.tabindex;
    box.innerHTML = `${sprite(options.icon || NOTICE_ICONS[tone] || "info")}<div class="notice__body"></div>`;
    const body = box.lastChild;
    if (title) body.append(Object.assign(document.createElement(options.heading || "span"), { className: "notice__title", textContent: title }));
    if (text) {
      const p = body.appendChild(document.createElement("p"));
      p.append(...[].concat(text).map((x) => (x instanceof Node ? x : String(x))));
    }
    body.append(...[].concat(options.after || []).filter(Boolean));
    box.append(...[].concat(options.actions || []).filter(Boolean));
    return box;
  }

  /* Progress builder: progress({ label, value, max, tone, busy, running, valuetext, decorative, img, labelledby, id }) returns a
     .progress with the right role. A count or share: role="progressbar" with aria-valuenow. busy: the striped band, for a
     wait with no count (aria-valuetext "Waiting"). running: the striped count bar that creepProgress() moves. img: a bar that shows how full something is, not a task, so
     role="img" with the value in its label ("79% used"). decorative: aria-hidden, when words beside it say the same.
     setProgress(bar, value, valuetext) moves it (the width is set in script: a page's policy can block style attributes). */
  function setProgress(bar, value, valuetext) {
    const max = bar._max || 100;
    const share = Math.max(0, Math.min(100, (Number(value) / max) * 100));
    bar.firstElementChild.style.width = `${share}%`;
    if (bar.getAttribute("role") === "progressbar" && !bar.classList.contains("progress--busy")) bar.setAttribute("aria-valuenow", String(Math.round(Number(value))));
    if (valuetext != null) bar.setAttribute(bar.getAttribute("role") === "img" ? "aria-label" : "aria-valuetext", valuetext);
  }
  function progress(options = {}) {
    const bar = document.createElement("div");
    bar.className = options.busy ? "progress progress--busy" : options.running ? "progress progress--running" : "progress";
    bar._max = options.max || 100;
    if (options.tone) bar.dataset.tone = options.tone;
    if (options.id) bar.id = options.id;
    bar.append(document.createElement("span"));
    if (options.decorative) {
      bar.setAttribute("aria-hidden", "true");
    } else if (options.img) {
      bar.setAttribute("role", "img");
      bar.setAttribute("aria-label", options.label || "");
    } else {
      bar.setAttribute("role", "progressbar");
      if (options.labelledby) bar.setAttribute("aria-labelledby", options.labelledby);
      else if (options.label) bar.setAttribute("aria-label", options.label);
      if (options.busy) {
        bar.setAttribute("aria-valuetext", options.valuetext || "Waiting");
      } else {
        bar.setAttribute("aria-valuemin", "0");
        bar.setAttribute("aria-valuemax", String(bar._max));
        if (options.valuetext) bar.setAttribute("aria-valuetext", options.valuetext);
      }
    }
    if (!options.busy && options.value != null) setProgress(bar, options.value);
    return bar;
  }

  /* Tooltip: data-tooltip="Connected" on anything that shows only an icon (an icon button, a .status-icon with
     tabindex="0"). It shows on hover after a moment and at once on keyboard focus, stays while the pointer is on it
     or on the tooltip, and Escape closes it (WCAG 1.4.13). The words must already be the thing's name (aria-label or
     hidden text), so the tooltip is hidden from screen readers and never holds anything new. One element for the
     page, made the first time; the page is listened to only while one shows. */
  let tip = null;
  let tipFor = null;
  let tipTimer = null;
  function placeTip() {
    if (!tipFor) return;
    const r = tipFor.getBoundingClientRect();
    const t = tip.getBoundingClientRect();
    let top = r.top - t.height - 6;
    if (top < 4) top = r.bottom + 6;
    const left = Math.max(4, Math.min(r.left + r.width / 2 - t.width / 2, innerWidth - t.width - 4));
    tip.style.top = `${Math.round(top)}px`;
    tip.style.left = `${Math.round(left)}px`;
  }
  function tipKey(event) {
    if (event.key !== "Escape" || !tip || tip.hidden) return;
    event.preventDefault();
    event.stopPropagation();
    hideTip();
  }
  function showTip(el) {
    clearTimeout(tipTimer);
    if (!tip) {
      tip = document.createElement("div");
      tip.className = "tooltip";
      tip.setAttribute("aria-hidden", "true");
      tip.hidden = true;
      document.body.append(tip);
      tip.addEventListener("pointerenter", () => clearTimeout(tipTimer));
      tip.addEventListener("pointerleave", () => (tipTimer = setTimeout(hideTip, 150)));
    }
    const wasHidden = tip.hidden;
    tipFor = el;
    tip.textContent = el.dataset.tooltip;
    tip.hidden = false;
    placeTip();
    if (wasHidden) {
      addEventListener("scroll", placeTip, { passive: true, capture: true });
      document.addEventListener("keydown", tipKey, true);
    }
  }
  function hideTip() {
    clearTimeout(tipTimer);
    if (!tip || tip.hidden) return;
    tip.hidden = true;
    tipFor = null;
    removeEventListener("scroll", placeTip, { capture: true });
    document.removeEventListener("keydown", tipKey, true);
  }
  function setupTooltips() {
    if (document.documentElement.dataset.tooltips) return;
    document.documentElement.dataset.tooltips = "1";
    document.addEventListener("pointerover", (event) => {
      const el = event.target.closest?.("[data-tooltip]");
      if (!el || el === tipFor) return;
      clearTimeout(tipTimer);
      tipTimer = setTimeout(() => showTip(el), tip && !tip.hidden ? 0 : 300);
    });
    document.addEventListener("pointerout", (event) => {
      const el = event.target.closest?.("[data-tooltip]");
      if (!el || el.contains(event.relatedTarget) || (tip && tip.contains(event.relatedTarget))) return;
      clearTimeout(tipTimer);
      if (el === tipFor && el !== document.activeElement) tipTimer = setTimeout(hideTip, 150);
    });
    document.addEventListener("focusin", (event) => {
      const el = event.target.closest?.("[data-tooltip]");
      if (el && el.matches(":focus-visible")) showTip(el);
    });
    document.addEventListener("focusout", (event) => {
      if (event.target.closest?.("[data-tooltip]") === tipFor) hideTip();
    });
  }

  // Parts loaded as their own files (see the note above) add their set-up here; setup() runs them with the rest.
  const partSetups = { first: [], last: [] };
  function addSetup(run, first = false) {
    partSetups[first ? "first" : "last"].push(run);
  }
  function setup(root) {
    partSetups.first.forEach((run) => run(root)); // a part's set-up that must run before setupToggles (the log viewer's chips)
    setupMenus(root);
    setupShelves(root);
    setupLayers(root);
    setupDialogs(root);
    setupFolds(root);
    setupSideNav(root);
    setupToggles(root);
    setupCopy(root);
    setupHistoryBack(root);
    setupSearch(root);
    setupHeaderFit(root);
    setupDisplay(root);
    setupAzJump(root);
    setupSortables(root);
    setupSideTrees(root);
    setupSolvers(root);
    setupTooltips(root);
    setupTabsOverflow(root);

    partSetups.last.forEach((run) => run(root));
  }
  /* Waiting standard (DASH-493): set a count bar (.progress.progress--running with role="progressbar") to `done` of
     `total`. It eases onto the count, then creeps towards the next one over `eachMs` (the usual time for one item),
     never past 90% of the way, so the bar never sits still while an item works. With less motion asked for it only
     steps. The words beside the bar still carry the count; this changes the bar and its aria-valuenow only. */
  function creepProgress(bar, done, total, eachMs = 0) {
    const fill = bar && bar.firstElementChild;
    if (!fill || !total) return;
    const start = 4;
    const pct = (i) => Math.min(100, start + ((100 - start) * i) / total);
    const still = motionStill();
    bar.setAttribute("aria-valuenow", String(done));
    clearTimeout(bar._creep);
    fill.style.transition = still ? "none" : "width 300ms ease-out";
    fill.style.width = `${pct(done)}%`;
    if (still || !eachMs || done >= total) return;
    bar._creep = setTimeout(() => {
      fill.style.transition = `width ${eachMs}ms linear`;
      fill.style.width = `${pct(done) + (pct(done + 1) - pct(done)) * 0.9}%`;
    }, 320);
  }
  window.SharedComponents = { setup, applyTheme, creepProgress, setupHeaderFit, fitHeader, setupSideNav, motionStill,
    setupSideTrees, setupSolvers, setupSearch, setupSearchIcons, setupSortables, openLayer, toast, savedNote, savedHere, savedSlot, lastUsed, askDialog,
    copyText, setupHistoryBack, azLetter, azJump, azGo, loadMore, pageBanner, setupTooltips, say, addSetup, 
    kit: { focusable, announcer, toast, copyText, sprite, escapeHtml, num, fold, andList, say, ownStatus, notice, setupMenus } };
  Object.assign(window.SharedComponents, { wait }); // the waiting mark builder
  Object.assign(window.SharedComponents, { notice }); // the notice builder
  Object.assign(window.SharedComponents, { plural, clock, num, countBadge }); // counts and clock times in words
  Object.assign(window.SharedComponents, { formatWhen, checkNow, checkedLine }); // dates and times, Check now
  Object.assign(window.SharedComponents, { progress, setProgress }); // the progress bar builder
  window.SharedComponents.setupTabsOverflow = setupTabsOverflow;  // the tabs part, in the core: the level 2 menu on most pages uses it
  // An app that wires its own behaviour (Starboard's page scripts) loads this file with data-manual, or
  // sets window.SharedComponentsManual = true first, and calls setup() or openLayer() itself.
  const manual = window.SharedComponentsManual || document.currentScript?.hasAttribute("data-manual");
  if (!manual) document.addEventListener("DOMContentLoaded", () => setup());
})();
