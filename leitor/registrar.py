#!/usr/bin/env python3
"""Registra em colunas.csv as colunas de páginas inteiras, sem ninguém medir nada: acha as linhas, lê com o modelo do leitor A
e descobre, comparando com o controle, que versículos estão ali.

    registrar.py PÁGINA [PÁGINA ...]        número da página no PDF do Commons (ver FOTO)
    registrar.py --pendentes                páginas de fila.txt que ainda não estão em paginas.csv
    registrar.py --vaos PÁGINA ...          acrescenta às páginas já registradas as linhas que ficaram de fora entre as partes
    registrar.py --refazer PÁGINA-N ...     registra de novo a coluna N da página, procurando cada linha pela leitura (linhas tortas ou apagadas)
    registrar.py --aplicar ARQUIVO ...      grava o que --refazer achou, a partir de trabalho/refeita-*.json
    registrar.py --anotar COLUNA ...        põe em paginas.csv as colunas que --vaos acrescentou
    registrar.py --falsas [COLUNA ...]      tira de colunas.csv as já lidas que não são texto bíblico (todas, se não se diz qual)
    registrar.py --leitor COLUNA            que leitor A usar: o que não treinou com o livro da coluna

Onde há linhas em branco, ou onde começa outro livro, a coluna é dividida. Linhas que não batem com o texto da região (Massorá)
ficam de fora. Só serve para páginas de três colunas. Requer numpy, opencv e kraken.
"""
import collections, itertools, csv, json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path[:0] = [RAIZ, AQUI, os.path.join(RAIZ, 'leitores')]
import aleppo as A

FOTO = 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/9a/1_Aleppo_Codex_FULL_high-resolution.pdf/page{}-3840px-1_Aleppo_Codex_FULL_high-resolution.pdf.jpg'
MODELO, ARRANJO, K = 'modelo-codice-1.json', 'sozinho', 7
POETICOS = {'Ps', 'Job', 'Prov'}                             # outro arranjo de página e outros acentos: os leitores não os aprenderam
# a ordem importa: uma coluna pode ter o fim de um livro e o começo do seguinte
ORDEM = ('Gen Exod Lev Num Deut Josh Judg 1Sam 2Sam 1Kgs 2Kgs Isa Jer Ezek Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal '
         '1Chr 2Chr Ps Job Prov Ruth Song Eccl Lam Esth Dan Ezra Neh').split()
SOLTA = 'Linha curta, apagada ou de letras emendadas'          # vaos() já conferiu que é do texto
FILA, FEITAS = os.path.join(RAIZ, 'fila.txt'), os.path.join(RAIZ, 'paginas.csv')


def pendentes():
    feitas = {x['pagina'] for x in A.ler_csv(FEITAS)} if os.path.exists(FEITAS) else set()
    out = []
    with open(FILA, encoding='utf-8') as f:
        for x in f.read().split('\n'):
            x = x.split('#')[0].strip()
            if x:
                a, _, b = x.partition('-')
                out += [str(n) for n in range(int(a), int(b or a) + 1) if str(n) not in feitas and str(n) not in out]
    return out


def acerto(c):
    """Fração das letras da leitura A que batem, na ordem, com os versículos em que a coluna foi registrada, menos as quebras: num
    versículo comprido, letras soltas sempre se acham."""
    a = ''.join(s['c'] for s in A.leitura(c['coluna'], 'A'))
    k = ''.join(s['c'] for _, t in A.controle(c['inicio'], c['fim'], None, A.arranjo(c)['controle']) for s in t)
    b = [i2 - i1 for op, i1, i2, _, _ in A.alinhar(a, k) if op == 'equal']
    return (sum(b) - max(0, len(b) - 1)) / max(1, len(a))


def falsas(nomes=()):
    """Tira as colunas que não são o texto que se pensou: Massorá, notas de fim de livro, ruído, e linhas em duas metades, como nos
    cânticos, que saem fora de ordem. Nas 1.340 primeiras colunas, as verdadeiras passaram de 0,74 e as falsas ficaram abaixo de 0,6."""
    import shutil
    fora = {}
    for c in A.colunas():
        if re.match(r'p\d+-', c['coluna']) and not c['nota'].startswith(SOLTA) and (not nomes or c['coluna'] in nomes) and A.pronta(c) and not A.decisoes(c['coluna']):
            x = acerto(c)
            if x < .7:
                fora[c['coluna']] = f'{c["coluna"]}: retirada ({int(c["linha_fim"]) - int(c["linha_ini"]) + 1} linha(s)), acerto de {x:.0%} com {c["inicio"]}-{c["fim"]}'
    if not fora:
        return
    with open(os.path.join(RAIZ, 'colunas.csv'), encoding='utf-8', newline='') as f:
        ls = f.read().split('\n')
    with open(os.path.join(RAIZ, 'colunas.csv'), 'w', encoding='utf-8', newline='') as f:
        f.write('\n'.join(l for l in ls if l.split(',')[0] not in fora))
    pg = A.ler_csv(FEITAS)
    with open(FEITAS, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, ['pagina', 'colunas', 'avisos'], lineterminator='\n')
        w.writeheader()
        for x in pg:
            tira = [n for n in x['colunas'].split() if n in fora]
            w.writerow(dict(x, colunas=' '.join(n for n in x['colunas'].split() if n not in fora), avisos='; '.join(filter(None, [x['avisos'], *map(fora.get, tira)]))))
    for n in fora:
        for q in ('leituras', 'exames', 'decisoes'):
            shutil.rmtree(os.path.join(RAIZ, q, n), ignore_errors=True)
        for q in ('pesos/{}.json', 'divergencias/{}.csv', 'revisao/{}.html', 'saida/completo/{}.osis.xml', 'saida/vogais/{}.osis.xml', 'saida/consoantes/{}.osis.xml'):
            if os.path.exists(os.path.join(RAIZ, q.format(n))):
                os.remove(os.path.join(RAIZ, q.format(n)))
        print(fora[n])


def leitor_de(coluna):
    import codice
    livro = next(c for c in A.colunas() if c['coluna'] == coluna)['inicio'].split('.')[0]
    return 'kraken-codice-2' if livro in codice.METADES['1'] else 'kraken-codice-1'


def biblia():
    """(letras de todo o controle, [(primeira letra, osisID)])"""
    texto, t, versos, n = A.arranjo({'arranjo': ARRANJO})['controle'], [], [], 0
    for livro in ORDEM:
        ids = [v.get('osisID') for v in A.ET.fromstring(A.livro_controle(livro, texto)).iter(A.NS + 'verse')]
        for i, S in A.controle(ids[0], ids[-1], None, texto):
            versos.append((n, i))
            t.append(''.join(s['c'] for s in S))
            n += len(t[-1])
    return ''.join(t), versos


def encaixar(s, t):
    """Lugar em t de cada letra de s, com s inteiro dentro de um trecho de t (as pontas de t sobram sem custo)."""
    ant, passos = [0] * (len(t) + 1), []
    for i, c in enumerate(s, 1):
        at, p = [i], [1]
        for j, d in enumerate(t, 1):
            v, q = min((ant[j - 1] + (c != d), 0), (ant[j] + 1, 1), (at[j - 1] + 1, 2))
            at.append(v)
            p.append(q)
        passos.append(p)
        ant = at
    j, i, out = min(range(len(t) + 1), key=ant.__getitem__), len(s), [0] * len(s)
    while i:
        q = passos[i - 1][j]
        if q == 2:
            j -= 1
        else:
            i -= 1
            j -= q == 0
            out[i] = j
    return out


def localizar(linhas, T, indice):
    """Para cada linha lida de uma coluna, (primeira letra, última letra + 1) no controle; None se não é do texto."""
    tudo, votos = ''.join(linhas), collections.Counter()
    for i in range(len(tudo) - K + 1):
        for p in indice.get(tudo[i:i + K], ())[:20]:
            votos[(p - i) // 150] += 1
    if not votos:
        return [None] * len(linhas)
    m = max(votos, key=lambda k: votos[k] + votos[k + 1])
    ini = max(0, m * 150 - 250)
    janela = T[ini:ini + len(tudo) + 800]
    tri = {janela[i:i + 4] for i in range(len(janela))}
    bate = [sum(l[i:i + 4] in tri for i in range(len(l) - 3)) / max(1, len(l) - 3) for l in linhas]
    bons = [i for i, b in enumerate(bate) if b >= .3]
    if not bons:
        return [None] * len(linhas)
    a, b = bons[0], bons[-1] + 1                           # só se descartam linhas nas pontas
    lugar, out, n = encaixar(''.join(linhas[a:b]), janela), [None] * len(linhas), 0
    for i in range(a, b):
        out[i] = (ini + lugar[n], ini + lugar[n + len(linhas[i]) - 1] + 1)
        n += len(linhas[i])
    return out


def versiculos(p, q, versos, fim):
    """(início, fim, parcial no começo, parcial no fim) do trecho p..q, com folga de duas letras, se não for só uma palavra."""
    from bisect import bisect_right
    so = [v for v, _ in versos]
    f = min(2, (q - p) // 6)
    a = bisect_right(so, p + f) - 1
    b = max(a, bisect_right(so, q - f - 1) - 1)
    ate = so[b + 1] if b + 1 < len(so) else fim
    return versos[a][1], versos[b][1], '1' if p > so[a] + f else '', '1' if q < ate - f else ''


def partes(ls, onde, versos):
    """Divide as linhas de uma coluna em trechos contínuos, de um livro só."""
    from bisect import bisect_right
    so = [v for v, _ in versos]
    livro = lambda o: versos[bisect_right(so, (o[0] + o[1]) // 2) - 1][1].split('.')[0]
    bons = [(q, o) for q, o in zip(ls, onde) if o]
    difs = sorted(b[0]['topo'] - a[0]['topo'] for a, b in zip(bons, bons[1:]))
    passo = difs[len(difs) // 2] if difs else 120
    out = []
    for q, o in bons:
        if not out or q['topo'] - out[-1][-1][0]['topo'] > 1.4 * passo or livro(o) != livro(out[-1][-1][1]):
            out.append([])
        out[-1].append((q, o))
    return out, passo


def largo(n, c, ls, lidas, texto, versos, indice, campos, url, h, larg, alt, avisos, prontos):
    """Partes de um bloco largo: o que se procura no controle é a linha inteira, com os seus pedaços emendados."""
    import ler, pagina as P
    x0, x1, _ = P.blocos(n)[c - 1]
    por = collections.OrderedDict()
    for q, t in zip(ls, lidas):
        por.setdefault(q['larga'], []).append((q, t))
    por = [v for v in por.values() if any(t for _, t in v)]
    linhas = [dict(v[0][0], topo=min(q['topo'] for q, _ in v), base=max(q['base'] for q, _ in v), pedacos=v) for v in por]
    trechos, passo = partes(linhas, localizar([''.join(t for _, t in v) for v in por], texto, indice), versos)
    k, out = 1, []
    for i, tr in enumerate(trechos):
        ini, fim, pi, pf = versiculos(tr[0][1][0], tr[-1][1][1], versos, len(texto))
        meios = [(q['topo'] + q['base']) / 2 for l, _ in tr for q, _ in l['pedacos']]
        y0, y1, m = min(meios) - passo * .3, max(meios) + passo * .3, sum(len(l['pedacos']) for l, _ in tr)
        col = dict.fromkeys(campos, '')
        col.update(coluna=f'p{n}-{c}{"abcdefgh"[i]}', imagem_url=url, imagem_hash=h, largura=larg, altura=alt, x=x0, l=x1 - x0, y=round(y0), a=round(y1 - y0),
                   margem_x=max(0, x0 - 260), margem_l=min(larg, x1 + 300) - max(0, x0 - 260), linha_ini=k, linha_fim=k + m - 1, inicio=ini, fim=fim,
                   parcial_inicio=pi, parcial_fim=pf, arranjo=ARRANJO, nota='Linhas que atravessam a página, com vãos: cada pedaço conta como uma linha. Região e versículos achados por programa.')
        k += m
        livro = ini.split('.')[0]
        try:
            if livro in POETICOS or livro in prontos or livro != fim.split('.')[0]:
                raise SystemExit('fora do alcance')
            if len(ler.escolher(ls, {a: str(b) for a, b in col.items()})) != m:
                raise SystemExit('as linhas da região não são as que foram lidas')
        except SystemExit as e:
            avisos.append(f'{col["coluna"]}: {e}')
            continue
        out.append(col)
        print(col['coluna'], ini, fim, pi or 0, pf or 0, 'pedaços', m, 'linhas', len(tr), flush=True)
    usadas = {l['larga'] for tr in trechos for l, _ in tr}
    print('  fora:', [t for l in linhas if l['larga'] not in usadas for _, t in l['pedacos']], flush=True)
    return out


def parecida(s, t):
    """(fração das letras de s que batem com o melhor lugar dela em t, começo, fim)."""
    if not s or not t:
        return 0, 0, 0
    l = encaixar(s, t)
    certas = sum(j < len(t) and t[j] == c and (not i or l[i - 1] < j) for i, (c, j) in enumerate(zip(s, l)))
    return certas / len(s), l[0], min(len(t), l[-1] + 1)


def vaos(n, foto, achadas, cols, leitor, texto, versos, indice, campos):
    """Partes novas com as linhas da foto que nenhuma parte registrada cobre: as curtas, apagadas ou de letras emendadas, que a divisão da
    página deixou passar, e as das pontas que não se reconheceram. O controle só diz onde falta texto e se a linha parece ser dali;
    o que ela diz sai da foto. Nada do que já estava registrado muda."""
    import ler, treinar as R
    larg = int(cols[0]['largura']) if cols else 0
    meio = lambda q, xm: (q['topo'] + q['base']) / 2 + q['g'] * (xm - q['x0'])
    por, usadas = {}, {}
    for c in cols:
        k = int(re.match(r'p\d+-(\d)', c['coluna'])[1])
        try:
            por.setdefault(k, []).extend((q['topo'], c) for q in ler.escolher(achadas, {a: str(b) for a, b in c.items()}))
        except SystemExit as e:
            print(e)
            return []
    faixa = {}
    for k, qs in por.items():                               # onde, no controle, está cada linha já registrada
        usadas[k] = {t: c for t, c in qs}
        ls = [q for q in achadas if q['coluna'] == k and q['topo'] in usadas[k]]
        lidas = [''.join(x for x in t if 'א' <= x <= 'ת') for t in leitor(foto, ls, R.CIMA, R.BAIXO)]
        faixa[k] = [(q, o) for q, o in zip(ls, localizar(lidas, texto, indice)) if o]
    if not all(faixa.values()):
        return []
    import cv2
    altura = cv2.imread(foto).shape[0]
    out, soltas = [], list(achadas)
    regua = max(usadas, key=lambda k: len(usadas[k]), default=0)
    for k in usadas:                                        # as três colunas têm as linhas à mesma altura: onde uma parece vazia, olha-se à altura da vizinha
        minhas = sorted((q for q in achadas if q['coluna'] == k), key=lambda q: q['topo'])
        if k == regua or len(usadas[regua]) < 26 or not minhas:
            continue
        pares = [(t, min((q['topo'] - t for q in minhas), key=abs)) for t in sorted(usadas[regua])]
        certos = [x for x in pares if abs(x[1]) < 50]
        for t, d in pares:
            if abs(d) < 62 or len(certos) < 5:
                continue
            perto = sorted(x[1] for x in sorted(certos, key=lambda x: abs(x[0] - t))[:5])
            q = min(minhas, key=lambda q: abs(q['topo'] - t))
            soltas.append(dict(q, topo=t + perto[2], base=t + perto[2] + q['base'] - q['topo']))
    achadas_e = achadas
    achadas = sorted(soltas, key=lambda q: (q['coluna'], q['topo']))
    achar = lambda ks, i: next(([faixa[z][i]] for z in ks if z in faixa), [])
    for k in (1, 2, 3):
        certas = faixa.get(k, [])
        usadas.setdefault(k, {})
        difs = sorted(b[0]['topo'] - a[0]['topo'] for a, b in zip(certas, certas[1:]))
        passo = difs[len(difs) // 2] if difs else 125
        soltas = [q for q in achadas if q['coluna'] == k and q['topo'] not in usadas[k] and .08 * altura < q['topo'] < .89 * altura]
        grupos = []
        for q in soltas:
            if grupos and q['topo'] - grupos[-1][-1]['topo'] < 1.4 * passo and not any(grupos[-1][-1]['topo'] < t < q['topo'] for t in usadas[k]):
                grupos[-1].append(q)
            else:
                grupos.append([q])
        for g in grupos:
            antes = [x for x in certas if x[0]['topo'] < g[0]['topo']] or achar(range(k - 1, 0, -1), -1)
            depois = [x for x in certas if x[0]['topo'] > g[-1]['topo']] or achar(range(k + 1, 4), 0)
            a = antes[-1][1][1] if antes else None
            b = depois[0][1][0] if depois else None
            if a is None and b is None:
                continue
            dentro = a is not None and b is not None and -5 < b - a < 1200
            b = max(a, b) if dentro else b
            livre = 45 * len(g) + 30
            i, j = (a, b) if dentro else (max(0, b - livre), b) if a is None or b is not None and certas and abs(certas[0][0]['topo'] - g[-1]['topo']) < 1.5 * passo else (a, a + livre)
            lidas = [''.join(x for x in t if 'א' <= x <= 'ת') for t in leitor(foto, g, R.CIMA, R.BAIXO)]
            # um vão menor que a linha: as vizinhas tomaram letras dela ao se alinharem, e o lugar se procura mais ao largo
            sobra = max(0, sum(map(len, lidas)) - (j - i)) if dentro else 0
            de = max(0, i - 3 - sobra)
            janela = texto[de:j + 3 + sobra]
            boas = [(q, t, parecida(t, janela)) for q, t in zip(g, lidas)]
            if dentro and 3 <= j - i <= 24 and not any(x[2][0] >= .6 for x in boas):      # o vão é de uma linha só: procura-a um pouco acima e abaixo
                perto = [dict(q, topo=q['topo'] + round(d * passo), base=q['base'] + round(d * passo)) for q in g for d in (-.45, -.3, -.15, .15, .3, .45)]
                lidas = [''.join(x for x in t if 'א' <= x <= 'ת') for t in leitor(foto, perto, R.CIMA, R.BAIXO)]
                x = max(((q, t, parecida(t, janela)) for q, t in zip(perto, lidas)), key=lambda x: (x[2][0] * min(1, len(x[1]) / (j - i)), x[2][0]))
                boas = [x] if x[2][0] >= .7 else boas
            print(f'  vão p{n}-{k} topo={g[0]["topo"]}', 'faltam', j - i if dentro else '?', [(t, round(s[0], 2)) for _, t, s in boas], 'texto', texto[i:j][:60], flush=True)
            # quanto menos se sabe do lugar, mais a leitura tem de se parecer com o texto dali
            boas = [x for x in boas if len(x[1]) >= 8 and x[2][0] >= .6 or len(x[1]) >= 4 and x[2][0] >= .9
                    or dentro and j - i >= 2 and sobra <= 3 and len(x[1]) >= 2 and x[2][0] >= .5]
            if not boas or dentro and sum(len(x[1]) for x in boas) < .5 * (j - i):
                continue
            filas = [boas]
            while filas:                                    # linhas que não se espaçam por igual não cabem numa região só: divide-se
                boas = filas.pop(0)
                ini0, fim0 = de + boas[0][2][1], de + boas[-1][2][2]
                if dentro and not sobra:                    # o trecho que falta é o do vão
                    ini0, fim0 = (a if ini0 - a < 6 else ini0), (b if b - fim0 < 6 else fim0)
                if fim0 - ini0 < 2:
                    continue
                ini, fim, pi, pf = versiculos(ini0, fim0, versos, len(texto))
                q0, q1 = boas[0][0], boas[-1][0]
                x, l = q0['x0'] + int(larg * .03), q0['x1'] - q0['x0'] - int(larg * .046)
                desvio, folga = q0['g'] * (x + l / 2 - q0['x0']), (passo - q0['base'] + q0['topo']) / 2
                daqui = [c for c in cols + out if c['coluna'].startswith(f'p{n}-{k}')]
                letra = chr(max([ord(c['coluna'][-1]) for c in daqui] or [96]) + 1)
                p = max([int(c['linha_fim']) for c in daqui] or [0]) + 1
                col = dict.fromkeys(campos, '')
                col.update((usadas[k][certas[0][0]['topo']] if certas else cols[0]), coluna=f'p{n}-{k}{letra}', x=x, l=l, y=max(0, round(q0['topo'] - folga + desvio)),
                           a=round(q1['base'] - q0['topo'] + 2 * folga), margem_x=max(0, x - 160), margem_l=min(1250, larg - max(0, x - 160)),
                           linha_ini=p, linha_fim=p + len(boas) - 1, inicio=ini, fim=fim, parcial_inicio=pi, parcial_fim=pf,
                           nota=SOLTA + ', achada depois das outras; a numeração segue a das linhas já registradas.' if len(boas) < 6 else 'Região e versículos achados por programa, na segunda busca.')
                try:
                    achou = ler.escolher(achadas_e, {a_: str(b_) for a_, b_ in col.items()})
                    serve = letra <= 'z' and ini.split('.')[0] not in POETICOS and ini.split('.')[0] == fim.split('.')[0] and len(achou) == len(boas) and all(abs(q['topo'] - x_[0]['topo']) <= 3 for q, x_ in zip(achou, boas))
                except SystemExit as e:
                    print(e)
                    serve = False
                if serve:
                    out.append(col)
                    print(col['coluna'], ini, fim, pi or 0, pf or 0, 'linhas', len(boas), flush=True)
                elif len(boas) > 1:
                    filas[:0] = [boas[:len(boas) // 2], boas[len(boas) // 2:]]
    return out


def emendar(cols):
    """Declara cortada a parte vizinha de uma linha achada depois: ela dava por seu o versículo até o fim (ou desde o começo), e o que não
    se lia nela vinha do controle. Agora isso está na linha nova."""
    ordem = lambda c: (lambda m: (int(m[1]), int(m[2]), int(c['y'])))(re.match(r'p(\d+)-(\d)', c['coluna']))
    qs, mudou = sorted((c for c in cols if re.match(r'p\d+-\d\w$', c['coluna'])), key=ordem), []
    for a, b in zip(qs, qs[1:]):
        if b['nota'].startswith(SOLTA) and b['parcial_inicio'] == '1' and a['fim'] == b['inicio'] and a['parcial_fim'] != '1':
            a['parcial_fim'] = '1'
            mudou.append(a['coluna'])
        if a['nota'].startswith(SOLTA) and a['parcial_fim'] == '1' and b['inicio'] == a['fim'] and b['parcial_inicio'] != '1':
            b['parcial_inicio'] = '1'
            mudou.append(b['coluna'])
    return mudou


def anotar(nomes):
    """Põe colunas novas na linha da sua página em paginas.csv, e acerta em colunas.csv as vizinhas delas."""
    arq = os.path.join(RAIZ, 'colunas.csv')
    cols = A.ler_csv(arq)
    mudou = emendar(cols)
    if mudou:
        with open(arq, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, cols[0].keys(), lineterminator='\n')
            w.writeheader()
            w.writerows(cols)
        print('vizinhas:', *mudou)
    pg = A.ler_csv(FEITAS)
    with open(FEITAS, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, ['pagina', 'colunas', 'avisos'], lineterminator='\n')
        w.writeheader()
        for x in pg:
            tem = x['colunas'].split()
            w.writerow(dict(x, colunas=' '.join(tem + [n for n in nomes if n.split('-')[0] == 'p' + x['pagina'] and n not in tem])))


def completar(paginas):
    """vaos() nas páginas já registradas."""
    import cv2
    import codice, pagina as P, testar as T, treinar as R
    with open(os.path.join(AQUI, MODELO), encoding='utf-8') as f:
        m = json.load(f)
    pasta = os.path.join(RAIZ, 'trabalho')
    os.makedirs(pasta, exist_ok=True)
    texto, versos = biblia()
    indice = collections.defaultdict(list)
    for i in range(len(texto) - K + 1):
        indice[texto[i:i + K]].append(i)
    leitor = R.leitor(T.baixar(m['url'], os.path.join(pasta, m['versao'] + '-' + m['arquivo']), 'sha256', m['sha256']))
    with open(os.path.join(RAIZ, 'colunas.csv'), encoding='utf-8') as f:
        campos = next(csv.reader(f))
    for n in paginas:
        cols = [c for c in A.colunas() if re.match(rf'p{n}-\d\w$', c['coluna']) and c['arranjo'] == ARRANJO]
        if not cols or P.blocos(n) or {c['inicio'].split('.')[0] for c in cols} & {x['livro'] for x in A.livros()} or any(c['nota'].startswith(SOLTA) for c in cols) and not os.environ.get('DE_NOVO'):
            continue                                        # livro já revisto por uma pessoa, ou página já completada
        foto = codice.pagina_do_pdf(codice.conferido(), int(n), 3840, os.path.join(pasta, f'foto-pdf-{n}.jpg'))
        novas = vaos(n, foto, P.segmentar(cv2.imread(foto), True, True, n), cols, leitor, texto, versos, indice, campos)
        os.remove(foto)
        if novas:
            with open(os.path.join(RAIZ, 'colunas.csv'), 'a', encoding='utf-8', newline='') as f:
                csv.DictWriter(f, campos, lineterminator='\n').writerows(novas)
            anotar([c['coluna'] for c in novas])
        print(f'página {n}: {len(novas)} parte(s) nova(s)', flush=True)


def procurar(foto, k, achadas, p, fim, larg, altura, leitor, texto, primeira=True):
    """[(lugar da linha, começo, fim no controle)] de uma coluna. A cada linha, experimenta alturas e inclinações perto de onde ela devia
    estar e fica com a que o leitor lê mais parecida com o que o controle traz dali em diante. O controle só diz onde está a linha."""
    import treinar as R
    minhas = sorted((q for q in achadas if q['coluna'] == k), key=lambda q: q['topo'])
    meio = lambda v: sorted(v)[len(v) // 2]
    x0, x1, alt, g = meio([q['x0'] for q in minhas]), meio([q['x1'] for q in minhas]), meio([q['base'] - q['topo'] for q in minhas]), meio([q['g'] for q in minhas])
    difs = [b['topo'] - a['topo'] for a, b in zip(minhas, minhas[1:]) if 95 < b['topo'] - a['topo'] < 150]
    passo, out, y = meio(difs) if difs else 122, [], next(q['topo'] for q in minhas if q['topo'] > .07 * altura)

    def tentar(lugares, a, b):
        qs = [dict(x0=x0, x1=x1, topo=t, base=t + alt, g=i, coluna=k, linha=str(n)) for n, (t, i) in enumerate(lugares, 1) if 0 < t < altura - alt]
        melhor = (0, None, 0, 0, 0, '')
        for q, t in zip(qs, leitor(foto, qs, R.CIMA, R.BAIXO)):
            t = ''.join(x for x in t if 'א' <= x <= 'ת')
            s, i, j = parecida(t, texto[a:b])
            n = s * len(t)
            nota = n - 1.2 * (len(t) - n) - (.1 * abs(a + i - p) if primeira else .25 * max(0, i - 3))
            if nota > melhor[0]:
                melhor = (nota, q, a + i, a + j, s, t)
        return melhor
    while y < .9 * altura and p < fim:
        a, b = (max(0, p - 260), p + 260) if primeira else (max(0, p - 2), p + 75)
        m = tentar([(y + d, g + i) for d in range(-56, 57, 14) for i in (-.02, 0, .02)], a, b)
        if m[1]:
            m = max(m, tentar([(m[1]['topo'] + d, m[1]['g'] + i) for d in (-7, 0, 7) for i in (-.01, 0, .01) if d or i], a, b), key=lambda x: x[0])
        nota, q, i, j, s, t = m
        certo = q and s >= .6 and s * (j - i) >= (8 if primeira or i - p > 12 else 3)
        print(f'  y={y} ', f'topo={q["topo"]} g={q["g"]:.3f}' if q else '', round(s, 2), t, '|', texto[p:p + 24], '' if certo else 'NÃO', flush=True)
        if certo:
            if i - p > 4 and not primeira:
                print('    pulou', texto[p:i])
            out.append((q, i, j, len(t) * (1 - s)))
            y, p, primeira = q['topo'] + passo, j, False
        else:
            y += passo
    return out


def refazer(quais):
    """Registra de novo colunas de páginas em que a divisão por regiões falhou: linhas tortas, apagadas ou de espaçamento irregular."""
    import cv2, shutil
    import codice, pagina as P, testar as T, treinar as R
    with open(os.path.join(AQUI, MODELO), encoding='utf-8') as f:
        m = json.load(f)
    pasta = os.path.join(RAIZ, 'trabalho')
    os.makedirs(pasta, exist_ok=True)
    texto, versos = biblia()
    onde = {v: i for i, v in versos}
    leitor = R.leitor(T.baixar(m['url'], os.path.join(pasta, m['versao'] + '-' + m['arquivo']), 'sha256', m['sha256']))
    for qual in quais:
        n, k = qual.split('-')
        todas = A.colunas()
        velhas = [c for c in todas if c['coluna'].startswith(f'p{n}-{k}')]
        base = velhas[0] if velhas else next(c for c in todas if c['coluna'].startswith(f'p{n}-'))
        if any(A.decisoes(c['coluna']) for c in velhas):
            raise SystemExit(f'{qual}: já tem decisões de uma pessoa')
        foto = codice.pagina_do_pdf(codice.conferido(), int(n), 3840, os.path.join(pasta, f'foto-pdf-{n}.jpg'))
        altura, larg = cv2.imread(foto).shape[:2]
        achadas = P.segmentar(cv2.imread(foto), True, True, n)
        prim = min(velhas, key=lambda c: onde[c['inicio']])
        ini, sabe = onde[prim['inicio']], False
        if A.pronta(prim):                                  # a primeira linha já lida diz de que ponto do versículo se parte
            t = ''.join(s['c'] for s in A.leitura(prim['coluna'], 'A'))[:45]
            v, i, _ = parecida(t, texto[ini:ini + 320])
            sabe = v > .75
            ini += i if sabe else 0
        fim = max(onde[c['fim']] for c in velhas) + 900
        print(qual, 'velhas', [c['coluna'] for c in velhas], flush=True)
        ls = procurar(foto, int(k), achadas, ini, fim, larg, altura, leitor, texto, not sabe)
        os.remove(foto)
        # só troca se ficou melhor: mais letras no lugar, e a coluna toda coberta
        antes = sum((1 - acerto(c)) * sum(1 for _ in A.leitura(c['coluna'], 'A')) for c in velhas if A.pronta(c))
        linhas = sum(int(c['linha_fim']) - int(c['linha_ini']) + 1 for c in velhas)
        agora = sum(x[3] for x in ls)
        ult = max(velhas, key=lambda c: onde[c['fim']])
        t = ''.join(s['c'] for s in A.leitura(ult['coluna'], 'A'))[-16:] if A.pronta(ult) else ''
        a = max(0, onde[ult['fim']] - 40)
        v, _, j = parecida(t, texto[a:a + 340])
        cobre = len(ls) >= linhas or ls and len(ls) == linhas - 1 and v > .6 and ls[-1][2] >= a + j - 4
        vale = cobre and agora < antes + 12 * max(0, len(ls) - linhas) - 4 and not any(b[1] - a[2] > 12 for a, b in zip(ls, ls[1:]))
        print(f'{qual}: antes {linhas} linhas e {antes:.0f} letras fora do lugar; agora {len(ls)} e {agora:.0f}', '' if vale else '; fica como estava', flush=True)
        if not vale:
            continue
        ls = [x[:3] for x in ls]
        while ls and ls[-1][2] - ls[-1][1] < 4:             # um cisco no fim da página
            ls.pop()
        livro_de = lambda p, q: versiculos(p, q, versos, len(texto))[0].split('.')[0]
        grupos = []                                         # divide onde há linha em branco e onde começa outro livro
        for q, i, j in ls:
            if grupos and q['topo'] - grupos[-1][-1][0]['topo'] < 190 and livro_de(i, j) == livro_de(*grupos[-1][-1][1:]):
                grupos[-1].append((q, i, j))
            else:
                grupos.append([(q, i, j)])
        novas, lugares, p = [], [], 1
        for t, tr in enumerate(x for x in grupos if livro_de(*x[0][1:]) not in POETICOS):
            q0, q1 = tr[0][0], tr[-1][0]
            ate = tr[-1][2]
            while ate > tr[-1][1] + 1 and livro_de(ate - 1, ate) != livro_de(*tr[-1][1:]):
                ate -= 1
            ini_, fim_, pi, pf = versiculos(tr[0][1], ate, versos, len(texto))
            x, l = q0['x0'] + int(larg * .03), q0['x1'] - q0['x0'] - int(larg * .046)
            folga, d0, d1 = 32, q0['g'] * (x + l / 2 - q0['x0']), q1['g'] * (x + l / 2 - q1['x0'])
            y0, y1 = max(0, round(q0['topo'] - folga + d0)), round(q1['base'] + folga + d1)
            col = dict(base, coluna=f'p{n}-{k}{chr(97 + t)}', x=x, l=l, y=y0, a=y1 - y0, margem_x=max(0, x - 160), margem_l=min(1250, larg - max(0, x - 160)), linha_ini=p,
                       linha_fim=p + len(tr) - 1, inicio=ini_, fim=fim_, parcial_inicio=pi, parcial_fim=pf, nota='Linhas achadas uma a uma pela leitura (leitor/lugares.csv).')
            novas.append(col)
            lugares += [dict(coluna=col['coluna'], linha=p + i, **{c: q[c] for c in ('x0', 'x1', 'topo', 'base')}, g=round(q['g'], 4)) for i, (q, _, _) in enumerate(tr)]
            p += len(tr)
            print(col['coluna'], ini_, fim_, pi or 0, pf or 0, 'linhas', len(tr), flush=True)
        with open(os.path.join(pasta, f'refeita-{qual}.json'), 'w', encoding='utf-8') as f:
            json.dump({'velhas': [c['coluna'] for c in velhas], 'novas': novas, 'lugares': lugares}, f, ensure_ascii=False)
        aplicar([os.path.join(pasta, f'refeita-{qual}.json')])


def aplicar(arquivos):
    """Põe em colunas.csv, paginas.csv e leitor/lugares.csv o que refazer() achou, e apaga o que era das partes velhas."""
    import glob, shutil
    for arquivo in arquivos:
        with open(arquivo, encoding='utf-8') as f:
            d = json.load(f)
        tirar, novas = set(d['velhas']), d['novas']
        n = novas[0]['coluna'].split('-')[0][1:]
        todas, arq = A.colunas(), os.path.join(RAIZ, 'colunas.csv')
        with open(arq, encoding='utf-8') as f:
            campos = next(csv.reader(f))
        escrever(arq, campos, [c for c in todas if c['coluna'] not in tirar] + novas)
        arq = os.path.join(AQUI, 'lugares.csv')
        escrever(arq, ['coluna', 'linha', 'x0', 'x1', 'topo', 'base', 'g'], [q for q in A.ler_csv(arq) if q['coluna'] not in tirar] + d['lugares'])
        for c in tirar:
            for x in ('leituras', 'exames'):
                shutil.rmtree(os.path.join(RAIZ, x, c), ignore_errors=True)
            for x in ('pesos', 'divergencias', 'revisao', 'saida/*'):
                for y in glob.glob(os.path.join(RAIZ, *x.split('/'), c + '.*')):
                    os.remove(y)
        feitas = A.ler_csv(FEITAS)
        for x in feitas:
            if x['pagina'] == n:
                x['colunas'] = ' '.join([c for c in x['colunas'].split() if c not in tirar] + [c['coluna'] for c in novas])
                x['avisos'] = '; '.join(y for y in x['avisos'].split('; ') if not y.startswith(novas[0]['coluna'][:-1]))
        escrever(FEITAS, ['pagina', 'colunas', 'avisos'], feitas)


def escrever(arq, campos, linhas):
    with open(arq, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, campos, lineterminator='\n')
        w.writeheader()
        w.writerows(linhas)


def main(paginas):
    import cv2
    import codice, ler, pagina as P, testar as T, treinar as R
    with open(os.path.join(AQUI, MODELO), encoding='utf-8') as f:
        m = json.load(f)
    pasta = os.path.join(RAIZ, 'trabalho')
    os.makedirs(pasta, exist_ok=True)
    if not os.path.exists(codice.PDF):
        codice.obter()
    texto, versos = biblia()
    indice = collections.defaultdict(list)
    for i in range(len(texto) - K + 1):
        indice[texto[i:i + K]].append(i)
    leitor = R.leitor(T.baixar(m['url'], os.path.join(pasta, m['versao'] + '-' + m['arquivo']), 'sha256', m['sha256']))
    with open(os.path.join(RAIZ, 'colunas.csv'), encoding='utf-8') as f:
        campos = next(csv.reader(f))
    prontos = {x['livro'] for x in A.livros()}
    for n in paginas:
        url, novas, avisos = FOTO.format(n), [], []
        h = f'pdf:{codice.conferido()}:{n}'                 # a página sai do PDF; o endereço serve para uma pessoa vê-la
        foto = codice.pagina_do_pdf(codice.conferido(), int(n), 3840, os.path.join(pasta, f'foto-pdf-{n}.jpg'))
        im = cv2.imread(foto)
        alt, larg = im.shape[:2]
        try:
            achadas = P.segmentar(im, True, True, n)
        except Exception as e:                              # capa, folha sem texto, página que não tem três colunas
            achadas = []
            avisos.append(f'sem três colunas de texto ({type(e).__name__})')
        for c in (1, 2, 3):
            ls = [q for q in achadas if q['coluna'] == c and not q.get('fraca')]
            lidas = [''.join(x for x in t if 'א' <= x <= 'ת') for t in leitor(foto, ls, R.CIMA, R.BAIXO)] if ls else []
            if any(q.get('larga') for q in ls):
                novas += largo(n, c, ls, lidas, texto, versos, indice, campos, url, h, larg, alt, avisos, prontos)
                continue
            ls, lidas = [q for q, t in zip(ls, lidas) if t], [t for t in lidas if t]
            trechos, passo = partes(ls, localizar(lidas, texto, indice), versos)
            livro_de = lambda o: versiculos(o[0], o[1], versos, len(texto))[0].split('.')[0]
            trechos = [list(g) for tr in trechos for _, g in itertools.groupby(tr, key=lambda x: livro_de(x[1]))]      # um livro acaba e outro começa
            k = 1
            for i, tr in enumerate(trechos):
                q0, q1 = tr[0][0], tr[-1][0]
                ate = tr[-1][1][1]
                while ate > tr[-1][1][0] + 1 and livro_de((ate - 1, ate)) != livro_de(tr[-1][1]):      # a última linha do livro não invade o seguinte
                    ate -= 1
                ini, fim, pi, pf = versiculos(tr[0][1][0], ate, versos, len(texto))
                x, l = q0['x0'] + int(larg * .03), q0['x1'] - q0['x0'] - int(larg * .046)
                desvio, folga = q0['g'] * (x + l / 2 - q0['x0']), (passo - q0['base'] + q0['topo']) / 2
                col = dict.fromkeys(campos, '')
                col.update(coluna=f'p{n}-{c}{"abcdefgh"[i]}', imagem_url=url, imagem_hash=h, largura=larg, altura=alt, x=x, l=l,
                           y=max(0, round(q0['topo'] - folga + desvio)), a=round(q1['base'] - q0['topo'] + 2 * folga), margem_x=max(0, x - 160),
                           margem_l=min(1250, larg - max(0, x - 160)), linha_ini=k, linha_fim=k + len(tr) - 1, inicio=ini, fim=fim,
                           parcial_inicio=pi, parcial_fim=pf, arranjo=ARRANJO, nota='Região e versículos achados por programa.')
                k += len(tr)
                livro = ini.split('.')[0]
                if livro in POETICOS or livro in prontos:
                    avisos.append(f'{col["coluna"]}: {livro} ' + ('é livro poético, fora do alcance dos leitores' if livro in POETICOS else 'já foi transcrito e revisto'))
                    continue
                try:
                    if ini.split('.')[0] != fim.split('.')[0]:
                        raise SystemExit('dois livros na mesma parte')
                    if [q['topo'] for q in ler.escolher(achadas, {a: str(b) for a, b in col.items()})] != [q['topo'] for q, _ in tr]:
                        raise SystemExit('as linhas da região não são as que foram lidas')
                except SystemExit as e:
                    avisos.append(f'{col["coluna"]}: {e}')
                    continue
                novas.append(col)
                print(col['coluna'], ini, fim, pi or 0, pf or 0, 'linhas', len(tr), flush=True)
        novas += vaos(n, foto, achadas, novas, leitor, texto, versos, indice, campos) if achadas and not P.blocos(n) else []
        emendar(novas)
        with open(os.path.join(RAIZ, 'colunas.csv'), 'a', encoding='utf-8', newline='') as f:
            csv.DictWriter(f, campos, lineterminator='\n').writerows(novas)
        existe = os.path.exists(FEITAS)
        with open(FEITAS, 'a', encoding='utf-8', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            if not existe:
                w.writerow(['pagina', 'colunas', 'avisos'])
            w.writerow([n, ' '.join(c['coluna'] for c in novas), '; '.join(avisos)])
        print(f'página {n}: {len(novas)} parte(s); avisos: {avisos or "nenhum"}', flush=True)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    print(json.dumps(pendentes())) if sys.argv[1:] == ['--pendentes'] else print(leitor_de(sys.argv[2])) if sys.argv[1] == '--leitor' else falsas(sys.argv[2:]) if sys.argv[1] == '--falsas' else refazer(sys.argv[2:]) if sys.argv[1] == '--refazer' else aplicar(sys.argv[2:]) if sys.argv[1] == '--aplicar' else completar(sys.argv[2:]) if sys.argv[1] == '--vaos' else anotar(sys.argv[2:]) if sys.argv[1] == '--anotar' else main(sys.argv[1:])
