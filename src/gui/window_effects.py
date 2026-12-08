"""Windows acrylic glass for the MindShield window.

Dark mode paints the window black and asks Desktop Window Manager for an
acrylic backdrop, so the black areas become frosted glass while colored
cards stay solid. Light mode keeps an opaque frosted surface and only
restyles the title bar. Failures are ignored so the app still opens.
"""

from __future__ import annotations

import logging
import sys
from ctypes import POINTER, Structure, byref, c_int, pointer, sizeof, windll
from ctypes.wintypes import DWORD, HWND, ULONG

import customtkinter as ctk

from src.gui.theme import COLORS

logger = logging.getLogger(__name__)


class _AccentPolicy(Structure):
    _fields_ = [
        ("AccentState", DWORD),
        ("AccentFlags", DWORD),
        ("GradientColor", DWORD),
        ("AnimationId", DWORD),
    ]


class _CompositionAttribute(Structure):
    _fields_ = [
        ("Attribute", DWORD),
        ("Data", POINTER(_AccentPolicy)),
        ("SizeOfData", ULONG),
    ]


class _Margins(Structure):
    _fields_ = [
        ("cxLeftWidth", c_int),
        ("cxRightWidth", c_int),
        ("cyTopHeight", c_int),
        ("cyBottomHeight", c_int),
    ]


def _colorref(hex_color: str) -> int:
    value = hex_color.lstrip("#")
    red = int(value[0:2], 16)
    green = int(value[2:4], 16)
    blue = int(value[4:6], 16)
    return (blue << 16) | (green << 8) | red


def _window_handle(window: ctk.CTk | ctk.CTkToplevel) -> int | None:
    window.update_idletasks()
    windll.user32.GetParent.argtypes = [HWND]
    windll.user32.GetParent.restype = HWND
    child = int(window.winfo_id())
    parent = windll.user32.GetParent(HWND(child))
    return int(parent or child)


def _set_dwm_attribute(hwnd: int, attribute: int, value: int) -> None:
    payload = c_int(value)
    windll.dwmapi.DwmSetWindowAttribute(
        HWND(hwnd),
        DWORD(attribute),
        byref(payload),
        DWORD(sizeof(payload)),
    )


def _set_backdrop(hwnd: int, state: int, color: int | None) -> None:
    policy = _AccentPolicy()
    policy.AccentState = state
    if color is not None:
        policy.GradientColor = color
    data = _CompositionAttribute()
    data.Attribute = 30
    data.SizeOfData = sizeof(policy)
    data.Data = pointer(policy)
    windll.user32.SetWindowCompositionAttribute(HWND(hwnd), pointer(data))


def _extend_frame(hwnd: int, margin: int) -> None:
    margins = _Margins(margin, margin, margin, margin)
    windll.dwmapi.DwmExtendFrameIntoClientArea(HWND(hwnd), byref(margins))


def style_title_bar(window: ctk.CTk | ctk.CTkToplevel) -> None:
    """Match the title bar and window border to the active appearance."""
    if sys.platform != "win32":
        return
    dark = ctk.get_appearance_mode() == "Dark"
    caption = COLORS["app_background"][1 if dark else 0]
    title = COLORS["text_emphasis"][1 if dark else 0]
    border = COLORS["glass_border"][1 if dark else 0]
    try:
        hwnd = _window_handle(window)
        if hwnd is None:
            return
        _set_dwm_attribute(hwnd, 20, 1 if dark else 0)
        _set_dwm_attribute(hwnd, 35, _colorref(caption))
        _set_dwm_attribute(hwnd, 36, _colorref(title))
        _set_dwm_attribute(hwnd, 34, _colorref(border))
    except (OSError, AttributeError, ValueError, TypeError):
        logger.debug("Could not restyle the title bar", exc_info=True)


def apply_glass_material(window: ctk.CTk) -> None:
    """Keep the designed light or dark surface and restyle the title bar."""
    window.configure(fg_color=COLORS["app_background"])
    if sys.platform != "win32":
        return
    try:
        hwnd = _window_handle(window)
        if hwnd is None:
            return
        _set_backdrop(hwnd, 0, None)
        _extend_frame(hwnd, 0)
        style_title_bar(window)
    except (OSError, AttributeError, ValueError, TypeError):
        logger.debug("Could not restyle the window frame", exc_info=True)
