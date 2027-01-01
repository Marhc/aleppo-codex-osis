#!/usr/bin/env python3
"""Compara um livro já montado com o near-Aleppo e com Leningrado, e grava o resultado em medidas.csv.

    medidas.py LIVRO [LIVRO ...]

Conta letras, vogais e acentos do livro e, letra a letra, em quantas a letra ou os sinais dela diferem. Só entram os versículos que o
livro tem; o que falta dentro deles conta como diferença, menos onde o texto traz […]. Os livros que o near-Aleppo não traz (Rute, Cântico, Salmos,
Provérbios e Jó) se comparam com o MAM. Os dois servem só para medir: nada deles vai para o texto."""
import datetime, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import aleppo as A
import csv

F, CAMPOS = set(A.FINAIS), ['livro', 'sinais', 'near', 'leningrado', 'data', 'por']


def diferencas(S, K, corte=('', '')):
    n = 0
    for op, i1, i2, j1, j2 in A.alinhar(''.join(s['c'] for s in S), ''.join(s['c'] for s in K)):
        if op == 'insert' and (corte[0] and not i1 or corte[1] and i1 == len(S)
                               or i1 < len(S) and S[i1].get('buraco') or i1 and S[i1 - 1].get('buraco_fim')):      # a folha perdida cortou o versículo
            continue
        if op != 'equal':
            n += max(i2 - i1, j2 - j1)
        else:
            n += sum(any(A.forma(S[i1 + i]['s'] - F, k) != A.forma(K[j1 + i]['s'] - F, k) for k in (A.VOGAIS, A.ACENTOS - F)) for i in range(i2 - i1))
    return n


def medir(nome):
    S, donos, _, q = A.montar(next(x for x in A.livros() + A.livros_sozinhos() if x['livro'] == nome))
    ids, tem = A._versos(nome, 'leningrado'), set(donos)
    por = 'near-aleppo' if nome in A.trava('near-aleppo')['sha256'] else 'mam'
    out = {'livro': nome, 'por': por, 'sinais': len(S) + sum(len(s['s'] & (A.VOGAIS | A.ACENTOS) - F) for s in S), 'data': datetime.date.today().isoformat()}
    for campo, texto in (('near', por), ('leningrado', 'leningrado')):
        out[campo] = diferencas(S, [s for v, x in A.controle(ids[0], ids[-1], None, texto) if v in tem for s in x], q['corte'])
    return out


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    arq = A.P('medidas.csv')
    linhas = {x['livro']: x for x in A.ler_csv(arq)} if os.path.exists(arq) else {}
    for n in sys.argv[1:]:
        linhas[n] = medir(n)
        print(linhas[n], f'{100 - 100 * linhas[n]["near"] / linhas[n]["sinais"]:.2f}%', flush=True)
        with open(arq, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, CAMPOS, lineterminator='\n')
            w.writeheader()
            w.writerows(linhas.values())
