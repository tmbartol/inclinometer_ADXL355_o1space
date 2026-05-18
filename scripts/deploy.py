"""Deploy firmware/*.py and lib/*.py to the ESP32-C3 via mpremote.

Copies each file to the device's filesystem root. Safe to re-run; mpremote
just overwrites. The secrets.py.example template is excluded.

Usage:
    uv run python scripts/deploy.py                 # auto-detect device
    uv run python scripts/deploy.py --device /dev/cu.usbmodem01234
    uv run python scripts/deploy.py --dry-run       # print, don't push
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIRMWARE_DIR = REPO_ROOT / "firmware"
LIB_DIR = REPO_ROOT / "lib"
EXCLUDE = {"secrets.py.example"}


def files_to_deploy() -> list[Path]:
    out: list[Path] = []
    if FIRMWARE_DIR.exists():
        out.extend(sorted(p for p in FIRMWARE_DIR.glob("*.py") if p.name not in EXCLUDE))
    if LIB_DIR.exists():
        out.extend(sorted(LIB_DIR.glob("*.py")))
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument(
        "--device",
        default=None,
        help="explicit mpremote port (e.g. /dev/cu.usbmodem01234); default = auto",
    )
    p.add_argument("--dry-run", action="store_true", help="print commands without running")
    args = p.parse_args()

    sources = files_to_deploy()
    if not sources:
        print("nothing to deploy: no .py files under firmware/ or lib/", file=sys.stderr)
        return 1

    mpremote_prefix = ["mpremote"]
    if args.device:
        mpremote_prefix += ["connect", args.device]

    for src in sources:
        cmd = mpremote_prefix + ["cp", str(src), ":" + src.name]
        print("$", " ".join(cmd))
        if args.dry_run:
            continue
        subprocess.run(cmd, check=True)

    print(f"deployed {len(sources)} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
