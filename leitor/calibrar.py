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
    """[(grupo, traços das opções sem exame, com exame ou None, quais opções estão certas, é leitura própria de Alepo?)]"""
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
        ex = {x['id']: x for x in A.ler_csv(A.P('exames', nome, A.arranjo(col)['examinador'] + '.csv'))}
        for d in A.divergencias(col, dados):
            x, e = notas.get(d['id']), ex.get(d['id'])
            if not x:
                continue
            i1, i2 = d['_i']
            a = next((i for i in range(i1 - 1, -1, -1) if i in casa), None)
            b = next((i for i in range(i2, len(S)) if i in casa), None)
            certo = [f(s) for s in G[casa[a] + 1 if a is not None else 0:casa[b] if b is not None else len(G)]]
            antes, depois = [f(s) for s in S[a + 1 if a is not None else 0:i1]], [f(s) for s in S[i2:b if b is not None else len(S)]]
            sim = [antes + ops(o[0]) + depois == certo for o in x]
            com = A.tracos(d, x, e['escolha'], float(e['certeza'] or 50)) if e and e['escolha'] != '?' else None
            out.append((m[1], A.tracos(d, x), com, sim, antes + ops(d['controle']) + depois != certo))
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
    P, w = pontos(arranjo), {}
    for nome, k in (('leitores', 1), ('com_exame', 2)):
        X = [(p[0], p[k], p[3], p[4]) for p in P if p[k]]
        if len(X) < 50:
            print(nome, 'casos demais de menos:', len(X)); continue
        w[nome] = ajustar([(t, s) for _, t, s, _ in X])
        R = []
        for g in sorted({x[0] for x in X}):
            v = ajustar([(t, s) for h, t, s, _ in X if h != g])
            for h, t, s, propria in X:
                if h == g:
                    c = A.chances(t, v)
                    j = max(range(len(c)), key=c.__getitem__)
                    R.append((c[j], s[j], propria))
        print(nome, 'pesos', w[nome], '| certos', sum(c for _, c, _ in R), 'de', len(R), '| próprias de Alepo', sum(c for _, c, q in R if q), 'de', sum(q for *_, q in R))
        for t in (.98, .95, .9, .8, .6, 0):
            z = [c for p, c, _ in R if p >= t]
            print(f'   certeza a partir de {t}: {sum(z)} certos de {len(z)}')
    if gravar:
        A.gravar(A.P(*A.arranjo({'arranjo': arranjo})['certeza']['pesos'].split('/')), json.dumps(w, indent=1) + '\n')


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    main(sys.argv[1], '--gravar' in sys.argv)
