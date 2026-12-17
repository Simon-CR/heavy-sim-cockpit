"""KiCad 10 installation auto-detection without hardcoded local paths."""

from __future__ import annotations

import os
import shutil
from pathlib import Path


def find_kicad_cli(explicit: str | None = None) -> Path:
    """Locate the kicad-cli executable across Windows/Linux/macOS."""
    if explicit:
        p = Path(explicit)
        if p.is_file():
            return p
        raise FileNotFoundError(f"Explicit kicad-cli not found: {explicit}")

    env_cli = os.environ.get("KICAD_CLI")
    if env_cli and Path(env_cli).is_file():
        return Path(env_cli)

    which_cli = shutil.which("kicad-cli")
    if which_cli:
        return Path(which_cli)

    candidates: list[Path] = []
    home = Path.home()
    local_kicad = home / "AppData" / "Local" / "Programs" / "KiCad"
    if local_kicad.is_dir():
        for exe in sorted(local_kicad.glob("*/bin/kicad-cli.exe"), reverse=True):
            candidates.append(exe)

    for env_var in ("ProgramFiles", "ProgramFiles(x86)"):
        pf = os.environ.get(env_var)
        if pf:
            pf_kicad = Path(pf) / "KiCad"
            if pf_kicad.is_dir():
                for exe in sorted(pf_kicad.glob("*/bin/kicad-cli.exe"), reverse=True):
                    candidates.append(exe)

    for unix_path in (
        Path("/usr/bin/kicad-cli"),
        Path("/usr/local/bin/kicad-cli"),
        Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"),
    ):
        candidates.append(unix_path)

    for cand in candidates:
        if cand.is_file():
            return cand

    raise FileNotFoundError(
        "Could not locate kicad-cli. Install KiCad 10 or pass --kicad-cli."
    )


def find_kicad_share(kicad_cli: Path, explicit: str | None = None) -> Path:
    """Locate KiCad's share/kicad directory containing symbols/ and footprints/."""
    if explicit:
        p = Path(explicit)
        if (p / "symbols").is_dir() and (p / "footprints").is_dir():
            return p
        raise FileNotFoundError(f"Explicit kicad share dir invalid: {explicit}")

    env_share = os.environ.get("KICAD_SHARE")
    if env_share:
        p = Path(env_share)
        if (p / "symbols").is_dir():
            return p

    # Relative to .../KiCad/10.0/bin/kicad-cli.exe -> .../KiCad/10.0/share/kicad
    base = kicad_cli.resolve().parent.parent
    for cand in (
        base / "share" / "kicad",
        base / "Contents" / "SharedSupport",
        Path("/usr/share/kicad"),
        Path("/usr/local/share/kicad"),
    ):
        if (cand / "symbols").is_dir() and (cand / "footprints").is_dir():
            return cand

    raise FileNotFoundError(
        "Could not locate KiCad share/kicad directory. Pass --kicad-share."
    )
