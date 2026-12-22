#!/usr/bin/env python3
"""Transcrição consonantal do Códice de Alepo: comparação, decisão e OSIS.

Uso: python3 aleppo.py <comando> [argumentos]
  controle            baixa o texto de controle (OSHB/WLC), fixado por commit e SHA-256
  comparar [COLUNA]   gera divergencias/COLUNA.csv
  montar [COLUNA]     gera saida/COLUNA.osis.xml; para se faltar alguma decisão
  verificar           confere integridade e refaz tudo (é o que a CI roda)
  cego IMAGEM DIR     cria imagem alterada e gabarito para o teste cego (requer opencv)
  medir GABARITO RESPOSTAS   calcula detecção e taxa de erro com intervalo de 95%
Só a biblioteca padrão é necessária, exceto em "cego".
"""
import csv, difflib, hashlib, io, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

RAIZ = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(RAIZ, *a)
NS = '{http://www.bibletechnologies.net/2003/OSIS/namespace}'
LACUNA = '□'
consoantes = lambda t: ''.join(c for c in t if 'א' <= c <= 'ת')
sha256 = lambda b: hashlib.sha256(b).hexdigest()
CAMPOS = ['id', 'tipo', 'linha', 'contexto', 'A', 'B', 'controle']


def ler_csv(caminho):
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def gravar(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, 'w', encoding='utf-8', newline='') as f:
        f.write(texto)


# ---------- controle ----------
def trava():
    with open(P('controle.lock.json'), encoding='utf-8') as f:
        return json.load(f)


def livro_controle(livro):
    t = trava()
    if livro not in t['sha256']:
        raise SystemExit(f'livro desconhecido: {livro}')
    destino = P('.cache', livro + '.xml')
    if not os.path.exists(destino):
        with urllib.request.urlopen(t['url'].format(commit=t['commit'], livro=livro), timeout=60) as r:
            dados = r.read()
        os.makedirs(P('.cache'), exist_ok=True)
        with open(destino, 'wb') as f:
            f.write(dados)
    with open(destino, 'rb') as f:
        dados = f.read()
    if sha256(dados) != t['sha256'][livro]:
        raise SystemExit(f'{livro}: SHA-256 do controle não confere; apague .cache e tente de novo')
    return dados


def controle(inicio, fim):
    """[(osisID, consoantes)] entre dois versículos do mesmo livro, com o ketiv."""
    if inicio.split('.')[0] != fim.split('.')[0]:
        raise SystemExit('uma coluna com dois livros deve ser registrada em duas partes')
    out, dentro = [], False
    for v in ET.fromstring(livro_controle(inicio.split('.')[0])).iter(NS + 'verse'):
        i = v.get('osisID')
        dentro = dentro or i == inicio
        if dentro:  # filhos diretos: inclui o ketiv e exclui o qere, que fica dentro de <note>
            out.append((i, consoantes(''.join(w.text or '' for w in v.findall(NS + 'w')))))
        if i == fim:
            return out
    raise SystemExit(f'intervalo não encontrado no controle: {inicio}–{fim}')


# ---------- leituras ----------
def leitura(coluna, leitor):
    """Lista de sinais: letra (ou lacuna), linha, início de palavra, dúvida."""
    sinais = []
    with open(P('leituras', coluna, leitor + '.txt'), encoding='utf-8') as f:
        for bruto in f.read().splitlines():
            if not bruto.strip() or bruto.startswith('#'):
                continue
            n, texto = bruto.split('\t', 1)
            novo = True
            for m in re.finditer(r'([א-ת])(\?)?|\[(\d+)\]|(\s+)|(.)', texto):
                if m[5]:
                    raise SystemExit(f'{coluna}/{leitor}, linha {n}: sinal não permitido {m[5]!r}')
                if m[4]:
                    novo = True
                    continue
                for c in [m[1]] if m[1] else [LACUNA] * int(m[3]):
                    sinais.append({'c': c, 'linha': n, 'novo': novo, 'duvida': bool(m[2])})
                    novo = False
    return sinais


def alinhar(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()


def recorte(ops, i1, i2):
    """Intervalo de b que corresponde a a[i1:i2]."""
    js = []
    for op, a1, a2, b1, b2 in ops:
        if op == 'equal':
            x, y = max(a1, i1), min(a2, i2)
            if x < y:
                js += [b1 + x - a1, b1 + y - a1]
        elif i1 <= a1 and a2 <= i2:
            js += [b1, b2]
    return (min(js), max(js)) if js else (0, 0)


def colunas():
    return ler_csv(P('colunas.csv'))


def preparar(col):
    nome = col['coluna']
    A, B = leitura(nome, 'A'), leitura(nome, 'B')
    a, b = (''.join(s['c'] for s in x) for x in (A, B))
    versos = controle(col['inicio'], col['fim'])
    c = ''.join(t for _, t in versos)
    dono = [i for i, t in versos for _ in t]
    ab, ac = alinhar(a, b), alinhar(a, c)
    # um versículo cortado pela coluna sobra no controle; só se ignora se colunas.csv o declarar
    if col['parcial_inicio'] == '1' and ac and ac[0][0] in ('insert', 'replace'):
        corte = ac[0][4] - (ac[0][2] - ac[0][1])
        c, dono = c[corte:], dono[corte:]
        ac = alinhar(a, c)
    if col['parcial_fim'] == '1' and ac and ac[-1][0] == 'insert':
        c, dono = c[:ac[-1][3]], dono[:ac[-1][3]]
        ac = alinhar(a, c)
    return A, a, b, c, dono, ab, ac


def divergencias(col):
    A, a, b, c, dono, ab, ac = preparar(col)
    trechos = [(i1, i2) for ops in (ab, ac) for op, i1, i2, _, _ in ops if op != 'equal']
    trechos += [(i, i + 1) for i, s in enumerate(A) if s['duvida']]
    juntos = []
    for i1, i2 in sorted(trechos):
        if juntos and i1 <= juntos[-1][1]:
            juntos[-1][1] = max(juntos[-1][1], i2)
        else:
            juntos.append([i1, i2])
    out = []
    for i1, i2 in juntos:
        j1, j2 = recorte(ab, i1, i2)
        k1, k2 = recorte(ac, i1, i2)
        ta, tb, tc = a[i1:i2], b[j1:j2], c[k1:k2]
        if ta and set(ta) == {LACUNA}:
            tipo = 'lacuna'
        elif any(s['duvida'] for s in A[i1:i2]):
            tipo = 'duvida'
        elif ta == tb:
            tipo = 'variante?'   # as duas leituras concordam contra o controle
        else:
            tipo = 'leitura'     # as duas leituras discordam entre si
        s = A[min(i1, len(A) - 1)]
        ctx = a[max(0, i1 - 8):i1] + '[' + ta + ']' + a[i2:i2 + 8]
        chave = '|'.join([col['coluna'], s['linha'], str(i1), ta, tb, tc])
        out.append({'id': sha256(chave.encode())[:10], 'tipo': tipo, 'linha': s['linha'], 'contexto': ctx,
                    'A': ta, 'B': tb, 'controle': tc, '_i': (i1, i2)})
    return out


def csv_divergencias(col):
    s = io.StringIO()
    w = csv.DictWriter(s, CAMPOS, extrasaction='ignore', lineterminator='\n')
    w.writeheader()
    w.writerows(divergencias(col))
    return s.getvalue()


# ---------- montagem ----------
def osis(col):
    nome = col['coluna']
    A, a, b, c, dono, ab, ac = preparar(col)
    dec = {}
    for d in ler_csv(P('decisoes', nome + '.csv')):
        if d['id'] in dec:
            raise SystemExit(f'{nome}: decisão repetida {d["id"]}')
        dec[d['id']] = d
    erros, final, pos, usados = [], [], 0, set()
    for d in divergencias(col):
        i1, i2 = d['_i']
        final += A[pos:i1]
        pos = i2
        if d['tipo'] == 'lacuna':  # nunca se preenche com o controle
            final += A[i1:i2]
            continue
        x = dec.get(d['id'])
        if not x:
            erros.append(f'{d["id"]} (linha {d["linha"]}, {d["contexto"]}): sem decisão')
            continue
        usados.add(d['id'])
        r1, r2 = x['revisor1'].strip(), x['revisor2'].strip()
        if not r1 or not r2 or r1 == r2:
            erros.append(f'{d["id"]}: exige dois revisores diferentes')
        if not re.fullmatch(r'(?:[א-ת]\??)*|∅', x['decisao']):
            erros.append(f'{d["id"]}: decisão inválida {x["decisao"]!r}')
            continue
        letras = re.findall(r'([א-ת])(\??)', x['decisao'])
        if not letras and x['decisao'] != '∅':
            erros.append(f'{d["id"]}: decisão vazia; use ∅ para "nenhuma letra"')
        velho = A[i1:i2]
        for n, (l, q) in enumerate(letras):
            base = velho[n] if n < len(velho) else {'linha': d['linha'], 'novo': False}
            final.append({'c': l, 'linha': base['linha'], 'novo': base['novo'], 'duvida': bool(q)})
        if len(letras) < len(velho) and any(s['novo'] for s in velho[len(letras):]) and pos < len(A):
            A[pos] = dict(A[pos], novo=True)
    final += A[pos:]
    erros += [f'{i}: decisão sem divergência correspondente' for i in dec if i not in usados]
    if erros:
        raise SystemExit(f'{nome}: não é possível montar.\n  ' + '\n  '.join(erros))
    f = ''.join(s['c'] for s in final)
    verso, donos = dono[0], []
    mapa = {}
    for op, i1, i2, j1, j2 in alinhar(f, c):
        if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
            mapa.update({i1 + n: dono[j1 + n] for n in range(i2 - i1)})
    for i in range(len(f)):
        verso = mapa.get(i, verso)
        donos.append(verso)
    livro, cap = verso.split('.')[0], None
    L = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace">',
         '<osisText osisIDWork="AleppoCons" osisRefWork="Bible" xml:lang="he">',
         '<header><work osisWork="AleppoCons">',
         f'<title>Códice de Alepo, texto consonantal: {escape(nome)}</title>',
         f'<description>{escape(col["nota"])}</description>',
         '<identifier type="OSIS">Bible.AleppoCons</identifier><refSystem>Bible</refSystem></work></header>',
         f'<div type="book" osisID="{livro}">']
    linha, aberto = None, None
    atual = ''
    def fecha():
        nonlocal atual
        if aberto:
            L.append(f'<verse osisID="{aberto}">{atual.strip()}</verse>')
        atual = ''
    i = 0
    while i < len(final):
        s, v = final[i], donos[i]
        if v != aberto:
            fecha()
            if v.split('.')[1] != cap:
                if cap:
                    L.append('</chapter>')
                cap = v.split('.')[1]
                L.append(f'<chapter osisID="{livro}.{cap}">')
            aberto = v
        if s['novo'] and atual and not atual.endswith(' '):
            atual += ' '
        if s['linha'] != linha:
            linha = s['linha']
            atual += f'<milestone type="line" n="{escape(linha)}"/>'
        if s['c'] == LACUNA:
            n = 1
            while i + n < len(final) and final[i + n]['c'] == LACUNA and donos[i + n] == v and final[i + n]['linha'] == linha:
                n += 1
            atual += f'<seg type="x-lacuna" subType="x-{n}">[{"." * n}]</seg>'
            i += n
            continue
        atual += f'<seg type="x-duvidosa">{s["c"]}</seg>' if s['duvida'] else s['c']
        i += 1
    fecha()
    L += ['</chapter>', '</div>', '</osisText>', '</osis>', '']
    xml = '\n'.join(L)
    ET.fromstring(xml.encode())
    return xml


# ---------- integridade ----------
def verificar():
    erros = []
    for col in colunas():
        nome = col['coluna']
        for leitor in 'AB':
            with open(P('leituras', nome, leitor + '.json'), encoding='utf-8') as f:
                meta = json.load(f)
            for k in ('leitor', 'versao', 'data', 'procedimento', 'imagem_hash'):
                if not meta.get(k):
                    erros.append(f'{nome}/{leitor}.json: falta "{k}"')
            with open(P('leituras', nome, leitor + '.txt'), 'rb') as f:
                if sha256(f.read()) != meta.get('sha256_leitura'):
                    erros.append(f'{nome}/{leitor}.txt mudou depois de registrada; leituras brutas não se editam')
        for caminho, gera in ((P('divergencias', nome + '.csv'), csv_divergencias), (P('saida', nome + '.osis.xml'), osis)):
            novo = gera(col)
            try:
                with open(caminho, encoding='utf-8', newline='') as f:
                    if f.read() != novo:
                        erros.append(f'{os.path.relpath(caminho, RAIZ)} difere do que os dados geram')
            except FileNotFoundError:
                erros.append(f'falta {os.path.relpath(caminho, RAIZ)}')
    if erros:
        raise SystemExit('FALHOU\n  ' + '\n  '.join(erros))
    print('OK: leituras íntegras, decisões completas, saídas reproduzidas byte a byte')


# ---------- teste cego ----------
def cego(imagem, pasta, semente=None):
    import random, secrets
    import cv2
    import numpy as np
    semente = semente or secrets.token_hex(16)
    R = random.Random(semente)
    im = cv2.imread(imagem)
    if im is None:
        raise SystemExit('imagem ilegível')
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    tinta = cv2.threshold(cv2.GaussianBlur(g, (3, 3), 0), 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    n, rot, st, _ = cv2.connectedComponentsWithStats(tinta)
    grandes = [i for i in range(1, n) if st[i][4] > 60]
    alt = float(np.median(sorted((st[i][3] for i in grandes), reverse=True)[:max(20, len(grandes) // 4)]))
    letras = [i for i in range(1, n) if .6 * alt < st[i][3] < 1.5 * alt and .15 * alt < st[i][2] < 1.4 * alt and st[i][4] > .08 * alt * alt]
    estreitas = [i for i in letras if st[i][2] < .6 * alt and st[i][3] > .75 * alt]
    R.shuffle(letras); R.shuffle(estreitas)
    mascara, chave, usadas = np.zeros_like(g), [], []
    longe = lambda i: all(abs(st[i][0] - st[j][0]) > 2 * alt or abs(st[i][1] - st[j][1]) > alt for j in usadas)
    def registra(tipo, i):
        x, y, w, h = (int(v) for v in st[i][:4])
        usadas.append(i)
        chave.append({'tipo': tipo, 'x': x, 'y': y, 'l': w, 'a': h})
    for i in estreitas:                      # vav vira yod: some a metade de baixo
        if sum(k['tipo'] == 'encurtada' for k in chave) >= R.choice((2, 3)): break
        if longe(i):
            m = (rot == i).astype(np.uint8) * 255
            m[:st[i][1] + int(st[i][3] * .55)] = 0
            mascara |= m; registra('encurtada', i)
    for i in letras:                         # letra apagada
        if sum(k['tipo'] == 'apagada' for k in chave) >= R.choice((2, 3)): break
        if longe(i):
            mascara |= (rot == i).astype(np.uint8) * 255; registra('apagada', i)
    mascara = cv2.dilate(mascara, np.ones((5, 5), np.uint8))
    falsos = 0                               # retoque sem mudança de letra, para o borrão não denunciar
    for i in letras:
        if falsos >= 4: break
        if longe(i):
            x, y, w, h = st[i][:4]
            caixa = np.zeros_like(g); caixa[y:y + h, x:x + w] = 255
            mascara |= cv2.bitwise_and(caixa, cv2.bitwise_not(cv2.dilate(tinta, np.ones((5, 5), np.uint8))))
            registra('retoque_neutro', i); falsos += 1
    fora = cv2.inpaint(im, mascara, 4, cv2.INPAINT_TELEA)
    os.makedirs(pasta, exist_ok=True)
    cv2.imwrite(os.path.join(pasta, 'alterada.png'), fora)
    dados = json.dumps({'semente': semente, 'alteracoes': sorted(chave, key=lambda k: (k['y'], k['x']))}, ensure_ascii=False, indent=1)
    gravar(os.path.join(pasta, 'gabarito.json'), dados)
    gravar(os.path.join(pasta, 'compromisso.txt'), sha256(dados.encode()) + '\n')
    print('publique compromisso.txt antes da leitura e gabarito.json só depois')


def limite(k, n, conf=.95):
    """Limite superior unilateral exato (Clopper-Pearson) para k erros em n."""
    from math import exp, lgamma, log
    if k >= n:
        return 1.0
    def acum(p):
        return sum(exp(lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) + i * log(p) + (n - i) * log(1 - p)) for i in range(k + 1))
    lo, hi = 1e-12, 1 - 1e-12
    for _ in range(100):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if acum(m) > 1 - conf else (lo, m)
    return hi


def medir(gabarito, respostas):
    with open(gabarito, encoding='utf-8') as f:
        ch = json.load(f)['alteracoes']
    resp = [(float(r['x']), float(r['y'])) for r in ler_csv(respostas)]
    dentro = lambda r, k: k['x'] - 12 <= r[0] <= k['x'] + k['l'] + 12 and k['y'] - 12 <= r[1] <= k['y'] + k['a'] + 12
    reais = [k for k in ch if k['tipo'] != 'retoque_neutro']
    for t in ('encurtada', 'apagada'):
        g = [k for k in reais if k['tipo'] == t]
        print(f'{t}: {sum(any(dentro(r, k) for r in resp) for k in g)} de {len(g)} detectadas')
    print('alarmes falsos:', sum(not any(dentro(r, k) for k in reais) for r in resp))
    perdidas = sum(not any(dentro(r, k) for r in resp) for k in reais)
    if reais:
        print(f'limite superior de 95% para a taxa de alterações não vistas: {limite(perdidas, len(reais)):.1%}')


def main(a):
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); return
    cmd, resto = a[0], a[1:]
    if cmd == 'controle':
        for l in sorted(trava()['sha256']): livro_controle(l)
        print('controle completo e conferido')
    elif cmd in ('comparar', 'montar'):
        cols = [c for c in colunas() if not resto or c['coluna'] == resto[0]]
        if not cols: raise SystemExit('coluna não registrada em colunas.csv')
        for c in cols:
            if cmd == 'comparar':
                t = csv_divergencias(c); gravar(P('divergencias', c['coluna'] + '.csv'), t)
                print(c['coluna'], t.count('\n') - 1, 'divergência(s)')
            else:
                gravar(P('saida', c['coluna'] + '.osis.xml'), osis(c)); print(c['coluna'], 'montada')
    elif cmd == 'verificar': verificar()
    elif cmd == 'cego': cego(*resto)
    elif cmd == 'medir': medir(*resto)
    else: raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
