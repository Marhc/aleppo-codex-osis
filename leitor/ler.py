#!/usr/bin/env python3
"""Lê as linhas de uma coluna com o leitor treinado em Alepo.

    ler.py COLUNA PASTA SAIDA

A variável de ambiente MODELO aponta outro arquivo .safetensors, só para comparar modelos: essa leitura não se sela.
Normalmente é chamado por "aleppo.py ler COLUNA B kraken-alepo", que também sela a leitura. Não lê a margem.
Instalação: pip install -r leitor/requisitos.txt
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(AQUI), AQUI, os.path.join(os.path.dirname(AQUI), 'leitores')]
import aleppo as A
import executar
import testar as T
import treinar as R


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


def main(nome, pasta, saida):
    import cv2
    import pagina
    col = next(c for c in A.colunas() if c['coluna'] == nome)
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(AQUI, 'modelo.json'), encoding='utf-8') as f:
        m = json.load(f)
    modelo = os.environ.get('MODELO') or T.baixar(m['url'], os.path.join(pasta, m['versao'] + '-' + m['arquivo']), 'sha256', m['sha256'])
    foto = executar.baixar_foto(col, pasta)
    ls = escolher(pagina.segmentar(cv2.imread(foto)), col)
    lidas = R.leitor(modelo)(foto, ls, R.CIMA, R.BAIXO)
    # letras e sinais só; a ordem dos sinais segue a da ferramenta
    texto = ''.join(f"{q['linha']} " + ''.join(A.grupo({'c': c, 's': s}) for c, s in R.grupos(t)) + '\n' for q, t in zip(ls, lidas))
    A.gravar(saida, texto)
    print(texto)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
