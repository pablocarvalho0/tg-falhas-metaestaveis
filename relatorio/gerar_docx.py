# Gera o relatório final do Lab Exame a partir de uma cópia do modelo .docx do Lucas.
# Uso: python -I -X utf8 build_relatorio.py <modelo.docx> <saida.docx> <dir_figuras>
import copy, re, sys
import docx
from docx.shared import Cm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

MODELO, SAIDA, FIGDIR = sys.argv[1], sys.argv[2], sys.argv[3]
d = docx.Document(MODELO)
body = d.element.body
els = list(body.iterchildren())
P = lambda el: docx.text.paragraph.Paragraph(el, d)

# ---------------------------------------------------------------- capa
def set_text(el, text):
    p = P(el)
    runs = p.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)

set_text(els[4], "LAB EXAME DE CSC-27 / CE-288")
set_text(els[5], "RELATÓRIO FINAL")
set_text(els[9], "Políticas de fila contra o laço de retry")
# subtítulo no parágrafo vazio logo abaixo do título
sub = P(els[10])
sub.alignment = 1
r = sub.add_run("medindo e evitando falhas metaestáveis")
r.font.name = "Times New Roman"; r.font.size = Pt(14)
set_text(els[13], "Equipe:")
set_text(els[14], "João Guerreiro")
ant = els[14]
for nome in ["Lucas de Sousa", "Marcelo Hippolyto", "Pablo Carvalho"]:
    novo = copy.deepcopy(els[14])
    ant.addnext(novo); set_text(novo, nome); ant = novo
for i in (15, 16, 17):          # compensa as 3 linhas acrescentadas
    body.remove(els[i])
set_text(els[20], "Professores:")
set_text(els[21], "Prof. Hirata e Prof.ª Juliana de Melo Bezerra")
data = P(els[23]); data.alignment = 1
r = data.add_run("Novembro de 2026"); r.font.name = "Times New Roman"; r.font.size = Pt(12)

# remove o corpo antigo (tudo depois da capa, menos o sectPr)
for el in els[24:]:
    if el.tag != qn("w:sectPr"):
        body.remove(el)
sectPr = body.find(qn("w:sectPr"))

# ---------------------------------------------------------------- helpers
def pPr(p, *, left=720, first=None, hanging=None, before=0, after=0, line=360,
        jc="both", keep=False, num=False, pb=False):
    ppr = p._p.get_or_add_pPr()
    if keep: ppr.append(OxmlElement("w:keepNext"))
    if pb: ppr.append(OxmlElement("w:pageBreakBefore"))
    if num:
        n = OxmlElement("w:numPr")
        il = OxmlElement("w:ilvl"); il.set(qn("w:val"), "0")
        ni = OxmlElement("w:numId"); ni.set(qn("w:val"), "1")
        n.append(il); n.append(ni); ppr.append(n)
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), str(before)); sp.set(qn("w:after"), str(after))
    sp.set(qn("w:line"), str(line)); sp.set(qn("w:lineRule"), "auto")
    ppr.append(sp)
    ind = OxmlElement("w:ind"); ind.set(qn("w:left"), str(left))
    if first is not None: ind.set(qn("w:firstLine"), str(first))
    if hanging is not None: ind.set(qn("w:hanging"), str(hanging))
    ppr.append(ind)
    j = OxmlElement("w:jc"); j.set(qn("w:val"), jc); ppr.append(j)

def runs(p, text, size=12, font="Times New Roman", bold_all=False):
    # **negrito**, *itálico*, [[pendência destacada]]
    for tok in re.split(r"(\*\*.+?\*\*|\*[^*]+?\*|\[\[.+?\]\])", text):
        if not tok: continue
        b = i = hl = False
        if tok.startswith("**"): tok, b = tok[2:-2], True
        elif tok.startswith("[["): tok, hl = "[" + tok[2:-2] + "]", True
        elif tok.startswith("*"): tok, i = tok[1:-1], True
        r = p.add_run(tok)
        r.font.name = font; r.font.size = Pt(size)
        r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:cs"), font)
        if b or bold_all: r.bold = True
        if i: r.italic = True
        if hl:
            h = OxmlElement("w:highlight"); h.set(qn("w:val"), "yellow")
            r._r.get_or_add_rPr().append(h)

def newp():
    p = d.add_paragraph()
    sectPr.addprevious(p._p)
    return p

fig_n = [0]; tab_n = [0]

def H(text, pb=False):
    p = newp(); pPr(p, left=720, hanging=360, before=240, keep=True, num=True, pb=pb)
    runs(p, text, bold_all=True)

def H2(text):
    p = newp(); pPr(p, left=720, before=200, keep=True, jc="left")
    runs(p, text, bold_all=True)

def T(text):
    p = newp(); pPr(p, left=720, first=720); runs(p, text)

def LI(text):
    p = newp(); pPr(p, left=1080, hanging=360); runs(p, "– " + text)

def QUOTE(text):
    p = newp(); pPr(p, left=1440, before=60, after=60); runs(p, text)
    p.runs[0].italic = True
    for r in p.runs: r.italic = True

def CODE(lines):
    for k, ln in enumerate(lines):
        p = newp(); pPr(p, left=1080, line=240, jc="left",
                        before=80 if k == 0 else 0, after=80 if k == len(lines) - 1 else 0)
        ppr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F2F2F2"); ppr.insert(0, shd)
        r = p.add_run(ln if ln else " "); r.font.name = "Consolas"; r.font.size = Pt(9)

def CAP(text):
    p = newp(); pPr(p, left=720, first=0, before=60, after=200, jc="center"); runs(p, text, size=11)

def FIG(path, width_cm, caption):
    p = newp(); pPr(p, left=720, first=0, before=120, line=240, jc="center", keep=True)
    p.add_run().add_picture(path, width=Cm(width_cm))
    fig_n[0] += 1; CAP(f"Figura {fig_n[0]}: {caption}")

def TAB(widths, header, rows, caption, size=11, align=None):
    tab_n[0] += 1
    tbl = d.add_table(rows=1 + len(rows), cols=len(widths))
    sectPr.addprevious(tbl._tbl)
    t = tbl._tbl
    tp = t.tblPr
    for ch in list(tp): tp.remove(ch)
    def el(tag, **attrs):
        e = OxmlElement(tag)
        for k, v in attrs.items(): e.set(qn("w:" + k), v)
        return e
    tw = el("w:tblW", w=str(sum(widths)), type="dxa"); tp.append(tw)
    tp.append(el("w:jc", val="center"))
    bd = el("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        bd.append(el("w:" + side, val="single", sz="8", space="0", color="000000"))
    tp.append(bd)
    tp.append(el("w:tblLayout", type="fixed"))
    mar = el("w:tblCellMar"); mar.append(el("w:left", w="80", type="dxa")); mar.append(el("w:right", w="80", type="dxa"))
    tp.append(mar)
    grid = t.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths): gc.set(qn("w:w"), str(w))
    allrows = [header] + rows
    for ri, (row, data_) in enumerate(zip(tbl.rows, allrows)):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(el("w:cantSplit"))
        if ri == 0: trPr.append(el("w:tblHeader"))
        for ci, (cell, txt) in enumerate(zip(row.cells, data_)):
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(el("w:tcW", w=str(widths[ci]), type="dxa"))
            if ri == 0: tcPr.append(el("w:shd", val="clear", color="auto", fill="D9D9D9"))
            tcPr.append(el("w:vAlign", val="center"))
            p = cell.paragraphs[0]
            a = "center" if ri == 0 else (align[ci] if align else "left")
            pPr(p, left=0, line=240, before=40, after=40, jc=a, keep=(ri == 0))
            runs(p, txt, size=size, bold_all=(ri == 0))
    CAP(f"Tabela {tab_n[0]}: {caption}")

# ================================================================= conteúdo
H("Motivação", pb=True)
T("Serviços distribuídos se protegem de falhas passageiras com **timeout e retry**. Num sistema "
  "assíncrono, o cliente não consegue distinguir um servidor lento de um servidor que parou: ele espera "
  "um tempo fixo, desiste e tenta de novo. Esse mecanismo, pensado para aumentar a disponibilidade, "
  "pode ter o efeito contrário.")
T("Quando uma dependência fica lenta (por exemplo, o banco de dados), os pedidos passam a esperar na "
  "fila do servidor além do timeout do cliente. O cliente desiste e faz retry, o que coloca um pedido "
  "novo na mesma fila. O servidor, porém, continua processando o pedido abandonado: é trabalho "
  "desperdiçado. Chegam mais tentativas do que o servidor consegue terminar, a fila não esvazia e o "
  "laço se realimenta.")
T("O resultado é uma **falha metaestável** (Bronson et al., 2021): o gatilho (o atraso no banco) vai "
  "embora, mas o sistema continua fora do ar, sustentado pela carga que ele mesmo gera. O sistema tem "
  "dois estados estáveis, um saudável e outro preso, e um empurrão passageiro basta para passar de um "
  "para o outro. Huang et al. (2022) analisaram 22 falhas desse tipo em 11 organizações, incluindo "
  "grandes incidentes de provedores de nuvem.")
T("**Problema atacado.** Que política de fila no servidor permite que um serviço volte ao normal "
  "depois de uma falha passageira, quando os clientes fazem retry? E quanto essa política custa quando "
  "nada está errado?")
T("**Desafio em Sistemas Distribuídos.** O problema não está num componente isolado: ele surge da "
  "interação entre cliente (timeout e política de retry), servidor (fila e workers) e dependência "
  "(banco). Reproduzi-lo exige carga aberta (taxa de chegada independente das respostas), injeção de "
  "falha controlada, medição com resolução de 1 s e cuidado para que o próprio ambiente de medição "
  "não seja o gatilho. Além disso, a decisão de descartar um pedido no servidor precisa de informação "
  "que só o cliente tem (o seu prazo), o que torna a solução também um problema de propagação de "
  "contexto entre processos.")

H("Trabalhos relacionados")
T("A Tabela 1 resume os trabalhos que serviram de base, o que cada um faz e o que deixa em aberto "
  "para o problema estudado aqui.")
TAB([2300, 3000, 2800],
    ["Trabalho", "O que faz", "O que deixa em aberto"],
    [["Bronson et al., HotOS 2021", "Nomeia o fenômeno e define os estados estável, vulnerável e metaestável.",
      "Não mede mitigações em bancada."],
     ["Huang et al., OSDI 2022", "Estuda 22 falhas metaestáveis reais em 11 organizações e publica reprodutores.",
      "Não compara políticas de fila do servidor sob o mesmo gatilho."],
     ["Alvaro et al., arXiv 2025", "Modela a metaestabilidade como processo estocástico (cadeia de Markov) e define probabilidades de escape.",
      "Modelo formal, sem confronto com uma bancada que compare políticas de fila."],
     ["Aderaldo et al., SP&E 2025", "Benchmark declarativo para avaliar padrões de resiliência (retry, circuit breaker) em microsserviços.",
      "Avalia o custo dos padrões sob taxas de falha, não a recuperação depois que o gatilho some."],
     ["Schroeder et al., NSDI 2006", "Mostra que carga fechada esconde sobrecarga.",
      "Base de método (justifica carga aberta); não trata o fenômeno."],
     ["Maurer, ACM Queue 2015 (Facebook)", "Propõe LIFO adaptativo e controle de fila por tempo de espera.",
      "Relato de engenharia, sem comparação controlada."],
     ["Nichols e Jacobson, ACM Queue 2012", "CoDel: controla a fila pelo tempo de espera, e não pelo tamanho.",
      "Pensado para filas de rede, não de aplicação."],
     ["Brooker, Amazon Builders' Library", "Timeouts, retries e backoff exponencial com jitter.",
      "Jitter espalha os retries no tempo, mas não reduz quantos são."],
     ["Beyer et al., SRE (Google), caps. 21–22", "Propagação de prazo (deadline) e descarte de carga.",
      "Recomendação qualitativa, sem medição."]],
    "Trabalhos relacionados e lacunas.", size=10)
T("**Gap.** As mitigações já existem na indústria (prazo propagado, LIFO adaptativo, backoff com "
  "jitter), mas aparecem descritas separadamente e sem uma comparação controlada, sob o mesmo gatilho "
  "e com as mesmas chegadas, de **qual delas tira o sistema do estado preso, em que carga e a que "
  "custo**.")

H("Objetivo")
T("Construir uma **bancada aberta e reprodutível** e usá-la para responder:")
QUOTE("Qual política de fila no servidor faz o serviço voltar ao normal depois de um atraso passageiro "
      "no banco, em cargas em que uma fila fixa fica presa? Quanto cada uma custa quando nada está "
      "errado? A resposta depende de como os clientes fazem retry?")
T("O trabalho evoluiu em duas etapas. A proposta (27/out) pretendia medir para quais cargas e "
  "políticas de retry o serviço não volta depois de um atraso no banco. O **experimento 1** respondeu "
  "que o laço fecha acima de cerca de 1/(N+1) da capacidade (N = número máximo de retries) e que "
  "backoff com jitter não resolve: ele espaça os retries, mas não reduz quantos são. Como o cliente "
  "não resolve, o **experimento 2**, foco deste relatório, desloca a atenção para o servidor e compara "
  "4 políticas de fila sob 2 políticas de retry, na mesma bancada. A mudança de foco está registrada em "
  "docs/decisoes/0002-pivo-politicas-de-fila.md.")

H("Proposta")
H2("4.1 Requisitos funcionais")
LI("Gerar carga aberta, com timeout e retry no cliente, em duas classes de timeout (impaciente e paciente).")
LI("Implementar no serviço 4 políticas de fila trocáveis em execução, sem reiniciar o serviço.")
LI("Injetar atraso no banco numa janela programada, sem alterar o código do serviço.")
LI("Medir, por segundo e por classe de cliente: fração respondida no prazo, trabalho desperdiçado, "
   "amplificação, descartes por motivo e tempo de recuperação.")
LI("Rodar a campanha inteira com um comando e exportar CSV e manifesto de cada execução.")
H2("4.2 Requisitos não funcionais")
LI("Capacidade μ e tempo de serviço Ŝ reprodutíveis (3 janelas dentro de ±5 %) e consistentes pela "
   "lei de Little (±3 %).")
LI("Rodar num laptop com Docker Compose, sem instalar nada no host além do Docker.")
LI("Comparação justa: mesmas chegadas para todas as configurações, ordem de execução embaralhada e "
   "descarte automático de execuções contaminadas pelo ambiente.")
H2("4.3 Arquitetura")
T("A Figura 1 mostra a bancada e a Tabela 2 descreve o papel de cada componente. Todos rodam em "
  "containers orquestrados pelo Docker Compose.")
FIG(f"{FIGDIR}/bancada.png", 15.0, "Bancada experimental: carga → serviço → Toxiproxy → Postgres, com "
    "Prometheus coletando métricas e o orquestrador controlando cada execução.")
TAB([2200, 5800],
    ["Componente", "Papel"],
    [["Serviço (Go)", "8 workers e fila de 64 posições; cada pedido faz uma consulta ao Postgres (~40 ms). "
      "Não cancela trabalho em andamento. Implementa as 4 políticas de fila."],
     ["Carga (k6)", "Chegadas abertas; classe impaciente (timeout 100 ms) e paciente (200 ms), 50 % cada; "
      "até N = 3 retries por pedido."],
     ["Toxiproxy", "Fica entre o serviço e o banco; acrescenta +200 ms a cada resposta durante 20 s."],
     ["Postgres 17", "Banco de dados real."],
     ["Prometheus", "Coleta métricas do serviço e do k6 a cada 1 s."],
     ["Orquestrador (Go)", "Calibra, troca a política, roda o k6, liga e desliga a falha e grava CSV e manifesto."],
     ["Análise (Python)", "Gera tabelas e figuras a partir dos CSV."]],
    "Componentes da bancada.")
H2("4.4 Políticas de retry no cliente")
LI("**Espera fixa:** depois de uma tentativa que falhou, espera 50 ms constantes e tenta de novo.")
LI("**Backoff exponencial com jitter:** antes do retry k, espera um tempo aleatório em "
   "[0, min(1 s, 100 ms · 2^(k−1))]. A espera cresce a cada falha e o sorteio evita que os clientes "
   "tentem de novo todos ao mesmo tempo.")
T("As duas fazem no máximo 3 retries (um pedido vira no máximo 4 tentativas), tratam timeout e 503 da "
  "mesma forma e começam igualmente pacientes: 50 ms é a primeira espera média do backoff.")
H2("4.5 Políticas de fila no servidor")
T("As quatro políticas usam a mesma fila física (Q = 64), os mesmos 8 workers e o mesmo trabalho. Só "
  "muda qual pedido o worker pega e quais são descartados (com um 503 imediato).")
LI("**1 · Fila fixa (referência):** FIFO; rejeita quem chega com a fila cheia; nunca descarta o que já "
   "está na fila. Com a fila cheia, um pedido espera ~330 ms, mais que o timeout de qualquer cliente.")
LI("**2 · Limite de tempo fixo:** na saída da fila, descarta quem esperou mais que W, com "
   "W = timeout médio − Ŝ − margem = 150 − 42 − 10 = 98 ms. Como o servidor não conhece o timeout de "
   "cada cliente, usa um limite único dimensionado para o cliente médio.")
LI("**3 · Prazo por pedido:** o cliente envia o próprio orçamento de tempo em cada tentativa "
   "(cabeçalho X-Budget-Ms). Na saída da fila, o servidor descarta quem não termina mais antes do "
   "próprio prazo: agora + Ŝ + margem > prazo. É a mesma regra do limite fixo, mas exata para cada "
   "cliente: 48 ms de espera útil para o impaciente e 148 ms para o paciente.")
LI("**4 · LIFO adaptativo** (Maurer, 2015): normalmente FIFO. Se a fila não esvazia há mais de 100 ms "
   "(detector de sobrecarga), passa a atender o pedido mais novo, que ainda consegue terminar no "
   "prazo, limpa os antigos que esperaram mais que W e, com a fila cheia, despeja o mais antigo.")
H2("4.6 Desenho experimental")
T("Fatorial completo: 4 políticas de fila × 2 políticas de retry × 4 cargas (20, 50, 70 e 90 % da "
  "capacidade) = 32 configurações. Cada execução tem 10 s de aquecimento, 30 s de regime (custo quando "
  "nada está errado), 20 s de falha (+200 ms no banco) e 90 s de recuperação. A métrica principal é a "
  "fração dos pedidos novos respondida dentro do timeout, por segundo e por classe de cliente; uma "
  "configuração **recuperou** quando voltou a 95 % do valor de regime.")
T("Com 3 retries, uma fila presa recebe 4 tentativas por pedido novo. Abaixo de 1/(N+1) = 25 % da "
  "capacidade essas tentativas ainda cabem, então até a fila fixa deve se recuperar a 20 %; de 50 a "
  "90 % a carga está acima dessa linha.")
T("Para garantir uma comparação justa: (i) o instante e a classe de cada pedido novo saem de um hash "
  "com semente, então as 8 configurações de uma mesma carga recebem exatamente os mesmos pedidos; "
  "(ii) a política é trocada com o serviço no ar, sem reiniciar; (iii) as execuções rodam em ordem "
  "embaralhada; (iv) execuções em que a máquina congelou por mais de 50 ms ou em que faltaram amostras "
  "são descartadas e repetidas.")

H("Protótipo")
H2("5.1 Implementação")
T("A Tabela 3 mostra como o código está organizado no repositório (pasta experimento/).")
TAB([2000, 4400, 1600],
    ["Parte", "Arquivos", "Linhas"],
    [["Serviço", "experimento/servidor/server.go, main.go", "~710"],
     ["Carga", "experimento/cliente/script.js", "~160"],
     ["Orquestrador", "experimento/orquestrador/*.go (com testes)", "~3.400"],
     ["Análise", "experimento/analise/analise.py, estatistica.py", "~420"],
     ["Modelo e simulação", "experimento/modelo-matematico/simulador.py", "~300"]],
    "Organização do código.", align=["left", "left", "center"])
T("O **serviço** mantém a fila protegida por um mutex e uma variável de condição; cada worker retira "
  "um item conforme a política ativa, que pode ser trocada por um endpoint de administração. Todo "
  "descarte é contado por motivo (full, expired, deadline, evicted, stale). O **cliente** k6 gera "
  "chegadas abertas a partir de uma semente e implementa o timeout, o retry e o envio do prazo. O "
  "**orquestrador** executa a calibração (mede μ e Ŝ), monta a ordem embaralhada das execuções, liga e "
  "desliga a falha no Toxiproxy nos instantes programados, verifica as guardas de medição e grava, para "
  "cada execução, um series.csv com resolução de 1 s e um manifesto.json (configuração, instantes reais "
  "da falha e versões).")
H2("5.2 Testes realizados")
LI("**Unitários:** 40 testes, 17 no serviço (políticas, descarte, detector de sobrecarga) e 23 no "
   "orquestrador (métricas e classificação de desfecho), mais go vet. Eles rodam dentro do build das "
   "imagens, então uma imagem só é criada se todos passarem.")
LI("**Calibração:** capacidade μ = 190,45 req/s e tempo de serviço Ŝ = 42,03 ms. As 3 medições "
   "concordam em 0,07 % e a lei de Little explica μ com erro de 0,14 %. W = 98 ms foi derivado de Ŝ.")
LI("**Guardas de medição:** congelamento do ambiente acima de 50 ms ou amostras faltando no Prometheus "
   "descartam a execução, que é repetida. Nenhuma iteração foi descartada pelo k6 (a carga continuou "
   "aberta) e não houve erros de cliente nem de banco.")
LI("**Validação independente por simulação:** um simulador de eventos discretos, escrito a partir da "
   "especificação das políticas, reproduz o desfecho das 32 configurações (seção 5.5).")
LI("**Reprodutibilidade:** a mesma campanha foi repetida numa segunda máquina (seção 5.4).")
H2("5.3 Resultados")
T("A Tabela 4 resume o desfecho das 32 execuções. A principal conclusão é que **a política de fila do "
  "servidor decide a recuperação**; trocar espera fixa por backoff com jitter não mudou nenhum "
  "desfecho.")
TAB([2300, 1450, 1450, 1450, 1450],
    ["Política de fila", "20 %", "50 %", "70 %", "90 %"],
    [["1 · Fila fixa", "recupera", "presa", "presa", "cai sem falha"],
     ["2 · Limite de tempo fixo", "recupera", "recupera", "impacientes presos", "cai sem falha"],
     ["3 · Prazo por pedido", "0 s", "0 s", "0 s", "0–1 s"],
     ["4 · LIFO adaptativo", "0 s", "0 s", "0 s", "0 s"]],
    "Visão geral dos desfechos por política de fila e carga (os tempos indicam quanto cada "
    "política levou para se recuperar; “cai sem falha” = entrou no estado preso durante o regime, "
    "antes de qualquer falha injetada).", align=["left", "center", "center", "center", "center"])
T("As Figuras 2 a 5 mostram as séries temporais de cada carga. Em cada painel, as linhas são as "
  "políticas de fila e as colunas, as políticas de retry; a linha azul é o goodput (respostas no "
  "prazo), a laranja é o trabalho desperdiçado e a faixa cinza marca a falha.")
FIG(f"{FIGDIR}/carga20.png", 12.5, "Carga de 20 % da capacidade: as 8 configurações se recuperam em 0 s.")
T("**20 %.** Até 4 tentativas por pedido cabem na capacidade (abaixo de 1/(N+1) = 25 %), então todas "
  "as configurações se recuperam. Isso confirma que as políticas novas não atrapalham o caso fácil.")
FIG(f"{FIGDIR}/carga50.png", 12.5, "Carga de 50 % da capacidade: a fila fixa fica presa; as demais se recuperam.")
T("**50 %.** A fila fixa fica presa com os dois clientes: ~190 req/s de trabalho desperdiçado e apenas "
  "0–0,7 % dos pedidos atendidos no prazo. O limite de tempo fixo se recupera em 1 s, mas, com espera "
  "fixa, os impacientes terminam em 90 %. Prazo por pedido e LIFO se recuperam em 0 s.")
FIG(f"{FIGDIR}/carga70.png", 12.5, "Carga de 70 % da capacidade: o limite de tempo fixo falha para os impacientes.")
T("**70 %.** O limite de tempo fixo falha para os impacientes: eles terminam com 0–3 % atendidos e "
  "~135 req/s desperdiçados, enquanto os pacientes continuam quase todos atendidos. O laço reaparece, "
  "confinado a uma classe de cliente. Com espera fixa, essa configuração cai aos 13 s, antes mesmo da "
  "falha. A fila fixa continua presa; prazo e LIFO se recuperam em 0 s.")
FIG(f"{FIGDIR}/carga90.png", 12.5, "Carga de 90 % da capacidade: só o prazo por pedido e o LIFO se recuperam.")
T("**90 %.** Fila fixa e limite fixo caem durante o regime, antes de qualquer falha. O prazo por "
  "pedido se recupera em 0–1 s, com ~3 descartes/s no regime e nenhum descarte desnecessário. O LIFO "
  "se recupera em 0 s, mas o detector dispara em rajadas normais (até 17 % do tempo de regime) e "
  "descarta até 6 req/s de pedidos que ainda poderiam ser atendidos.")
H2("5.4 Reprodutibilidade em duas máquinas")
T("Como uma falha metaestável depende de margens pequenas, a campanha foi repetida, sem mudar o código "
  "nem os parâmetros, numa segunda máquina bem diferente: um laptop Apple Silicon com Docker em VM de "
  "2 vCPU (máquina A, usada nas figuras) e uma VM x86 com 4 vCPU (máquina B). **31 das 32 "
  "configurações tiveram o mesmo desfecho** nas duas máquinas (na máquina B, μ = 197,04 req/s e "
  "Ŝ = 40,59 ms). A única divergência foi o momento em que o limite fixo com espera fixa quebrou a "
  "70 %: antes da falha na máquina A e depois dela na máquina B; o estado final (impacientes presos) "
  "foi o mesmo. Onde a política é robusta (prazo por pedido e LIFO) as máquinas concordam; onde ela é "
  "frágil (limite fixo), a máquina decide apenas quando ela quebra. Detalhes em "
  "experimento/reprodutibilidade.md.")
H2("5.5 Análise matemática e simulação")
T("A Tabela 5 resume as contas fechadas que explicam a bancada (detalhes e código em "
  "experimento/modelo-matematico/).")
TAB([2600, 2300, 3100],
    ["Grandeza", "Conta", "Valor"],
    [["Capacidade", "C/Ŝ", "190,5 req/s (medido: 190,45)"],
     ["Capacidade na falha", "C/(Ŝ + 200 ms)", "33 req/s"],
     ["Espera com fila cheia", "Q/μ", "336 ms > timeouts"],
     ["Amplificação no estado preso", "N + 1", "4 (medido: 4,00)"],
     ["Fronteira necessária", "μ/(N + 1)", "25 % de μ"]],
    "Grandezas do modelo (C = 8 workers, Q = 64, N = 3).", align=["left", "center", "left"])
T("**Por que o laço fecha.** Com a fila cheia, a espera (336 ms) é maior que os dois timeouts; então, "
  "na FIFO, todo pedido atendido já foi abandonado pelo cliente, e cada pedido novo gera N + 1 = 4 "
  "tentativas. O estado preso se sustenta se (N + 1)·λ ≥ μ, isto é, λ ≥ 25 % de μ. Isso explica a "
  "recuperação a 20 % e o estado preso a 50 %.")
T("**Por que o limite fixo falha.** W = 98 ms é maior que os 48 ms de espera útil do impaciente: o "
  "servidor começa trabalho que vai chegar tarde demais para esse cliente.")
FIG(f"{FIGDIR}/fronteira.png", 13.0, "Simulação: fração respondida no prazo nos últimos 30 s, em função da carga.")
T("O simulador de eventos discretos (Python, ~3 s por grade) reproduz o desfecho das 32 configurações, "
  "inclusive a queda antes da falha a 90 %. Para a fila fixa, com 10 sementes por carga, 0/10 ficam "
  "presas até 28 %, 7–8/10 a 32–34 % e 10/10 a partir de 36 % (Figura 6). Logo, μ/(N+1) é condição "
  "**necessária, mas não suficiente**: a transição é probabilística, como prevê a própria definição de "
  "metaestabilidade.")
H2("5.6 Como instalar e executar")
T("O único requisito no host é o Docker com Compose. Cada etapa é um comando:")
CODE(["cd experimento",
      "./bancada.sh testes          # build + 40 testes unitários",
      "./bancada.sh calibrar        # mede μ e Ŝ",
      "./experimentos.sh            # campanha completa",
      "./bancada.sh cenario -fila lifo -politica fixed -carga 70   # uma execução",
      "./bancada.sh analise --varredura principal                  # tabelas e figuras",
      "python3 modelo-matematico/simulador.py grade  # simulação"])
T("Cada execução grava series.csv (resolução de 1 s) e manifesto.json. O código está em "
  "https://github.com/pablocarvalho0/tg-falhas-metaestaveis.")

H("Conclusões")
T("**Objetivo retomado.** O trabalho buscou descobrir qual política de fila tira um serviço do estado "
  "metaestável criado por retries depois de uma falha passageira, e a que custo.")
LI("**Quem decide a recuperação é a fila do servidor, não o cliente.** Backoff com jitter espaça os "
   "retries, mas não reduz quantos são, e não mudou nenhum desfecho.")
LI("**Um limite de tempo precisa casar com o timeout de cada cliente.** Um limite único, dimensionado "
   "para o cliente médio, recria o laço para os clientes mais impacientes, e pode disparar até sem "
   "falha injetada.")
LI("**O prazo por pedido foi a melhor política única:** recuperou em todas as configurações, sem "
   "trabalho desperdiçado, sem descarte desnecessário e com o menor custo em regime. A exigência "
   "prática é que o cliente propague o próprio prazo, como fazem os deadlines do gRPC.")
LI("**O LIFO adaptativo funciona sem precisar do prazo do cliente**, mas sob carga alta o detector "
   "dispara em rajadas normais e descarta pedidos úteis.")
LI("**Um modelo simples prevê a bancada** e mostra onde ele próprio deixa de valer: μ/(N+1) é só um "
   "limite inferior, e a transição real é probabilística.")
T("**Implicações.** Na prática, o resultado sugere que proteger um serviço contra falhas metaestáveis "
  "é responsabilidade do servidor, e que propagar prazos entre processos é uma informação barata que "
  "permite descartar exatamente o trabalho inútil. Teoricamente, a bancada confirma de forma "
  "controlada o modelo de estados estável/vulnerável/metaestável: a configuração frágil (limite fixo "
  "a 70 %) caiu antes ou depois da falha dependendo da máquina, mas sempre caiu.")
T("**Limitações.** Duas máquinas com poucos núcleos, cujas engasgadas podem servir de gatilho; um "
  "único tipo de falha; tempo de serviço quase constante; “preso” significa preso durante os 90 s "
  "observados; W e a janela do detector do LIFO não foram otimizados por política; retries limitados, "
  "sem retry budget.")
T("**Trabalhos futuros (TG).**")
LI("Medir na bancada a transição entre 25 e 40 % prevista pela simulação.")
LI("Limite fixo ajustado para o menor timeout (W = 48 ms), para mostrar o outro lado do trade-off.")
LI("Tempo de serviço variável (o Ŝ usado pelo prazo por pedido fica impreciso) e serviços em cadeia "
   "(propagação de prazo por vários saltos).")
LI("Retry budget e circuit breaker combinados com as políticas de fila.")
LI("Modelo analítico de filas para a probabilidade de ficar preso.")

H("Organização do grupo")
T("A Tabela 6 indica como cada aluno contribuiu. O trabalho foi dividido pelos componentes da "
  "bancada, de forma que cada integrante foi responsável por uma parte da implementação e da análise "
  "técnica; as decisões de desenho e a interpretação dos resultados foram discutidas por toda a equipe.")
TAB([2000, 5000, 1000],
    ["Aluno", "Atividades", "%"],
    [["João Guerreiro", "Cliente de carga em k6 (experimento/cliente/): chegadas abertas geradas a partir de "
      "semente, duas classes de timeout, políticas de retry (espera fixa e backoff exponencial com jitter) e "
      "envio do prazo (X-Budget-Ms). Infraestrutura em Docker Compose: Postgres, Toxiproxy e Prometheus.", "25 %"],
     ["Lucas de Sousa", "Serviço em Go (experimento/servidor/): fila, workers e as 4 políticas de fila (fila "
      "fixa, limite de tempo fixo, prazo por pedido e LIFO adaptativo), troca de política em execução, métricas "
      "de descarte por motivo e 17 testes unitários. Redação do relatório final.", "25 %"],
     ["Marcelo Hippolyto", "Orquestrador em Go (experimento/orquestrador/): calibração de μ e Ŝ, campanha em "
      "ordem embaralhada, injeção da falha, guardas de medição, gravação de CSV e manifesto e 23 testes "
      "unitários. Execução das campanhas nas duas máquinas e estudo de reprodutibilidade.", "25 %"],
     ["Pablo Carvalho", "Concepção e escopo do trabalho (decisões 0001 e 0002 e fundamentação conceitual). "
      "Análise matemática e simulador de eventos discretos (experimento/modelo-matematico/). Análise em "
      "Python (tabelas e figuras) e apresentação.", "25 %"]],
    "Contribuição de cada aluno (a coluna % soma 100 %).", align=["left", "left", "center"])

H("Uso de IA")
T("[[Preencher pela equipe: onde e como a IA foi usada (por exemplo, dúvidas de Go e k6, revisão de "
  "texto, apoio na escrita de documentos), por pessoa, e o que foi concebido, implementado e verificado "
  "pela própria equipe: concepção do experimento, decisões de desenho, execução das campanhas e "
  "verificação dos resultados.]]")

p = newp(); pPr(p, left=720, before=360, keep=True, jc="left"); runs(p, "Referências", bold_all=True)
for ref in [
    "ALVARO, P.; ISAACS, R.; MAJUMDAR, R.; MUNISWAMY-REDDY, K.-K.; SALAMATI, M.; SOUDJANI, S. "
    "*Formal Analysis of Metastable Failures in Software Systems.* arXiv:2510.03551, 2025.",
    "ADERALDO, C. M. et al. *A declarative approach and benchmark tool for controlled evaluation of "
    "microservice resiliency patterns.* Software: Practice and Experience, v. 55, n. 1, p. 170–192, 2025.",
    "BEYER, B. et al. *Site Reliability Engineering*, caps. 21–22. O'Reilly, 2016.",
    "BRONSON, N.; AGHAYEV, A.; CHARAPKO, A.; ZHU, T. *Metastable Failures in Distributed Systems.* HotOS, 2021.",
    "BROOKER, M. *Timeouts, retries, and backoff with jitter.* Amazon Builders' Library.",
    "HUANG, L. et al. *Metastable Failures in the Wild.* OSDI, 2022.",
    "MAURER, B. *Fail at Scale.* ACM Queue, v. 13, n. 8, 2015.",
    "NICHOLS, K.; JACOBSON, V. *Controlling Queue Delay.* ACM Queue, v. 10, n. 5, 2012.",
    "SCHROEDER, B.; WIERMAN, A.; HARCHOL-BALTER, M. *Open Versus Closed: A Cautionary Tale.* NSDI, 2006.",
]:
    p = newp(); pPr(p, left=1080, hanging=360, after=80, line=276, jc="both"); runs(p, ref, size=11)

d.save(SAIDA)
print("ok", SAIDA, "figuras", fig_n[0], "tabelas", tab_n[0])
