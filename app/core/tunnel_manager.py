"""
DeskTab - Cloudflare Tunnel Manager
Automates Cloudflare Quick Tunnel creation, QR code generation,
URL extraction, and Windows clipboard copying.
"""

import os
import re
import sys
import shutil
import urllib.request
import subprocess
import threading
import time
import qrcode
import io

CLOUDFLARED_DOWNLOAD_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"


class TunnelManager:
    """Manages Cloudflare Quick Tunnel lifecycle and QR code display."""

    def __init__(self, port: int = 8000, bin_dir: str = "bin"):
        self.port = port
        self.bin_dir = os.path.abspath(bin_dir)
        self.process = None
        self.public_url = None
        self.is_running = False
        self._url_event = threading.Event()
        self._stop_event = threading.Event()

    def get_cloudflared_path(self) -> str:
        """Finds or returns path to cloudflared executable."""
        local_path = os.path.join(self.bin_dir, "cloudflared.exe")
        if os.path.isfile(local_path):
            return local_path

        system_path = shutil.which("cloudflared")
        if system_path:
            return system_path

        return local_path

    def ensure_cloudflared(self, progress_callback=None) -> str:
        """Ensures cloudflared executable exists. Downloads if missing."""
        path = self.get_cloudflared_path()
        if os.path.isfile(path) or shutil.which("cloudflared"):
            return path

        os.makedirs(self.bin_dir, exist_ok=True)
        print("[*] Cloudflared not found. Downloading official executable...")
        print(f"[*] Downloading from: {CLOUDFLARED_DOWNLOAD_URL}")

        def reporthook(count, block_size, total_size):
            if total_size > 0:
                percent = int(count * block_size * 100 / total_size)
                percent = min(100, percent)
                if progress_callback:
                    progress_callback(percent)
                else:
                    sys.stdout.write(f"\r[*] Download progress: {percent}% ")
                    sys.stdout.flush()

        try:
            # Download beside the target: an interrupted transfer must not leave a broken exe.
            urllib.request.urlretrieve(CLOUDFLARED_DOWNLOAD_URL, path + ".part", reporthook=reporthook)
            os.replace(path + ".part", path)
            print("\n[+] Cloudflared downloaded successfully!")
            return path
        except Exception as e:
            print(f"\n[-] Failed to download cloudflared: {e}")
            raise

    def start_tunnel(self, timeout: int = 40) -> str:
        """
        Starts the Cloudflare Quick Tunnel and waits for public trycloudflare.com URL.
        Returns the public HTTPS URL.
        """
        cloudflared_bin = self.ensure_cloudflared()
        self._url_event.clear()
        self._stop_event.clear()
        self.public_url = None

        cmd = [
            cloudflared_bin,
            "tunnel",
            "--url",
            f"http://127.0.0.1:{self.port}",
            "--no-autoupdate",
        ]

        # Hide window on Windows if desired
        creationflags = 0
        if sys.platform == "win32":
            creationflags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0

        self.process = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            encoding="utf-8",
            errors="replace",
            creationflags=creationflags,
        )
        self.is_running = True

        # Thread to read stderr and parse trycloudflare URL
        def reader():
            while not self._stop_event.is_set() and self.process and self.process.poll() is None:
                line = self.process.stderr.readline()
                if not line:
                    break
                if "trycloudflare.com" in line:
                    m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
                    if m and not self.public_url:
                        self.public_url = m.group(0)
                        self._url_event.set()

        t = threading.Thread(target=reader, daemon=True)
        t.start()

        # Wait for URL
        got_url = self._url_event.wait(timeout=timeout)
        if not got_url or not self.public_url:
            self.stop_tunnel()
            raise TimeoutError("Cloudflare tunnel failed to initialize within timeout.")

        return self.public_url

    def copy_to_clipboard(self, text: str):
        """Copies text to Windows Clipboard."""
        try:
            subprocess.run(["clip"], input=text.encode("utf-16le"), check=True, creationflags=0x08000000)
            return True
        except Exception:
            return False

    def print_qr_code(self, url: str):
        """Prints high-contrast ASCII QR code to terminal."""
        try:
            # Reconfigure stdout to UTF-8 to prevent CP1254 crashes on Windows
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8")
            qr = qrcode.QRCode(border=2)
            qr.add_data(url)
            qr.make(fit=True)
            qr.print_ascii(invert=True)
        except Exception as e:
            print(f"[!] Could not print QR code in terminal: {e}")

    def generate_qr_base64(self, url: str) -> str:
        """Generates PNG base64 QR code for web UI embedding."""
        try:
            import base64
            qr = qrcode.QRCode(box_size=8, border=2)
            qr.add_data(url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            return ""

    def stop_tunnel(self):
        """Terminates cloudflared tunnel process."""
        self._stop_event.set()
        self.is_running = False
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=3)
            except Exception:
                try:
                    self.process.kill()
                except Exception:
                    pass
            self.process = None
