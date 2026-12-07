#!/usr/bin/env python3
"""Mirror the SeekOptiX site (a static Vite/React build) into a folder for GitHub Pages.

    python3 scripts/mirror.py https://nko5hmjm6afsg.ok.kimi.link site

Downloads index.html, the JS/CSS bundles, the favicon and every /images/... file the bundle
references, then makes the copy self-contained:
  * removes the Kimi platform scripts (sdk-seed.js, publish.*.js and their inline helper),
  * rewrites absolute "/images/..." paths to "./images/..." so the site also works under a
    project sub-path such as https://<user>.github.io/SeekOptiX/.
"""
from __future__ import annotations

import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

UA = {"User-Agent": "Mozilla/5.0 (SeekOptiX site mirror)"}


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def save(out: Path, rel: str, data: bytes) -> None:
    p = out / rel.lstrip("./").lstrip("/")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    print(f"  {rel}  ({len(data):,} bytes)")


def main(src: str, out_dir: str) -> None:
    base = src.rstrip("/") + "/"
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    html = get(base).decode("utf-8")
    # strip the Kimi platform scripts
    html = re.sub(r'\s*<script[^>]*src="https://www\.kimi\.com/sdk-seed\.js"[^>]*>\s*</script>', "", html)
    html = re.sub(r'\s*<script>\s*const platformScript[\s\S]*?</script>', "", html)
    html = re.sub(r'\s*<script[^>]*src="https://statics\.kimi\.ai/[^"]*"[^>]*>\s*</script>', "", html)

    assets = re.findall(r'(?:src|href)="(\./[^"]+)"', html)
    print("Assets:")
    images: set[str] = set()
    for rel in assets:
        data = get(urljoin(base, rel))
        if rel.endswith((".js", ".css")):
            text = data.decode("utf-8")
            images |= set(re.findall(r'["\'(]/(images/[^"\')\s]+)', text))
            text = re.sub(r'(["\'(])/images/', r'\1./images/' if rel.endswith(".js") else r'\1../images/', text)
            data = text.encode("utf-8")
        save(out, rel, data)
    print("Images:")
    for rel in sorted(images):
        save(out, rel, get(urljoin(base, rel)))

    (out / "index.html").write_text(html, encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print("index.html written; Kimi scripts removed.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "site")
