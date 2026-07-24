"""Zapretix portable panel — Xelity design language, frameless chrome."""
from __future__ import annotations

import ctypes
import sys
import threading
import tkinter.messagebox as messagebox
from pathlib import Path

_GUI_DIR = Path(__file__).resolve().parent
if str(_GUI_DIR) not in sys.path:
    sys.path.insert(0, str(_GUI_DIR))

import customtkinter as ctk

from engine import Engine
from hosts_manager import DNS_SERVICES, is_enabled as dns_is_enabled, set_enabled as dns_set_enabled

APP_VERSION = "2.0.0"

# Xelity tokens (dark / signal-red)
X = {
    "paper": "#0c0808",
    "mist": "#161010",
    "elevated": "#1a1212",
    "soft": "#221616",
    "line": "#3a2424",
    "border": "#2a1c1c",
    "ink": "#f3ecec",
    "ink_soft": "#c9b8b8",
    "slate": "#9a8585",
    "faint": "#6e5555",
    "signal": "#c62828",
    "signal_deep": "#8e1b1b",
    "azure": "#ef5350",
    "ok": "#3d9a6a",
    "ok_bg": "#122018",
}

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

FONT_DISPLAY = "Segoe UI Semibold"
FONT_SANS = "Segoe UI"


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def elevate() -> None:
    params = " ".join(f'"{a}"' for a in sys.argv)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)


def _hwnd(widget) -> int:
    widget.update_idletasks()
    wid = widget.winfo_id()
    return int(ctypes.windll.user32.GetParent(wid) or wid)


def enable_win11_rounded(hwnd: int) -> None:
    try:
        # DWMWA_WINDOW_CORNER_PREFERENCE = 33, DWMWCP_ROUND = 2
        pref = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref)
        )
    except Exception:
        pass


class TitleBar(ctk.CTkFrame):
    """Custom chrome: brand + drag + window controls."""

    def __init__(self, master, app: "App") -> None:
        super().__init__(master, fg_color=X["mist"], corner_radius=0, height=48)
        self.app = app
        self._ox = 0
        self._oy = 0
        self.pack_propagate(False)

        # Signal hairline (Xelity-style)
        self.line = ctk.CTkFrame(self, fg_color=X["signal"], height=2, corner_radius=0)
        self.line.pack(fill="x", side="top")

        row = ctk.CTkFrame(self, fg_color="transparent", height=46)
        row.pack(fill="both", expand=True)
        row.pack_propagate(False)

        brand = ctk.CTkLabel(
            row,
            text="Zapretix",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=18, weight="bold"),
            text_color=X["ink"],
        )
        brand.pack(side="left", padx=(18, 8))

        badge = ctk.CTkLabel(
            row,
            text="PORTABLE",
            font=ctk.CTkFont(family=FONT_SANS, size=10, weight="bold"),
            text_color=X["signal"],
            fg_color=X["soft"],
            corner_radius=6,
            padx=8,
            pady=2,
        )
        badge.pack(side="left", padx=(0, 8))

        ver = ctk.CTkLabel(
            row,
            text=f"v{APP_VERSION}",
            font=ctk.CTkFont(family=FONT_SANS, size=11),
            text_color=X["faint"],
        )
        ver.pack(side="left")

        # Window controls
        btn_box = ctk.CTkFrame(row, fg_color="transparent")
        btn_box.pack(side="right", padx=8)

        self.btn_min = ctk.CTkButton(
            btn_box,
            text="─",
            width=36,
            height=28,
            corner_radius=8,
            fg_color="transparent",
            hover_color=X["soft"],
            text_color=X["ink_soft"],
            font=ctk.CTkFont(size=14),
            command=app.minimize_portable,
        )
        self.btn_min.pack(side="left", padx=2)

        self.btn_close = ctk.CTkButton(
            btn_box,
            text="✕",
            width=36,
            height=28,
            corner_radius=8,
            fg_color="transparent",
            hover_color=X["signal_deep"],
            text_color=X["ink_soft"],
            font=ctk.CTkFont(size=13),
            command=app.destroy,
        )
        self.btn_close.pack(side="left", padx=2)

        for w in (self, row, brand, badge, ver):
            w.bind("<ButtonPress-1>", self._start_drag)
            w.bind("<B1-Motion>", self._on_drag)
            w.bind("<Double-Button-1>", lambda _e: None)

    def _start_drag(self, event) -> None:
        self._ox = event.x_root - self.app.winfo_x()
        self._oy = event.y_root - self.app.winfo_y()

    def _on_drag(self, event) -> None:
        self.app.geometry(f"+{event.x_root - self._ox}+{event.y_root - self._oy}")


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.engine = Engine()
        self.title(f"Zapretix {APP_VERSION}")
        self.geometry("900x620")
        self.minsize(820, 560)
        self.configure(fg_color=X["paper"])
        self.resizable(True, True)

        # Frameless portable chrome
        self.overrideredirect(True)
        self.attributes("-topmost", False)
        self.after(50, self._polish_hwnd)

        self._busy = False
        self._build()
        self.after(200, self.refresh)
        self.after(2000, self._poll)

        # Center on screen
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = 900, 620
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    def _polish_hwnd(self) -> None:
        try:
            enable_win11_rounded(_hwnd(self))
        except Exception:
            pass

    def minimize_portable(self) -> None:
        try:
            hwnd = _hwnd(self)
            ctypes.windll.user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
        except Exception:
            self.withdraw()

    def _build(self) -> None:
        # Outer border shell
        shell = ctk.CTkFrame(self, fg_color=X["line"], corner_radius=0)
        shell.pack(fill="both", expand=True, padx=1, pady=1)

        inner = ctk.CTkFrame(shell, fg_color=X["paper"], corner_radius=0)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        TitleBar(inner, app=self).pack(fill="x")

        body = ctk.CTkFrame(inner, fg_color=X["paper"])
        body.pack(fill="both", expand=True, padx=16, pady=14)

        # Left control column
        left = ctk.CTkFrame(body, fg_color=X["elevated"], corner_radius=16, border_width=1, border_color=X["border"])
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        head = ctk.CTkFrame(left, fg_color="transparent")
        head.pack(fill="x", padx=20, pady=(18, 4))

        ctk.CTkLabel(
            head,
            text="Обход DPI",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=20, weight="bold"),
            text_color=X["ink"],
            anchor="w",
        ).pack(side="left")

        self.status_pill = ctk.CTkLabel(
            head,
            text="● СТОП",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=X["azure"],
            fg_color=X["soft"],
            corner_radius=12,
            padx=12,
            pady=4,
        )
        self.status_pill.pack(side="right")

        ctk.CTkLabel(
            left,
            text="zapret2 · winws2 · general domains",
            font=ctk.CTkFont(family=FONT_SANS, size=12),
            text_color=X["slate"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 12))

        self.power_btn = ctk.CTkButton(
            left,
            text="Включить обход",
            height=50,
            corner_radius=12,
            font=ctk.CTkFont(family=FONT_SANS, size=15, weight="bold"),
            fg_color=X["signal"],
            hover_color=X["signal_deep"],
            text_color="#ffffff",
            command=self.toggle_bypass,
        )
        self.power_btn.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkLabel(
            left,
            text="Стратегия",
            font=ctk.CTkFont(size=12),
            text_color=X["slate"],
            anchor="w",
        ).pack(fill="x", padx=20)

        row = ctk.CTkFrame(left, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(4, 6))

        presets = self.engine.list_presets() or ["general"]
        cur = self.engine.current_preset()
        self.preset_var = ctk.StringVar(value=cur if cur in presets else presets[0])
        self.preset_menu = ctk.CTkOptionMenu(
            row,
            values=presets,
            variable=self.preset_var,
            height=40,
            corner_radius=10,
            fg_color=X["soft"],
            button_color=X["signal"],
            button_hover_color=X["signal_deep"],
            dropdown_fg_color=X["elevated"],
            dropdown_hover_color=X["soft"],
            text_color=X["ink"],
            font=ctk.CTkFont(family=FONT_SANS, size=13),
        )
        self.preset_menu.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.apply_btn = ctk.CTkButton(
            row,
            text="Применить",
            width=118,
            height=40,
            corner_radius=10,
            fg_color=X["mist"],
            hover_color=X["soft"],
            border_width=1,
            border_color=X["line"],
            text_color=X["ink"],
            command=self.apply_preset,
        )
        self.apply_btn.pack(side="right")

        ctk.CTkLabel(
            left,
            text="Смена стратегии перезапускает winws2 за 1–2 сек.",
            font=ctk.CTkFont(size=11),
            text_color=X["faint"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 14))

        ctk.CTkLabel(
            left,
            text="Game Filter",
            font=ctk.CTkFont(size=12),
            text_color=X["slate"],
            anchor="w",
        ).pack(fill="x", padx=20)

        self.game_var = ctk.StringVar(value=self._game_label(self.engine.game_filter_mode()))
        self.game_menu = ctk.CTkOptionMenu(
            left,
            values=["Выкл", "TCP+UDP", "Только TCP", "Только UDP"],
            variable=self.game_var,
            height=36,
            corner_radius=10,
            fg_color=X["soft"],
            button_color=X["signal"],
            button_hover_color=X["signal_deep"],
            dropdown_fg_color=X["elevated"],
            text_color=X["ink"],
            command=self.on_game_change,
        )
        self.game_menu.pack(fill="x", padx=20, pady=(4, 16))

        # DNS card
        dns = ctk.CTkFrame(left, fg_color=X["mist"], corner_radius=12, border_width=1, border_color=X["border"])
        dns.pack(fill="x", padx=20, pady=(0, 12))

        dns_row = ctk.CTkFrame(dns, fg_color="transparent")
        dns_row.pack(fill="x", padx=14, pady=(12, 4))

        ctk.CTkLabel(
            dns_row,
            text="Zapretix DNS",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=X["ink"],
        ).pack(side="left")

        self.dns_switch = ctk.CTkSwitch(
            dns_row,
            text="",
            width=46,
            progress_color=X["signal"],
            button_color=X["ink"],
            button_hover_color=X["ink_soft"],
            fg_color=X["line"],
            command=self.toggle_dns,
        )
        self.dns_switch.pack(side="right")

        ctk.CTkLabel(
            dns,
            text="Hosts → гео-разблокировка AI / медиа\nOpenAI · Gemini · Claude · Copilot · Grok · Spotify…",
            font=ctk.CTkFont(size=11),
            text_color=X["slate"],
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 12))

        self.msg = ctk.CTkLabel(
            left,
            text="Готово к работе",
            font=ctk.CTkFont(size=12),
            text_color=X["slate"],
            anchor="w",
        )
        self.msg.pack(fill="x", padx=20, pady=(0, 16))

        # Right — DNS services (Xelity card list)
        right = ctk.CTkFrame(
            body,
            fg_color=X["elevated"],
            corner_radius=16,
            border_width=1,
            border_color=X["border"],
            width=320,
        )
        right.pack(side="right", fill="both", padx=(10, 0))
        right.pack_propagate(False)

        ctk.CTkLabel(
            right,
            text="Zapretix DNS",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=16, weight="bold"),
            text_color=X["ink"],
            anchor="w",
        ).pack(fill="x", padx=16, pady=(16, 2))

        ctk.CTkLabel(
            right,
            text="сервисы с гео-блокировкой",
            font=ctk.CTkFont(size=11),
            text_color=X["slate"],
            anchor="w",
        ).pack(fill="x", padx=16, pady=(0, 8))

        scroll = ctk.CTkScrollableFrame(right, fg_color="transparent", scrollbar_button_color=X["signal_deep"], scrollbar_button_hover_color=X["signal"])
        scroll.pack(fill="both", expand=True, padx=8, pady=(0, 12))

        for title, detail in DNS_SERVICES:
            item = ctk.CTkFrame(scroll, fg_color=X["mist"], corner_radius=10, border_width=1, border_color=X["border"])
            item.pack(fill="x", pady=3, padx=4)
            ctk.CTkLabel(
                item,
                text=title,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=X["ink"],
                anchor="w",
            ).pack(fill="x", padx=12, pady=(8, 0))
            ctk.CTkLabel(
                item,
                text=detail,
                font=ctk.CTkFont(size=10),
                text_color=X["slate"],
                anchor="w",
                wraplength=260,
                justify="left",
            ).pack(fill="x", padx=12, pady=(0, 8))

    @staticmethod
    def _game_label(mode: str) -> str:
        return {
            "off": "Выкл",
            "": "Выкл",
            "all": "TCP+UDP",
            "tcp": "Только TCP",
            "udp": "Только UDP",
        }.get(mode, "Выкл")

    @staticmethod
    def _game_mode(label: str) -> str:
        return {
            "Выкл": "off",
            "TCP+UDP": "all",
            "Только TCP": "tcp",
            "Только UDP": "udp",
        }.get(label, "off")

    def set_msg(self, text: str, ok: bool = True) -> None:
        self.msg.configure(text=text, text_color=X["ok"] if ok else X["azure"])

    def refresh(self) -> None:
        running = self.engine.is_running()
        if running:
            self.status_pill.configure(text="● РАБОТАЕТ", text_color=X["ok"], fg_color=X["ok_bg"])
            self.power_btn.configure(
                text="Выключить обход",
                fg_color=X["signal_deep"],
                hover_color="#6a1414",
            )
        else:
            self.status_pill.configure(text="● СТОП", text_color=X["azure"], fg_color=X["soft"])
            self.power_btn.configure(
                text="Включить обход",
                fg_color=X["signal"],
                hover_color=X["signal_deep"],
            )

        try:
            if dns_is_enabled():
                self.dns_switch.select()
            else:
                self.dns_switch.deselect()
        except Exception:
            pass

        cur = self.engine.current_preset()
        vals = list(self.preset_menu.cget("values"))
        if cur in vals:
            self.preset_var.set(cur)

    def _poll(self) -> None:
        if not self._busy:
            self.refresh()
        self.after(2000, self._poll)

    def _run_bg(self, fn, ok_msg: str) -> None:
        if self._busy:
            return
        self._busy = True
        self.set_msg("Выполняю…")

        def worker():
            err = None
            try:
                fn()
            except Exception as e:
                err = str(e)

            def done():
                self._busy = False
                if err:
                    self.set_msg(err, ok=False)
                    messagebox.showerror("Zapretix", err)
                else:
                    self.set_msg(ok_msg, ok=True)
                self.refresh()

            self.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def toggle_bypass(self) -> None:
        if self.engine.is_running():
            self._run_bg(self.engine.stop, "Обход выключен")
        else:
            preset = self.preset_var.get()
            self._run_bg(lambda: self.engine.start(preset), f"Обход включён · {preset}")

    def apply_preset(self) -> None:
        preset = self.preset_var.get()
        self._run_bg(lambda: self.engine.switch_preset(preset, keep_running=True), f"Стратегия: {preset}")

    def on_game_change(self, label: str) -> None:
        mode = self._game_mode(label)
        self.engine.set_game_filter(mode)
        if self.engine.is_running():
            preset = self.preset_var.get()
            self._run_bg(lambda: self.engine.start(preset), f"Game Filter: {label}")
        else:
            self.set_msg(f"Game Filter: {label} (при старте)")

    def toggle_dns(self) -> None:
        want = bool(self.dns_switch.get())
        try:
            dns_set_enabled(want, self.engine.dns_list)
            self.set_msg("Zapretix DNS включён" if want else "Zapretix DNS выключен", ok=True)
        except PermissionError:
            self.dns_switch.deselect() if want else self.dns_switch.select()
            messagebox.showerror("Zapretix", "Нужны права администратора для hosts.")
        except Exception as e:
            if want:
                self.dns_switch.deselect()
            else:
                self.dns_switch.select()
            messagebox.showerror("Zapretix", str(e))


def main() -> None:
    if sys.platform.startswith("win") and not is_admin():
        elevate()
        sys.exit(0)
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
