"""Reconstruct the exact local RC5 installer/test sources. No retail data."""
import hashlib
import json
import lzma
from pathlib import Path

root = Path(__file__).resolve().parent
bundle = b"".join((root / f"full-qa.{i}.xzpart").read_bytes() for i in range(3))
if hashlib.sha256(bundle).hexdigest() != "e051e17b5558f9376468ce29670c5b0d1a6a494898f0cdcb237dae5e5eb5983a":
    raise SystemExit("Incorrect RC5 source archive")
sources = json.loads(lzma.decompress(bundle, memlimit=128 * 1024 * 1024))
expected = {
    "Install.ps1": ("668c6cb4e3fcc52e4cc06d33347236199dfce7cac6fc21fdc840a4e00708e2e4", 25124),
    "Extras.ps1": ("eb67136359f4e6f238208ea1e13c63003cfeddd8b21e71e5a4f7204807991d62", 11488),
    "test_full_install.ps1": ("8862af949edaa94d5880efb91de61d3fcb1d823b8182ae2a0cae641808fca11a", 11951),
    "test_installer.ps1": ("d75d0f7879f93a6f0855e03fe6719f850134221cac3fd5f6a5d2366d741238d3", 11615),
}
if set(sources) != set(expected):
    raise SystemExit("Unexpected source names")
for name, (digest, length) in expected.items():
    data = sources[name].encode("utf-8")
    if len(data) != length or hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f"Source mismatch: {name}")
    (root / name).write_bytes(data)
    print(f"Verified {name}: {length} bytes")
