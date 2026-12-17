"""
DeskTab - Native Windows Input Controller
Provides high-performance, DPI-aware mouse and keyboard simulation
using pure Windows ctypes (SendInput / user32.dll).
Zero external C++ compiler or native build dependencies.
"""

import ctypes
import time
from ctypes import wintypes

# Enable Per-Monitor DPI Awareness so screen coordinates match 1:1
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

user32 = ctypes.windll.user32

# 64-bit and 32-bit compatible ULONG_PTR definition
ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong

# Input Types
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
INPUT_HARDWARE = 2

# Mouse Event Flags
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000
MOUSEEVENTF_ABSOLUTE = 0x8000

# Keyboard Event Flags
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008

# Common Virtual Key Codes
VK_MAP = {
    "backspace": 0x08,
    "tab": 0x09,
    "clear": 0x0C,
    "enter": 0x0D,
    "return": 0x0D,
    "shift": 0x10,
    "ctrl": 0x11,
    "control": 0x11,
    "alt": 0x12,
    "pause": 0x13,
    "printscreen": 0x2C,
    "insert": 0x2D,
    "capslock": 0x14,
    "esc": 0x1B,
    "escape": 0x1B,
    "space": 0x20,
    "pageup": 0x21,
    "pagedown": 0x22,
    "end": 0x23,
    "home": 0x24,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "select": 0x29,
    "print": 0x2A,
    "execute": 0x2B,
    "printscreen": 0x2C,
    "insert": 0x2D,
    "delete": 0x2E,
    "help": 0x2F,
    "win": 0x5B,
    "windows": 0x5B,
    "lwin": 0x5B,
    "rwin": 0x5C,
    "apps": 0x5D,
    "sleep": 0x5F,
    "numpad0": 0x60,
    "numpad1": 0x61,
    "numpad2": 0x62,
    "numpad3": 0x63,
    "numpad4": 0x64,
    "numpad5": 0x65,
    "numpad6": 0x66,
    "numpad7": 0x67,
    "numpad8": 0x68,
    "numpad9": 0x69,
    "multiply": 0x6A,
    "add": 0x6B,
    "separator": 0x6C,
    "subtract": 0x6D,
    "decimal": 0x6E,
    "divide": 0x6F,
    "f1": 0x70,
    "f2": 0x71,
    "f3": 0x72,
    "f4": 0x73,
    "f5": 0x74,
    "f6": 0x75,
    "f7": 0x76,
    "f8": 0x77,
    "f9": 0x78,
    "f10": 0x79,
    "f11": 0x7A,
    "f12": 0x7B,
    "numlock": 0x90,
    "scrolllock": 0x91,
    "volume_mute": 0xAD,
    "volume_down": 0xAE,
    "volume_up": 0xAF,
    "media_next": 0xB0,
    "media_prev": 0xB1,
    "media_stop": 0xB2,
    "media_play_pause": 0xB3,
}

# Ctypes Structures for SendInput
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("union", INPUT_UNION),
    ]


class InputController:
    """Handles all mouse, touch, and keyboard actions on Windows."""

    def __init__(self):
        self.mouse_pressed = {"left": False, "right": False, "middle": False}
        self.held_keys = set()

    def release_all(self):
        """Releases every button and key still held by a client."""
        for button, pressed in list(self.mouse_pressed.items()):
            if pressed:
                self.mouse_up(button)
        for key in list(self.held_keys):
            self.key_up(key)

    def get_screen_size(self):
        """Returns physical primary screen width and height."""
        w = user32.GetSystemMetrics(0)  # SM_CXSCREEN
        h = user32.GetSystemMetrics(1)  # SM_CYSCREEN
        return w, h

    def get_cursor_position(self):
        """Returns current mouse (x, y) coordinates."""
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y

    def move_to(self, x: int, y: int):
        """Moves cursor to exact absolute coordinates (x, y)."""
        user32.SetCursorPos(int(x), int(y))

    def move_relative(self, dx: int, dy: int):
        """Moves cursor relative to current position (for trackpad mode)."""
        inp = INPUT()
        inp.type = INPUT_MOUSE
        inp.union.mi.dx = int(dx)
        inp.union.mi.dy = int(dy)
        inp.union.mi.dwFlags = MOUSEEVENTF_MOVE
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

    def mouse_down(self, button: str = "left", x: int = None, y: int = None):
        """Presses mouse button down (supports left, right, middle)."""
        if x is not None and y is not None:
            self.move_to(x, y)

        flag = MOUSEEVENTF_LEFTDOWN
        if button == "right":
            flag = MOUSEEVENTF_RIGHTDOWN
        elif button == "middle":
            flag = MOUSEEVENTF_MIDDLEDOWN

        self.mouse_pressed[button] = True
        user32.mouse_event(flag, 0, 0, 0, 0)

    def mouse_up(self, button: str = "left", x: int = None, y: int = None):
        """Releases mouse button up."""
        if x is not None and y is not None:
            self.move_to(x, y)

        flag = MOUSEEVENTF_LEFTUP
        if button == "right":
            flag = MOUSEEVENTF_RIGHTUP
        elif button == "middle":
            flag = MOUSEEVENTF_MIDDLEUP

        self.mouse_pressed[button] = False
        user32.mouse_event(flag, 0, 0, 0, 0)

    def click(self, button: str = "left", x: int = None, y: int = None, double: bool = False):
        """Performs a single or double click."""
        if x is not None and y is not None:
            self.move_to(x, y)

        down_flag = MOUSEEVENTF_LEFTDOWN
        up_flag = MOUSEEVENTF_LEFTUP
        if button == "right":
            down_flag = MOUSEEVENTF_RIGHTDOWN
            up_flag = MOUSEEVENTF_RIGHTUP
        elif button == "middle":
            down_flag = MOUSEEVENTF_MIDDLEDOWN
            up_flag = MOUSEEVENTF_MIDDLEUP

        user32.mouse_event(down_flag, 0, 0, 0, 0)
        user32.mouse_event(up_flag, 0, 0, 0, 0)

        if double:
            time.sleep(0.05)
            user32.mouse_event(down_flag, 0, 0, 0, 0)
            user32.mouse_event(up_flag, 0, 0, 0, 0)

    def scroll(self, dx: int = 0, dy: int = 0):
        """Scrolls vertically (dy) or horizontally (dx)."""
        if dy != 0:
            # Positive is scroll up, negative is scroll down
            amount = int(dy * 120)
            user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, amount, 0)
        if dx != 0:
            amount = int(dx * 120)
            user32.mouse_event(MOUSEEVENTF_HWHEEL, 0, 0, amount, 0)

    def key_down(self, key_name: str):
        """Presses a virtual key down."""
        vk = self._resolve_vk(key_name)
        if vk:
            self.held_keys.add(key_name)
            inp = INPUT()
            inp.type = INPUT_KEYBOARD
            inp.union.ki.wVk = vk
            inp.union.ki.dwFlags = 0
            user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

    def key_up(self, key_name: str):
        """Releases a virtual key up."""
        vk = self._resolve_vk(key_name)
        self.held_keys.discard(key_name)
        if vk:
            inp = INPUT()
            inp.type = INPUT_KEYBOARD
            inp.union.ki.wVk = vk
            inp.union.ki.dwFlags = KEYEVENTF_KEYUP
            user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

    def key_press(self, key_name: str):
        """Presses and releases a virtual key."""
        self.key_down(key_name)
        time.sleep(0.015)
        self.key_up(key_name)

    def type_unicode(self, text: str):
        """Types any unicode text (supports Turkish ç, ğ, ı, ö, ş, ü, symbols, etc.)."""
        # UTF-16 code units, so emoji (surrogate pairs) survive the 16-bit field.
        raw = text.encode("utf-16-le", "surrogatepass")
        for unit in (raw[i] | raw[i + 1] << 8 for i in range(0, len(raw), 2)):
            # Key down
            inp_down = INPUT()
            inp_down.type = INPUT_KEYBOARD
            inp_down.union.ki.dwFlags = KEYEVENTF_UNICODE
            inp_down.union.ki.wScan = unit

            # Key up
            inp_up = INPUT()
            inp_up.type = INPUT_KEYBOARD
            inp_up.union.ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
            inp_up.union.ki.wScan = unit

            inputs = (INPUT * 2)(inp_down, inp_up)
            user32.SendInput(2, inputs, ctypes.sizeof(INPUT))

    def shortcut(self, name: str):
        """Executes common system shortcuts."""
        name = name.lower()

        if name == "show_desktop":  # Win + D
            self._combo(["win", "d"])
        elif name == "task_switcher":  # Alt + Tab
            self._combo(["alt", "tab"])
        elif name == "task_manager":  # Ctrl + Shift + Esc
            self._combo(["ctrl", "shift", "esc"])
        elif name == "file_explorer":  # Win + E
            self._combo(["win", "e"])
        elif name == "run_dialog":  # Win + R
            self._combo(["win", "r"])
        elif name == "screenshot":  # Win + Shift + S
            self._combo(["win", "shift", "s"])
        elif name == "lock_pc":  # Lock Workstation
            user32.LockWorkStation()
        elif name == "copy":  # Ctrl + C
            self._combo(["ctrl", "c"])
        elif name == "paste":  # Ctrl + V
            self._combo(["ctrl", "v"])
        elif name == "cut":  # Ctrl + X
            self._combo(["ctrl", "x"])
        elif name == "undo":  # Ctrl + Z
            self._combo(["ctrl", "z"])
        elif name == "select_all":  # Ctrl + A
            self._combo(["ctrl", "a"])
        elif name == "save":  # Ctrl + S
            self._combo(["ctrl", "s"])
        elif name == "volume_up":
            self.key_press("volume_up")
        elif name == "volume_down":
            self.key_press("volume_down")
        elif name == "volume_mute":
            self.key_press("volume_mute")
        elif name == "media_play_pause":
            self.key_press("media_play_pause")
        elif name == "media_next":
            self.key_press("media_next")
        elif name == "media_prev":
            self.key_press("media_prev")

    def _combo(self, keys: list):
        """Presses and releases a key combination in order."""
        for k in keys:
            self.key_down(k)
        time.sleep(0.03)
        for k in reversed(keys):
            self.key_up(k)

    def _resolve_vk(self, key_name: str) -> int:
        """Resolves string key name to Windows virtual key code."""
        k = key_name.lower().strip()
        if k in VK_MAP:
            return VK_MAP[k]
        if len(k) == 1:
            if k.isascii() and k.isalnum():
                return ord(k.upper())
            vk = user32.VkKeyScanW(ctypes.c_wchar(k)) & 0xFFFF
            return 0 if vk == 0xFFFF else vk & 0xFF
        return 0


# Global singleton instance for easy import
input_ctrl = InputController()
