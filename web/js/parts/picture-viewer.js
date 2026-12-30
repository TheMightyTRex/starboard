/* picture-viewer: a part of the shared components. Load it after components.js, on the pages that use it.
 * Made by tools/parts.py from components.js in github.com/TheMightyTRex/design-system: change it there, not here. */
(() => {
  const S = window.SharedComponents;
  const { focusable, announcer, toast, copyText, sprite, escapeHtml, num, fold, andList, say, ownStatus, notice, setupMenus } = S.kit;

  /* Picture viewer (DASH-696, from the portfolio site's media viewer): a set of pictures that open larger in one
     dialog, one at a time. Mark the set `[data-picture-set]` (its name is the value, or its aria-label), and each
     picture as a link `a[data-picture]` whose href is the large picture and that holds the small `img` (with its alt
     text). The caption is `data-caption` or the figure's figcaption. Without script each link just opens the picture.
     Previous and Next sit under the picture (so they never crowd it on a phone), the count is said in words, and the
     strip of small pictures marks the current one with aria-current. Keys: Left and Right (reversed in a right to left
     page), Home and End. A swipe moves on touch screens. Escape or Close returns focus to the picture that opened it. */
  function pictureDialog() {
    if (pictureDialog.made) return pictureDialog.made;
    const { sprite } = window.SharedComponents.kit;
    const dlg = document.createElement("dialog");
    dlg.className = "dialog dialog--scroll picture-viewer";
    dlg.setAttribute("aria-labelledby", "picture-viewer-title");
    dlg.innerHTML =
      `<div class="panel-header"><h2 class="panel-header__title" id="picture-viewer-title"></h2>` +
      `<button class="icon-btn" type="button" data-pv="close" aria-label="Close">${sprite("x")}</button></div>` +
      `<div class="dialog__body picture-viewer__body"><figure class="picture-viewer__figure"><img alt="">` +
      `<figcaption class="picture-viewer__caption"></figcaption></figure>` +
      `<p class="picture-viewer__full"><a target="_blank" rel="noopener">Open full size (opens in a new tab)</a></p></div>` +
      `<div class="dialog__foot picture-viewer__foot"><div class="picture-viewer__nav">` +
      `<button class="btn" type="button" data-pv="prev">${sprite("chevron-left")}Previous</button>` +
      `<p class="picture-viewer__count" role="status"></p>` +
      `<button class="btn" type="button" data-pv="next">Next${sprite("chevron-right")}</button></div>` +
      `<ul class="picture-viewer__strip" aria-label="All pictures"></ul></div>`;
    document.body.appendChild(dlg);
    const q = (s) => dlg.querySelector(s);
    const img = q(".picture-viewer__figure img"), cap = q(".picture-viewer__caption"), count = q(".picture-viewer__count");
    const strip = q(".picture-viewer__strip"), full = q(".picture-viewer__full a"), title = q("#picture-viewer-title");
    let items = [], at = 0, opener = null;
    const show = (n) => {
      at = (n + items.length) % items.length;
      const it = items[at];
      img.hidden = false;
      img.alt = it.alt;
      img.src = it.src;
      cap.textContent = it.caption;
      cap.hidden = !it.caption;
      full.href = it.src;
      count.textContent = `Picture ${at + 1} of ${items.length}${it.caption ? `: ${it.caption}` : ""}`;
      strip.querySelectorAll("button").forEach((b, k) => {
        if (k === at) { b.setAttribute("aria-current", "true"); b.scrollIntoView({ block: "nearest", inline: "nearest" }); }
        else b.removeAttribute("aria-current");
      });
      const next = new Image();
      next.src = items[(at + 1) % items.length].src; // the next one is ready when asked for
    };
    img.addEventListener("error", () => { img.hidden = true; cap.hidden = false; cap.textContent = "This picture could not be loaded."; });
    dlg.addEventListener("click", (e) => {
      const b = e.target.closest("[data-pv]");
      if (b?.dataset.pv === "close") dlg.close();
      else if (b?.dataset.pv === "prev") show(at - 1);
      else if (b?.dataset.pv === "next") show(at + 1);
      else if (e.target === dlg) {
        const r = dlg.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dlg.close();
      }
    });
    dlg.addEventListener("keydown", (e) => {
      if (items.length < 2 || e.altKey || e.ctrlKey || e.metaKey) return;
      const rtl = getComputedStyle(dlg).direction === "rtl";
      const step = { ArrowLeft: rtl ? 1 : -1, ArrowRight: rtl ? -1 : 1 }[e.key];
      if (step) { e.preventDefault(); show(at + step); }
      else if (e.key === "Home") { e.preventDefault(); show(0); }
      else if (e.key === "End") { e.preventDefault(); show(items.length - 1); }
    });
    let from = null;
    const fig = q(".picture-viewer__figure");
    fig.addEventListener("pointerdown", (e) => { if (e.pointerType !== "mouse") from = e.clientX; });
    fig.addEventListener("pointerup", (e) => {
      if (from === null || items.length < 2) return;
      const d = e.clientX - from;
      from = null;
      if (Math.abs(d) > 60) show(at + (d < 0 ? 1 : -1));
    });
    dlg.addEventListener("close", () => { img.removeAttribute("src"); opener?.focus(); });
    pictureDialog.made = {
      open(list, n, name, trigger) {
        items = list;
        opener = trigger;
        title.textContent = name;
        const many = list.length > 1;
        dlg.querySelectorAll('[data-pv="prev"], [data-pv="next"]').forEach((b) => { b.hidden = !many; });
        strip.hidden = !many;
        strip.replaceChildren(...list.map((it, k) => {
          const li = document.createElement("li"), b = document.createElement("button"), t = document.createElement("img");
          b.type = "button";
          b.setAttribute("aria-label", `Picture ${k + 1}${it.caption ? `: ${it.caption}` : ""}`);
          t.src = it.thumb; t.alt = "";
          b.append(t);
          b.addEventListener("click", () => show(k));
          li.append(b);
          return li;
        }));
        show(n);
        dlg.showModal();
        dlg.querySelector('[data-pv="close"]').focus();
      },
    };
    return pictureDialog.made;
  }
  function setupPictureViewers(root = document) {
    root.querySelectorAll("[data-picture-set]:not([data-ready])").forEach((set) => {
      set.dataset.ready = "";
      const links = [...set.querySelectorAll("a[data-picture]")];
      const name = set.dataset.pictureSet || set.getAttribute("aria-label") || "Pictures";
      const items = links.map((a) => {
        const small = a.querySelector("img");
        return {
          src: a.href,
          thumb: small?.currentSrc || small?.src || a.href,
          alt: a.dataset.alt || small?.alt || "",
          caption: (a.dataset.caption || a.closest("figure")?.querySelector("figcaption")?.textContent || "").trim(),
        };
      });
      links.forEach((a, n) => a.addEventListener("click", (e) => {
        if (e.button || e.ctrlKey || e.metaKey || e.shiftKey) return; // a new tab still works
        e.preventDefault();
        pictureDialog().open(items, n, name, a);
      }));
    });
  }

  Object.assign(S, { setupPictureViewers });
  S.addSetup(setupPictureViewers);
})();
