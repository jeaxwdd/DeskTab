"""
DeskTab - Setup Validator & Environment Checker
Tests all required modules, screen capture, Windows DPI awareness,
and Cloudflare tunnel binary availability.
"""

import sys
import os
import shutil
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_DIR = os.path.dirname(BASE_DIR)

# Ensure UTF-8 output
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def run_checks(lang="tr"):
    is_tr = (lang == "tr")

    def msg(tr_text, en_text):
        return tr_text if is_tr else en_text

    print(f"\n[*] {msg('Bileşenler kontrol ediliyor...', 'Verifying components...')}")

    # 1. Check Python version
    major, minor = sys.version_info[:2]
    if major < 3 or (major == 3 and minor < 10):
        print(f"[-] {msg('HATA: Python 3.10 veya üzeri gereklidir!', 'ERROR: Python 3.10 or higher is required!')}")
        return False
    print(f"[+] Python {sys.version.split()[0]} [OK]")

    # 2. Check Windows OS
    if sys.platform != "win32":
        print(f"[-] {msg('UYARI: DeskTab Windows için optimize edilmiştir.', 'WARNING: DeskTab is optimized for Windows.')}")
    else:
        print(f"[+] Windows OS [OK]")

    # 3. Check imports
    modules = [
        ("tkinter", "tkinter (Uygulama penceresi / App window)"),
        ("aiohttp", "aiohttp (Web sunucusu / Web server)"),
        ("websockets", "websockets (Canlı akış / Live stream)"),
        ("mss", "mss (Ekran yakalayıcı / Screen capture)"),
        ("PIL", "Pillow (Görüntü işleme / Image processing)"),
        ("qrcode", "qrcode (QR kod üreteci / QR code generator)"),
        ("numpy", "numpy (Matematik / Math engine)"),
        ("cv2", "opencv (Hizli ekran kodlama / Fast frame encoding)"),
    ]

    all_ok = True
    for mod, desc in modules:
        try:
            __import__(mod)
            print(f"[+] {desc} [OK]")
        except Exception as e:
            print(f"[-] {desc} [EKSİK / MISSING]: {e}")
            all_ok = False



    # 4. Check screen capture test
    try:
        import mss
        with mss.MSS() as sct:
            mon_count = len(sct.monitors) - 1
            if mon_count < 1:
                raise RuntimeError("No active display was detected")
            frame = sct.grab(sct.monitors[1])
            if frame.width < 1 or frame.height < 1:
                raise RuntimeError("Captured display frame is empty")
        print(f"[+] {msg(f'Ekran algılandı ve yakalama testi geçti: {mon_count} monitör', f'Screen detected and capture test passed: {mon_count} monitor(s)')} [OK]")
    except Exception as e:
        print(f"[-] {msg('Ekran yakalama hatası:', 'Screen capture error:')} {e}")
        all_ok = False

    # 5. Check Cloudflare binary
    bin_cf = os.path.join(BASE_DIR, "bin", "cloudflared.exe")
    alt_bin_cf = os.path.join(ROOT_DIR, "bin", "cloudflared.exe")
    has_cf = os.path.isfile(bin_cf) or os.path.isfile(alt_bin_cf) or (shutil.which("cloudflared") is not None)
    if has_cf:
        print(f"[+] Cloudflared Tünel Motoru / Tunnel Engine [OK]")
    else:
        print(f"[!] Cloudflared {msg('bulunamadı; yerel ağ erişimi çalışır, tünel için kurulum yeniden denenebilir.', 'not found; local access works, rerun setup to retry tunnel installation.')}")

    if all_ok:
        print(f"\n[✓] {msg('Tüm zorunlu sistem kontrolleri BAŞARILI!', 'All required system checks PASSED!')}")
        return True
    print(f"\n[!] {msg('Gerekli bileşenler eksik veya başlatılamadı. Kurulumu yeniden çalıştırın.', 'Required components are missing or failed to initialize. Rerun setup.')}")
    return False


if __name__ == "__main__":
    lang = sys.argv[1] if len(sys.argv) > 1 else "tr"
    success = run_checks(lang)
    sys.exit(0 if success else 1)
