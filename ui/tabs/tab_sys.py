import customtkinter as ctk

from theme import ThemeConfig
from ui.common import section, switch


class TabSys:
    """Automation switches, FFmpeg status, and about. Output folder lives in the rail."""

    def __init__(self, parent, app):
        self.app = app
        self.frame = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        self.frame.grid_columnconfigure(0, weight=1)
        self._build()

    def _build(self):
        auto = section(self.frame, self.app, "自動化 · AUTOMATION")
        self.sw_recursive = switch(
            auto,
            self.app,
            "匯入資料夾時包含子資料夾",
            command=lambda: self.app.config.update(
                "recursive", self.sw_recursive.get()
            ),
        )
        if self.app.config.get("recursive"):
            self.sw_recursive.select()
        self.sw_recursive.pack(anchor="w", pady=3)

        self.sw_zip = switch(
            auto,
            self.app,
            "轉檔後自動打包 .zip",
            command=lambda: self.app.config.update("zip_after", self.sw_zip.get()),
        )
        if self.app.config.get("zip_after"):
            self.sw_zip.select()
        self.sw_zip.pack(anchor="w", pady=3)

        self.sw_delete = switch(
            auto,
            self.app,
            "成功後把原始檔移到資源回收桶",
            command=lambda: self.app.config.update(
                "delete_after", self.sw_delete.get()
            ),
        )
        if self.app.config.get("delete_after"):
            self.sw_delete.select()
        self.sw_delete.pack(anchor="w", pady=3)

        ctk.CTkLabel(
            auto,
            text="刪除只會使用資源回收桶；若系統缺少 send2trash，原始檔會保留。",
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            justify="left",
            wraplength=300,
            anchor="w",
        ).pack(fill="x", pady=(6, 0))

        ffmpeg = section(self.frame, self.app, "FFmpeg · ENGINE")
        ctk.CTkLabel(
            ffmpeg,
            text=self.app.ffmpeg_exe or "找不到 FFmpeg",
            font=ThemeConfig.FONT_MONO_SMALL,
            text_color=self.app.text_body_color,
            justify="left",
            wraplength=300,
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            ffmpeg,
            text="由 imageio-ffmpeg 提供；版本在安裝時固定。只用軟體編碼器。",
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            justify="left",
            wraplength=300,
            anchor="w",
        ).pack(fill="x", pady=(6, 0))

        about = section(self.frame, self.app, "關於 · ABOUT")
        ctk.CTkLabel(
            about,
            text=f"Zienvert (Convert Ultra) v{self._version()}",
            font=ThemeConfig.FONT_BODY,
            text_color=self.app.text_body_color,
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            about,
            text=(
                "批次影音轉換器。每個轉換都是讀一個檔案、寫一個檔案，不做即時串流。\n"
                "GUI 與 CLI 共用同一份 settings dict 與 FFmpegEngine。"
            ),
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            justify="left",
            wraplength=300,
            anchor="w",
        ).pack(fill="x", pady=(6, 0))

    @staticmethod
    def _version() -> str:
        from version import __version__

        return __version__
