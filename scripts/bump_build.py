"""Cache-busting build stamp.

Build id = first 12 hex of SHA-256 over every deployed site/data file
(build stamps themselves normalised out, so stamping is idempotent).
Run after any site/data change:  python3 scripts/bump_build.py
scripts/check_site.py recomputes and fails if the stamp is stale, so a
deploy can never serve new HTML pointing at cached old data/assets.
"""
import hashlib
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "map.html", "history.html"]
STAMP_RE = re.compile(
    rb'(OT_BUILD="|language\.js\?v=|district_maps\.geojson\?v=)[0-9a-f]{12}')
EXCLUDE = {"data/SIAT_long.csv", "data/boundary_source.geojson"}


def inputs():
    files = PAGES + ["language.js", "flags/kaa.svg", "og-image.svg"]
    files += [str(p.relative_to(root)) for p in sorted((root / "data").iterdir())
              if p.is_file()]
    build = root / "build"
    if build.is_dir():
        files += [str(p.relative_to(root)) for p in sorted(build.iterdir())
                  if p.is_file()]
    return [f for f in files if f not in EXCLUDE]


def compute():
    h = hashlib.sha256()
    for rel in inputs():
        data = (root / rel).read_bytes()
        if rel in PAGES:
            data = STAMP_RE.sub(rb"\g<1>STAMP", data)
        h.update(rel.encode())
        h.update(hashlib.sha256(data).digest())
    return h.hexdigest()[:12]


def stamps():
    out = {}
    for rel in PAGES:
        out[rel] = re.findall(r'OT_BUILD="([0-9a-f]{12})"',
                              (root / rel).read_text(encoding="utf-8"))
    return out


def main():
    build = compute()
    for rel in PAGES:
        p = root / rel
        text = p.read_text(encoding="utf-8")
        text = re.sub(r'OT_BUILD="[0-9a-f]{12}"', f'OT_BUILD="{build}"', text)
        text = re.sub(r'language\.js\?v=[0-9a-f]{12}',
                      f'language.js?v={build}', text)
        text = re.sub(r'district_maps\.geojson\?v=[0-9a-f]{12}',
                      f'district_maps.geojson?v={build}', text)
        p.write_text(text, encoding="utf-8")
    vpath = root / "version.json"
    version = json.loads(vpath.read_text(encoding="utf-8"))
    version["build"] = build
    vpath.write_text(json.dumps(version, ensure_ascii=False, sort_keys=True,
                                 separators=(",", ":")), encoding="utf-8")
    print("build", build)


if __name__ == "__main__":
    main()
