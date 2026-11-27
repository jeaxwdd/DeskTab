<div align="center">

# 📱 DeskTab
### Turn Your Windows PC Screen into a High-Performance Mobile Tablet

Control your PC desktop directly from any smartphone or tablet browser with ultra-low latency, smooth 60 FPS streaming, and native touch controls — powered by free, zero-config Cloudflare Quick Tunnels.

[![Python Version](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Network](https://img.shields.io/badge/Network-Cloudflare%20Quick%20Tunnels-F38020?style=for-the-badge&logo=cloudflare&logoColor=white)](https://www.cloudflare.com/)
[![WebSockets](https://img.shields.io/badge/WebSocket-Binary%20Protocol-010101?style=for-the-badge&logo=socketdotio&logoColor=white)](https://websockets.spec.whatwg.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](https://github.com/jeaxwdd/DeskTab/blob/main/LICENSE)

[Features](#-features) •
[Quick Start](#-quick-start--installation) •
[Touch & Zoom Controls](#-touch--zoom-controls) •
[Technical Architecture](#%EF%B8%8F-technical-architecture) •
[Configuration](#%EF%B8%8F-configuration-configjson) •
[Troubleshooting](#-troubleshooting--faq) •
[Directory Layout](#-directory-structure)

---

</div>

## 📌 Overview

**DeskTab** turns your smartphone, iPad, or Android tablet into a secondary graphics tablet and full PC remote controller. **No client app installation required** — it runs seamlessly inside Safari, Chrome, Edge, or Firefox.

Unlike traditional remote desktop tools that require static IPs, complex port forwarding, or account subscriptions, DeskTab leverages **Cloudflare Quick Tunnels** to automatically establish a private, high-speed, TLS-encrypted connection with an instant terminal QR code.

---

## 🌟 Features

| Feature | Description |
| :--- | :--- |
| ⚡ **1080p @ 60 FPS Streaming** | Powered by high-speed MSS screen grab and OpenCV SIMD-accelerated JPEG encoding on a non-blocking background pipeline. |
| 🌐 **Zero Port Forwarding** | No router configuration required. Every launch spins up a secure HTTPS/WSS Cloudflare Quick Tunnel and an auto-login QR code. |
| 🔍 **Pinch-to-Zoom & Pan** | Smooth 2-finger pinch-to-zoom (1.0x to 4.0x) and canvas panning on mobile, or `Ctrl + Mouse Wheel` on desktop browsers. |
| 📱 **Direct Tablet Touch Mode** | Tap anywhere to instantly click and drag. Features long-press (400ms) right-click, 2-finger right-click, and quick action docks. |
| 🖱️ **Virtual Trackpad Mode** | Switch to touchpad mode for relative mouse navigation with precision cursor acceleration and 2-finger vertical scrolling. |
| ⌨️ **Mobile Keyboard & Dictation** | Send text using your phone's native keyboard, emoji picker, and voice dictation with dedicated Enter, Backspace, and Clear buttons. |
| 🖥️ **Multi-Monitor Switching** | Hot-switch between connected monitors on the fly or mirror all displays in combined panoramic mode. |
| 🔒 **PIN & Token Authentication** | Protect access with a 4-digit PIN. Scanning the terminal QR code securely logs your mobile browser in automatically. |
| 🔋 **Keep-Awake Integration** | Windows execution state management prevents PC sleep or display lockouts while active streaming sessions are running. |
| 📱 **Mobile PWA Ready** | Add DeskTab to your phone's Home Screen for a distraction-free, fullscreen app experience. |

---

## 🔍 Touch & Zoom Controls

DeskTab is designed from the ground up for natural mobile gestures alongside full desktop mouse compatibility:

```text
📱 MOBILE TOUCH GESTURES:
├─ Single Finger Tap      ──► Left Click (or currently active dock button)
├─ Long Press (400ms)     ──► Right Click with haptic feedback
├─ Two-Finger Tap         ──► Instant Right Click
├─ Two-Finger Scroll      ──► Vertical Page Scroll (Up / Down)
├─ Two-Finger Pinch       ──► Smooth Zoom (1.0x – 4.0x)
├─ Two-Finger Drag (Zoom) ──► Canvas Pan / Navigate zoomed area
└─ Floating Zoom Badge    ──► Click to instantly reset zoom to 100%

💻 PC & LAPTOP CONTROLS:
├─ Ctrl + Mouse Wheel     ──► Zoom in / out focused on mouse cursor
├─ Shift + Mouse Wheel    ──► Horizontal Pan when zoomed in
├─ Left Click & Drag      ──► Standard PC mouse dragging
└─ On-Screen Controls     ──► Floating [+] / [-] / [100%] buttons
```

---

## ⚡ Quick Start & Installation

### System Requirements
- **Host PC:** Windows 10 or Windows 11 (64-bit)
- **Network:** Local Wi-Fi or Internet access
- **Client Device:** iOS Safari, Android Chrome, or any modern web browser

### 1️⃣ Clone or Download
Clone this repository or extract the ZIP release to a permanent directory:
```bash
git clone https://github.com/jeaxwdd/DeskTab.git
cd DeskTab
```

### 2️⃣ One-Click Setup (`setup.bat`)
Double-click **`setup.bat`** in the project root:
- Detects or automatically installs Python 3.12 via Windows `winget`.
- Creates an isolated Python virtual environment (`.venv`).
- Installs SIMD requirements (`aiohttp`, `mss`, `opencv`, `Pillow`, `qrcode`, `numpy`).
- Verifies screen capturer hardware support.
- Generates a custom-icon **"DeskTab"** shortcut directly on your Windows Desktop.

### 3️⃣ Launch & Connect
1. Double-click the **DeskTab** shortcut on your Desktop (or run `start.bat`).
2. A unique Cloudflare Tunnel link and **ASCII QR Code** will appear in the command window.
3. Scan the QR code using your phone's camera app.
4. Your PC screen will instantly appear on your mobile device!

---

## 🛠️ Technical Architecture

```text
             [ Windows PC Host ]
                      │
       ┌──────────────┼──────────────┐
       ▼              ▼              ▼
[ MSS Screen Capture ] [ OpenCV SIMD Engine ] [ Win32 ctypes SendInput ]
  (1080p Desktop Grab)   (SIMD Turbo JPEG)     (Sub-millisecond Input)
       │              │              │
       └──────────────┬──────────────┘
                      │
         [ aiohttp Async Server ]
                      │
         ┌────────────┴────────────┐
         ▼                         ▼
  [ Local Network ]       [ Cloudflare Tunnel ]
(http://192.168.x.x:8000) (https://*.trycloudflare.com)
         │                         │
         └────────────┬────────────┘
                      ▼
        [ Mobile Browser Client (HTML5) ]
         • GPU Canvas Renderer (ImageBitmap)
         • Resilient Binary WebSocket Protocol
         • Pinch-to-Zoom & Coordinate Remapping
         • Real-Time FPS, Resolution & Ping Stats
```

---

## ⚙️ Configuration (`config.json`)

The server configuration can be customized via `config.json`:

```json
{
  "port": 8000,
  "pin": "1234",
  "require_pin": true,
  "default_quality": 35,
  "default_fps": 60,
  "default_scale": 1.0,
  "language": "en",
  "keep_awake": true,
  "enable_cloudflare": true
}
```

| Setting | Default | Description |
| :--- | :--- | :--- |
| `port` | `8000` | Local HTTP & WebSocket listening port. |
| `pin` | `"1234"` | 4-digit security PIN for client authentication. |
| `require_pin` | `true` | When `false`, clients connect without authentication prompts. |
| `default_quality` | `35` | JPEG quality level (`20`–`95`). `35` delivers low latency and minimal bandwidth. |
| `default_fps` | `60` | Target frame rate (`10`–`60`). |
| `default_scale` | `1.0` | Stream resolution scaling factor (`1.0` for full 1080p). |
| `language` | `"en"` | Initial web interface language (`"en"` or `"tr"`). |
| `keep_awake` | `true` | Prevents Windows from going into sleep mode while streaming. |
| `enable_cloudflare`| `true` | Creates a public HTTPS tunnel. Set to `false` for local-network-only streaming. |

---

## 🔧 Troubleshooting & FAQ

<details>
<summary><b>1. The setup window closes immediately</b></summary>
Ensure the files were extracted from the ZIP archive with Windows CRLF line endings preserved. Do not run <code>setup.bat</code> directly from inside the ZIP file without extracting.
</details>

<details>
<summary><b>2. Cloudflare tunnel fails to initialize</b></summary>
Check that your antivirus or Windows Firewall is not blocking outbound connections from <code>cloudflared.exe</code>. If you are on the same Wi-Fi network, you can always connect directly to the Local IP address shown in the terminal (e.g., <code>http://192.168.1.50:8000</code>).
</details>

<details>
<summary><b>3. Experiencing frame drops or input lag</b></summary>
Open the in-app Settings menu on your phone:
- Change the stream preset to <b>Balanced</b> (720p @ 30 FPS).
- Lower the <b>Image Quality</b> to <code>35%</code> or <code>45%</code> to minimize bandwidth requirements.
- Ensure your PC's GPU/CPU is not under heavy load from background applications.
</details>

<details>
<summary><b>4. How do I right-click on my phone?</b></summary>
You have 3 options:
1. <b>Long-Press:</b> Hold your finger on the screen for 400ms.
2. <b>Two-Finger Tap:</b> Tap with two fingers simultaneously.
3. <b>Dock Switcher:</b> Tap the <b>Right Click</b> button in the bottom dock to make all subsequent single-finger taps act as right clicks.
</details>

---

## 📂 Directory Structure

```text
DeskTab/
├── 🚀 setup.bat                # Automated installer and dependency manager
├── 📜 START_HERE.txt           # Quick-reference documentation
├── ⚙️ config.json              # Host streaming preferences and port settings
│
├── 📁 app/
│   ├── 🚀 start.bat            # One-click direct host launcher
│   ├── 🐍 server.py            # Async Web server & binary WebSocket host
│   ├── 🎨 icon.ico             # Application and shortcut icon
│   │
│   ├── 📁 core/                # Core engine modules
│   │   ├── screen_capturer.py  # MSS + OpenCV accelerated screen capture
│   │   ├── input_controller.py # Windows ctypes SendInput handler
│   │   └── tunnel_manager.py   # Cloudflare tunnel & QR code generator
│   │
│   ├── 📁 tools/               # Validation & utility scripts
│   │   ├── create_shortcut.ps1 # Desktop shortcut creator with custom icon
│   │   ├── setup_check.py      # Automated system diagnostics script
│   │   └── requirements.txt    # Python package dependencies
│   │
│   └── 📁 web/                 # Web client assets
│       ├── index.html          # Responsive canvas application
│       ├── manifest.json       # PWA / Add-to-Home-Screen manifest
│       ├── css/style.css       # Glassmorphism mobile UI layout
│       └── js/                 # Touch, zoom, keyboard, and stream engines
```

---

## 🛡️ Security & Privacy

- **End-to-End Encryption:** Traffic routed over Cloudflare is protected with modern TLS/SSL (`https://` and `wss://`).
- **Token Protection:** The server enforces token and PIN authentication before handling any input commands.
- **Self-Hosted & Private:** Video frames are streamed directly from your PC to your client browser. No video data or keystrokes are ever logged or stored on external servers.

---

## 🤝 Contributing

Contributions are welcome! If you would like to report bugs, suggest features, or submit pull requests:
1. Fork this repository.
2. Create a feature branch (`git checkout -b feature/MyFeature`).
3. Commit your changes (`git commit -m 'feat: Add MyFeature'`).
4. Push to the branch (`git push origin feature/MyFeature`).
5. Open a **Pull Request**.

---

## 📄 License

This project is licensed under the [MIT License](https://github.com/jeaxwdd/DeskTab/blob/main/LICENSE).

<div align="center">

**Developed with ❤️ by [jeaxwdd](https://github.com/jeaxwdd)**

</div>
