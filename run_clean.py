r"""
Local CLI test (without Telegram).

Usage:
  python run_clean.py "C:\path\to\file.b3d"
  python run_clean.py "C:\path\to\file.b3d" "C:\path\to\out.b3d"
"""

from __future__ import annotations

import sys
from pathlib import Path

from cleaner import clean_file


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python run_clean.py <input.b3d> [output.b3d]")
        return 2

    src = Path(sys.argv[1])
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    if not src.exists():
        print(f"Input file not found: {src}")
        return 1

    out_path, result = clean_file(src, dst)
    print(f"Input:   {src}")
    print(f"Output:  {out_path}")
    print(f"Changed: {result.changed}")
    print(f"Streams: found={result.streams_found}, patched={result.streams_patched}")
    print(f"Markers: {result.markers} (total {result.markers_total})")
    print(f"Size:    {len(src.read_bytes())} -> {len(result.data)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
