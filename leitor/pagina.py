"""Acha as três colunas de uma página e as linhas de cada uma, por projeção de tinta. Requer numpy e opencv."""
import cv2
import numpy as np


def tinta(im, emendadas=False):
    """Fração de tinta por pixel (0 ou 1), com o fundo compensado. Com emendadas, devolve também a mesma tinta com as manchas largas,
    que podem ser linhas de letras que se tocam."""
    c = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    k = max(31, im.shape[1] // 25 | 1)
    fundo = cv2.morphologyEx(cv2.GaussianBlur(c, (5, 5), 0), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    n = c.astype(np.float32) / np.maximum(cv2.GaussianBlur(fundo, (k, k), 0), 1)
    t = (n < .55).astype(np.uint8)
    q, lab, st, _ = cv2.connectedComponentsWithStats(t, connectivity=8)
    grande = (st[:, 2] > im.shape[1] * .12) | (st[:, 3] > im.shape[1] * .12) | (st[:, 4] < 6)     # manchas, bordas e poeira
    grande[0] = True
    w = im.shape[1]
    linha = (st[:, 2] < w * .3) & (st[:, 3] > w * .01) & (st[:, 3] < w * .25)
    linha[0] = False
    t2 = t.copy() if emendadas else None
    t[grande[lab]] = 0
    if not emendadas:
        return t
    t2[(grande & ~linha)[lab]] = 0
    return t, t2


def suave(v, n):
    n = max(1, int(n)) | 1
    return np.convolve(v, np.ones(n) / n, 'same')


def colunas(t, w):
    """[(x0, x1)] das três faixas de texto, da direita para a esquerda."""
    h = t.shape[0]
    p = suave(t[int(h * .2):int(h * .8)].mean(0), w * .012)
    melhor = None
    # três colunas de mesma largura e mesmo intervalo: procura a posição que mais separa tinta de vazio
    ac = np.concatenate([[0], np.cumsum(p)])
    soma = lambda a, b: ac[np.clip(b, 0, w)] - ac[np.clip(a, 0, w)]
    for larg in range(int(w * .20), int(w * .29), 6):
        for passo in range(larg + int(w * .03), larg + int(w * .12), 6):
            x = np.arange(0, w - 2 * passo - larg, 4)
            if not len(x):
                continue
            dentro = sum(soma(x + k * passo, x + k * passo + larg) for k in range(3)) / (3 * larg)
            v = passo - larg
            fora = sum(soma(x + k * passo + larg + v // 6, x + k * passo + larg + v - v // 6) for k in (-1, 0, 1, 2)) / (4 * v * .67)
            nota = dentro - 1.2 * fora
            i = int(nota.argmax())
            if melhor is None or nota[i] > melhor[0]:
                melhor = (nota[i], int(x[i]), larg, passo)
    _, x, larg, passo = melhor
    return [(x + k * passo, x + k * passo + larg) for k in (2, 1, 0)]


def linhas(t, x0, x1, tudo=False, fracas=None):
    """(inclinação, [(topo, base)]) das linhas de texto de uma coluna. y = topo + inclinação * (x - x0).
    Com fracas (a tinta com as linhas emendadas), também as curtas, apagadas ou emendadas que cabem entre as outras, à parte: quem chama decide se são texto."""
    c = t[:, x0:x1].astype(np.float32)
    h, w = c.shape
    ys, xs = np.nonzero(c)
    melhor = None
    for g in np.arange(-.03, .0301, .0025):
        p = np.bincount(np.clip((ys - g * xs).round().astype(int), 0, h - 1), minlength=h) / w
        q = suave(p, 5)
        v = float(np.abs(np.diff(q)).sum())
        if melhor is None or v > melhor[0]:
            melhor = (v, g, p)
    _, g, p = melhor
    # passo entre linhas pela autocorrelação
    q = suave(p, 7) - suave(p, h * .04)
    ac = np.correlate(q, q, 'full')[h - 1:]
    a, b = int(h * .017), int(h * .034)
    passo = a + int(ac[a:b].argmax())
    alt = max(8, int(passo * .47))
    faixa = suave(p, alt)
    lim = .28 * np.percentile(faixa[int(h * .2):int(h * .8)], 90)
    picos = []
    for y in np.argsort(-faixa):
        if faixa[y] < lim:
            break
        if all(abs(y - z) > passo * .62 for z in picos):
            picos.append(int(y))
    picos.sort()
    # a Massorá de cima e de baixo é miúda e fica longe: vale o maior grupo contínuo
    grupos, at = [], []
    for y in picos:
        if at and y - at[-1] > passo * 1.45 and y - at[-1] < passo * 2.6:
            pass                                              # uma linha em branco (parágrafo aberto)
        elif at and y - at[-1] >= passo * 2.6:
            grupos.append(at)
            at = []
        at.append(y)
    grupos.append(at)
    at = sum(grupos, []) if tudo else max(grupos, key=len) if grupos else []
    faixas = lambda v: [(y - alt // 2, y + alt // 2) for y in v]
    if fracas is None:
        return float(g), faixas(at)
    ys, xs = np.nonzero(fracas[:, x0:x1])
    faixa, leves = suave(np.bincount(np.clip((ys - g * xs).round().astype(int), 0, h - 1), minlength=h) / w, alt), []
    perto = int(passo * .3)
    for y in np.argsort(-faixa):
        if faixa[y] < lim * .3:
            break
        if faixa[y] < faixa[max(0, y - perto):y + perto + 1].max():      # encosta de outra linha, não linha
            continue
        if h * .09 < y < h * .88 and all(abs(y - z) > passo * .62 for z in picos + leves):
            leves.append(int(y))
    # onde a tinta nada diz (letras presas a uma mancha), vale o passo: lugares possíveis entre linhas afastadas
    pts = sorted(picos + leves)
    for y, z in zip(pts, pts[1:]):
        k = round((z - y) / passo)
        if 2 <= k <= 6:
            leves += [v for v in (round(y + (z - y) * i / k) for i in range(1, k)) if h * .09 < v < h * .88]
    return float(g), faixas(at), faixas(sorted(leves))


def segmentar(im, tudo=False, fracas=False):
    """[{coluna, linha, x0, x1, topo, base, g}] na ordem de leitura. Com tudo, também o que está longe do bloco principal:
    a Massorá, mas também o começo de um livro depois de linhas em branco. Com fracas, também as linhas de pouca tinta ou de letras emendadas, marcadas com 'fraca'."""
    t, t2 = tinta(im, True) if fracas else (tinta(im), None)
    h, w = t.shape
    out = []
    for c, (x0, x1) in enumerate(colunas(t, w), 1):
        g, ls, *leves = linhas(t, x0, x1, tudo, t2)
        leves = leves[0] if leves else []
        folga = int(w * .016)
        esq = int(w * .03)                              # à esquerda, letras que passam da margem
        for n, (a, b) in enumerate(sorted(ls + leves), 1):
            out.append({**({'fraca': True} if (a, b) in leves else {}), 'coluna': c, 'linha': n, 'x0': max(0, x0 - esq), 'x1': min(w - 1, x1 + folga), 'topo': int(a - g * esq), 'base': int(b - g * esq), 'g': round(g, 4)})
    return out
