#!/usr/bin/env python3
"""Reproduz no terminal duas execuções REAIS já gravadas (demo/dados).

Não usa Docker nem rede e não mede nada: lê os números gravados e os mostra
na ordem da execução normal. A tela diz o tempo todo que é uma reprodução.

    ./bancada.sh demo               4× mais rápido que o real (~35 s)
    ./bancada.sh demo --pausar      espera ENTER entre as etapas
    ./bancada.sh demo --ritmo 1     tempo real
    ./bancada.sh demo --ritmo 0     sem espera (ensaio)
"""
import argparse
import csv
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

DADOS = Path(__file__).resolve().parent / "dados"
COR = sys.stdout.isatty()
NOMES = {"fifo": "FILA FIXA (baseline)", "deadline": "PRAZO POR PEDIDO"}
FASES = {"aquecimento": "aquecimento", "regime": "regime",
         "atraso": "FALHA +200ms", "recuperacao": "recuperação"}


def cor(codigo, txt):
    return f"\033[{codigo}m{txt}\033[0m" if COR else txt


def local(iso):
    t = datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    return t.astimezone(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")


def carregar(fila):
    man = json.loads((DADOS / fila / "manifesto.json").read_text())
    with (DADOS / fila / "series.csv").open() as f:
        return man, list(csv.DictReader(f))


def etapa(n, titulo, args):
    print()
    if args.pausar and n > 1:
        input(cor("2", "  [ENTER para continuar] "))
    print(cor("1;36", f"[{n}/5] {titulo}"), flush=True)
    if args.ritmo > 0:
        time.sleep(0.8)


def barra(valor, total, largura=20):
    n = max(0, min(largura, round(valor / total * largura))) if total else 0
    return "█" * n + "·" * (largura - n)


def reproduzir(n, fila, args):
    man, linhas = carregar(fila)
    c, r = man["cenario"], man["resumo"]
    etapa(n, f"Cenário: {NOMES[fila]}, carga {c['carga_pct']:.0f} % ({c['taxa_req_s']:.0f} req/s)", args)
    print(cor("2", f"  comando original: ./bancada.sh cenario -fila {fila} -politica {c['politica']} -carga {c['carga_pct']:.0f} "
              + " ".join(f"-{k[:-2]} {v}" for k, v in man["config"]["fases"].items())))
    vel = f"{args.ritmo:g}×" if args.ritmo else "sem espera"
    print(cor("33", f"  REPRODUÇÃO ({vel}) da execução de {local(man['t0'])}"))
    print(cor("1", "   t(s) fase          no prazo/s                 tentativas/s  perdido/s  fila"))
    anterior = None
    for l in linhas:
        fase, t = l["fase"], int(l["t_s"])
        ok, tent = float(l["sucesso"]), float(l["tentativas"])
        ruim, q = float(l["desperdicados"]), float(l["fila"])
        if fase != anterior and fase == "atraso":
            print(cor("1;31", "   >>> Toxiproxy: +200 ms no banco"))
        if fase != anterior and fase == "recuperacao":
            print(cor("1;33", "   >>> falha REMOVIDA: o sistema volta sozinho?"))
        anterior = fase
        verde = ok >= 0.5 * c["taxa_req_s"]
        print(f"   {t:>4} {FASES[fase]:<13} " + cor("32" if verde else "31", barra(ok, c["taxa_req_s"]))
              + f" {ok:>5.0f}  {tent:>11.0f} {ruim:>10.0f} {q:>5.0f}", flush=True)
        if args.ritmo > 0:
            time.sleep(1 / args.ritmo)
    volta = f"{r['tempo_recuperacao_s']} s" if r["recuperou"] else "não"
    print(cor("1;32" if r["recuperou"] else "1;31",
              f"   desfecho: {r['desfecho'].upper()} | recuperação: {volta} | amplificação final: {r['final_amplificacao']:.2f}"))
    return r


def main():
    ap = argparse.ArgumentParser(prog="bancada.sh demo")
    ap.add_argument("--ritmo", type=float, default=4, help="velocidade (1 = tempo real, 0 = sem espera)")
    ap.add_argument("--pausar", action="store_true", help="espera ENTER entre as etapas")
    args = ap.parse_args()
    if args.ritmo < 0:
        ap.error("--ritmo não pode ser negativo")

    cal = json.loads((DADOS / "calibracao.json").read_text())
    man, _ = carregar("fifo")
    cfg, svc = man["config"], man["servico"]
    print(cor("1;33", "REPRODUÇÃO de execuções reais gravadas (não está medindo agora)"))

    etapa(1, "Bancada", args)
    print("  k6 (clientes) → serviço Go → Toxiproxy (falha) → Postgres; Prometheus coleta a cada 1 s")
    print(f"  {svc['workers']} workers, fila de {svc['queue_capacity']}, timeouts de 100 e 200 ms, {man['cenario']['max_retries']} retries")

    etapa(2, f"Calibração (gravada em {local(cal['quando'])})", args)
    for m in cal["medidas"]:
        print(f"  repetição {m['rep']}: μ = {m['mu_req_s']:.2f} req/s, serviço {m['tempo_servico_ms']:.2f} ms")
    print(cor("32" if cal["aprovado"] else "31",
              f"  μ = {cal['mu_req_s']:.2f} req/s, Ŝ = {cal['s_hat_ms']:.2f} ms, desvio {cal['desvio_max_pct']:.2f} % → "
              + ("aprovado" if cal["aprovado"] else "REPROVADO")))

    res = {f: reproduzir(i, f, args) for i, f in ((3, "fifo"), (4, "deadline"))}

    etapa(5, f"Comparação: últimos {cfg['janela_final_s']} s, com a falha já removida", args)
    print(cor("1", f"  {'':<24}{'atendidos':>10}{'amplificação':>14}{'perdido/s':>11}{'recuperação':>13}"))
    for f, r in res.items():
        volta = f"{r['tempo_recuperacao_s']} s" if r["recuperou"] else "não"
        print(cor("32" if r["recuperou"] else "31",
                  f"  {NOMES[f]:<24}{r['final_fracao_atendida'] * 100:>9.0f}%{r['final_amplificacao']:>14.2f}"
                  f"{r['final_desperdicados_s']:>11.0f}{volta:>13}"))
    print(cor("2", "  uma execução por política; dados em demo/dados"))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\033[0m" if COR else "")
        sys.exit(130)
