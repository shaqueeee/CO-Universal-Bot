# CO Universal Bot - basic, configurable key repeater
# This starter tool sends ordinary keyboard inputs while its window is active.
# It does not read game memory, inject code, bypass anti-cheat, or guarantee compliance
# with the game's rules. Check the official game's rules before using automation.

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time

try:
    import pyautogui
except ImportError:
    pyautogui = None

class BotApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CO Universal Bot - Başlangıç Sürümü")
        self.root.geometry("430x520")
        self.root.resizable(False, False)
        self.running = False
        self.worker = None
        self.stop_event = threading.Event()

        title = ttk.Label(root, text="CO Universal Bot", font=("Segoe UI", 17, "bold"))
        title.pack(pady=(14, 4))
        ttk.Label(root, text="Genel tuş tekrarlayıcı • Türkçe arayüz").pack(pady=(0, 12))

        info = ("Bu sürüm yalnızca ayarladığın tuşları belirli aralıklarla gönderir. "
                "Yaratık/eşya tanıma yapmaz. Oyun kurallarını kontrol et; ban garantisi yoktur.")
        ttk.Label(root, text=info, wraplength=385, foreground="#8a4b08").pack(padx=16, pady=6)

        frame = ttk.LabelFrame(root, text="Tuş ve aralık ayarları (saniye)")
        frame.pack(fill="x", padx=16, pady=10)

        self.entries = {}
        rows = [
            ("Saldırı tuşu", "1", "attack"),
            ("Skill tuşu (boş bırakılabilir)", "", "skill"),
            ("Eşya toplama tuşu", "space", "loot"),
            ("HP pot tuşu", "F1", "hp"),
            ("MP pot tuşu", "F2", "mp"),
        ]
        for label, default, key in rows:
            row = ttk.Frame(frame)
            row.pack(fill="x", padx=10, pady=5)
            ttk.Label(row, text=label, width=27).pack(side="left")
            ent = ttk.Entry(row, width=12)
            ent.insert(0, default)
            ent.pack(side="right")
            self.entries[key] = ent

        interval_frame = ttk.LabelFrame(root, text="Tekrar aralıkları")
        interval_frame.pack(fill="x", padx=16, pady=8)
        self.intervals = {}
        for label, default, key in [
            ("Saldırı", "0.8", "attack"),
            ("Skill", "5.0", "skill"),
            ("Toplama", "2.0", "loot"),
            ("HP pot", "1.0", "hp"),
            ("MP pot", "1.5", "mp"),
        ]:
            row = ttk.Frame(interval_frame)
            row.pack(fill="x", padx=10, pady=3)
            ttk.Label(row, text=label, width=27).pack(side="left")
            ent = ttk.Entry(row, width=12)
            ent.insert(0, default)
            ent.pack(side="right")
            self.intervals[key] = ent

        self.status = tk.StringVar(value="Durum: Hazır")
        ttk.Label(root, textvariable=self.status, font=("Segoe UI", 10, "bold")).pack(pady=10)

        buttons = ttk.Frame(root)
        buttons.pack(pady=4)
        self.start_btn = ttk.Button(buttons, text="Başlat", command=self.start)
        self.start_btn.pack(side="left", padx=8)
        self.stop_btn = ttk.Button(buttons, text="Durdur", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=8)

        ttk.Label(root, text="Durdurma: Uygulamadaki Durdur düğmesine bas.").pack(pady=6)
        ttk.Label(root, text="Not: Önce oyunda tuş atamalarını kontrol et.", foreground="gray").pack()

        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def read_config(self):
        cfg = {}
        for key, ent in self.entries.items():
            value = ent.get().strip()
            if key == "skill" and not value:
                continue
            if not value:
                raise ValueError("Tuş alanları boş bırakılamaz (skill hariç).")
            cfg[key] = value
        for key, ent in self.intervals.items():
            if key not in cfg:
                continue
            try:
                val = float(ent.get())
            except ValueError:
                raise ValueError("Aralıklar sayı olmalı.")
            if val < 0.2 or val > 3600:
                raise ValueError("Aralıklar 0.2 ile 3600 saniye arasında olmalı.")
            cfg[key + "_interval"] = val
        return cfg

    def start(self):
        if pyautogui is None:
            messagebox.showerror("Eksik paket", "Önce Komut İstemi'nde: pip install pyautogui")
            return
        try:
            cfg = self.read_config()
        except ValueError as e:
            messagebox.showerror("Ayar hatası", str(e))
            return
        self.stop_event.clear()
        self.running = True
        self.worker = threading.Thread(target=self.run_loop, args=(cfg,), daemon=True)
        self.worker.start()
        self.status.set("Durum: Çalışıyor")
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")

    def run_loop(self, cfg):
        keys = list(cfg.keys())
        last = {k: 0.0 for k in keys}
        while not self.stop_event.is_set():
            now = time.monotonic()
            for key in keys:
                if key.endswith("_interval"):
                    continue
                interval = cfg[key + "_interval"]
                if now - last[key] >= interval:
                    try:
                        pyautogui.press(cfg[key])
                    except Exception:
                        pass
                    last[key] = now
            self.stop_event.wait(0.03)
        self.root.after(0, self.on_stopped)

    def stop(self):
        self.stop_event.set()

    def on_stopped(self):
        self.running = False
        self.status.set("Durum: Durduruldu")
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")

    def close(self):
        self.stop_event.set()
        self.root.after(100, self.root.destroy)

if __name__ == "__main__":
    root = tk.Tk()
    app = BotApp(root)
    root.mainloop()
