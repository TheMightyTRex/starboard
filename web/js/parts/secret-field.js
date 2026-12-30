/* secret-field: a part of the shared components. Load it after components.js and parts/error-summary.js, on the pages that use it.
 * Made by tools/parts.py from components.js in github.com/TheMightyTRex/design-system: change it there, not here. */
(() => {
  const S = window.SharedComponents;
  const { focusable, announcer, toast, copyText, sprite, escapeHtml, num, fold, andList, say, ownStatus, notice, setupMenus } = S.kit;
  const { showErrors, clearErrors, setFieldError } = S;

  /* Secret field: .secret-field[data-secret] with the input (type="password", readonly), and buttons with
     data-secret-show, data-secret-copy and data-secret-replace. data-name names it ("API key"). Show and Hide say the
     new state politely; Copy confirms in a toast without the value; Replace empties the box to enter a new one, with
     Save and Cancel (Enter and Escape), and fires secret-change with { value } for the app to save. The value is
     never written to an attribute, a message, the page title or the console. Set it with input.value, not in the
     markup, so it is not in the page's source.
     Kept state (19 December 2026, DASH-855): with data-saved="set" or "not-set" the server never sends the value, so
     there is nothing to show or copy. The box says Saved (or Not set), with Replace (Add when not set) and, with
     data-secret-clear, Clear. Replace shows the empty box with Save and Keep: Keep cancels and says the saved one
     stays. Remove (data-secret-clear, only for a key that is not required) asks first, with focus on Cancel, then fires
     secret-change with { value: "", clear: true }. Focus: Replace moves into the box; Save, Keep and Remove return it
     to Replace. An app that cannot save calls preventDefault() on the event: the box stays open. An app that saves
     later calls event.detail.later(), which returns done(ok, message): Save is busy until then, and a failure shows
     its message on the field and keeps the box open (DESIGN-SYSTEM.md 9.1, rule 10). */
  function setupSecrets(root = document) {
    root.querySelectorAll(".secret-field[data-secret]").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const input = box.querySelector("input");
      const name = box.dataset.name || "secret";
      const show = box.querySelector("[data-secret-show]");
      const copy = box.querySelector("[data-secret-copy]");
      const replace = box.querySelector("[data-secret-replace]");
      const clear = box.querySelector("[data-secret-clear]");
      const kept = box.hasAttribute("data-saved");
      let state = null;
      if (kept) {
        state = box.querySelector(".secret-field__state");
        if (!state) {
          state = document.createElement("span");
          state.className = "secret-field__state";
          input.before(state);
        }
        if (!state.id && input.id) state.id = `${input.id}-state`;
        input.value = "";
        input.readOnly = true;
        input.hidden = true;
      }
      let before = "";
      let cancel = null;
      const label = (button, words, icon) => {
        // Built from nodes: the name comes from data-name, so it never goes into HTML (CodeQL, 20 November 2026).
        const hidden = Object.assign(document.createElement("span"), { className: "visually-hidden", textContent: ` ${name}` });
        button.innerHTML = sprite(icon);
        button.append(words, hidden);
      };
      const isSet = () => box.dataset.saved === "set";
      const drawState = () => {
        if (!kept) return;
        state.innerHTML = sprite(isSet() ? "lock" : "lock-open");
        state.append(isSet() ? "Saved, not shown" : "Not set");
        label(replace, isSet() ? "Replace" : "Add", isSet() ? "pencil" : "plus");
        if (clear) {
          clear.hidden = !isSet();
          label(clear, "Remove", "trash-2");
        }
      };
      const setShown = (shown, tell = true) => {
        input.type = shown ? "text" : "password";
        show?.setAttribute("aria-pressed", String(shown));
        if (show) label(show, shown ? "Hide" : "Show", shown ? "eye-off" : "eye");
        if (tell) say(`${name} ${shown ? "shown" : "hidden"}`);
      };
      const editing = (on) => {
        input.readOnly = !on;
        if (copy) copy.hidden = on;
        if (kept) {
          input.hidden = !on;
          state.hidden = on;
          if (clear) clear.hidden = on || !isSet();
        }
        if (on) {
          label(replace, "Save", "check");
          replace.classList.add("btn--primary");
          cancel = document.createElement("button");
          cancel.type = "button";
          cancel.className = "btn btn--quiet";
          if (kept && isSet()) {
            // Keep on the button; a screen reader hears "Keep the saved API key".
            cancel.innerHTML = sprite("undo-2");
            cancel.append("Keep", Object.assign(document.createElement("span"), { className: "visually-hidden", textContent: ` the saved ${name}` }));
          }
          else cancel.textContent = "Cancel";
          cancel.addEventListener("click", () => stop(false));
          replace.after(cancel);
        } else {
          replace.classList.remove("btn--primary");
          cancel?.remove();
          cancel = null;
          if (kept) drawState();
          else label(replace, "Replace", "pencil");
        }
      };
      const stop = (save) => {
        if (save && !input.value.trim()) {
          setFieldError(input, `Enter the new ${name}`);
          input.focus();
          return;
        }
        setFieldError(input, "");
        if (save) {
          let held = null;
          const detail = { value: input.value, later: () => (held = (ok, message) => finish(ok, message)) };
          const ok = box.dispatchEvent(new CustomEvent("secret-change", { cancelable: true, detail }));
          if (!ok) return; // the app could not save it: the box stays open with its own error
          if (held) {
            replace.setAttribute("aria-busy", "true");
            return;
          }
          return finish(true);
        } else {
          say(kept && isSet() ? `${name} kept. The saved one stays` : `${name} not changed`);
        }
        input.value = kept ? "" : before;
        before = "";
        editing(false);
        setShown(false, false);
        replace.focus();
      };
      const finish = (ok, message) => {
        replace.removeAttribute("aria-busy");
        if (!ok) {
          setFieldError(input, message || `The ${name} was not saved. Try again`);
          input.focus();
          return;
        }
        say(kept && !isSet() ? `${name} saved` : `${name} replaced`);
        if (kept) box.dataset.saved = "set";
        if (kept) input.value = ""; // a kept secret never stays in the page
        before = "";
        editing(false);
        setShown(false, false);
        replace.focus();
      };
      if (show) setShown(false, false);
      drawState();
      show?.addEventListener("click", () => setShown(input.type === "password"));
      copy?.addEventListener("click", async () => {
        if (await copyText(input.value)) toast(`${name} copied`);
        else toast(`Your browser did not allow copying`, { tone: "warning", detail: `Select Show, then select the ${name} and copy it.` });
      });
      replace?.addEventListener("click", () => {
        if (replace.getAttribute("aria-busy") === "true") return;
        if (!input.readOnly) return stop(true);
        before = input.value;
        input.value = "";
        editing(true);
        input.focus();
        say(kept && isSet() ? `Enter the new ${name}, then select Save. Keep leaves the saved one as it is` : `Enter the new ${name}, then select Save`);
      });
      // Remove asks first, in place: the question, then Remove and Cancel, with focus on Cancel.
      clear?.addEventListener("click", () => {
        if (box.querySelector(".secret-field__ask")) return;
        const ask = document.createElement("div");
        ask.className = "secret-field__ask";
        ask.setAttribute("role", "group");
        const question = Object.assign(document.createElement("p"), { id: `${input.id}-ask`, textContent: `Remove the saved ${name}? The app stops using it until you add a new one.` });
        ask.setAttribute("aria-labelledby", question.id);
        const yes = Object.assign(document.createElement("button"), { type: "button", className: "btn btn--danger" });
        label(yes, "Remove", "trash-2");
        const no = Object.assign(document.createElement("button"), { type: "button", className: "btn btn--quiet", textContent: "Cancel" });
        const done = (removed) => {
          ask.remove();
          if (removed) {
            box.dataset.saved = "not-set";
            drawState();
            say(`${name} removed`);
          }
          replace.focus();
        };
        no.addEventListener("click", () => done(false));
        ask.addEventListener("keydown", (event) => { if (event.key === "Escape") done(false); });
        yes.addEventListener("click", () => {
          let held = null;
          const detail = { value: "", clear: true, later: () => (held = (ok, message) => (ok ? done(true) : (setFieldError(input, message || `The ${name} was not removed. Try again`), done(false)))) };
          if (!box.dispatchEvent(new CustomEvent("secret-change", { cancelable: true, detail }))) return done(false);
          if (!held) done(true);
          else yes.setAttribute("aria-busy", "true");
        });
        ask.append(question, yes, no);
        box.after(ask);
        no.focus();
      });
      input.addEventListener("keydown", (event) => {
        if (input.readOnly) return;
        if (event.key === "Enter") {
          event.preventDefault();
          stop(true);
        } else if (event.key === "Escape") {
          event.preventDefault();
          stop(false);
        }
      });
    });
  }

  Object.assign(S, { setupSecrets });
  S.addSetup(setupSecrets);
})();
