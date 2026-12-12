import customtkinter as ctk

from theme import ThemeConfig
from ui.common import section


class TabAI:
    """Placeholder page. The AI engine is deliberately not wired yet."""

    def __init__(self, parent, app):
        self.app = app
        self.frame = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        self.frame.grid_columnconfigure(0, weight=1)
        self._build()

    def _build(self):
        planned = section(self.frame, self.app, "AI 引擎 · 尚未掛載")
        ctk.CTkLabel(
            planned,
            text="這一版仍是佔位頁，不會下載或載入任何模型。",
            font=ThemeConfig.FONT_BODY,
            text_color=self.app.text_body_color,
            justify="left",
            wraplength=300,
            anchor="w",
        ).pack(fill="x")
        for line in (
            "Demucs v4 — 音軌分離（人聲 / 伴奏）",
            "Whisper — 字幕自動生成",
            "Rembg — 背景去除",
        ):
            ctk.CTkLabel(
                planned,
                text=f"— {line}",
                font=ThemeConfig.FONT_SMALL,
                text_color=ThemeConfig.COLOR_INACTIVE,
                justify="left",
                wraplength=300,
                anchor="w",
            ).pack(fill="x", pady=(4, 0))

        note = section(self.frame, self.app, "為什麼不先做")
        ctk.CTkLabel(
            note,
            text=(
                "模型檔案大、需要額外依賴，而且輸出品質無法在沒有樣本的"
                "情況下驗證。先把轉檔與介面做到可交付，再接 AI。"
            ),
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            justify="left",
            wraplength=300,
            anchor="w",
        ).pack(fill="x")
