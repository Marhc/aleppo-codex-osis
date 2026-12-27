#!/usr/bin/env python3
"""Página de calibração dos livros poéticos: Salmos 1 a 14, que não entraram em treino nenhum.

    calibrar_poeticos.py LEITURAS.json      escreve revisao/primeira/Ps.html e leitor/calibracao/salmos-1-14.json

LEITURAS.json sai de "codice.py ler-poeticos". São sorteadas duas amostras: letras em que o leitor A, o leitor B e o controle não dizem todos
o mesmo, para calibrar a certeza; e letras em que os três concordam, para medir pela foto os erros que ninguém aponta. Nestas entra também
uma opção errada, para a página não entregar a resposta. O sorteio é fixo: os mesmos dados dão a mesma página.
"""
import collections, html, json, os, random, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(AQUI), AQUI]
import aleppo as A
import registrar

LEITOR_A, LEITOR_B, CADA, NOME = 'leitor-jp-a-v1', 'leitor-jp-b-v1', 60, 3
F, INI, FIM = set(A.FINAIS), 'Ps.1.1', 'Ps.14.7'
RETA = str.maketrans('ךםןףץ', 'כמנפצ')
COMECO = {485: {1: 2150, 2: 480}}                           # a página 485 ainda traz o fim de 2 Crônicas
TROCA_LETRA = dict(zip('דרבכוזחהיםסגנךן', 'רדכבזוהחוסםנגןך'))
TROCA_SINAL = {'\u05b7': '\u05b8', '\u05b8': '\u05b7', '\u05b5': '\u05b6', '\u05b6': '\u05b5', '\u05b4': '\u05b0', '\u05b0': '\u05b4', '\u05b1': '\u05b2', '\u05b2': '\u05b1',
               '\u05a5': '\u05bd', '\u05bd': '\u05a5', '\u0596': '\u05a5', '\u05a3': '\u05a5', '\u0591': '\u05a3', '\u05b9': '\u0597', '\u0597': '\u05b9', '\u05a8': '\u0599', '\u05ad': '\u0596', '\u05a4': '\u05a3'}


def ler_letras(d, quem):
    """[(letra, pedaço, ordem no pedaço)] de um leitor, na ordem do texto."""
    P, meio = d['pedacos'], lambda q: q['topo'] + float(q['g']) * (q['x1'] - q['x0']) / 2
    out = []
    for i in sorted(range(len(P)), key=lambda i: (P[i]['pagina'], int(P[i]['coluna']), int(P[i]['linha']))):
        if not COMECO.get(P[i]['pagina'], {}).get(int(P[i]['coluna']), 480) < meio(P[i]) < 4000:
            continue
        for k, w in enumerate(re.findall('[\u05d0-\u05ea][^\u05d0-\u05ea]*', d['leituras'][quem][i])):
            try:
                s = A.ler_sinais(w)
            except (SystemExit, Exception):
                s = A.ler_sinais(w[0])
            out.append((s[0], i, k))
    return out


def encaixar(S, K):
    """Para cada letra do controle, a posição da letra lida; None se faltou."""
    r, seco = [None] * len(K), lambda x: ''.join(s['c'] for s in x).translate(RETA)
    for op, i1, i2, j1, j2 in A.alinhar(seco([s[0] for s in S]), seco(K)):
        if op == 'equal' or i2 - i1 == j2 - j1:
            for i in range(i2 - i1):
                r[j1 + i] = i1 + i
    return r


def isca(s, rng):
    """Uma forma errada, mas parecida: um sinal trocado, a mais ou a menos, ou uma letra vizinha."""
    c, z, op = s['c'], s['s'] - F, []
    op += [(c, z - {x} | {TROCA_SINAL[x]}) for x in z if x in TROCA_SINAL and TROCA_SINAL[x] not in z] * 2
    if c in 'בגדכפתלמנסקשצוי':
        op.append((c, z ^ {'\u05bc'}))
    op += [(c, z - {x}) for x in z & (A.ACENTOS - F)]
    if c in TROCA_LETRA and not z & {'\u05c1', '\u05c2'}:
        op.append((TROCA_LETRA[c], z))
    if not op:
        op = [(c, z | {'\u05a5'}), (c, z | {'\u05b7'})] if not z else [(c, z | {'\u05bd'})]
    c, z = rng.choice(sorted(op, key=lambda x: (x[0], sorted(x[1]))))
    return dict(s, c=c, s=set(z))


def main(arq):
    with open(arq, encoding='utf-8') as f:
        d = json.load(f)
    C = A.controle(INI, FIM, None, 'leningrado')
    K, V = [s for _, x in C for s in x], [v for v, x in C for _ in x]
    SA, SB = ler_letras(d, LEITOR_A), ler_letras(d, LEITOR_B)
    EA, EB = encaixar(SA, K), encaixar(SB, K)
    v = lambda s: s and (s['c'].translate(RETA), A.forma(s['s'] - F))
    limpa = lambda s: A.grupo(dict(s, s=s['s'] - F)) if s else '∅'
    # só versículos bem recortados: falta de menos de 6% das letras nos dois leitores
    tot, falta = collections.Counter(V), collections.Counter(x for x, a, b in zip(V, EA, EB) if a is None or b is None)
    bons = {x for x in tot if falta[x] / tot[x] < .06}
    pal, p = [], -1
    for s in K:
        p += bool(s['novo']) or p < 0
        pal.append(p)
    # o ḥolam do Nome é uma diferença só, sempre a mesma: entra à parte, em poucos pontos
    nome = {x + 1 for x in range(len(K) - 3) if ''.join(s['c'] for s in K[x:x + 4]) == 'יהוה' and pal[x] == pal[x + 3]}
    casos = {'iguais': [], 'divergem': [], 'nome': []}
    for j, k in enumerate(K):
        if V[j] in bons:
            a, b = (E[j] is not None and S[E[j]][0] or None for S, E in ((SA, EA), (SB, EB)))
            casos['iguais' if v(a) == v(b) == v(k) else 'nome' if j in nome else 'divergem'].append(j)
    rng = random.Random('salmos-1-14')
    sorteio = [(j, t) for t in casos for j in rng.sample(casos[t], {'nome': NOME, 'divergem': CADA - NOME}.get(t, CADA))]
    itens, gab = [], {}
    lug, P = d['lugares'][LEITOR_A], d['pedacos']
    for j, tipo in sorted(sorteio):
        a, b = (E[j] is not None and S[E[j]][0] or None for S, E in ((SA, EA), (SB, EB)))
        dentro = [x for x in range(max(0, j - 25), min(len(K), j + 25)) if pal[x] == pal[j]]
        letra = lambda x: limpa(SA[EA[x]][0] if EA[x] is not None else K[x])
        # o lugar na foto: a letra do leitor A ou, se ele não a viu, o vão entre as vizinhas
        if EA[j] is not None:
            _, i, o = SA[EA[j]]
            xs = lug[i]
            dir_, esq = (xs[o - 1] + xs[o]) / 2 if o else xs[o] + 42, (xs[o + 1] + xs[o]) / 2 if o + 1 < len(xs) else xs[o] - 45
        else:
            q = next(EA[x] for x in range(j - 1, -1, -1) if EA[x] is not None)
            _, i, o = SA[q]
            xs = lug[i]
            z = (xs[o] + xs[o + 1]) / 2 if o + 1 < len(xs) else xs[o] - 60
            dir_, esq = z + 32, z - 32
        q = P[i]
        h, t = q['base'] - q['topo'], q['topo'] + q['g'] * ((esq + dir_) / 2 - q['x0'])
        ops = {}
        for s in (a, b, k_ := K[j]):
            ops.setdefault(v(s), limpa(s))
        while len(ops) < 2:
            s = isca(k_, rng)
            ops.setdefault(v(s), limpa(s))
        chave = f'Ps-p{q["pagina"]}:' + A.sha256(f'{V[j]} {j}'.encode())[:10]
        itens.append({'k': chave, 'v': V[j].split('.', 1)[1].replace('.', ':'), 'a': ''.join(letra(x) for x in dentro if x < j), 'b': ''.join(letra(x) for x in dentro if x > j),
                      'o': sorted(([m, m] for m in ops.values()), key=lambda o: A.sha256((chave + o[0]).encode())), 'f': registrar.FOTO.format(q['pagina']), 'w': 3840,
                      'r': [round(esq - 8), round(t - .95 * h), round(dir_ + 8), round(t + 2 * h)], 'h': round(h), 'l': [q['x0'], q['x1']]})
        gab[chave] = {'v': V[j], 'tipo': tipo, 'A': limpa(a), 'B': limpa(b), 'controle': limpa(k_)}
    dados = {'livro': 'Ps', 'nome': 'Salmos 1–14', 'nome_en': 'Psalms 1–14', 'issue': A.ISSUES, 'cod': A.sha256(json.dumps([(i['k'], i['o']) for i in itens]).encode())[:12], 'itens': itens, 'primeira': 1}
    with open(A.P('revisao-livro.modelo.html'), encoding='utf-8') as f:
        t = f.read()
    for x, y in ((' pontos em que as leituras divergem ou há dúvida. ', ' pontos sorteados para calibrar os leitores dos livros poéticos. Em parte deles os leitores concordam, e a opção em que concordam pode estar errada; a página não diz quais são. '),
                 (' points where the readings differ or are in doubt. ', ' points drawn at random to calibrate the readers of the poetic books. In some of them the readers agree, and what they agree on may be wrong; the page does not say which. '),
                 ('Esta é a <b>primeira revisão</b>, só do proprietário do projeto.', 'Esta é a <b>calibração</b>, só do proprietário do projeto.'), ('This is the <b>first review</b>, for the project owner only.', 'This is the <b>calibration</b>, for the project owner only.'),
                 (': primeira revisão', ': calibração'), (': first review', ': calibration')):
        assert t.count(x) == 1, (x, t.count(x))
        t = t.replace(x, y)
    A.gravar(A.P('revisao', 'primeira', 'Ps.html'), t.replace('__TITULO__', html.escape('Salmos 1–14 / Psalms 1–14')).replace('__DADOS__', json.dumps(dados, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')))
    os.makedirs(os.path.join(AQUI, 'calibracao'), exist_ok=True)
    A.gravar(os.path.join(AQUI, 'calibracao', 'salmos-1-14.json'), json.dumps({'leitores': [LEITOR_A, LEITOR_B], 'versiculos': len(bons), 'letras': {t: len(x) for t, x in casos.items()}, 'pontos': gab}, ensure_ascii=False, indent=1) + '\n')
    print('versículos', len(bons), 'de', len(tot), {t: len(x) for t, x in casos.items()}, 'itens', len(itens), collections.Counter(len(i['o']) for i in itens))


if __name__ == '__main__':
    main(sys.argv[1])
