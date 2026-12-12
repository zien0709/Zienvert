import os
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog

import customtkinter as ctk

from engine.ffmpeg_engine import SUPPORTED_EXTENSIONS
from theme import ThemeConfig
from ui.common import hairline, tool_button


class QueuePanel:
    """The source list. Flat table styling: header row, hairline, rows, no card."""

    def __init__(self, parent, app):
        self.app = app
        self.frame = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        self.frame.grid_columnconfigure(0, weight=1)
        self.frame.grid_rowconfigure(3, weight=1)
        self._build()

    def _build(self):
        header = ctk.CTkFrame(self.frame, fg_color="transparent", corner_radius=0)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")

        ctk.CTkLabel(
            header,
            text="來源 · SOURCES",
            font=ThemeConfig.FONT_LABEL,
            text_color=ThemeConfig.COLOR_INACTIVE,
        ).pack(side="left")

        self.lbl_summary = ctk.CTkLabel(
            header,
            text="0 檔",
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
        )
        self.lbl_summary.pack(side="left", padx=(10, 0))

        tool_button(
            header, "清空", self.app.clear_queue, self.app, kind="danger", width=48
        ).pack(side="right", padx=(6, 0))
        self.btn_add_dir = tool_button(
            header, "加入資料夾", self.import_folder_dialog, self.app, width=76
        )
        self.btn_add_dir.pack(side="right", padx=(6, 0))
        self.btn_add = tool_button(
            header, "加入檔案", self.import_files_dialog, self.app, width=64
        )
        self.btn_add.pack(side="right", padx=(6, 0))

        hairline(self.frame).grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0)
        )

        table_head = ctk.CTkFrame(self.frame, fg_color="transparent", corner_radius=0)
        table_head.grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(6, 4), padx=(0, 24)
        )
        table_head.grid_columnconfigure(1, weight=1)
        for col, (text, anchor) in enumerate(
            [("#", "w"), ("名稱", "w"), ("大小", "e")]
        ):
            ctk.CTkLabel(
                table_head,
                text=text,
                font=ThemeConfig.FONT_MONO_SMALL,
                text_color=ThemeConfig.COLOR_INACTIVE,
                anchor=anchor,
            ).grid(row=0, column=col, sticky="ew", padx=(0, 12) if col < 2 else 0)

        self.queue_box = tk.Listbox(
            self.frame,
            bg=ThemeConfig.COLOR_INPUT_DARK,
            fg=ThemeConfig.COLOR_TEXT_BODY_DARK,
            selectbackground=ThemeConfig.COLOR_ACCENT,
            selectforeground="#ffffff",
            font=ThemeConfig.FONT_CODE,
            relief="flat",
            highlightthickness=0,
            bd=0,
            activestyle="none",
        )
        self.queue_box.grid(row=3, column=0, sticky="nsew")
        self.queue_box.bind(
            "<<ListboxSelect>>",
            lambda event: self.app.wave_panel.on_queue_select(event),
        )
        self._mono = tkfont.Font(
            family=ThemeConfig.FONT_CODE[0], size=ThemeConfig.FONT_CODE[1]
        )
        self._space_px = max(1, self._mono.measure(" "))
        self._items: list[dict] = []
        self._last_width = 0
        self.queue_box.bind("<Configure>", self._on_resize)

        self.scrollbar = ctk.CTkScrollbar(
            self.frame,
            command=self.queue_box.yview,
            height=10,
            corner_radius=4,
        )
        self.scrollbar.grid(row=3, column=1, sticky="ns", padx=(6, 0))
        self.queue_box.configure(yscrollcommand=self.scrollbar.set)

        hint = "拖曳檔案、資料夾或 ZIP 到視窗"
        ctk.CTkLabel(
            self.frame,
            text=hint,
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            anchor="w",
        ).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(6, 0))

    # ------------------------------------------------------------------ data
    def refresh_listbox(self):
        self._items = list(self.app.qm.get_all())
        self._render_rows()
        self._update_summary()

    def _on_resize(self, event):
        if abs(event.width - self._last_width) < 8:
            return
        self._last_width = event.width
        if self._items:
            self._render_rows()

    def _render_rows(self):
        """Draw rows with the size column pinned to the right edge.

        The list is monospace, but filenames can contain CJK glyphs whose width
        is not one character cell. Padding is therefore computed in pixels via
        ``tkfont``; a filename is truncated by measured width, not by len().
        """
        self.queue_box.delete(0, tk.END)
        if not self._items:
            return
        width = self.queue_box.winfo_width()
        if width <= 1:
            width = 640
        size_px = self._mono.measure("000.0 MB") + 8
        prefix_px = self._mono.measure(" 000  ")
        for index, item in enumerate(self._items, start=1):
            prefix = f" {index:>2}  "
            size = item["size"]
            name = self._fit_name(item["name"], width - prefix_px - size_px - 16)
            used = self._mono.measure(prefix + name + size)
            pad = max(self._space_px, width - used - 8)
            spaces = max(1, round(pad / self._space_px))
            self.queue_box.insert(tk.END, f"{prefix}{name}{' ' * spaces}{size}")

    def _fit_name(self, name: str, max_px: int) -> str:
        if max_px <= 0:
            return ""
        if self._mono.measure(name) <= max_px:
            return name
        ellipsis = "..."
        budget = max_px - self._mono.measure(ellipsis)
        cut = name
        while cut and self._mono.measure(cut) > budget:
            cut = cut[:-1]
        return cut + ellipsis

    def _update_summary(self):
        items = self.app.qm.get_all()
        total = 0
        for item in items:
            try:
                total += os.path.getsize(item["src"])
            except OSError:
                pass
        size = total / (1024 * 1024)
        self.lbl_summary.configure(text=f"{len(items)} 檔 · {size:.1f} MB")

    def apply_theme(self):
        dark = ctk.get_appearance_mode() == "Dark"
        self.queue_box.configure(
            bg=ThemeConfig.COLOR_INPUT_DARK if dark else ThemeConfig.COLOR_INPUT_LIGHT,
            fg=ThemeConfig.COLOR_TEXT_BODY_DARK if dark else ThemeConfig.COLOR_TEXT_BODY_LIGHT,
            selectbackground=ThemeConfig.COLOR_ACCENT,
        )

    def highlight_current(self, index: int):
        self.queue_box.selection_clear(0, tk.END)
        if 0 <= index < self.queue_box.size():
            self.queue_box.selection_set(index)
            self.queue_box.activate(index)
            self.queue_box.see(index)

    def set_files(self, paths: list[str]):
        """Compatibility helper used by callers that have raw paths."""
        self.import_paths(paths)

    # -------------------------------------------------------------- importing
    def import_files_dialog(self):
        patterns = " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS) + " *.zip"
        files = filedialog.askopenfilenames(
            title="選擇要加入佇列的影音檔案",
            filetypes=[("支援的媒體與 ZIP", patterns), ("所有檔案", "*.*")],
        )
        if files:
            self.import_paths(list(files))

    def import_folder_dialog(self):
        folder = filedialog.askdirectory(title="選擇要掃描的資料夾")
        if folder:
            self.import_paths([folder])

    def import_paths(self, paths):
        recursive = bool(self.app.config.get("recursive"))
        added = 0
        for path in paths:
            path = path.strip().strip('"')
            if not path:
                continue
            if os.path.isdir(path):
                before = len(self.app.qm.get_all())
                self.app.qm.scan_directory(path, recursive)
                added += len(self.app.qm.get_all()) - before
            elif os.path.isfile(path):
                if self.app.qm.add(path):
                    added += 1
        self.refresh_listbox()
        self.app.engine_panel.log_message(
            f"已加入 {added} 個檔案，佇列共 {len(self.app.qm.get_all())} 個。\n"
        )
