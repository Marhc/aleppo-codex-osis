#!/usr/bin/env python3
"""Maqqef, paseq e sof pasuq na foto, nos livros de prosa. Um classificador pequeno, à parte dos leitores, olha o espaço depois de cada palavra.

    sinais.py lugares SAIDA.csv                 onde acaba cada palavra, e o que Leningrado e o near-Aleppo (ou o MAM) trazem ali
    sinais.py recortar LUGARES.csv SAIDA.npz    os recortes, tirados do PDF do códice (leitor/codice.py obter); não são publicados
    sinais.py treinar LUGARES.csv RECORTES.npz PASTA SINAL PARTE    treina e escreve PASTA/SINAL-PARTE.csv, com a certeza de cada lugar

SINAL é maqqef, paseq ou sof-pasuq; PARTE, de 0 a 4, diz que páginas ficam de fora do treino e são julgadas.

Ninguém precisa marcar exemplos. Para o maqqef e o paseq, servem os lugares em que as edições concordam, que são quase todos. Para o sof pasuq, as
edições o trazem em todo fim de versículo, e Alepo não. Mas onde ele falta, o recorte é igual ao de um espaço no meio do versículo, e
desses há muitos: o classificador aprende a pôr os dois do mesmo lado. O recorte mostra só a altura das letras: o acento de baixo diria que
o versículo acabou, e não se o sinal está lá. O espaço mais largo no fim do versículo ainda o engana um pouco. Por isso há uma segunda volta
(SINAL sof-pasuq-2): servem de exemplo só os fins de versículo que a primeira julgou com clareza, os que têm o sinal e os que não têm.

Cada página é julgada por um classificador que não a viu no treino (cinco partes). O resultado não entra no texto sozinho."""
import collections, csv, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(AQUI), AQUI, os.path.join(os.path.dirname(AQUI), 'leitores')]
import aleppo as A

M, P, SP = '\u05be', '\u05c0', '\u05c3'
CAMPOS = 'coluna livro verso letra linha pagina largura alt topo base g x0 x seguinte palavra depois fim leningrado outro'.split()
LADO = (64, 96)                                             # altura e largura do recorte
PARTES = 5
junta = lambda X: ''.join(s['c'] for s in X)


def _da_coluna(col):
    """Uma linha por fim de palavra. A letra conta no texto do controle, dentro do versículo."""
    n = col['coluna']
    pg = re.search(r'/page(\d+)-', col['imagem_url'])
    S, _, C, dono, _, ac, _ = A.preparar(col)
    onde = A._lugares(col, S)
    if not pg or not onde:
        return []
    livro = col['inicio'].split('.')[0]
    outro = 'near-aleppo' if livro in A.trava('near-aleppo')['sha256'] else 'mam'
    L = dict(A.controle(col['inicio'], col['fim'], None, 'leningrado'))
    try:
        N = dict(A.controle(col['inicio'], col['fim'], None, outro))
    except SystemExit:                                      # os versículos se dividem de outro modo: sem segunda opinião nesta coluna
        N = {}
    certo, out = {j: i for i, j in A.pares(ac).items()}, []
    vs = {}
    for j, v in enumerate(dono):
        vs.setdefault(v, []).append(j)
    for v, js in vs.items():
        a, b = L.get(v), N.get(v)
        if not a:
            continue
        z = junta(a).find(junta(C[j] for j in js))
        if z < 0 or junta(a).count(junta(C[j] for j in js)) > 1 and len(js) < 12:
            continue
        nb = {}
        for op, i1, i2, j1, j2 in A.alinhar(junta(a), junta(b or [])):
            if op == 'equal':
                nb.update((i1 + k, j1 + k) for k in range(i2 - i1))
        for k, j in enumerate(js):
            k += z
            fim = k == len(a) - 1
            if not (fim or a[k + 1]['novo'] or M in a[k]['s']):
                continue
            i = certo.get(j)
            if i is None or S[i]['c'] != a[k]['c'] or i not in onde[1]:
                continue
            linha, p = onde[1][i]
            q = onde[0].get(linha)
            if not q or p >= len(q['x']):
                continue
            ini = k
            while ini and not a[ini]['novo'] and not (ini < k and M in a[ini - 1]['s'] or ini == k and M in a[k - 1]['s']):
                ini -= 1
            sinal = lambda s: ('maqqef' if M in s else '') + (' paseq' if P in s else '') + (' sof' if SP in s else '')
            fk = k + 1
            while fk < len(a) and (fk == k + 1 or not a[fk]['novo']) and not (fk > k + 1 and M in a[fk - 1]['s']):
                fk += 1
            out.append({'coluna': n, 'livro': livro, 'verso': v, 'letra': k, 'linha': linha, 'pagina': pg[1], 'largura': col['largura'],
                        'alt': col.get('altura', ''), 'topo': q['topo'], 'base': q['base'], 'g': q['g'], 'x0': q['x0'], 'x': q['x'][p],
                        'seguinte': q['x'][p + 1] if p + 1 < len(q['x']) else '', 'palavra': junta(a[ini:k + 1]), 'depois': junta(a[k + 1:fk]),
                        'fim': int(fim), 'leningrado': sinal(a[k]['s']).strip(), 'outro': sinal(b[nb[k]]['s']).strip() if k in nb else '?'})
    return out


def lugares(saida):
    from concurrent.futures import ProcessPoolExecutor
    cols = [c for c in A.colunas() if c['arranjo'] != 'salmos' and A.pronta(c)]
    with ProcessPoolExecutor() as ex, open(saida, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator='\n')
        w.writeheader()
        n = collections.Counter()
        for ls in ex.map(_da_coluna, cols, chunksize=8):
            w.writerows(ls)
            for x in ls:
                n[x['livro']] += 1
            n['colunas'] += bool(ls)
    print(dict(n))


def recortar(arq, saida):
    import cv2
    import numpy as np
    import pypdfium2
    import codice
    ls = A.ler_csv(arq)
    por = collections.defaultdict(list)
    for i, x in enumerate(ls):
        por[int(x['pagina']), int(x['largura'])].append(i)
    out, pdf = np.zeros((len(ls), 2, *LADO), np.uint8), pypdfium2.PdfDocument(codice.PDF)
    for z, ((n, larg), ks) in enumerate(sorted(por.items())):
        im = cv2.cvtColor(np.array(codice.foto(pdf, n, larg)), cv2.COLOR_RGB2GRAY)
        for i in ks:
            x = ls[i]
            h, X = int(x['base']) - int(x['topo']), float(x['x'])
            g, x0 = float(x['g']), float(x['x0'])
            dir_, esq = X + .5 * h, X - 2.5 * h             # da última letra até bem depois do espaço
            t = int(x['topo']) + g * ((dir_ + esq) / 2 - x0)
            cima, baixo = t - .55 * h, t + 1.3 * h
            m = cv2.getAffineTransform(np.float32([[esq, cima + g * (esq - dir_) / 2], [dir_, cima + g * (dir_ - esq) / 2], [esq, baixo + g * (esq - dir_) / 2]]),
                                       np.float32([[0, 0], [LADO[1], 0], [0, LADO[0]]]))
            r = cv2.warpAffine(im, m, LADO[::-1], flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            a, b = np.percentile(r, (2, 90))
            out[i, 0] = np.clip((r - a) * 255 / max(b - a, 25), 0, 255)
            px = lambda v: int(np.clip((v - esq) * LADO[1] / (dir_ - esq), 0, LADO[1] - 1))
            out[i, 1, :, px(X)] = 255                       # a coluna da última letra e a da seguinte, segundo o leitor
            if x['seguinte'] and float(x['seguinte']) > esq:
                out[i, 1, :, px(float(x['seguinte']))] = 128
        if z % 50 == 0:
            print(z, len(por), flush=True)
    np.savez_compressed(saida, r=out)


def rede():
    from torch import nn
    b = lambda i, o: nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(), nn.MaxPool2d(2))
    return nn.Sequential(b(2, 24), b(24, 48), b(48, 64), b(64, 96), nn.Flatten(), nn.Dropout(.3), nn.Linear(96 * 4 * 6, 64), nn.ReLU(), nn.Linear(64, 1))


def ajustar(R, y, treino, epocas=6, semente=0):
    import numpy as np
    import torch
    torch.manual_seed(semente)
    rng, net = np.random.default_rng(semente), rede()
    passos = epocas * (len(treino) // 256 + 1)
    op = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-2)
    ag = torch.optim.lr_scheduler.OneCycleLR(op, 3e-3, total_steps=passos)
    for _ in range(epocas):
        net.train()
        soma = 0
        for q in np.array_split(rng.permutation(treino), len(treino) // 256 + 1):
            x = torch.from_numpy(R[np.sort(q)]).float() / 255
            dx, dy = rng.integers(-3, 4, 2)
            x = torch.roll(x, (int(dy), int(dx)), (2, 3))
            x[:, 0] = x[:, 0] * float(rng.uniform(.8, 1.1)) + float(rng.uniform(-.08, .08))
            e = torch.nn.functional.binary_cross_entropy_with_logits(net(x)[:, 0], torch.from_numpy(y[np.sort(q)]).float())
            op.zero_grad()
            e.backward()
            op.step()
            ag.step()
            soma += e.item() * len(q)
        print('  perda', round(soma / len(treino), 4), flush=True)
    return net


def prever(net, R, ks):
    import numpy as np
    import torch
    net.eval()
    with torch.no_grad():
        return np.concatenate([torch.sigmoid(net(torch.from_numpy(R[q]).float() / 255)[:, 0]).numpy() for q in np.array_split(ks, len(ks) // 1024 + 1)])


def treinar(arq, recortes, pasta, sinal, k):
    import numpy as np
    import torch
    torch.set_num_threads(os.cpu_count())
    ls, R = A.ler_csv(arq), np.load(recortes)['r']
    os.makedirs(pasta, exist_ok=True)
    parte = np.array([int(A.sha256(x['pagina'].encode())[:8], 16) % PARTES for x in ls])
    fim = np.array([x['fim'] == '1' for x in ls])
    igual = np.array([x['leningrado'] == x['outro'] for x in ls])
    maq = np.array(['maqqef' in x['leningrado'] for x in ls])
    solta = np.array([not x['seguinte'] for x in ls])       # última palavra da linha
    rng = np.random.default_rng(1)
    nome, k = sinal, int(k)
    y, quais, ver = {'maqqef': (maq, igual & ~fim, ~fim), 'paseq': (np.array(['paseq' in x['leningrado'] for x in ls]), igual & ~fim, ~fim), 'sof-pasuq': (fim, igual | fim, fim | (rng.random(len(ls)) < .05))}[sinal.removesuffix('-2')]
    sem = np.zeros(len(ls), bool)                           # fins de versículo sem o sinal, segundo a primeira volta
    if sinal.endswith('-2'):
        antes = {(x['coluna'], x['verso'], x['letra']): float(x['certeza']) for x in A.ler_csv(os.path.join(AQUI, 'sinais', 'sof-pasuq.csv')) if x['fim'] == '1'}
        c = np.array([antes.get((x['coluna'], x['verso'], x['letra']), .5) if f else -1 for x, f in zip(ls, fim)])
        sem = fim & (c < np.where(solta, .25, .12))
        y, quais = c >= .95, ~fim & igual | sem | (c >= .95)
    pos = np.flatnonzero(quais & y & (parte != k))
    neg = np.flatnonzero(quais & ~y & (parte != k) & (~maq | (rng.random(len(ls)) < .2)))
    peso = np.where(solta[neg], 3., 1.)                     # o fim de linha em branco precisa de exemplos dos dois lados
    neg = rng.choice(neg, min(len(neg), (20 if sinal == 'paseq' else 3) * len(pos)), replace=False, p=peso / peso.sum())
    neg = np.union1d(neg, np.flatnonzero(sem & (parte != k)))
    if sinal == 'paseq':                                    # são poucos: cada um entra cinco vezes, e há muito mais espaços sem ele
        pos = np.repeat(pos, 5)
    print(nome, 'parte', k, len(pos), len(neg), flush=True)
    net = ajustar(R, y, np.concatenate([pos, neg]), epocas=10 if sinal == 'paseq' else 6, semente=k)
    torch.save(net.state_dict(), os.path.join(pasta, f'{nome}-{k}.pt'))
    q = np.flatnonzero(ver & (parte == k))
    p = prever(net, R, q)
    with open(os.path.join(pasta, f'{nome}-{k}.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['coluna', 'verso', 'letra', 'linha', 'palavra', 'depois', 'fim', 'leningrado', 'outro', 'certeza'])
        for i, c in zip(q, p):
            x = ls[i]
            w.writerow([x[z] for z in ('coluna', 'verso', 'letra', 'linha', 'palavra', 'depois', 'fim', 'leningrado', 'outro')] + [f'{c:.4f}'])
    for c in (.02, .1, .5, .9, .98):
        print(nome, 'corte', c, 'sim onde se espera', round(float((p[igual[q] & y[q]] >= c).mean()), 4), 'sim onde não', round(float((p[igual[q] & ~y[q]] >= c).mean()), 5), flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['lugares'] and len(a) == 2:
        lugares(a[1])
    elif a[:1] == ['recortar'] and len(a) == 3:
        recortar(*a[1:])
    elif a[:1] == ['treinar'] and len(a) == 6:
        treinar(*a[1:])
    else:
        raise SystemExit(__doc__)
