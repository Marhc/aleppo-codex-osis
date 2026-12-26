#!/usr/bin/env python3
"""Decide se uma coluna de tinta apagada se lê melhor com o contraste da foto realçado.

    realcar.py COLUNA ...

Lê cada coluna com os leitores A e B, na foto como ela é e com o contraste realçado (CLAHE na luminosidade), e conta as letras que não
batem, na ordem, com o texto do lugar. Se com o realce são ao menos um quinto a menos, põe a coluna em realce.csv: dali em diante
ler.py e pesar.py leem a foto realçada. O controle só escolhe entre as duas fotos; o que se lê sai da foto. Os recortes que pessoas e
examinadores veem são sempre os da foto original.
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(AQUI), AQUI, os.path.join(os.path.dirname(AQUI), 'leitores')]
import aleppo as A

LISTA = os.path.join(AQUI, 'realce.csv')


def realcar(im):
    import cv2
    x = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)
    x[..., 0] = cv2.createCLAHE(2., (8, 8)).apply(x[..., 0])
    return cv2.cvtColor(x, cv2.COLOR_LAB2BGR)


def preparada(foto, coluna):
    """A foto que os leitores devem usar: a original ou, se a coluna está em realce.csv, uma cópia realçada."""
    if coluna not in {x['coluna'] for x in A.ler_csv(LISTA)}:
        return foto
    import cv2
    nova = os.path.splitext(foto)[0] + '-realce.png'
    cv2.imwrite(nova, realcar(cv2.imread(foto)))
    return nova


def main(nomes):
    import cv2
    import executar, ler, pagina, registrar, testar as T, treinar as R
    pasta = A.P('trabalho')
    os.makedirs(pasta, exist_ok=True)
    for nome in nomes:
        col = next(c for c in A.colunas() if c['coluna'] == nome)
        foto = executar.baixar_foto(col, pasta)
        im = cv2.imread(foto)
        ls, outra = ler.escolher(pagina.segmentar(im, True, True, nome), col), os.path.join(pasta, 'realce.png')
        cv2.imwrite(outra, realcar(im))
        K = ''.join(s['c'] for _, t in A.controle(col['inicio'], col['fim'], None, A.arranjo(col)['controle']) for s in t)
        erros = [0, 0]
        for leitor in (registrar.leitor_de(nome), 'kraken-alepo'):
            with open(A.P(*A.ficha('leitores', leitor)['modelo'].split('/')), encoding='utf-8') as f:
                m = json.load(f)
            le = R.leitor(T.baixar(m['url'], os.path.join(pasta, m['versao'] + '-' + m['arquivo']), 'sha256', m['sha256']))
            for i, f in enumerate((foto, outra)):
                t = ''.join(x for l in le(f, ls, R.CIMA, R.BAIXO) for x in l if 'א' <= x <= 'ת')
                b = [i2 - i1 for op, i1, i2, _, _ in A.alinhar(t, K) if op == 'equal']
                erros[i] += len(t) - sum(b) + max(0, len(b) - 1)
        melhor = erros[1] <= .8 * erros[0]
        print(nome, 'letras fora do lugar: original', erros[0], 'realçada', erros[1], 'REALCE' if melhor else '', flush=True)
        if melhor:
            with open(LISTA, 'a', encoding='utf-8') as f:
                f.write(nome + '\n')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
