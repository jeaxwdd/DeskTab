# DeskTab - Turn Your PC into a Mobile Tablet 📱💻
**Created by jeaxwdd**

> Control your Windows PC screen like a native tablet directly from your phone browser on your Wi-Fi or over a free internet link.
> Bilgisayar ekranınızı telefonunuzdan adeta bir tablet gibi Wi-Fi veya ücretsiz internet bağlantısıyla kontrol edin.

---

## 🖥️ DeskTab.exe

Run `tools\build_exe.bat` once, then start `dist\DeskTab\DeskTab.exe`. Keep the whole `DeskTab` folder together; Python is not needed on the PC that runs it.
`tools\build_exe.bat` dosyasını bir kez çalıştırın, sonra `dist\DeskTab\DeskTab.exe` dosyasını açın. `DeskTab` klasörünü bütün olarak taşıyın; çalıştığı bilgisayarda Python gerekmez.

On the same Wi-Fi, use the **Same Wi-Fi** tab: it has the lowest latency.
Aynı Wi-Fi'daysanız **Aynı Wi-Fi** sekmesini kullanın: en düşük gecikme odur.

---

## ⚡ Quick Start / Hızlı Başlangıç (For Fresh Systems)

### English 🇬🇧
1. **First-Time Setup:**
   - Extract the complete project folder to a permanent location; do not run it from inside the ZIP.
   - Double-click **`setup.bat`** and select a language. It prepares Python 3.12 (via winget if needed), an isolated environment, dependencies, and a Desktop shortcut.
   - If setup reports an error, check your internet connection/free disk space and run `setup.bat` again to repair the environment.
2. **Start the App:**
   - Double-click **`start.bat`** or the Desktop shortcut. Missing dependencies trigger setup repair.
   - If the tunnel is unavailable, connect your phone and PC to the same Wi-Fi and use the **Same Wi-Fi** tab in the DeskTab window.
   - Scan the QR code with your phone camera, or use **Copy sign-in link**.
   - Control your PC like a tablet!

### Türkçe 🇹🇷
1. **İlk Kez Kuranlar İçin Kurulum:**
   - Projeyi ZIP'ten çıkartıp klasörün tamamını sabit bir konumda tutun; ZIP içinden doğrudan çalıştırmayın.
   - **`setup.bat`** dosyasına çift tıklayıp dili seçin. Python 3.12 (gerekirse winget ile), izole ortam ve gerekli paketler hazırlanır; masaüstü kısayolu oluşturulur.
   - Kurulum hata verirse internet/disk alanını kontrol edip aynı `setup.bat` dosyasını yeniden çalıştırın; mevcut ortamı onarır.
2. **Uygulamayı Başlatma:**
   - **`start.bat`** dosyasına (veya masaüstündeki DeskTab kısayoluna) çift tıklayın. Kısayol eksik paketleri fark edip kurulumu onarır.
   - İnternet/tünel kullanılamıyorsa bilgisayar ve telefon aynı Wi-Fi ağına bağlıyken DeskTab penceresindeki **Aynı Wi-Fi** sekmesini kullanın.
   - Telefon kameranızla QR kodu okutun veya **Giriş bağlantısını kopyala** düğmesini kullanın.
   - Bilgisayarınız artık telefonunuzda tam dokunmatik bir tablet!

---

## 🌟 Key Features / Öne Çıkan Özellikler

- **Tablet Touch (Doğrudan Dokunma):** Tap anywhere on phone screen to directly move and click PC cursor.
- **Mouse deck:** In Touch mode, "Sol tık / Left" and "Sağ tık / Right" choose what a tap does; long-press or two-finger tap always right-clicks. In Trackpad mode they are real buttons: hold one and move to drag. Drag the wheel to scroll, tap it for middle click.
- **Full HD up to 120 FPS:** GPU capture (DXGI) with GDI fallback. Quality and resolution drop automatically on a slow link and recover afterwards; still images are sent sharp. Actual FPS depends on the PC, monitor and network.
- **Full screen:** Hides every bar; the tab on the right edge brings them back.
- **Typing ("Yaz" / "Type"):** Use the phone keyboard, dictation, Turkish characters and emoji, sent at once or as you type.
- **Free internet links, no account:** A Pinggy link works within seconds (60 minutes; its address contains the PC's public IP), then the QR code switches to a Cloudflare link (`*.trycloudflare.com`) when that opens. No port forwarding. See **How it works** in the DeskTab window.
- **Bilingual (Türkçe 🇹🇷 & English 🇬🇧):** Switch between Turkish and English in one click.

---

## 📂 Project Structure / Dosya Düzeni

```text
DeskTab/
│
├── 🚀 start.bat         --> Main Launcher (auto-launches Cloudflare & web server)
├── 🛠️ setup.bat         --> Smart installer (installs requirements & creates Desktop shortcut)
├── 📜 START_HERE.txt    --> Simple step-by-step instructions for beginners
├── ⚙️ config.json       --> PIN code, default resolution (1080p), quality and port
├── 📖 README.md         --> Detailed documentation
│
├── 📁 core/             --> Core Python system modules
│   ├── input_controller.py
│   ├── screen_capturer.py
│   └── tunnel_manager.py
│
├── 📁 tools/            --> Setup checkers and standalone EXE builder
│   ├── requirements.txt
│   ├── setup_check.py
│   └── build_exe.bat
│
└── 📁 web/              --> Tablet web application (HTML, CSS, JS)
```

---

## 🛡️ Security / Güvenlik
The PIN is shown in the DeskTab window. New installations get a random 6-digit PIN, and five wrong attempts lock PIN login for a minute. Scanning a QR code logs you in, so do not share it. Change the PIN in `config.json` (next to `DeskTab.exe`); never use `1234` with the tunnel enabled.

---
*Developed with ❤️ by jeaxwdd*
