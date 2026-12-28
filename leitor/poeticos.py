#!/usr/bin/env python3
"""Registra em colunas.csv as páginas dos livros poéticos: duas colunas largas, em que cada linha tem duas metades com um vão entre elas.

    poeticos.py PÁGINA [PÁGINA ...]     número da página no PDF do Commons
    poeticos.py --separar PÁGINA PASTA  copia o que é da página; --juntar PASTA o põe no projeto
    poeticos.py --apagar PÁGINA ...     tira páginas do projeto, para relê-las
    poeticos.py --prosa COLUNA          lê a coluna também com os leitores de prosa, para o ḥatef e o ḥolam do Nome
    poeticos.py --leitores COLUNA       que leitores A e B usar: os que não treinaram com o texto da coluna

Cada metade de linha conta como uma linha, na ordem do texto, e o lugar dela na foto fica em lugares.csv. A coluna se divide onde começa
outro livro, onde há linhas em branco e onde muda o leitor (Salmos 1 a 72 e 73 a 150). O controle só diz que versículos estão ali.
"""
import collections, csv, json, os, re, sys
from difflib import SequenceMatcher

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(AQUI), AQUI, os.path.join(os.path.dirname(AQUI), 'leitores')]
import aleppo as A
import codice, registrar as G

ARRANJO = 'salmos'
NOTA = 'Página de duas colunas, em que cada linha tem duas metades: cada pedaço conta como uma linha. Região e versículos achados por programa.'


def metade(vs):
    """Que par de leitores não treinou com o versículo."""
    livro, cap = vs.split('.')[:2]
    return 'ps' if livro != 'Ps' else 's1' if int(cap) <= 72 else 's2'


def leitores(coluna):
    col = next(c for c in A.colunas() if c['coluna'] == coluna)
    m = {metade(col['inicio']), metade(col['fim'])}
    if len(m) != 1:
        raise SystemExit(f'{coluna}: passa de uma metade para a outra')
    return [f'kraken-{min(m)}-{x}' for x in 'ab']


def prosa(coluna):
    """Lê a coluna também com os dois leitores de prosa: aleppo.py só os ouve no ḥatef e no ḥolam do Nome (veja prosa())."""
    import executar, ler, testar as T, treinar as R
    col, pasta, out = next(c for c in A.colunas() if c['coluna'] == coluna), A.P('trabalho'), {}
    os.makedirs(pasta, exist_ok=True)
    foto = executar.baixar_foto(col, pasta)
    ls = ler.linhas(foto, col)
    for ficha in ('modelo-codice-1.json', 'modelo-codice-2.json'):
        with open(os.path.join(AQUI, ficha), encoding='utf-8') as f:
            m = json.load(f)
        lidas = R.leitor(T.baixar(m['url'], os.path.join(pasta, m['versao'] + '-' + m['arquivo']), 'sha256', m['sha256']))(foto, ls, R.CIMA, R.BAIXO)
        out[m['versao']] = {q['linha']: ''.join(A.grupo({'c': c, 's': s}) for c, s in R.grupos(t)) for q, t in zip(ls, lidas)}
    A.gravar(A.P('leituras', coluna, 'prosa.json'), json.dumps({'imagem_hash': col['imagem_hash'], 'leituras': out}, ensure_ascii=False, indent=1) + '\n')


def separar(n, pasta):
    """Copia para a pasta tudo o que é da página: assim várias páginas se leem ao mesmo tempo, e cada uma se junta ao que as outras já puseram."""
    import shutil
    nomes = [c['coluna'] for c in A.colunas() if c['coluna'].startswith(f'p{n}-') and c['arranjo'] == ARRANJO]
    os.makedirs(pasta, exist_ok=True)
    tab = {'colunas.csv': [c for c in A.colunas() if c['coluna'] in nomes], 'lugares.csv': [q for q in A.ler_csv(os.path.join(AQUI, 'lugares.csv')) if q['coluna'] in nomes],
           'paginas.csv': [x for x in A.ler_csv(G.FEITAS) if x['pagina'] == n]}
    with open(os.path.join(pasta, 'tabelas.json'), 'w', encoding='utf-8') as f:
        json.dump(tab, f, ensure_ascii=False)
    for c in nomes:
        shutil.copytree(A.P('leituras', c), os.path.join(pasta, 'leituras', c), dirs_exist_ok=True)
        shutil.copy(A.P('pesos', c + '.json'), pasta)


def borda(ini, fim, pi, pf, versos):
    """O trecho começa ou acaba um salmo, ou uma estrofe do 119? Só ali o códice deixa uma linha sozinha entre espaços em branco."""
    (_, c1, v1), (livro, c2, v2) = ini.split('.'), fim.split('.')
    ultimo = f'{livro}.{c2}.{int(v2) + 1}' not in {v for _, v in versos}
    return not pi and (v1 == '1' or c1 != c2 or c1 == '119' and int(v1) % 8 == 1) or not pf and (ultimo or c2 == '119' and int(v2) % 8 == 0)


def apagar(paginas):
    """Tira do projeto as páginas, para relê-las."""
    import shutil
    nomes = {c['coluna'] for c in A.colunas() if c['arranjo'] == ARRANJO and c['coluna'][1:].split('-')[0] in paginas}
    if any(os.path.exists(A.P('decisoes', c)) for c in nomes):
        raise SystemExit('há decisões de revisor nessas páginas')
    cols, lug = A.colunas(), os.path.join(AQUI, 'lugares.csv')
    G.escrever(A.P('colunas.csv'), list(cols[0]), [c for c in cols if c['coluna'] not in nomes])
    G.escrever(lug, ['coluna', 'linha', 'x0', 'x1', 'topo', 'base', 'g'], [q for q in A.ler_csv(lug) if q['coluna'] not in nomes])
    feitas = [dict(x, colunas=' '.join(c for c in x['colunas'].split() if c not in nomes), avisos='' if x['pagina'] in paginas else x['avisos']) for x in A.ler_csv(G.FEITAS)]
    G.escrever(G.FEITAS, ['pagina', 'colunas', 'avisos'], [x for x in feitas if x['colunas'] or x['pagina'] not in paginas])
    for c in nomes:
        shutil.rmtree(A.P('leituras', c), ignore_errors=True)
        if os.path.exists(A.P('pesos', c + '.json')):
            os.unlink(A.P('pesos', c + '.json'))


def juntar(pasta):
    import glob, shutil
    with open(os.path.join(pasta, 'tabelas.json'), encoding='utf-8') as f:
        tab = json.load(f)
    nomes, cols = {c['coluna'] for c in tab['colunas.csv']}, A.colunas()
    ha = {c['coluna'] for c in cols}
    G.escrever(A.P('colunas.csv'), list(cols[0]), cols + [c for c in tab['colunas.csv'] if c['coluna'] not in ha])
    lug = os.path.join(AQUI, 'lugares.csv')
    G.escrever(lug, ['coluna', 'linha', 'x0', 'x1', 'topo', 'base', 'g'], [q for q in A.ler_csv(lug) if q['coluna'] not in nomes] + tab['lugares.csv'])
    novas = {x['pagina']: x for x in tab['paginas.csv']}
    velhas = [novas.pop(x['pagina'], x) for x in A.ler_csv(G.FEITAS)]
    G.escrever(G.FEITAS, ['pagina', 'colunas', 'avisos'], velhas + list(novas.values()))
    shutil.copytree(os.path.join(pasta, 'leituras'), A.P('leituras'), dirs_exist_ok=True)
    for p in glob.glob(os.path.join(pasta, 'p*.json')):
        shutil.copy(p, A.P('pesos'))


def pontas(lidas, onde, texto):
    """Recupera as linhas gastas do começo e do fim da coluna: ficam se metade das letras bate, em ordem, com o texto que devia vir ali. A Massorá não bate."""
    onde, bons = list(onde), [i for i, o in enumerate(onde) if o]
    if not bons:
        return onde
    for passo, i, p in ((1, bons[-1] + 1, onde[bons[-1]][1]), (-1, bons[0] - 1, onde[bons[0]][0])):
        while 0 <= i < len(lidas):
            t, folga = lidas[i], len(lidas[i]) // 2 + 6
            x = max(0, p if passo > 0 else p - len(t) - folga)
            janela = texto[x:p + len(t) + folga] if passo > 0 else texto[x:p]
            b = [m for m in SequenceMatcher(None, t, janela, autojunk=False).get_matching_blocks() if m.size]
            if len(t) < 3 or sum(m.size for m in b) < .5 * len(t):
                break
            q = (x + b[0].b, x + b[-1].b + b[-1].size)
            onde[i], p = q, q[1] if passo > 0 else q[0]
            i += passo
    return onde


def main(paginas):
    import cv2
    import pagina as P, testar as T, treinar as R
    pasta = A.P('trabalho')
    os.makedirs(pasta, exist_ok=True)

    def modelo(ficha):
        with open(os.path.join(AQUI, ficha), encoding='utf-8') as f:
            m = json.load(f)
        return T.baixar(m['url'], os.path.join(pasta, m['versao'] + '-' + m['arquivo']), 'sha256', m['sha256'])
    ajuste = modelo('modelo-jp-a.json')                     # só acha a altura e a inclinação de cada metade: comparacao/poeticos.md
    leitor = R.leitor(ajuste)
    texto, versos = G.biblia()
    indice = collections.defaultdict(list)
    for i in range(len(texto) - G.K + 1):
        indice[texto[i:i + G.K]].append(i)
    cols, prontos = A.colunas(), {x['livro'] for x in A.livros()}
    campos, lugares, lug = list(cols[0]), A.ler_csv(os.path.join(AQUI, 'lugares.csv')), os.path.join(AQUI, 'lugares.csv')
    lugares = [dict(q) for q in lugares]
    for n in map(str, paginas):
        if any(c['coluna'].startswith(f'p{n}-') and c['arranjo'] == ARRANJO for c in cols):
            raise SystemExit(f'a página {n} já está registrada')
        foto = codice.pagina_do_pdf(codice.conferido(), int(n), 3840, os.path.join(pasta, f'foto-pdf-{n}.jpg'))
        im = cv2.imread(foto)
        alt, larg = im.shape[:2]
        achadas = [dict({k: v.item() if hasattr(v, 'item') else v for k, v in q.items()}, pagina=n) for q in P.segmentar(im, True, nome=n, duas=True)]
        ls = codice.ajustar(achadas, {n: foto}, ajuste)     # com as linhas da Massorá: só se sabe que não são texto depois de lê-las
        novas, avisos = [], []
        for c in (1, 2):
            qs = [q for q in ls if q['coluna'] == c]
            lidas = [''.join(x for x in t if 'א' <= x <= 'ת') for t in leitor(foto, qs, R.CIMA, R.BAIXO)] if qs else []
            qs, lidas = [q for q, t in zip(qs, lidas) if t], [t for t in lidas if t]
            quem = lambda o: G.versiculos(o[0], o[1], versos, len(texto))[0]
            onde = [o if o and quem(o).split('.')[0] in G.POETICOS and quem(o).split('.')[0] not in prontos else None for o in pontas(lidas, G.localizar(lidas, texto, indice), texto)]
            print(n, c, 'pedaços', len(qs), 'fora do texto', [t for t, o in zip(lidas, onde) if not o], flush=True)
            ys = sorted({round(codice.meio(q)) for q in qs})
            passo = sorted(b - a for a, b in zip(ys, ys[1:]) if b - a > 60)
            passo = passo[len(passo) // 2] if passo else 125
            grupos, lido = [], {}
            for q, o, t in zip(qs, onde, lidas):
                if not o:
                    continue
                chave = quem(o).split('.')[0], metade(quem(o))
                if not grupos or grupos[-1][0] != chave or codice.meio(q) - codice.meio(grupos[-1][1][-1][0]) > 1.7 * passo:
                    grupos.append((chave, []))
                grupos[-1][1].append((q, o))
                lido[id(q)] = t
            velhas = [x for x in cols if x['coluna'].startswith(f'p{n}-{c}')]
            k = max([int(x['linha_fim']) for x in velhas] or [0]) + 1
            letra = max([ord(x['coluna'][-1]) for x in velhas] or [96]) + 1
            for chave, tr in grupos:
                a, b = tr[0][1][0], tr[-1][1][1]
                while b > tr[-1][1][0] + 1 and (quem((b - 1, b)).split('.')[0], metade(quem((b - 1, b)))) != chave:
                    b -= 1
                ini, fim, pi, pf = G.versiculos(a, b, versos, len(texto))
                tudo = ''.join(lido[id(q)] for q, _ in tr)      # uma linha só, entre dois espaços em branco, também é texto; o resto de Massorá não bate
                certas = sum(m.size for m in SequenceMatcher(None, tudo, texto[a:b], autojunk=False).get_matching_blocks())
                if certas < .5 * len(tudo) or len(tudo) < 6 or len(tr) < 3 and not borda(ini, fim, pi, pf, versos) or (ini.split('.')[0], metade(ini)) != (fim.split('.')[0], metade(fim)):
                    avisos.append(f'p{n}-{c}: {len(tr)} pedaço(s) de {ini}-{fim} fora do registro')
                    continue
                x0, x1 = min(q['x0'] for q, _ in tr), max(q['x1'] for q, _ in tr)
                y0, y1 = min(q['topo'] for q, _ in tr) - 32, max(q['base'] for q, _ in tr) + 32
                m0 = 0 if c == 2 else max(0, x0 - 30)       # a página de revisão recua mais 160: na coluna da direita, alcança o vão entre as duas
                nome = f'p{n}-{c}{chr(letra)}'
                col = dict.fromkeys(campos, '')
                col.update(coluna=nome, imagem_url=G.FOTO.format(n), imagem_hash=f'pdf:{codice.conferido()}:{n}', largura=larg, altura=alt, x=x0, l=x1 - x0, y=max(0, y0), a=y1 - max(0, y0),
                           margem_x=m0, margem_l=min(larg, x1 + 260) - m0, linha_ini=k, linha_fim=k + len(tr) - 1, inicio=ini, fim=fim, parcial_inicio=pi, parcial_fim=pf, arranjo=ARRANJO, nota=NOTA)
                lugares += [dict(coluna=nome, linha=k + i, **{z: q[z] for z in ('x0', 'x1', 'topo', 'base')}, g=round(float(q['g']), 4)) for i, (q, _) in enumerate(tr)]
                novas.append(col)
                k, letra = k + len(tr), letra + 1
                print(nome, ini, fim, pi or 0, pf or 0, 'pedaços', len(tr), flush=True)
        cols += novas
        with open(A.P('colunas.csv'), 'a', encoding='utf-8', newline='') as f:
            csv.DictWriter(f, campos, lineterminator='\n').writerows(novas)
        G.escrever(lug, ['coluna', 'linha', 'x0', 'x1', 'topo', 'base', 'g'], lugares)
        feitas = A.ler_csv(G.FEITAS)
        x = next((x for x in feitas if x['pagina'] == n), None)
        if not x:
            x = {'pagina': n, 'colunas': '', 'avisos': ''}
            feitas.append(x)
        x['colunas'] = ' '.join(x['colunas'].split() + [c['coluna'] for c in novas])
        x['avisos'] = '; '.join([y for y in x['avisos'].split('; ') if y and 'livro poético' not in y] + avisos)
        G.escrever(G.FEITAS, ['pagina', 'colunas', 'avisos'], feitas)
        print(f'página {n}: {len(novas)} parte(s); avisos: {avisos or "nenhum"}', flush=True)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    apagar(sys.argv[2:]) if sys.argv[1] == '--apagar' else separar(*sys.argv[2:4]) if sys.argv[1] == '--separar' else juntar(sys.argv[2]) if sys.argv[1] == '--juntar' else prosa(sys.argv[2]) if sys.argv[1] == '--prosa' else print(*leitores(sys.argv[2])) if sys.argv[1] == '--leitores' else main(sys.argv[1:])
