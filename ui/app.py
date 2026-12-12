import customtkinter as ctk
from tkinterdnd2 import *
import threading
import os
import shutil
from .theme import ThemeConfig
from .panels import QueuePanel, WavePanel, EnginePanel
from .tabs import TabBasic, TabAdvanced, TabSystem
from ..task_queue.queue_manager import QueueManager
from ..engine.ffmpeg_engine import FFmpegEngine
from ..config import ConfigManager


class UltraStationApp(ctk.CTk, DnDWrapper):
    def __init__(self):
        super().__init__()
        DnDWrapper.__init__(self)
        self.drop_target_register(DND_FILES)
        self.dnd_bind('<<Drop>>', self.handle_app_drop)

        self.title("Zienvert (Convert Ultra) - 影音轉換器")
        self.geometry("1400x900")
        ctk.set_appearance_mode("dark")

        self.config = ConfigManager()
        self.qm = QueueManager()
        self.engine = FFmpegEngine()
        self.is_processing = False
        self.cancel_requested = False
        self.output_folder = self.config.get("output_folder", os.path.join(os.getcwd(), "output"))

        self.grid_columnconfigure(1, weight=4)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- Sidebar ---
        self.sidebar = ctk.CTkFrame(self, corner_radius=0, fg_color=ThemeConfig.COLOR_SIDEBAR)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)

        ctk.CTkLabel(self.sidebar, text="Convert Ultra", font=ThemeConfig.FONT_TITLE).grid(row=0, column=0, padx=20, pady=(20, 10))
        ctk.CTkLabel(self.sidebar, text="v6.1.0", font=ThemeConfig.FONT_BODY).grid(row=1, column=0, padx=20, pady=(0, 20))

        self.btn_basic = ctk.CTkButton(self.sidebar, text="🎯 基礎轉換", command=lambda: self.tab_view.set("tab_basic"))
        self.btn_basic.grid(row=2, column=0, padx=20, pady=5)
        self.btn_adv = ctk.CTkButton(self.sidebar, text="⚙️ 進階設定", command=lambda: self.tab_view.set("tab_advanced"))
        self.btn_adv.grid(row=3, column=0, padx=20, pady=5)
        self.btn_sys = ctk.CTkButton(self.sidebar, text="🖥️ 系統", command=lambda: self.tab_view.set("tab_system"))
        self.btn_sys.grid(row=4, column=0, padx=20, pady=5)

        # --- Right Main Panel ---
        self.top_panel = ctk.CTkFrame(self)
        self.top_panel.grid(row=0, column=1, sticky="ew", padx=20, pady=(20, 10))
        self.top_panel.grid_columnconfigure(1, weight=1)

        self.queue_panel = QueuePanel(self.top_panel, self)
        self.queue_panel.grid(row=0, column=0, sticky="nsew", padx=10)

        self.wave_panel = WavePanel(self.top_panel)
        self.wave_panel.grid(row=0, column=1, sticky="nsew", padx=10)

        self.tab_view = ctk.CTkTabview(self)
        self.tab_view.grid(row=1, column=1, sticky="nsew", padx=20, pady=(10, 20))
        self.tab_view.add("tab_basic")
        self.tab_view.add("tab_advanced")
        self.tab_view.add("tab_system")
        self.tab_view.add("tab_ai")

        self.tab_basic = TabBasic(self.tab_view.tab("tab_basic"), self)
        self.tab_basic.pack(fill="both", expand=True)
        self.tab_adv = TabAdvanced(self.tab_view.tab("tab_advanced"))
        self.tab_adv.pack(fill="both", expand=True)
        self.tab_sys = TabSystem(self.tab_view.tab("tab_system"), self)
        self.tab_sys.pack(fill="both", expand=True)

        # AI Tab Placeholder
        ai_frame = self.tab_view.tab("tab_ai")
        ctk.CTkLabel(ai_frame, text="✨ AI 功能 (即將推出)").pack(pady=20)

        # Status Bar
        self.status_bar = ctk.CTkFrame(self, fg_color=ThemeConfig.COLOR_SIDEBAR)
        self.status_bar.grid(row=2, column=0, columnspan=2, sticky="ew", padx=20, pady=5)
        self.status_label = ctk.CTkLabel(self.status_bar, text="就緒...", font=ThemeConfig.FONT_SMALL)
        self.status_label.pack(side="left", padx=10)

    def handle_app_drop(self, event):
        """App-level DnD handler (always active)."""
        print(f"[App DnD] Received: {event.data}")
        paths = self._parse_tk_dnd(event.data)
        if paths:
            self.queue_panel.import_paths(paths)

    def _parse_tk_dnd(self, data):
        """Parses tkdnd data (handles curly braces for spaces)."""
        result = []
        i = 0
        while i < len(data):
            if data[i] == '{':
                end = data.find('}', i)
                if end != -1:
                    result.append(data[i+1:end])
                    i = end + 1
                else:
                    i += 1
            elif data[i] == ' ':
                i += 1
            else:
                end = data.find(' ', i)
                if end == -1:
                    result.append(data[i:])
                    break
                else:
                    result.append(data[i:end])
                    i = end + 1
        return [p.strip() for p in result if p.strip()]

    def clear_queue(self):
        if self.is_processing:
            from tkinter import messagebox
            messagebox.showwarning("無法清空", "引擎自動化中，請先終止任務！")
            return
        self.qm.clear()
        self.queue_panel.refresh_listbox()
        self.engine_panel.log_message("🧹 佇列已清空。\n")
        self.wave_panel.draw_empty("")

    def request_cancel(self):
        from tkinter import messagebox
        if self.is_processing and messagebox.askyesno("終止確認", "確定要中止所有自動化任務嗎？"):
            self.cancel_requested = True
            self.engine_panel.log_message("\n🛑 接收中止命令... 系統將安全退出...\n")
            self.engine_panel.progress_bar.configure(progress_color=ThemeConfig.COLOR_DANGER)
            self.engine_panel.btn_cancel.configure(fg_color=ThemeConfig.COLOR_DANGER)
            self.engine.terminate_current()

    def launch_workflow_thread(self):
        if self.is_processing: return
        if not self.qm.get_all():
            from tkinter import messagebox
            messagebox.showwarning("佇列為空", "請先匯入檔案！")
            return

        selected_formats = self.tab_basic.get_target_formats()
        if not selected_formats:
            from tkinter import messagebox
            messagebox.showwarning("設定出錯", "至少勾選一種目標格式！")
            return

        t_start_raw = self.tab_adv.ent_start.get().strip()
        t_end_raw = self.tab_adv.ent_end.get().strip()
        if self.tab_adv.sw_trim.get():
            if t_start_raw and self.engine.parse_time(t_start_raw) < 0:
                from tkinter import messagebox
                messagebox.showwarning("格式錯誤", "起始時間格式不符！請輸入秒數 (例如 15) 或 MM:SS (例如 01:20)")
                return
            if t_end_raw and self.engine.parse_time(t_end_raw) < 0:
                from tkinter import messagebox
                messagebox.showwarning("格式錯誤", "結束時間格式不符！請輸入秒數或 MM:SS")
                return
            if t_start_raw and t_end_raw and self.engine.parse_time(t_start_raw) >= self.engine.parse_time(t_end_raw):
                from tkinter import messagebox
                messagebox.showwarning("邏輯錯誤", "起始時間必須小於結束時間！")
                return

        gui_snapshot = {
            "recursive": self.config.get("recursive"),
            "target_formats": selected_formats,
            "sample_rate": self.tab_adv.cbo_sr.get(),
            "channels": self.tab_adv.cbo_ch.get(),
            "bitrate": self.tab_adv.cbo_br.get(),
            "norm": self.tab_adv.sw_norm.get(),
            "denoise": self.tab_adv.sw_denoise.get(),
            "volume": self.tab_adv.vol_slider.get(),
            "speed": self.tab_adv.speed_slider.get(),
            "trim": self.tab_adv.sw_trim.get(),
            "trim_start": t_start_raw,
            "trim_end": t_end_raw,
            "meta_title": self.tab_adv.meta_title.get().strip(),
            "meta_artist": self.tab_adv.meta_artist.get().strip(),
            "meta_album": self.tab_adv.meta_album.get().strip(),
            "zip_after": self.config.get("zip_after"),
            "delete_after": self.config.get("delete_after"),
            "output_folder": self.output_folder,
            **self.tab_basic.get_video_settings(),
        }

        self.cancel_requested = False
        self.is_processing = True
        self._set_ui_state(False)

        self.engine_panel.log_message("=" * 50 + "\n")
        self.engine_panel.log_message(f"🚀 啟動自動化引擎\n")
        self.engine_panel.log_message(f"   輸出：{gui_snapshot['output_folder']}\n")
        self.engine_panel.log_message(f"   遞迴：{'開啟' if gui_snapshot['recursive'] else '關閉'}\n")
        self.engine_panel.log_message("=" * 50 + "\n")

        thread = threading.Thread(target=self.run_automation_workflow, args=(gui_snapshot,), daemon=True)
        thread.start()

    def _set_ui_state(self, active: bool):
        state = "normal" if active else "disabled"
        self.queue_panel.btn_add.configure(state=state)
        self.queue_panel.btn_add_dir.configure(state=state)
        self.engine_panel.btn_launch.configure(state=state)

    def run_automation_workflow(self, settings):
        files = self.qm.get_all()
        if settings["recursive"]:
            all_files = []
            for item in files:
                if os.path.isfile(item):
                    all_files.append(item)
                elif os.path.isdir(item):
                    for root, _, fs in os.walk(item):
                        for f in fs:
                            full = os.path.join(root, f)
                            if self.engine.is_audio_file(full):
                                all_files.append(full)
            files = all_files
        else:
            files = [f for f in files if os.path.isfile(f)]

        self.queue_panel.set_files(files)
        total = len(files)
        success = 0

        import zipfile, time
        from tkinter import messagebox
        try:
            import send2trash
        except ImportError:
            send2trash = None

        for i, f in enumerate(files):
            if self.cancel_requested:
                self.engine_panel.log_message("🛑 已中止任務。\n")
                break

            self.queue_panel.highlight_current(i)
            self.engine_panel.log_message(f"\n--- [{i+1}/{total}] {os.path.basename(f)} ---\n")
            self.engine_panel.status_label.configure(text=f"處理中: {os.path.basename(f)}")

            def update_progress(pct, speed, eta):
                self.engine_panel.progress_bar.set(pct)
                self.engine_panel.progress_label.configure(text=f"{pct:.0f}%")
                if pct < 100:
                    self.engine_panel.log_message(f"\r   [進度 {pct:.1f}% | 速度 {speed:.1f}x | 剩餘 {eta:.0f}s]", end="")
                else:
                    self.engine_panel.log_message("\n")
                if self.wave_panel.is_live_mode:
                    self.after(0, self.wave_panel.clear_live)

            try:
                ok, msg = self.engine.convert(f, settings, progress_callback=update_progress)

                if ok:
                    success += 1
                    self.engine_panel.log_message(f"   ✅ 成功\n")
                    if send2trash and settings["delete_after"]:
                        send2trash.send2trash(f)
                        self.engine_panel.log_message(f"   🗑️ 原始檔案已移至垃圾桶\n")
                else:
                    self.engine_panel.log_message(f"   ❌ 失敗: {msg}\n")
            except Exception as e:
                self.engine_panel.log_message(f"   ❌ 錯誤: {e}\n")
            time.sleep(0.1)

        self.engine_panel.progress_bar.set(0)
        self.engine_panel.progress_label.configure(text="0%")

        if settings.get("zip_after") and success > 0:
            self.engine_panel.log_message("\n📦 正在打包為 ZIP...\n")
            zip_path = os.path.join(settings["output_folder"], "converted_output.zip")
            try:
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                    for item in os.listdir(settings["output_folder"]):
                        if item.endswith(".zip"): continue
                        full = os.path.join(settings["output_folder"], item)
                        if os.path.isfile(full):
                            zf.write(full, os.path.basename(full))
                self.engine_panel.log_message(f"   ✅ 打包完成: {zip_path}\n")
            except Exception as e:
                self.engine_panel.log_message(f"   ❌ 打包失敗: {e}\n")

        self.engine_panel.log_message(f"\n🎉 批次任務完成 ({success}/{total} 成功)\n")
        self.engine_panel.status_label.configure(text="任務完成" if not self.cancel_requested else "任務已中止")

        self.is_processing = False
        self.after(0, lambda: self._set_ui_state(True))
        self.after(0, lambda: self.queue_panel.highlight_current(-1))

        if success > 0:
            self.after(0, lambda: messagebox.showinfo("任務完成", f"成功轉換 {success} 個檔案！\n輸出位置: {settings['output_folder']}"))
