/* data-list: a part of the shared components. Load it after components.js, on the pages that use it.
 * Made by tools/parts.py from components.js in github.com/TheMightyTRex/design-system: change it there, not here. */
(() => {
  const S = window.SharedComponents;
  const { focusable, announcer, toast, copyText, sprite, escapeHtml, num, fold, andList, say, ownStatus, notice, setupMenus } = S.kit;

  /* Data lists (28 November 2026): a row's `button[data-list-expand][aria-controls]` shows and hides the detail row it
     names (`tr.list-detail[hidden]`), keeps `aria-expanded` true, and says the change in words. Without script
     the detail rows stay hidden and the buttons are not shown (give them `hidden` in the markup). */
  function setupDataList(root = document) {
    root.querySelectorAll(".table--list:not([data-ready])").forEach((table) => {
      table.dataset.ready = "";
      const say = window.SharedComponents.kit.ownStatus(table.closest(".table-wrap") || table);
      table.querySelectorAll("[data-list-expand]").forEach((b) => {
        b.hidden = false;
        b.addEventListener("click", () => {
          const detail = document.getElementById(b.getAttribute("aria-controls"));
          if (!detail) return;
          const open = b.getAttribute("aria-expanded") !== "true";
          b.setAttribute("aria-expanded", String(open));
          detail.hidden = !open;
          say(`${b.dataset.name || "Details"} ${open ? "shown" : "hidden"}`);
        });
      });
    });
  }

  Object.assign(S, { setupDataList });
  S.addSetup(setupDataList);
})();
