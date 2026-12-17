"""
DeskTab - Cloudflare Quick Tunnel
Runs cloudflared in the background and reports `ready` only once the public
address really resolves.
"""

import ctypes
import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.request

CLOUDFLARED_DOWNLOAD_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
URL_RE = re.compile(r"https://(?!api\.)[a-zA-Z0-9-]+\.trycloudflare\.com")


def is_published(host):
    """True once the hostname has a public DNS record.

    Cloudflare hands out the address minutes before its DNS record exists. Asking over
    HTTPS keeps the "no such name" answer out of the PC's and the router's DNS cache.
    """
    try:
        request = urllib.request.Request(
            f"https://1.1.1.1/dns-query?name={host}&type=A", headers={"Accept": "application/dns-json"}
        )
        with urllib.request.urlopen(request, timeout=6) as response:
            return bool(json.load(response).get("Answer"))
    except Exception:  # DNS over HTTPS blocked on this network
        try:
            return bool(socket.getaddrinfo(host, 443))
        except OSError:
            return False


def _kill_with_parent(process):
    """cloudflared must not outlive DeskTab, even if DeskTab crashes or is killed."""
    k32 = ctypes.WinDLL("kernel32")
    k32.CreateJobObjectW.restype = ctypes.c_void_p
    k32.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint]
    k32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    job = k32.CreateJobObjectW(None, None)
    info = ctypes.create_string_buffer(144)  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (x64)
    info[16:20] = (0x2000).to_bytes(4, "little")  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    k32.SetInformationJobObject(job, 9, info, 144)
    k32.AssignProcessToJobObject(job, int(process._handle))
    return job  # never closed: Windows closes it when DeskTab ends


class TunnelManager:
    """state: off, downloading, starting, publishing, ready, error."""

    def __init__(self, port, bin_dir, on_ready=lambda: None):
        self.port = port
        self.bin_dir = os.path.abspath(bin_dir)
        self.on_ready = on_ready
        self.state = "off"
        self.error = None  # "download" or "cloudflare"
        self.progress = 0
        self.url = None
        self.process = None
        self._lock = threading.Lock()
        self._stop = threading.Event()

    def start(self):
        self.stop()
        with self._lock:
            self._stop = stop = threading.Event()
            self.state, self.error, self.url = "starting", None, None
        threading.Thread(target=self._run, args=(stop,), daemon=True).start()

    def stop(self):
        with self._lock:
            self._stop.set()
            self.state, self.url = "off", None
            process, self.process = self.process, None
        if process:
            process.kill()
            process.wait()

    def _set(self, stop, state, error=None, url=None):
        """Ignores a run that has been stopped or replaced."""
        with self._lock:
            if stop.is_set():
                return False
            self.state, self.error, self.url = state, error, url
            return True

    def _run(self, stop):
        step = "download"
        try:
            exe = self._cloudflared(stop)
            step = "cloudflare"
            with self._lock:
                if stop.is_set():
                    return
                self.state = "starting"
                self.process = process = subprocess.Popen(
                    [exe, "tunnel", "--url", f"http://127.0.0.1:{self.port}", "--no-autoupdate"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                    text=True, encoding="utf-8", errors="replace",
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            _kill_with_parent(process)
            for line in process.stderr:  # ends when cloudflared exits
                if " ERR " in line:
                    print("[cloudflared]", line.strip())
                match = URL_RE.search(line)
                if match and self.state == "starting" and self._set(stop, "publishing", url=match[0]):
                    threading.Thread(target=self._wait_published, args=(stop, match[0]), daemon=True).start()
            raise RuntimeError("cloudflared exited")
        except Exception as e:
            if self._set(stop, "error", step):
                print(f"[!] Tunnel ({step}): {e}")

    def _wait_published(self, stop, url):
        host = url.removeprefix("https://")
        while not stop.wait(4):
            if self.state != "publishing":
                return
            if is_published(host):
                if self._set(stop, "ready", url=url):
                    self.on_ready()
                return

    def _cloudflared(self, stop):
        path = os.path.join(self.bin_dir, "cloudflared.exe")
        if os.path.isfile(path):
            return path
        if system := shutil.which("cloudflared"):
            return system

        os.makedirs(self.bin_dir, exist_ok=True)
        self._set(stop, "downloading")

        def hook(count, size, total):
            if stop.is_set():
                raise RuntimeError("stopped")
            if total > 0:
                self.progress = min(100, count * size * 100 // total)

        # Download beside the target: an interrupted transfer must not leave a broken exe.
        part = f"{path}.{time.monotonic_ns()}.part"
        try:
            urllib.request.urlretrieve(CLOUDFLARED_DOWNLOAD_URL, part, reporthook=hook)
            os.replace(part, path)
        finally:
            if os.path.exists(part):
                os.remove(part)
        return path
