"""Zapretix DNS — apply/remove hosts block for geo-unblocking AI/media."""
from __future__ import annotations

import os
import re
from pathlib import Path

BEGIN = "# BEGIN Zapretix DNS"
END = "# END Zapretix DNS"

DNS_SERVICES = [
    ("OpenAI / ChatGPT / Sora", "chatgpt.com, openai.com, sora.com, oaiusercontent…"),
    ("Google Gemini & AI", "gemini, AI Studio, NotebookLM, DeepMind, Jules, Opal, Bard…"),
    ("Anthropic / Claude", "claude.ai, anthropic.com"),
    ("Microsoft Copilot", "copilot.microsoft.com, Bing Sydney, Designer, Xbox Live…"),
    ("xAI / Grok", "grok.com, x.ai"),
    ("Meta AI", "meta.ai"),
    ("Manus", "manus.im"),
    ("Trae AI", "trae.ai"),
    ("Codeium / Windsurf", "codeium.com, windsurf.com"),
    ("GitHub Copilot", "api.individual.githubcopilot.com"),
    ("TikTok", "tiktok.com"),
    ("Spotify", "spotify.com, scdn.co, spotifycdn…"),
    ("JetBrains", "jetbrains.com, jetbrains.space, marketplace, YouTrack…"),
]


def hosts_path() -> Path:
    return Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "drivers" / "etc" / "hosts"


def load_entries(list_file: Path) -> list[str]:
    lines: list[str] = []
    if not list_file.is_file():
        return lines
    for raw in list_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        lines.append(s)
    return lines


def is_enabled(content: str | None = None) -> bool:
    text = content if content is not None else hosts_path().read_text(encoding="utf-8", errors="ignore")
    return BEGIN in text and END in text


def _strip_block(text: str) -> str:
    pattern = re.compile(
        rf"\r?\n?{re.escape(BEGIN)}.*?{re.escape(END)}\r?\n?",
        re.DOTALL,
    )
    return pattern.sub("\n", text).rstrip() + "\n"


def enable(list_file: Path) -> None:
    entries = load_entries(list_file)
    if not entries:
        raise RuntimeError(f"DNS list empty: {list_file}")
    path = hosts_path()
    text = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
    text = _strip_block(text)
    block = "\n".join([BEGIN, *entries, END]) + "\n"
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text + "\n" + block, encoding="utf-8")


def disable() -> None:
    path = hosts_path()
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8", errors="ignore")
    path.write_text(_strip_block(text), encoding="utf-8")


def set_enabled(on: bool, list_file: Path) -> None:
    if on:
        enable(list_file)
    else:
        disable()
