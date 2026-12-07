#!/usr/bin/env python3
"""Mirror the SeekOptiX site (a static Vite/React build) into a folder for GitHub Pages.

    python3 scripts/mirror.py https://nko5hmjm6afsg.ok.kimi.link site [--lang en|zh]

Downloads index.html, the JS/CSS bundles, the favicon and every image/media file the bundle
references, then makes the copy self-contained:
  * removes the Kimi platform scripts (sdk-seed.js, publish.*.js and their inline helper),
  * finds every absolute media path in the bundle ("/images/...", "/partners/...", any folder),
    downloads it, and rewrites it to a relative path so the site also works under a sub-path,
  * with --lang en (default), makes English the starting language (the 中 button switches to
    Chinese) and gives index.html an English lang/title/description.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

UA = {"User-Agent": "Mozilla/5.0 (SeekOptiX site mirror)"}
MEDIA = r"(?:png|jpe?g|webp|avif|svg|gif|ico|mp4|webm|mov|pdf|woff2?|ttf|otf)"
# a quoted (or url(...)) absolute path such as "/partners/pumch.webp" — not "//host/..." and not "/assets/" chunks
ABS = re.compile(r'(["\'`(])/((?!/)[A-Za-z0-9_.-]+/[^"\'`)\s]*?\.' + MEDIA + r')(?=["\'`)?#])')


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def save(out: Path, rel: str, data: bytes) -> None:
    p = out / rel.lstrip("./").lstrip("/")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    print(f"  {rel}  ({len(data):,} bytes)")


EN_HEAD = {
    "title": "SeekOptiX | Live-Cell Pathology Imaging",
    "description": ("SeekOptiX live-cell pathology imaging system based on D-FFOCT: no sectioning or staining, "
                    "dynamic images of tissue cells within minutes."),
}


def set_default_language(js: str, lang: str) -> str:
    """The app keeps the language in `const [h, f] = R.useState("zh")`, next to `o = T => h === "en" ? ...`."""
    pat = re.compile(r'(\[(\w+),\w+\]=\w+\.useState\()"(?:zh|en)"(\),\w+=\w+=>\2==="en")')
    js, n = pat.subn(lambda m: f'{m.group(1)}"{lang}"{m.group(3)}', js)
    if n != 1:
        raise SystemExit(f"could not find the language state in the bundle (matches: {n})")
    return js


def english_head(html: str) -> str:
    html = re.sub(r'<html lang="[^"]*"', '<html lang="en"', html, count=1)
    html = re.sub(r"<title>.*?</title>", f"<title>{EN_HEAD['title']}</title>", html, count=1, flags=re.S)
    html = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + EN_HEAD["description"] + m.group(2), html, count=1)
    return html


def apply_fixes(js: str) -> str:
    """Exact corrections listed in scripts/fixes.json (e.g. wrong units in the spec table)."""
    path = Path(__file__).with_name("fixes.json")
    if not path.exists():
        return js
    for find, repl in json.loads(path.read_text(encoding="utf-8")).get("js", []):
        if find in js:
            js = js.replace(find, repl)
            print(f"  fix applied: {find} -> {repl}")
        elif repl not in js:
            print(f"  WARNING: fix not applied, text not found: {find}")
    return js


def main(src: str, out_dir: str, lang: str = "en") -> None:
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
            images |= {m.group(2) for m in ABS.finditer(text)}
            prefix = "./" if rel.endswith(".js") else "../"      # CSS urls resolve from assets/
            text = ABS.sub(lambda m: m.group(1) + prefix + m.group(2), text)
            if rel.endswith(".js") and "useState(" in text and '==="en"' in text:
                text = set_default_language(text, lang)
                text = apply_fixes(text)
                print(f"  default language -> {lang}")
            data = text.encode("utf-8")
        if rel.endswith((".js", ".css")):        # new name per content, so browsers never reuse a stale copy
            stem, ext = rel.rsplit(".", 1)
            new_rel = f"{stem}.{hashlib.sha1(data).hexdigest()[:8]}.{ext}"
            html = html.replace(f'"{rel}"', f'"{new_rel}"')
            rel = new_rel
        save(out, rel, data)
    print("Media:")
    missing = []
    for rel in sorted(images):
        try:
            save(out, rel, get(urljoin(base, rel)))
        except Exception as e:                      # keep going; report at the end
            missing.append(rel)
            print(f"  ! {rel}: {e}")
    if missing:
        print(f"WARNING: {len(missing)} file(s) could not be downloaded: {missing}")

    if lang == "en":
        html = english_head(html)
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print("index.html written; Kimi scripts removed.")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--lang")]
    lang = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--lang=")), "en")
    main(args[0], args[1] if len(args) > 1 else "site", lang)
