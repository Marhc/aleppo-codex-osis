#!/usr/bin/env python3
"""Compara modelos treinados com o texto já decidido pelos revisores (critério em leitor/comparacao/README.md).

    placar.py COLUNA [COLUNA ...]

Erros de letras, vogais e acentos, com sinais de mesma forma unidos, e intervalo de 95% por sorteio de linhas.
"""
import collections, os, random, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(AQUI), AQUI]
import aleppo as A
import treinar as R

CAMADAS = ('letras', 'vogais', 'acentos')
LEITURAS = {'leitor-v2': ('leituras', '{}', 'B.txt'), 'near-aleppo-actions': ('leitor', 'comparacao', 'near-aleppo-actions', '{}.txt'),
            'leitor-v2-capturas': ('leitor', 'comparacao', 'leitor-v2-capturas', '{}.txt'), 'near-aleppo-colab': ('leitor', 'comparacao', 'near-aleppo-colab', '{}.txt'),
            'leitura A': ('leituras', '{}', 'A.txt'), **{n: ('leitor', 'comparacao', n, '{}.txt') for n in sorted(os.listdir(os.path.join(AQUI, 'comparacao'))) if n.startswith('codice-')}}
PARES = (('leitor-v2', 'near-aleppo-actions'), ('leitor-v2-capturas', 'near-aleppo-colab'),
         *(('near-aleppo-actions', n) for n in LEITURAS if n.startswith('codice-')))


def linhas(caminho):
    with open(caminho, encoding='utf-8') as f:
        return {n: t.replace('~', '').replace('?', '') for n, t in (x.split(' ', 1) for x in f.read().splitlines() if x.strip())}


def main(nomes):
    certo, total = {}, collections.Counter()
    for col in (c for c in A.colunas() if c['coluna'] in nomes):
        final, _, nivel, pend, _ = A.resolver(col)
        if nivel not in ('provisorio', 'revisto'):
            raise SystemExit(f"{col['coluna']}: ainda em {nivel}")
        for s in final:
            certo.setdefault((col['coluna'], s['linha']), []).append(A.grupo(s))
    erros = {}
    for nome, partes in LEITURAS.items():
        lidas = {c: linhas(A.P(*(p.format(c) for p in partes))) for c in nomes}
        soma, erros[nome] = collections.defaultdict(lambda: [0, 0]), {}
        for (c, n), t in certo.items():
            um = collections.defaultdict(lambda: [0, 0])
            R.comparar(lidas[c][n], ''.join(t), um)
            for k in (*CAMADAS, 'linhas'):
                soma[k][0] += um[k][0]
                soma[k][1] += um[k][1]
            erros[nome][c, n] = sum(um[k][1] for k in CAMADAS)
        print(f"{nome:20}", '  '.join(f'{k} {soma[k][1]}/{soma[k][0]}' for k in (*CAMADAS, 'linhas')), '  total', sum(erros[nome].values()))
    for a, b in PARES:
        d = [erros[a][k] - erros[b][k] for k in certo]
        r = random.Random(1)
        v = sorted(sum(r.choices(d, k=len(d))) for _ in range(10000))
        print(f'{a} - {b}: {sum(d)}, 95% de {v[250]} a {v[9749]}')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
