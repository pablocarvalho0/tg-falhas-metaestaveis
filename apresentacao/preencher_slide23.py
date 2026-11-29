# Preenche a tabela "Quem fez o quê" (slide 23) da apresentação v2, sem mexer no resto do PDF.
# Uso: python -I -X utf8 slide23.py <apresentacao_v2.pdf> <saida.pdf>
import pymupdf, sys
d = pymupdf.open(sys.argv[1]); p = d[22]
bg = (0.9882, 0.9882, 0.9843)
rows = [(244, 296), (296, 348), (348, 400), (400, 452)]
acts = [
    ("Cliente de carga (k6): chegadas abertas com semente, 2 classes de timeout, espera fixa e backoff + jitter, envio do prazo · infraestrutura Docker (Postgres, Toxiproxy, Prometheus)", 2),
    ("Serviço em Go: fila, workers e as 4 políticas de fila, métricas de descarte, 17 testes · relatório final", 1),
    ("Orquestrador em Go: calibração, campanha embaralhada, injeção da falha, guardas, CSV e manifesto, 23 testes · campanhas nas duas máquinas", 2),
    ("Concepção e escopo (decisões 0001 e 0002) · análise matemática e simulação · análise em Python e apresentação", 1),
]
for y0, y1 in rows:
    p.add_redact_annot(pymupdf.Rect(362, y0 + 3, 1124, y1 - 3), fill=bg)
p.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
arch = pymupdf.Archive("C:/Windows/Fonts")
css = "@font-face {font-family: seg; src: url(segoeui.ttf);} * {font-family: seg; color: #0b0b0b; margin:0; line-height:1.25;}"
def altura(html, w):
    tmp = pymupdf.open(); tp = tmp.new_page(width=1200, height=675)
    spare, _ = tp.insert_htmlbox(pymupdf.Rect(0, 0, w, 300), html, css=css, archive=arch, scale_low=1)
    return 300 - spare
for (y0, y1), (t, _) in zip(rows, acts):
    meio = y0 + 26                      # centro dos nomes na mesma linha
    html = f'<p style="font-size:13.5pt">{t}</p>'
    h = altura(html, 696)
    p.insert_htmlbox(pymupdf.Rect(364, meio - h / 2, 1060, meio + h / 2 + 40), html, css=css, archive=arch, scale_low=1)
    hp = '<p style="font-size:17pt">25 %</p>'
    h = altura(hp, 60)
    p.insert_htmlbox(pymupdf.Rect(1071.5, meio - h / 2, 1131, meio + h / 2 + 20), hp, css=css, archive=arch, scale_low=1)
d.save(sys.argv[2], garbage=3, deflate=True)
