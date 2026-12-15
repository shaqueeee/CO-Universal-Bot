import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import json, time, threading, os

try:
    import pyautogui
except ImportError:
    pyautogui = None

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = ImageTk = None


class COApp:
    def __init__(self, root):
        self.root = root
        root.title("CO Universal Bot v2")
        root.geometry("1120x720")
        root.minsize(900, 600)

        self.stop_event = threading.Event()
        self.map_image = None
        self.map_photo = None
        self.map_path = None
        self.zones = []
        self.checkpoints = []
        self.pending_polygon = []
        self.mode = tk.StringVar(value="checkpoint")
        self.selected_zone = tk.StringVar()
        self.status = tk.StringVar(value="Hazır")

        header = ttk.Frame(root, padding=8)
        header.pack(fill="x")
        ttk.Label(header, text="CO Universal Bot v2", font=("Segoe UI", 16, "bold")).pack(side="left")
        ttk.Label(header, text="Alan editörü + temel tuş zamanlayıcısı").pack(side="left", padx=18)
        ttk.Label(header, textvariable=self.status).pack(side="right")

        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.bot_tab = ttk.Frame(self.tabs)
        self.map_tab = ttk.Frame(self.tabs)
        self.tabs.add(self.bot_tab, text="Bot Ayarları")
        self.tabs.add(self.map_tab, text="Hunting Areas / Checkpoints")
        self.build_bot_tab()
        self.build_map_tab()

    def build_bot_tab(self):
        f = ttk.Frame(self.bot_tab, padding=18)
        f.pack(anchor="nw", fill="x")
        ttk.Label(f, text="Tuş tekrarlayıcı", font=("Segoe UI", 13, "bold")).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        ttk.Label(f, text="Bu temel sürüm yalnızca belirlediğin tuşları aralıklarla gönderir; hedef veya eşya algılamaz.").grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 12))
        self.key_entries = {}
        self.interval_entries = {}
        rows = [
            ("Saldırı", "attack", "1", "0.8"),
            ("Skill", "skill", "", "5.0"),
            ("Toplama", "loot", "space", "2.0"),
            ("HP pot", "hp", "F1", "1.0"),
            ("MP pot", "mp", "F2", "1.5"),
        ]
        for i, (label, key, default, interval) in enumerate(rows, start=2):
            ttk.Label(f, text=label).grid(row=i, column=0, sticky="w", pady=5)
            e = ttk.Entry(f, width=15)
            e.insert(0, default)
            e.grid(row=i, column=1, padx=8, pady=5)
            self.key_entries[key] = e
            t = ttk.Entry(f, width=10)
            t.insert(0, interval)
            t.grid(row=i, column=2, padx=8, pady=5)
            self.interval_entries[key] = t
        ttk.Label(f, text="Tuş adı (örn. 1, space, F1)       Tekrar aralığı (saniye)").grid(row=7, column=1, columnspan=2, sticky="w")
        buttons = ttk.Frame(f)
        buttons.grid(row=8, column=0, columnspan=3, sticky="w", pady=18)
        ttk.Button(buttons, text="Başlat", command=self.start_keys).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Durdur", command=self.stop_keys).pack(side="left")
        ttk.Label(f, text="Not: Resmî sunucunun kurallarını kontrol et. Otomasyon ban riski taşıyabilir; garanti verilemez.",
                  foreground="#985b13", wraplength=800).grid(row=9, column=0, columnspan=3, sticky="w", pady=12)

    def start_keys(self):
        if pyautogui is None:
            messagebox.showerror("Eksik paket", "Komut İstemi'nde: py -m pip install pyautogui pillow")
            return
        cfg = []
        try:
            for key, entry in self.key_entries.items():
                k = entry.get().strip()
                if not k:
                    continue
                interval = float(self.interval_entries[key].get())
                if not 0.2 <= interval <= 3600:
                    raise ValueError
                cfg.append((k, interval))
        except ValueError:
            messagebox.showerror("Ayar hatası", "Tuş ve aralıkları kontrol et. Aralık 0.2–3600 saniye olmalı.")
            return
        if not cfg:
            messagebox.showwarning("Eksik ayar", "En az bir tuş gir.")
            return
        self.stop_event.clear()
        threading.Thread(target=self.key_loop, args=(cfg,), daemon=True).start()
        self.status.set("Tuş tekrarı çalışıyor")

    def key_loop(self, cfg):
        last = [0.0] * len(cfg)
        while not self.stop_event.is_set():
            now = time.monotonic()
            for i, (key, interval) in enumerate(cfg):
                if now - last[i] >= interval:
                    try:
                        pyautogui.press(key)
                    except Exception:
                        pass
                    last[i] = now
            self.stop_event.wait(0.03)

    def stop_keys(self):
        self.stop_event.set()
        self.status.set("Durduruldu")

    def build_map_tab(self):
        outer = ttk.Frame(self.map_tab, padding=6)
        outer.pack(fill="both", expand=True)
        left = ttk.Frame(outer, width=190)
        left.pack(side="left", fill="y", padx=(0, 8))
        center = ttk.Frame(outer)
        center.pack(side="left", fill="both", expand=True)
        right = ttk.Frame(outer, width=220)
        right.pack(side="right", fill="y", padx=(8, 0))

        ttk.Button(left, text="Harita resmi yükle", command=self.load_map).pack(fill="x", pady=3)
        ttk.Button(left, text="Alan çizimini bitir", command=self.finish_polygon).pack(fill="x", pady=3)
        ttk.Button(left, text="Son noktayı geri al", command=self.undo_point).pack(fill="x", pady=3)
        ttk.Button(left, text="Seçili alanı sil", command=self.delete_zone).pack(fill="x", pady=3)
        ttk.Button(left, text="Seçili checkpoint'i sil", command=self.delete_checkpoint).pack(fill="x", pady=3)
        ttk.Separator(left).pack(fill="x", pady=8)
        ttk.Label(left, text="Ekleme modu").pack(anchor="w")
        ttk.Radiobutton(left, text="Checkpoint noktası", variable=self.mode, value="checkpoint").pack(anchor="w")
        ttk.Radiobutton(left, text="Alan köşeleri", variable=self.mode, value="polygon").pack(anchor="w")
        ttk.Label(left, text="Alan çizmek için haritaya en az 3 kez tıkla; sonra 'Alan çizimini bitir'.",
                  wraplength=175).pack(anchor="w", pady=10)
        ttk.Label(left, text="Checkpoint için haritaya tıkla; nokta seçili alana bağlanır.",
                  wraplength=175).pack(anchor="w", pady=4)

        self.canvas = tk.Canvas(center, bg="#252525", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.map_click)
        self.canvas.bind("<Configure>", lambda e: self.redraw())

        ttk.Label(right, text="HUNTING AREAS", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.zone_list = tk.Listbox(right, height=9, exportselection=False)
        self.zone_list.pack(fill="x", pady=4)
        self.zone_list.bind("<<ListboxSelect>>", self.zone_selected)
        ttk.Button(right, text="Yeni alan adı", command=self.rename_new_zone).pack(fill="x", pady=3)
        ttk.Label(right, text="Checkpoint'ler", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(12, 0))
        self.cp_list = tk.Listbox(right, height=10, exportselection=False)
        self.cp_list.pack(fill="both", expand=True, pady=4)
        self.cp_list.bind("<<ListboxSelect>>", self.cp_selected)
        ttk.Button(right, text="Projeyi kaydet", command=self.save_project).pack(fill="x", pady=3)
        ttk.Button(right, text="Proje aç", command=self.open_project).pack(fill="x", pady=3)

    def load_map(self):
        if Image is None:
            messagebox.showerror("Eksik paket", "Harita resmi için Pillow gerekli. Kur: py -m pip install pillow")
            return
        path = filedialog.askopenfilename(filetypes=[("Resimler", "*.png *.jpg *.jpeg *.bmp"), ("Tüm dosyalar", "*.*")])
        if not path:
            return
        try:
            self.map_image = Image.open(path).convert("RGB")
            self.map_path = path
            self.redraw()
        except Exception as ex:
            messagebox.showerror("Harita açılamadı", str(ex))

    def canvas_transform(self):
        if self.map_image is None:
            return 1.0, 0, 0
        cw, ch = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        iw, ih = self.map_image.size
        scale = min(cw / iw, ch / ih)
        ox = (cw - iw * scale) / 2
        oy = (ch - ih * scale) / 2
        return scale, ox, oy

    def to_image_coords(self, x, y):
        scale, ox, oy = self.canvas_transform()
        return ((x - ox) / scale, (y - oy) / scale)

    def to_canvas_coords(self, x, y):
        scale, ox, oy = self.canvas_transform()
        return (x * scale + ox, y * scale + oy)

    def redraw(self):
        if not hasattr(self, "canvas"):
            return
        self.canvas.delete("all")
        if self.map_image is None:
            self.canvas.create_text(260, 180, text="Harita resmi yükle\n(PNG / JPG)", fill="white", font=("Segoe UI", 16), justify="center")
            return
        scale, ox, oy = self.canvas_transform()
        size = (max(1, int(self.map_image.width * scale)), max(1, int(self.map_image.height * scale)))
        self.map_photo = ImageTk.PhotoImage(self.map_image.resize(size, Image.Resampling.LANCZOS))
        self.canvas.create_image(ox, oy, image=self.map_photo, anchor="nw")
        for idx, zone in enumerate(self.zones):
            pts = [self.to_canvas_coords(x, y) for x, y in zone["polygon"]]
            if len(pts) >= 3:
                flat = [v for p in pts for v in p]
                color = zone.get("color", "#36b9d6")
                self.canvas.create_polygon(*flat, fill=color, stipple="gray25", outline=color, width=2)
                cx = sum(p[0] for p in pts) / len(pts)
                cy = sum(p[1] for p in pts) / len(pts)
                self.canvas.create_text(cx, cy, text=zone["name"], fill="white")
        if self.pending_polygon:
            pts = [self.to_canvas_coords(x, y) for x, y in self.pending_polygon]
            for p in pts:
                self.canvas.create_oval(p[0]-4, p[1]-4, p[0]+4, p[1]+4, fill="#ffcc33", outline="black")
            if len(pts) > 1:
                self.canvas.create_line(*[v for p in pts for v in p], fill="#ffcc33", width=2)
        for i, cp in enumerate(self.checkpoints):
            x, y = self.to_canvas_coords(cp["x"], cp["y"])
            self.canvas.create_oval(x-6, y-6, x+6, y+6, fill="#ff4fd8", outline="white", width=1)
            self.canvas.create_text(x+9, y-10, text=cp["name"], fill="white", anchor="w")

    def map_click(self, event):
        if self.map_image is None:
            messagebox.showinfo("Harita gerekli", "Önce bir harita resmi yükle.")
            return
        x, y = self.to_image_coords(event.x, event.y)
        if not (0 <= x <= self.map_image.width and 0 <= y <= self.map_image.height):
            return
        if self.mode.get() == "polygon":
            self.pending_polygon.append((x, y))
        else:
            name = f"CP {len(self.checkpoints)+1}"
            cp = {"name": name, "x": round(x, 2), "y": round(y, 2), "zone": self.current_zone_index()}
            self.checkpoints.append(cp)
            self.refresh_lists()
        self.redraw()

    def current_zone_index(self):
        sel = self.zone_list.curselection()
        return int(sel[0]) if sel else None

    def finish_polygon(self):
        if len(self.pending_polygon) < 3:
            messagebox.showwarning("Alan çizimi", "Bir alan için en az 3 köşe noktası gerekli.")
            return
        name = simpledialog.askstring("Alan adı", "Yeni alanın adı:", initialvalue=f"Area {len(self.zones)+1}")
        if not name:
            return
        colors = ["#39b8d5", "#d84bd8", "#8acb57", "#e6a23c", "#7c83fd"]
        self.zones.append({"name": name, "polygon": self.pending_polygon[:], "color": colors[len(self.zones) % len(colors)]})
        self.pending_polygon.clear()
        self.refresh_lists()
        self.zone_list.selection_clear(0, tk.END)
        self.zone_list.selection_set(len(self.zones)-1)
        self.redraw()

    def undo_point(self):
        if self.pending_polygon:
            self.pending_polygon.pop()
            self.redraw()

    def rename_new_zone(self):
        if not self.zones:
            messagebox.showinfo("Alan yok", "Önce haritada alan çiz.")
            return
        idx = self.current_zone_index()
        if idx is None:
            messagebox.showinfo("Alan seç", "Önce listeden bir alan seç.")
            return
        name = simpledialog.askstring("Alan adı", "Yeni ad:", initialvalue=self.zones[idx]["name"])
        if name:
            self.zones[idx]["name"] = name
            self.refresh_lists()
            self.zone_list.selection_set(idx)
            self.redraw()

    def zone_selected(self, _=None):
        self.refresh_lists(keep_zone=True)

    def cp_selected(self, _=None):
        pass

    def delete_zone(self):
        idx = self.current_zone_index()
        if idx is None:
            return
        del self.zones[idx]
        for cp in self.checkpoints:
            if cp["zone"] == idx:
                cp["zone"] = None
            elif cp["zone"] is not None and cp["zone"] > idx:
                cp["zone"] -= 1
        self.refresh_lists()
        self.redraw()

    def delete_checkpoint(self):
        sel = self.cp_list.curselection()
        if not sel:
            return
        del self.checkpoints[sel[0]]
        self.refresh_lists()
        self.redraw()

    def refresh_lists(self, keep_zone=False):
        selected = self.current_zone_index() if keep_zone else None
        self.zone_list.delete(0, tk.END)
        for z in self.zones:
            self.zone_list.insert(tk.END, z["name"])
        if selected is not None and selected < len(self.zones):
            self.zone_list.selection_set(selected)
        self.cp_list.delete(0, tk.END)
        for cp in self.checkpoints:
            zname = self.zones[cp["zone"]]["name"] if cp["zone"] is not None and cp["zone"] < len(self.zones) else "Atanmamış"
            self.cp_list.insert(tk.END, f'{cp["name"]} — {zname} ({int(cp["x"])},{int(cp["y"])})')

    def save_project(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("CO alan projesi", "*.json")])
        if not path:
            return
        data = {"map_path": self.map_path, "zones": self.zones, "checkpoints": self.checkpoints}
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Kaydedildi", "Alanlar ve checkpoint'ler kaydedildi.")
        except Exception as ex:
            messagebox.showerror("Kaydetme hatası", str(ex))

    def open_project(self):
        path = filedialog.askopenfilename(filetypes=[("CO alan projesi", "*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.zones = data.get("zones", [])
            self.checkpoints = data.get("checkpoints", [])
            mp = data.get("map_path")
            if mp and os.path.exists(mp) and Image is not None:
                self.map_image = Image.open(mp).convert("RGB")
                self.map_path = mp
            self.pending_polygon.clear()
            self.refresh_lists()
            self.redraw()
        except Exception as ex:
            messagebox.showerror("Proje açılamadı", str(ex))


if __name__ == "__main__":
    root = tk.Tk()
    app = COApp(root)
    root.mainloop()
