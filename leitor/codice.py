#!/usr/bin/env python3
"""Treino do leitor com o códice inteiro, sem ninguém medir nem acompanhar.

    codice.py achar PÁGINA-PÁGINA SAIDA.csv     lê as páginas e associa cada linha ao texto near-Aleppo
    codice.py juntar PASTA                      reúne as saídas em leitor/treinos/codice.csv
    codice.py treinar METADE PASTA [opções do ketos]

O códice é dividido por livros em duas metades. O modelo que treina numa metade só serve para ler a outra: assim nenhum leitor lê
uma página cujo texto já viu. Livros paralelos (Samuel, Reis e Crônicas) ficam na mesma metade. Sofonias, Ageu, Zacarias e
Malaquias não entram em nenhuma: servem para medir. Só páginas de prosa, de três colunas.
"""
import collections, csv, glob, hashlib, json, os, subprocess, sys, urllib.error, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path[:0] = [RAIZ, AQUI, os.path.join(RAIZ, 'leitores')]
import aleppo as A
import alinhar as L

TEXTO, LISTA = 'near-aleppo', os.path.join(AQUI, 'treinos', 'codice.csv')
METADES = {'1': '1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr'.split(), '2': 'Deut Josh Judg Isa Jer Ezek Hos Joel Amos Obad Jonah Mic Nah Hab'.split()}
CAMPOS = 'pagina sha1 livro coluna linha x0 x1 topo base g ini fim custo'.split()
VALIDA = 17                                                 # uma página em cada 17 só acompanha o treino
LARGURA = 1920


def baixar(n, destino):
    """Foto da página n do PDF; devolve o SHA-1, ou None se não existe."""
    import time
    import executar, registrar
    if not os.path.exists(destino):
        req = urllib.request.Request(registrar.FOTO.format(n), headers={'User-Agent': executar.AGENTE})
        for vez in range(20):                               # o Wikimedia limita os pedidos: espera o que ele mandar
            time.sleep(2)
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    dados = r.read()
                break
            except urllib.error.HTTPError as e:
                if e.code in (400, 404):
                    return None
                if vez == 19:
                    raise
                pede = e.headers.get('Retry-After') or ''
                espera = max(int(pede) if pede.isdigit() else 0, min(30 * 2 ** vez, 300))
                print(f'página {n}: erro {e.code}, espera {espera} s', flush=True)
            except OSError:
                if vez == 19:
                    raise
                espera = 60
            time.sleep(espera)
        with open(destino, 'wb') as f:
            f.write(dados)
    with open(destino, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


def achar(faixa, saida):
    import cv2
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
    for n in range(a, b + 1):
        foto = os.path.join('trabalho', f'{n}.jpg')
        h = baixar(n, foto)
        if not h:
            print(n, 'não existe')
            continue
        try:
            achadas = pagina.segmentar(cv2.imread(foto), True)
        except Exception as e:                              # página sem três colunas de texto
            print(n, 'sem colunas:', e)
            continue
        por = collections.Counter()
        for c in (1, 2, 3):
            ls = [q for q in achadas if q['coluna'] == c]
            lidas = [''.join(x for x in t if 'א' <= x <= 'ת') for t in ler(foto, ls, R.CIMA, R.BAIXO)] if ls else []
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
                        out.append(dict(q, pagina=n, sha1=h, livro=livro, ini=y[0], fim=y[1], custo=y[2]))
                        por[livro] += 1
        os.remove(foto)
        print(n, dict(por), flush=True)
    with open(saida, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator='\n', extrasaction='ignore')
        w.writeheader()
        w.writerows(out)


def juntar(pasta):
    ls = [x for arq in glob.glob(os.path.join(pasta, '**', '*.csv'), recursive=True) for x in A.ler_csv(arq)]
    ls.sort(key=lambda x: (int(x['pagina']), int(x['coluna']), int(x['linha'])))
    with open(LISTA, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator='\n')
        w.writeheader()
        w.writerows(ls)
    for k, v in METADES.items():
        q = [x for x in ls if x['livro'] in v]
        print(f'metade {k}: {len({x["pagina"] for x in q})} páginas, {len(q)} linhas')


def preparar(metade, pasta):
    from PIL import Image
    import treinar as R
    os.makedirs(pasta, exist_ok=True)
    por, P = collections.defaultdict(list), {l: L.palavras([l], TEXTO) for l in METADES[metade]}
    outra = set()
    for x in A.ler_csv(LISTA):
        if x['livro'] in P:
            por[x['pagina']].append(x)
        else:
            outra.add(x['pagina'])
    listas = {'treino': [], 'validacao': []}
    for k, n in enumerate(sorted(por, key=int)):
        if n in outra:                                      # página dividida entre as metades: fora das duas
            continue
        foto = os.path.join(pasta, n + '.jpg')
        if baixar(n, foto) != por[n][0]['sha1']:
            raise SystemExit(f'página {n}: a foto mudou')
        im = Image.open(foto).convert('RGB')
        r = LARGURA / im.width
        im = im.resize((LARGURA, round(im.height * r)), Image.LANCZOS)
        im.save(foto, quality=93)
        pt = lambda q: ' '.join(f'{x},{y}' for x, y in q)
        t = ''
        for i, d in enumerate(por[n]):
            d = {**d, **{z: round(float(d[z]) * r) for z in ('x0', 'x1', 'topo', 'base')}, 'g': float(d['g'])}
            base, borda = R.contorno(d, R.CIMA, R.BAIXO)
            certo = R.pela_forma(''.join(''.join(w[1]) for w in P[d['livro']][int(d['ini']):int(d['fim'])]))
            t += (f'<TextLine id="l{i}"><Coords points="{pt(borda)}"/><Baseline points="{pt(base)}"/>'
                  f'<TextEquiv><Unicode>{certo}</Unicode></TextEquiv></TextLine>\n')
        xml, (w, h) = os.path.join(pasta, n + '.xml'), im.size
        with open(xml, 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<PcGts xmlns="http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15">'
                    f'<Page imageFilename="{n}.jpg" imageWidth="{w}" imageHeight="{h}"><TextRegion id="r"><Coords points="0,0 {w},0 {w},{h} 0,{h}"/>\n{t}'
                    '</TextRegion></Page></PcGts>\n')
        listas['validacao' if k % VALIDA == 8 else 'treino'].append(xml)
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
    if not os.path.exists(pronta):                          # do BiblIA, que nunca viu Alepo
        pronta = T.baixar(T.MODELO[0], os.path.join(pasta, 'BiblIA_01.mlmodel'), 'md5', T.MODELO[1])
    onde = os.environ.get('DISPOSITIVO', 'cpu')
    subprocess.run(['ketos', '-d', onde, '--threads', str(os.cpu_count()), '--workers', '1' if onde == 'cpu' else '2', '-s', '42', 'train', '-f', 'page', '--base-dir', 'R',
                    '-t', os.path.join(pasta, 'treino.lst'), '-e', os.path.join(pasta, 'validacao.lst'), '-o', os.path.join(pasta, 'modelo'),
                    '-i', pronta, '--resize', 'union', *extras], check=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['achar'] and len(a) == 3:
        achar(*a[1:])
    elif a[:1] == ['juntar'] and len(a) == 2:
        juntar(a[1])
    elif a[:1] == ['treinar'] and len(a) >= 3 and a[1] in METADES:
        treinar(a[1], a[2], a[3:])
    else:
        raise SystemExit(__doc__)
