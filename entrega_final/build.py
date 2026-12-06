import pathlib, sys, re
from playwright.sync_api import sync_playwright
from pypdf import PdfWriter, PdfReader
base = pathlib.Path(__file__).parent
partes = ["i1", "i2", "i3", "i4", "i45", "i5", "i6", "refs", "anexo"]
body = (base / "head.part").read_text(encoding="utf-8") + (base / "extra.css").read_text(encoding="utf-8")
for s in partes: body += (base / f"{s}.part").read_text(encoding="utf-8")
body += "\n</body></html>"
(base / "body.html").write_text(body, encoding="utf-8")
TIT = [("intro", "Introducción"), ("f1", "1. Fase 1: el problema y el diseño conceptual"), ("f2", "2. Fase 2: diseño conversacional y de prompts"),
       ("f3", "3. Fase 3: implementación, integración y despliegue"), ("f4", "4. Fase 4: optimización, evaluación y auditoría ética"),
       ("f45", "5. Evolución del sistema y trazabilidad de las devoluciones"), ("f5", "6. Estado final y acceso al asistente"), ("f6", "7. Valoración crítica integrada"), ("refs", "Referencias"), ("anexo", "Anexo. Declaración de gobernanza de JulIA")]
def indice(pags):
    filas = "".join(f'<tr><td>{t}</td><td class="n">{pags.get(k, "")}</td></tr>' for k, t in TIT)
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 2.4cm 2.4cm; }} html {{ font-family: "Liberation Serif", serif; font-size: 11.5pt; color: #1a1a1a; }}
h2 {{ font-size: 15pt; color: #1f3a5f; margin: 0 0 14pt 0; }} table {{ width: 100%; border-collapse: collapse; line-height: 1.5; }}
td {{ padding: 5pt 0; border-bottom: 0.4pt dotted #b7c0cc; }} td.n {{ text-align: right; width: 12%; }}</style></head>
<body><h2>Índice</h2><table>{filas}</table></body></html>"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page()
    for name in ("cover.html", "body.html"):
        pg.goto((base / name).as_uri()); pg.wait_for_timeout(500)
        pg.pdf(path=str(base / name.replace(".html", ".pdf")), prefer_css_page_size=True, print_background=True)
    R = PdfReader(str(base / "body.pdf")); pags = {}
    marcas = {"intro": "Introducción", "f1": "1. Fase 1: el problema", "f2": "2. Fase 2: diseño conversacional", "f3": "3. Fase 3: implementación",
              "f4": "4. Fase 4: optimización", "f45": "5. Evolución del sistema y trazabilidad", "f5": "6. Estado final y acceso", "f6": "7. Valoración crítica integrada", "refs": "Referencias\n", "anexo": "Anexo. Declaración de gobernanza"}
    for i, page in enumerate(R.pages, 1):
        tx = page.extract_text()
        for k, m in marcas.items():
            if k not in pags and m.strip() in tx and (k != "refs" or tx.strip().split("\n")[1:2] and "Referencias" in tx.split("\n", 3)[-1][:40] or "Anthropic. (2024" in tx):
                pags[k] = i
    (base / "indice.html").write_text(indice(pags), encoding="utf-8")
    pg.goto((base / "indice.html").as_uri()); pg.wait_for_timeout(300)
    pg.pdf(path=str(base / "indice.pdf"), prefer_css_page_size=True, print_background=True)
    b.close()
w = PdfWriter()
for f in ("cover.pdf", "indice.pdf", "body.pdf"):
    for page in PdfReader(str(base / f)).pages: w.add_page(page)
w.add_metadata({"/Title": "Proyecto Integrador · Informe técnico integrador · JulIA", "/Author": "Juan Marcelo Fratta"})
out = sys.argv[1] if len(sys.argv) > 1 else str(base / "Informe_integrador_JulIA.pdf")
with open(out, "wb") as fh: w.write(fh)
print(out, len(PdfReader(out).pages), "páginas en total ·", len(R.pages), "del cuerpo ·", pags)
