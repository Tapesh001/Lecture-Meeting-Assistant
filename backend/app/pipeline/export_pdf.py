from html import escape
from threading import BoundedSemaphore

from playwright.sync_api import Error as BrowserError, sync_playwright

from app.config import PROJECT_ROOT
from app.pipeline.export import markdown

ASSETS = PROJECT_ROOT / "frontend" / "node_modules" / "katex" / "dist"
slots = BoundedSemaphore(2)
CSS = """
* { box-sizing: border-box } body { width:172mm; margin:0; color:#201c31; font:11pt/1.55 'Segoe UI',Arial,sans-serif;
  overflow-wrap:anywhere } header { border-bottom:2pt solid #6350a3; padding-bottom:10pt; margin-bottom:14pt }
header small { font-size:9pt; letter-spacing:.08em; color:#544483 } h1 { font-size:24pt; line-height:1.15; margin:7pt 0 }
h2 { font-size:15pt; color:#433468; margin:16pt 0 4pt; break-after:avoid } p {margin:4pt 0}
.caption { color:#565069; font-size:9pt; font-weight:600; margin:8pt 0 1pt; break-after:avoid }
.literal, pre { white-space:pre-wrap } pre {font-size:9pt} .bullet { padding-left:13pt; position:relative }
.bullet:before {content:'•';position:absolute;left:2pt;color:#6350a3} .katex-display {margin:6pt 0; text-align:left}
p {orphans:2; widows:2} .math {break-inside:avoid}
"""


def html_document(doc):
    sections = []
    for block in doc.blocks:
        text = escape(block.text)
        if block.kind in {"body", "bullet"}:
            sections.append(f'<div class="{block.kind}">{markdown.render(block.text)}</div>')
        elif block.kind == "formula":
            sections.append(f'<div class="math block">{text}</div>')
        elif block.kind == "heading":
            sections.append(f"<h2>{text}</h2>")
        else:
            sections.append(f'<p class="{block.kind}">{text}</p>')
    return ("<!doctype html><meta charset=utf-8><link rel=stylesheet href='https://pdf.invalid/katex.min.css'>"
            f"<style>{CSS}</style><header><small>LectureLens · {doc.material.title()}</small>"
            f"<h1>{escape(doc.title)}</h1></header>" + "".join(sections))


def render_pdf(doc):
    if not (ASSETS / "katex.min.js").is_file():
        raise RuntimeError("Install the frontend packages to enable PDF formulas.")
    with slots, sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except BrowserError:
            try:
                browser = pw.chromium.launch(channel="chrome")
            except BrowserError:
                raise RuntimeError("Install Chromium with python -m playwright install chromium to enable PDF export.") from None
        try:
            page = browser.new_page()
            # The renderer can load only installed KaTeX assets. All other resource requests are blocked.
            assets = {"https://pdf.invalid/katex.min.css": ASSETS / "katex.min.css"}
            assets.update({"https://pdf.invalid/fonts/" + f.name: f for f in (ASSETS / "fonts").glob("*.woff2")})
            def asset(route):
                path = assets.get(route.request.url)
                if path:
                    route.fulfill(path=path, headers={"Access-Control-Allow-Origin": "*"})
                else:
                    route.abort()
            page.route("**/*", asset)
            page.set_content(html_document(doc))
            page.add_script_tag(content=(ASSETS / "katex.min.js").read_text(encoding="utf-8"))
            page.evaluate("""async () => {
              for (const el of document.querySelectorAll('.math')) {
                katex.render(el.textContent, el, {displayMode: el.tagName === 'DIV', throwOnError:false,
                                                 trust:false, maxExpand:300});
              }
              await document.fonts.ready;
              for (const el of document.querySelectorAll('.katex')) {
                const width = el.getBoundingClientRect().width;
                if (width > document.body.clientWidth) el.style.fontSize = (document.body.clientWidth / width) + 'em';
              }
            }""")
            return page.pdf(format="A4", print_background=True, display_header_footer=True,
                            margin={"top":"17mm", "bottom":"18mm", "left":"19mm", "right":"19mm"},
                            header_template="<span></span>", footer_template=(
                                '<div style="width:100%;text-align:right;margin-right:19mm;font:9px sans-serif;color:#575168">'
                                'LectureLens &nbsp; · &nbsp; <span class="pageNumber"></span> / <span class="totalPages"></span></div>'))
        finally:
            browser.close()
