#!/usr/bin/env python3
"""Faz a segunda leitura (B) de uma coluna com o leitor treinado em Alepo.

    ler.py COLUNA [PASTA]

Baixa o modelo e a foto para PASTA (padrão: trabalho), lê as linhas registradas em colunas.csv, grava e sela
leituras/COLUNA/B.txt. Não lê a margem: B-margem.txt precisa de outro leitor.
Instalação: pip install -r leitor/requisitos.txt
"""
import datetime, json, os, re, sys, urllib.parse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(AQUI), AQUI]
import aleppo as A
import testar as T
import treinar as R


def endereco(url):
    m = re.search(r'/wiki/File:(.+)$', url)
    return 'https://commons.wikimedia.org/wiki/Special:Redirect/file/' + urllib.parse.quote(urllib.parse.unquote(m[1])) if m else url


def escolher(achadas, col):
    """As linhas achadas na página que correspondem à região registrada em colunas.csv."""
    x, y, l, a, p, u = (int(col[k]) for k in ('x', 'y', 'l', 'a', 'linha_ini', 'linha_fim'))
    xm, passo, out = x + l / 2, a / (u - p + 1), []
    for n in range(p, u + 1):
        ym = y + (n - p + .5) * passo
        c = lambda q: (q['topo'] + q['base']) / 2 + q['g'] * (xm - q['x0'])
        perto = sorted((abs(c(q) - ym), i) for i, q in enumerate(achadas) if q['x0'] < xm < q['x1'])
        if not perto or perto[0][0] > passo * .45:
            raise SystemExit(f"{col['coluna']}: não achei a linha {n} perto de y={ym:.0f}; confira a região em colunas.csv")
        out.append(dict(achadas[perto[0][1]], linha=str(n)))
    if len({q['topo'] for q in out}) != len(out):
        raise SystemExit(f"{col['coluna']}: duas linhas registradas caíram na mesma linha da foto; confira a região em colunas.csv")
    return out


def main(nome, pasta='trabalho'):
    import cv2
    import pagina
    col = next((c for c in A.colunas() if c['coluna'] == nome), None)
    if not col:
        raise SystemExit('registre a coluna em colunas.csv primeiro')
    if os.path.exists(A.P('leituras', nome, 'B.json')):
        raise SystemExit('a leitura B já está selada; não se altera')
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(AQUI, 'modelo.json'), encoding='utf-8') as f:
        m = json.load(f)
    modelo = T.baixar(m['url'], os.path.join(pasta, m['arquivo']), 'sha256', m['sha256'])
    alg, h = col['imagem_hash'].split(':')
    foto = T.baixar(endereco(col['imagem_url']), os.path.join(pasta, nome + '.jpg'), alg, h)
    ls = escolher(pagina.segmentar(cv2.imread(foto)), col)
    lidas = R.leitor(modelo)(foto, ls, R.CIMA, R.BAIXO)
    # letras e sinais só; a ordem dos sinais segue a da ferramenta
    texto = ''.join(f"{q['linha']} " + ''.join(A.grupo({'c': c, 's': s}) for c, s in R.grupos(t)) + '\n' for q, t in zip(ls, lidas))
    arq = A.P('leituras', nome, 'B.txt')
    A.gravar(arq, texto)
    with open(arq, 'rb') as f:
        meta = {'leitor': 'kraken-alepo', 'versao': m['versao'], 'data': datetime.date.today().isoformat(),
                'instrucao': 'leitor/modelo.json sha256:' + m['sha256'], 'imagem_hash': col['imagem_hash'],
                'sha256_leitura': A.sha256(f.read()), 'escrita_continua': True}
    A.gravar(A.P('leituras', nome, 'B.json'), json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
    print(texto + 'selada')


if __name__ == '__main__':
    if not 2 <= len(sys.argv) <= 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
