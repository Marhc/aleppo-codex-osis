#!/usr/bin/env python3
"""Ajusta os pesos da certeza (aleppo.certezas) num texto que uma pessoa já decidiu.

    calibrar.py ARRANJO [--gravar]

Usa as colunas calN-NOME, que são as mesmas de NOME lidas pelos leitores do arranjo: compara cada ponto com o texto decidido em
NOME. O acerto é medido fora da amostra: cada coluna é julgada com pesos ajustados sem ela. Requer numpy e scipy.
"""
import json, os, re, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import aleppo as A


def pontos(arranjo):
    """[(coluna, notas de cada opção, ponto, {examinador: (escolha, segurança)}, quais opções estão certas, é leitura própria de Alepo?)]"""
    cols, out, F = {c['coluna']: c for c in A.colunas()}, [], set(A.FINAIS)
    f = lambda s: (s['c'], A.forma(s['s'] - F))
    ops = lambda o: [f(s) for s in A.ler_sinais('' if o == '∅' else o)]
    for nome, col in cols.items():
        m = re.match(r'cal\d+-(.+)', nome)
        if not m or col['arranjo'] != arranjo or not A.pronta(col):
            continue
        dados = A.preparar(col)
        S, G = dados[0], A.resolver(cols[m[1]])[0]
        casa = {}
        for op, i1, i2, j1, j2 in A.alinhar_linhas(S, G):
            if i2 - i1 == j2 - j1:
                casa.update({i1 + z: j1 + z for z in range(i2 - i1)})
        with open(A.P('pesos', nome + '.json'), encoding='utf-8') as g:
            notas = json.load(g)
        ex = A.exames(col)
        for d in A.divergencias(col, dados):
            x = notas.get(d['id'])
            if not x:
                continue
            i1, i2 = d['_i']
            a = next((i for i in range(i1 - 1, -1, -1) if i in casa), None)
            b = next((i for i in range(i2, len(S)) if i in casa), None)
            certo = [f(s) for s in G[casa[a] + 1 if a is not None else 0:casa[b] if b is not None else len(G)]]
            antes, depois = [f(s) for s in S[a + 1 if a is not None else 0:i1]], [f(s) for s in S[i2:b if b is not None else len(S)]]
            sim = [antes + ops(o[0]) + depois == certo for o in x]
            viram = {n: e[d['id']] for n, e in ex.items() if d['id'] in e and e[d['id']][0] != '?'}
            out.append((m[1], x, d, viram, sim, antes + ops(d['controle']) + depois != certo))
    return out


def ajustar(casos):
    import numpy as np
    from scipy.optimize import minimize
    casos = [(np.array(t, float), np.array(s)) for t, s in casos if any(s)]
    def perda(w):
        out = .02 * w @ w
        for t, s in casos:
            z = t @ w
            z = z - z.max()
            p = np.exp(z)
            out -= np.log(max(1e-12, p[s].sum() / p.sum()))
        return out
    return [round(float(x), 3) for x in minimize(perda, np.ones(len(casos[0][0][0])), method='BFGS').x]


def main(arranjo, gravar=False):
    from itertools import combinations
    P, w, nomes = pontos(arranjo), {}, list(A.arranjo({'arranjo': arranjo})['examinadores'])
    for g in [c for n in range(len(nomes) + 1) for c in combinations(nomes, n)]:
        X = [(c, A.tracos(d, x, [v[n] for n in g]), sim, propria) for c, x, d, v, sim, propria in P if all(n in v for n in g)]
        if len(X) < 100:
            print(' '.join(g), ': só', len(X), 'casos, não se ajusta'); continue
        w[' '.join(g)] = ajustar([(t, s) for _, t, s, _ in X])
        R = []
        for col in sorted({x[0] for x in X}):
            v = ajustar([(t, s) for h, t, s, _ in X if h != col])
            for h, t, s, propria in X:
                if h == col:
                    c = A.chances(t, v)
                    j = max(range(len(c)), key=c.__getitem__)
                    R.append((c[j], s[j], propria))
        print(' '.join(g) or 'só os leitores', w[' '.join(g)], '| certos', sum(c for _, c, _ in R), 'de', len(R), '| próprias de Alepo', sum(c for _, c, q in R if q), 'de', sum(q for *_, q in R),
              '| certeza >= .9:', sum(c for p, c, _ in R if p >= .9), 'de', sum(p >= .9 for p, *_ in R))
    if gravar:
        A.gravar(A.P(*A.arranjo({'arranjo': arranjo})['certeza']['pesos'].split('/')), json.dumps(w, indent=1) + '\n')


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    main(sys.argv[1], '--gravar' in sys.argv)
