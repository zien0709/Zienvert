import tkinter as tk

import customtkinter as ctk

from theme import ThemeConfig
from ui.common import tool_button


class EnginePanel:
    """Bottom console: one status row, a thin progress line, actions, and a log.

    No card. The strip sits directly on the window surface; a hairline above it
    is drawn by the app.
    """

    def __init__(self, parent, app):
        self.app = app
        self.frame = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        self.frame.grid_columnconfigure(0, weight=1)
        self.frame.grid_rowconfigure(3, weight=1)
        self._log_visible = True
        self._build()

    def _build(self):
        status_row = ctk.CTkFrame(self.frame, fg_color="transparent", corner_radius=0)
        status_row.grid(row=0, column=0, sticky="ew")
        status_row.grid_columnconfigure(1, weight=1)

        self.lbl_status = ctk.CTkLabel(
            status_row,
            text="工作站閒置中",
            font=ThemeConfig.FONT_STATUS,
            text_color=self.app.text_title_color,
            anchor="w",
        )
        self.lbl_status.grid(row=0, column=0, sticky="w")

        self.lbl_progress = ctk.CTkLabel(
            status_row,
            text="0%",
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            anchor="e",
        )
        self.lbl_progress.grid(row=0, column=2, sticky="e")

        self.progress_bar = ctk.CTkProgressBar(
            self.frame,
            orientation="horizontal",
            mode="determinate",
            height=4,
            corner_radius=2,
            progress_color=ThemeConfig.COLOR_INACTIVE,
            fg_color=ThemeConfig.COLOR_LINE,
        )
        self.progress_bar.set(0)
        self.progress_bar.grid(row=1, column=0, sticky="ew", pady=(6, 10))

        actions = ctk.CTkFrame(self.frame, fg_color="transparent", corner_radius=0)
        actions.grid(row=2, column=0, sticky="ew")
        actions.grid_columnconfigure(2, weight=1)

        self.btn_launch = ctk.CTkButton(
            actions,
            text="開始轉換",
            font=ThemeConfig.FONT_STATUS,
            height=32,
            width=116,
            corner_radius=4,
            fg_color=ThemeConfig.COLOR_ACCENT,
            hover_color="#1d4ed8",
            text_color="#ffffff",
            command=self.app.launch_workflow_thread,
        )
        self.btn_launch.grid(row=0, column=0, sticky="w")

        self.btn_cancel = ctk.CTkButton(
            actions,
            text="停止",
            font=ThemeConfig.FONT_SMALL,
            height=32,
            width=64,
            corner_radius=4,
            fg_color="transparent",
            hover_color=ThemeConfig.COLOR_HOVER,
            text_color=ThemeConfig.COLOR_INACTIVE,
            state="disabled",
            command=self.app.request_cancel,
        )
        self.btn_cancel.grid(row=0, column=1, sticky="w", padx=(8, 0))

        self.btn_log = tool_button(
            actions, "隱藏日誌", self.toggle_log, self.app, kind="ghost", width=64
        )
        self.btn_log.grid(row=0, column=3, sticky="e", padx=(0, 6))
        tool_button(
            actions, "清空日誌", self.clear_log, self.app, kind="ghost", width=64
        ).grid(row=0, column=4, sticky="e")

        self.log_wrap = ctk.CTkFrame(self.frame, fg_color="transparent", corner_radius=0)
        self.log_wrap.grid(row=3, column=0, sticky="nsew", pady=(8, 0))
        self.log_wrap.grid_columnconfigure(0, weight=1)
        self.log_wrap.grid_rowconfigure(0, weight=1)

        self.txt_log = ctk.CTkTextbox(
            self.log_wrap,
            font=ThemeConfig.FONT_MONO_SMALL,
            height=120,
            corner_radius=4,
            border_width=0,
            fg_color=ThemeConfig.COLOR_INPUT,
            text_color=("#475569", "#98a2b3"),
            wrap="word",
        )
        self.txt_log.grid(row=0, column=0, sticky="nsew")

    # ------------------------------------------------------------------ state
    def toggle_log(self):
        if self._log_visible:
            self.log_wrap.grid_remove()
            self.btn_log.configure(text="顯示日誌")
        else:
            self.log_wrap.grid()
            self.btn_log.configure(text="隱藏日誌")
        self._log_visible = not self._log_visible

    def log_message(self, text: str):
        self.app.after(0, self._append_log, text)

    def _append_log(self, text: str):
        self.txt_log.insert(tk.END, text)
        self.txt_log.see(tk.END)

    def set_progress(self, fraction: float, text: str = ""):
        fraction = max(0.0, min(1.0, float(fraction)))
        self.progress_bar.set(fraction)
        self.lbl_progress.configure(text=f"{fraction * 100:.0f}%")
        if text:
            self.lbl_status.configure(text=text)

    def set_status(self, text: str):
        self.lbl_status.configure(text=text)

    def reset_progress(self):
        self.progress_bar.set(0)
        self.lbl_progress.configure(text="0%")

    def clear_log(self):
        self.txt_log.delete("1.0", tk.END)

    def set_busy(self, busy: bool):
        state = "disabled" if busy else "normal"
        self.btn_launch.configure(state=state)
        self.btn_cancel.configure(state="normal" if busy else "disabled")
        self.progress_bar.configure(
            progress_color=ThemeConfig.COLOR_ACCENT
            if busy
            else ThemeConfig.COLOR_INACTIVE
        )
