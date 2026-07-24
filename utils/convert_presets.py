#!/usr/bin/env python3
"""Convert zapret1 general*.bat strategies to zapret2 preset argfiles."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presets"
GAME_TCP_MARKER = "%GameFilterTCP%"
GAME_UDP_MARKER = "%GameFilterUDP%"

BLOB_MAP = {
    "quic_initial_www_google_com.bin": "quic_google",
    "tls_clienthello_www_google_com.bin": "tls_google",
    "tls_clienthello_4pda_to.bin": "tls_4pda",
    "tls_clienthello_max_ru.bin": "tls_max",
    "ACTIVE_DISCORD_UDP.bin": "discord_udp",
    "ACTIVE_GAME_UDP.bin": "game_udp",
    "stun.bin": "stun_pat",
    "stun2.bin": "stun2_pat",
    "quic_initial_4pda.to.bin": "quic_4pda",
    "quic_initial_dbankcloud_ru.bin": "quic_dbank",
    "quic_initial_steamcommunity_com.bin": "quic_steam",
    "quic_initial_tencent_com.bin": "quic_tencent",
}

STANDARD_BLOBS = [
    ("quic_google", "bin/quic_initial_www_google_com.bin"),
    ("tls_google", "bin/tls_clienthello_www_google_com.bin"),
    ("tls_4pda", "bin/tls_clienthello_4pda_to.bin"),
    ("tls_max", "bin/tls_clienthello_max_ru.bin"),
    ("discord_udp", "bin/ACTIVE_DISCORD_UDP.bin"),
    ("game_udp", "bin/ACTIVE_GAME_UDP.bin"),
    ("stun_pat", "bin/stun.bin"),
    ("stun2_pat", "bin/stun2.bin"),
]


def tokenize(s: str) -> list[str]:
    out: list[str] = []
    cur = []
    in_q = False
    for ch in s:
        if ch == '"':
            in_q = not in_q
            continue
        if ch.isspace() and not in_q:
            if cur:
                out.append("".join(cur))
                cur = []
            continue
        cur.append(ch)
    if cur:
        out.append("".join(cur))
    return out


def fix_path(v: str) -> str:
    v = v.strip().strip('"')
    v = v.replace("%LISTS%", "lists/")
    v = v.replace("%BIN%", "bin/")
    v = v.replace("\\", "/")
    # collapse accidental lists// 
    v = re.sub(r"lists/+", "lists/", v)
    v = re.sub(r"bin/+", "bin/", v)
    return v


def blob_name_from_path(path: str) -> str:
    base = Path(fix_path(path)).name
    if base in BLOB_MAP:
        return BLOB_MAP[base]
    # sanitize
    name = re.sub(r"[^a-zA-Z0-9_]", "_", base.replace(".bin", ""))
    return name


def parse_kv(token: str) -> tuple[str, str | None]:
    if "=" in token:
        k, v = token.split("=", 1)
        return k, v
    return token, None


def convert_profile(tokens: list[str], used_blobs: set[str]) -> tuple[list[str], dict | None]:
    """Convert one profile's tokens. Returns lines and optional game fragment meta."""
    # Collect profile options
    filters: list[str] = []
    desync_modes: list[str] = []
    repeats: str | None = None
    fooling: list[str] = []
    badseq_inc: str | None = None
    split_pos: str | None = None
    seqovl: str | None = None
    seqovl_pattern: str | None = None
    fakedsplit_pattern: str | None = None
    fake_tls_mod: str | None = None
    hostfakesplit_mod: str | None = None
    cutoff: str | None = None
    any_protocol = False
    tls_blobs: list[str] = []
    http_blob: str | None = None
    quic_blob: str | None = None
    discord_blob: str | None = None
    stun_blob: str | None = None
    unknown_udp_blob: str | None = None
    ip_id: str | None = None
    is_game_tcp = False
    is_game_udp = False

    for t in tokens:
        k, v = parse_kv(t)
        if k == "--filter-tcp" and v and GAME_TCP_MARKER in v:
            is_game_tcp = True
            filters.append(f"--filter-tcp={v.replace(GAME_TCP_MARKER, '1024-65535')}")
        elif k == "--filter-udp" and v and GAME_UDP_MARKER in v:
            is_game_udp = True
            filters.append(f"--filter-udp={v.replace(GAME_UDP_MARKER, '1024-65535')}")
        elif k in (
            "--filter-tcp",
            "--filter-udp",
            "--filter-l7",
            "--filter-l3",
            "--hostlist",
            "--hostlist-exclude",
            "--hostlist-domains",
            "--ipset",
            "--ipset-exclude",
        ):
            if v is None:
                filters.append(k)
            else:
                filters.append(f"{k}={fix_path(v)}")
        elif k == "--dpi-desync" and v:
            desync_modes = [m.strip() for m in v.split(",") if m.strip()]
        elif k == "--dpi-desync-repeats" and v:
            repeats = v
        elif k == "--dpi-desync-fooling" and v:
            fooling = [m.strip() for m in v.split(",") if m.strip()]
        elif k == "--dpi-desync-badseq-increment" and v:
            badseq_inc = v
        elif k == "--dpi-desync-split-pos" and v:
            split_pos = v
        elif k == "--dpi-desync-split-seqovl" and v:
            seqovl = v
        elif k == "--dpi-desync-split-seqovl-pattern" and v:
            bn = blob_name_from_path(v)
            used_blobs.add(bn)
            seqovl_pattern = bn
        elif k == "--dpi-desync-fakedsplit-pattern" and v:
            fakedsplit_pattern = v  # may be 0x00
        elif k == "--dpi-desync-fake-tls-mod" and v:
            fake_tls_mod = v
        elif k == "--dpi-desync-hostfakesplit-mod" and v:
            hostfakesplit_mod = v
        elif k == "--dpi-desync-cutoff" and v:
            cutoff = v
        elif k == "--dpi-desync-any-protocol" and v in ("1", "true", "yes"):
            any_protocol = True
        elif k == "--dpi-desync-fake-tls" and v:
            bn = blob_name_from_path(v)
            used_blobs.add(bn)
            tls_blobs.append(bn)
        elif k == "--dpi-desync-fake-http" and v:
            bn = blob_name_from_path(v)
            used_blobs.add(bn)
            http_blob = bn
        elif k == "--dpi-desync-fake-quic" and v:
            bn = blob_name_from_path(v)
            used_blobs.add(bn)
            quic_blob = bn
        elif k == "--dpi-desync-fake-discord" and v:
            bn = blob_name_from_path(v)
            used_blobs.add(bn)
            discord_blob = bn
        elif k == "--dpi-desync-fake-stun" and v:
            bn = blob_name_from_path(v)
            used_blobs.add(bn)
            stun_blob = bn
        elif k == "--dpi-desync-fake-unknown-udp" and v:
            bn = blob_name_from_path(v)
            used_blobs.add(bn)
            unknown_udp_blob = bn
        elif k == "--ip-id" and v:
            ip_id = v
        # ignore other unknown dpi args silently

    # Build fooling args string pieces applied to desync functions that support them
    fool_args: list[str] = []
    for f in fooling:
        if f == "md5sig":
            fool_args.append("tcp_md5")
        elif f == "ts":
            fool_args.append("tcp_ts=-600000")
        elif f == "badseq":
            inc = badseq_inc if badseq_inc is not None else "10000"
            # zapret1 badseq-increment was often absolute offset; map to tcp_seq
            if not inc.startswith("-") and not inc.startswith("+"):
                # historical: increment applied as offset; keep signed-
                fool_args.append(f"tcp_seq=-{inc}" if inc != "0" else "tcp_seq=-10000")
            else:
                fool_args.append(f"tcp_seq={inc}")
        elif f == "badsum":
            fool_args.append("tcp_badsum")
        elif f == "datanoack":
            fool_args.append("tcp_flags_unset=ack")

    if ip_id == "zero":
        fool_args.append("ip_id=0")

    fool_s = (":" + ":".join(fool_args)) if fool_args else ""

    lines: list[str] = []
    for f in filters:
        lines.append(f)

    # out-range from cutoff
    if cutoff:
        # n4 -> -n4 ; prefer d-counter for TCP like docs, keep original letter
        if re.fullmatch(r"[ndbs]\d+", cutoff):
            lines.append(f"--out-range=-{cutoff}")
        else:
            lines.append(f"--out-range=-{cutoff}")

    # payload hints
    has_udp = any(x.startswith("--filter-udp=") for x in filters)
    has_tcp = any(x.startswith("--filter-tcp=") for x in filters)
    has_l7_discord = any("discord" in x or "stun" in x for x in filters if x.startswith("--filter-l7="))
    has_quic_hostlist = has_udp and any(x.startswith("--hostlist=") for x in filters)

    if any_protocol:
        lines.append("--payload=all")
    elif has_l7_discord:
        lines.append("--payload=stun,discord_ip_discovery")
    elif has_udp and (quic_blob or unknown_udp_blob or has_quic_hostlist or any(
        x.startswith("--filter-udp=443") for x in filters
    )):
        if unknown_udp_blob and any_protocol:
            lines.append("--payload=all")
        elif unknown_udp_blob:
            lines.append("--payload=all")
        else:
            lines.append("--payload=quic_initial")
    elif has_tcp:
        # will set payload around lua-desync for tls/http specifically below if needed
        pass

    def emit_fake(blob: str, extra: str = "") -> None:
        args = [f"blob={blob}"]
        if repeats:
            args.append(f"repeats={repeats}")
        if fake_tls_mod and fake_tls_mod != "none" and blob.startswith("tls"):
            args.append(f"tls_mod={fake_tls_mod}")
        line = "--lua-desync=fake:" + ":".join(args) + fool_s + extra
        lines.append(line)

    def emit_mode(mode: str) -> None:
        nonlocal lines
        if mode == "fake":
            # choose blob by context
            if has_l7_discord:
                b = discord_blob or stun_blob or "discord_udp"
                used_blobs.add(b)
                emit_fake(b)
            elif has_udp and not has_tcp:
                b = unknown_udp_blob or quic_blob or "quic_google"
                used_blobs.add(b)
                emit_fake(b)
            else:
                # TCP: may have multiple tls/http fakes - emit primary tls then http if present
                if tls_blobs:
                    emit_fake(tls_blobs[-1])  # last wins in v1 for tls
                elif http_blob:
                    emit_fake(http_blob)
                else:
                    emit_fake("fake_default_tls" if has_tcp else "quic_google")
                if http_blob and tls_blobs:
                    # separate http fake with payload switch
                    lines.append("--payload=http_req")
                    args = [f"blob={http_blob}"]
                    if repeats:
                        args.append(f"repeats={repeats}")
                    lines.append("--lua-desync=fake:" + ":".join(args) + fool_s)
                    lines.append("--payload=tls_client_hello,http_req")
                elif has_tcp and not any_protocol and not tls_blobs and not http_blob:
                    lines.append("--payload=tls_client_hello,http_req")
        elif mode in ("multisplit", "multidisorder", "fakedsplit", "fakeddisorder", "hostfakesplit", "syndata"):
            args: list[str] = []
            if mode == "fake":
                pass
            if mode in ("multisplit", "multidisorder", "fakedsplit", "fakeddisorder"):
                if split_pos:
                    args.append(f"pos={split_pos}")
                if seqovl:
                    args.append(f"seqovl={seqovl}")
                if seqovl_pattern:
                    args.append(f"seqovl_pattern={seqovl_pattern}")
                if mode in ("fakedsplit", "fakeddisorder") and fakedsplit_pattern:
                    if fakedsplit_pattern.startswith("0x"):
                        args.append(f"pattern={fakedsplit_pattern}")
                    else:
                        bn = blob_name_from_path(fakedsplit_pattern)
                        used_blobs.add(bn)
                        args.append(f"pattern={bn}")
                if mode in ("fakedsplit", "fakeddisorder") and repeats:
                    args.append(f"repeats={repeats}")
            if mode == "hostfakesplit":
                # mods: host=www.google.com,altorder=1
                if hostfakesplit_mod:
                    for part in hostfakesplit_mod.split(","):
                        part = part.strip()
                        if part:
                            args.append(part)
                if tls_blobs:
                    args.insert(0, f"blob={tls_blobs[-1]}")
                elif fake_tls_mod:
                    args.insert(0, "blob=fake_default_tls")
                    if "tls_mod=" not in ":".join(args):
                        args.append(f"tls_mod={fake_tls_mod}")
                if fake_tls_mod and "tls_mod=" not in ":".join(args):
                    args.append(f"tls_mod={fake_tls_mod}")
                if repeats:
                    args.append(f"repeats={repeats}")
            if mode == "syndata":
                if tls_blobs:
                    args.append(f"blob={tls_blobs[-1]}")
                if repeats:
                    args.append(f"repeats={repeats}")

            body = ":".join(args)
            # fooling applies to fakes more than splits; for hostfakesplit/fakedsplit apply
            apply_fool = fool_s if mode in ("hostfakesplit", "fakedsplit", "fakeddisorder", "syndata", "fake") else ""
            # for multisplit with prior fake having fooling, original often had fooling on both - apply to multisplit too for badseq/ts
            if mode in ("multisplit", "multidisorder") and fool_s:
                apply_fool = fool_s
            if body:
                lines.append(f"--lua-desync={mode}:{body}{apply_fool}")
            else:
                lines.append(f"--lua-desync={mode}{apply_fool}")
        else:
            # unknown mode - emit as-is
            lines.append(f"--lua-desync={mode}{fool_s}")

    # Ensure payload for TCP TLS strategies
    if has_tcp and not any_protocol and not has_l7_discord and not any(
        x.startswith("--payload=") for x in lines
    ):
        if desync_modes == ["syndata"] or "syndata" in desync_modes:
            pass  # syndata on syn
        elif has_udp and not has_tcp:
            pass
        else:
            lines.append("--payload=tls_client_hello,http_req")

    for mode in desync_modes:
        emit_mode(mode)

    # If only fake was emitted for TCP with tls blobs and we need http - already handled

    game_meta = None
    if is_game_tcp or is_game_udp:
        game_meta = {
            "tcp": is_game_tcp,
            "udp": is_game_udp,
            "lines": lines,
        }
        return [], game_meta

    return lines, None


def bat_to_preset_name(bat: Path) -> str:
    name = bat.stem  # general (ALT)
    if name == "general":
        return "general.txt"
    # general (ALT) -> general ALT.txt
    m = re.match(r"general \((.+)\)$", name)
    if m:
        return f"general {m.group(1)}.txt"
    return f"{name}.txt"


def convert_bat(bat: Path) -> None:
    text = bat.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'start "zapret:.*?winws\.exe"(.*)', text, re.S | re.I)
    if not m:
        print(f"SKIP (no winws): {bat.name}")
        return
    args = m.group(1)
    args = re.sub(r"\^\s*[\r\n]+", " ", args)
    args = re.sub(r"[\r\n]+", " ", args)
    tokens = tokenize(args.strip())

    # split global wf and profiles by --new
    wf_tcp = "80,443,2053,2083,2087,2096,8443"
    wf_udp = "443,19294-19344,50000-50100"
    profiles: list[list[str]] = [[]]
    for t in tokens:
        k, v = parse_kv(t)
        if k == "--wf-tcp" and v:
            parts = [p for p in v.split(",") if GAME_TCP_MARKER not in p and p]
            wf_tcp = ",".join(parts)
        elif k == "--wf-udp" and v:
            parts = [p for p in v.split(",") if GAME_UDP_MARKER not in p and p]
            wf_udp = ",".join(parts)
        elif k == "--new":
            profiles.append([])
        else:
            profiles[-1].append(t)

    used_blobs: set[str] = set()
    body_profiles: list[list[str]] = []
    game_tcp_lines: list[str] | None = None
    game_udp_lines: list[str] | None = None

    for prof in profiles:
        if not prof:
            continue
        lines, game_meta = convert_profile(prof, used_blobs)
        if game_meta:
            if game_meta["tcp"]:
                game_tcp_lines = game_meta["lines"]
            if game_meta["udp"]:
                game_udp_lines = game_meta["lines"]
            continue
        if lines:
            body_profiles.append(lines)

    out_lines: list[str] = [
        f"# Zapretix preset: {bat_to_preset_name(bat)[:-4]}",
        "# Converted from zapret1 -> zapret2 (winws2)",
        "",
        "--lua-init=@lua/zapret-lib.lua",
        "--lua-init=@lua/zapret-antidpi.lua",
        "",
    ]

    # blobs: standard + used
    blob_defs = {name: path for name, path in STANDARD_BLOBS}
    # ensure used mapped to path
    reverse = {v: k for k, v in BLOB_MAP.items()}
    for bn in sorted(used_blobs):
        if bn not in blob_defs:
            if bn in reverse:
                blob_defs[bn] = f"bin/{reverse[bn]}"
            elif bn.startswith("0x"):
                continue
            else:
                # try find in bin
                blob_defs[bn] = f"bin/{bn}.bin"

    for name, path in blob_defs.items():
        out_lines.append(f"--blob={name}:@{path}")

    out_lines += [
        "",
        f"--wf-tcp-out={wf_tcp}",
        f"--wf-udp-out={wf_udp}",
        "--wf-raw-part=@windivert.filter/windivert_part.discord_media.txt",
        "--wf-raw-part=@windivert.filter/windivert_part.stun.txt",
        "--wf-raw-part=@windivert.filter/windivert_part.quic_initial_ietf.txt",
        "",
    ]

    for i, prof in enumerate(body_profiles):
        out_lines.extend(prof)
        if i < len(body_profiles) - 1 or game_tcp_lines or game_udp_lines:
            out_lines.append("--new")
            out_lines.append("")

    # Store game fragments as comments for launcher, and also write sidecar files
    name = bat_to_preset_name(bat)
    out_path = OUT / name
    out_path.write_text("\n".join(out_lines).rstrip() + "\n", encoding="utf-8")

    frag_dir = OUT / "_game"
    frag_dir.mkdir(exist_ok=True)
    stem = name[:-4]
    if game_tcp_lines:
        (frag_dir / f"{stem}.tcp.txt").write_text(
            "\n".join(["--new", ""] + game_tcp_lines) + "\n", encoding="utf-8"
        )
    if game_udp_lines:
        (frag_dir / f"{stem}.udp.txt").write_text(
            "\n".join(["--new", ""] + game_udp_lines) + "\n", encoding="utf-8"
        )
    print(f"OK {bat.name} -> presets/{name}")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "_game").mkdir(exist_ok=True)
    bats = sorted(ROOT.glob("general*.bat"))
    for bat in bats:
        convert_bat(bat)
    print(f"Converted {len(bats)} presets")


if __name__ == "__main__":
    main()
