"""Zienvert desktop application (CustomTkinter).

Layout is deliberately flat: a left rail for navigation and workspace state, a
source table and waveform in the centre, an inspector on the right, and a
console strip at the bottom. Sections are separated by hairlines, not stacked
rounded cards.

The window is a thin coordinator:

* widgets collect values,
* ``ui.settings.build_settings`` turns them into the engine's plain dict,
* ``FFmpegEngine.run`` does the work on a background thread,
* every widget update goes back through ``after(0, ...)``.

No conversion logic lives here, and the engine never imports this module.
"""
from __future__ import annotations

import os
import threading
import traceback
from tkinter import filedialog, messagebox

import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD

from config import ConfigManager
from engine.ffmpeg_engine import FFmpegEngine
from task_queue.queue_manager import QueueManager
from theme import ThemeConfig
from ui.common import hairline, tool_button
from ui.panels import EnginePanel, QueuePanel, WavePanel
from ui.settings import build_settings, validate_trim
from ui.tabs import TabAdvanced, TabAI, TabBasic, TabSys
from version import __version__


PAGES = {
    "basic": (
        "格式與品質",
        "勾選輸出格式。影片選項只對含影像的來源生效；音訊來源會自動略過影片格式。",
    ),
    "advanced": (
        "音訊與剪輯",
        "重採樣、動態處理、時間剪輯與 ID3 標籤。留空或保留原始代表不動。",
    ),
    "system": (
        "系統",
        "自動化行為、FFmpeg 狀態與版本資訊。輸出資料夾在左側。",
    ),
    "ai": (
        "AI 引擎",
        "佔位頁。這一版不會下載或載入任何模型。",
    ),
}


class ZienvertApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        self.title(f"Zienvert (Convert Ultra) v{__version__}")
        self.geometry("1400x900")
        self.minsize(1120, 760)

        self.config = ConfigManager()
        mode = self.config.get("theme", "Dark")
        ctk.set_appearance_mode("light" if mode == "Light" else "dark")
        self.configure(fg_color=ThemeConfig.COLOR_BG)

        self.qm = QueueManager()
        self.engine = FFmpegEngine()
        try:
            self.ffmpeg_exe = self.engine.get_exe()
        except Exception:
            self.ffmpeg_exe = ""

        self.is_processing = False
        self.cancel_requested = False
        self.output_folder = self.config.get("output_folder", "") or ""
        self._ensure_output_folder()

        # Shared tokens. Tuples switch automatically with appearance mode.
        self.text_title_color = ThemeConfig.COLOR_TEXT_TITLE
        self.text_body_color = ThemeConfig.COLOR_TEXT_BODY
        self.muted_color = ThemeConfig.COLOR_INACTIVE
        self.line_color = ThemeConfig.COLOR_LINE

        self.current_page = "basic"
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._theme_buttons: dict[str, ctk.CTkButton] = {}
        self._pages: dict[str, ctk.CTkFrame] = {}

        self.root = self  # older code used app.root.after
        self._build_layout()
        self._setup_dnd()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        if self.ffmpeg_exe:
            self.engine_panel.log_message(f"FFmpeg: {self.ffmpeg_exe}\n")
        else:
            self.engine_panel.log_message("找不到 FFmpeg。GUI 可以開啟，但無法轉檔。\n")
            self.engine_panel.btn_launch.configure(state="disabled")
        self.engine_panel.log_message("匯入檔案後按「開始轉換」開始。\n")

    # ------------------------------------------------------------------ layout
    def _build_layout(self):
        self.grid_columnconfigure(0, weight=0, minsize=196)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()

        main = ctk.CTkFrame(self, fg_color=ThemeConfig.COLOR_CARD, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(16, 12))
        header.grid_columnconfigure(0, weight=1)

        self.page_title = ctk.CTkLabel(
            header,
            text="",
            font=ThemeConfig.FONT_TITLE_LARGE,
            text_color=self.text_title_color,
            anchor="w",
        )
        self.page_title.grid(row=0, column=0, sticky="w")

        self.status_label = ctk.CTkLabel(
            header,
            text="就緒",
            font=ThemeConfig.FONT_SMALL,
            text_color=self.muted_color,
            anchor="e",
        )
        self.status_label.grid(row=0, column=1, sticky="e", padx=(12, 0))

        self.page_subtitle = ctk.CTkLabel(
            header,
            text="",
            font=ThemeConfig.FONT_SMALL,
            text_color=self.muted_color,
            anchor="w",
            justify="left",
        )
        self.page_subtitle.grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 0))

        hairline(main).grid(row=1, column=0, sticky="ew", padx=24)

        workspace = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        workspace.grid(row=2, column=0, sticky="nsew", padx=24, pady=(14, 0))
        workspace.grid_rowconfigure(0, weight=1)
        workspace.grid_columnconfigure(0, weight=1)
        workspace.grid_columnconfigure(2, weight=0, minsize=352)

        queue_col = ctk.CTkFrame(workspace, fg_color="transparent", corner_radius=0)
        queue_col.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        queue_col.grid_columnconfigure(0, weight=1)
        queue_col.grid_rowconfigure(0, weight=1)

        self.queue_panel = QueuePanel(queue_col, self)
        self.queue_panel.frame.grid(row=0, column=0, sticky="nsew")

        hairline(queue_col).grid(row=1, column=0, sticky="ew", pady=(10, 10))

        self.wave_panel = WavePanel(queue_col, self)
        self.wave_panel.frame.grid(row=2, column=0, sticky="nsew")

        ctk.CTkFrame(
            workspace, width=1, fg_color=self.line_color, corner_radius=0
        ).grid(row=0, column=1, sticky="ns")

        inspector = ctk.CTkFrame(workspace, fg_color="transparent", corner_radius=0)
        inspector.grid(row=0, column=2, sticky="nsew", padx=(20, 0))
        inspector.grid_rowconfigure(0, weight=1)
        inspector.grid_columnconfigure(0, weight=1)

        self.inspector_body = ctk.CTkScrollableFrame(
            inspector,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_fg_color=ThemeConfig.COLOR_CARD,
            scrollbar_button_color=ThemeConfig.COLOR_LINE,
            scrollbar_button_hover_color=ThemeConfig.COLOR_INACTIVE,
        )
        self.inspector_body.grid(row=0, column=0, sticky="nsew")
        self.inspector_body.grid_columnconfigure(0, weight=1)

        self.tab_basic = TabBasic(self.inspector_body, self)
        self.tab_adv = TabAdvanced(self.inspector_body, self)
        self.tab_sys = TabSys(self.inspector_body, self)
        self.tab_ai = TabAI(self.inspector_body, self)
        self._pages = {
            "basic": self.tab_basic.frame,
            "advanced": self.tab_adv.frame,
            "system": self.tab_sys.frame,
            "ai": self.tab_ai.frame,
        }
        for page in self._pages.values():
            page.grid(row=0, column=0, sticky="nsew")
        self.show_page("basic")

        hairline(main).grid(row=3, column=0, sticky="ew", padx=24, pady=(14, 0))

        self.engine_panel = EnginePanel(main, self)
        self.engine_panel.frame.grid(
            row=4, column=0, sticky="ew", padx=24, pady=(12, 14)
        )
        self.queue_panel.apply_theme()

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, fg_color=ThemeConfig.COLOR_BG, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(5, weight=1)

        ctk.CTkLabel(
            sidebar,
            text="Zienvert",
            font=ThemeConfig.FONT_BRAND,
            text_color=self.text_title_color,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(20, 0))

        ctk.CTkLabel(
            sidebar,
            text=f"Convert Ultra · v{__version__}",
            font=ThemeConfig.FONT_SMALL,
            text_color=self.muted_color,
        ).grid(row=1, column=0, sticky="w", padx=20, pady=(0, 24))

        ctk.CTkLabel(
            sidebar,
            text="設定 · SETTINGS",
            font=ThemeConfig.FONT_LABEL,
            text_color=self.muted_color,
        ).grid(row=2, column=0, sticky="w", padx=20, pady=(0, 4))

        nav = ctk.CTkFrame(sidebar, fg_color="transparent", corner_radius=0)
        nav.grid(row=3, column=0, sticky="ew", padx=10)
        nav.grid_columnconfigure(0, weight=1)
        for row, (key, label) in enumerate(
            [
                ("basic", "格式與品質"),
                ("advanced", "音訊與剪輯"),
                ("system", "系統"),
                ("ai", "AI 引擎"),
            ]
        ):
            button = ctk.CTkButton(
                nav,
                text=label,
                anchor="w",
                height=32,
                corner_radius=4,
                fg_color="transparent",
                hover_color=ThemeConfig.COLOR_HOVER,
                text_color=self.muted_color,
                font=ThemeConfig.FONT_NAV,
                command=lambda k=key: self.show_page(k),
            )
            button.grid(row=row, column=0, sticky="ew", pady=1)
            self._nav_buttons[key] = button

        hairline(sidebar).grid(row=6, column=0, sticky="ew", padx=20, pady=(0, 12))

        ctk.CTkLabel(
            sidebar,
            text="輸出 · OUTPUT",
            font=ThemeConfig.FONT_LABEL,
            text_color=self.muted_color,
        ).grid(row=7, column=0, sticky="w", padx=20)

        self.lbl_output = ctk.CTkLabel(
            sidebar,
            text=self._output_hint(),
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            wraplength=160,
            justify="left",
            anchor="w",
        )
        self.lbl_output.grid(row=8, column=0, sticky="ew", padx=20, pady=(4, 8))

        output_actions = ctk.CTkFrame(sidebar, fg_color="transparent", corner_radius=0)
        output_actions.grid(row=9, column=0, sticky="ew", padx=20)
        tool_button(
            output_actions, "變更", self.choose_output_folder, self, width=52
        ).pack(side="left")
        tool_button(
            output_actions, "重設", self.reset_output_folder, self,
            kind="ghost", width=52,
        ).pack(side="left", padx=(6, 0))
        tool_button(
            output_actions, "開啟", self.open_output_folder, self,
            kind="ghost", width=52,
        ).pack(side="left", padx=(6, 0))

        hairline(sidebar).grid(row=10, column=0, sticky="ew", padx=20, pady=(14, 12))

        status_text = "● FFmpeg 就緒" if self.ffmpeg_exe else "● 找不到 FFmpeg"
        ctk.CTkLabel(
            sidebar,
            text=status_text,
            font=ThemeConfig.FONT_SMALL,
            text_color=(
                ThemeConfig.COLOR_SUCCESS if self.ffmpeg_exe else ThemeConfig.COLOR_DANGER
            ),
            anchor="w",
        ).grid(row=11, column=0, sticky="w", padx=20)

        theme_row = ctk.CTkFrame(sidebar, fg_color="transparent", corner_radius=0)
        theme_row.grid(row=12, column=0, sticky="ew", padx=20, pady=(8, 20))
        ctk.CTkLabel(
            theme_row,
            text="外觀",
            font=ThemeConfig.FONT_SMALL,
            text_color=self.muted_color,
        ).pack(side="left")
        for mode in ("Dark", "Light"):
            button = tool_button(
                theme_row,
                "深色" if mode == "Dark" else "淺色",
                lambda m=mode: self.toggle_theme(m),
                self,
                kind="ghost",
                width=44,
                height=24,
            )
            button.pack(side="left", padx=(6, 0))
            self._theme_buttons[mode] = button
        self._set_theme_buttons(self.config.get("theme", "Dark"))

    def _output_hint(self) -> str:
        if self.output_folder:
            return self.output_folder
        return "來源資料夾"

    # -------------------------------------------------------------------- pages
    def show_page(self, key: str):
        if key not in self._pages:
            return
        self.current_page = key
        for name, page in self._pages.items():
            if name == key:
                page.grid()
            else:
                page.grid_remove()
        title, subtitle = PAGES[key]
        self.page_title.configure(text=title)
        self.page_subtitle.configure(text=subtitle)
        for name, button in self._nav_buttons.items():
            active = name == key
            button.configure(
                fg_color=ThemeConfig.COLOR_NAV_ACTIVE if active else "transparent",
                text_color=ThemeConfig.COLOR_ACCENT if active else self.muted_color,
                font=ThemeConfig.FONT_NAV_ACTIVE if active else ThemeConfig.FONT_NAV,
            )

    # --------------------------------------------------------------------- DnD
    def _setup_dnd(self):
        try:
            self.TkdndVersion = TkinterDnD._require(self)
            self.drop_target_register(DND_FILES)
            self.dnd_bind("<<Drop>>", self.handle_drop)
            self.dnd_bind("<<DragEnter>>", self.handle_drag_enter)
            self.dnd_bind("<<DragLeave>>", self.handle_drag_leave)
            self._dnd_ok = True
        except Exception as exc:
            self._dnd_ok = False
            self.engine_panel.log_message(f"拖放功能停用: {exc}\n")

    def handle_drop(self, event):
        paths = self._parse_tk_dnd(event.data)
        if paths:
            self.queue_panel.import_paths(paths)

    def handle_drag_enter(self, _event):
        self.set_status("放開以加入佇列")

    def handle_drag_leave(self, _event):
        self.set_status("就緒")

    @staticmethod
    def _parse_tk_dnd(data: str) -> list[str]:
        result: list[str] = []
        i = 0
        while i < len(data):
            if data[i] == "{":
                end = data.find("}", i)
                if end != -1:
                    result.append(data[i + 1 : end])
                    i = end + 1
                else:
                    i += 1
            elif data[i] == " ":
                i += 1
            else:
                end = data.find(" ", i)
                if end == -1:
                    result.append(data[i:])
                    break
                result.append(data[i:end])
                i = end + 1
        return [p.strip() for p in result if p.strip()]

    # ------------------------------------------------------------------ actions
    def set_status(self, text: str):
        self.status_label.configure(text=text)

    def clear_queue(self):
        if self.is_processing:
            messagebox.showwarning("無法清空", "引擎正在執行，請先終止任務。")
            return
        self.qm.clear()
        self.queue_panel.refresh_listbox()
        self.wave_panel.draw_empty("選擇佇列中的檔案以預覽波形")
        self.engine_panel.log_message("佇列已清空。\n")
        self.set_status("佇列已清空")

    def request_cancel(self):
        if not self.is_processing:
            return
        if messagebox.askyesno("終止確認", "確定要中止目前的自動化任務嗎？"):
            self.cancel_requested = True
            self.engine_panel.log_message("收到中止命令，正在安全結束目前檔案...\n")
            self.engine_panel.set_status("正在中止...")
            self.engine.terminate_current()

    # ------------------------------------------------------------------ output
    def choose_output_folder(self):
        folder = filedialog.askdirectory(title="選擇輸出資料夾")
        if folder:
            self.output_folder = folder
            self.config.update("output_folder", folder)
            self.lbl_output.configure(
                text=self._output_hint(), text_color=ThemeConfig.COLOR_SUCCESS
            )
            self.set_status(f"輸出資料夾: {folder}")

    def reset_output_folder(self):
        self.output_folder = ""
        self.config.update("output_folder", "")
        self.lbl_output.configure(
            text=self._output_hint(), text_color=ThemeConfig.COLOR_INACTIVE
        )
        self.set_status("輸出資料夾已重設為來源資料夾")

    def open_output_folder(self):
        folder = self.output_folder
        if not folder:
            messagebox.showinfo("輸出位置", "目前設定為輸出到來源檔案所在資料夾。")
            return
        try:
            if os.name == "nt":
                os.startfile(folder)  # type: ignore[attr-defined]
            else:
                messagebox.showinfo("輸出位置", folder)
        except OSError as exc:
            messagebox.showwarning("無法開啟", str(exc))

    # ------------------------------------------------------------------- theme
    def toggle_theme(self, value: str):
        mode = "Light" if str(value).startswith("Light") else "Dark"
        ctk.set_appearance_mode(mode.lower())
        self.config.update("theme", mode)
        self._set_theme_buttons(mode)
        self.queue_panel.apply_theme()
        self.after(50, self.wave_panel.redraw_theme)
        self.set_status(f"主題已切換為{mode}")

    def _set_theme_buttons(self, mode: str):
        for name, button in self._theme_buttons.items():
            active = name == mode
            button.configure(
                fg_color=ThemeConfig.COLOR_NAV_ACTIVE if active else "transparent",
                text_color=ThemeConfig.COLOR_ACCENT if active else self.muted_color,
            )

    # --------------------------------------------------------------- conversion
    def launch_workflow_thread(self):
        if self.is_processing:
            return
        if not self.ffmpeg_exe:
            messagebox.showerror("缺少 FFmpeg", "找不到 FFmpeg，無法轉檔。")
            return
        if not self.qm.get_all():
            messagebox.showwarning("佇列為空", "請先匯入檔案。")
            return

        selected_formats = self.tab_basic.get_target_formats()
        if not selected_formats:
            messagebox.showwarning("設定出錯", "至少勾選一種目標格式。")
            return

        trim_enabled = bool(self.tab_adv.sw_trim.get())
        trim_start = self.tab_adv.ent_start.get().strip()
        trim_end = self.tab_adv.ent_end.get().strip()
        error = validate_trim(trim_enabled, trim_start, trim_end, self.engine.parse_time)
        if error:
            messagebox.showwarning("時間設定錯誤", error)
            return

        if self.output_folder:
            try:
                os.makedirs(self.output_folder, exist_ok=True)
            except OSError as exc:
                messagebox.showerror("輸出資料夾無效", str(exc))
                return

        settings = build_settings(
            target_formats=selected_formats,
            sample_rate=self.tab_adv.cbo_sr.get(),
            channels=self.tab_adv.cbo_ch.get(),
            bitrate=self.tab_adv.cbo_br.get(),
            norm=bool(self.tab_adv.sw_norm.get()),
            denoise=bool(self.tab_adv.sw_denoise.get()),
            volume=float(self.tab_adv.vol_slider.get()),
            speed=float(self.tab_adv.speed_slider.get()),
            trim=trim_enabled,
            trim_start=trim_start,
            trim_end=trim_end,
            meta_title=self.tab_adv.meta_title.get(),
            meta_artist=self.tab_adv.meta_artist.get(),
            meta_album=self.tab_adv.meta_album.get(),
            **self.tab_basic.get_video_settings(),
            recursive=bool(self.config.get("recursive")),
            zip_after=bool(self.config.get("zip_after")),
            delete_after=bool(self.config.get("delete_after")),
            output_folder=self.output_folder,
        )

        self.cancel_requested = False
        self.is_processing = True
        self._set_ui_state(False)
        self.engine_panel.reset_progress()
        self.engine_panel.log_message("=" * 48 + "\n")
        self.engine_panel.log_message("啟動轉換\n")
        self.engine_panel.log_message(
            f"輸出：{settings['output_folder'] or '來源資料夾'}\n"
        )
        self.engine_panel.log_message(f"格式：{', '.join(selected_formats)}\n")
        self.engine_panel.log_message("=" * 48 + "\n")
        self.set_status("轉檔中...")

        thread = threading.Thread(
            target=self.run_automation_workflow, args=(settings,), daemon=True
        )
        thread.start()

    def run_automation_workflow(self, settings: dict):
        files = list(self.qm.get_all())
        total = len(files)

        def progress_callback(overall_idx, text):
            self.after(0, self.engine_panel.set_progress, overall_idx, text)

        def log_callback(message):
            self.after(0, self.engine_panel.log_message, message)

        try:
            stats = self.engine.run(
                files,
                settings,
                progress_callback,
                log_callback,
                lambda: self.cancel_requested,
            )
        except Exception:
            detail = traceback.format_exc()
            self.after(0, self.engine_panel.log_message, f"未預期錯誤:\n{detail}\n")
            stats = {"ok": 0, "failed": total, "outputs": [], "cancelled": self.cancel_requested}
        self.after(0, self._finish_workflow, stats, total)

    def _finish_workflow(self, stats: dict, total: int):
        self.is_processing = False
        self._set_ui_state(True)

        ok = int(stats.get("ok", 0))
        failed = int(stats.get("failed", 0))
        skipped = int(stats.get("skipped", 0))
        cancelled = bool(stats.get("cancelled", False))

        self.engine_panel.set_progress(1.0 if ok else 0.0)
        if cancelled:
            self.engine_panel.set_status("任務已中止")
            self.set_status("任務已中止")
        elif failed:
            self.engine_panel.set_status("完成，但有失敗")
            self.set_status("完成，但有失敗")
        elif ok:
            self.engine_panel.set_status("任務完成")
            self.set_status("任務完成")
        else:
            self.engine_panel.set_status("沒有產生輸出")
            self.set_status("沒有產生輸出")

        summary = f"\n任務結束：{ok} 成功 / {failed} 失敗"
        if skipped:
            summary += f" / {skipped} 略過"
        summary += f"（共 {total} 個來源）\n"
        self.engine_panel.log_message(summary)

        if cancelled:
            messagebox.showinfo("任務已中止", f"已中止。\n已完成 {ok} 個輸出。")
        elif failed:
            messagebox.showwarning(
                "部分失敗",
                f"{ok} 成功、{failed} 失敗。\n請查看下方日誌了解原因。",
            )
        elif ok:
            messagebox.showinfo("任務完成", f"成功產生 {ok} 個輸出。")
        else:
            messagebox.showwarning(
                "沒有輸出",
                "沒有任何檔案被轉換。\n"
                "若只勾選影片格式，請確認來源含有影像；音訊來源會自動略過影片格式。",
            )

    def _set_ui_state(self, active: bool):
        state = "normal" if active else "disabled"
        self.queue_panel.btn_add.configure(state=state)
        self.queue_panel.btn_add_dir.configure(state=state)
        self.engine_panel.set_busy(not active)

    # -------------------------------------------------------------------- misc
    def _ensure_output_folder(self):
        if not self.output_folder:
            return
        try:
            os.makedirs(self.output_folder, exist_ok=True)
        except OSError:
            self.output_folder = ""
            self.config.update("output_folder", "")

    def on_close(self):
        if self.is_processing:
            if not messagebox.askyesno("結束程式", "轉檔仍在進行，確定要中止並關閉嗎？"):
                return
            self.cancel_requested = True
            self.engine.terminate_current()
        self.destroy()


def launch_gui():
    app = ZienvertApp()
    app.mainloop()
