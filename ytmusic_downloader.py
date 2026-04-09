import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import subprocess
import sys
import multiprocessing
import shutil

multiprocessing.freeze_support()

# ── Binários bundados ─────────────────────────────────────────
def get_base_dir():
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))

def get_asset(filename):
    return os.path.join(get_base_dir(), filename)

def get_ffmpeg_path():
    # Mac: busca ffmpeg bundado, depois imageio, depois PATH
    bundled = os.path.join(get_base_dir(), "ffmpeg_bin", "ffmpeg")
    if os.path.exists(bundled):
        return bundled
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    return shutil.which("ffmpeg") or "ffmpeg"

def get_python():
    if getattr(sys, "frozen", False):
        for c in ("python3", "python"):
            found = shutil.which(c)
            if found:
                return found
        return "python3"
    return sys.executable

def open_folder(path):
    """Abre pasta no Finder (Mac)."""
    os.makedirs(path, exist_ok=True)
    subprocess.Popen(["open", path])

# ── Tema ──────────────────────────────────────────────────────
BG      = "#f0f8ff"
PANEL   = "#ffffff"
HEADER  = "#1a73e8"
ACCENT  = "#2563eb"
ACCENT2 = "#eff6ff"
ACCENT3 = "#1d4ed8"
TEXT    = "#0f172a"
SUBTEXT = "#64748b"
BORDER  = "#e2e8f0"
GREEN   = "#16a34a"
RED     = "#dc2626"

SIDE_BG  = "#0f172a"
SIDE_SEL = "#1e3a5f"
SIDE_TXT = "#94a3b8"
SIDE_TXT2= "#cbd5e1"

HDR_BG   = "#dbeafe"
HDR_TXT  = "#1e3a5f"
CARD_BG  = "#ffffff"
RIGHT_BG = "#f8fafc"

PLATFORMS = {
    "youtube.com":       ("YouTube",       "#ff0000"),
    "youtu.be":          ("YouTube",       "#ff0000"),
    "music.youtube.com": ("YouTube Music", "#ff0000"),
    "open.spotify.com":  ("Spotify",       "#1db954"),
    "spotify.com":       ("Spotify",       "#1db954"),
    "deezer.com":        ("Deezer",        "#a238ff"),
}

def detect_platform(url):
    for domain, (name, color) in PLATFORMS.items():
        if domain in url:
            return name, color
    return "Link detectado", SUBTEXT

def check_pkg(pkg):
    try:
        __import__(pkg)
        return True
    except Exception:
        return False

def pip_install(*pkgs):
    subprocess.check_call(
        [get_python(), "-m", "pip", "install", *pkgs, "--quiet"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def fmt_size(nbytes):
    if not nbytes:
        return ""
    if nbytes >= 1_073_741_824:
        return f"~{nbytes/1_073_741_824:.1f} GB"
    elif nbytes >= 1_048_576:
        return f"~{nbytes/1_048_576:.0f} MB"
    elif nbytes >= 1024:
        return f"~{nbytes/1024:.0f} KB"
    return f"~{int(nbytes)} B"

def fetch_formats(url):
    try:
        import yt_dlp
        opts = {"quiet": True, "no_warnings": True,
                "skip_download": True, "ffmpeg_location": get_ffmpeg_path()}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        if "entries" in info and info["entries"]:
            entry = info["entries"][0]
        else:
            entry = info
        title    = entry.get("title", "")
        formats  = entry.get("formats", [])
        duration = entry.get("duration", 0) or 0
        abrs = set()
        for f in formats:
            abr = f.get("abr")
            if abr and abr > 0:
                abrs.add(int(abr))
        audio_bitrates = sorted(abrs, reverse=True)
        vid_only  = {}
        aud_best  = 0
        for f in formats:
            vcodec = f.get("vcodec", "none") or "none"
            acodec = f.get("acodec", "none") or "none"
            h      = f.get("height")
            sz     = f.get("filesize") or f.get("filesize_approx") or 0
            tbr    = f.get("tbr") or 0
            if not sz and tbr and duration:
                sz = int(tbr * 1000 / 8 * duration)
            if acodec != "none" and vcodec == "none":
                aud_best = max(aud_best, sz)
            if vcodec != "none" and h and acodec == "none":
                h = int(h)
                if sz > vid_only.get(h, 0):
                    vid_only[h] = sz
        video_heights = sorted(vid_only.keys(), reverse=True)
        video_sizes   = {h: vid_only[h] + aud_best for h in vid_only}
        if not video_heights:
            hset = set()
            for f in formats:
                h2 = f.get("height")
                if h2 and h2 > 0:
                    hset.add(int(h2))
            video_heights = sorted(hset, reverse=True)
        return title, audio_bitrates, video_heights, duration, video_sizes
    except Exception:
        return "", [], [], 0, {}


# ══════════════════════════════════════════════════════════════
#  SplashScreen
# ══════════════════════════════════════════════════════════════
class SplashScreen(tk.Toplevel):
    W, H = 460, 540

    def __init__(self, parent, image_path=None, on_done=None):
        super().__init__(parent)
        self._on_done = on_done
        self._alpha   = 0.0
        self.overrideredirect(True)
        self.wm_attributes("-topmost", True)
        self.wm_attributes("-alpha", 0.0)
        # Mac: transparência real da janela
        self.wm_attributes("-transparent", True)
        self.configure(bg="systemTransparent")
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x  = (sw - self.W) // 2
        y  = (sh - self.H) // 2
        self.geometry(f"{self.W}x{self.H}+{x}+{y}")
        self._build(image_path)
        self.update_idletasks()
        self.after(50, self._fade_in)

    def _build(self, image_path):
        self._img_ref = None
        img_h = 320
        bg_color = "#0d1b2e"
        container = tk.Frame(self, bg=bg_color, bd=0)
        container.place(relx=0, rely=0, relwidth=1, relheight=1)

        if image_path and os.path.exists(image_path):
            try:
                from PIL import Image, ImageTk
                img = Image.open(image_path).convert("RGBA")
                ratio    = min(img_h / img.width, img_h / img.height)
                new_size = (int(img.width * ratio), int(img.height * ratio))
                img      = img.resize(new_size, Image.LANCZOS)
                bg  = Image.new("RGBA", img.size, (13, 27, 46, 255))
                out = Image.alpha_composite(bg, img).convert("RGB")
                self._img_ref = ImageTk.PhotoImage(out)
            except Exception:
                pass

        if self._img_ref:
            tk.Label(container, image=self._img_ref, bg=bg_color, bd=0).pack(pady=(24, 0))
        else:
            tk.Label(container, text="🎵", font=("Helvetica Neue", 80),
                     fg="#3b82f6", bg=bg_color).pack(pady=(40, 0))

        tk.Label(container, text="Renaload",
                 font=("Helvetica Neue", 26, "bold"),
                 fg="white", bg=bg_color).pack(pady=(10, 0))
        tk.Label(container, text="BAIXE TUDO EM UM SÓ LUGAR!",
                 font=("Helvetica Neue", 11, "bold"),
                 fg="#93c5fd", bg=bg_color).pack(pady=(4, 0))

        pb_wrap = tk.Frame(container, bg=bg_color)
        pb_wrap.pack(fill="x", padx=48, pady=(20, 0))
        self._pb = tk.Canvas(pb_wrap, height=5, bg="#1e3a5f", highlightthickness=0)
        self._pb.pack(fill="x")

        self._status_var = tk.StringVar(value="Carregando...")
        tk.Label(container, textvariable=self._status_var,
                 font=("Helvetica Neue", 9), fg="#64748b",
                 bg=bg_color).pack(pady=(6, 0))

    def _fade_in(self):
        self._alpha = min(1.0, self._alpha + 0.07)
        self.wm_attributes("-alpha", self._alpha)
        if self._alpha < 1.0:
            self.after(18, self._fade_in)
        else:
            self._run_progress(0)

    def _run_progress(self, val):
        if not self.winfo_exists():
            return
        msgs = {0: "Iniciando...", 25: "Carregando recursos...",
                55: "Verificando dependências...", 80: "Quase lá...", 98: "Pronto!"}
        if val in msgs:
            self._status_var.set(msgs[val])
        self._pb.update_idletasks()
        w = self._pb.winfo_width()
        self._pb.delete("all")
        self._pb.create_rectangle(0, 0, w, 5, fill="#1e3a5f", outline="")
        fill_w = max(0, int(w * val / 100))
        if fill_w:
            self._pb.create_rectangle(0, 0, fill_w, 5, fill="#3b82f6", outline="")
            self._pb.create_rectangle(max(0, fill_w-6), 0, fill_w, 5, fill="#93c5fd", outline="")
        if val < 100:
            step  = 3 if val < 70 else 1
            delay = 22 if val < 70 else 35
            self.after(delay, self._run_progress, val + step)
        else:
            self.after(500, self._fade_out)

    def _fade_out(self):
        if not self.winfo_exists():
            return
        self._alpha = max(0.0, self._alpha - 0.07)
        self.wm_attributes("-alpha", self._alpha)
        if self._alpha > 0.0:
            self.after(18, self._fade_out)
        else:
            self.destroy()
            if self._on_done:
                self._on_done()


# ══════════════════════════════════════════════════════════════
#  FormatDialog
# ══════════════════════════════════════════════════════════════
class FormatDialog(tk.Toplevel):
    def __init__(self, parent, modo, title="", audio_bitrates=None,
                 video_heights=None, is_spotify=False, duration=0, video_sizes=None):
        super().__init__(parent)
        self.result = None
        self.modo   = modo
        self.title("Escolher formato")
        self.resizable(False, False)
        self.configure(bg=BG)
        self.grab_set()
        self._build(modo, title, audio_bitrates or [],
                    video_heights or [], is_spotify, duration or 0, video_sizes or {})
        self.update_idletasks()
        pw = parent.winfo_rootx()
        py = parent.winfo_rooty()
        w  = self.winfo_width()
        h  = self.winfo_height()
        self.geometry(f"+{pw + (parent.winfo_width()-w)//2}"
                      f"+{py + (parent.winfo_height()-h)//2}")
        self.protocol("WM_DELETE_WINDOW", self._cancelar)
        self.wait_window()

    def _build(self, modo, title, audio_bitrates, video_heights,
               is_spotify, duration, video_sizes):
        hdr = tk.Frame(self, bg=HEADER, pady=12)
        hdr.pack(fill="x")
        icon  = "🎵" if modo == "audio" else "🎬"
        label = "Formato de Áudio" if modo == "audio" else "Formato de Vídeo"
        tk.Label(hdr, text=f"{icon}  {label}",
                 font=("Helvetica Neue", 13, "bold"), fg="white", bg=HEADER).pack()
        if title:
            tk.Label(hdr, text=title[:60] + ("..." if len(title) > 60 else ""),
                     font=("Helvetica Neue", 8), fg="#c5d8fc", bg=HEADER).pack(pady=(2, 0))
        body = tk.Frame(self, bg=BG, padx=28, pady=20)
        body.pack(fill="both")
        if modo == "audio":
            self._build_audio(body, audio_bitrates, is_spotify, duration)
        else:
            self._build_video(body, video_heights, video_sizes)
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        btn_row = tk.Frame(self, bg=BG, padx=28, pady=14)
        btn_row.pack(fill="x")
        tk.Button(btn_row, text="⬇  Baixar", command=self._confirmar,
                  bg=ACCENT, fg="white", activebackground=ACCENT3,
                  activeforeground="white", font=("Helvetica Neue", 11, "bold"),
                  relief="flat", cursor="pointinghand",
                  padx=24, pady=8, bd=0).pack(side="left", padx=(0, 10))
        tk.Button(btn_row, text="Cancelar", command=self._cancelar,
                  bg=BORDER, fg=TEXT, activebackground=BORDER,
                  activeforeground=TEXT, font=("Helvetica Neue", 10),
                  relief="flat", cursor="pointinghand",
                  padx=16, pady=8, bd=0).pack(side="left")

    def _build_audio(self, body, bitrates, is_spotify, duration):
        self.fmt  = tk.StringVar(value="mp3")
        self.qual = tk.StringVar(value="320")
        tk.Label(body, text="Formato de saída",
                 font=("Helvetica Neue", 10, "bold"), fg=SUBTEXT, bg=BG).pack(anchor="w")
        FMT_KBR = {"mp3": 320, "m4a": 256, "ogg": 256, "wav": 1411}
        def est_fmt(kbps):
            if not duration: return ""
            return f"  •  {fmt_size(int(duration * kbps * 1000 / 8))}"
        for val, nome, desc in [
            ("mp3",  "MP3",        "Compatível com tudo"),
            ("m4a",  "M4A (AAC)",  "Nativo no iPhone/Mac"),
            ("ogg",  "OGG Vorbis", "Formato livre, boa qualidade"),
            ("wav",  "WAV",        "Sem compressão, arquivo grande"),
        ]:
            row = tk.Frame(body, bg=PANEL, highlightbackground=BORDER,
                           highlightthickness=1, padx=12, pady=8)
            row.pack(fill="x", pady=(4, 0))
            tk.Radiobutton(row, variable=self.fmt, value=val,
                           bg=PANEL, activebackground=PANEL,
                           selectcolor=PANEL, cursor="pointinghand",
                           command=self._toggle_qual).pack(side="left")
            tk.Label(row, text=nome, font=("Helvetica Neue", 10, "bold"),
                     fg=TEXT, bg=PANEL).pack(side="left")
            tk.Label(row, text=f"  —  {desc}", font=("Helvetica Neue", 9),
                     fg=SUBTEXT, bg=PANEL).pack(side="left")
            sz_txt = est_fmt(FMT_KBR.get(val, 320))
            if sz_txt:
                tk.Label(row, text=sz_txt, font=("Helvetica Neue", 9, "bold"),
                         fg=GREEN, bg=PANEL).pack(side="right", padx=(0, 4))
        self.qual_frame = tk.Frame(body, bg=BG)
        self.qual_frame.pack(fill="x", pady=(14, 0))
        if bitrates and not is_spotify:
            best = bitrates[0] if bitrates else 128
            tk.Label(self.qual_frame,
                     text=f"Fonte: {best} kbps  —  FFmpeg converte para o formato escolhido",
                     font=("Helvetica Neue", 8), fg=SUBTEXT, bg=BG).pack(anchor="w", pady=(0, 6))
        self.qual.set("320")
        tk.Label(self.qual_frame, text="Qualidade de saída (MP3)",
                 font=("Helvetica Neue", 10, "bold"), fg=SUBTEXT, bg=BG).pack(anchor="w")
        for q, lbl in [("320","320 kbps — Alta"),("256","256 kbps — Boa"),
                       ("192","192 kbps — Média"),("128","128 kbps — Básica")]:
            row_q = tk.Frame(self.qual_frame, bg=BG)
            row_q.pack(fill="x", pady=1)
            tk.Radiobutton(row_q, text=lbl, variable=self.qual, value=q,
                           bg=BG, fg=TEXT, activebackground=BG,
                           selectcolor=ACCENT2, font=("Helvetica Neue", 9),
                           cursor="pointinghand").pack(side="left")
            if duration:
                sz = fmt_size(int(duration * int(q) * 1000 / 8))
                tk.Label(row_q, text=sz, font=("Helvetica Neue", 9, "bold"),
                         fg=GREEN, bg=BG).pack(side="right")

    def _toggle_qual(self):
        if self.fmt.get() == "mp3":
            self.qual_frame.pack(fill="x", pady=(14, 0))
        else:
            self.qual_frame.pack_forget()

    def _build_video(self, body, heights, video_sizes):
        self.res  = tk.StringVar()
        self.vfmt = tk.StringVar(value="mp4")
        tk.Label(body, text="Resoluções disponíveis",
                 font=("Helvetica Neue", 10, "bold"), fg=SUBTEXT, bg=BG).pack(anchor="w")
        RES_LABELS = {
            2160: ("4K (2160p)",      "Ultra HD"),
            1440: ("2K (1440p)",      "Quad HD"),
            1080: ("Full HD (1080p)", "Recomendado"),
            720:  ("HD (720p)",       "Ótima qualidade"),
            480:  ("SD (480p)",       "Tamanho menor"),
            360:  ("360p",            "Arquivo pequeno"),
            240:  ("240p",            "Muito leve"),
            144:  ("144p",            "Mínimo"),
        }
        available = heights if heights else [1080, 720, 480, 360]
        default   = 1080 if 1080 in available else available[0]
        self.res.set(str(default))
        if heights:
            tk.Label(body, text=f"{len(heights)} resolução(ões) encontrada(s):",
                     font=("Helvetica Neue", 8), fg=GREEN, bg=BG).pack(anchor="w", pady=(2, 6))
        else:
            tk.Label(body, text="Resoluções padrão:",
                     font=("Helvetica Neue", 8), fg=SUBTEXT, bg=BG).pack(anchor="w", pady=(2, 6))
        for h in available:
            nome, desc = RES_LABELS.get(h, (f"{h}p", ""))
            sz_txt = fmt_size(video_sizes.get(h, 0))
            row = tk.Frame(body, bg=PANEL, highlightbackground=BORDER,
                           highlightthickness=1, padx=12, pady=8)
            row.pack(fill="x", pady=(4, 0))
            tk.Radiobutton(row, variable=self.res, value=str(h),
                           bg=PANEL, activebackground=PANEL,
                           selectcolor=PANEL, cursor="pointinghand").pack(side="left")
            tk.Label(row, text=nome, font=("Helvetica Neue", 10, "bold"),
                     fg=TEXT, bg=PANEL).pack(side="left")
            if desc:
                tk.Label(row, text=f"  —  {desc}", font=("Helvetica Neue", 9),
                         fg=SUBTEXT, bg=PANEL).pack(side="left")
            if sz_txt:
                tk.Label(row, text=sz_txt, font=("Helvetica Neue", 9, "bold"),
                         fg=GREEN, bg=PANEL).pack(side="right", padx=(0, 4))
        tk.Label(body, text="Formato do arquivo",
                 font=("Helvetica Neue", 10, "bold"), fg=SUBTEXT, bg=BG).pack(anchor="w", pady=(16, 4))
        for val, nome, desc in [
            ("mp4",  "MP4",  "Mais compatível"),
            ("webm", "WebM", "Qualidade preservada do YouTube"),
            ("mkv",  "MKV",  "Suporte a múltiplas faixas de áudio"),
        ]:
            row = tk.Frame(body, bg=BG)
            row.pack(anchor="w", pady=1)
            tk.Radiobutton(row, text=nome, variable=self.vfmt, value=val,
                           bg=BG, fg=TEXT, activebackground=BG,
                           selectcolor=ACCENT2, font=("Helvetica Neue", 10),
                           cursor="pointinghand").pack(side="left")
            tk.Label(row, text=f" — {desc}", font=("Helvetica Neue", 9),
                     fg=SUBTEXT, bg=BG).pack(side="left")

    def _confirmar(self):
        if self.modo == "audio":
            self.result = {"fmt": self.fmt.get(), "qual": self.qual.get()}
        else:
            self.result = {"res": self.res.get(), "vfmt": self.vfmt.get()}
        self.destroy()

    def _cancelar(self):
        self.result = None
        self.destroy()


# ══════════════════════════════════════════════════════════════
#  Janela principal — Renaload (Mac)
# ══════════════════════════════════════════════════════════════
class Renaload(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Renaload")
        self.geometry("980x640")
        self.minsize(860, 580)
        self.resizable(True, True)
        self.configure(bg=SIDE_BG)

        # Mac: remove o ícone padrão da barra de título
        try:
            self.tk.call("::tk::unsupported::MacWindowStyle", "style",
                         self._w, "document", "closeBox collapseBox")
        except Exception:
            pass

        self._logo_img  = None
        self._watermark = None

        try:
            from PIL import Image, ImageTk
            SIDE_RGB = (15, 23, 42)
            BG_RGB   = (240, 244, 248)

            mascot_p = get_asset("renaload_mascot.png")
            novo_p   = get_asset("renaload_novo.png")
            fallback_names = ("image Renaload.png", "renaload.png")
            if os.path.exists(mascot_p):
                main_src = mascot_p
            elif os.path.exists(novo_p):
                main_src = novo_p
            else:
                main_src = next(
                    (get_asset(n) for n in fallback_names
                     if os.path.exists(get_asset(n))), None)

            if main_src:
                orig  = Image.open(main_src).convert("RGBA")
                tgt_h = 62
                tgt_w = int(orig.width * tgt_h / orig.height)
                small = orig.resize((tgt_w, tgt_h), Image.LANCZOS)
                bg_s  = Image.new("RGBA", small.size, SIDE_RGB + (255,))
                comp  = Image.alpha_composite(bg_s, small).convert("RGB")
                self._logo_img = ImageTk.PhotoImage(comp)

                # Ícone .icns via PIL (Mac usa iconphoto)
                ico = orig.resize((512, 512), Image.LANCZOS)
                bg_i = Image.new("RGBA", ico.size, (255, 255, 255, 255))
                self._app_icon = ImageTk.PhotoImage(
                    Image.alpha_composite(bg_i, ico))
                try:
                    self.iconphoto(True, self._app_icon)
                except Exception:
                    pass

                # Marca d'água
                wm_size = 560
                w0, h0  = orig.size
                ratio   = wm_size / max(w0, h0)
                wm_r    = orig.resize((int(w0*ratio), int(h0*ratio)), Image.LANCZOS)
                bg_wm   = Image.new("RGBA", wm_r.size, BG_RGB + (255,))
                r_, g_, b_, a_ = wm_r.split()
                a_ = a_.point(lambda x: int(x * 0.13))
                wm_t  = Image.merge("RGBA", (r_, g_, b_, a_))
                result= Image.alpha_composite(bg_wm, wm_t).convert("RGB")
                self._watermark = ImageTk.PhotoImage(result)
        except Exception:
            pass

        self.output_dir     = tk.StringVar(value=os.path.join(
            os.path.expanduser("~"), "Downloads", "Renaload"))
        self.modo           = tk.StringVar(value="audio")
        self.status_text    = tk.StringVar(value="Pronto para baixar 🐋")
        self.plat_text      = tk.StringVar(value="")
        self.progress       = tk.DoubleVar(value=0)
        self.cfg_audio_qual = tk.StringVar(value="320")
        self.cfg_video_res  = tk.StringVar(value="1080")
        self._cancel        = False

        os.makedirs(self.output_dir.get(), exist_ok=True)

        self.withdraw()
        self._build_ui()
        self._check_dependencies()
        self._start_clipboard_monitor()

        splash_img = get_asset("renaload_mascot.png")
        if not os.path.exists(splash_img):
            splash_img = get_asset("2026-04-08 TextStudio.png")
        SplashScreen(self, splash_img, on_done=self.deiconify)

    # ── UI ────────────────────────────────────────────────────
    def _build_ui(self):
        sidebar = tk.Frame(self, bg=SIDE_BG, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        logo_frm = tk.Frame(sidebar, bg=SIDE_BG, pady=20, padx=16)
        logo_frm.pack(fill="x")
        if self._logo_img:
            tk.Label(logo_frm, image=self._logo_img, bg=SIDE_BG).pack(side="left", padx=(0, 8))
        tk.Label(logo_frm, text="Renaload", font=("Helvetica Neue", 15, "bold"),
                 fg="white", bg=SIDE_BG).pack(side="left")

        tk.Frame(sidebar, bg="#1e293b", height=1).pack(fill="x", padx=16)

        nav_items = [("⬇", "Downloads"), ("🕐", "Histórico"), ("⚙", "Configurações")]
        self._nav_frames = {}
        self._nav_labels = {}
        for icon, label in nav_items:
            active = label == "Downloads"
            frm = tk.Frame(sidebar, bg=SIDE_SEL if active else SIDE_BG,
                           padx=16, pady=10, cursor="pointinghand")
            frm.pack(fill="x", pady=(4, 0))
            ic = tk.Label(frm, text=icon, font=("Helvetica Neue", 13),
                          fg="white" if active else SIDE_TXT, bg=frm["bg"])
            ic.pack(side="left", padx=(0, 10))
            lb = tk.Label(frm, text=label,
                          font=("Helvetica Neue", 10, "bold" if active else "normal"),
                          fg="white" if active else SIDE_TXT, bg=frm["bg"])
            lb.pack(side="left")
            self._nav_frames[label] = frm
            self._nav_labels[label] = (frm, ic, lb)
            for w in (frm, ic, lb):
                w.bind("<Button-1>", lambda e, l=label: self._nav_switch(l))

        main = tk.Frame(self, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        hdr = tk.Frame(main, bg=HDR_BG, pady=22, padx=28)
        hdr.pack(fill="x")
        tk.Label(hdr, text="BAIXE TUDO EM UM SÓ LUGAR!",
                 font=("Helvetica Neue", 22, "bold"), fg=HDR_TXT, bg=HDR_BG,
                 anchor="center").pack(fill="x")

        self._pages = {}
        body_wrap = tk.Frame(main, bg=BG)
        body_wrap.pack(fill="both", expand=True)
        self._body_wrap = body_wrap

        content = tk.Frame(body_wrap, bg=BG, padx=24, pady=20)
        content.pack(side="left", fill="both", expand=True)

        if self._watermark:
            tk.Label(content, image=self._watermark, bg=BG, bd=0).place(
                relx=0.5, rely=0.78, anchor="center")

        # ── Painel de entrada ──────────────────────────────────
        self._input_panel = tk.Frame(content, bg=CARD_BG,
                                     highlightbackground=BORDER, highlightthickness=1)
        self._input_panel.pack(fill="x", pady=(0, 16))
        inp = tk.Frame(self._input_panel, bg=CARD_BG, padx=20, pady=16)
        inp.pack(fill="x")

        url_row = tk.Frame(inp, bg=CARD_BG)
        url_row.pack(fill="x")
        neon_outer = tk.Frame(url_row, bg="#1e3a8a", padx=2, pady=2)
        neon_outer.pack(side="left", fill="x", expand=True, padx=(0, 10))
        url_box = tk.Frame(neon_outer, bg="#0f172a",
                           highlightbackground="#3b82f6", highlightthickness=2)
        url_box.pack(fill="x")
        url_inner = tk.Frame(url_box, bg="#0f172a")
        url_inner.pack(fill="x")
        ai_badge = tk.Frame(url_inner, bg="#1d4ed8", padx=10)
        ai_badge.pack(side="left", padx=(8, 0), pady=8)
        tk.Label(ai_badge, text="AI", font=("Helvetica Neue", 10, "bold"),
                 fg="white", bg="#1d4ed8").pack(ipady=3)
        tk.Frame(url_inner, bg="#2563eb", width=1).pack(side="left", fill="y", padx=(6, 0), pady=6)
        self.url_entry = tk.Entry(url_inner, font=("Helvetica Neue", 12),
                                  bg="#0f172a", fg="#93c5fd",
                                  insertbackground="#60a5fa",
                                  relief="flat", bd=0)
        self.url_entry.insert(0, self.PLACEHOLDER)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(10, 12), ipady=12)
        self.url_entry.bind("<FocusIn>",    self._url_focus_in)
        self.url_entry.bind("<FocusOut>",   self._url_focus_out)
        self.url_entry.bind("<KeyRelease>", self._url_changed)

        self.plat_badge = tk.Label(url_row, textvariable=self.plat_text,
                                   font=("Helvetica Neue", 8, "bold"),
                                   bg=CARD_BG, fg=SUBTEXT, padx=6)
        self.plat_badge.pack(side="left")

        opts_row = tk.Frame(inp, bg=CARD_BG)
        opts_row.pack(fill="x", pady=(12, 0))
        dir_box = tk.Frame(opts_row, bg=BG, highlightbackground=BORDER, highlightthickness=1)
        dir_box.pack(side="left", fill="x", expand=True, padx=(0, 10))
        dir_inner = tk.Frame(dir_box, bg=BG)
        dir_inner.pack(fill="x")
        tk.Label(dir_inner, text="📁", bg=BG, fg=SUBTEXT,
                 font=("Helvetica Neue", 10)).pack(side="left", padx=(8, 4), pady=6)
        tk.Entry(dir_inner, textvariable=self.output_dir, font=("Helvetica Neue", 9),
                 bg=BG, fg=TEXT, relief="flat", bd=0, state="readonly",
                 readonlybackground=BG).pack(side="left", fill="x", expand=True, ipady=6)
        self._btn(dir_inner, "Alterar", self._choose_dir,
                  BORDER, TEXT, font=("Helvetica Neue", 9), padx=10, pady=4).pack(side="right", padx=4)

        for val, icon, lbl in [("audio", "🎵", "Áudio"), ("video", "🎬", "Vídeo")]:
            f = tk.Frame(opts_row, bg=ACCENT2, padx=14, pady=8, cursor="pointinghand")
            f.pack(side="left", padx=(0, 8))
            tk.Radiobutton(f, text=f"{icon}  {lbl}", variable=self.modo, value=val,
                           bg=ACCENT2, fg=ACCENT, activebackground=ACCENT2,
                           selectcolor=ACCENT2, font=("Helvetica Neue", 10, "bold"),
                           cursor="pointinghand").pack()

        dl_row = tk.Frame(inp, bg=CARD_BG)
        dl_row.pack(fill="x", pady=(12, 0))
        self.dl_btn = tk.Button(dl_row, text="⬇   BAIXAR",
                                command=self._iniciar_fluxo,
                                bg=ACCENT, fg="white",
                                activebackground=ACCENT3, activeforeground="white",
                                font=("Helvetica Neue", 12, "bold"),
                                relief="flat", cursor="pointinghand",
                                padx=24, pady=11, bd=0)
        self.dl_btn.pack(fill="x")

        tk.Label(content, text="Downloads Ativos",
                 font=("Helvetica Neue", 11, "bold"), fg=TEXT, bg=BG).pack(anchor="w", pady=(4, 8))

        self._dl_frame = tk.Frame(content, bg=BG)
        self._dl_frame.pack(fill="x")

        self._active_card = tk.Frame(self._dl_frame, bg=CARD_BG,
                                     highlightbackground=BORDER, highlightthickness=1)
        self._active_card.pack(fill="x", pady=(0, 8))
        card_inner = tk.Frame(self._active_card, bg=CARD_BG, padx=16, pady=12)
        card_inner.pack(fill="x")
        card_top = tk.Frame(card_inner, bg=CARD_BG)
        card_top.pack(fill="x")
        tk.Label(card_top, text="⬇", font=("Helvetica Neue", 14),
                 bg=CARD_BG, fg=ACCENT).pack(side="left", padx=(0, 10))
        self._card_title = tk.Label(card_top, textvariable=self.status_text,
                                    font=("Helvetica Neue", 10, "bold"),
                                    fg=TEXT, bg=CARD_BG, anchor="w")
        self._card_title.pack(side="left", fill="x", expand=True)
        self._btn(card_top, "✕", self._cancelar,
                  "#fee2e2", RED, font=("Helvetica Neue", 9), padx=8, pady=4).pack(side="right")
        self.prog_bar = ttk.Progressbar(card_inner, variable=self.progress, maximum=100)
        self.prog_bar.pack(fill="x", pady=(8, 0))
        self._active_card.pack_forget()

        # ── Painel direito ─────────────────────────────────────
        right = tk.Frame(body_wrap, bg=RIGHT_BG, width=270)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        tk.Frame(right, bg=BORDER, width=1).pack(side="left", fill="y")
        rp = tk.Frame(right, bg=RIGHT_BG, padx=16, pady=16)
        rp.pack(fill="both", expand=True)
        tk.Label(rp, text="Atividade Recente",
                 font=("Helvetica Neue", 11, "bold"), fg=TEXT, bg=RIGHT_BG).pack(anchor="w")
        tk.Frame(rp, bg=BORDER, height=1).pack(fill="x", pady=(6, 10))
        hist_wrap = tk.Frame(rp, bg=RIGHT_BG)
        hist_wrap.pack(fill="x")
        self.hist_list = tk.Listbox(hist_wrap, bg=RIGHT_BG, fg=TEXT,
                                    font=("Helvetica Neue", 9), relief="flat",
                                    selectbackground=ACCENT2, selectforeground=ACCENT,
                                    height=8, activestyle="none", bd=0)
        sb2 = tk.Scrollbar(hist_wrap, command=self.hist_list.yview, bg=RIGHT_BG, troughcolor=RIGHT_BG)
        self.hist_list.config(yscrollcommand=sb2.set)
        self.hist_list.pack(side="left", fill="both", expand=True)
        sb2.pack(side="right", fill="y")
        tk.Frame(rp, bg=BORDER, height=1).pack(fill="x", pady=(14, 10))
        tk.Label(rp, text="Ações Rápidas",
                 font=("Helvetica Neue", 11, "bold"), fg=TEXT, bg=RIGHT_BG).pack(anchor="w", pady=(0, 8))
        self._btn(rp, "📂  Abrir pasta no Finder",
                  self._open_folder, ACCENT2, ACCENT,
                  font=("Helvetica Neue", 9), padx=10, pady=6).pack(fill="x", pady=(0, 6))
        self._btn(rp, "🗑  Limpar histórico",
                  lambda: self.hist_list.delete(0, tk.END), BORDER, SUBTEXT,
                  font=("Helvetica Neue", 9), padx=10, pady=6).pack(fill="x")

        self._pages["Downloads"]     = content
        self._pages["Histórico"]     = None
        self._pages["Configurações"] = None
        self._right_panel = right

    def _build_history_page(self):
        hist_pg = tk.Frame(self._body_wrap, bg=BG, padx=28, pady=24)
        tk.Label(hist_pg, text="🕐  Histórico de Downloads",
                 font=("Helvetica Neue", 14, "bold"), fg=TEXT, bg=BG).pack(anchor="w")
        tk.Frame(hist_pg, bg=BORDER, height=1).pack(fill="x", pady=(8, 16))
        hist_card = tk.Frame(hist_pg, bg=CARD_BG,
                             highlightbackground=BORDER, highlightthickness=1)
        hist_card.pack(fill="both", expand=True)
        hc = tk.Frame(hist_card, bg=CARD_BG, padx=16, pady=12)
        hc.pack(fill="both", expand=True)
        sb = tk.Scrollbar(hc, bg=CARD_BG, troughcolor=CARD_BG)
        sb.pack(side="right", fill="y")
        hist_view = tk.Listbox(hc, bg=CARD_BG, fg=TEXT,
                               font=("Helvetica Neue", 10), relief="flat",
                               selectbackground=ACCENT2, selectforeground=ACCENT,
                               activestyle="none", bd=0, yscrollcommand=sb.set)
        sb.config(command=hist_view.yview)
        hist_view.pack(side="left", fill="both", expand=True)
        def sync_hist(*_):
            hist_view.delete(0, tk.END)
            for item in self.hist_list.get(0, tk.END):
                hist_view.insert(tk.END, item)
        hist_pg.bind("<Visibility>", lambda e: sync_hist())
        hist_pg._sync = sync_hist
        btn_row = tk.Frame(hist_pg, bg=BG)
        btn_row.pack(fill="x", pady=(12, 0))
        self._btn(btn_row, "🗑  Limpar histórico",
                  lambda: [self.hist_list.delete(0, tk.END), sync_hist()],
                  BORDER, SUBTEXT, font=("Helvetica Neue", 10), padx=14, pady=8).pack(side="left")
        self._pages["Histórico"] = hist_pg
        return hist_pg

    def _build_config_page(self):
        cfg = tk.Frame(self._body_wrap, bg=BG, padx=28, pady=24)
        tk.Label(cfg, text="⚙  Configurações de Download",
                 font=("Helvetica Neue", 14, "bold"), fg=TEXT, bg=BG).pack(anchor="w")
        tk.Frame(cfg, bg=BORDER, height=1).pack(fill="x", pady=(8, 20))
        for card_title, card_sub, var, opts in [
            ("🎵  Qualidade padrão de Áudio",
             "Bitrate padrão ao baixar músicas em MP3/M4A/OGG",
             self.cfg_audio_qual,
             [("320","320 kbps — Alta"),("256","256 kbps — Boa"),
              ("192","192 kbps — Média"),("128","128 kbps — Básica")]),
            ("🎬  Qualidade padrão de Vídeo",
             "Resolução máxima padrão ao baixar vídeos",
             self.cfg_video_res,
             [("2160","4K — 2160p"),("1440","2K — 1440p"),("1080","Full HD — 1080p"),
              ("720","HD — 720p"),("480","SD — 480p"),("360","Básico — 360p")]),
        ]:
            card = tk.Frame(cfg, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
            card.pack(fill="x", pady=(0, 16))
            c = tk.Frame(card, bg=CARD_BG, padx=20, pady=16)
            c.pack(fill="x")
            tk.Label(c, text=card_title, font=("Helvetica Neue", 11, "bold"),
                     fg=TEXT, bg=CARD_BG).pack(anchor="w")
            tk.Label(c, text=card_sub, font=("Helvetica Neue", 9),
                     fg=SUBTEXT, bg=CARD_BG).pack(anchor="w", pady=(2, 12))
            for val, lbl in opts:
                tk.Radiobutton(c, text=lbl, variable=var, value=val,
                               bg=CARD_BG, fg=TEXT, activebackground=CARD_BG,
                               selectcolor=ACCENT2, font=("Helvetica Neue", 10),
                               cursor="pointinghand").pack(anchor="w", pady=2)
        # Pasta padrão
        dir_card = tk.Frame(cfg, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
        dir_card.pack(fill="x")
        dc = tk.Frame(dir_card, bg=CARD_BG, padx=20, pady=16)
        dc.pack(fill="x")
        tk.Label(dc, text="📁  Pasta de destino padrão",
                 font=("Helvetica Neue", 11, "bold"), fg=TEXT, bg=CARD_BG).pack(anchor="w", pady=(0, 8))
        dir_row = tk.Frame(dc, bg=BG, highlightbackground=BORDER, highlightthickness=1)
        dir_row.pack(fill="x")
        tk.Entry(dir_row, textvariable=self.output_dir, font=("Helvetica Neue", 10),
                 bg=BG, fg=TEXT, relief="flat", bd=0,
                 state="readonly", readonlybackground=BG).pack(
                     side="left", fill="x", expand=True, padx=10, ipady=7)
        self._btn(dir_row, "Alterar", self._choose_dir,
                  BORDER, TEXT, font=("Helvetica Neue", 9), padx=10, pady=4).pack(side="right", padx=4)
        self._pages["Configurações"] = cfg
        return cfg

    def _nav_switch(self, target):
        for label, (frm, ic, lb) in self._nav_labels.items():
            active = label == target
            frm.config(bg=SIDE_SEL if active else SIDE_BG)
            ic.config(bg=SIDE_SEL if active else SIDE_BG,
                      fg="white" if active else SIDE_TXT)
            lb.config(bg=SIDE_SEL if active else SIDE_BG,
                      fg="white" if active else SIDE_TXT,
                      font=("Helvetica Neue", 10, "bold" if active else "normal"))
        for pg in self._pages.values():
            if pg:
                pg.pack_forget()
        self._right_panel.pack_forget()
        if target == "Downloads":
            self._pages["Downloads"].pack(side="left", fill="both", expand=True)
            self._right_panel.pack(side="right", fill="y")
        elif target == "Histórico":
            if self._pages["Histórico"] is None:
                self._build_history_page()
            pg = self._pages["Histórico"]
            pg.pack(fill="both", expand=True)
            if hasattr(pg, "_sync"):
                pg._sync()
        elif target == "Configurações":
            if self._pages["Configurações"] is None:
                self._build_config_page()
            self._pages["Configurações"].pack(fill="both", expand=True)

    def _btn(self, parent, text, cmd, bg, fg,
             font=("Helvetica Neue", 10), padx=14, pady=7):
        return tk.Button(parent, text=text, command=cmd,
                         bg=bg, fg=fg, activebackground=bg,
                         activeforeground=fg, relief="flat",
                         cursor="pointinghand", font=font,
                         padx=padx, pady=pady, bd=0)

    PLACEHOLDER = "Cole o link — YouTube, Spotify, Deezer..."

    def _url_focus_in(self, _):
        if self.url_entry.get().strip() == self.PLACEHOLDER:
            self.url_entry.delete(0, tk.END)
        self.url_entry.config(fg="#e0f2fe", bg="#0f172a")

    def _url_focus_out(self, _):
        if not self.url_entry.get().strip():
            self.url_entry.insert(0, self.PLACEHOLDER)
            self.url_entry.config(fg="#93c5fd", bg="#0f172a")
            self.plat_text.set("")

    def _url_changed(self, _):
        url = self.url_entry.get().strip()
        if url.startswith("http"):
            name, color = detect_platform(url)
            self.plat_text.set(f"● {name}")
            self.plat_badge.config(fg=color)
        else:
            self.plat_text.set("")

    def _get_url(self):
        url = self.url_entry.get().strip()
        if url == self.PLACEHOLDER or not url.startswith("http"):
            return None
        return url

    def _start_clipboard_monitor(self):
        try:
            self._last_clip = self.clipboard_get().strip()
        except Exception:
            self._last_clip = ""
        self._poll_clipboard()

    def _poll_clipboard(self):
        try:
            clip = self.clipboard_get().strip()
            if clip != self._last_clip:
                self._last_clip = clip
                if clip.startswith("http") and any(d in clip for d in (
                    "youtube.com", "youtu.be", "music.youtube.com",
                    "open.spotify.com", "spotify.com",
                    "deezer.com", "link.deezer.com"
                )):
                    cur = self.url_entry.get().strip()
                    if cur == self.PLACEHOLDER or not cur.startswith("http"):
                        self.url_entry.delete(0, tk.END)
                        self.url_entry.insert(0, clip)
                        self.url_entry.config(fg="#e0f2fe", bg="#0f172a")
                        self._url_changed(None)
        except Exception:
            pass
        self.after(800, self._poll_clipboard)

    def _choose_dir(self):
        d = filedialog.askdirectory(initialdir=self.output_dir.get())
        if d:
            self.output_dir.set(d)

    def _open_folder(self):
        open_folder(self.output_dir.get())

    def _cancelar(self):
        self._cancel = True
        self.status_text.set("⛔ Download cancelado")

    def _iniciar_fluxo(self):
        url = self._get_url()
        if not url:
            messagebox.showwarning("URL inválida",
                "Cole um link válido do YouTube, Spotify ou Deezer.")
            return
        self.dl_btn.config(state="disabled")
        self.progress.set(0)
        self._active_card.pack(fill="x", pady=(0, 8))
        if "spotify.com" in url:
            self._abrir_dialog(url, "", [], [], is_spotify=True)
        else:
            self.status_text.set("🔍 Verificando formatos disponíveis...")
            threading.Thread(target=self._buscar_e_abrir, args=(url,), daemon=True).start()

    def _buscar_e_abrir(self, url):
        title, audio_bitrates, video_heights, duration, video_sizes = fetch_formats(url)
        self.after(0, self._abrir_dialog, url, title,
                   audio_bitrates, video_heights, False, duration, video_sizes)

    def _abrir_dialog(self, url, title, audio_bitrates,
                      video_heights, is_spotify, duration=0, video_sizes=None):
        self.status_text.set("Pronto para baixar 🐋")
        dlg = FormatDialog(self, self.modo.get(), title,
                           audio_bitrates, video_heights, is_spotify,
                           duration=duration, video_sizes=video_sizes or {})
        if dlg.result is None:
            self.dl_btn.config(state="normal")
            return
        self._cancel = False
        threading.Thread(target=self._download, args=(url, dlg.result), daemon=True).start()

    def _check_dependencies(self):
        if getattr(sys, "frozen", False):
            self.status_text.set("Pronto para baixar 🐋")
            return
        missing = [p for p in ("yt_dlp",) if not check_pkg(p)]
        if missing:
            labels = [p.replace("_", "-") for p in missing]
            self.status_text.set(f"⚙ Instalando: {', '.join(labels)}...")
            threading.Thread(target=self._install_deps, args=(labels,), daemon=True).start()

    def _install_deps(self, pkgs):
        try:
            pip_install(*pkgs)
            self.status_text.set("✅ Pronto para baixar 🐋")
        except Exception as e:
            self.status_text.set(f"❌ Erro ao instalar: {e}")

    def _download(self, url, opts):
        if "spotify.com" in url:
            self._download_spotify(url, opts)
        elif "deezer.com" in url:
            self._download_deezer(url, opts)
        else:
            self._download_ytdlp(url, opts)

    def _download_spotify(self, url, opts):
        import urllib.request, json
        outdir = self.output_dir.get()
        os.makedirs(outdir, exist_ok=True)
        fmt  = opts.get("fmt", "mp3")
        qual = opts.get("qual", self.cfg_audio_qual.get())
        self.status_text.set("🔍 Obtendo informações do Spotify...")
        try:
            import yt_dlp
        except ImportError:
            self.status_text.set("❌ yt-dlp não encontrado.")
            self.dl_btn.config(state="normal")
            return
        try:
            oembed = f"https://open.spotify.com/oembed?url={url}"
            req = urllib.request.Request(oembed, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read())
            track_title = data.get("title", "").strip()
            if not track_title:
                self.status_text.set("❌ Não foi possível ler o título.")
                return
            self.status_text.set(f"🔍 Encontrado: {track_title}")
            self.progress.set(20)
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
                "postprocessors": [{"key": "FFmpegExtractAudio",
                                    "preferredcodec": fmt,
                                    "preferredquality": qual}],
                "audio_quality": 0,
                "ffmpeg_location": get_ffmpeg_path(),
                "prefer_ffmpeg": True,
                "quiet": True, "no_warnings": True,
                "progress_hooks": [self._prog_hook],
            }
            self.status_text.set("⬇ Baixando...")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                if not self._cancel:
                    ydl.download([f"ytsearch1:{track_title}"])
            if not self._cancel:
                self.progress.set(100)
                self.status_text.set(f"✅ Baixado: {track_title}")
                self.hist_list.insert(0, f"🟢 {track_title}")
        except Exception as e:
            self.status_text.set(f"❌ Spotify: {str(e)[:80]}")
            self.hist_list.insert(0, "❌ Spotify erro")
        finally:
            self.dl_btn.config(state="normal")

    def _download_deezer(self, url, opts):
        import urllib.request, json, re
        outdir = self.output_dir.get()
        os.makedirs(outdir, exist_ok=True)
        fmt  = opts.get("fmt", "mp3")
        qual = opts.get("qual", self.cfg_audio_qual.get())
        self.status_text.set("🔍 Obtendo informações do Deezer...")
        try:
            import yt_dlp
        except ImportError:
            self.status_text.set("❌ yt-dlp não encontrado.")
            self.dl_btn.config(state="normal")
            return
        try:
            real_url = url
            if "link.deezer.com" in url:
                try:
                    req_redir = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req_redir, timeout=15) as r:
                        real_url = r.url
                except Exception:
                    real_url = url
            match = re.search(r"deezer\.com/(?:\w+/)?(track|album|playlist)/(\d+)", real_url)
            if not match:
                self.status_text.set("❌ URL do Deezer não reconhecida.")
                return
            kind, item_id = match.group(1), match.group(2)
            api_url = f"https://api.deezer.com/{kind}/{item_id}"
            req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read())
            if kind == "track":
                tracks = [f"{data.get('title','')} {data.get('artist',{}).get('name','')}".strip()]
            elif kind in ("album", "playlist"):
                items  = data.get("tracks", {}).get("data", [])
                tracks = [f"{t.get('title','')} {t.get('artist',{}).get('name','')}".strip()
                          for t in items if t.get("title")]
            else:
                tracks = []
            if not tracks:
                self.status_text.set("❌ Nenhuma faixa encontrada.")
                return
            self.progress.set(10)
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
                "postprocessors": [{"key": "FFmpegExtractAudio",
                                    "preferredcodec": fmt,
                                    "preferredquality": qual}],
                "audio_quality": 0,
                "ffmpeg_location": get_ffmpeg_path(),
                "prefer_ffmpeg": True,
                "quiet": True, "no_warnings": True,
                "progress_hooks": [self._prog_hook],
            }
            downloaded = []
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                for i, track in enumerate(tracks):
                    if self._cancel:
                        self.status_text.set("⛔ Cancelado")
                        return
                    self.status_text.set(f"⬇ Baixando... [{i+1}/{len(tracks)}]")
                    self.progress.set(10 + int(80 * i / len(tracks)))
                    try:
                        ydl.download([f"ytsearch1:{track}"])
                        downloaded.append(track)
                    except Exception:
                        pass
            self.progress.set(100)
            n = len(downloaded)
            self.status_text.set(f"✅ Deezer: {n} música(s) baixada(s)!")
            lbl   = downloaded[0] if downloaded else "Deezer"
            extra = f" (+{n-1})" if n > 1 else ""
            self.hist_list.insert(0, f"🟢 {lbl}{extra}")
        except Exception as e:
            self.status_text.set(f"❌ Deezer: {str(e)[:80]}")
            self.hist_list.insert(0, "❌ Deezer erro")
        finally:
            self.dl_btn.config(state="normal")

    def _download_ytdlp(self, url, opts):
        try:
            import yt_dlp
        except ImportError:
            self.status_text.set("❌ yt-dlp não encontrado. Reinicie o app.")
            self.dl_btn.config(state="normal")
            return
        modo   = self.modo.get()
        outdir = self.output_dir.get()
        os.makedirs(outdir, exist_ok=True)
        if modo == "audio":
            fmt  = opts.get("fmt", "mp3")
            qual = opts.get("qual", self.cfg_audio_qual.get())
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
                "postprocessors": [{"key": "FFmpegExtractAudio",
                                    "preferredcodec": fmt,
                                    "preferredquality": qual}],
                "audio_quality": 0,
                "ffmpeg_location": get_ffmpeg_path(),
                "prefer_ffmpeg": True,
                "quiet": True, "no_warnings": True,
                "progress_hooks": [self._prog_hook],
            }
            tipo = "música"
        else:
            res  = opts.get("res", self.cfg_video_res.get())
            vfmt = opts.get("vfmt", "mp4")
            fmt_str = (
                f"bestvideo[height<={res}][ext=mp4]+bestaudio[ext=m4a]"
                f"/bestvideo[height<={res}][ext=mp4]+bestaudio"
                f"/bestvideo[height<={res}]+bestaudio[ext=m4a]"
                f"/bestvideo[height<={res}]+bestaudio"
                f"/best[height<={res}]/best"
            )
            ydl_opts = {
                "format": fmt_str,
                "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
                "merge_output_format": vfmt,
                "ffmpeg_location": get_ffmpeg_path(),
                "prefer_ffmpeg": True,
                "quiet": True, "no_warnings": True,
                "progress_hooks": [self._prog_hook],
            }
            tipo = "vídeo"
        self.status_text.set(f"⬇ Baixando {tipo}...")
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                if self._cancel:
                    return
                info    = ydl.extract_info(url, download=False)
                title   = info.get("title", tipo.capitalize())
                entries = info.get("entries")
                count   = len(entries) if entries else 1
                self.status_text.set(f"⬇ Baixando{' ('+str(count)+' itens)' if count>1 else ''}...")
                if not self._cancel:
                    ydl.download([url])
            if not self._cancel:
                self.progress.set(100)
                icon = "🎵" if modo == "audio" else "🎬"
                self.status_text.set(f"✅ Concluído! {title}")
                self.hist_list.insert(0, f"{icon} {title}")
        except Exception as e:
            if "ffmpeg" in str(e).lower():
                self.status_text.set("❌ FFmpeg necessário.")
                self._ffmpeg_help()
            elif "Cancelado" not in str(e):
                self.status_text.set(f"❌ {str(e)[:80]}")
        finally:
            self.dl_btn.config(state="normal")

    def _prog_hook(self, d):
        if self._cancel:
            raise Exception("Cancelado")
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
            dl    = d.get("downloaded_bytes", 0)
            speed = d.get("_speed_str", "")
            eta   = d.get("_eta_str", "")
            if total > 0:
                pct = dl / total * 100
                self.progress.set(pct)
                self.status_text.set(f"⬇ {pct:.0f}%  |  {speed}  |  ETA {eta}")
        elif d.get("status") == "finished":
            self.status_text.set("🔄 Convertendo com FFmpeg...")
            self.progress.set(90)
            self.after(3000, self._active_card.pack_forget)

    def _ffmpeg_help(self):
        messagebox.showinfo("FFmpeg necessário",
            "Instale o FFmpeg para converter arquivos.\n\n"
            "Via Homebrew (recomendado):\n"
            "   brew install ffmpeg\n\n"
            "Ou em: https://ffmpeg.org/download.html")


if __name__ == "__main__":
    app = Renaload()
    style = ttk.Style(app)
    style.theme_use("aqua")   # tema nativo macOS
    style.configure("TProgressbar",
                    troughcolor=BORDER, background=ACCENT,
                    bordercolor=BORDER, lightcolor=ACCENT,
                    darkcolor=ACCENT3, thickness=8)
    app.mainloop()