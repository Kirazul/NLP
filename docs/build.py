"""Build the PDF documents: docs/*.md + results/*.json -> ../*.pdf (needs Microsoft Edge or Chrome).

    uv run --group docs python docs/build.py            (or: docs/build.py report)

A number is never typed by hand: {{category/test/B1/macro_f1:.3f}} is read in results/category.json.
"""

import base64
import json
import mimetypes
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown
import pymupdf
from pygments.formatters import HtmlFormatter

DOCS = Path(__file__).parent
OUT = DOCS.parent.parent
NAMES = {"report": "ComplaintLens - Technical report.pdf", "guide": "ComplaintLens - Complete guide.pdf",
         "slides": "ComplaintLens - Slides.pdf"}
RESULTS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (DOCS.parent / "results").glob("*.json")}
BROWSERS = ["msedge", "chrome", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe"]


def number(m: re.Match[str]) -> str:
    path, _, style = m[1].partition(":")
    value, key = RESULTS, ""
    for part in path.split("/"):
        key += part
        if isinstance(value, list) or key in value:
            value, key = value[int(key) if isinstance(value, list) else key], ""
        else:
            key += "/"  # the name itself contains a slash
    if key:
        raise KeyError(path)
    return format(value, style).replace("-", "−") if style else str(value)


def picture(m: re.Match[str]) -> str:
    file = DOCS / m[1]
    kind = mimetypes.guess_type(file.name)[0]
    return f'src="data:{kind};base64,{base64.b64encode(file.read_bytes()).decode()}"'


def build(name: str) -> None:
    text = (DOCS / f"{name}.md").read_text(encoding="utf-8")
    head, text = text.removeprefix("---\n").split("\n---\n", 1)
    meta = {k.strip(): v.strip() for k, v in (line.split(":", 1) for line in head.splitlines())}
    text = re.sub(r"\{\{(.+?)\}\}", number, text)
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "codehilite", "attr_list", "md_in_html", "toc", "sane_lists"],
        extension_configs={"codehilite": {"guess_lang": False}, "toc": {"toc_depth": "2-2"}})
    body = re.sub(r'src="(?!data:)([^"]+)"', picture, body)
    css = (DOCS / "style.css").read_text(encoding="utf-8") + HtmlFormatter(style="friendly").get_style_defs(".codehilite")
    if name == "slides":
        body = "".join(f"<section>{s}</section>" for s in body.split("<hr />"))
    else:
        body = (f'<header><h1>{meta["title"]}</h1><p class="sub">{meta["subtitle"]}</p>'
                f'<p>{meta["team"]}<br>{meta["course"]}<br>{meta["date"]}</p></header>{body}')
    page = (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{meta["title"]}</title>'
            f'<style>{css}</style><body class="{name}">{body}</body></html>')
    browser = next(b for b in BROWSERS if shutil.which(b))
    target = OUT / NAMES[name]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        html, raw = Path(folder) / "page.html", Path(folder) / "raw.pdf"
        html.write_text(page, encoding="utf-8")
        subprocess.run([shutil.which(browser), "--headless=new", "--disable-gpu", "--no-first-run",
                        f"--user-data-dir={folder}/profile", "--no-pdf-header-footer",
                        "--generate-pdf-document-outline", f"--print-to-pdf={raw}", html.as_uri()],
                       check=True, capture_output=True, timeout=120)
        with pymupdf.open(raw) as pdf:
            for i, p in enumerate(pdf, 1):
                place = (p.rect.width - 50, p.rect.height - 18) if name == "slides" else (p.rect.width / 2 - 10, p.rect.height - 22)
                p.insert_text(place, f"{i} / {len(pdf)}", fontsize=8, color=(0.5, 0.5, 0.55))
            pdf.set_metadata({"title": meta["title"], "author": meta["team"]})
            pdf.save(target, garbage=3, deflate=True)
            print(target.name, len(pdf), "pages")
    shutil.copy(target, DOCS / f"{name}.pdf")


if __name__ == "__main__":
    for document in sys.argv[1:] or [n for n in NAMES if (DOCS / f"{n}.md").exists()]:
        build(document)
