"""
DeskTab - Low-Latency Screen Capturer
GPU capture through DXGI Desktop Duplication (dxcam), falling back to GDI (mss).
One shared frame store: any number of clients read the same captured frame.
"""

import struct
import threading
import time

import cv2
import mss
import numpy as np

try:
    import dxcam
except Exception:  # no usable GPU / driver: GDI still works
    dxcam = None

try:
    from core.input_controller import input_ctrl
except ImportError:
    from input_controller import input_ctrl

PACKET_FRAME = 1
PACKET_CURSOR = 2
CURSOR_HIDDEN = (0xFFFF, 0xFFFF)
DXGI_RETRY_SECONDS = 3.0


class ScreenCapturer:
    def __init__(self):
        self.sct = mss.MSS()
        self.monitor_index = 1  # 0 = all monitors combined
        self._lock = threading.Lock()
        self._cam = None
        self._cam_retry_at = 0.0
        self._frame = None
        self._seq = 0

    # ---------- monitors ----------
    def get_monitors_list(self):
        return [
            {
                "index": idx,
                "label": "All Monitors (Combined)" if idx == 0 else f"Monitor {idx}",
                "width": mon["width"],
                "height": mon["height"],
                "top": mon["top"],
                "left": mon["left"],
            }
            for idx, mon in enumerate(self.sct.monitors)
        ]

    def set_monitor(self, index: int):
        if not 0 <= index < len(self.sct.monitors):
            return False
        with self._lock:
            if index != self.monitor_index:
                self.monitor_index = index
                self._frame = None
                self._close_camera()
                self._cam_retry_at = 0.0
        return True

    def get_active_monitor_bounds(self):
        monitors = self.sct.monitors
        if self.monitor_index < len(monitors):
            return monitors[self.monitor_index]
        return monitors[min(1, len(monitors) - 1)]

    # ---------- capture ----------
    def _close_camera(self):
        if self._cam is not None:
            try:
                self._cam.release()
            except Exception:
                pass
            self._cam = None

    def _open_camera(self):
        """Opens the DXGI output whose desktop position matches the active monitor."""
        self._cam_retry_at = time.perf_counter() + DXGI_RETRY_SECONDS
        if dxcam is None or self.monitor_index == 0:
            return
        mon = self.get_active_monitor_bounds()
        try:
            factory = getattr(dxcam, "__factory")
            for d, outputs in enumerate(factory.outputs):
                for o, out in enumerate(outputs):
                    out.update_desc()
                    rect = out.desc.DesktopCoordinates
                    if (rect.left, rect.top) == (mon["left"], mon["top"]):
                        self._cam = dxcam.create(device_idx=d, output_idx=o, output_color="BGRA")
                        return
        except Exception as e:
            print(f"[!] DXGI capture unavailable, using GDI: {e}")

    def poll(self):
        """Returns (frame, seq). seq only changes when screen content changed."""
        with self._lock:
            if self._cam is None and time.perf_counter() >= self._cam_retry_at:
                self._open_camera()

            if self._cam is not None:
                try:
                    frame = self._cam.grab()
                    if frame is not None:
                        self._frame = frame
                        self._seq += 1
                    if self._frame is not None:
                        return self._frame, self._seq
                except Exception:
                    self._close_camera()

            # GDI path, also used for the very first frame of an idle screen.
            frame = np.asarray(self.sct.grab(self.get_active_monitor_bounds()))
            if self._frame is None or not np.array_equal(frame, self._frame):
                self._frame = frame
                self._seq += 1
            return self._frame, self._seq

    def cursor(self):
        """Cursor position on the active monitor, normalised to 0..65534."""
        mon = self.get_active_monitor_bounds()
        x, y = input_ctrl.get_cursor_position()
        x, y = x - mon["left"], y - mon["top"]
        if not (0 <= x < mon["width"] and 0 <= y < mon["height"]):
            return CURSOR_HIDDEN
        return (
            round(x * 65534 / max(1, mon["width"] - 1)),
            round(y * 65534 / max(1, mon["height"] - 1)),
        )

    @staticmethod
    def encode(frame, quality: int, scale: float) -> bytes:
        h, w = frame.shape[:2]
        # Cap at Full HD, keep aspect ratio, never upscale.
        scale = min(scale, 1920 / w, 1080 / h, 1.0)
        if scale < 1.0:
            size = (max(1, int(w * scale)), max(1, int(h * scale)))
            frame = cv2.resize(frame, size, interpolation=cv2.INTER_AREA)
        ok, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
        if not ok:
            raise RuntimeError("JPEG encoding failed")
        return jpeg.tobytes()


class ClientStream:
    """Per-client pacing, flow control and quality adaptation.

    The client acknowledges every frame once it is drawn. Limiting unacknowledged
    frames keeps stale images from piling up in socket and tunnel buffers.
    """

    IDLE_SHARPEN_AFTER = 0.25
    SHARP_QUALITY = 80

    def __init__(self, quality=35, fps=60, scale=1.0):
        self.configure(quality, fps, scale)
        self.frame_id = 0
        self.sent_at = {}
        self.base_rtt = None
        self.adapt = 1.0
        self.low_res = False
        self._adapt_at = 0.0
        self._seq = -1
        self._cursor = None
        self._next_due = 0.0
        self._frame_at = 0.0
        self._sharp = False

    def configure(self, quality, fps, scale):
        self.quality = max(20, min(95, int(quality)))
        self.fps = max(10, min(120, int(fps)))
        self.scale = max(0.4, min(1.0, float(scale)))
        self._seq = -1  # resend with the new settings even if the screen is idle

    @property
    def window(self):
        """Frames allowed in flight: enough to fill the link, never more."""
        return max(2, min(16, int((self.base_rtt or 0.0) * self.fps) + 2))

    def can_send(self):
        return len(self.sent_at) < self.window

    def ack(self, frame_id, now=None):
        sent = self.sent_at.pop(frame_id, None)
        if sent is None:
            return
        now = time.perf_counter() if now is None else now
        rtt = now - sent
        # Slow upward drift lets the baseline follow a network change.
        self.base_rtt = rtt if self.base_rtt is None else min(rtt, self.base_rtt * 1.002)
        if now < self._adapt_at:
            return
        if rtt > self.base_rtt * 1.5 + 0.06:
            self.adapt = max(0.4, self.adapt * 0.85)
            self._adapt_at = now + 0.25
        elif rtt < self.base_rtt * 1.2 + 0.025:
            self.adapt = min(1.0, self.adapt + 0.04)
            self._adapt_at = now + 0.25
        # Hysteresis, so the resolution does not flap.
        if self.adapt < 0.5:
            self.low_res = True
        elif self.adapt > 0.9:
            self.low_res = False

    def next_packet(self, capturer, max_wait=0.25):
        """Blocks in a worker thread until there is something new to send."""
        # Paced here rather than with asyncio.sleep: the event-loop clock on
        # Windows ticks every 15.6 ms, which cannot hit a 16.7 ms frame interval.
        deadline = time.perf_counter() + max_wait
        while True:
            now = time.perf_counter()
            cursor = capturer.cursor()
            if now >= self._next_due:
                frame, seq = capturer.poll()
                now = time.perf_counter()
                changed = seq != self._seq
                sharpen = (
                    not changed and not self._sharp and self.adapt > 0.6
                    and now - self._frame_at > self.IDLE_SHARPEN_AFTER
                )
                if changed or sharpen:
                    quality, scale = self.quality, self.scale
                    # Occasional updates (typing, a blinking caret) go out sharp at
                    # once; only continuous motion uses the low-bitrate quality.
                    sparse = now - self._frame_at > 0.15 and self.adapt > 0.6
                    if sharpen or sparse:
                        quality = max(quality, self.SHARP_QUALITY)
                    else:
                        quality = max(20, int(quality * self.adapt))
                        scale *= 0.67 if self.low_res else 1.0
                    jpeg = capturer.encode(frame, quality, scale)
                    self._next_due = max(self._next_due + 1 / self.fps, now - 0.5 / self.fps)
                    self._seq, self._sharp = seq, quality >= self.SHARP_QUALITY
                    self._frame_at, self._cursor = now, cursor
                    self.frame_id = (self.frame_id + 1) & 0xFFFFFFFF
                    self.sent_at[self.frame_id] = time.perf_counter()
                    return struct.pack(">BIHH", PACKET_FRAME, self.frame_id, *cursor) + jpeg
            if cursor != self._cursor:
                self._cursor = cursor
                return struct.pack(">BIHH", PACKET_CURSOR, 0, *cursor)
            if now >= deadline:
                return None
            time.sleep(0.002)


screen_capturer = ScreenCapturer()
