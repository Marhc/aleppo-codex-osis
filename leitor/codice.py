#!/usr/bin/env python3
"""Treino do leitor com o códice inteiro, sem ninguém medir nem acompanhar.

    codice.py obter                             baixa o PDF do códice
    codice.py achar PÁGINA-PÁGINA SAIDA.csv     lê as páginas e associa cada linha ao texto near-Aleppo
    codice.py achar-poeticos PÁGINA-PÁGINA PREFIXO    o mesmo nos livros poéticos, com os dois textos: PREFIXO-TEXTO.csv
    codice.py juntar PASTA                      reúne as saídas em leitor/treinos/codice.csv
    codice.py juntar-poeticos PASTA             o mesmo, em leitor/treinos/poeticos-TEXTO.csv
    codice.py treinar METADE PASTA [opções do ketos]

O códice é dividido por livros em duas metades. O modelo que treina numa metade só serve para ler a outra: assim nenhum leitor lê
uma página cujo texto já viu. Livros paralelos (Samuel, Reis e Crônicas) ficam na mesma metade. Sofonias, Ageu, Zacarias e
Malaquias não entram em nenhuma: servem para medir.

Os livros poéticos (Salmos, Jó e Provérbios) têm outra página, de duas colunas com linhas partidas ao meio, e outros acentos. Neles, cada
leitor de prosa continua o treino: ps lê Jó e Provérbios depois de treinar em Salmos, e jp faz o contrário. Para a leitura A o texto é o
MAM, e para a B, Leningrado. As páginas com Salmos 1 a 15 não entram em treino nenhum: servem para calibrar.

Jó e Provérbios têm poucos exemplos de alguns acentos (iluy, ole, galgal), e jp os perde nos Salmos. Por isso os Salmos também se dividem:
s1 parte de jp, treina ainda nos Salmos 73 a 150 e lê os Salmos 1 a 72; s2 faz o contrário. O Salmo 108 repete trechos do 57 e do 60: nem
um nem outros entram no treino de quem lê o par.
"""
import collections, csv, glob, hashlib, json, os, subprocess, sys, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path[:0] = [RAIZ, AQUI, os.path.join(RAIZ, 'leitores')]
import aleppo as A
import alinhar as L

TEXTO, LISTA = 'near-aleppo', os.path.join(AQUI, 'treinos', 'codice.csv')
METADES = {'1': '1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr'.split(), '2': 'Deut Josh Judg Isa Jer Ezek Hos Joel Amos Obad Jonah Mic Nah Hab'.split()}
POETICOS = {'ps': ['Ps'], 'jp': ['Job', 'Prov']}
SALMOS = {'s1': set(range(73, 151)) - {108}, 's2': set(range(1, 73)) - {57, 60}}      # os Salmos em que cada um treina
DE_FORA = {'485', '486', '487', '488'}                      # Salmos 1 a 15
# {metade: (livros, texto, lista de linhas, modelo de partida)}. Cada um parte do leitor que não leu trechos paralelos: Sl 96 e 105 estão em 1 Crônicas
TREINOS = {m: (v, TEXTO, LISTA, None) for m, v in METADES.items()}
for _m, _v in POETICOS.items():
    for _p, _t in (('a', 'mam'), ('b', 'leningrado')):
        TREINOS[f'{_m}-{_p}'] = (_v, _t, os.path.join(AQUI, 'treinos', f'poeticos-{_t}.csv'), 'modelo.json' if _p == 'b' else 'modelo-codice-1.json' if _m == 'ps' else 'modelo-codice-2.json')
for _p, _t in (('a', 'mam'), ('b', 'leningrado')):
    for _m in SALMOS:
        TREINOS[f'{_m}-{_p}'] = (['Ps', 'Job', 'Prov'], _t, os.path.join(AQUI, 'treinos', f'poeticos-{_t}.csv'), f'modelo-jp-{_p}.json')
URL = 'https://upload.wikimedia.org/wikipedia/commons/9/9a/1_Aleppo_Codex_FULL_high-resolution.pdf'
PDF = os.path.join(RAIZ, 'fotos-do-codice', 'codice.pdf')
CAMPOS = 'pagina livro coluna linha x0 x1 topo base g ini fim custo'.split()
VALIDA = 17                                                 # uma página em cada 17 só acompanha o treino
LARGURA = 1920                                              # no treino; as linhas são achadas no dobro disso


def obter():
    """Baixa o PDF do códice uma vez só (pedir página por página esbarra no limite do Wikimedia) e escreve no fim quantas páginas tem."""
    import time
    import pypdfium2
    import executar
    if not os.path.exists(PDF):
        os.makedirs(os.path.dirname(PDF), exist_ok=True)
        req = urllib.request.Request(URL, headers={'User-Agent': executar.AGENTE})
        for vez in range(8):
            try:
                with urllib.request.urlopen(req, timeout=300) as r, open(PDF + '.tmp', 'wb') as f:
                    falta = int(r.headers.get('Content-Length') or 0)
                    while True:
                        b = r.read(1 << 22)
                        if not b:
                            break
                        f.write(b)
                        falta -= len(b)
                if falta > 0:
                    raise OSError('download incompleto')
                break
            except OSError as e:
                if vez == 7:
                    raise
                print('download:', e, file=sys.stderr, flush=True)
                time.sleep(min(60 * 2 ** vez, 600))
        os.replace(PDF + '.tmp', PDF)
    print('bytes', os.path.getsize(PDF), 'sha1', sha1(), file=sys.stderr, flush=True)
    print(len(pypdfium2.PdfDocument(PDF)))


def sha1():
    h = hashlib.sha1()
    with open(PDF, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def conferido():
    """SHA-1 do PDF, calculado uma vez só por arquivo."""
    marca, e = PDF + '.sha1', os.stat(PDF)
    selo = f'{e.st_size} {e.st_mtime_ns} '
    if not os.path.exists(marca) or not A.sem_mudar(marca).startswith(selo):
        A.gravar(marca, selo + sha1())
    return A.sem_mudar(marca).split()[2]


def pagina_do_pdf(sha, n, largura, destino):
    """Grava em destino a página n, tirada do PDF guardado; se ele não está aqui, baixa-o."""
    import pypdfium2
    if not os.path.exists(PDF):
        obter()
    if conferido() != sha:
        raise SystemExit('o PDF do códice não é o registrado em colunas.csv')
    foto(pypdfium2.PdfDocument(PDF), n, largura).save(destino, quality=95)
    return destino


def foto(pdf, n, largura):
    p = pdf[n - 1]
    return p.render(scale=largura / p.get_width()).to_pil().convert('RGB')


def achar(faixa, saida):
    import cv2
    import pypdfium2
    import pagina, registrar, testar as T, treinar as R
    from bisect import bisect_right
    a, b = map(int, faixa.split('-'))
    os.makedirs('trabalho', exist_ok=True)
    with open(os.path.join(AQUI, registrar.MODELO), encoding='utf-8') as f:
        m = json.load(f)
    ler = R.leitor(T.baixar(m['url'], os.path.join('trabalho', m['arquivo']), 'sha256', m['sha256']))
    texto, versos = registrar.biblia()
    indice, so, P, out = collections.defaultdict(list), [v for v, _ in versos], {}, []
    for i in range(len(texto) - registrar.K + 1):
        indice[texto[i:i + registrar.K]].append(i)
    pdf = pypdfium2.PdfDocument(PDF)
    for n in range(a, b + 1):
        arq = os.path.join('trabalho', f'{n}.jpg')
        foto(pdf, n, 2 * LARGURA).save(arq, quality=95)
        try:
            achadas = pagina.segmentar(cv2.imread(arq), True)
        except Exception as e:                              # página sem três colunas de texto
            print(n, 'sem colunas:', e)
            continue
        por = collections.Counter()
        for c in (1, 2, 3):
            ls = [q for q in achadas if q['coluna'] == c]
            lidas = [''.join(x for x in t if 'א' <= x <= 'ת') for t in ler(arq, ls, R.CIMA, R.BAIXO)] if ls else []
            livros = collections.defaultdict(list)
            for q, t, o in zip(ls, lidas, registrar.localizar(lidas, texto, indice)):
                if o and len(t) >= 6:
                    livros[versos[bisect_right(so, (o[0] + o[1]) // 2) - 1][1].split('.')[0]].append((q, t))
            for livro, qs in livros.items():
                if livro not in METADES['1'] + METADES['2']:
                    continue
                if livro not in P:
                    P[livro] = L.palavras([livro], TEXTO)
                for (q, _), y in zip(qs, L.alinhar([t for _, t in qs], P[livro])):
                    if y and all(w[2] for w in P[livro][y[0]:y[1]]):
                        out.append(dict(q, pagina=n, livro=livro, ini=y[0], fim=y[1], custo=y[2]))
                        por[livro] += 1
        os.remove(arq)
        print(n, dict(por), flush=True)
    with open(saida, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator='\n', extrasaction='ignore')
        w.writeheader()
        w.writerows(out)


def achar_poeticos(faixa, prefixo):
    """Cada metade de linha é um pedaço, lido na ordem do texto. A mesma leitura é associada aos dois textos de treino."""
    import cv2
    import pypdfium2
    import pagina, testar as T, treinar as R
    a, b = map(int, faixa.split('-'))
    os.makedirs('trabalho', exist_ok=True)
    with open(os.path.join(AQUI, 'modelo-codice-1.json'), encoding='utf-8') as f:
        m = json.load(f)
    modelo = T.baixar(m['url'], os.path.join('trabalho', m['arquivo']), 'sha256', m['sha256'])
    ler = R.leitor(modelo)
    pdf, livros = pypdfium2.PdfDocument(PDF), sum(POETICOS.values(), [])
    P = {(t, l): L.palavras([l], t) for t in ('mam', 'leningrado') for l in livros}
    out = {'mam': [], 'leningrado': []}
    for n in range(a, b + 1):
        arq = os.path.join('trabalho', f'{n}.jpg')
        foto(pdf, n, 2 * LARGURA).save(arq, quality=95)
        achadas = ajustar([dict(q, pagina=n) for q in pagina.segmentar(cv2.imread(arq), True, nome=n, duas=True)], {n: arq}, modelo)
        por, pedacos = collections.Counter(), collections.Counter((q['coluna'], q.get('larga')) for q in achadas)
        for c in sorted({q['coluna'] for q in achadas}):
            ls = [q for q in achadas if q['coluna'] == c]
            lidas = [''.join(x for x in t if 'א' <= x <= 'ת') for t in ler(arq, ls, R.CIMA, R.BAIXO)]
            for t in out:
                melhor = {}                                 # uma página pode ter o fim de um livro e o começo de outro
                for l in livros:
                    for i, y in enumerate(L.alinhar(lidas, P[t, l])):
                        if y and (i not in melhor or y[2] < melhor[i][1][2]):
                            melhor[i] = l, y
                for i, (l, y) in sorted(melhor.items()):
                    if all(w[2] for w in P[t, l][y[0]:y[1]]):
                        out[t].append(dict(ls[i], pagina=n, livro=l, ini=y[0], fim=y[1], custo=y[2]))
                        por[f'{t} {l}'] += 1
        os.remove(arq)
        xs = {c: (min(q['x0'] for q in achadas if q['coluna'] == c), max(q['x1'] for q in achadas if q['coluna'] == c)) for c in {q['coluna'] for q in achadas}}
        print(n, 'colunas', xs, 'linhas', len(pedacos), 'pedaços', len(achadas), dict(por), flush=True)
    for t, ls in out.items():
        with open(f'{prefixo}-{t}.csv', 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, CAMPOS, lineterminator='\n', extrasaction='ignore')
            w.writeheader()
            w.writerows(ls)


def ajustar(pedacos, fotos, modelo):
    """A página se curva, e a altura achada para a coluna pode cair entre duas linhas. Cada pedaço experimenta alturas e inclinações vizinhas e
    fica com aquela em que o leitor de prosa tem mais letras com mais certeza."""
    from PIL import Image
    from kraken.configs import RecognitionInferenceConfig
    from kraken.tasks import RecognitionTaskModel
    import treinar as R
    net, out = RecognitionTaskModel.load_model(modelo), []
    for n, arq in fotos.items():
        im, qs, tent = Image.open(arq).convert('RGB'), [q for q in pedacos if q['pagina'] == n], []
        for i, q in enumerate(qs):
            alt = q['base'] - q['topo']
            for d in (0, -.35, .35, -.7, .7, -1, 1):
                for g in (0, -.015, .015):
                    y = round(d * alt - g * (q['x1'] - q['x0']) / 2)
                    tent.append((i, d, g, dict(q, topo=q['topo'] + y, base=q['base'] + y, g=round(float(q['g']) + g, 4))))
        nota = [[] for _ in qs]
        for (i, d, g, q), r in zip(tent, net.predict(im, R.segmentacao(arq, [t[3] for t in tent], R.CIMA, R.BAIXO), RecognitionInferenceConfig())):
            v = sum(c for x, c in zip(r.prediction, r.confidences) if 'א' <= x <= 'ת')
            nota[i].append((v - (1.5 if d or g else 0), dict(q, desvio=d, giro=g)))               # só muda se valer a pena
        fica = []
        for ns in sorted((sorted(ns, key=lambda x: -x[0]) for ns in nota), key=lambda ns: -ns[0][0]):
            for v, q in ns:                                 # quem lê melhor escolhe primeiro; dois pedaços não ficam no mesmo lugar
                if v >= 1.5 and not any(mesmo(q, z) for z in fica):
                    fica.append(q)
                    break
        out += em_ordem(fica)
        print(n, 'pedaços', len(qs), 'ficam', len(fica), 'mudados', sum(1 for q in fica if q['desvio'] or q['giro']), flush=True)
    return out


def meio(q):
    return q['topo'] + float(q['g']) * (q['x1'] - q['x0']) / 2


def mesmo(a, b):
    """Os dois pedaços cobrem o mesmo lugar da página?"""
    comum = min(a['x1'], b['x1']) - max(a['x0'], b['x0'])
    return a['coluna'] == b['coluna'] and abs(meio(a) - meio(b)) < .75 * (a['base'] - a['topo']) and comum > .3 * min(a['x1'] - a['x0'], b['x1'] - b['x0'])


def em_ordem(qs):
    """Os pedaços de uma página na ordem do texto, com as linhas numeradas de novo."""
    out = []
    for c in sorted({q['coluna'] for q in qs}):
        filas = []
        for q in sorted((q for q in qs if q['coluna'] == c), key=meio):
            if filas and meio(q) - meio(filas[-1][0]) < .9 * (q['base'] - q['topo']):
                filas[-1].append(q)
            else:
                filas.append([q])
        out += [dict(q, linha=i) for i, q in enumerate((q for f in filas for q in sorted(f, key=lambda q: -q['x1'])), 1)]
    return out


def so_texto(qs):
    """Tira de cada coluna as linhas da Massorá, em cima e embaixo: ficam longe do bloco do texto, onde o passo entre linhas é constante.

    Vale o bloco com mais linhas; outro bloco grande (5 linhas ou mais) também fica, porque um livro pode começar depois de linhas em branco."""
    out = []
    for c in sorted({(q['pagina'], q['coluna']) for q in qs}):
        filas = []
        for q in sorted((q for q in qs if (q['pagina'], q['coluna']) == c), key=meio):
            if filas and meio(q) - meio(filas[-1][0]) < .9 * (q['base'] - q['topo']):
                filas[-1].append(q)
            else:
                filas.append([q])
        ys = [sum(map(meio, f)) / len(f) for f in filas]
        passos = sorted(b - a for a, b in zip(ys, ys[1:]))
        passo = passos[len(passos) // 2] if passos else 0
        grupos = [[0]]
        for i in range(1, len(filas)):
            if ys[i] - ys[i - 1] > 1.7 * passo:
                grupos.append([])
            grupos[-1].append(i)
        maior = max(grupos, key=len)
        out += [q for g in grupos if g is maior or len(g) >= 5 for i in g for q in filas[i]]
    return sorted(out, key=lambda q: (q['pagina'], q['coluna'], q['linha']))


def ler_poeticos(modelos, destino, faixa='485-488'):
    """Lê as páginas que ficaram fora dos treinos com os leitores de prosa em uso e com os modelos da pasta. Serve para medir; nada entra em leituras/."""
    import cv2
    import pypdfium2
    import pagina, testar as T, treinar as R
    os.makedirs('trabalho', exist_ok=True)
    quem = {}
    for ficha in ('modelo.json', 'modelo-codice-1.json', 'modelo-codice-2.json', 'modelo-ps-a.json', 'modelo-ps-b.json', 'modelo-jp-a.json', 'modelo-jp-b.json', 'modelo-s1-a.json', 'modelo-s1-b.json', 'modelo-s2-a.json', 'modelo-s2-b.json'):
        with open(os.path.join(AQUI, ficha), encoding='utf-8') as f:
            m = json.load(f)
        quem[m['versao']] = T.baixar(m['url'], os.path.join('trabalho', m['arquivo']), 'sha256', m['sha256'])
    for arq in sorted(glob.glob(os.path.join(modelos, '**', '*.safetensors'), recursive=True)):
        quem[os.path.basename(arq)[len('codice-'):-len('.safetensors')]] = arq       # modelo ainda não publicado
    pdf, (a, b), pedacos, fotos = pypdfium2.PdfDocument(PDF), map(int, faixa.split('-')), [], {}
    for n in range(a, b + 1):
        fotos[n] = os.path.join('trabalho', f'{n}.jpg')
        foto(pdf, n, 2 * LARGURA).save(fotos[n], quality=95)
        pedacos += [dict({k: v.item() if hasattr(v, 'item') else v for k, v in q.items()}, pagina=n) for q in pagina.segmentar(cv2.imread(fotos[n]), True, nome=n, duas=True)]
    pedacos = so_texto(ajustar(pedacos, fotos, quem['leitor-jp-a-v1']))      # o de prosa ajusta pior: comparacao/poeticos.md
    leituras, lugares = {}, {}
    for nome, arq in quem.items():
        ler, leituras[nome], lugares[nome] = R.leitor(arq), [], []
        for n in fotos:
            leituras[nome] += ler(fotos[n], [q for q in pedacos if q['pagina'] == n], R.CIMA, R.BAIXO, lugares[nome])
        print(nome, len(leituras[nome]), flush=True)
    A.gravar(destino, json.dumps({'pedacos': pedacos, 'leituras': leituras, 'lugares': lugares}, ensure_ascii=False) + '\n')


def juntar_poeticos(pasta):
    for t in ('mam', 'leningrado'):
        ls = [x for arq in glob.glob(os.path.join(pasta, '**', f'*-{t}.csv'), recursive=True) for x in A.ler_csv(arq)]
        ls.sort(key=lambda x: (int(x['pagina']), int(x['coluna']), int(x['linha'])))
        destino = os.path.join(AQUI, 'treinos', f'poeticos-{t}.csv')
        with open(destino, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, CAMPOS, lineterminator='\n')
            w.writeheader()
            w.writerows(ls)
        A.gravar(destino[:-3] + 'json', json.dumps({'url': URL, 'sha1': sha1(), 'texto': t}, indent=1) + '\n')
        for l in sum(POETICOS.values(), []):
            q = [x for x in ls if x['livro'] == l]
            P = L.palavras([l], t)
            lidas = {i for x in q for i in range(int(x['ini']), int(x['fim']))}
            print(f'{t} {l}: {len({x["pagina"] for x in q})} páginas, {len(q)} pedaços, {100 * len(lidas) / len(P):.1f}% das palavras do texto')


def juntar(pasta):
    ls = [x for arq in glob.glob(os.path.join(pasta, '**', '*.csv'), recursive=True) for x in A.ler_csv(arq)]
    ls.sort(key=lambda x: (int(x['pagina']), int(x['coluna']), int(x['linha'])))
    with open(LISTA, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator='\n')
        w.writeheader()
        w.writerows(ls)
    A.gravar(LISTA[:-3] + 'json', json.dumps({'url': URL, 'sha1': sha1(), 'texto': TEXTO}, indent=1) + '\n')
    for k, v in METADES.items():
        q = [x for x in ls if x['livro'] in v]
        print(f'metade {k}: {len({x["pagina"] for x in q})} páginas, {len(q)} linhas')


def preparar(metade, pasta):
    import pypdfium2
    import treinar as R
    livros, texto, lista, _ = TREINOS[metade]
    with open(lista[:-3] + 'json', encoding='utf-8') as f:
        if json.load(f)['sha1'] != sha1():
            raise SystemExit('o PDF do códice mudou')
    pdf = pypdfium2.PdfDocument(PDF)
    os.makedirs(pasta, exist_ok=True)
    por, P = collections.defaultdict(list), {l: L.palavras([l], texto) for l in livros}
    outra, todas = set(), A.ler_csv(lista)
    quantas = collections.Counter((x['pagina'], x['livro']) for x in todas)
    for x in todas:
        if lista != LISTA and (x['pagina'] in DE_FORA or quantas[x['pagina'], x['livro']] < 5):      # um pedaço ou dois de outro livro: acaso
            continue
        s = SALMOS.get(metade.split('-')[0]) if x['livro'] == 'Ps' else None
        if x['livro'] in P and (not s or {int(w[0].split('.')[1]) for w in P['Ps'][int(x['ini']):int(x['fim'])]} <= s):
            por[x['pagina']].append(x)
        else:
            outra.add(x['pagina'])
    de_salmos = [n for n in sorted(por, key=int) if n not in outra and all(x['livro'] == 'Ps' for x in por[n])]
    listas = {'treino': [], 'validacao': []}
    for k, n in enumerate(sorted(por, key=int)):
        if n in outra:                                      # página dividida entre as metades: fora das duas
            continue
        im = foto(pdf, int(n), LARGURA)
        im.save(os.path.join(pasta, n + '.jpg'), quality=93)
        pt = lambda q: ' '.join(f'{x},{y}' for x, y in q)
        t = ''
        for i, d in enumerate(por[n]):
            d = {**d, **{z: round(float(d[z]) / 2) for z in ('x0', 'x1', 'topo', 'base')}, 'g': float(d['g'])}
            base, borda = R.contorno(d, R.CIMA, R.BAIXO)
            certo = R.pela_forma(''.join(''.join(w[1]) for w in P[d['livro']][int(d['ini']):int(d['fim'])]))
            t += (f'<TextLine id="l{i}"><Coords points="{pt(borda)}"/><Baseline points="{pt(base)}"/>'
                  f'<TextEquiv><Unicode>{certo}</Unicode></TextEquiv></TextLine>\n')
        xml, (w, h) = os.path.join(pasta, n + '.xml'), im.size
        with open(xml, 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<PcGts xmlns="http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15">'
                    f'<Page imageFilename="{n}.jpg" imageWidth="{w}" imageHeight="{h}"><TextRegion id="r"><Coords points="0,0 {w},0 {w},{h} 0,{h}"/>\n{t}'
                    '</TextRegion></Page></PcGts>\n')
        # quem parte de jp já viu Jó e Provérbios: só páginas de Salmos dizem se ele aprendeu
        valida = n in de_salmos[4::8] if metade.split('-')[0] in SALMOS else k % VALIDA == 8
        listas['validacao' if valida else 'treino'].append(xml)
    for k, v in listas.items():
        print(k, len(v), 'páginas', flush=True)
        with open(os.path.join(pasta, k + '.lst'), 'w') as f:
            f.write('\n'.join(v) + '\n')


def treinar(metade, pasta, extras):
    import testar as T
    if not os.path.exists(os.path.join(pasta, 'treino.lst')):
        preparar(metade, pasta)
    if extras == ['--so-preparar']:
        return
    pronta = os.path.join(pasta, 'base.safetensors')
    ficha = TREINOS[metade][3]
    if not os.path.exists(pronta) and ficha:                # o leitor de prosa, que já conhece a letra do códice
        with open(os.path.join(AQUI, ficha), encoding='utf-8') as f:
            m = json.load(f)
        T.baixar(m['url'], pronta, 'sha256', m['sha256'])
    if not os.path.exists(pronta):                          # do BiblIA, que nunca viu Alepo
        pronta = T.baixar(T.MODELO[0], os.path.join(pasta, 'BiblIA_01.mlmodel'), 'md5', T.MODELO[1])
    onde = os.environ.get('DISPOSITIVO', 'cpu')
    subprocess.run(['ketos', '-d', onde, '--threads', str(os.cpu_count()), '--workers', '1' if onde == 'cpu' else '2', '-s', '42', 'train', '-f', 'page', '--base-dir', 'R',
                    '-t', os.path.join(pasta, 'treino.lst'), '-e', os.path.join(pasta, 'validacao.lst'), '-o', os.path.join(pasta, 'modelo'),
                    '-i', pronta, '--resize', 'union', *extras], check=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['obter']:
        obter()
    elif a[:1] == ['achar'] and len(a) == 3:
        achar(*a[1:])
    elif a[:1] == ['achar-poeticos'] and len(a) == 3:
        achar_poeticos(*a[1:])
    elif a[:1] == ['ler-poeticos'] and len(a) in (3, 4):
        ler_poeticos(*a[1:])
    elif a[:1] == ['juntar-poeticos'] and len(a) == 2:
        juntar_poeticos(a[1])
    elif a[:1] == ['juntar'] and len(a) == 2:
        juntar(a[1])
    elif a[:1] == ['treinar'] and len(a) >= 3 and a[1] in TREINOS:
        treinar(a[1], a[2], a[3:])
    else:
        raise SystemExit(__doc__)
