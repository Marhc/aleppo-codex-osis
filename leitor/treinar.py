#!/usr/bin/env python3
"""Treina um leitor do Kraken para letras, vogais e acentos do Códice de Alepo.

    treinar.py preparar PASTA             acha as linhas, lê as consoantes com o BiblIA, associa ao texto; grava leitor/treinos/TREINO.csv
    treinar.py trocar-texto ORIGEM        cria TREINO.csv com as mesmas linhas da foto do treino ORIGEM e as palavras do outro texto
    treinar.py treinar PASTA [opções]     treina a partir de PASTA/base.safetensors, se existir, ou do BiblIA; opções extras vão para "ketos train"
    treinar.py medir PASTA MODELO         mede nas páginas de teste e nas linhas do piloto

A variável de ambiente TREINO escolhe a ficha em leitor/treinos/ (padrão: leningrado).
A variável DISPOSITIVO escolhe onde treinar: cpu (padrão) ou cuda:0, para placa NVIDIA. No Colab, use leitor/treinar_gpu.ipynb.
As fotos, o texto e os modelos são baixados para PASTA e não ficam no repositório.
"""
import unicodedata
import re
import collections, csv, json, os, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(AQUI), AQUI]
import aleppo as A
import alinhar as L
import testar as T

LARGURA, TREINO = 1920, os.environ.get('TREINO', 'leningrado')
# nenhuma linha destas páginas entra no treino
FORA = {('reis1', 20), ('jeremias', 1), ('jeremias', 2), ('doze', 1)}             # páginas do piloto (a de Jeremias é a 2 do PDF)
TESTE = {('reis2', 10), ('reis2', 25), ('jeremias', 8), ('doze', 5)}
VALIDACAO = {('reis1', 5), ('reis2', 18), ('jeremias', 12)}
CIMA, BAIXO = .65, .80                                                           # folga para os sinais, em alturas de letra
CAMPOS = 'livro pagina coluna linha x0 x1 topo base g ini fim custo'.split()
PILOTO = {'reis': ('יְמֵ֥י', 'יְמֵ֣י')}                                             # erro conhecido da leitura do piloto (1Rs 11:25)


def livros():
    with open(os.path.join(AQUI, 'livros.csv'), encoding='utf-8') as f:
        return list(csv.DictReader(f))


def paginas(d, pasta):
    """Gera (número, arquivo da imagem) de cada página do PDF."""
    a, b = map(int, d['paginas'].split('-'))
    arq = lambda n: os.path.join(pasta, f"{d['livro']}-{n:02d}.jpg")
    if not all(os.path.exists(arq(n)) for n in range(a, b + 1)):
        import pypdfium2
        pdf = pypdfium2.PdfDocument(T.baixar(d['url'], os.path.join(pasta, d['livro'] + '.pdf'), 'sha1', d['sha1']))
        for n in range(a, b + 1):
            p = pdf[n - 1]
            p.render(scale=LARGURA / p.get_width()).to_pil().convert('RGB').save(arq(n), quality=93)
    return [(n, arq(n)) for n in range(a, b + 1)]


def ficha(nome=None):
    """leitor/treinos/NOME.json: que texto se ensina. NOME vem da variável TREINO."""
    with open(os.path.join(AQUI, 'treinos', (nome or TREINO) + '.json'), encoding='utf-8') as f:
        return json.load(f)


def texto(d, nome=None):
    return L.palavras(d['osis'].split(), ficha(nome)['texto'])


def trocar_texto(origem):
    """Cria a lista de linhas de TREINO a partir da de outro treino: mesmas linhas da foto, palavras do outro texto."""
    ls, out = treino(origem), []
    for d in livros():
        minhas = sorted((x for (l, _), v in ls.items() if l == d['livro'] for x in v), key=lambda x: (x['pagina'], x['coluna'], x['linha']))
        P = texto(d)
        for x, y in zip(minhas, L.alinhar([A.letras(x['texto']) for x in minhas], P)):
            if y and all(w[2] for w in P[y[0]:y[1]]):
                out.append(dict(x, ini=y[0], fim=y[1]))
    with open(os.path.join(AQUI, 'treinos', TREINO + '.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, CAMPOS, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        w.writerows(out)
    print(len(out), 'linhas')


def segmentacao(arquivo, ls, cima, baixo):
    from kraken.containers import BaselineLine, Segmentation
    out = []
    for k, d in enumerate(ls):
        q = contorno(d, cima, baixo)
        out.append(BaselineLine(id=str(k), baseline=q[0], boundary=q[1], base_dir='R'))
    return Segmentation(type='baselines', imagename=arquivo, text_direction='horizontal-rl', script_detection=False, lines=out)


def contorno(d, cima, baixo):
    h, cai = d['base'] - d['topo'], d['g'] * (d['x1'] - d['x0'])
    a, b = d['topo'] - cima * h, d['base'] + baixo * h
    p = lambda x, y: (int(x), max(0, int(y)))
    return ([p(d['x0'], d['topo']), p(d['x1'], d['topo'] + cai)],
            [p(d['x0'], a), p(d['x1'], a + cai), p(d['x1'], b + cai), p(d['x0'], b)])


def leitor(modelo):
    from PIL import Image
    from kraken.configs import RecognitionInferenceConfig
    from kraken.tasks import RecognitionTaskModel
    net = RecognitionTaskModel.load_model(modelo)

    def ler(arquivo, ls, cima, baixo, lugares=None):
        im, out = Image.open(arquivo).convert('RGB'), []
        for r in net.predict(im, segmentacao(arquivo, ls, cima, baixo), RecognitionInferenceConfig()):
            out.append(r.prediction)
            if lugares is not None:                         # meio de cada letra na foto, na ordem da leitura
                lugares.append([round(sum(p[0] for p in q) / len(q)) for c, q in zip(r.prediction, r.cuts) if 'א' <= c <= 'ת'])
        return out
    return ler


def preparar(pasta, ler=None):
    import cv2
    import pagina
    ler = ler or leitor(T.baixar(T.MODELO[0], os.path.join(pasta, 'BiblIA_01.mlmodel'), 'md5', T.MODELO[1]))
    linhas = []
    for d in livros():
        ls, lidas = [], []
        for n, arq in paginas(d, pasta):
            q = [dict(x, livro=d['livro'], pagina=n) for x in pagina.segmentar(cv2.imread(arq))]
            r = [A.letras(x) for x in ler(arq, q, .35, .35)]
            certo = [(x, y) for x, y in zip(q, r) if len(y) >= 4]
            ls += [x for x, _ in certo]
            lidas += [y for _, y in certo]
            print(d['livro'], n, 'linhas', len(q), 'por coluna', [sum(x['coluna'] == c for x in q) for c in (1, 2, 3)], 'exemplo', r[len(r) // 2] if r else '', flush=True)
        P = texto(d)
        q = L.alinhar(lidas, P)
        por = collections.Counter()
        for x, y in zip(ls, q):
            if y:
                por[x['pagina']] += 1
                if all(w[2] for w in P[y[0]:y[1]]):
                    linhas.append(dict(x, ini=y[0], fim=y[1], custo=y[2]))
        print(d['livro'], 'lidas', len(lidas), 'associadas', sum(bool(y) for y in q), 'por página', dict(por), flush=True)
    with open(os.path.join(AQUI, 'treinos', TREINO + '.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator='\n', extrasaction='ignore')
        w.writeheader()
        w.writerows(linhas)
    c = collections.Counter(parte(x) for x in linhas)
    print('linhas aproveitadas', len(linhas), dict(c), 'custo médio', round(sum(x['custo'] for x in linhas) / max(1, len(linhas)), 3))


def parte(d):
    k = d['livro'], int(d['pagina'])
    return 'fora' if k in FORA else 'teste' if k in TESTE else 'validacao' if k in VALIDACAO else 'treino'


def treino(nome=None):
    """{(livro, página): [linhas com texto]}"""
    P = {d['livro']: texto(d, nome) for d in livros()}
    out = collections.defaultdict(list)
    with open(os.path.join(AQUI, 'treinos', (nome or TREINO) + '.csv'), encoding='utf-8') as f:
        for d in csv.DictReader(f):
            d = {k: v if k == 'livro' else float(v) if k in ('g', 'custo') else int(v) for k, v in d.items()}
            d['texto'] = ''.join(''.join(w[1]) for w in P[d['livro']][d['ini']:d['fim']])
            out[d['livro'], d['pagina']].append(d)
    return out


def tem_adonai(t):
    """`אדני` com qamats ou pataḥ no nun: em Alepo pode faltar o ḥolam que o texto de treino traz."""
    return bool(re.search('א[^א-ת]*ד[^א-ת]*נ[^א-ת]*[\u05b7\u05b8][^א-ת]*י', t))


def pela_forma(t):
    """Um só código para os sinais de mesma forma, como na comparação do método."""
    return unicodedata.normalize('NFD', ''.join(A.FORMA.get(c, c) for c in t))


def treinar(pasta, extras, base='BiblIA_01.mlmodel'):
    from PIL import Image
    pronta = os.path.join(pasta, 'base.safetensors')
    if '--resume' in extras:
        pass                                                                     # o checkpoint já traz o modelo
    elif os.path.exists(pronta):
        extras = ['-i', pronta, '--resize', 'union'] + extras
    elif base:
        extras = ['-i', T.baixar(T.MODELO[0], os.path.join(pasta, base), 'md5', T.MODELO[1]), '--resize', 'union'] + extras
    for d in livros():
        paginas(d, pasta)
    listas, sem_adonai = {'treino': [], 'validacao': []}, ficha()['sem_adonai']
    for (livro, n), ls in sorted(treino().items()):
        p = parte({'livro': livro, 'pagina': n})
        if p not in listas:
            continue
        arq = f'{livro}-{n:02d}'
        w, h = Image.open(os.path.join(pasta, arq + '.jpg')).size
        pt = lambda q: ' '.join(f'{x},{y}' for x, y in q)
        x = ''
        for k, d in enumerate(d for d in ls if not (sem_adonai and tem_adonai(d['texto']))):
            b, c = contorno(d, CIMA, BAIXO)
            x += (f'<TextLine id="l{k}"><Coords points="{pt(c)}"/><Baseline points="{pt(b)}"/>'
                  f'<TextEquiv><Unicode>{pela_forma(d["texto"])}</Unicode></TextEquiv></TextLine>\n')
        with open(os.path.join(pasta, arq + '.xml'), 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<PcGts xmlns="http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15">'
                    f'<Page imageFilename="{arq}.jpg" imageWidth="{w}" imageHeight="{h}"><TextRegion id="r"><Coords points="0,0 {w},0 {w},{h} 0,{h}"/>\n{x}'
                    '</TextRegion></Page></PcGts>\n')
        listas[p].append(os.path.join(pasta, arq + '.xml'))
    for k, v in listas.items():
        with open(os.path.join(pasta, k + '.lst'), 'w') as f:
            f.write('\n'.join(v) + '\n')
    onde = os.environ.get('DISPOSITIVO', 'cpu')
    subprocess.run(['ketos', '-d', onde, '--threads', str(os.cpu_count()), '--workers', '1' if onde == 'cpu' else '2', '-s', '42', 'train', '-f', 'page', '--base-dir', 'R',
                    '-t', os.path.join(pasta, 'treino.lst'), '-e', os.path.join(pasta, 'validacao.lst'), '-o', os.path.join(pasta, 'modelo')] + extras, check=True)


def grupos(t):
    out = []
    for c in t:
        if 'א' <= c <= 'ת':
            out.append((c, set()))
        elif out and (c in A.VOGAIS or c in A.ACENTOS) and c not in A.FINAIS:
            out[-1][1].add(A.FORMA.get(c, c))
    return out


def comparar(lido, certo, soma):
    a, b = grupos(lido), grupos(certo)
    tr = lambda g: ''.join(c for c, _ in g).translate(T.FINAIS)
    x, y = tr(a), tr(b)
    soma['letras'][0] += len(y)
    soma['letras'][1] += sum(T.erros(x, y))
    par = A.pares(A.alinhar(x, y))
    achou = {j: i for i, j in par.items()}
    for j, (_, s) in enumerate(b):
        r = a[achou[j]][1] if j in achou else set()
        for nome, Q in (('vogais', A.VOGAIS), ('acentos', A.ACENTOS)):
            u, v = {k for k in s if k in Q}, {k for k in r if k in Q}
            soma[nome][0] += len(u)
            soma[nome][1] += max(len(u - v), len(v - u))
    soma['linhas'][0] += 1
    soma['linhas'][1] += [(c, frozenset(s)) for c, s in a] != [(c, frozenset(s)) for c, s in b]


def como_no_treino(foto, ls):
    """Troca o recorte manual das linhas do piloto pelo do programa que acha as linhas; a escala tem de ser a do treino."""
    import cv2
    import pagina
    achadas, out = pagina.segmentar(cv2.imread(foto)), []
    for d in ls:
        xm, ym = (d['x0'] + d['x1']) / 2, (d['topo'] + d['base']) / 2
        y = lambda q: (q['topo'] + q['base']) / 2 + q['g'] * (xm - q['x0'])
        q = min((q for q in achadas if q['x0'] < xm < q['x1']), key=lambda q: abs(y(q) - ym))
        print(d['trecho'], d['linha'], 'distância', round(abs(y(q) - ym)), 'altura', q['base'] - q['topo'])
        out.append(dict(q, trecho=d['trecho'], linha=d['linha']))
    if len({(q['coluna'], q['topo']) for q in out}) != len(ls):
        raise SystemExit('duas linhas do piloto caíram na mesma linha achada')
    return out


def medir(pasta, modelo, ler=None):
    ler = ler or leitor(modelo)
    res, det = {}, []
    novo = lambda: collections.defaultdict(lambda: [0, 0])
    for d in livros():
        paginas(d, pasta)
    for ref, (livro, n), ls in [(r, k, v) for r in dict.fromkeys(['near-aleppo', TREINO]) for k, v in sorted(treino(r).items())]:
        if parte({'livro': livro, 'pagina': n}) != 'teste':
            continue
        s = res.setdefault(f'páginas de teste, contra o texto {ref}', novo())
        for d, r in zip(ls, ler(os.path.join(pasta, f'{livro}-{n:02d}.jpg'), ls, CIMA, BAIXO)):
            comparar(r, d['texto'], s)
            det.append((f"{ref} {livro} {n}/{d['coluna']}/{d['linha']}", d['texto'], r))
    por = collections.defaultdict(list)
    for d in T.linhas():
        por[d['trecho']].append(d)
    with open(os.path.join(AQUI, 'imagens.csv'), encoding='utf-8') as f:
        fotos = {d['trecho']: T.baixar(d['url'], os.path.join(pasta, d['trecho'] + '-piloto.jpg'), 'sha1', d['sha1']) for d in csv.DictReader(f)}
    for trecho, ls in por.items():
        ls = como_no_treino(fotos[trecho], ls)
        with open(A.P('piloto', trecho + '.txt'), encoding='utf-8') as f:
            cert = dict(x.split(' ', 1) for x in f.read().splitlines())
        s = res.setdefault('linhas do piloto', novo())
        for d, r in zip(ls, ler(fotos[trecho], ls, CIMA, BAIXO)):
            certo = cert[d['linha']]
            if trecho in PILOTO:
                certo = certo.replace(*PILOTO[trecho])
            comparar(r, certo, s)
            det.append((f"{trecho} {d['linha']}", certo, r))
    out = [f'# Leitor treinado: `{os.path.basename(modelo)}`', '', '| Conjunto | Camada | Total | Erros | Taxa |', '|---|---|---|---|---|']
    for nome, s in res.items():
        for camada in ('letras', 'vogais', 'acentos', 'linhas'):
            n, e = s[camada]
            out.append(f'| {nome} | {camada if camada != "linhas" else "linhas com algum erro"} | {n} | {e} | {e / max(1, n):.1%} |')
    out += ['', '| Linha | Certo | Lido |', '|---|---|---|'] + [f'| {a} | {b} | {c} |' for a, b, c in det]
    t = '\n'.join(out) + '\n'
    with open(os.path.join(pasta, 'medida.md'), 'w', encoding='utf-8') as f:
        f.write(t)
    print(t)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ('preparar', 'treinar', 'medir', 'trocar-texto'):
        raise SystemExit(__doc__)
    if a[0] == 'trocar-texto':
        sys.exit(trocar_texto(a[1]))
    os.makedirs(a[1], exist_ok=True)
    if a[0] == 'preparar':
        preparar(a[1])
    elif a[0] == 'treinar':
        treinar(a[1], a[2:])
    else:
        medir(a[1], a[2])
