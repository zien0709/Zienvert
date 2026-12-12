"""Small shared widgets for the flat inspector layout.

The beta UI deliberately avoids stacking rounded cards. Sections are separated
by a label and a 1px rule; only real input surfaces (entries, lists, the log)
receive a filled background. These helpers keep that vocabulary identical on
every page.
"""
from __future__ import annotations

import customtkinter as ctk

from theme import ThemeConfig


def hairline(parent, width: int = 1, vertical: bool = False) -> ctk.CTkFrame:
    """A 1px rule used instead of borders around containers."""
    if vertical:
        return ctk.CTkFrame(
            parent, width=width, fg_color=ThemeConfig.COLOR_LINE, corner_radius=0
        )
    return ctk.CTkFrame(
        parent, height=width, fg_color=ThemeConfig.COLOR_LINE, corner_radius=0
    )


def section(parent, app, title: str) -> ctk.CTkFrame:
    """Label + rule + body. Returns the body frame to fill with controls."""
    wrapper = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
    wrapper.pack(fill="x", pady=(0, 18))
    ctk.CTkLabel(
        wrapper,
        text=title,
        font=ThemeConfig.FONT_LABEL,
        text_color=ThemeConfig.COLOR_INACTIVE,
        anchor="w",
    ).pack(fill="x")
    hairline(wrapper).pack(fill="x", pady=(6, 12))
    body = ctk.CTkFrame(wrapper, fg_color="transparent", corner_radius=0)
    body.pack(fill="x")
    return body


def field_label(parent, text: str, app) -> ctk.CTkLabel:
    return ctk.CTkLabel(
        parent,
        text=text,
        font=ThemeConfig.FONT_SMALL,
        text_color=ThemeConfig.COLOR_INACTIVE,
        anchor="w",
    )


def entry(parent, app, placeholder: str = "", width: int | None = None) -> ctk.CTkEntry:
    widget = ctk.CTkEntry(
        parent,
        placeholder_text=placeholder,
        font=ThemeConfig.FONT_BODY,
        height=28,
        corner_radius=4,
        border_width=1,
        border_color=ThemeConfig.COLOR_LINE,
        fg_color=ThemeConfig.COLOR_INPUT,
        text_color=app.text_body_color,
    )
    if width is not None:
        widget.configure(width=width)
    return widget


def combobox(parent, app, values, width: int | None = None) -> ctk.CTkComboBox:
    widget = ctk.CTkComboBox(
        parent,
        values=values,
        font=ThemeConfig.FONT_BODY,
        height=28,
        corner_radius=4,
        border_width=1,
        border_color=ThemeConfig.COLOR_LINE,
        fg_color=ThemeConfig.COLOR_INPUT,
        text_color=app.text_body_color,
        button_color=ThemeConfig.COLOR_SURFACE,
        button_hover_color=ThemeConfig.COLOR_HOVER,
        dropdown_fg_color=ThemeConfig.COLOR_SURFACE,
        dropdown_text_color=app.text_body_color,
    )
    if width is not None:
        widget.configure(width=width)
    return widget


def checkbox(parent, app, text: str, selected: bool = False) -> ctk.CTkCheckBox:
    widget = ctk.CTkCheckBox(
        parent,
        text=text,
        font=ThemeConfig.FONT_BODY,
        text_color=app.text_body_color,
        fg_color=ThemeConfig.COLOR_ACCENT,
        hover_color=ThemeConfig.COLOR_ACCENT,
        border_color=ThemeConfig.COLOR_INACTIVE,
        corner_radius=3,
        checkbox_width=16,
        checkbox_height=16,
    )
    if selected:
        widget.select()
    return widget


def switch(parent, app, text: str, command=None) -> ctk.CTkSwitch:
    return ctk.CTkSwitch(
        parent,
        text=text,
        font=ThemeConfig.FONT_BODY,
        text_color=app.text_body_color,
        fg_color=ThemeConfig.COLOR_LINE,
        progress_color=ThemeConfig.COLOR_ACCENT,
        button_color=("#ffffff", "#cfd6e0"),
        button_hover_color=("#f1f5f9", "#e2e8f0"),
        command=command,
    )


def tool_button(
    parent,
    text: str,
    command,
    app,
    *,
    kind: str = "solid",
    width: int | None = None,
    height: int = 26,
):
    """Compact action button. ``kind`` is solid, ghost, accent or danger."""
    if kind == "accent":
        fg, hover, text_color = (
            ThemeConfig.COLOR_ACCENT,
            "#1d4ed8",
            "#ffffff",
        )
    elif kind == "ghost":
        fg, hover, text_color = (
            "transparent",
            ThemeConfig.COLOR_HOVER,
            ThemeConfig.COLOR_INACTIVE,
        )
    elif kind == "danger":
        fg, hover, text_color = (
            "transparent",
            ThemeConfig.COLOR_HOVER,
            ThemeConfig.COLOR_DANGER,
        )
    else:
        fg, hover, text_color = (
            ThemeConfig.COLOR_SURFACE,
            ThemeConfig.COLOR_HOVER,
            app.text_body_color,
        )
    widget = ctk.CTkButton(
        parent,
        text=text,
        command=command,
        font=ThemeConfig.FONT_SMALL,
        height=height,
        corner_radius=4,
        fg_color=fg,
        hover_color=hover,
        text_color=text_color,
    )
    if width is not None:
        widget.configure(width=width)
    return widget
