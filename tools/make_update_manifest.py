"""Write update.json and its signature for a release. The release workflow runs this.

    python tools/make_update_manifest.py <packages folder> <version> <download base URL>

update.json lists the package for each system with its size and SHA-256; update.json.sig is its
Ed25519 signature with the key in the UPDATE_SIGNING_KEY environment variable (base64). Without
that key nothing is written, and copies of JMFolio keep pointing their users to the releases page.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
# The package each system updates from, by the end of its file name.
SUFFIXES = {"windows-x64": "-windows-x64.zip", "macos-arm64": "-macos-arm64.zip",
            "macos-x86_64": "-macos-x86_64.zip", "linux-x64": "-linux-x64.tar.gz"}


def digest(path):
    hasher = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def manifest(folder, version, base_url):
    packages = {}
    for system, suffix in SUFFIXES.items():
        found = sorted(path for path in Path(folder).iterdir() if path.name.endswith(suffix))
        if len(found) != 1:
            raise SystemExit(f"Expected one *{suffix} in {folder}, found {[p.name for p in found]}")
        path = found[0]
        packages[system] = {"file": path.name, "url": base_url.rstrip("/") + "/" + path.name,
                            "size": path.stat().st_size, "sha256": digest(path)}
    return {"format": 1, "version": version, "packages": packages, "components": {}}


def main(folder, version, base_url):
    seed = os.environ.get("UPDATE_SIGNING_KEY", "").strip()
    if not seed:
        print("UPDATE_SIGNING_KEY is not set; no update list is written.")
        return
    sys.path.insert(0, str(ROOT))
    from updater import sign
    data = json.dumps(manifest(folder, version, base_url), indent=2, sort_keys=True).encode("utf-8")
    (Path(folder) / "update.json").write_bytes(data)
    (Path(folder) / "update.json.sig").write_bytes(sign(data, seed))
    print(f"Wrote update.json for {version} and its signature.")


if __name__ == "__main__":
    main(*sys.argv[1:4])
