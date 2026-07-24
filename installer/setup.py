"""Zapretix Setup — first run installs, second run uninstalls."""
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

APP_NAME = "Zapretix"
REG_PATH = r"Software\Zapretix"
DEFAULT_DIR = Path(r"C:\Zapretix")
VERSION = "2.0.0"

# Payload folders/files copied into install dir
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
    ".gitignore",
]


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def elevate() -> None:
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(f'"{a}"' for a in sys.argv), None, 1)


def source_root() -> Path:
    if getattr(sys, "frozen", False):
        meipass = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        exe_dir = Path(sys.executable).resolve().parent
        candidates = [
            meipass / "payload",
            exe_dir / "payload",
            meipass,
            exe_dir,
        ]
        for c in candidates:
            if (c / "exe" / "winws2.exe").is_file():
                return c
        return meipass / "payload"
    return Path(__file__).resolve().parents[1]


def get_install_dir() -> Path | None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH) as k:
            val, _ = winreg.QueryValueEx(k, "InstallPath")
            p = Path(val)
            return p if p.exists() else None
    except OSError:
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
    desktop = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
    return desktop / f"{APP_NAME}.lnk"


def create_shortcut(target: Path, workdir: Path) -> None:
    ps = f"""
$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut('{desktop_shortcut()}')
$s.TargetPath = '{target}'
$s.WorkingDirectory = '{workdir}'
$s.Description = 'Zapretix'
$s.Save()
"""
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def stop_engine(install: Path) -> None:
    subprocess.run(
        ["taskkill", "/F", "/IM", "winws2.exe"],
        creationflags=subprocess.CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["taskkill", "/F", "/IM", "Zapretix.exe"],
        creationflags=subprocess.CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for svc in ("zapret", "WinDivert", "WinDivert14"):
        subprocess.run(["sc", "stop", svc], creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["sc", "delete", svc], creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def remove_dns_block() -> None:
    try:
        sys.path.insert(0, str(source_root() / "gui"))
        from hosts_manager import disable

        disable()
    except Exception:
        # best-effort: strip markers from hosts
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
    dst = DEFAULT_DIR
    if not (src / "exe" / "winws2.exe").is_file():
        raise RuntimeError(f"Не найден payload winws2 рядом с установщиком:\n{src}")

    dst.mkdir(parents=True, exist_ok=True)
    for name in COPY_TREE:
        s, d = src / name, dst / name
        if s.exists():
            if d.exists():
                shutil.rmtree(d, ignore_errors=True)
            shutil.copytree(s, d)
    for name in COPY_FILES:
        s = src / name
        if s.is_file():
            shutil.copy2(s, dst / name)

    # GUI exe: prefer bundled Zapretix.exe next to setup, else copy python-built from dist
    gui_candidates = [
        Path(sys.executable).resolve().parent / "Zapretix.exe",
        src / "Zapretix.exe",
        src / "dist" / "Zapretix.exe",
        Path(getattr(sys, "_MEIPASS", "")) / "Zapretix.exe",
    ]
    gui_dst = dst / "Zapretix.exe"
    copied_gui = False
    for c in gui_candidates:
        if c.is_file() and c.resolve() != Path(sys.executable).resolve():
            shutil.copy2(c, gui_dst)
            copied_gui = True
            break
    if not copied_gui:
        # Fallback: copy gui sources + run via pythonw not ideal; require Zapretix.exe
        gui_src = src / "gui"
        if gui_src.is_dir():
            if (dst / "gui").exists():
                shutil.rmtree(dst / "gui", ignore_errors=True)
            shutil.copytree(gui_src, dst / "gui")

    set_install_dir(dst)
    if gui_dst.is_file():
        create_shortcut(gui_dst, dst)
    messagebox.showinfo(
        APP_NAME,
        f"Установлено в {dst}\n\nЯрлык на рабочем столе создан.\nЗапускайте Zapretix.exe от имени администратора.",
    )


def uninstall() -> None:
    inst = get_install_dir() or DEFAULT_DIR
    stop_engine(inst)
    remove_dns_block()
    sc = desktop_shortcut()
    if sc.exists():
        sc.unlink()
    if inst.exists():
        shutil.rmtree(inst, ignore_errors=True)
    clear_reg()
    messagebox.showinfo(APP_NAME, "Zapretix удалён (включая записи Zapretix DNS в hosts).")


def main() -> None:
    if not is_admin():
        elevate()
        return

    root = tk.Tk()
    root.withdraw()

    existing = get_install_dir()
    if existing is not None or (DEFAULT_DIR / "exe" / "winws2.exe").is_file():
        ok = messagebox.askyesno(
            APP_NAME,
            f"Zapretix уже установлен в:\n{existing or DEFAULT_DIR}\n\nУдалить?",
        )
        if ok:
            uninstall()
        return

    ok = messagebox.askyesno(
        APP_NAME,
        f"Установить Zapretix {VERSION} в {DEFAULT_DIR}?\n\nПовторный запуск этого setup удалит программу.",
    )
    if ok:
        try:
            install()
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e))


if __name__ == "__main__":
    main()
