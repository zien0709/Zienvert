import customtkinter as ctk

from theme import ThemeConfig
from ui.common import combobox, entry, field_label, section, switch


class TabAdvanced:
    """Resampling, DSP, trim, and metadata. One flat scroll column, no cards."""

    def __init__(self, parent, app):
        self.app = app
        self.frame = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        self.frame.grid_columnconfigure(0, weight=1)
        self._build()

    def _two_col(self, parent):
        grid = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="adv")
        grid.grid_columnconfigure(1, weight=1, uniform="adv")
        return grid

    def _build(self):
        sampling = section(self.frame, self.app, "取樣與聲道 · RESAMPLING")
        grid = self._two_col(sampling)

        sr_box = ctk.CTkFrame(grid, fg_color="transparent", corner_radius=0)
        sr_box.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        field_label(sr_box, "取樣率", self.app).pack(fill="x", pady=(0, 3))
        self.cbo_sr = combobox(
            sr_box, self.app, ["保留原始", "44100 Hz", "48000 Hz", "96000 Hz"]
        )
        self.cbo_sr.set("保留原始")
        self.cbo_sr.pack(fill="x")

        ch_box = ctk.CTkFrame(grid, fg_color="transparent", corner_radius=0)
        ch_box.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        field_label(ch_box, "聲道", self.app).pack(fill="x", pady=(0, 3))
        self.cbo_ch = combobox(
            ch_box, self.app, ["保留原始", "Mono (單聲道)", "Stereo (雙聲道)"]
        )
        self.cbo_ch.set("保留原始")
        self.cbo_ch.pack(fill="x")

        br_box = ctk.CTkFrame(sampling, fg_color="transparent", corner_radius=0)
        br_box.pack(fill="x", pady=(10, 0))
        field_label(br_box, "音訊位元率", self.app).pack(fill="x", pady=(0, 3))
        self.cbo_br = combobox(br_box, self.app, ["128k", "192k", "256k", "320k"])
        self.cbo_br.set("192k")
        self.cbo_br.pack(fill="x")

        dsp = section(self.frame, self.app, "動態處理 · DYNAMICS")
        self.sw_norm = switch(dsp, self.app, "EBU R128 響度標準化")
        self.sw_norm.pack(anchor="w", pady=3)
        self.sw_denoise = switch(dsp, self.app, "FFT 基礎降噪")
        self.sw_denoise.pack(anchor="w", pady=3)

        self.lbl_volume, self.vol_slider = self._slider(
            dsp, "音量增益", 0.2, 2.5, 23, self._update_volume, 1.0
        )
        self.lbl_speed, self.speed_slider = self._slider(
            dsp, "播放速度", 0.5, 2.0, 15, self._update_speed, 1.0
        )
        self.speed_slider.pack_configure(pady=(2, 0))

        trim = section(self.frame, self.app, "時間剪輯 · TRIM")
        self.sw_trim = switch(trim, self.app, "啟用裁剪")
        self.sw_trim.pack(anchor="w", pady=3)

        times = ctk.CTkFrame(trim, fg_color="transparent", corner_radius=0)
        times.pack(fill="x", pady=(8, 0))
        times.grid_columnconfigure(0, weight=1, uniform="trim")
        times.grid_columnconfigure(1, weight=1, uniform="trim")

        start_box = ctk.CTkFrame(times, fg_color="transparent", corner_radius=0)
        start_box.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        field_label(start_box, "起始", self.app).pack(fill="x", pady=(0, 3))
        self.ent_start = entry(start_box, self.app, "00:05")
        self.ent_start.pack(fill="x")

        end_box = ctk.CTkFrame(times, fg_color="transparent", corner_radius=0)
        end_box.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        field_label(end_box, "結束", self.app).pack(fill="x", pady=(0, 3))
        self.ent_end = entry(end_box, self.app, "00:30")
        self.ent_end.pack(fill="x")

        ctk.CTkLabel(
            trim,
            text="格式：秒數 15、MM:SS 01:20、HH:MM:SS 00:01:20。留空代表不裁切。",
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            justify="left",
            wraplength=300,
            anchor="w",
        ).pack(fill="x", pady=(6, 0))

        meta = section(self.frame, self.app, "中繼資料 · METADATA")
        for attr, placeholder in (
            ("meta_title", "標題 Title"),
            ("meta_artist", "演出者 Artist"),
            ("meta_album", "專輯 Album"),
        ):
            box = ctk.CTkFrame(meta, fg_color="transparent", corner_radius=0)
            box.pack(fill="x", pady=(0, 6))
            field_label(box, placeholder, self.app).pack(fill="x", pady=(0, 3))
            widget = entry(box, self.app)
            widget.pack(fill="x")
            setattr(self, attr, widget)

    def _slider(self, parent, title, from_, to, steps, command, initial):
        row = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        row.pack(fill="x", pady=(10, 0))
        label = ctk.CTkLabel(
            row, text=title, font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE, anchor="w",
        )
        label.pack(side="left")
        value_label = ctk.CTkLabel(
            row, text=f"{initial:.2f}x", font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE, anchor="e",
        )
        value_label.pack(side="right")
        slider = ctk.CTkSlider(
            parent,
            from_=from_,
            to=to,
            number_of_steps=steps,
            height=14,
            button_color=ThemeConfig.COLOR_ACCENT,
            button_hover_color="#1d4ed8",
            progress_color=ThemeConfig.COLOR_ACCENT,
            fg_color=ThemeConfig.COLOR_LINE,
            command=command,
        )
        slider.set(initial)
        slider.pack(fill="x", pady=(2, 0))
        return value_label, slider

    def _update_volume(self, value):
        self.lbl_volume.configure(text=f"{float(value):.2f}x")

    def _update_speed(self, value):
        self.lbl_speed.configure(text=f"{float(value):.2f}x")
