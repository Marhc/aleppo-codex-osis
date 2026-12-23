#!/usr/bin/env python3
"""Mede um modelo do Kraken nas 39 linhas do piloto, só nas consoantes.

uso: testar.py PASTA_DE_TRABALHO [--modelo ARQUIVO]

Baixa o modelo e as fotos (nada disso fica no repositório), lê cada linha e compara com piloto/*.txt.
Requer kraken; veja .github/workflows/testar-leitor.yml.
"""
import collections, csv, hashlib, os, sys, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import aleppo as A

MODELO = ('https://zenodo.org/records/5468286/files/BiblIA_01.mlmodel?download=1', 'f5674150b558844d690466cc5d7357c7')
AGENTE = 'aleppo-codex-osis/1.0 (https://github.com/Marhc/aleppo-codex-osis)'
ENCHIMENTO = {('jeremias', '12'): 'ידע'}          # letras anuladas pelo escriba, mas visíveis
FINAIS = str.maketrans('ךםןףץ', 'כמנפצ')
# nome: (linha de referência, folga acima, folga abaixo), em alturas de letra
RECORTES = {'só as letras': ('topo', .35, .35), 'letras e sinais': ('topo', .9, .9), 'referência na base': ('base', .35, .35)}


def baixar(url, destino, algoritmo=None, esperado=None):
    if not os.path.exists(destino):
        req = urllib.request.Request(url, headers={'User-Agent': AGENTE})
        with urllib.request.urlopen(req, timeout=120) as r, open(destino + '.tmp', 'wb') as f:
            f.write(r.read())
        os.replace(destino + '.tmp', destino)
    if esperado:
        with open(destino, 'rb') as f:
            h = hashlib.new(algoritmo, f.read()).hexdigest()
        if h != esperado:
            raise SystemExit(f'{destino}: {algoritmo} {h}, esperado {esperado}')
    return destino


def linhas():
    with open(os.path.join(AQUI, 'linhas.csv'), encoding='utf-8') as f:
        for d in csv.DictReader(f):
            yield {k: v if k in ('trecho', 'linha') else int(v) for k, v in d.items()}


def gabarito(trecho):
    out = {}
    with open(A.P('piloto', trecho + '.txt'), encoding='utf-8') as f:
        for x in f.read().splitlines():
            n, t = x.split(' ', 1)
            out[n] = A.letras(t) + ENCHIMENTO.get((trecho, n), '')
    return out


def segmentacao(caminho, ls, recorte):
    from kraken.containers import BaselineLine, Segmentation
    ref, cima, baixo = RECORTES[recorte]
    out = []
    for d in ls:
        h = d['base'] - d['topo']
        y, a, b = d[ref], int(d['topo'] - cima * h), int(d['base'] + baixo * h)
        out.append(BaselineLine(id=d['linha'], baseline=[(d['x0'], y), (d['x1'], y)], base_dir='R',
                                boundary=[(d['x0'], a), (d['x1'], a), (d['x1'], b), (d['x0'], b)]))
    return Segmentation(type='baselines', imagename=caminho, text_direction='horizontal-rl', script_detection=False, lines=out)


def erros(lido, certo):
    """(trocas, faltas, sobras) da menor edição entre as duas sequências."""
    ant = [(j, 0, j, 0) for j in range(len(certo) + 1)]          # custo, trocas, faltas, sobras
    for i, x in enumerate(lido, 1):
        at = [(i, 0, 0, i)]
        for j, y in enumerate(certo, 1):
            d, f, s = ant[j - 1], at[j - 1], ant[j]
            at.append(min((d[0] + (x != y), d[1] + (x != y), d[2], d[3]), (f[0] + 1, f[1], f[2] + 1, f[3]), (s[0] + 1, s[1], s[2], s[3] + 1)))
        ant = at
    return ant[-1][1:]


def main(pasta, modelo=None):
    from PIL import Image
    from kraken.configs import RecognitionInferenceConfig
    from kraken.tasks import RecognitionTaskModel
    os.makedirs(pasta, exist_ok=True)
    modelo = modelo or baixar(MODELO[0], os.path.join(pasta, 'BiblIA_01.mlmodel'), 'md5', MODELO[1])
    net = RecognitionTaskModel.load_model(modelo)
    fotos = {}
    with open(os.path.join(AQUI, 'imagens.csv'), encoding='utf-8') as f:
        for d in csv.DictReader(f):
            fotos[d['trecho']] = baixar(d['url'], os.path.join(pasta, d['trecho'] + '.jpg'), 'sha1', d['sha1'])
    por = collections.defaultdict(list)
    for d in linhas():
        por[d['trecho']].append(d)
    rel = ['# Teste do leitor nas 39 linhas do piloto', '', f'Modelo: `{os.path.basename(modelo)}`. Só consoantes; formas finais e comuns contam como iguais.', '',
           '| Recorte | Trecho | Letras | Trocas | Faltas | Sobras | Taxa de erro |', '|---|---|---|---|---|---|---|']
    detalhe = []
    for recorte in RECORTES:
        tot = [0] * 4
        detalhe += ['', f'## {recorte}', '', '| Linha | Certo | Lido |', '|---|---|---|']
        for trecho, ls in por.items():
            im, cert, soma = Image.open(fotos[trecho]).convert('RGB'), gabarito(trecho), [0] * 4
            seg = segmentacao(fotos[trecho], ls, recorte)
            for d, r in zip(ls, net.predict(im, seg, RecognitionInferenceConfig(bidi_reordering=True))):
                certo, lido = cert[d['linha']].translate(FINAIS), A.letras(r.prediction).translate(FINAIS)
                lido = min((lido, lido[::-1]), key=lambda x: sum(erros(x, certo)))     # a ordem visual ou a lógica
                for k, v in enumerate((len(certo),) + erros(lido, certo)):
                    soma[k] += v
                    tot[k] += v
                detalhe.append(f'| {trecho} {d["linha"]} | {certo} | {lido} |')
            rel.append(f'| {recorte} | {trecho} | {soma[0]} | {soma[1]} | {soma[2]} | {soma[3]} | {sum(soma[1:]) / soma[0]:.1%} |')
        rel.append(f'| {recorte} | **todos** | {tot[0]} | {tot[1]} | {tot[2]} | {tot[3]} | **{sum(tot[1:]) / tot[0]:.1%}** |')
    texto = '\n'.join(rel + detalhe) + '\n'
    with open(os.path.join(pasta, 'resultado.md'), 'w', encoding='utf-8') as f:
        f.write(texto)
    print(texto)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    main(a[0], a[a.index('--modelo') + 1] if '--modelo' in a else None)
