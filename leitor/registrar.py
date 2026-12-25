#!/usr/bin/env python3
"""Registra em colunas.csv as colunas de páginas inteiras, sem ninguém medir nada: acha as linhas, lê com o modelo do leitor A
e descobre, comparando com o controle, que versículos estão ali.

    registrar.py PÁGINA [PÁGINA ...]        número da página no PDF do Commons (ver FOTO)
    registrar.py --pendentes                páginas de fila.txt que ainda não estão em paginas.csv
    registrar.py --falsas [COLUNA ...]      tira de colunas.csv as já lidas que não são texto bíblico (todas, se não se diz qual)
    registrar.py --leitor COLUNA            que leitor A usar: o que não treinou com o livro da coluna

Onde há linhas em branco, ou onde começa outro livro, a coluna é dividida. Linhas que não batem com o texto da região (Massorá)
ficam de fora. Só serve para páginas de três colunas. Requer numpy, opencv e kraken.
"""
import collections, csv, json, os, re, sys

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
        if re.match(r'p\d+-', c['coluna']) and (not nomes or c['coluna'] in nomes) and A.pronta(c) and not A.decisoes(c['coluna']):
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
    """(início, fim, parcial no começo, parcial no fim) do trecho p..q, com folga de duas letras."""
    from bisect import bisect_right
    so = [v for v, _ in versos]
    a = bisect_right(so, p + 2) - 1
    b = max(a, bisect_right(so, q - 3) - 1)
    ate = so[b + 1] if b + 1 < len(so) else fim
    return versos[a][1], versos[b][1], '1' if p > so[a] + 2 else '', '1' if q < ate - 2 else ''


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
            achadas = P.segmentar(im, True)
        except Exception as e:                              # capa, folha sem texto, página que não tem três colunas
            achadas = []
            avisos.append(f'sem três colunas de texto ({type(e).__name__})')
        for c in (1, 2, 3):
            ls = [q for q in achadas if q['coluna'] == c]
            lidas = [''.join(x for x in t if 'א' <= x <= 'ת') for t in leitor(foto, ls, R.CIMA, R.BAIXO)] if ls else []
            ls, lidas = [q for q, t in zip(ls, lidas) if t], [t for t in lidas if t]
            trechos, passo = partes(ls, localizar(lidas, texto, indice), versos)
            k = 1
            for i, tr in enumerate(trechos):
                q0, q1 = tr[0][0], tr[-1][0]
                ini, fim, pi, pf = versiculos(tr[0][1][0], tr[-1][1][1], versos, len(texto))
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
    print(json.dumps(pendentes())) if sys.argv[1:] == ['--pendentes'] else print(leitor_de(sys.argv[2])) if sys.argv[1] == '--leitor' else falsas(sys.argv[2:]) if sys.argv[1] == '--falsas' else main(sys.argv[1:])
