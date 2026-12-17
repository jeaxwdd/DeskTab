/**
 * DeskTab - Connection, video and UI wiring.
 */

const PACKET_FRAME = 1;
const PACKET_CURSOR = 2;
const HEADER_BYTES = 9;
const PRESETS = {
  performance: { quality: 35, fps: 60, scale: 1 },
  balanced: { quality: 45, fps: 30, scale: 0.75 },
};
const $ = (id) => document.getElementById(id);

class DeskTabApp {
  constructor() {
    this.ws = null;
    this.authenticated = false;
    this.reconnectAttempts = 0;

    this.canvas = $("screen-canvas");
    this.ctx = this.canvas.getContext("2d", { alpha: false, desynchronized: true });
    this.decoding = false;
    this.pendingFrame = null;
    this.heldAcks = [];
    this.frameCount = 0;
    this.lastStatsAt = performance.now();

    this.preset = localStorage.getItem("remotetab_stream_preset") || "performance";
    const base = PRESETS[this.preset] || PRESETS.performance;
    this.settings = {};
    for (const key of Object.keys(base)) {
      this.settings[key] = parseFloat(localStorage.getItem(`remotetab_${key}`)) || base[key];
    }

    this.touch = new TouchController(this.canvas, (data) => this.send(data));
    this.keyboard = new KeyboardController((data) => this.send(data));

    if (!navigator.maxTouchPoints) document.body.classList.add("touch-absent");
    i18n.applyTranslations();
    this.bindViewport();
    this.bindActions();
    this.bindDeck();
    this.bindSettings();
    this.bindPhysicalKeyboard();
    this.readUrlLogin();
    this.connect();
    setInterval(() => this.everySecond(), 1000);
  }

  toast(message) {
    const el = $("toast");
    el.textContent = message;
    el.classList.add("active");
    clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => el.classList.remove("active"), 1800);
  }

  // ---------- connection ----------
  readUrlLogin() {
    const params = new URLSearchParams(location.search);
    const token = params.get("token"), pin = params.get("pin");
    if (token) localStorage.setItem("remotetab_token", token);
    else if (pin) this.loginWithPin(pin);
    // Do not leave the login in the address bar, history or screenshots.
    if (token || pin) history.replaceState(null, "", location.pathname);
  }

  connect() {
    clearTimeout(this.reconnectTimer);
    this.setStatus("connecting");
    const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
    ws.binaryType = "arraybuffer";
    this.ws = ws;

    ws.onopen = () => {
      this.reconnectAttempts = 0;
      this.heldAcks = [];
      const token = localStorage.getItem("remotetab_token");
      this.send(token ? { type: "auth", token } : { type: "check_auth" });
    };
    ws.onmessage = ({ data }) => {
      if (typeof data === "string") this.onMessage(JSON.parse(data));
      else this.onPacket(data);
    };
    ws.onclose = () => {
      if (this.ws !== ws) return;
      this.authenticated = false;
      this.setStatus("disconnected");
      const delay = Math.min(8000, 400 * 1.6 ** this.reconnectAttempts++);
      this.reconnectTimer = setTimeout(() => this.connect(), delay);
    };
  }

  send(data) {
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(data));
  }

  onMessage(msg) {
    switch (msg.type) {
      case "pong":
        this.setPing(Math.round(performance.now() - msg.ts));
        break;
      case "auth_result":
        if (msg.success) {
          this.authenticated = true;
          this.setStatus("connected");
          if ($("modal-pin").open) $("modal-pin").close();
          this.sendStreamSettings();
          this.everySecond();
          this.keepScreenOn();
        } else {
          // Tokens expire when DeskTab restarts; that is not the user's mistake.
          localStorage.removeItem("remotetab_token");
          this.askPin();
        }
        break;
      case "auth_required":
        if (!localStorage.getItem("remotetab_token")) this.askPin();
        break;
      case "monitors_list":
        this.renderMonitors(msg.monitors, msg.active_index);
        break;
      case "server_info":
        $("info-local-url").textContent = msg.local_url;
        $("info-cf-url").textContent = msg.cloudflare_url || i18n.t("tunnelOff");
        break;
    }
  }

  askPin(error = "") {
    const dialog = $("modal-pin"), err = $("pin-error-msg");
    if (error || !dialog.open) {
      err.textContent = error;
      err.hidden = !error;
      $("pin-input").value = "";
    }
    if (!dialog.open) dialog.showModal();
    $("pin-input").focus();
  }

  async loginWithPin(pin) {
    try {
      const res = await fetch("/api/auth", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin }),
      });
      const data = await res.json();
      if (!data.success) return this.askPin(i18n.t(res.status === 429 ? "pinLimited" : "pinError"));
      localStorage.setItem("remotetab_token", data.token);
      this.send({ type: "auth", token: data.token });
    } catch (e) {
      this.askPin(i18n.t("serverDown"));
    }
  }

  sendStreamSettings() {
    this.send({ type: "set_stream", ...this.settings });
  }

  async keepScreenOn() {
    try { await navigator.wakeLock?.request("screen"); } catch (e) { }
  }

  // ---------- video ----------
  onPacket(buffer) {
    const view = new DataView(buffer);
    const type = view.getUint8(0);
    if (type !== PACKET_FRAME && type !== PACKET_CURSOR) return;

    const x = view.getUint16(5), y = view.getUint16(7);
    if (x === 0xffff) this.touch.setCursor(null);
    else this.touch.setCursor(x / 65534, y / 65534);
    if (type === PACKET_CURSOR) return;

    const frame = { id: view.getUint32(1), buffer };
    if (this.decoding) {
      // Only the newest frame matters; a skipped one is done as well.
      if (this.pendingFrame) this.ack(this.pendingFrame.id);
      this.pendingFrame = frame;
    } else {
      this.draw(frame);
    }
  }

  /** Tells the server a frame is on screen, which is what paces the stream. */
  ack(id) {
    // While hidden, withholding acks pauses the stream and saves data.
    if (document.hidden) this.heldAcks.push(id);
    else this.send({ type: "ack", id });
  }

  async draw(frame) {
    this.decoding = true;
    while (frame) {
      try {
        const blob = new Blob([new Uint8Array(frame.buffer, HEADER_BYTES)], { type: "image/jpeg" });
        const bitmap = await createImageBitmap(blob); // decodes off the main thread
        if (this.canvas.width !== bitmap.width || this.canvas.height !== bitmap.height) {
          this.canvas.width = bitmap.width;
          this.canvas.height = bitmap.height;
          this.touch.placeCursor();
          $("stat-resolution").textContent = `${bitmap.width} × ${bitmap.height}`;
        }
        this.ctx.drawImage(bitmap, 0, 0);
        bitmap.close();
        this.frameCount++;
        $("stage-message").hidden = true;
      } catch (e) {
        console.error("Frame decode error:", e);
      }
      this.ack(frame.id);
      frame = this.pendingFrame;
      this.pendingFrame = null;
    }
    this.decoding = false;
  }

  everySecond() {
    const now = performance.now();
    if (now - this.lastStatsAt > 500) {
      $("stat-fps").textContent = `${Math.round((this.frameCount * 1000) / (now - this.lastStatsAt))} FPS`;
      this.frameCount = 0;
      this.lastStatsAt = now;
    }
    if (this.authenticated) this.send({ type: "ping", ts: now });
  }

  setPing(ms) {
    const el = $("stat-ping");
    el.textContent = `${ms} ms`;
    el.className = ms < 60 ? "ping-good" : ms < 120 ? "ping-med" : "ping-bad";
  }

  setStatus(status) {
    $("status-indicator").className = `dot dot-${status}`;
    $("status-text").dataset.i18n = status;
    $("status-text").textContent = i18n.t(status);
  }

  // ---------- UI ----------
  bindViewport() {
    // iOS overlays its keyboard instead of resizing the page.
    const vv = window.visualViewport;
    if (vv) {
      const fit = () => {
        document.documentElement.style.setProperty("--app-height", `${vv.height}px`);
        window.scrollTo(0, 0);
      };
      vv.addEventListener("resize", fit);
      fit();
    }

    document.addEventListener("visibilitychange", () => {
      if (document.hidden) return;
      this.heldAcks.splice(0).forEach((id) => this.send({ type: "ack", id }));
      if (this.ws.readyState > WebSocket.OPEN) this.connect();
      else if (this.authenticated) this.keepScreenOn(); // the browser drops it when hidden
    });
  }

  bindActions() {
    const open = (button, dialog, before) => $(button).addEventListener("click", () => {
      before?.();
      $(dialog).showModal();
    });
    open("btn-shortcuts", "modal-shortcuts");
    open("btn-settings", "modal-settings");
    open("btn-monitors", "modal-monitors", () => this.send({ type: "get_monitors" }));

    document.querySelectorAll("dialog").forEach((dialog) => {
      if (dialog.id === "modal-pin") {
        dialog.addEventListener("cancel", (e) => e.preventDefault());
        return;
      }
      dialog.addEventListener("click", (e) => {
        if (e.target === dialog || e.target.closest("[data-close]")) dialog.close();
      });
    });

    $("pin-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const pin = $("pin-input").value.trim();
      if (pin) this.loginWithPin(pin);
    });

    document.querySelectorAll("[data-shortcut]").forEach((item) => item.addEventListener("click", () => {
      this.send({ type: "shortcut", name: item.dataset.shortcut });
      this.touch.vibrate();
      if (!("stay" in item.dataset)) $("modal-shortcuts").close();
    }));

    $("btn-zoom-reset").addEventListener("click", () => this.touch.setZoom(1));

    // iPhone Safari has no Fullscreen API; hiding the bars still works there.
    const bars = (hidden) => document.body.classList.toggle("bars-hidden", hidden);
    $("btn-fullscreen").addEventListener("click", async () => {
      if (document.fullscreenElement) return document.exitFullscreen();
      bars(true);
      try {
        await document.documentElement.requestFullscreen();
        await navigator.keyboard?.lock?.(); // lets Esc, Alt+Tab and Win reach the PC
      } catch (e) { }
    });
    $("btn-show-bars").addEventListener("click", () => bars(false));
    document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement) bars(false); });
  }

  bindDeck() {
    const { touch } = this;
    const left = $("dock-btn-left"), right = $("dock-btn-right");

    const selectButton = (name) => {
      touch.activeButton = name;
      const tablet = touch.mode === "tablet";
      left.classList.toggle("selected", tablet && name === "left");
      right.classList.toggle("selected", tablet && name === "right");
    };
    const showMode = () => {
      const tablet = touch.mode === "tablet";
      $("mode-icon").setAttribute("href", tablet ? "#i-touch" : "#i-trackpad");
      $("mode-label").dataset.i18n = tablet ? "modeTouch" : "modeTrackpad";
      $("mode-label").textContent = i18n.t($("mode-label").dataset.i18n);
      selectButton("left");
    };
    showMode();
    $("btn-mode-toggle").addEventListener("click", () => {
      touch.setMode(touch.mode === "tablet" ? "trackpad" : "tablet");
      showMode();
      this.toast(i18n.t(touch.mode === "tablet" ? "toastModeTablet" : "toastModeTrackpad"));
    });

    // Trackpad mode: real buttons, hold one and move to drag.
    // Touch mode: they choose what a tap on the picture does.
    for (const [el, name] of [[left, "left"], [right, "right"]]) {
      let held = false;
      const choose = () => {
        selectButton(name);
        if (name === "right") this.toast(i18n.t("rightArmed"));
      };
      const release = () => {
        if (!held) return;
        held = false;
        el.classList.remove("held");
        touch.send({ type: "touch_up", button: name });
      };
      el.addEventListener("pointerdown", (e) => {
        touch.vibrate();
        if (touch.mode === "tablet") return choose();
        el.setPointerCapture(e.pointerId);
        held = true;
        el.classList.add("held");
        touch.send({ type: "touch_down", button: name });
      });
      ["pointerup", "pointercancel", "lostpointercapture"].forEach((type) => el.addEventListener(type, release));
      el.addEventListener("click", (e) => {
        if (e.detail !== 0) return; // keyboard / screen reader only
        if (touch.mode === "tablet") choose();
        else touch.send({ type: "click", button: name });
      });
      el.addEventListener("contextmenu", (e) => e.preventDefault());
    }

    const wheel = $("dock-wheel");
    let last = null, travelled = 0, spin = 0;
    wheel.addEventListener("pointerdown", (e) => {
      wheel.setPointerCapture(e.pointerId);
      last = e.clientY;
      travelled = 0;
    });
    wheel.addEventListener("pointermove", (e) => {
      if (last === null) return;
      const dy = e.clientY - last;
      last = e.clientY;
      travelled += Math.abs(dy);
      if (travelled < 5) return;
      spin += dy;
      wheel.style.setProperty("--spin", `${spin}px`);
      touch.queue({ type: "scroll", dx: 0, dy: -dy / 14 }); // like a wheel: pull it down, the page goes down
    });
    ["pointerup", "pointercancel"].forEach((type) => wheel.addEventListener(type, () => { last = null; }));
    wheel.addEventListener("click", () => {
      if (travelled >= 5) return;
      touch.vibrate();
      touch.send({ type: "click", button: "middle" });
    });

    $("dock-btn-double").addEventListener("click", () => {
      touch.vibrate();
      touch.send({ type: "click", button: "left", double: true });
    });
    $("dock-btn-drag").addEventListener("click", () => {
      touch.dragLocked = !touch.dragLocked;
      $("dock-btn-drag").setAttribute("aria-pressed", String(touch.dragLocked));
      touch.vibrate();
      touch.send({ type: touch.dragLocked ? "touch_down" : "touch_up", button: "left" });
      this.toast(i18n.t(touch.dragLocked ? "dragOn" : "dragOff"));
    });
  }

  bindSettings() {
    const save = (key, value) => localStorage.setItem(`remotetab_${key}`, value);
    const fields = { quality: $("setting-quality"), fps: $("setting-fps"), scale: $("setting-scale") };
    const preset = $("setting-stream-preset");
    const show = () => {
      preset.value = this.preset;
      for (const [key, el] of Object.entries(fields)) {
        el.value = String(this.settings[key]);
        if (!el.value) { // saved by an older version
          this.settings[key] = PRESETS.performance[key];
          el.value = String(this.settings[key]);
        }
      }
    };
    const apply = (name) => {
      this.preset = name;
      save("stream_preset", name);
      for (const key of Object.keys(fields)) save(key, this.settings[key]);
      show();
      this.sendStreamSettings();
    };
    show();
    preset.addEventListener("change", () => {
      Object.assign(this.settings, PRESETS[preset.value]);
      apply(preset.value);
    });
    for (const [key, el] of Object.entries(fields)) {
      el.addEventListener("change", () => {
        this.settings[key] = parseFloat(el.value);
        apply("custom");
      });
    }

    const fit = $("setting-fit");
    const setFit = (mode) => {
      fit.value = mode;
      $("stage").className = `stage fit-${mode}`;
      this.touch.placeCursor();
    };
    setFit(localStorage.getItem("remotetab_fit") === "cover" ? "cover" : "contain");
    fit.addEventListener("change", () => {
      save("fit", fit.value);
      setFit(fit.value);
    });

    const sensitivity = $("setting-sensitivity");
    sensitivity.value = this.touch.sensitivity;
    sensitivity.addEventListener("input", () => {
      this.touch.sensitivity = parseFloat(sensitivity.value);
      save("sensitivity", sensitivity.value);
    });

    const lang = $("setting-lang");
    lang.value = i18n.currentLang;
    lang.addEventListener("change", () => {
      i18n.setLanguage(lang.value);
      this.send({ type: "get_monitors" });
    });
  }

  renderMonitors(monitors, activeIndex) {
    $("btn-monitors").hidden = monitors.length <= 2; // "all" plus a single screen: nothing to pick
    $("monitors-list").replaceChildren(...monitors.map((m) => {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "choice";
      item.setAttribute("aria-pressed", String(m.index === activeIndex));
      item.textContent = m.index === 0 ? i18n.t("allMonitors") : `${i18n.t("monitor")} ${m.index}`;
      const size = document.createElement("small");
      size.textContent = `${m.width} × ${m.height}`;
      item.append(size);
      item.addEventListener("click", () => {
        this.send({ type: "set_monitor", index: m.index });
        $("modal-monitors").close();
      });
      return item;
    }));
  }

  // ---------- physical keyboard ----------
  bindPhysicalKeyboard() {
    const names = {
      Escape: "esc", " ": "space", Control: "ctrl", Meta: "win", AltGraph: "alt", ContextMenu: "apps",
      ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down",
    };
    const modifiers = ["ctrl", "alt", "shift", "win"];
    const held = new Map(); // event.code -> key, since event.key can change before release

    const isLocal = () => {
      const el = document.activeElement;
      return !this.authenticated || document.querySelector("dialog[open]") ||
        el?.matches("input, select, textarea") || (el?.matches("button") && el.matches(":focus-visible"));
    };

    window.addEventListener("keydown", (e) => {
      if (isLocal() || e.isComposing || e.key === "Dead" || e.key === "Process") return;
      e.preventDefault();
      const altGr = e.getModifierState("AltGraph");
      if (e.key.length === 1 && e.key !== " " && ((!e.ctrlKey && !e.metaKey && !e.altKey) || altGr)) {
        this.send({ type: "text", text: e.key });
        return;
      }
      const key = names[e.key] || e.key.toLowerCase();
      if (e.repeat && modifiers.includes(key)) return;
      held.set(e.code, key);
      this.send({ type: "key_down", key });
    });
    window.addEventListener("keyup", (e) => {
      const key = held.get(e.code);
      if (!held.delete(e.code)) return;
      e.preventDefault();
      this.send({ type: "key_up", key });
    });
    window.addEventListener("blur", () => {
      held.forEach((key) => this.send({ type: "key_up", key }));
      held.clear();
    });
  }
}

window.addEventListener("DOMContentLoaded", () => { window.app = new DeskTabApp(); });
