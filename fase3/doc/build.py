import pathlib, html, sys
from playwright.sync_api import sync_playwright
from pypdf import PdfWriter, PdfReader
base = pathlib.Path(__file__).parent
prompt = (base.parent / "prompts" / "v7.md").read_text(encoding="utf-8").strip()
body = (base / "head.part").read_text(encoding="utf-8")
for s in ["s1", "s2", "s3", "s4", "s5"]:
    body += (base / f"{s}.part").read_text(encoding="utf-8")
body = body.replace("<!--PROMPT-->", html.escape(prompt)) + "\n</body></html>"
(base / "body.html").write_text(body, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page()
    for name in ("cover.html", "body.html"):
        pg.goto((base / name).as_uri()); pg.wait_for_timeout(400)
        pg.pdf(path=str(base / name.replace(".html", ".pdf")), prefer_css_page_size=True, print_background=True)
    b.close()
w = PdfWriter()
for f in ("cover.pdf", "body.pdf"):
    for page in PdfReader(str(base / f)).pages: w.add_page(page)
w.add_metadata({"/Title": "Proyecto Integrador · Fase 3 · RAG, despliegue y operación de JulIA", "/Author": "Juan Fratta"})
out = sys.argv[1] if len(sys.argv) > 1 else str(base / "Fase3.pdf")
with open(out, "wb") as fh: w.write(fh)
print(out, len(PdfReader(out).pages), "páginas")
