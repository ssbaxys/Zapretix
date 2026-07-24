"""Zapretix Portable Setup — extracts next to itself; re-run = uninstall."""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import winreg
from pathlib import Path

import tkinter as tk
from tkinter import messagebox

APP_NAME = "Zapretix Portable"
REG_PATH = r"Software\ZapretixPortable"
VERSION = "2.0.0"
MARKER = ".zapretix-portable"

COPY_TREE = [
    "exe",
    "lua",
    "bin",
    "lists",
    "presets",
    "windivert.filter",
    "utils",
    ".service",
]
COPY_FILES = [
    "service.bat",
    "zapretix-console.bat",
    "README.md",
]


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def elevate() -> None:
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, " ".join(f'"{a}"' for a in sys.argv), None, 1
    )


def source_root() -> Path:
    if getattr(sys, "frozen", False):
        meipass = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        exe_dir = Path(sys.executable).resolve().parent
        for c in (meipass / "payload", exe_dir / "payload", meipass, exe_dir):
            if (c / "exe" / "winws2.exe").is_file():
                return c
        return meipass / "payload"
    return Path(__file__).resolve().parents[1]


def setup_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def portable_dir() -> Path:
    return setup_dir() / "Zapretix"


def get_install_dir() -> Path | None:
    p = portable_dir()
    if (p / MARKER).is_file() and (p / "exe" / "winws2.exe").is_file():
        return p
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH) as k:
            val, _ = winreg.QueryValueEx(k, "InstallPath")
            path = Path(val)
            if path.exists() and (path / "exe" / "winws2.exe").is_file():
                return path
    except OSError:
        pass
    return None


def set_install_dir(path: Path) -> None:
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_PATH) as k:
        winreg.SetValueEx(k, "InstallPath", 0, winreg.REG_SZ, str(path))
        winreg.SetValueEx(k, "Version", 0, winreg.REG_SZ, VERSION)


def clear_reg() -> None:
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, REG_PATH)
    except OSError:
        pass


def desktop_shortcut() -> Path:
    return Path(os.environ.get("USERPROFILE", "")) / "Desktop" / "Zapretix Portable.lnk"


def create_shortcut(target: Path, workdir: Path) -> None:
    ps = f"""
$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut(r'{desktop_shortcut()}')
$s.TargetPath = r'{target}'
$s.WorkingDirectory = r'{workdir}'
$s.Description = 'Zapretix Portable'
$s.Save()
"""
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def stop_engine() -> None:
    for img in ("winws2.exe", "Zapretix.exe"):
        subprocess.run(
            ["taskkill", "/F", "/IM", img],
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    for svc in ("zapret", "WinDivert", "WinDivert14"):
        subprocess.run(
            ["sc", "stop", svc],
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["sc", "delete", svc],
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def remove_dns_block() -> None:
    hosts = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "drivers" / "etc" / "hosts"
    try:
        text = hosts.read_text(encoding="utf-8", errors="ignore")
        begin, end = "# BEGIN Zapretix DNS", "# END Zapretix DNS"
        if begin in text and end in text:
            pre, rest = text.split(begin, 1)
            _, post = rest.split(end, 1)
            hosts.write_text(pre.rstrip() + "\n" + post.lstrip(), encoding="utf-8")
    except Exception:
        pass


def install() -> None:
    src = source_root()
    dst = portable_dir()
    if not (src / "exe" / "winws2.exe").is_file():
        raise RuntimeError(f"В установщике нет payload (winws2):\n{src}")

    if dst.exists():
        shutil.rmtree(dst, ignore_errors=True)
    dst.mkdir(parents=True, exist_ok=True)

    for name in COPY_TREE:
        s, d = src / name, dst / name
        if s.exists():
            shutil.copytree(s, d)
    for name in COPY_FILES:
        s = src / name
        if s.is_file():
            shutil.copy2(s, dst / name)

    gui_src = src / "Zapretix.exe"
    if not gui_src.is_file():
        gui_src = Path(sys.executable).resolve().parent / "Zapretix.exe"
    if gui_src.is_file():
        shutil.copy2(gui_src, dst / "Zapretix.exe")
    else:
        gui_folder = src / "gui"
        if gui_folder.is_dir():
            shutil.copytree(gui_folder, dst / "gui")

    (dst / MARKER).write_text(VERSION + "\n", encoding="ascii")
    set_install_dir(dst)

    gui = dst / "Zapretix.exe"
    if gui.is_file():
        create_shortcut(gui, dst)

    messagebox.showinfo(
        APP_NAME,
        f"Portable установлен рядом с Setup:\n{dst}\n\n"
        "Повторный запуск Portable_ZapretixSetup.exe удалит эту папку.",
    )


def uninstall() -> None:
    inst = get_install_dir() or portable_dir()
    stop_engine()
    remove_dns_block()
    sc = desktop_shortcut()
    if sc.exists():
        sc.unlink()
    if inst.exists():
        shutil.rmtree(inst, ignore_errors=True)
    clear_reg()
    messagebox.showinfo(APP_NAME, "Zapretix Portable удалён.")


def main() -> None:
    if not is_admin():
        elevate()
        return

    root = tk.Tk()
    root.withdraw()

    existing = get_install_dir()
    if existing is not None:
        if messagebox.askyesno(APP_NAME, f"Уже установлено:\n{existing}\n\nУдалить?"):
            uninstall()
        return

    if messagebox.askyesno(
        APP_NAME,
        f"Установить Zapretix {VERSION} Portable\nв папку рядом с этим Setup?\n\n"
        f"{portable_dir()}\n\nПовторный запуск = удаление.",
    ):
        try:
            install()
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e))


if __name__ == "__main__":
    main()
