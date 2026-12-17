"""
DeskTab - internet links without an account
Cloudflare opens some new addresses within two minutes and others not at all, so
DeskTab asks for a few at once and keeps the first one that really resolves. Until
then a Pinggy link, which works within seconds but closes after an hour, fills in.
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
RACE = 3  # addresses requested at once
PINGGY_RE = re.compile(r"https://[a-zA-Z0-9.-]+\.(?:pinggy-free\.link|pinggy\.link|pinggy\.net)")
PINGGY_SECONDS = 59 * 60  # free links end after 60 minutes; renew just before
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

    def __init__(self, port, bin_dir, on_ready=lambda: None, use_pinggy=True):
        self.port = port
        self.bin_dir = os.path.abspath(bin_dir)
        self.on_ready = on_ready
        self.state = "off"
        self.error = None  # "download" or "cloudflare"
        self.progress = 0
        self.url = None
        self.processes = []
        self.use_pinggy = use_pinggy
        self.pinggy_url = None
        self.pinggy_process = None
        self._lock = threading.Lock()
        self._stop = threading.Event()

    def link(self):
        """(address, kind); kind is "cloudflare", "pinggy" or "opening" (not reachable yet)."""
        with self._lock:
            if self.state == "ready":
                return self.url, "cloudflare"
            if self.pinggy_url:
                return self.pinggy_url, "pinggy"
            return self.url, "opening"

    def start(self):
        self.stop()
        with self._lock:
            self._stop = stop = threading.Event()
            self.state, self.error, self.url = "starting", None, None
        threading.Thread(target=self._run, args=(stop,), daemon=True).start()
        if self.use_pinggy:
            threading.Thread(target=self._pinggy, args=(stop,), daemon=True).start()

    def stop(self):
        with self._lock:
            self._stop.set()
            self.state, self.url, self.pinggy_url = "off", None, None
            processes, self.processes = self.processes, []
            if self.pinggy_process:
                processes.append(self.pinggy_process)
                self.pinggy_process = None
        for process in processes:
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
                for _ in range(RACE):
                    process = subprocess.Popen(
                        [exe, "tunnel", "--url", f"http://127.0.0.1:{self.port}", "--no-autoupdate"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                        text=True, encoding="utf-8", errors="replace",
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                    self.processes.append(process)
                    _kill_with_parent(process)
                processes = list(self.processes)
            for process in processes:
                threading.Thread(target=self._read, args=(stop, process), daemon=True).start()
        except Exception as e:
            print(f"[!] Tunnel ({step}): {e}")
            self._set(stop, "error", step)

    def _read(self, stop, process):
        url = None
        for line in process.stderr:  # ends when cloudflared exits
            if " ERR " in line:
                print("[cloudflared]", line.strip())
            match = URL_RE.search(line)
            if match and not url:
                url = match[0]
                with self._lock:
                    if not stop.is_set() and self.state == "starting":
                        self.state, self.url = "publishing", url
                threading.Thread(target=self._wait_published, args=(stop, process, url), daemon=True).start()
        with self._lock:
            if process in self.processes:
                self.processes.remove(process)
                if not self.processes and not stop.is_set():
                    self.state, self.error, self.url = "error", "cloudflare", None

    def _wait_published(self, stop, process, url):
        while not stop.wait(4) and process.poll() is None:
            if not is_published(url.removeprefix("https://")):
                continue
            with self._lock:
                if stop.is_set() or self.state == "ready" or process not in self.processes:
                    return
                self.state, self.url = "ready", url
                losers = [p for p in self.processes if p is not process]
                self.processes = [process]
            for loser in losers:
                loser.kill()
            self.on_ready()
            return

    def _pinggy(self, stop):
        """Keeps a Pinggy link up until Cloudflare is ready.

        The last Pinggy link stays open after that, so a phone using it is not cut off.
        """
        ssh = os.path.expandvars(r"%SystemRoot%\System32\OpenSSH\ssh.exe")
        if not os.path.isfile(ssh):
            return
        os.makedirs(self.bin_dir, exist_ok=True)
        askpass = os.path.join(self.bin_dir, "askpass.bat")  # Pinggy wants an empty password
        with open(askpass, "w") as f:
            f.write("@echo.\n")
        # "free@": otherwise ssh sends the Windows user name. No personal keys or ssh config either.
        command = [ssh, "-F", "none", "-T", "-p", "443", "-R", f"0:127.0.0.1:{self.port}"]
        for option in (
            "StrictHostKeyChecking=accept-new", "UserKnownHostsFile=known_hosts", "IdentitiesOnly=yes",
            "IdentityFile=none", "IdentityAgent=none", "NumberOfPasswordPrompts=1", "ConnectTimeout=10",
            "ServerAliveInterval=15", "ExitOnForwardFailure=yes",
        ):
            command += ["-o", option]
        command.append("free@free.pinggy.io")
        while not stop.is_set() and self.state != "ready":
            with self._lock:
                if stop.is_set():
                    return
                self.pinggy_process = process = subprocess.Popen(
                    command, cwd=self.bin_dir, stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace",
                    env={**os.environ, "SSH_ASKPASS": askpass, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": "x"},
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            _kill_with_parent(process)
            timer = threading.Timer(PINGGY_SECONDS, process.kill)
            timer.daemon = True
            timer.start()
            for line in process.stdout:  # ends when the link closes
                match = PINGGY_RE.search(line)
                if match and not self.pinggy_url:
                    with self._lock:
                        if stop.is_set():
                            return
                        self.pinggy_url = match[0]
                    self.on_ready()
                elif "denied" in line or "refused" in line or "timed out" in line:
                    print("[pinggy]", line.strip())
            timer.cancel()
            with self._lock:
                if self.pinggy_process is process:
                    self.pinggy_url = self.pinggy_process = None
            stop.wait(10)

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
