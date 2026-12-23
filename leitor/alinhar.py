"""Associa cada linha lida (só consoantes, com erros) ao texto do MAM. Só biblioteca padrão."""
import collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import aleppo as A

FINAIS = str.maketrans('ךםןףץ', 'כמנפצ')
MAM = 'https://raw.githubusercontent.com/bdenckla/MAM-basics/437f64717bdda23f2e28df0ea2eb263568e9fa4a/MAM-simple/json-vtrad-mam/{}.json'


def palavras(dados, livros):
    """[(osisID, [grupos], serve para treino?)]: o texto como está escrito (ketiv), sem maqqef, paseq e sof pasuq."""
    out = []

    def trechos(o):
        t = o.get('type')
        if t == 'kq':
            for c in o['contents']:
                if c['type'] == 'kq-k':
                    yield from ((x, False) for x, _ in trechos(dict(c, type='text')))
        elif t == 'kq-k-velo-q':
            yield ' ' + ''.join(x for x, _ in trechos(dict(o, type='text'))) + ' ', False
        elif t in ('kq-q-velo-k', 'kq-k-velo-q-maq', 'good-ending'):
            yield ' ', True
        elif t in ('scrdfftar', 'cant-all-three'):
            for c in o['contents']:
                if c['type'] in ('sdt-target', 'cant-combined'):
                    yield from ((x, t == 'scrdfftar' and b) for x, b in trechos(dict(c, type='text')))
        elif 'text' in o:
            yield o['text'], True
        elif 'contents' in o:
            for c in o['contents']:
                yield from trechos(c)
        else:
            yield ' ', True

    def verso(v):
        at, bom = '', True
        for x, b in list(trechos(v)) + [(' ', True)]:
            for ch in x:
                if ch in ' \u00a0\u2003\u05be\u05c0\u05c3\u05c6':
                    if A.letras(at):
                        g = [A.grupo(dict(s, s={A.FORMA.get(y, y) for y in s['s']})) for s in A.ler_sinais(at)]
                        out.append((v['osisID'], g, bom))
                    at, bom = '', True
                else:
                    at += ch
                    bom = bom and b

    def anda(o):
        if o.get('type') == 'verse':
            if o['osisID'].split('.')[0] in livros:
                verso(o)
        else:
            for c in o.get('contents', o.get('book39s', [])):
                anda(c)
    anda(dados)
    return out


def dist(a, b):
    ant = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        at = [i]
        for j, y in enumerate(b, 1):
            at.append(min(ant[j - 1] + (x != y), ant[j] + 1, at[-1] + 1))
        ant = at
    return ant[-1]


def encaixar(lido, T, a, b):
    """Menor custo de `lido` contra qualquer trecho de T[a:b]: (custo, início, fim)."""
    J = T[a:b]
    ant = [(0, j) for j in range(len(J) + 1)]
    for i, x in enumerate(lido, 1):
        at = [(i, 0)]
        for j, y in enumerate(J, 1):
            d, s, e = ant[j - 1], ant[j], at[-1]
            at.append(min((d[0] + (x != y), d[1]), (s[0] + 1, s[1]), (e[0] + 1, e[1])))
        ant = at
    j = min(range(len(J) + 1), key=lambda k: (ant[k][0], k))
    return ant[j][0], a + ant[j][1], a + j


def alinhar(lidas, P, limite=.25):
    """lidas: textos na ordem de leitura. Devolve [(palavra inicial, palavra final, custo) ou None]."""
    T = ''.join(''.join(g[0] for g in w[1]) for w in P).translate(FINAIS)
    corte, n = [0], 0                                       # onde começa cada palavra, em letras
    for w in P:
        n += len(w[1])
        corte.append(n)
    qual = {c: k for k, c in enumerate(corte)}
    ind = collections.defaultdict(list)
    for i in range(len(T) - 4):
        ind[T[i:i + 5]].append(i)
    achados = []
    for r in lidas:
        r = r.translate(FINAIS)
        voto = collections.Counter()
        for i in range(len(r) - 4):
            for p in ind.get(r[i:i + 5], ()):
                for k in ((p - i) // 8, (p - i) // 8 + 1):
                    voto[k] += 1
        achados.append((r, [k * 8 - 4 for k, v in voto.most_common(4) if v >= 2]))
    # a ordem de leitura decide entre candidatos: a maior cadeia crescente e sem saltos
    cand = [(i, c) for i, (_, cs) in enumerate(achados) for c in cs]
    melhor = {}
    for x, (i, c) in enumerate(cand):
        m = (1, None)
        for y in range(max(0, x - 900), x):
            j, d = cand[y]
            if j < i and c > d:
                g = melhor[y][0] + (1 if c - d <= 40 * (i - j) + 20 else -5)     # salto: página que falta
                if g > m[0]:
                    m = (g, y)
        melhor[x] = m
    pos = {}
    if melhor:
        x = max(melhor, key=lambda k: melhor[k][0])
        while x is not None:
            pos[cand[x][0]] = cand[x][1]
            x = melhor[x][1]
    bruto = []
    for i, (r, _) in enumerate(achados):
        if i in pos and len(r) >= 6:
            q = encaixar(r, T, max(0, pos[i] - 16), min(len(T), pos[i] + len(r) + 24))
            bruto.append(q if q[0] <= .4 * len(r) else None)
        else:
            bruto.append(None)
    # fronteiras: o escriba não parte palavras, e uma linha começa onde a anterior acaba
    ini, fim = [None] * len(lidas), [None] * len(lidas)
    for i, q in enumerate(bruto):
        ant = bruto[i - 1] if i else None
        if q and ant and abs(ant[2] - q[1]) <= 6:
            ops = [c for c in range(min(ant[2], q[1]) - 4, max(ant[2], q[1]) + 5) if c in qual and ant[1] < c < q[2]]
            if ops:
                c = min(ops, key=lambda c: dist(achados[i - 1][0], T[ant[1]:c]) + dist(achados[i][0], T[c:q[2]]))
                fim[i - 1] = ini[i] = c
    out = []
    for i, q in enumerate(bruto):
        if not q:
            out.append(None)
            continue
        r = achados[i][0]
        for v, c0, outro in ((ini, q[1], q[2]), (fim, q[2], q[1])):
            if v[i] is None:                                # sem vizinha: só vale se a ponta coincide com uma fronteira
                v[i] = c0 if c0 in qual else None
        if ini[i] is None or fim[i] is None or fim[i] <= ini[i]:
            out.append(None)
            continue
        c = dist(r, T[ini[i]:fim[i]]) / max(1, fim[i] - ini[i])
        out.append((qual[ini[i]], qual[fim[i]], round(c, 3)) if c <= limite else None)
    return out
