/**
 * DeskTab - Touch, mouse and zoom handling.
 * Coordinates are sent normalised (0..1), so stream resolution can change freely.
 */

const LONG_PRESS_MS = 420;
const TAP_MS = 350;
const MOUSE_BUTTONS = ["left", "middle", "right"];

class TouchController {
  constructor(canvas, sendCallback) {
    this.canvas = canvas;
    this.stage = document.getElementById("stage");
    this.view = document.getElementById("view");
    this.cursorEl = document.getElementById("remote-cursor");
    this.rawSend = sendCallback;
    this.mode = localStorage.getItem("remotetab_mode") || "tablet"; // 'tablet' or 'trackpad'
    this.sensitivity = parseFloat(localStorage.getItem("remotetab_sensitivity")) || 1.2;

    this.activeButton = "left"; // what a tap does in tablet mode
    this.dragLocked = false;
    this.isDragging = false;
    this.lastTap = { time: 0, x: 0, y: 0 };
    this.mouseButtons = new Set();

    this.zoomLevel = 1;
    this.pan = { x: 0, y: 0 };
    this.cursor = null;
    this.stageSize = { w: 1, h: 1 };

    // High-rate input is merged and sent once per display frame.
    this.queued = null;
    this.remainder = { x: 0, y: 0 };

    new ResizeObserver(([entry]) => {
      this.stageSize = { w: entry.contentRect.width || 1, h: entry.contentRect.height || 1 };
      this.setZoom(this.zoomLevel);
    }).observe(this.stage);

    this.bindEvents();
  }

  // ---------- sending ----------
  send(data) {
    this.flush(); // keep order: the last move goes before the click
    this.rawSend(data);
  }

  queue(data) {
    const q = this.queued;
    if (q && q.type === data.type) {
      if (data.type === "touch_move") Object.assign(q, data);
      else { q.dx += data.dx; q.dy += data.dy; }
      return;
    }
    this.flush();
    this.queued = data;
    requestAnimationFrame(() => this.flush());
  }

  flush() {
    const q = this.queued;
    if (!q) return;
    this.queued = null;
    if (q.type === "move_relative") {
      // Carry fractions over, otherwise slow movement gets rounded away.
      const x = q.dx + this.remainder.x, y = q.dy + this.remainder.y;
      q.dx = Math.round(x);
      q.dy = Math.round(y);
      this.remainder = { x: x - q.dx, y: y - q.dy };
      if (!q.dx && !q.dy) return;
    }
    this.rawSend(q);
  }

  setMode(mode) {
    this.mode = mode;
    localStorage.setItem("remotetab_mode", mode);
  }

  vibrate(pattern = 12) {
    try { navigator.vibrate?.(pattern); } catch (e) { }
  }

  // ---------- geometry ----------
  /** Picture rectangle inside a w × h box, honouring object-fit letterboxing/cropping. */
  contentBox(w, h) {
    const cw = this.canvas.width, ch = this.canvas.height;
    const fit = this.stage.classList.contains("fit-cover") ? Math.max : Math.min;
    const s = fit(w / cw, h / ch);
    return { x: (w - cw * s) / 2, y: (h - ch * s) / 2, w: cw * s, h: ch * s };
  }

  clientToDesktop(clientX, clientY) {
    const rect = this.canvas.getBoundingClientRect(); // includes zoom and pan
    const box = this.contentBox(rect.width || 1, rect.height || 1);
    const clamp = (v) => Math.max(0, Math.min(1, v));
    return {
      x: clamp((clientX - rect.left - box.x) / box.w),
      y: clamp((clientY - rect.top - box.y) / box.h),
    };
  }

  /** Zooms; with a client point given, that point of the picture stays put. */
  setZoom(level, clientX = null, clientY = null) {
    const zoom = Math.max(1, Math.min(5, level));
    if (clientX !== null) {
      const stage = this.stage.getBoundingClientRect();
      const grow = zoom / this.zoomLevel - 1;
      this.pan.x -= (clientX - (stage.left + stage.width / 2) - this.pan.x) * grow;
      this.pan.y -= (clientY - (stage.top + stage.height / 2) - this.pan.y) * grow;
    }
    this.zoomLevel = zoom;
    const maxX = (this.stageSize.w * (zoom - 1)) / 2, maxY = (this.stageSize.h * (zoom - 1)) / 2;
    this.pan.x = Math.max(-maxX, Math.min(maxX, this.pan.x));
    this.pan.y = Math.max(-maxY, Math.min(maxY, this.pan.y));
    this.view.style.transform = zoom === 1 ? "" : `translate(${this.pan.x}px, ${this.pan.y}px) scale(${zoom})`;
    document.getElementById("btn-zoom-reset").hidden = zoom < 1.02;
    document.getElementById("zoom-level-text").textContent = `${Math.round(zoom * 100)}%`;
    this.placeCursor();
  }

  /** x, y in 0..1, or null when the cursor is on another monitor. */
  setCursor(x, y) {
    this.cursor = x === null ? null : { x, y };
    this.placeCursor();
  }

  placeCursor() {
    this.cursorEl.toggleAttribute("hidden", !this.cursor);
    if (!this.cursor) return;
    const box = this.contentBox(this.stageSize.w, this.stageSize.h);
    this.cursorEl.style.transform =
      `translate(${box.x + this.cursor.x * box.w}px, ${box.y + this.cursor.y * box.h}px) scale(${1 / this.zoomLevel})`;
  }

  ripple(x, y, right = false) {
    const el = document.createElement("div");
    el.className = right ? "ripple ripple-right" : "ripple";
    el.style.left = `${x}px`;
    el.style.top = `${y}px`;
    document.body.appendChild(el);
    el.addEventListener("animationend", () => el.remove());
  }

  // ---------- events ----------
  bindEvents() {
    const s = this.stage;
    const opts = { passive: false };
    s.addEventListener("touchstart", (e) => this.onTouchStart(e), opts);
    s.addEventListener("touchmove", (e) => this.onTouchMove(e), opts);
    s.addEventListener("touchend", (e) => this.onTouchEnd(e), opts);
    s.addEventListener("touchcancel", (e) => this.onTouchEnd(e, true), opts);

    s.addEventListener("mousedown", (e) => this.onMouseDown(e));
    s.addEventListener("mousemove", (e) => this.onMouseMove(e));
    s.addEventListener("mouseleave", () => document.body.classList.remove("local-mouse"));
    // On window: releasing outside the picture must still release the button.
    window.addEventListener("mouseup", (e) => this.onMouseUp(e));
    s.addEventListener("wheel", (e) => this.onWheel(e), opts);
    s.addEventListener("contextmenu", (e) => e.preventDefault());
  }

  onTouchStart(e) {
    if (e.target.closest("button")) return;
    e.preventDefault();
    document.body.classList.remove("local-mouse");
    // targetTouches: a thumb holding a mouse button below must not count here.
    const touches = e.targetTouches;

    if (touches.length === 1) {
      const t = touches[0];
      this.start = { x: t.clientX, y: t.clientY, time: performance.now(), desk: this.clientToDesktop(t.clientX, t.clientY) };
      this.last = { x: t.clientX, y: t.clientY, time: e.timeStamp };
      this.moved = false;
      this.longPressed = false;
      this.hadTwoFingers = false;

      if (this.mode === "tablet" && !this.dragLocked) {
        const { x, y, desk } = this.start;
        this.longPressTimer = setTimeout(() => {
          this.longPressed = true;
          this.vibrate([20, 40, 20]);
          this.ripple(x, y, true);
          this.send({ type: "click", button: "right", ...desk });
        }, LONG_PRESS_MS);
      }
    } else if (touches.length === 2) {
      clearTimeout(this.longPressTimer);
      this.endDrag();
      this.hadTwoFingers = true;
      this.gesture = null; // becomes 'scroll' or 'zoom'
      this.twoLast = this.pinch(touches);
      this.twoStart = { ...this.twoLast, zoom: this.zoomLevel };
    }
  }

  pinch([a, b]) {
    return {
      dist: Math.hypot(b.clientX - a.clientX, b.clientY - a.clientY) || 1,
      x: (a.clientX + b.clientX) / 2,
      y: (a.clientY + b.clientY) / 2,
    };
  }

  onTouchMove(e) {
    if (!this.start) return;
    e.preventDefault();
    const touches = e.targetTouches;
    if (touches.length === 2) return this.onTwoFingerMove(touches);
    if (touches.length !== 1 || this.hadTwoFingers) return;

    const t = touches[0];
    if (!this.moved && Math.hypot(t.clientX - this.start.x, t.clientY - this.start.y) > 9) {
      this.moved = true;
      clearTimeout(this.longPressTimer);
    }

    if (this.mode === "tablet") {
      if (!this.moved || this.longPressed) return;
      if (!this.isDragging && !this.dragLocked) {
        this.isDragging = true;
        this.send({ type: "touch_down", button: "left", ...this.start.desk });
      }
      this.queue({ type: "touch_move", ...this.clientToDesktop(t.clientX, t.clientY) });
    } else {
      const dx = t.clientX - this.last.x, dy = t.clientY - this.last.y;
      const speed = Math.hypot(dx, dy) / Math.max(1, e.timeStamp - this.last.time);
      const gain = this.sensitivity * (1 + Math.min(1.5, speed)); // fast flicks travel further
      this.queue({ type: "move_relative", dx: dx * gain, dy: dy * gain });
    }
    this.last = { x: t.clientX, y: t.clientY, time: e.timeStamp };
  }

  onTwoFingerMove(touches) {
    const p = this.pinch(touches);
    if (!this.gesture) {
      // Decide once per gesture so scrolling never turns into zooming halfway.
      if (Math.abs(p.dist - this.twoStart.dist) > 24) this.gesture = "zoom";
      else if (Math.hypot(p.x - this.twoStart.x, p.y - this.twoStart.y) > 8) {
        this.gesture = this.zoomLevel > 1.02 ? "zoom" : "scroll";
      } else return;
    }
    const dx = p.x - this.twoLast.x, dy = p.y - this.twoLast.y;
    if (this.gesture === "zoom") {
      this.pan.x += dx;
      this.pan.y += dy;
      this.setZoom(this.twoStart.zoom * (p.dist / this.twoStart.dist), p.x, p.y);
    } else {
      this.queue({ type: "scroll", dx: -dx / 40, dy: dy / 40 });
    }
    this.twoLast = p;
  }

  endDrag() {
    if (!this.isDragging) return;
    this.isDragging = false;
    this.send({ type: "touch_up", button: "left" });
  }

  onTouchEnd(e, cancelled = false) {
    if (!this.start) return;
    e.preventDefault();
    clearTimeout(this.longPressTimer);
    if (e.targetTouches.length > 0) return;

    const start = this.start;
    this.start = null;
    const quick = performance.now() - start.time < TAP_MS;
    const dragged = this.isDragging;
    this.endDrag();
    if (cancelled || dragged || !quick) return;

    if (this.hadTwoFingers) {
      if (this.gesture) return;
      this.vibrate(20);
      const at = this.mode === "tablet" ? start.desk : {};
      this.send({ type: "click", button: "right", ...at });
      return;
    }
    if (this.moved || this.longPressed || this.dragLocked) return;

    this.vibrate();
    if (this.mode === "trackpad") {
      this.send({ type: "click", button: "left" });
      return;
    }
    // Windows only accepts a double click on nearly the same pixel; fingers drift.
    const now = performance.now(), prev = this.lastTap;
    const again = now - prev.time < 400 && Math.hypot(start.x - prev.x, start.y - prev.y) < 28;
    const desk = again ? prev.desk : start.desk;
    this.lastTap = { time: now, x: start.x, y: start.y, desk };
    this.ripple(start.x, start.y, this.activeButton === "right");
    this.send({ type: "click", button: this.activeButton, ...desk });
  }

  // ---------- real mouse ----------
  onMouseDown(e) {
    if (e.target.closest("button") || !MOUSE_BUTTONS[e.button]) return;
    e.preventDefault();
    document.activeElement?.blur?.(); // hand the keyboard back to the PC
    const button = MOUSE_BUTTONS[e.button];
    this.mouseButtons.add(button);
    this.send({ type: "touch_down", button, ...this.clientToDesktop(e.clientX, e.clientY) });
  }

  onMouseMove(e) {
    document.body.classList.add("local-mouse"); // the local pointer replaces the remote one
    this.queue({ type: "touch_move", ...this.clientToDesktop(e.clientX, e.clientY) });
  }

  onMouseUp(e) {
    const button = MOUSE_BUTTONS[e.button];
    if (!this.mouseButtons.delete(button)) return;
    this.send({ type: "touch_up", button, ...this.clientToDesktop(e.clientX, e.clientY) });
  }

  onWheel(e) {
    e.preventDefault();
    if (e.ctrlKey || e.metaKey) {
      this.setZoom(this.zoomLevel * Math.exp(-e.deltaY / 300), e.clientX, e.clientY);
      return;
    }
    const unit = e.deltaMode === 1 ? 3 : 100; // lines or pixels per notch
    this.queue({ type: "scroll", dx: e.deltaX / unit, dy: -e.deltaY / unit });
  }
}
