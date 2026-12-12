import threading

import customtkinter as ctk
import numpy as np
import matplotlib
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

from theme import ThemeConfig

# The empty-state text is Chinese; without a CJK font matplotlib draws boxes.
matplotlib.rcParams["font.sans-serif"] = [
    "Microsoft JhengHei",
    "Microsoft YaHei",
    "Noto Sans CJK TC",
    "DejaVu Sans",
]
matplotlib.rcParams["axes.unicode_minus"] = False


def _surface(mode_dark: bool) -> str:
    return ThemeConfig.COLOR_CARD_DARK if mode_dark else ThemeConfig.COLOR_CARD_LIGHT


class WavePanel:
    """Waveform strip for the selected file. Flat, no card, sits under the queue."""

    def __init__(self, parent, app):
        self.app = app
        self.frame = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        self.frame.grid_columnconfigure(0, weight=1)
        self.frame.grid_rowconfigure(1, weight=1)
        self.waveform_thread = None
        self.waveform_proc = None
        self.waveform_lock = threading.Lock()
        self._last_data = None
        self._empty_msg = "選擇佇列中的檔案以預覽波形"
        self._build()

    def _build(self):
        ctk.CTkLabel(
            self.frame,
            text="波形 · WAVEFORM",
            font=ThemeConfig.FONT_LABEL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 4))

        dark = ctk.get_appearance_mode() == "Dark"
        bg = _surface(dark)
        self.fig, self.ax = plt.subplots(figsize=(5, 1.0), facecolor=bg)
        self.ax.set_facecolor(bg)
        self.ax.axis("off")
        self.ax.plot(np.zeros(100), color=ThemeConfig.COLOR_WAVE_DARK_FILL)
        self.fig.tight_layout(pad=0.1)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.frame)
        widget = self.canvas.get_tk_widget()
        widget.configure(bg=bg, highlightthickness=0, bd=0)
        widget.grid(row=1, column=0, sticky="nsew")
        self.draw_empty(self._empty_msg)

    # ------------------------------------------------------------------ events
    def on_queue_select(self, _event=None):
        selection = self.app.queue_panel.queue_box.curselection()
        if not selection:
            return
        file_path = self.app.qm.get_all()[selection[0]]["src"]
        if file_path.lower().endswith(".zip"):
            self._last_data = None
            self.draw_empty("ZIP 會在轉檔時解壓，無法預覽波形")
            return

        with self.waveform_lock:
            if self.waveform_proc and self.waveform_proc.poll() is None:
                try:
                    self.waveform_proc.terminate()
                except Exception:
                    pass

        self.waveform_thread = threading.Thread(
            target=self._async_load_waveform, args=(file_path,), daemon=True
        )
        self.waveform_thread.start()

    def _async_load_waveform(self, file_path):
        if not self.app.ffmpeg_exe:
            self.app.after(0, self.draw_empty, "找不到 FFmpeg，無法預覽波形")
            return
        cmd = [
            self.app.ffmpeg_exe,
            "-y",
            "-ss",
            "0",
            "-t",
            "60",
            "-i",
            file_path,
            "-f",
            "s16le",
            "-ac",
            "1",
            "-ar",
            "8000",
            "-",
        ]
        try:
            with self.waveform_lock:
                self.waveform_proc = __import__("subprocess").Popen(
                    cmd, stdout=__import__("subprocess").PIPE,
                    stderr=__import__("subprocess").DEVNULL,
                )
                proc = self.waveform_proc
            raw_data = proc.stdout.read(960000) if proc.stdout else b""
            with self.waveform_lock:
                if self.waveform_proc is proc:
                    if proc.stdout:
                        proc.stdout.close()
                    proc.terminate()
                    self.waveform_proc = None
            if raw_data:
                data = np.frombuffer(raw_data, dtype=np.int16)
                step = max(1, len(data) // 300)
                self.app.after(0, self.draw_waveform, data[::step])
            else:
                self.app.after(0, self.draw_empty, "無法取得音訊流")
        except Exception:
            self.app.after(0, self.draw_empty, "解碼失敗")

    # ----------------------------------------------------------------- drawing
    def draw_waveform(self, y_data):
        self._last_data = y_data
        self._empty_msg = ""
        self.ax.clear()
        x = np.arange(len(y_data))
        dark = ctk.get_appearance_mode() == "Dark"
        if dark:
            fc, fca, lc, bc = (
                ThemeConfig.COLOR_WAVE_DARK_FILL,
                ThemeConfig.COLOR_WAVE_DARK_FILL_ALT,
                ThemeConfig.COLOR_WAVE_DARK_LINE,
                ThemeConfig.COLOR_CARD_DARK,
            )
        else:
            fc, fca, lc, bc = (
                ThemeConfig.COLOR_WAVE_LIGHT_FILL,
                ThemeConfig.COLOR_WAVE_LIGHT_FILL_ALT,
                ThemeConfig.COLOR_WAVE_LIGHT_LINE,
                ThemeConfig.COLOR_CARD_LIGHT,
            )
        self.ax.fill_between(x, -y_data, y_data, color=fc, alpha=0.35)
        self.ax.fill_between(x, -y_data * 0.6, y_data * 0.6, color=fca, alpha=0.5)
        self.ax.plot(x, y_data, color=lc, alpha=0.8, linewidth=0.8)
        self.ax.set_xlim(0, max(1, len(y_data) - 1))
        self.ax.axis("off")
        self.ax.set_facecolor(bc)
        self.fig.set_facecolor(bc)
        self.canvas.get_tk_widget().configure(bg=bc)
        self.canvas.draw()

    def draw_empty(self, msg):
        self._last_data = None
        self._empty_msg = msg
        self.ax.clear()
        dark = ctk.get_appearance_mode() == "Dark"
        bc = _surface(dark)
        self.ax.text(
            0.5,
            0.5,
            msg,
            color=ThemeConfig.COLOR_INACTIVE,
            ha="center",
            va="center",
            fontsize=9,
            transform=self.ax.transAxes,
        )
        self.ax.axis("off")
        self.ax.set_facecolor(bc)
        self.fig.set_facecolor(bc)
        self.canvas.get_tk_widget().configure(bg=bc)
        self.canvas.draw()

    def redraw_theme(self):
        if self._last_data is not None:
            self.draw_waveform(self._last_data)
        else:
            self.draw_empty(self._empty_msg or "選擇佇列中的檔案以預覽波形")
