"""
Bazis-Mebelshchik (.b3d / .fr3d / .f3d) file cleaner.

What it does (confirmed by before/after diff of a real BazisCleaner-healed file):
- Finds zlib-compressed streams inside the BZ85 container.
- Decompresses each stream and blanks known license/pirate marker field names
  (replaces the name bytes with spaces, keeping length/structure intact).
- Recompresses and rebuilds the file.

This removes the embedded markers that make Bazis refuse to open the file
("pirate / unlicensed file" cases).
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

# Length-prefixed field names that identify license/hardware/save origin.
# Blanking the name hides the field from Bazis without changing file structure.
MARKER_NAMES: List[bytes] = [
    b"AppVersion",
    b"HardwareKey",
    b"DateTimeLastSaved",
]

SUPPORTED_EXTENSIONS = {".b3d", ".fr3d", ".f3d"}


@dataclass
class CleanResult:
    data: bytes
    changed: bool
    streams_found: int = 0
    streams_patched: int = 0
    markers: Dict[str, int] = field(default_factory=dict)

    @property
    def markers_total(self) -> int:
        return sum(self.markers.values())


def _blank_markers(decoded: bytearray, marker_names: List[bytes]) -> Dict[str, int]:
    """Replace marker name tokens with spaces inside a decompressed payload."""
    found: Dict[str, int] = {}
    buf = bytes(decoded)
    for marker in marker_names:
        needle = struct.pack("<I", len(marker)) + marker
        pos = 0
        count = 0
        while True:
            idx = buf.find(needle, pos)
            if idx == -1:
                break
            name_start = idx + 4
            decoded[name_start : name_start + len(marker)] = b" " * len(marker)
            # keep buf in sync for subsequent searches
            buf = bytes(decoded)
            count += 1
            pos = idx + 4 + len(marker)
        if count:
            found[marker.decode("ascii", errors="ignore")] = count
    return found


def clean_b3d(data: bytes, marker_names: List[bytes] | None = None) -> CleanResult:
    """Clean a Bazis .b3d/.fr3d/.f3d file and return the patched bytes."""
    names = marker_names or MARKER_NAMES
    out = bytearray(data)
    streams_found = 0
    streams_patched = 0
    markers: Dict[str, int] = {}
    i = 0

    while i < len(out) - 2:
        # zlib stream magic: 0x78 0x01/0x9C/0xDA/0x5E
        if out[i] == 0x78 and out[i + 1] in (0x01, 0x9C, 0xDA, 0x5E):
            try:
                dobj = zlib.decompressobj()
                decoded = bytearray(dobj.decompress(bytes(out[i:])))
                consumed = len(out[i:]) - len(dobj.unused_data)
                if consumed <= 0:
                    i += 1
                    continue
            except Exception:
                i += 1
                continue

            streams_found += 1
            found = _blank_markers(decoded, names)

            if found:
                new_compressed = zlib.compress(bytes(decoded), 6)
                out[i : i + consumed] = new_compressed
                streams_patched += 1
                for k, v in found.items():
                    markers[k] = markers.get(k, 0) + v
                i += len(new_compressed)
            else:
                i += consumed
            continue

        i += 1

    return CleanResult(
        data=bytes(out),
        changed=streams_patched > 0,
        streams_found=streams_found,
        streams_patched=streams_patched,
        markers=markers,
    )


def clean_file(src: str | Path, dst: str | Path | None = None) -> Tuple[Path, CleanResult]:
    """Clean a file from disk. If dst is None, writes next to src as healed_<name>."""
    src = Path(src)
    if dst is None:
        dst = src.with_name(f"healed_{src.name}")
    else:
        dst = Path(dst)

    data = src.read_bytes()
    result = clean_b3d(data)
    dst.write_bytes(result.data)
    return dst, result


def is_supported(filename: str) -> bool:
    return Path(filename).suffix.lower() in SUPPORTED_EXTENSIONS
