# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""Tela de carregamento nativa Win32 (GDI + DWM Windows 11) para atalhos diretos (--launch).

Abre em ~15 ms sem carregar pythonnet, .NET CLR ou Edge WebView2, respeita o tema
ativo (Claro/Escuro/Sakura/etc.), DPI e cantos arredondados nativos do Windows 11.
"""

import ctypes
from ctypes import wintypes
import math
import time

import mcnx_ui_kit

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32

WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000

CS_HREDRAW = 0x0002
CS_VREDRAW = 0x0001
CS_DROPSHADOW = 0x00020000

WM_DESTROY = 0x0002
WM_PAINT = 0x000F
WM_CLOSE = 0x0010
WM_ERASEBKGND = 0x0014
WM_NCHITTEST = 0x0084
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_TIMER = 0x0113
WM_APP_SYNC = 0x8001

HTCLIENT = 1
HTCAPTION = 2

SW_SHOWNOACTIVATE = 4
SWP_NOACTIVATE = 0x0010
SWP_NOZORDER = 0x0004
SWP_NOMOVE = 0x0002

TRANSPARENT = 1
CLEARTYPE_QUALITY = 5
DT_LEFT = 0x00000000
DT_CENTER = 0x00000001
DT_VCENTER = 0x00000004
DT_WORDBREAK = 0x00000010
DT_SINGLELINE = 0x00000020
DT_END_ELLIPSIS = 0x00008000

SRCCOPY = 0x00CC0020
PS_SOLID = 0
PS_NULL = 5
IDC_ARROW = 32512
IDC_HAND = 32649

TIMER_ANIM = 1
_CLASS_REGISTERED = False
_CLASS_NAME = "MCNXNativeSplashWnd"


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [
        ("hdc", wintypes.HDC),
        ("fErase", wintypes.BOOL),
        ("rcPaint", RECT),
        ("fRestore", wintypes.BOOL),
        ("fIncUpdate", wintypes.BOOL),
        ("rgbReserved", ctypes.c_byte * 32),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", POINT),
    ]


WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = ctypes.c_ssize_t
user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
user32.RegisterClassExW.restype = wintypes.ATOM
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
]
user32.CreateWindowExW.restype = wintypes.HWND
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL
user32.LoadCursorW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
user32.LoadCursorW.restype = wintypes.HANDLE
user32.SetCursor.argtypes = [wintypes.HANDLE]
user32.SetCursor.restype = wintypes.HANDLE
user32.BeginPaint.argtypes = [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]
user32.BeginPaint.restype = wintypes.HDC
user32.EndPaint.argtypes = [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]
user32.EndPaint.restype = wintypes.BOOL
user32.FillRect.argtypes = [wintypes.HDC, ctypes.POINTER(RECT), wintypes.HBRUSH]
user32.DrawTextW.argtypes = [wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(RECT), wintypes.UINT]
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
user32.ScreenToClient.argtypes = [wintypes.HWND, ctypes.POINTER(POINT)]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.InvalidateRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT), wintypes.BOOL]
user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, wintypes.LPVOID]
user32.KillTimer.argtypes = [wintypes.HWND, ctypes.c_size_t]
user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
user32.DestroyWindow.argtypes = [wintypes.HWND]

gdi32.CreateSolidBrush.argtypes = [wintypes.DWORD]
gdi32.CreateSolidBrush.restype = wintypes.HBRUSH
gdi32.CreatePen.argtypes = [ctypes.c_int, ctypes.c_int, wintypes.DWORD]
gdi32.CreatePen.restype = wintypes.HPEN
gdi32.CreateFontW.argtypes = [
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
    wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.LPCWSTR,
]
gdi32.CreateFontW.restype = wintypes.HFONT
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.DeleteDC.argtypes = [wintypes.HDC]
gdi32.RoundRect.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
gdi32.BitBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
gdi32.SetBkMode.argtypes = [wintypes.HDC, ctypes.c_int]
gdi32.SetTextColor.argtypes = [wintypes.HDC, wintypes.DWORD]


def _hex_bgr(hex_str, fallback=0x1C1C22):
    val = mcnx_ui_kit._hex_to_colorref(hex_str)
    return int(val) if val is not None else fallback


def _blend_bgr(c1, c2, t):
    r1, g1, b1 = c1 & 0xFF, (c1 >> 8) & 0xFF, (c1 >> 16) & 0xFF
    r2, g2, b2 = c2 & 0xFF, (c2 >> 8) & 0xFF, (c2 >> 16) & 0xFF
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return (b << 16) | (g << 8) | r


def _pt_in_rect(x, y, rc):
    return rc is not None and rc[0] <= x <= rc[2] and rc[1] <= y <= rc[3]


_INSTANCES = {}


@WNDPROC
def _global_wndproc(hwnd, msg, wparam, lparam):
    inst = _INSTANCES.get(int(hwnd))
    if inst is not None:
        res = inst._handle_msg(hwnd, msg, wparam, lparam)
        if res is not None:
            return res
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


class NativeSplashWindow:
    """Card nativo Win32 compativel com a interface de janela esperada por _SplashBridge."""

    def __init__(self, bridge, theme, width=360, height=108):
        self._bridge = bridge
        self._theme = dict(theme or {})
        self._dpi = float(mcnx_ui_kit.system_dpi_scale() or 1.0)
        self._w_dip = int(width)
        self._h_dip = int(height)
        self._target_w = int(round(self._w_dip * self._dpi))
        self._target_h = int(round(self._h_dip * self._dpi))
        self._hwnd = None
        self._closed = False
        self._phase = 0.0
        self._last_tick = time.monotonic()
        self._hover = None
        self._rc_close = None
        self._rc_retry = None
        self._rc_open = None
        self._fonts = {}
        self._cur_arrow = user32.LoadCursorW(None, ctypes.cast(IDC_ARROW, wintypes.LPCWSTR))
        self._cur_hand = user32.LoadCursorW(None, ctypes.cast(IDC_HAND, wintypes.LPCWSTR))

        dark = bool(self._theme.get("dark", True))
        self._c_bg = _hex_bgr(self._theme.get("bg") or ("#18181D" if dark else "#F5F5F7"))
        self._c_surface = _hex_bgr(self._theme.get("surface") or ("#23232A" if dark else "#FFFFFF"))
        self._c_accent = _hex_bgr(self._theme.get("accent") or "#0A84FF")
        self._c_text = _hex_bgr(self._theme.get("text") or ("#F5F5F7" if dark else "#1D1D1F"))
        self._c_sub = _hex_bgr(self._theme.get("sub") or ("#9898A2" if dark else "#5C5C66"))
        self._c_border = _hex_bgr("#2F2F38" if dark else "#D0D0D8")
        self._c_track = _blend_bgr(self._c_bg, self._c_text, 0.14)
        self._c_hover = _blend_bgr(self._c_bg, self._c_text, 0.12)
        self._c_err = _hex_bgr("#FF453A" if dark else "#D70015")
        self._c_amber = _hex_bgr("#FF9F0A" if dark else "#B25000")
        self._c_green = _hex_bgr("#30D158" if dark else "#1B8A3A")

    def _s(self, dip):
        return int(round(dip * self._dpi))

    def _make_fonts(self):
        def _mk(pt, weight):
            h = -int(round(pt * self._dpi * 96.0 / 72.0))
            return gdi32.CreateFontW(
                h, 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, CLEARTYPE_QUALITY, 0, "Segoe UI"
            )
        self._fonts = {
            "title": _mk(10.5, 700),
            "pill": _mk(8.0, 600),
            "status": _mk(9.0, 400),
            "small": _mk(8.5, 400),
            "btn": _mk(8.8, 600),
        }

    def _free_fonts(self):
        for f in self._fonts.values():
            try:
                gdi32.DeleteObject(f)
            except Exception:
                pass
        self._fonts.clear()

    # ---- API compativel com _SplashBridge (chamavel de qualquer thread) ----
    def evaluate_js(self, _code):
        hwnd = self._hwnd
        if hwnd and not self._closed:
            user32.PostMessageW(hwnd, WM_APP_SYNC, 0, 0)

    def resize(self, width, height):
        self._w_dip = int(width)
        self._h_dip = int(height)
        self._target_w = int(round(self._w_dip * self._dpi))
        self._target_h = int(round(self._h_dip * self._dpi))
        hwnd = self._hwnd
        if hwnd and not self._closed:
            user32.PostMessageW(hwnd, WM_APP_SYNC, 1, 0)

    def destroy(self):
        hwnd = self._hwnd
        if hwnd and not self._closed:
            self._closed = True
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

    # ---- Criacao e loop Win32 ----
    def show_and_run(self, on_ready=None):
        global _CLASS_REGISTERED
        hinst = kernel32.GetModuleHandleW(None)
        if not _CLASS_REGISTERED:
            wc = WNDCLASSEXW()
            wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
            wc.style = CS_HREDRAW | CS_VREDRAW | CS_DROPSHADOW
            wc.lpfnWndProc = _global_wndproc
            wc.hInstance = hinst
            wc.hCursor = self._cur_arrow
            wc.lpszClassName = _CLASS_NAME
            user32.RegisterClassExW(ctypes.byref(wc))
            _CLASS_REGISTERED = True

        area = mcnx_ui_kit.primary_work_area()
        w_px, h_px = self._target_w, self._target_h
        px = int(area["x"]) + max(0, (int(area["w"]) - w_px) // 2)
        py = int(area["y"]) + max(0, (int(area["h"]) - h_px) // 2)

        hwnd = user32.CreateWindowExW(
            WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            _CLASS_NAME,
            "MCNX",
            WS_POPUP | WS_VISIBLE,
            px, py, w_px, h_px,
            None, None, hinst, None,
        )
        if not hwnd:
            return False
        self._hwnd = hwnd
        _INSTANCES[int(hwnd)] = self
        self._make_fonts()
        dark = bool(self._theme.get("dark", True))
        mcnx_ui_kit.apply_windows_chrome_hwnd(
            int(hwnd),
            border_hex="#2F2F38" if dark else "#D0D0D8",
            corner_pref=2,
            dark=dark,
        )
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
        user32.UpdateWindow(hwnd)
        # Timer 30fps suave para barra indeterminada (desativado em reduced_motion)
        if not self._bridge.get_status().get("reduced_motion"):
            user32.SetTimer(hwnd, TIMER_ANIM, 33, None)

        if callable(on_ready):
            on_ready()

        msg = MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

        self._free_fonts()
        _INSTANCES.pop(int(hwnd), None)
        self._hwnd = None
        return True

    def _apply_pending_size(self, hwnd):
        rc = RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rc))
        cur_w = rc.right - rc.left
        cur_h = rc.bottom - rc.top
        if cur_w != self._target_w or cur_h != self._target_h:
            area = mcnx_ui_kit.primary_work_area()
            px = int(area["x"]) + max(0, (int(area["w"]) - self._target_w) // 2)
            py = int(area["y"]) + max(0, (int(area["h"]) - self._target_h) // 2)
            user32.SetWindowPos(
                hwnd, None, px, py, self._target_w, self._target_h,
                SWP_NOZORDER | SWP_NOACTIVATE,
            )

    def _hit_target(self, x, y):
        if _pt_in_rect(x, y, self._rc_close):
            return "close"
        if _pt_in_rect(x, y, self._rc_retry):
            return "retry"
        if _pt_in_rect(x, y, self._rc_open):
            return "open"
        return None

    def _handle_msg(self, hwnd, msg, wparam, lparam):
        if msg == WM_ERASEBKGND:
            return 1
        if msg == WM_APP_SYNC:
            if wparam == 1:
                self._apply_pending_size(hwnd)
            user32.InvalidateRect(hwnd, None, False)
            return 0
        if msg == WM_TIMER and wparam == TIMER_ANIM:
            now = time.monotonic()
            dt = min(0.08, now - self._last_tick)
            self._last_tick = now
            st = self._bridge.get_status()
            if st.get("running") and st.get("mode") == "indeterminate" and not st.get("error"):
                self._phase = (self._phase + dt * 1.15) % 1.0
                user32.InvalidateRect(hwnd, None, False)
            return 0
        if msg == WM_NCHITTEST:
            x = ctypes.c_short(lparam & 0xFFFF).value
            y = ctypes.c_short((lparam >> 16) & 0xFFFF).value
            pt = POINT(x, y)
            user32.ScreenToClient(hwnd, ctypes.byref(pt))
            if self._hit_target(pt.x, pt.y) is not None:
                return HTCLIENT
            return HTCAPTION
        if msg == WM_MOUSEMOVE:
            x = ctypes.c_short(lparam & 0xFFFF).value
            y = ctypes.c_short((lparam >> 16) & 0xFFFF).value
            hit = self._hit_target(x, y)
            user32.SetCursor(self._cur_hand if hit else self._cur_arrow)
            if hit != self._hover:
                self._hover = hit
                user32.InvalidateRect(hwnd, None, False)
            return 0
        if msg == WM_LBUTTONUP:
            x = ctypes.c_short(lparam & 0xFFFF).value
            y = ctypes.c_short((lparam >> 16) & 0xFFFF).value
            hit = self._hit_target(x, y)
            if hit == "close":
                self._bridge.cancel()
            elif hit == "retry":
                self._bridge.retry()
            elif hit == "open":
                self._bridge.open_launcher()
            return 0
        if msg == WM_PAINT:
            self._paint(hwnd)
            return 0
        if msg == WM_CLOSE:
            self._closed = True
            if not self._bridge.get_status().get("done"):
                self._bridge._cancelled.set()
            user32.KillTimer(hwnd, TIMER_ANIM)
            user32.DestroyWindow(hwnd)
            return 0
        if msg == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
        return None

    def _fill_round(self, dc, x1, y1, x2, y2, radius, fill_col, border_col=None):
        br = gdi32.CreateSolidBrush(fill_col)
        pen = gdi32.CreatePen(PS_SOLID if border_col is not None else PS_NULL, 1, border_col or 0)
        old_b = gdi32.SelectObject(dc, br)
        old_p = gdi32.SelectObject(dc, pen)
        gdi32.RoundRect(dc, int(x1), int(y1), int(x2), int(y2), int(radius), int(radius))
        gdi32.SelectObject(dc, old_b)
        gdi32.SelectObject(dc, old_p)
        gdi32.DeleteObject(br)
        gdi32.DeleteObject(pen)

    def _draw_text(self, dc, text, rc_tuple, font_key, color, flags):
        if not text:
            return
        old_f = gdi32.SelectObject(dc, self._fonts[font_key])
        gdi32.SetTextColor(dc, color)
        r = RECT(int(rc_tuple[0]), int(rc_tuple[1]), int(rc_tuple[2]), int(rc_tuple[3]))
        user32.DrawTextW(dc, str(text), -1, ctypes.byref(r), flags)
        gdi32.SelectObject(dc, old_f)

    def _paint(self, hwnd):
        ps = PAINTSTRUCT()
        hdc = user32.BeginPaint(hwnd, ctypes.byref(ps))
        if not hdc:
            return
        try:
            rc = RECT()
            user32.GetClientRect(hwnd, ctypes.byref(rc))
            W, H = rc.right - rc.left, rc.bottom - rc.top
            if W <= 0 or H <= 0:
                return
            mem_dc = gdi32.CreateCompatibleDC(hdc)
            bmp = gdi32.CreateCompatibleBitmap(hdc, W, H)
            old_bmp = gdi32.SelectObject(mem_dc, bmp)
            try:
                gdi32.SetBkMode(mem_dc, TRANSPARENT)
                bg_br = gdi32.CreateSolidBrush(self._c_bg)
                user32.FillRect(mem_dc, ctypes.byref(rc), bg_br)
                gdi32.DeleteObject(bg_br)

                st = self._bridge.get_status()
                pad = self._s(16)
                s = self._s

                # Botao X (fechar/cancelar) no canto superior direito
                cs = s(24)
                cx2 = W - s(10)
                cx1 = cx2 - cs
                cy1 = s(10)
                cy2 = cy1 + cs
                self._rc_close = (cx1, cy1, cx2, cy2)
                if self._hover == "close":
                    self._fill_round(mem_dc, cx1, cy1, cx2, cy2, s(8), self._c_hover)
                self._draw_text(
                    mem_dc, "×", self._rc_close, "title",
                    self._c_text if self._hover == "close" else self._c_sub,
                    DT_CENTER | DT_VCENTER | DT_SINGLELINE,
                )

                # Titulo: Minecraft <ver> + modo
                ver = str(st.get("version") or "")
                mode_lbl = str(st.get("mode_label") or "")
                title_txt = ("Minecraft " + ver) if ver else "MCNX"
                if mode_lbl:
                    short_mode = mode_lbl.replace(" + Mods", "")
                    title_txt = "%s  ·  %s" % (title_txt, short_mode)
                self._draw_text(
                    mem_dc, title_txt, (pad, s(14), cx1 - s(8), s(38)),
                    "title", self._c_text, DT_LEFT | DT_VCENTER | DT_SINGLELINE | DT_END_ELLIPSIS,
                )

                err = str(st.get("error") or "").strip()
                notice = str(st.get("repair_notice") or "").strip()
                pt = str(st.get("lang") or "pt").startswith("pt")
                self._rc_retry = None
                self._rc_open = None

                if err:
                    # Modo erro: mostra detalhe + botoes Tentar de novo e Abrir MCNX
                    self._draw_text(
                        mem_dc,
                        "Não foi possível iniciar o jogo." if pt else "Could not launch the game.",
                        (pad, s(42), W - pad, s(62)),
                        "status", self._c_err, DT_LEFT | DT_SINGLELINE | DT_END_ELLIPSIS,
                    )
                    self._fill_round(mem_dc, pad, s(66), W - pad, H - s(52), s(10), self._c_surface, self._c_border)
                    self._draw_text(
                        mem_dc, err[:200], (pad + s(10), s(74), W - pad - s(10), H - s(58)),
                        "small", self._c_sub, DT_LEFT | DT_WORDBREAK | DT_END_ELLIPSIS,
                    )
                    bw = s(126)
                    bh = s(30)
                    by1 = H - s(42)
                    by2 = by1 + bh
                    bx2 = W - pad
                    bx1 = bx2 - bw
                    self._rc_retry = (bx1, by1, bx2, by2)
                    self._fill_round(
                        mem_dc, bx1, by1, bx2, by2, s(8),
                        _blend_bgr(self._c_accent, 0xFFFFFF, 0.12) if self._hover == "retry" else self._c_accent,
                    )
                    self._draw_text(
                        mem_dc, "Tentar de novo" if pt else "Try again",
                        self._rc_retry, "btn", 0xFFFFFF, DT_CENTER | DT_VCENTER | DT_SINGLELINE,
                    )

                    ow = s(104)
                    ox2 = bx1 - s(8)
                    ox1 = ox2 - ow
                    self._rc_open = (ox1, by1, ox2, by2)
                    self._fill_round(
                        mem_dc, ox1, by1, ox2, by2, s(8),
                        self._c_hover if self._hover == "open" else self._c_surface,
                        self._c_border,
                    )
                    self._draw_text(
                        mem_dc, "Abrir MCNX" if pt else "Open MCNX",
                        self._rc_open, "btn", self._c_text, DT_CENTER | DT_VCENTER | DT_SINGLELINE,
                    )
                else:
                    # Texto de status ao vivo
                    status_txt = str(st.get("text") or ("Iniciando…" if pt else "Starting…"))
                    self._draw_text(
                        mem_dc, status_txt, (pad, s(42), W - pad, s(62)),
                        "status", self._c_sub, DT_LEFT | DT_VCENTER | DT_SINGLELINE | DT_END_ELLIPSIS,
                    )

                    # Barra de progresso
                    bar_y1 = s(74)
                    bar_y2 = bar_y1 + s(7)
                    bar_w = W - pad * 2
                    self._fill_round(mem_dc, pad, bar_y1, W - pad, bar_y2, s(6), self._c_track)

                    bar_col = self._c_green if st.get("done") else self._c_accent
                    if st.get("mode") == "determinate" or st.get("done"):
                        frac = 1.0 if st.get("done") else max(0.04, min(1.0, float(st.get("frac") or 0.0)))
                        fw = max(s(12), int(round(bar_w * frac)))
                        self._fill_round(mem_dc, pad, bar_y1, pad + fw, bar_y2, s(6), bar_col)
                    else:
                        seg_w = max(s(36), int(round(bar_w * 0.34)))
                        pos = 0.5 - 0.5 * math.cos(self._phase * math.pi * 2.0)
                        fx = pad + int(round((bar_w - seg_w) * pos))
                        self._fill_round(mem_dc, fx, bar_y1, fx + seg_w, bar_y2, s(6), bar_col)

                    if notice:
                        self._draw_text(
                            mem_dc, notice, (pad, s(94), W - pad, H - s(10)),
                            "small", self._c_amber, DT_LEFT | DT_VCENTER | DT_SINGLELINE | DT_END_ELLIPSIS,
                        )

                gdi32.BitBlt(hdc, 0, 0, W, H, mem_dc, 0, 0, SRCCOPY)
            finally:
                gdi32.SelectObject(mem_dc, old_bmp)
                gdi32.DeleteObject(bmp)
                gdi32.DeleteDC(mem_dc)
        finally:
            user32.EndPaint(hwnd, ctypes.byref(ps))
