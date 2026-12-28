#!/usr/bin/env python3
"""Lê as linhas de uma coluna com o leitor treinado em Alepo.

    ler.py COLUNA PASTA SAIDA [MODELO.json]

Ao lado de SAIDA fica SAIDA.lugares.json: onde, na foto, está cada letra lida. Serve só para recortar os pontos do exame.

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
    certas = [q for q in A.ler_csv(os.path.join(AQUI, 'lugares.csv')) if q['coluna'] == col['coluna']]
    if certas:                                              # achadas uma a uma por registrar.py --refazer: vale o lugar gravado
        k = int(col['coluna'].split('-')[1][0])
        return [dict({c: int(q[c]) for c in ('x0', 'x1', 'topo', 'base')}, g=float(q['g']), coluna=k, linha=q['linha']) for q in certas]
    x, y, l, a, p, u = (int(col[k]) for k in ('x', 'y', 'l', 'a', 'linha_ini', 'linha_fim'))
    xm, passo, out = x + l / 2, a / (u - p + 1), []
    largas = [q for q in achadas if q.get('larga') and x <= (q['x0'] + q['x1']) / 2 <= x + l and y <= (q['topo'] + q['base']) / 2 <= y + a]
    if largas:                                              # bloco largo: a região tem todos os pedaços, na ordem
        if len(largas) != u - p + 1:
            raise SystemExit(f'{col["coluna"]}: {len(largas)} pedaços de linha na região, e não {u - p + 1}')
        return [dict(q, linha=str(p + i)) for i, q in enumerate(largas)]
    if p == u and col.get('nota', '').startswith('Linha curta, apagada'):      # achada por registrar.py --vaos: vale o lugar registrado
        q = min((q for q in achadas if q['x0'] < xm < q['x1']), key=lambda q: abs(q['topo'] - y))
        alt, topo = q['base'] - q['topo'], y + a / 2 - q['g'] * (xm - q['x0'])
        return [dict(q, topo=round(topo - alt / 2), base=round(topo - alt / 2) + alt, linha=str(p))]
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


def linhas(foto, col):
    """As linhas da coluna na foto. Se o lugar delas está gravado, não é preciso procurá-las."""
    import cv2
    import pagina
    gravado = any(q['coluna'] == col['coluna'] for q in A.ler_csv(os.path.join(AQUI, 'lugares.csv')))
    return escolher([] if gravado else pagina.segmentar(cv2.imread(foto), True, True, col['coluna']), col)


def main(nome, pasta, saida, qual='leitor/modelo.json'):
    col = next(c for c in A.colunas() if c['coluna'] == nome)
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(os.path.dirname(AQUI), *qual.split('/')), encoding='utf-8') as f:
        m = json.load(f)
    modelo = os.environ.get('MODELO') or T.baixar(m['url'], os.path.join(pasta, m['versao'] + '-' + m['arquivo']), 'sha256', m['sha256'])
    foto = executar.baixar_foto(col, pasta)
    ls = linhas(foto, col)
    lugares = []
    import realcar
    lidas = R.leitor(modelo)(realcar.preparada(foto, nome), ls, R.CIMA, R.BAIXO, lugares)
    # letras e sinais só; a ordem dos sinais segue a da ferramenta
    texto = ''.join(f"{q['linha']} " + ''.join(A.grupo({'c': c, 's': s}) for c, s in R.grupos(t)) + '\n' for q, t in zip(ls, lidas))
    A.gravar(saida, texto)
    A.gravar(saida + '.lugares.json', json.dumps({q['linha']: {**{k: q[k] for k in ('x0', 'x1', 'topo', 'base', 'g')}, 'x': x} for q, x in zip(ls, lugares)}, default=int) + '\n')
    print(texto)


if __name__ == '__main__':
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
