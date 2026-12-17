"""DeskTab window: QR code on the left, everything needed to connect on the right."""

import ctypes
import os
import tkinter as tk
from tkinter import messagebox

import qrcode

CHROME, RAISED, PRESSED, LINE = "#222b38", "#323e50", "#46566e", "#435168"
TEXT, MUTED, ACCENT, ON_ACCENT = "#f1f5fa", "#b0bccd", "#5cc4f5", "#08202e"
GOOD, WARN, PAPER, INK, INK_SOFT = "#5fd39a", "#f2bd5a", "#ffffff", "#18202b", "#4d5b70"

TEXTS = {
    "en": {
        "other_lang": "Türkçe",
        "ready": "Ready for your phone",
        "one": "1 device connected",
        "many": "{} devices connected",
        "wifi": "Same Wi-Fi",
        "net": "From anywhere",
        "wifi_help": "Use this when your phone is on the same Wi-Fi as this PC. It is the fastest way to connect.",
        "net_help": "Use this on mobile data or another network. Anyone with the link can control this PC, so keep it private.",
        "scan": "Scan with your phone camera",
        "address": "Address",
        "no_address": "Not available yet",
        "copy": "Copy sign-in link",
        "copied": "Link copied",
        "pin": "PIN",
        "pin_help": "Only needed if you type the address by hand.",
        "pin_weak": "1234 is easy to guess. Change it in config.json.",
        "keep": "Keep this window open while you use your phone.",
        "turn_off": "Turn off internet access",
        "turn_on": "Turn on internet access",
        "retry": "Try again",
        "off_t": "Internet access is off",
        "off_b": "Only devices on your Wi-Fi can connect.",
        "downloading_t": "Downloading Cloudflare Tunnel",
        "downloading_b": "{}% done. This happens only once.",
        "starting_t": "Connecting to Cloudflare",
        "starting_b": "This takes a few seconds.",
        "scan_pinggy": "Scan, then tap “Enter site” on your phone",
        "opening": "Not open yet. Wait until this notice goes away; it can take several minutes. The address may change.",
        "via_pinggy": "Temporary link by Pinggy. It closes after 60 minutes, and the address shows this PC's IP. The QR code changes if Cloudflare opens a longer-lasting link.",
        "via_cloudflare": "Link by Cloudflare. It works until you close DeskTab or turn off internet access.",
        "how": "How it works",
        "how_text": """SAME WI-FI
Your phone connects directly to this PC. Nothing goes through the internet. This is the fastest way.

FROM ANYWHERE
DeskTab creates an internet link. You do not need an account or another app.

• Pinggy is ready within seconds. Tap “Enter site” on its first page. The link closes after 60 minutes; then scan the new QR code. Its address contains this PC's public IP.

• Cloudflare can take from one minute to more than ten to open a link. DeskTab then shows it instead of Pinggy. A phone that is already connected stays connected. The link works until you close DeskTab.

PRIVACY
Your screen and everything you type pass through Pinggy or Cloudflare. These links are not end-to-end encrypted. To use only Cloudflare, set "enable_pinggy" to false in config.json and restart DeskTab.

SAFETY
Anyone with the QR code or the sign-in link can control this PC. Do not share them. Five wrong PINs lock PIN sign-in for one minute. Turn off internet access when you do not need it. Closing DeskTab disconnects everyone.""",
        "download_t": "Cloudflare Tunnel could not be downloaded",
        "download_b": "Check your internet connection, then try again.",
        "cloudflare_t": "Cloudflare did not give us a link",
        "cloudflare_b": "Try again in a minute. Same Wi-Fi still works.",
        "fatal": "DeskTab could not start:\n\n{}",
    },
    "tr": {
        "other_lang": "English",
        "ready": "Telefonun bağlanabilir",
        "one": "1 cihaz bağlı",
        "many": "{} cihaz bağlı",
        "wifi": "Aynı Wi-Fi",
        "net": "Her yerden",
        "wifi_help": "Telefonun bu bilgisayarla aynı Wi-Fi ağındaysa bunu kullan. En hızlı bağlantı budur.",
        "net_help": "Mobil veride veya başka bir ağdaysan bunu kullan. Bağlantıya sahip olan herkes bu bilgisayarı yönetebilir, kimseyle paylaşma.",
        "scan": "Telefonunun kamerasıyla okut",
        "address": "Adres",
        "no_address": "Henüz hazır değil",
        "copy": "Giriş bağlantısını kopyala",
        "copied": "Bağlantı kopyalandı",
        "pin": "PIN",
        "pin_help": "Yalnızca adresi elle yazarsan gerekir.",
        "pin_weak": "1234 kolay tahmin edilir. config.json içinden değiştir.",
        "keep": "Telefonunu kullanırken bu pencereyi açık tut.",
        "turn_off": "İnternet erişimini kapat",
        "turn_on": "İnternet erişimini aç",
        "retry": "Tekrar dene",
        "off_t": "İnternet erişimi kapalı",
        "off_b": "Yalnızca Wi-Fi ağındaki cihazlar bağlanabilir.",
        "downloading_t": "Cloudflare Tunnel indiriliyor",
        "downloading_b": "%{} tamamlandı. Bu yalnızca bir kez yapılır.",
        "starting_t": "Cloudflare'a bağlanılıyor",
        "starting_b": "Birkaç saniye sürer.",
        "scan_pinggy": "Okut, sonra telefonda “Enter site”a dokun",
        "opening": "Henüz açılmadı. Bu yazı kaybolana kadar bekle, birkaç dakika sürebilir. Adres değişebilir.",
        "via_pinggy": "Geçici Pinggy bağlantısı. 60 dakikada kapanır ve adreste bu bilgisayarın IP'si görünür. Cloudflare daha uzun süreli bağlantıyı açarsa QR kod değişir.",
        "via_cloudflare": "Cloudflare bağlantısı. DeskTab'ı veya internet erişimini kapatana kadar çalışır.",
        "how": "Nasıl çalışır?",
        "how_text": """AYNI WI-FI
Telefonun bu bilgisayara doğrudan bağlanır. Hiçbir şey internetten geçmez. En hızlı yol budur.

HER YERDEN
DeskTab bir internet bağlantısı oluşturur. Hesap açman veya başka uygulama kurman gerekmez.

• Pinggy saniyeler içinde hazır olur. İlk sayfada “Enter site”a dokun. Bağlantı 60 dakikada kapanır; o zaman yeni QR kodu okut. Adresinde bu bilgisayarın genel IP'si bulunur.

• Cloudflare'ın bağlantıyı açması bir dakikadan on dakikadan fazlasına kadar sürebilir. Açılınca DeskTab, Pinggy yerine onu gösterir. Bağlı olan telefonun bağlantısı kesilmez. Bağlantı, DeskTab'ı kapatana kadar çalışır.

GİZLİLİK
Ekranın ve yazdığın her şey Pinggy veya Cloudflare üzerinden geçer. Bu bağlantılar uçtan uca şifreli değildir. Yalnızca Cloudflare kullanmak için config.json içinde "enable_pinggy" değerini false yapıp DeskTab'ı yeniden başlat.

GÜVENLİK
QR koda veya giriş bağlantısına sahip olan herkes bu bilgisayarı yönetebilir. Kimseyle paylaşma. Beş yanlış PIN, PIN girişini bir dakika kilitler. Gerekmediğinde internet erişimini kapat. DeskTab'ı kapatınca herkesin bağlantısı kesilir.""",
        "download_t": "Cloudflare Tunnel indirilemedi",
        "download_b": "İnternet bağlantını kontrol edip tekrar dene.",
        "cloudflare_t": "Cloudflare bağlantı vermedi",
        "cloudflare_b": "Bir dakika sonra tekrar dene. Aynı Wi-Fi çalışmaya devam ediyor.",
        "fatal": "DeskTab başlatılamadı:\n\n{}",
    },
}


class Window:
    def __init__(self, server, icon):
        self.server = server
        self.tab = "wifi"
        self.copied = False
        self.drawn = None
        self.root = root = tk.Tk(className="DeskTab")
        root.withdraw()
        root.title("DeskTab")
        root.configure(bg=CHROME)
        root.resizable(False, False)
        if os.path.isfile(icon):
            root.iconbitmap(icon)
        self.scale = root.winfo_fpixels("1i") / 96
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.build()
        self.refresh()
        root.update_idletasks()
        w, h = root.winfo_reqwidth(), root.winfo_reqheight()
        root.geometry(f"+{(root.winfo_screenwidth() - w) // 2}+{max(0, (root.winfo_screenheight() - h) // 3)}")
        # Dark title bar (attribute 20; 19 on older Windows 10). Ignored where unsupported.
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        for attribute in (19, 20):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(ctypes.c_int(1)), 4)
        root.deiconify()

    def px(self, n):
        return round(n * self.scale)

    def label(self, parent, size, color=TEXT, bold=False, wrap=0, **kw):
        font = ("Segoe UI Semibold" if bold else "Segoe UI", size)
        return tk.Label(parent, bg=parent["bg"], fg=color, font=font, anchor="w", justify="left",
                        wraplength=self.px(wrap), bd=0, padx=0, pady=0, **kw)

    def button(self, parent, command, size=10):
        b = tk.Button(parent, command=command, relief="flat", bd=0, cursor="hand2", font=("Segoe UI Semibold", size),
                      padx=self.px(14), pady=self.px(7), highlightthickness=0, takefocus=True)
        b.bind("<Return>", lambda e: b.invoke())
        self.paint(b, RAISED, TEXT, PRESSED)
        return b

    @staticmethod
    def paint(b, bg, fg, hover):
        b.configure(bg=bg, fg=fg, activebackground=hover, activeforeground=fg, disabledforeground=MUTED)
        for event, color in (("<Enter>", hover), ("<Leave>", bg), ("<FocusIn>", hover), ("<FocusOut>", bg)):
            b.bind(event, lambda e, c=color: b.configure(bg=c))

    def build(self):
        px = self.px
        left = tk.Frame(self.root, bg=PAPER, width=px(380), height=px(500))
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        self.qr = tk.Canvas(left, bg=PAPER, width=px(330), height=px(330), highlightthickness=0)
        self.scan = self.label(left, 12, INK, bold=True, wrap=330)
        self.notice = tk.Frame(left, bg=PAPER)
        self.notice_title = self.label(self.notice, 16, INK, bold=True, wrap=310)
        self.notice_body = self.label(self.notice, 11, INK_SOFT, wrap=310)
        self.notice_title.pack(anchor="w")
        self.notice_body.pack(anchor="w", pady=(px(8), px(18)))
        self.action = self.button(self.notice, self.restart_tunnel, 11)
        self.paint(self.action, INK, TEXT, PRESSED)

        right = tk.Frame(self.root, bg=CHROME, width=px(440), height=px(500))
        right.pack(side="left", fill="both")
        right.pack_propagate(False)
        body = tk.Frame(right, bg=CHROME)
        body.pack(fill="both", expand=True, padx=px(28), pady=(px(22), px(20)))

        top = tk.Frame(body, bg=CHROME)
        top.pack(fill="x")
        self.dot = tk.Canvas(top, bg=CHROME, width=px(12), height=px(12), highlightthickness=0)
        self.dot.pack(side="left", padx=(0, px(9)))
        self.status = self.label(top, 13, bold=True)
        self.status.pack(side="left")
        self.lang = self.button(top, self.switch_language, 9)
        self.paint(self.lang, CHROME, MUTED, RAISED)
        self.lang.pack(side="right")
        self.how = self.button(top, self.show_how, 9)
        self.paint(self.how, CHROME, ACCENT, RAISED)
        self.how.pack(side="right")

        tabs = tk.Frame(body, bg=RAISED)
        tabs.pack(fill="x", pady=(px(18), px(12)))
        self.tabs = {}
        for i, name in enumerate(("wifi", "net")):
            self.tabs[name] = self.button(tabs, lambda n=name: self.select(n), 11)
            self.tabs[name].grid(row=0, column=i, sticky="ew")
            tabs.columnconfigure(i, weight=1, uniform="tab")

        self.help = self.label(body, 10, MUTED, wrap=384, height=3)
        self.help.configure(anchor="nw")
        self.help.pack(fill="x")

        self.address_label = self.label(body, 10, MUTED)
        self.address_label.pack(fill="x", pady=(px(10), 0))
        self.address = self.label(body, 12, wrap=384, height=2)
        self.address.configure(anchor="nw")
        self.address.pack(fill="x", pady=(px(2), px(4)))
        row = tk.Frame(body, bg=CHROME)
        row.pack(fill="x")
        self.copy = self.button(row, self.copy_link)
        self.copy.pack(side="left")
        self.toggle = self.button(row, self.turn_off_tunnel)

        self.pin_label = self.label(body, 10, MUTED)
        self.pin_label.pack(fill="x", pady=(px(18), 0))
        self.pin = self.label(body, 24, bold=True)
        self.pin.pack(fill="x")
        self.pin_help = self.label(body, 10, MUTED, wrap=384)
        self.pin_help.pack(fill="x")
        self.via = self.label(body, 10, wrap=384)
        self.via.pack(fill="x", pady=(px(14), 0))
        self.keep = self.label(body, 10, MUTED, wrap=384)
        self.keep.pack(side="bottom", fill="x")

    # ---------- actions ----------
    def select(self, tab):
        self.tab, self.copied = tab, False
        self.draw()

    def switch_language(self):
        config = self.server.config
        config["language"] = "en" if config.get("language") == "tr" else "tr"
        self.server.save_config()
        self.draw()

    def show_how(self):
        messagebox.showinfo("DeskTab", TEXTS[self.language()]["how_text"], parent=self.root)

    def restart_tunnel(self):
        self.server.set_internet_access(True)
        self.draw()

    def turn_off_tunnel(self):
        self.server.set_internet_access(False)
        self.draw()

    def copy_link(self):
        if url := self.link()[0]:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.server.sign_in_link(url))
            self.copied = True
            self.draw()
            self.root.after(2000, self.reset_copied)

    def reset_copied(self):
        self.copied = False
        self.draw()

    def close(self):
        self.root.destroy()

    # ---------- drawing ----------
    def language(self):
        return "tr" if self.server.config.get("language") == "tr" else "en"

    def link(self):
        return (self.server.local_url, "wifi") if self.tab == "wifi" else self.server.tunnel.link()

    def refresh(self):
        if self.server.fatal:
            messagebox.showerror("DeskTab", TEXTS[self.language()]["fatal"].format(self.server.fatal))
            self.root.destroy()
            return
        self.draw()
        self.root.after(400, self.refresh)

    def draw(self):
        tunnel, config = self.server.tunnel, self.server.config
        lang = self.language()
        url, kind = self.link()
        state, count = tunnel.state, self.server.connected_count()
        snapshot = (lang, self.tab, url, kind, state, tunnel.error, tunnel.progress, count, self.copied)
        if snapshot == self.drawn:
            return
        self.drawn = snapshot
        t, px = TEXTS[lang], self.px

        self.dot.delete("all")
        self.dot.create_oval(1, 1, px(11), px(11), fill=GOOD if count else ACCENT, outline="")
        self.status["text"] = t["ready"] if not count else t["one"] if count == 1 else t["many"].format(count)
        self.lang["text"] = t["other_lang"]
        self.how["text"] = t["how"]
        for name, b in self.tabs.items():
            b["text"] = t[name]
            self.paint(b, *((ACCENT, ON_ACCENT, ACCENT) if name == self.tab else (RAISED, TEXT, PRESSED)))
        self.help["text"] = t[self.tab + "_help"]
        self.address_label["text"] = t["address"]
        self.address.configure(text=(url or t["no_address"]).removeprefix("https://"), fg=TEXT if url else MUTED)
        self.copy.configure(text=t["copied" if self.copied else "copy"], state="normal" if url else "disabled")
        self.toggle["text"] = t["turn_off"]
        if self.tab == "net" and state != "off":  # when off, the left side offers it
            self.toggle.pack(side="left", padx=(px(8), 0))
        else:
            self.toggle.pack_forget()
        weak = str(config["pin"]) == "1234"
        self.pin_label["text"] = t["pin"]
        self.pin["text"] = str(config["pin"])
        self.pin_help.configure(text=t["pin_weak" if weak else "pin_help"], fg=WARN if weak else MUTED)
        self.via["text"] = t.get("via_" + kind, "") if url else ""
        self.keep["text"] = t["keep"]

        for widget in (self.qr, self.scan, self.notice, self.action):
            widget.place_forget() if widget is not self.action else widget.pack_forget()
        if url:
            self.draw_qr(self.server.sign_in_link(url))
            opening = kind == "opening"
            self.scan.configure(text=t[{"opening": "opening", "pinggy": "scan_pinggy"}.get(kind, "scan")], justify="center",
                                font=("Segoe UI", 10) if opening else ("Segoe UI Semibold", 12))
            self.qr.place(relx=0.5, rely=0.46, anchor="center")
            self.scan.place(relx=0.5, rely=0.88, anchor="center")
        else:
            key = tunnel.error if state == "error" else state
            if key in ("publishing", "ready"):  # got its address after `url` was read; redrawn next refresh
                key = "starting"
            self.notice_title["text"] = t[key + "_t"]
            self.notice_body["text"] = t[key + "_b"].format(tunnel.progress)
            action = {"error": "retry", "off": "turn_on"}.get(state)
            if action:
                self.action["text"] = t[action]
                self.action.pack(anchor="w")
            self.notice.place(relx=0.5, rely=0.5, anchor="center", width=px(310))

    def draw_qr(self, link):
        code = qrcode.QRCode(border=0)
        code.add_data(link)
        code.make(fit=True)
        rows = code.get_matrix()
        size = self.px(330)
        cell = size // len(rows)
        offset = (size - cell * len(rows)) // 2
        self.qr.delete("all")
        for y, row in enumerate(rows):
            for x, dark in enumerate(row):
                if dark:
                    left, top = offset + x * cell, offset + y * cell
                    self.qr.create_rectangle(left, top, left + cell, top + cell, fill=INK, outline="")
