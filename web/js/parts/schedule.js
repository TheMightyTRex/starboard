/* schedule: a part of the shared components. Load it after components.js, on the pages that use it.
 * Made by tools/parts.py from components.js in github.com/TheMightyTRex/design-system: change it there, not here. */
(() => {
  const S = window.SharedComponents;
  const { focusable, announcer, toast, copyText, sprite, escapeHtml, num, fold, andList, say, ownStatus, notice, setupMenus } = S.kit;

  /* Schedule picker: .schedule[data-schedule] with [data-schedule-repeat] (day, week, month or hour),
     [data-schedule-time], [data-schedule-minute], day checkboxes valued 0 (Sunday) to 6 in [data-schedule-days],
     [data-schedule-date] (the day of the month, 1 to 28 or "last", for month) and [data-schedule-words] and
     [data-schedule-next] in a polite status. It reads the choice back in words ("Every weekday at 07:00", "Every month
     on the 1st at 03:00", "Next: tomorrow at 07:00") and fires schedule-change with { repeat, days, date, time, minute,
     words }. scheduleWords(value) and nextRun(value) are exported for an app's own lists. Days run to the 28th, so a
     date is in every month; "last" is the last day of each month. */
  const DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const ordinal = (n) => `${n}${[11, 12, 13].includes(n % 100) ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th"}`;
  const dayOrder = (days) => [...days].map(Number).sort((a, b) => ((a + 6) % 7) - ((b + 6) % 7));
  function daysWords(days) {
    if (days.length === 7) return "Every day";
    const order = dayOrder(days);
    if (order.join() === "1,2,3,4,5") return "Every weekday";
    if (order.join() === "6,0") return "Every weekend";
    return `Every ${andList(order.map((d) => DAY_NAMES[d]))}`;
  }
  function scheduleWords({ repeat, days = [], date = 1, time = "", minute = 0 }) {
    if (repeat === "hour") return Number(minute) ? `Every hour at ${Number(minute)} minute${Number(minute) === 1 ? "" : "s"} past` : "Every hour, on the hour";
    if (!time) return "Choose a time";
    if (repeat === "month") return date === "last" ? `On the last day of every month at ${time}` : `Every month on the ${ordinal(Number(date) || 1)} at ${time}`;
    if (repeat === "day" || days.length === 7) return `Every day at ${time}`;
    if (!days.length) return "No days chosen. Choose at least one day";
    return `${daysWords(days)} at ${time}`;
  }
  function nextRun({ repeat, days = [], date = 1, time = "", minute = 0 }, now = new Date()) {
    if (repeat === "hour") {
      const t = new Date(now);
      t.setSeconds(0, 0);
      t.setMinutes(Number(minute) || 0);
      if (t <= now) t.setHours(t.getHours() + 1);
      return t;
    }
    if (!time) return null;
    const [h, m] = time.split(":").map(Number);
    if (repeat === "month") {
      for (let add = 0; add < 2; add++) {
        const day = date === "last" ? new Date(now.getFullYear(), now.getMonth() + add + 1, 0).getDate() : Number(date) || 1;
        const t = new Date(now.getFullYear(), now.getMonth() + add, day, h, m);
        if (t > now) return t;
      }
      return null;
    }
    const allowed = repeat === "day" ? [0, 1, 2, 3, 4, 5, 6] : days.map(Number);
    for (let add = 0; add < 8; add++) {
      const t = new Date(now.getFullYear(), now.getMonth(), now.getDate() + add, h, m);
      if (t > now && allowed.includes(t.getDay())) return t;
    }
    return null;
  }
  function whenWords(t, now = new Date()) {
    const pad = (n) => String(n).padStart(2, "0");
    const at = `${pad(t.getHours())}:${pad(t.getMinutes())}`;
    const days = Math.round((new Date(t.getFullYear(), t.getMonth(), t.getDate()) - new Date(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5);
    if (days === 0) return `today at ${at}`;
    if (days === 1) return `tomorrow at ${at}`;
    return `${DAY_NAMES[t.getDay()]} ${t.getDate()} ${MONTH_NAMES[t.getMonth()]} at ${at}`;
  }
  function setupSchedules(root = document) {
    root.querySelectorAll(".schedule[data-schedule]").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const repeat = box.querySelector("[data-schedule-repeat]");
      const time = box.querySelector("[data-schedule-time]");
      const minute = box.querySelector("[data-schedule-minute]");
      const days = box.querySelector("[data-schedule-days]");
      const date = box.querySelector("[data-schedule-date]");
      const words = box.querySelector("[data-schedule-words]");
      const next = box.querySelector("[data-schedule-next]");
      const update = (tell) => {
        const value = {
          repeat: repeat.value,
          days: [...days.querySelectorAll("input:checked")].map((d) => Number(d.value)),
          date: date ? (date.value === "last" ? "last" : Number(date.value) || 1) : 1,
          time: time?.value || "",
          minute: Number(minute?.value || 0),
        };
        days.closest("fieldset, .field").hidden = value.repeat !== "week";
        if (date) date.closest(".field").hidden = value.repeat !== "month";
        if (time) time.closest(".field").hidden = value.repeat === "hour";
        if (minute) minute.closest(".field").hidden = value.repeat !== "hour";
        value.words = scheduleWords(value);
        const t = nextRun(value);
        if (words) words.textContent = value.words;
        if (next) next.textContent = t ? `Next: ${whenWords(t)}` : "";
        if (tell) box.dispatchEvent(new CustomEvent("schedule-change", { detail: value }));
      };
      box.addEventListener("change", () => update(true));
      update(false);
    });
    setupTimeWindows(root);
  }

  /* Time window (19 December 2026, DASH-855): .time-window[data-time-window], a fieldset with [data-window-from] and
     [data-window-to] (24-hour time boxes), day checkboxes in [data-schedule-days] (the schedule's day buttons) and
     [data-window-words] and [data-window-next] in a polite status. Read back in words: "Every night from 01:00 to
     06:00"; a window that crosses midnight says so ("from 23:00 to 06:00 the next morning"). Fires window-change with
     { from, to, days, overnight, words }. windowWords(value) is exported for an app's own lists. */
  function windowWords({ from = "", to = "", days = [0, 1, 2, 3, 4, 5, 6] }) {
    if (!from || !to) return "Choose a start and an end time";
    if (from === to) return "The start and end are the same. Choose a different end time";
    if (!days.length) return "No days chosen. Choose at least one day";
    const overnight = to < from;
    const night = days.length === 7 && (overnight || to <= "08:00");
    const lead = night ? "Every night" : daysWords(days);
    return `${lead} from ${from} to ${to}${overnight ? " the next morning" : ""}`;
  }
  function setupTimeWindows(root = document) {
    root.querySelectorAll(".time-window[data-time-window]").forEach((box) => {
      if (box.dataset.ready) return;
      box.dataset.ready = "1";
      const from = box.querySelector("[data-window-from]");
      const to = box.querySelector("[data-window-to]");
      const days = box.querySelector("[data-schedule-days]");
      const words = box.querySelector("[data-window-words]");
      const next = box.querySelector("[data-window-next]");
      const update = (tell) => {
        const value = {
          from: from.value,
          to: to.value,
          days: days ? [...days.querySelectorAll("input:checked")].map((d) => Number(d.value)) : [0, 1, 2, 3, 4, 5, 6],
        };
        value.overnight = Boolean(value.from && value.to && value.to < value.from);
        value.words = windowWords(value);
        const ok = value.from && value.to && value.from !== value.to && value.days.length;
        const t = ok ? nextRun({ repeat: "week", days: value.days, time: value.from }) : null;
        if (words) words.textContent = value.words;
        if (next) next.textContent = t ? `Next start: ${whenWords(t)}` : "";
        if (tell) box.dispatchEvent(new CustomEvent("window-change", { detail: value }));
      };
      box.addEventListener("change", () => update(true));
      update(false);
    });
  }

  Object.assign(S, { scheduleWords, nextRun, setupSchedules, windowWords, setupTimeWindows });
  S.addSetup(setupSchedules);
})();
