"""
DeskTab - Async Web Server & Remote Desktop Host
Streams PC desktop to mobile web browsers with ultra-low latency,
supports Cloudflare Quick Tunnels, bilingual messages, and multi-monitor touch input.
"""

import os
import sys
import json
import time
import socket
import secrets
import asyncio
from aiohttp import web

# Add project root and core to sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Writable files (config, cloudflared) live next to DeskTab.exe when packaged.
DATA_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else BASE_DIR
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
CORE_DIR = os.path.join(BASE_DIR, "core")
if CORE_DIR not in sys.path:
    sys.path.insert(0, CORE_DIR)

from core.input_controller import input_ctrl
from core.screen_capturer import screen_capturer, ClientStream
from core.tunnel_manager import TunnelManager

# Ensure UTF-8 output on Windows terminal
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Prevent Windows PC from sleeping while streaming
def set_keep_awake(enable: bool = True):
    if sys.platform == "win32":
        try:
            import ctypes
            ES_CONTINUOUS = 0x80000000
            ES_SYSTEM_REQUIRED = 0x00000001
            ES_DISPLAY_REQUIRED = 0x00000002
            flags = ES_CONTINUOUS | (ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED if enable else 0)
            ctypes.windll.kernel32.SetThreadExecutionState(flags)
        except Exception:
            pass


def get_local_ip() -> str:
    """Finds local network IP address (e.g. 192.168.1.100)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def find_free_port(start_port: int = 8000) -> int:
    """Finds an available local port starting from start_port."""
    for port in range(start_port, 65535):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    return start_port


class DeskTabServer:
    def __init__(self, config_path: str = None):
        self.config_path = config_path or os.path.join(DATA_DIR, "config.json")
        self.load_config()
        self.valid_tokens = set()
        self.admin_token = secrets.token_hex(16)
        self.valid_tokens.add(self.admin_token)

        configured_port = int(self.config.get("port", 8000))
        if not 1 <= configured_port <= 65535:
            print(f"[!] Invalid configured port {configured_port}; falling back to 8000.")
            configured_port = 8000
        self.port = find_free_port(configured_port)
        self.tunnel_manager = TunnelManager(port=self.port, bin_dir=os.path.join(DATA_DIR, "bin"))
        self.cloudflare_url = None
        self.local_url = f"http://{get_local_ip()}:{self.port}"
        self.active_websockets = set()
        self.pin_failures = []

    def load_config(self):
        default_config = {
            "port": 8000,
            "pin": f"{secrets.randbelow(10**6):06d}",
            "require_pin": True,
            "default_quality": 35,
            "default_fps": 60,
            "default_scale": 1.0,
            "language": "en",
            "keep_awake": True,
            "enable_cloudflare": True,
        }
        if os.path.isfile(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    loaded_config = json.load(f)
                if not isinstance(loaded_config, dict):
                    raise ValueError("config.json root must be a JSON object")
                self.config = {**default_config, **loaded_config}
            except Exception as e:
                backup_path = self.config_path + ".invalid"
                try:
                    os.replace(self.config_path, backup_path)
                    print(f"[!] Invalid config moved to {backup_path}: {e}")
                except OSError:
                    print(f"[!] Could not preserve invalid config: {e}")
                self.config = default_config.copy()
                self.save_config()
        else:
            self.config = default_config.copy()
            self.save_config()

    def save_config(self):
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[-] Config save error: {e}")

    async def handle_index(self, request):
        """Serves main web application."""
        return web.FileResponse(
            os.path.join(BASE_DIR, "web", "index.html"), headers={"Cache-Control": "no-cache"}
        )

    async def handle_manifest(self, request):
        return web.FileResponse(os.path.join(BASE_DIR, "web", "manifest.json"))

    async def handle_favicon(self, request):
        return web.Response(status=204)

    async def handle_icon(self, request):
        icon_path = os.path.join(BASE_DIR, "icon.ico")
        if not os.path.isfile(icon_path):
            raise web.HTTPNotFound()
        return web.FileResponse(icon_path, headers={"Content-Type": "image/x-icon"})

    async def handle_auth(self, request):
        """Validates PIN and returns authentication token."""
        try:
            data = await request.json()
            # No await between this check and the append below, so parallel requests
            # cannot slip past it. Global limit: behind the tunnel every visitor shares one address, and
            # a short PIN must not be guessable. QR/token login is unaffected.
            now = time.monotonic()
            self.pin_failures = [t for t in self.pin_failures if now - t < 60]
            if len(self.pin_failures) >= 5:
                return web.json_response({"success": False, "error": "rate_limited"}, status=429)

            pin = str(data.get("pin", "")).strip()

            expected_pin = str(self.config["pin"]).strip()
            require_pin = self.config.get("require_pin", True)

            if not require_pin or secrets.compare_digest(pin.encode(), expected_pin.encode()):
                token = secrets.token_hex(16)
                self.valid_tokens.add(token)
                return web.json_response({"success": True, "token": token})
            else:
                self.pin_failures.append(now)
                return web.json_response({"success": False, "error": "Invalid PIN code"}, status=401)
        except Exception as e:
            return web.json_response({"success": False, "error": str(e)}, status=400)

    async def handle_status(self, request):
        """Returns server and monitor status."""
        monitors = screen_capturer.get_monitors_list()
        return web.json_response({
            "status": "online",
            "cloudflare_url": self.cloudflare_url,
            "local_url": self.local_url,
            "monitors": monitors,
            "active_monitor": screen_capturer.monitor_index,
            "require_pin": self.config.get("require_pin", True),
            "connected_clients": len(self.active_websockets),
        })

    def server_info(self):
        return {
            "type": "server_info",
            "cloudflare_url": self.cloudflare_url,
            "local_url": self.local_url,
            "require_pin": self.config.get("require_pin", True),
        }

    async def broadcast(self, message):
        for ws in list(self.active_websockets):
            try:
                await ws.send_json(message)
            except Exception:
                pass

    async def handle_ws(self, request):
        """WebSocket connection for real-time video stream and touch/keyboard input."""
        ws = web.WebSocketResponse(max_msg_size=1024 * 1024, compress=False)
        await ws.prepare(request)

        self.active_websockets.add(ws)

        # Client streaming preferences
        client = {
            "authenticated": not self.config.get("require_pin", True),
            "stream": ClientStream(
                self.config.get("default_quality", 35),
                self.config.get("default_fps", 60),
                self.config.get("default_scale", 1.0),
            ),
            "wake": asyncio.Event(),
        }

        # Send server info
        await ws.send_json(self.server_info())

        # Send monitors list
        await ws.send_json({
            "type": "monitors_list",
            "monitors": screen_capturer.get_monitors_list(),
            "active_index": screen_capturer.monitor_index,
        })

        if not client["authenticated"]:
            await ws.send_json({"type": "auth_required"})

        # Stream task running in background
        stream_task = asyncio.create_task(self._stream_loop(ws, client))

        try:
            async for msg in ws:
                if msg.type == web.WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                        await self._handle_client_input(ws, data, client)
                    except Exception as e:
                        print(f"WS error: {e}")
                elif msg.type == web.WSMsgType.ERROR:
                    break
        finally:
            stream_task.cancel()
            self.active_websockets.discard(ws)
            # A dropped connection must not leave a button or Ctrl held down.
            if client["authenticated"]:
                input_ctrl.release_all()

        return ws

    @staticmethod
    def _point(data):
        """Maps normalised (0..1) client coordinates to native desktop pixels."""
        x, y = data.get("x"), data.get("y")
        if x is None or y is None:
            return None, None
        mon = screen_capturer.get_active_monitor_bounds()
        x, y = max(0.0, min(1.0, float(x))), max(0.0, min(1.0, float(y)))
        return (
            mon["left"] + round(x * (mon["width"] - 1)),
            mon["top"] + round(y * (mon["height"] - 1)),
        )

    async def _handle_client_input(self, ws, data, client):
        msg_type = data.get("type", "")

        # Authentication check
        if msg_type == "auth":
            token = data.get("token", "")
            if token in self.valid_tokens or not self.config.get("require_pin", True):
                client["authenticated"] = True
                await ws.send_json({"type": "auth_result", "success": True, "token": token})
            else:
                await ws.send_json({"type": "auth_result", "success": False, "error": "Invalid Token"})
            client["wake"].set()
            return

        if msg_type == "check_auth":
            if not self.config.get("require_pin", True):
                client["authenticated"] = True
                client["wake"].set()
                await ws.send_json({"type": "auth_result", "success": True})
            else:
                await ws.send_json({"type": "auth_required"})
            return

        # Enforce authentication for input commands
        if not client["authenticated"]:
            return

        # A frame was drawn: frees a slot in the in-flight window
        if msg_type == "ack":
            client["stream"].ack(data.get("id"))
            client["wake"].set()
            return

        # Ping / Pong
        if msg_type == "ping":
            await ws.send_json({"type": "pong", "ts": data.get("ts", 0)})
            return

        # Stream settings
        if msg_type == "set_stream":
            client["stream"].configure(
                data.get("quality", 35), data.get("fps", 60), data.get("scale", 1.0)
            )
            return

        # Monitor switching
        if msg_type == "set_monitor":
            idx = int(data.get("index", 1))
            screen_capturer.set_monitor(idx)
            # Notify all clients of new monitor
            await self.broadcast({
                "type": "monitors_list",
                "monitors": screen_capturer.get_monitors_list(),
                "active_index": screen_capturer.monitor_index,
            })
            return

        if msg_type == "get_monitors":
            await ws.send_json({
                "type": "monitors_list",
                "monitors": screen_capturer.get_monitors_list(),
                "active_index": screen_capturer.monitor_index,
            })
            return

        # Anything that sleeps between press and release runs in a worker thread;
        # awaiting it keeps input events in order.
        # Mouse & Touch Inputs
        if msg_type == "click":
            btn = data.get("button", "left")
            x, y = self._point(data)
            double = data.get("double", False)
            await asyncio.to_thread(input_ctrl.click, btn, x, y, double)

        elif msg_type == "touch_down":
            btn = data.get("button", "left")
            x, y = self._point(data)
            input_ctrl.mouse_down(button=btn, x=x, y=y)

        elif msg_type == "touch_move":
            x, y = self._point(data)
            if x is not None and y is not None:
                input_ctrl.move_to(x, y)

        elif msg_type == "touch_up":
            btn = data.get("button", "left")
            x, y = self._point(data)
            input_ctrl.mouse_up(button=btn, x=x, y=y)

        elif msg_type == "move_relative":
            dx = data.get("dx", 0)
            dy = data.get("dy", 0)
            input_ctrl.move_relative(dx, dy)

        elif msg_type == "scroll":
            dx = data.get("dx", 0)
            dy = data.get("dy", 0)
            input_ctrl.scroll(dx=dx, dy=dy)

        # Keyboard Inputs
        elif msg_type == "key":
            k = data.get("key", "")
            action = data.get("action", "press")
            if action == "press":
                await asyncio.to_thread(input_ctrl.key_press, k)
            elif action == "down":
                input_ctrl.key_down(k)
            elif action == "up":
                input_ctrl.key_up(k)

        elif msg_type == "key_down":
            k = data.get("key", "")
            input_ctrl.key_down(k)

        elif msg_type == "key_up":
            k = data.get("key", "")
            input_ctrl.key_up(k)

        elif msg_type == "text":
            txt = data.get("text", "")
            if txt:
                await asyncio.to_thread(input_ctrl.type_unicode, str(txt))

        elif msg_type == "shortcut":
            name = data.get("name", "")
            if name:
                await asyncio.to_thread(input_ctrl.shortcut, name)

    async def _stream_loop(self, ws, client):
        """Sends frames as fast as the client can draw them, never faster."""
        stream, wake = client["stream"], client["wake"]
        while not ws.closed:
            try:
                wake.clear()
                if not client["authenticated"]:
                    await wake.wait()
                    continue
                if not stream.can_send():
                    try:
                        await asyncio.wait_for(wake.wait(), 2.0)
                    except asyncio.TimeoutError:
                        stream.sent_at.clear()  # client tab was suspended
                    continue

                packet = await asyncio.to_thread(stream.next_packet, screen_capturer)
                if packet:
                    await ws.send_bytes(packet)
            except asyncio.CancelledError:
                raise
            except ConnectionError:
                break
            except Exception as e:
                # e.g. the secure desktop (UAC, lock screen) cannot be captured
                if str(e) != client.get("last_error"):
                    client["last_error"] = str(e)
                    print(f"[!] Stream: {e}")
                await asyncio.sleep(0.2)

    def say(self, en, tr):
        """Console text in the configured language; English unless set to "tr"."""
        print(tr if self.config.get("language") == "tr" else en)

    def print_access(self, title, url):
        print("\n" + "=" * 65)
        self.say(*title)
        print(f"  {url}")
        print("=" * 65)
        self.tunnel_manager.print_qr_code(f"{url}?token={self.admin_token}")

    def print_banner(self):
        print("\n  DeskTab - by jeaxwdd")
        print(f"  PIN: {self.config['pin']}")
        if str(self.config["pin"]) == "1234":
            self.say(
                "  [!] The PIN is still 1234. Change it in config.json.",
                "  [!] PIN hala 1234. config.json icinden degistirin.",
            )
        self.print_access(
            ("  SAME WI-FI (lowest latency)", "  AYNI WI-FI (en dusuk gecikme)"), self.local_url
        )
        self.say("  Runs while this window is open.", "  Bu pencere acik kaldigi surece calisir.")

    async def start(self):
        """Initializes and runs the web server and Cloudflare tunnel."""
        # Phones drop off Wi-Fi all the time; asyncio would print a traceback each time.
        asyncio.get_running_loop().set_exception_handler(
            lambda loop, ctx: None
            if isinstance(ctx.get("exception"), ConnectionError)
            else loop.default_exception_handler(ctx)
        )
        if self.config.get("keep_awake", True):
            set_keep_awake(True)

        app = web.Application()
        app.router.add_get("/", self.handle_index)
        app.router.add_get("/manifest.json", self.handle_manifest)
        app.router.add_get("/icon.png", self.handle_icon)
        app.router.add_get("/favicon.ico", self.handle_favicon)
        app.router.add_post("/api/auth", self.handle_auth)
        app.router.add_get("/api/status", self.handle_status)
        app.router.add_get("/ws", self.handle_ws)

        # Serve static assets
        web_dir = os.path.join(BASE_DIR, "web")
        app.router.add_static("/css/", path=os.path.join(web_dir, "css"), name="css")
        app.router.add_static("/js/", path=os.path.join(web_dir, "js"), name="js")

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "0.0.0.0", self.port)
        await site.start()

        # The local address works immediately; the tunnel may take a while.
        self.print_banner()

        # Start Cloudflare Tunnel if enabled
        if self.config.get("enable_cloudflare", True):
            try:
                self.say("[*] Starting Cloudflare tunnel...", "[*] Cloudflare tüneli başlatılıyor...")
                self.cloudflare_url = await asyncio.get_running_loop().run_in_executor(
                    None, self.tunnel_manager.start_tunnel
                )
                # Auto-copy link to Windows clipboard
                cf_url_with_token = f"{self.cloudflare_url}?token={self.admin_token}"
                self.print_access(("  FROM ANYWHERE (Cloudflare)", "  HER YERDEN (Cloudflare)"), self.cloudflare_url)
                if self.tunnel_manager.copy_to_clipboard(cf_url_with_token):
                    self.say("  Link copied to clipboard.", "  Baglanti panoya kopyalandi.")
                await self.broadcast(self.server_info())
            except Exception as e:
                print(f"[!] Cloudflare tunnel error: {e}")
                self.say(f"[*] The local address still works: {self.local_url}", f"[*] Yerel adres calismaya devam ediyor: {self.local_url}")
        else:
            print("[*] Cloudflare tunnel disabled; local network only.")

        # Keep server running until stopped
        try:
            while True:
                await asyncio.sleep(3600)
        except (KeyboardInterrupt, asyncio.CancelledError):
            pass
        finally:
            set_keep_awake(False)
            for ws in list(self.active_websockets):
                try:
                    await ws.close(code=1001, message=b"Server shutting down")
                except Exception:
                    pass
            self.tunnel_manager.stop_tunnel()
            await runner.cleanup()


def main():
    server = DeskTabServer()

    # Closing the console window kills Python without cleanup, which would leave
    # cloudflared running and the tunnel open.
    if sys.platform == "win32":
        import ctypes
        handler_type = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)

        def on_console_event(event):
            if event >= 2:  # close, logoff, shutdown
                server.tunnel_manager.stop_tunnel()
            return 0

        server._console_handler = handler_type(on_console_event)  # keep a reference
        ctypes.windll.kernel32.SetConsoleCtrlHandler(server._console_handler, 1)

    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        server.say("\n[*] Server stopped.", "\n[*] Sunucu durduruldu.")
        sys.exit(0)
    except Exception as e:
        print(f"\n[-] DeskTab: {e}")
        if getattr(sys, "frozen", False):
            input("Press Enter to close")  # keep the message readable
        sys.exit(1)


if __name__ == "__main__":
    main()
