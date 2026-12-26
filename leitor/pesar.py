#!/usr/bin/env python3
"""Mede, em cada ponto de uma coluna, quanto os dois leitores treinados aceitam cada opção.

    pesar.py COLUNA        grava pesos/COLUNA.json

A nota é a verossimilhança (logaritmo, CTC) da linha inteira com aquela opção no lugar do ponto. Quanto mais perto de zero, mais o
leitor a aceita. Entram as formas lidas por A, por B e a do controle; em sheva ou hataf de gutural, também as outras possíveis.
As duas leituras precisam ter vindo de leitores do Kraken.
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path[:0] = [RAIZ, AQUI, os.path.join(RAIZ, 'leitores')]
import aleppo as A
import examinar, executar, ler, pagina, realcar
import testar as T
import treinar as R


def main(nome):
    import cv2, torch
    from PIL import Image
    from kraken.configs import RecognitionInferenceConfig
    from kraken.tasks import RecognitionTaskModel
    col = next(c for c in A.colunas() if c['coluna'] == nome)
    pasta, F = A.P('trabalho'), set(A.FINAIS)
    os.makedirs(pasta, exist_ok=True)
    foto = executar.baixar_foto(col, pasta)
    ls, im, dados = ler.escolher(pagina.segmentar(cv2.imread(foto), True, True, nome), col), Image.open(realcar.preparada(foto, nome)).convert('RGB'), A.preparar(col)
    S, div = dados[0], [d for d in A.divergencias(col, dados) if d['tipo'] != 'lacuna']
    texto = lambda t: R.pela_forma(''.join(A.grupo(dict(s, s=s['s'] - F)) for s in t))
    itens = {}
    for d in div:
        i1, i2 = d['_i']
        lins = {s['linha'] for s in S[i1:i2]}
        if len(lins) > 1 or i1 == i2 and d['linha'] not in {s['linha'] for s in S[max(0, i1 - 1):i1 + 1]}:
            continue                                        # ponto que passa de uma linha para outra: não há como medir
        ops = []
        for _, t in examinar.opcoes(d):
            g = A.ler_sinais('' if t == '∅' else t)
            if len(g) == 1 == i2 - i1:
                g[0]['s'] |= S[i1]['s'] & F                 # maqqef e paseq vêm sempre do mesmo lugar
            ops.append(''.join(map(A.grupo, g)) or '∅')
        itens[d['id']] = d, ops, [[o] for o in ops]
    for parte in 'AB':
        with open(A.P(*A.ficha('leitores', A.selo(nome, parte)['leitor'])['modelo'].split('/')), encoding='utf-8') as f:
            m = json.load(f)
        net = RecognitionTaskModel.load_model(T.baixar(m['url'], os.path.join(pasta, m['versao'] + '-' + m['arquivo']), 'sha256', m['sha256']))
        rs = net.predict(im, R.segmentacao(foto, ls, R.CIMA, R.BAIXO), RecognitionInferenceConfig(return_logits=True))
        chance = {q['linha']: torch.log_softmax(r.logits.float().squeeze(), 0).T.unsqueeze(1) for q, r in zip(ls, rs)}
        for d, ops, x in itens.values():
            i1, i2 = d['_i']
            da = [i for i, s in enumerate(S) if s['linha'] == d['linha']]
            lp = chance[d['linha']]
            for o, y in zip(ops, x):
                alvo = texto(S[da[0]:i1]) + texto(A.ler_sinais('' if o == '∅' else o)) + texto(S[i2:da[-1] + 1])
                lab = net.net.codec.encode(alvo[::-1]).long()
                v = float(torch.nn.functional.ctc_loss(lp, lab.unsqueeze(0), torch.tensor([len(lp)]), torch.tensor([len(lab)]), reduction='sum'))
                y.append(round(-min(v, 999), 1))
    A.gravar(A.P('pesos', nome + '.json'), '{\n' + ',\n'.join(f'"{i}": {json.dumps(x, ensure_ascii=False)}' for i, (_, _, x) in itens.items()) + '\n}\n')
    print(nome, len(itens), 'de', len(div), 'pontos medidos')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
