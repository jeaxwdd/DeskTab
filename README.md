<div align="center">

# DeskTab

**Use your Windows PC from any phone, tablet or browser. Nothing to install on the other device.**

[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE)
![Windows 10 and 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4)
[![Download](https://img.shields.io/github/v/release/jeaxwdd/DeskTab?label=download)](https://github.com/jeaxwdd/DeskTab/releases/latest)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)

[**Download**](https://github.com/jeaxwdd/DeskTab/releases/latest) · [Quick start](#quick-start) · [Controls](#controls) · [Performance](#performance) · [Security](#security) · [Türkçe](#türkçe)

<img src="docs/hero.png" alt="DeskTab showing a Windows desktop on a tablet and a phone" width="900">

</div>

Start DeskTab on your PC, scan the QR code, and your desktop opens in the phone's browser. On the same Wi-Fi it connects directly. Away from home it goes through a free Pinggy or Cloudflare link, with no account and no port forwarding.

## Features

- **1080p at 60 FPS**, or up to 120 FPS if your PC, monitor and network can keep up. The screen is captured on the GPU (DXGI).
- **Stays responsive on slow links.** Old frames never queue up, and quality drops and recovers by itself.
- **Touch or trackpad.** Tap directly on the desktop, or steer the cursor with your finger.
- **A mouse on your screen.** Left button, right button, and a wheel you can drag.
- **Full typing.** Phone keyboard, dictation and emoji, plus a PC key panel with Ctrl, Alt, Win and F keys.
- **Fits every screen.** Separate layouts for phone portrait, phone landscape, tablet and PC.
- **Multiple monitors**, pinch to zoom, full screen, Windows shortcuts, English and Turkish.

## Screenshots

**On your PC.** One window with the QR code, the address, the PIN and the number of connected devices.

<img src="docs/window.png" alt="DeskTab window on the PC with QR code, address and PIN" width="720">

| Phone | PC keys | Shortcuts |
| :---: | :---: | :---: |
| <img src="docs/phone.png" alt="Phone layout with on-screen mouse" width="250"> | <img src="docs/phone-keys.png" alt="PC key panel" width="250"> | <img src="docs/phone-shortcuts.png" alt="Shortcuts sheet" width="250"> |

**Phone, landscape.** The controls move to the sides, so the picture keeps the full height.

<img src="docs/landscape.png" alt="Phone landscape layout" width="820">

**PC browser.** Your own mouse and keyboard control the remote PC.

<img src="docs/pc.png" alt="PC browser layout" width="820">

## Quick start

You need Windows 10 or 11 (64-bit) on the PC, and a modern browser on the other device.

1. Download **DeskTab-Setup.exe** from the [latest release](https://github.com/jeaxwdd/DeskTab/releases/latest) and run it. It needs no administrator rights, and it adds DeskTab to your desktop and Start menu.
2. Open DeskTab and scan the QR code with your phone camera:
   - **Same Wi-Fi** has the lowest latency. Allow DeskTab on private networks if Windows Firewall asks.
   - **From anywhere** works on mobile data and other networks. Tap **Enter site** on the first page. See [Internet links](#internet-links).

The installer is not code-signed, so Windows SmartScreen may warn you. Choose **More info → Run anyway**, or run DeskTab from source.

You can also open the address by hand and enter the PIN shown in the window.

### Run from source

1. Download the project with **Code → Download ZIP** and extract it, or clone it:
   ```bash
   git clone https://github.com/jeaxwdd/DeskTab.git
   ```
2. Run `setup.bat`. It installs Python if needed, the required packages, and a desktop shortcut.
3. Open DeskTab from the shortcut.

### Build DeskTab.exe

After setup, run `app\tools\build_exe.bat`, then open `app\dist\DeskTab\DeskTab.exe`. Keep the whole `DeskTab` folder together. The PC that runs it does not need Python.

`app\tools\installer.iss` turns that folder into `DeskTab-Setup.exe` with [Inno Setup](https://jrsoftware.org/isinfo.php). Pushing a `v*` tag does both on GitHub Actions and publishes a release.

## Internet links

DeskTab uses two free services, so a link is ready at once and also lasts. Neither needs an account.

| | Pinggy | Cloudflare |
| :--- | :--- | :--- |
| Ready | Within seconds | After one to more than ten minutes |
| Lasts | 60 minutes, then a new QR code | Until you close DeskTab |
| First page | Tap **Enter site** once | None |
| Address | Contains the PC's public IP | Random words |

DeskTab shows the Pinggy link first and switches the QR code when Cloudflare is ready. A phone that is already connected stays connected. **How it works** in the window explains the same.

To use only Cloudflare, set `enable_pinggy` to `false`. Pinggy uses the OpenSSH client that comes with Windows; without it, DeskTab uses only Cloudflare.

## Controls

| Gesture | Touch mode | Trackpad mode |
| :--- | :--- | :--- |
| Tap | Click where you touch | Click at the cursor |
| Drag one finger | Drag with the left button | Move the cursor |
| Long press | Right click | – |
| Tap with two fingers | Right click | Right click |
| Drag two fingers | Scroll, or pan when zoomed in | Same |
| Pinch | Zoom up to 5× | Same |
| Left / Right buttons | Choose what a tap does | Real buttons: hold and move to drag |
| Wheel | Drag to scroll, tap for middle click | Same |

In a PC browser, use `Ctrl` + mouse wheel to zoom.

## Performance

Measured at 1080p on one PC (Radeon RX 6700 XT), with a moving window on screen:

| | Previous version | Now |
| :--- | ---: | ---: |
| Frame rate | 37–39 FPS | **60 FPS** |
| Screen to client, simulated 15 Mbit/s link | 1974 ms | **75 ms** |
| Screen to client, same PC | 34 ms | 32–34 ms |

Your results depend on the PC, monitor and network. On mobile data, choose **Settings → Stream profile → Balanced**.

## Configuration

DeskTab creates `config.json` on first start, next to `server.py` or `DeskTab.exe`. Restart it after a change.

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `port` | `8000` | Local port; the next free one is used if it is taken |
| `pin` | random, 6 digits | PIN for signing in |
| `require_pin` | `true` | Keep this on while the tunnel is enabled |
| `default_quality` | `35` | JPEG quality during motion, 20–95 |
| `default_fps` | `60` | 10–120 |
| `default_scale` | `1.0` | Resolution, 0.4–1.0 |
| `language` | `"en"` | Language of the DeskTab window, `"en"` or `"tr"`; the web page has its own setting |
| `keep_awake` | `true` | Keeps the PC from sleeping |
| `enable_cloudflare` | `true` | `false` turns off internet access, Pinggy included; the window has a button for it |
| `enable_pinggy` | `true` | `false` uses only Cloudflare for internet links |

## Security

**Anyone who signs in controls your PC.**

- Do not share the QR code or its link. They sign in without the PIN.
- Five wrong PINs lock PIN sign-in for one minute.
- Access tokens expire when DeskTab closes.
- Internet links use HTTPS, but Pinggy or Cloudflare relays your screen and input, so they are not end-to-end encrypted.
- A Pinggy address contains your PC's public IP.
- The local address uses plain HTTP. Use it only on networks you trust.

## Troubleshooting

- **The internet link says the page is not found:** Cloudflare can open new links late ([cloudflared #1835](https://github.com/cloudflare/cloudflared/issues/1835)). Wait until the notice under the QR code goes away.
- **The internet link stopped after an hour:** it was a Pinggy link. Scan the QR code in the window again.
- **The tunnel does not start:** check that your antivirus or firewall allows `cloudflared.exe`. The local address works without it.
- **The phone cannot open the local address:** put both devices on the same network and allow DeskTab through Windows Firewall.
- **The picture freezes on a UAC prompt or the lock screen:** Windows does not let normal apps capture those screens.
- **DeskTab does not behave as expected:** errors are written to `desktab.log`, next to `DeskTab.exe` or `server.py`.
- **Paste does nothing on the local address:** browsers only allow clipboard access over HTTPS. Use the tunnel link, or paste into the text field by hand.

## Project layout

```text
setup.bat                      Installer
app/
  server.py                    Web server, sign-in, stream loop
  window.py                    DeskTab window
  start.bat                    Starts DeskTab from source
  core/screen_capturer.py      Capture, encoding, flow control
  core/input_controller.py     Mouse and keyboard (Win32)
  core/tunnel_manager.py       Pinggy and Cloudflare links
  tools/build_exe.bat          Builds DeskTab.exe
  tools/installer.iss          Builds DeskTab-Setup.exe
  tools/test_stream.py         Self-check
  web/                         Web app: plain HTML, CSS and JavaScript
```

## Contributing

Issues and pull requests are welcome. Before you open a pull request, run the self-check from the `app` folder:

```bash
.venv\Scripts\python tools\test_stream.py
```

## Türkçe

DeskTab, Windows bilgisayarını telefon, tablet veya başka bir bilgisayarın tarayıcısından kullanmanı sağlar. Karşı cihaza bir şey kurman gerekmez.

1. [Son sürümden](https://github.com/jeaxwdd/DeskTab/releases/latest) **DeskTab-Setup.exe** dosyasını indirip çalıştır. Masaüstüne ve Başlat menüsüne DeskTab kısayolunu ekler.
2. DeskTab'ı aç ve QR kodu telefonunun kamerasıyla okut. Aynı Wi-Fi'daysan **Aynı Wi-Fi** sekmesini kullan, gecikmesi en düşüktür. Dışarıdaysan **Her yerden** sekmesine geç, kodu okut ve ilk sayfada **Enter site**'a dokun. Bu geçici Pinggy bağlantısı 60 dakikada kapanır ve adresinde bilgisayarının IP'si görünür. Cloudflare bağlantısı açılınca QR kod ona döner.

Kurulum dosyası imzalı olmadığı için SmartScreen uyarabilir: **Ek bilgi → Yine de çalıştır**.

**Kaynak koddan:** projeyi **Code → Download ZIP** ile indir, klasöre çıkar ve `setup.bat` dosyasını çalıştır.

**Dil:** web sayfasında **Settings → Language** bölümünden Türkçe'yi seç. DeskTab penceresinde sağ üstteki **Türkçe** düğmesine bas.

**Güvenlik:** giriş yapan herkes bilgisayarını kontrol edebilir. QR kodu ve bağlantıyı kimseyle paylaşma.

## License

[MIT](LICENSE) © jeaxwdd

The screenshots show the Wikipedia article [Cappadocia](https://en.wikipedia.org/wiki/Cappadocia), available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
