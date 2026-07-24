"""Control winws2: start / stop / switch preset."""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path


def root_dir() -> Path:
    # Prefer install root next to packaged exe, else repo root (gui/..)
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


class Engine:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or root_dir()
        self.exe = self.root / "exe" / "winws2.exe"
        self.presets = self.root / "presets"
        self.utils = self.root / "utils"
        self.active = self.utils / "preset-active.txt"
        self.state = self.utils / "current_preset.txt"
        self.build_ps1 = self.utils / "build_active_preset.ps1"
        self.game_flag = self.utils / "game_filter.enabled"
        self.dns_list = self.root / "lists" / "zapretix-dns-hosts.txt"

    def list_presets(self) -> list[str]:
        if not self.presets.is_dir():
            return []
        names = sorted(
            p.stem
            for p in self.presets.glob("*.txt")
            if p.is_file()
        )
        # natural-ish: general first
        names.sort(key=lambda n: (0 if n == "general" else 1, n.lower()))
        return names

    def current_preset(self) -> str:
        if self.state.is_file():
            return self.state.read_text(encoding="utf-8", errors="ignore").strip()
        return "general"

    def is_running(self) -> bool:
        try:
            out = subprocess.check_output(
                ["tasklist", "/FI", "IMAGENAME eq winws2.exe"],
                creationflags=subprocess.CREATE_NO_WINDOW,
                text=True,
                errors="ignore",
            )
            return "winws2.exe" in out.lower()
        except Exception:
            return False

    def stop(self) -> None:
        subprocess.run(
            ["taskkill", "/F", "/IM", "winws2.exe"],
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for svc in ("WinDivert", "WinDivert14"):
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
        time.sleep(0.8)

    def build_active(self, preset: str) -> None:
        self.utils.mkdir(parents=True, exist_ok=True)
        if not self.build_ps1.is_file():
            raise FileNotFoundError(f"Missing {self.build_ps1}")
        r = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(self.build_ps1),
                "-PresetName",
                preset,
                "-Root",
                str(self.root),
            ],
            creationflags=subprocess.CREATE_NO_WINDOW,
            capture_output=True,
            text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(r.stderr or r.stdout or "build_active_preset failed")

    def start(self, preset: str | None = None) -> None:
        if not self.exe.is_file():
            raise FileNotFoundError(f"Missing {self.exe}")
        name = preset or self.current_preset() or "general"
        self.stop()
        self.build_active(name)
        subprocess.Popen(
            [str(self.exe), f"@{self.active}"],
            cwd=str(self.root),
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
        )
        time.sleep(1.2)

    def switch_preset(self, preset: str, keep_running: bool = True) -> None:
        was = self.is_running()
        if keep_running or was:
            self.start(preset)
        else:
            self.build_active(preset)

    def game_filter_mode(self) -> str:
        if not self.game_flag.is_file():
            return "off"
        return self.game_flag.read_text(encoding="utf-8", errors="ignore").strip().lower() or "off"

    def set_game_filter(self, mode: str) -> None:
        self.utils.mkdir(parents=True, exist_ok=True)
        mode = mode.lower()
        if mode in ("", "off", "disabled", "0"):
            if self.game_flag.is_file():
                self.game_flag.unlink()
        else:
            self.game_flag.write_text(mode + "\n", encoding="ascii")
