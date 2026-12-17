/**
 * DeskTab - Typing panel (phone keyboard) and PC key panel.
 */

// "label:key:kind"; key defaults to the lower-cased label
const KEY_ROWS = [
  ["Esc:esc:fn", "F1::fn", "F2::fn", "F3::fn", "F4::fn", "F5::fn", "F6::fn", "F7::fn", "F8::fn", "F9::fn", "F10::fn", "F11::fn", "F12::fn", "Home::fn", "End::fn", "PgUp:pageup:fn", "PgDn:pagedown:fn", "Del:delete:fn"],
  ["`::punct", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-::punct", "=::punct", "⌫:backspace:wide"],
  ["Tab::wide", "Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "[::punct", "]::punct", "\\::punct"],
  ["Caps:capslock:wide", "A", "S", "D", "F", "G", "H", "J", "K", "L", ";::punct", "'::punct", "↵:enter:wide"],
  ["Shift::wide", "Z", "X", "C", "V", "B", "N", "M", ",::punct", ".::punct", "/::punct", "↑:up"],
  ["Ctrl", "Win", "Alt", "Space::space", "←:left", "↓:down", "→:right"],
];
const MODIFIERS = ["ctrl", "alt", "shift", "win"];

class KeyboardController {
  constructor(sendCallback) {
    this.send = sendCallback;
    this.modifiers = new Set();
    this.capsLock = false;
    this.liveSent = ""; // what the PC has received from the live typing field
    this.panels = {
      type: document.getElementById("panel-type"),
      keys: document.getElementById("panel-keys"),
    };
    this.input = document.getElementById("native-input-field");
    this.bindTyping();
    this.renderKeys();
  }

  openPanel(name) {
    for (const [key, el] of Object.entries(this.panels)) el.hidden = key !== name;
    document.body.classList.toggle("panel-open", Boolean(name));
    if (name === "type") this.input.focus(); // same tick: iOS only opens its keyboard from a tap
    if (!name) this.releaseModifiers();
  }

  press(key) {
    this.send({ type: "key", key, action: "press" });
  }

  bindTyping() {
    const on = (id, fn) => document.getElementById(id).addEventListener("click", fn);
    const live = document.getElementById("check-live-type");
    live.checked = localStorage.getItem("remotetab_live") === "1";

    on("btn-type-native", () => this.openPanel("type"));
    on("btn-keyboard", () => this.openPanel("keys"));
    this.panels.type.querySelector("[data-close-panel]").addEventListener("click", () => this.openPanel(null));

    // Keep the phone keyboard open while pressing the panel's buttons.
    this.panels.type.querySelectorAll("button:not([data-close-panel])").forEach((b) =>
      b.addEventListener("pointerdown", (e) => e.preventDefault()));

    const clear = () => { this.input.value = ""; this.liveSent = ""; };
    const submit = () => {
      if (live.checked) this.press("enter");
      else if (this.input.value) this.send({ type: "text", text: this.input.value });
      clear();
    };
    const changed = () => this.input.dispatchEvent(new Event("input"));

    live.addEventListener("change", () => {
      localStorage.setItem("remotetab_live", live.checked ? "1" : "0");
      clear();
    });

    // Autocorrect and dictation rewrite text they already inserted, so send the
    // difference to what the PC has instead of trusting single input events.
    this.input.addEventListener("input", () => {
      if (!live.checked) return;
      const before = Array.from(this.liveSent), after = Array.from(this.input.value);
      let same = 0;
      while (same < before.length && before[same] === after[same]) same++;
      for (let i = same; i < before.length; i++) this.press("backspace");
      const added = after.slice(same).join("");
      if (added) this.send({ type: "text", text: added });
      this.liveSent = this.input.value;
    });
    this.input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.isComposing) {
        e.preventDefault();
        submit();
      } else if (e.key === "Backspace" && !this.input.value) {
        this.press("backspace");
      }
    });

    on("btn-send-native", submit);
    on("btn-enter-native", () => {
      this.press("enter");
      if (live.checked) clear();
    });
    on("btn-backspace-native", () => {
      if (!this.input.value) return this.press("backspace");
      this.input.value = Array.from(this.input.value).slice(0, -1).join("");
      changed();
    });
    on("btn-paste-native", async () => {
      try {
        this.input.value += await navigator.clipboard.readText(); // needs HTTPS
        changed();
      } catch (e) { }
      this.input.focus();
    });
  }

  // ---------- PC keys ----------
  releaseModifiers() {
    this.modifiers.forEach((key) => this.send({ type: "key_up", key }));
    this.modifiers.clear();
    this.updateUI();
  }

  hit(key) {
    if (MODIFIERS.includes(key)) {
      const held = this.modifiers.delete(key);
      if (!held) this.modifiers.add(key);
      this.send({ type: held ? "key_up" : "key_down", key });
    } else {
      this.press(key);
      if (key === "capslock") this.capsLock = !this.capsLock;
      else this.releaseModifiers();
    }
    this.updateUI();
  }

  updateUI() {
    document.querySelectorAll(".vkey").forEach((el) => {
      const { key } = el.dataset;
      el.classList.toggle("active-modifier", this.modifiers.has(key) || (key === "capslock" && this.capsLock));
    });
  }

  renderKeys() {
    const grid = document.getElementById("vkeyboard-grid");
    const close = document.createElement("button");
    close.type = "button";
    close.className = "vkey key-fn";
    close.textContent = "✕";
    close.dataset.i18nTitle = "closeKeyboard";
    close.addEventListener("click", () => this.openPanel(null));

    KEY_ROWS.forEach((row, index) => {
      const rowEl = document.createElement("div");
      rowEl.className = "keys-row";
      if (index === 0) rowEl.append(close);
      for (const def of row) {
        const [label, name, kind] = def.split(":");
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = kind ? `vkey key-${kind}` : "vkey";
        btn.dataset.key = name || label.toLowerCase();
        btn.textContent = label;
        this.bindKey(btn, btn.dataset.key, kind === "fn");
        rowEl.append(btn);
      }
      grid.append(rowEl);
    });
  }

  bindKey(btn, key, scrollable) {
    // The F row scrolls sideways on phones, so it has to wait for a full tap.
    if (scrollable) {
      btn.addEventListener("click", () => this.hit(key));
      return;
    }
    let delay, repeat;
    const stop = () => {
      clearTimeout(delay);
      clearInterval(repeat);
      btn.classList.remove("down");
    };
    btn.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      btn.setPointerCapture(e.pointerId);
      btn.classList.add("down");
      this.hit(key);
      if (MODIFIERS.includes(key) || key === "capslock") return;
      delay = setTimeout(() => { repeat = setInterval(() => this.press(key), 45); }, 400);
    });
    ["pointerup", "pointercancel", "lostpointercapture"].forEach((type) => btn.addEventListener(type, stop));
    btn.addEventListener("click", (e) => { if (e.detail === 0) this.hit(key); }); // keyboard / screen reader
  }
}
