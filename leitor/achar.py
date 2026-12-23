#!/usr/bin/env python3
"""Mede fotos para registrar colunas: tamanho, hash e a região de cada coluna de texto, com o número de linhas achadas.

    achar.py ENDEREÇO [ENDEREÇO ...]

Os números são ponto de partida para colunas.csv: confira na foto a primeira e a última linha. Requer numpy e opencv.
"""
import os, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(AQUI), AQUI, os.path.join(os.path.dirname(AQUI), 'leitores')]
import hashlib, urllib.request
import cv2
import executar
import pagina


def main(enderecos):
    for url in enderecos:
        with tempfile.TemporaryDirectory() as t:
            arq = os.path.join(t, 'foto.jpg')
            req = urllib.request.Request(executar.endereco(url), headers={'User-Agent': executar.AGENTE})
            with urllib.request.urlopen(req, timeout=300) as r, open(arq, 'wb') as f:
                f.write(r.read())
            with open(arq, 'rb') as f:
                h = hashlib.sha1(f.read()).hexdigest()
            im = cv2.imread(arq)
        print(url, f'\n  sha1:{h}  largura {im.shape[1]}  altura {im.shape[0]}')
        ls = pagina.segmentar(im)
        for c in (1, 2, 3):
            q = [x for x in ls if x['coluna'] == c]
            if not q:
                continue
            passo = (q[-1]['topo'] - q[0]['topo']) / max(1, len(q) - 1)
            folga = (passo - (q[0]['base'] - q[0]['topo'])) / 2
            print(f"  coluna {c} (da direita): x={q[0]['x0']} l={q[0]['x1'] - q[0]['x0']} y={round(q[0]['topo'] - folga)} a={round(q[-1]['base'] - q[0]['topo'] + 2 * folga)}"
                  f" linhas={len(q)} inclinação={q[0]['g']} topos={[x['topo'] for x in q]}")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
