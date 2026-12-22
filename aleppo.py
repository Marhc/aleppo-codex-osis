#!/usr/bin/env python3
"""Códice de Alepo: texto com vogais e acentos a partir das imagens.

Uso: python3 aleppo.py <comando> [argumentos]
  estado              mostra em que pé está cada coluna e o próximo passo
  novo COLUNA         cria os arquivos de uma coluna já registrada em colunas.csv
  registrar COLUNA A|B LEITOR VERSAO   sela uma leitura pronta (hash e metadados)
  gerar [COLUNA]      refaz divergências, páginas de revisão e textos OSIS
  verificar [--entradas]   confere integridade; sem a opção, refaz as saídas byte a byte
  controle            baixa todo o texto de controle, fixado por commit e SHA-256
  cego IMAGEM PASTA   cria imagem alterada e gabarito (requer opencv-python-headless)
  medir GABARITO RESPOSTAS   detecção no teste cego, com limite de 95%
  limite ERROS TOTAL  limite superior de 95% para uma taxa de erro
"""
import csv, datetime, difflib, hashlib, html, io, json, os, re, sys, unicodedata, urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

RAIZ = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(RAIZ, *a)
NS = '{http://www.bibletechnologies.net/2003/OSIS/namespace}'
LACUNA = '□'
sha256 = lambda b: hashlib.sha256(b).hexdigest()
CAMPOS = ['id', 'tipo', 'camadas', 'linha', 'contexto', 'A', 'B', 'controle']
NIVEL = ['rascunho', 'provisorio', 'revisto']

VOGAIS = {chr(x) for x in range(0x5B0, 0x5BC)} | set('\u05bc\u05c1\u05c2\u05c7')
ACENTOS = {chr(x) for x in range(0x591, 0x5AF)} | set('\u05bd\u05be\u05c0\u05c3\u05c4\u05c5')   # inclui os pontos extraordinários
FINAIS = '\u05be\u05c0\u05c3'                     # maqqef, paseq/legarmeh, sof pasuq
ATALHOS = {'-': '\u05be', '|': '\u05c0', ':': '\u05c3'}
# Sinais de mesma forma, que o Unicode separa pela função. Comparam-se pela forma.
FORMA = {'\u0599': '\u05a8', '\u059a': '\u05a4', '\u05ad': '\u0596', '\u05ae': '\u0598', '\u05ba': '\u05b9', '\u05c7': '\u05b8'}
ORDEM = '\u05c1\u05c2\u05bc'
GUTURAIS = 'אהחע'
SHEVAS = set('\u05b0\u05b1\u05b2\u05b3')


def ordenar(sinais):
    return ''.join(sorted(sinais, key=lambda c: (c in FINAIS and 3, ORDEM.index(c) if c in ORDEM else 3 if c in VOGAIS else 4, c)))


def grupo(s):
    return s['c'] + ordenar(s['s'])


def forma(sinais, camada=None):
    return frozenset(FORMA.get(x, x) for x in sinais if camada is None or x in camada)


def ler_sinais(texto, onde=''):
    """Texto hebraico -> [{c, s, novo, duvida}]. '?' = letra incerta, '~' = sinal incerto, [n] = perda."""
    out, novo = [], True
    for m in re.finditer(r'\[(\d+)\]|(\s+)|(.)', unicodedata.normalize('NFD', texto)):
        if m[1]:
            for _ in range(int(m[1])):
                out.append({'c': LACUNA, 's': set(), 'novo': novo, 'duvida': False})
                novo = False
            continue
        if m[2]:
            novo = True
            continue
        x = ATALHOS.get(m[3], m[3])
        if 'א' <= x <= 'ת':
            out.append({'c': x, 's': set(), 'novo': novo, 'duvida': False})
            novo = False
        elif x in '\u034f\u05bf':             # CGJ e rafe ficam fora do escopo
            continue
        elif out and (x in VOGAIS or x in ACENTOS):
            out[-1]['s'].add(x)
            if x in FINAIS:
                novo = True
        elif out and x in '?~':
            out[-1]['duvida'] = True
        else:
            raise SystemExit(f'{onde}: sinal não permitido U+{ord(x):04X}')
    return out


def ler_csv(caminho):
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding='utf-8-sig', newline='') as f:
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
    """[(osisID, sinais)] entre dois versículos do mesmo livro. Letras do ketiv; vogais do ketiv não existem."""
    if inicio.split('.')[0] != fim.split('.')[0]:
        raise SystemExit('uma coluna com dois livros deve ser registrada em duas partes')
    out, dentro = [], False
    for v in ET.fromstring(livro_controle(inicio.split('.')[0])).iter(NS + 'verse'):
        i = v.get('osisID')
        dentro = dentro or i == inicio
        if dentro:
            t = ''
            for e in v:   # filhos diretos: inclui o ketiv e exclui o qere, que fica dentro de <note>
                if e.tag == NS + 'w':
                    t += ' ' + (e.text or '').replace('/', '')
                elif e.get('type') in ('x-maqqef', 'x-paseq', 'x-sof-pasuq'):
                    t += {'x-maqqef': '-', 'x-paseq': '|', 'x-sof-pasuq': ':'}[e.get('type')]
            out.append((i, ler_sinais(t, i)))
        if i == fim:
            return out
    raise SystemExit(f'intervalo não encontrado no controle: {inicio}–{fim}')


# ---------- leituras e comparação ----------
def leitura(coluna, leitor):
    out = []
    with open(P('leituras', coluna, leitor + '.txt'), encoding='utf-8-sig') as f:
        for bruto in f.read().splitlines():
            if not bruto.strip() or bruto.startswith('#'):
                continue
            m = re.match(r'\s*(\d+)[\t .:)]+(.*)$', bruto)
            if not m:
                raise SystemExit(f'{coluna}/{leitor}: falta o número da linha em {bruto[:30]!r}')
            out += [dict(s, linha=m[1]) for s in ler_sinais(m[2], f'{coluna}/{leitor}, linha {m[1]}')]
    return out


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


def colunas():
    return ler_csv(P('colunas.csv'))


def pares(ops):
    """Índice de a -> índice de b, onde a letra é a mesma."""
    return {i1 + n: j1 + n for op, i1, i2, j1, _ in ops if op == 'equal' for n in range(i2 - i1)}


def preparar(col):
    A, B = leitura(col['coluna'], 'A'), leitura(col['coluna'], 'B')
    versos = controle(col['inicio'], col['fim'])
    C = [s for _, t in versos for s in t]
    dono = [i for i, t in versos for _ in t]
    let = lambda x: ''.join(s['c'] for s in x)
    ac = alinhar(let(A), let(C))
    # versículo cortado pela coluna sobra no controle; só se ignora se colunas.csv o declarar
    if col['parcial_inicio'] == '1' and ac and ac[0][0] in ('insert', 'replace'):
        n = ac[0][4] - (ac[0][2] - ac[0][1])
        C, dono = C[n:], dono[n:]
        ac = alinhar(let(A), let(C))
    if col['parcial_fim'] == '1' and ac and ac[-1][0] == 'insert':
        C, dono = C[:ac[-1][3]], dono[:ac[-1][3]]
        ac = alinhar(let(A), let(C))
    return A, B, C, dono, alinhar(let(A), let(B)), ac


def divergencias(col, dados=None):
    A, B, C, dono, ab, ac = dados or preparar(col)
    trechos = sorted((i1, i2) for ops in (ab, ac) for op, i1, i2, _, _ in ops if op != 'equal')
    juntos = []
    for i1, i2 in trechos:
        if juntos and i1 <= juntos[-1][1]:
            juntos[-1][1] = max(juntos[-1][1], i2)
        else:
            juntos.append([i1, i2])
    dentro = {i for i1, i2 in juntos for i in range(i1, i2)}
    pb, pc = pares(ab), pares(ac)
    itens = []
    for i1, i2 in juntos:
        (j1, j2), (k1, k2) = recorte(ab, i1, i2), recorte(ac, i1, i2)
        itens.append((i1, i2, A[i1:i2], B[j1:j2], C[k1:k2], ['consoantes']))
    for i, s in enumerate(A):
        if i in dentro:
            continue
        b, c = B[pb[i]], C[pc[i]]
        cam = [n for n, k in (('vogais', VOGAIS), ('acentos', ACENTOS)) if len({forma(x['s'], k) for x in (s, b, c)}) > 1]
        guarda = s['c'] in GUTURAIS and any(x['s'] & SHEVAS for x in (s, b, c))
        if cam or s['duvida'] or b['duvida'] or guarda:
            itens.append((i, i + 1, [s], [b], [c], cam))
    out = []
    for i1, i2, a, b, c, cam in sorted(itens, key=lambda x: x[:2]):
        ig = lambda x, y: [(s['c'], forma(s['s'])) for s in x] == [(s['c'], forma(s['s'])) for s in y]
        if a and all(s['c'] == LACUNA for s in a):
            tipo = 'lacuna'
        elif any(s['duvida'] for s in a + b):
            tipo = 'duvida'
        elif not ig(a, b):
            tipo = 'leitura'      # as duas leituras discordam
        elif not ig(a, c):
            tipo = 'variante?'    # concordam contra o controle
        else:
            tipo = 'conferir'     # sheva ou hataf em gutural: confere-se sempre
        g = lambda x: ''.join(grupo(s) for s in x)
        ini = i1
        while ini > 0 and not (ini < len(A) and A[ini]['novo']):
            ini -= 1
        fim = max(i2, ini + 1)
        while fim < len(A) and not A[fim]['novo']:
            fim += 1
        ctx = g(A[ini:i1]) + '[' + g(a) + ']' + g(A[i2:fim])
        lin = A[min(i1, len(A) - 1)]['linha']
        chave = '|'.join([col['coluna'], lin, str(i1), g(a), g(b), g(c), tipo])
        out.append({'id': sha256(chave.encode())[:10], 'tipo': tipo, 'camadas': ' '.join(cam), 'linha': lin, 'contexto': ctx,
                    'A': g(a), 'B': g(b), 'controle': g(c), '_i': (i1, i2)})
    return out


def csv_divergencias(div):
    s = io.StringIO()
    w = csv.DictWriter(s, CAMPOS, extrasaction='ignore', lineterminator='\n')
    w.writeheader()
    w.writerows(div)
    return s.getvalue()


# ---------- decisões ----------
def decisoes(nome):
    """{id: {revisor: decisão}}; cada revisor tem seu próprio arquivo decisoes/COLUNA/REVISOR.csv."""
    pasta, out = P('decisoes', nome), {}
    for arq in sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []:
        if arq.endswith('.csv'):
            for d in ler_csv(os.path.join(pasta, arq)):
                r = arq[:-4]
                if r in out.setdefault(d['id'], {}):
                    raise SystemExit(f'{nome}/{arq}: decisão repetida {d["id"]}')
                t = d['decisao'].strip()
                if not t:
                    raise SystemExit(f'{nome}/{arq}: decisão vazia em {d["id"]}; use ∅ para "nenhuma letra"')
                out[d['id']][r] = [] if t == '∅' else ler_sinais(t, f'{nome}/{arq}, {d["id"]}')
    return out


def resolver(col):
    """Aplica as decisões. Devolve sinais finais, donos dos versículos, nível e pendências."""
    dados = preparar(col)
    A, B, C, dono, ab, ac = dados
    div, dec = divergencias(col, dados), decisoes(col['coluna'])
    orfas = set(dec) - {d['id'] for d in div}
    if orfas:
        raise SystemExit(f'{col["coluna"]}: decisões sem divergência correspondente: {", ".join(sorted(orfas))}')
    igual = lambda x, y: [(s['c'], s['s'], s['duvida']) for s in x] == [(s['c'], s['s'], s['duvida']) for s in y]
    final, pos, nivel, pend = [], 0, 2 if div else 0, []
    for d in div:
        i1, i2 = d['_i']
        final += A[pos:i1]
        pos, velho = i2, A[i1:i2]
        if d['tipo'] == 'lacuna':                      # nunca se preenche com o controle
            final += velho
            continue
        votos = dict(dec.get(d['id'], {}))
        desempate = votos.pop('desempate', None)
        v = list(votos.values())
        if desempate is not None and len(v) >= 2:
            n, novo = 2, desempate
        elif len(v) >= 2 and all(igual(x, v[0]) for x in v):
            n, novo = 2, v[0]
        elif len(v) >= 2:
            n, novo = 0, [dict(s, duvida=True) for s in velho]
            pend.append((d['id'], 'revisores discordam: falta desempate.csv'))
        elif v:
            n, novo = 1, v[0]
            pend.append((d['id'], 'falta o segundo revisor'))
        else:                                          # sem decisão, fica a leitura A, marcada como incerta
            n, novo = 0, velho if d['tipo'] == 'conferir' else [dict(s, duvida=True) for s in velho]
            pend.append((d['id'], 'sem revisão'))
        nivel = min(nivel, n)
        for k, s in enumerate(novo):
            base = velho[k] if k < len(velho) else {'novo': False, 'linha': d['linha']}
            final.append(dict(s, linha=base['linha'], novo=base['novo']))
        if len(novo) < len(velho) and any(s['novo'] for s in velho[len(novo):]) and pos < len(A):
            A[pos] = dict(A[pos], novo=True)
    final += A[pos:]
    f, c = ''.join(s['c'] for s in final), ''.join(s['c'] for s in C)
    mapa, donos, verso = {}, [], dono[0]
    for op, i1, i2, j1, j2 in alinhar(f, c):
        if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
            for n in range(i2 - i1):
                mapa[i1 + n] = j1 + n
    for i, s in enumerate(final):
        if i in mapa:
            verso = dono[mapa[i]]
            # mesma forma, função diferente (pashta/qadma, yetiv/mahpakh...): vale o código do controle
            for x in C[mapa[i]]['s']:
                for y in list(s['s']):
                    if x != y and FORMA.get(x, x) == FORMA.get(y, y) and x not in s['s']:
                        s['s'] = (s['s'] - {y}) | {x}
        donos.append(verso)
    return final, donos, NIVEL[nivel], pend


# ---------- OSIS ----------
def osis(col, camada, res=None):
    final, donos, nivel, _ = res or resolver(col)
    ver = {'consoantes': set(), 'vogais': VOGAIS, 'completo': VOGAIS | ACENTOS}[camada]
    livro, cap = donos[0].split('.')[0], None
    obra = 'AleppoImg'
    L = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace">',
         f'<osisText osisIDWork="{obra}" osisRefWork="Bible" xml:lang="he">',
         f'<header><work osisWork="{obra}">',
         f'<title>Códice de Alepo: {escape(col["coluna"])} ({camada})</title>',
         f'<description>Nível: {nivel}. {escape(col["nota"])}</description>',
         f'<identifier type="OSIS">Bible.{obra}</identifier><refSystem>Bible</refSystem></work></header>',
         f'<div type="book" osisID="{livro}">']
    aberto, linha, texto, i = None, None, '', 0
    def fecha():
        if aberto:
            L.append(f'<verse osisID="{aberto}">{texto.strip()}</verse>')
    while i < len(final):
        k = i + 1
        while k < len(final) and not final[k]['novo'] and donos[k] == donos[i]:
            k += 1
        if donos[i] != aberto:
            fecha()
            texto, aberto = '', donos[i]
            if aberto.split('.')[1] != cap:
                if cap:
                    L.append('</chapter>')
                cap = aberto.split('.')[1]
                L.append(f'<chapter osisID="{livro}.{cap}">')
        p, dentro = '', ''
        for s in final[i:k]:
            if s['linha'] != linha:
                linha = s['linha']
                marco = f'<milestone type="line" n="{escape(linha)}"/>'
                if dentro:
                    dentro += marco
                else:
                    p += marco
            dentro += LACUNA if s['c'] == LACUNA else s['c'] + ordenar(s['s'] & ver)
        dentro = re.sub(LACUNA + '+', lambda m: f'<seg type="x-lacuna" subType="x-{len(m[0])}">[{"." * len(m[0])}]</seg>', dentro)
        if any(s['duvida'] for s in final[i:k]):
            dentro = f'<seg type="x-duvidosa">{dentro}</seg>'
        if texto and not (texto.endswith('\u05be') or texto.endswith('\u05be</seg>')):
            texto += ' '
        texto += p + dentro
        i = k
    fecha()
    L += ['</chapter>', '</div>', '</osisText>', '</osis>', '']
    xml = '\n'.join(L)
    ET.fromstring(xml.encode())
    return xml


# ---------- página de revisão ----------
def pagina(col, div):
    itens = []
    for d in div:
        if d['tipo'] == 'lacuna':
            continue
        # opções sem dizer de quem são, em ordem que não denuncia a origem
        ops = sorted({d['A'] or '∅', d['B'] or '∅', d['controle'] or '∅'}, key=lambda o: sha256((d['id'] + o).encode()))
        itens.append({'id': d['id'], 'linha': d['linha'], 'contexto': re.sub(r'\[.*\]', '[ ]', d['contexto']) , 'opcoes': ops})
    dados = {'coluna': col['coluna'], 'url': col['imagem_url'], 'hash': col['imagem_hash'], 'regiao': [int(col[k]) for k in ('x', 'y', 'l', 'a')],
             'linhas': [int(col['linha_ini']), int(col['linha_fim'])], 'largura': int(col['largura']), 'itens': itens}
    with open(P('revisao.modelo.html'), encoding='utf-8') as f:
        t = f.read()
    return t.replace('__TITULO__', html.escape(col['coluna'])).replace('__DADOS__', json.dumps(dados, ensure_ascii=False).replace('</', '<\\/'))


def saidas(col):
    div = divergencias(col)
    yield P('divergencias', col['coluna'] + '.csv'), csv_divergencias(div)
    yield P('revisao', col['coluna'] + '.html'), pagina(col, div)
    res = resolver(col)
    for cam in ('consoantes', 'vogais', 'completo'):
        yield P('saida', cam, col['coluna'] + '.osis.xml'), osis(col, cam, res)


def pronta(col):
    return all(os.path.exists(P('leituras', col['coluna'], x)) for x in ('A.txt', 'B.txt', 'A.json', 'B.json'))


# ---------- comandos ----------
def entradas(col):
    erros, nome, metas = [], col['coluna'], []
    for k in ('x', 'y', 'l', 'a', 'largura', 'linha_ini', 'linha_fim'):
        if not col[k].isdigit():
            erros.append(f'colunas.csv, {nome}: "{k}" deve ser número inteiro')
    for leitor in 'AB':
        with open(P('leituras', nome, leitor + '.json'), encoding='utf-8') as f:
            m = json.load(f)
        metas.append(m)
        erros += [f'{nome}/{leitor}.json: falta "{k}"' for k in ('leitor', 'versao', 'data', 'instrucao', 'imagem_hash') if not m.get(k)]
        if m.get('imagem_hash') != col['imagem_hash']:
            erros.append(f'{nome}/{leitor}: lida de outra imagem')
        with open(P('leituras', nome, leitor + '.txt'), 'rb') as f:
            if sha256(f.read()) != m.get('sha256_leitura'):
                erros.append(f'{nome}/{leitor}.txt mudou depois de selada; leituras brutas não se editam')
    if (metas[0].get('leitor'), metas[0].get('versao')) == (metas[1].get('leitor'), metas[1].get('versao')):
        erros.append(f'{nome}: A e B têm o mesmo leitor')
    return erros


def verificar(so_entradas=False):
    erros = []
    for col in filter(pronta, colunas()):
        e = entradas(col)
        erros += e
        if e:
            continue
        for caminho, novo in saidas(col):   # roda sempre: acusa decisões inválidas
            if so_entradas:
                continue
            rel = os.path.relpath(caminho, RAIZ)
            if not os.path.exists(caminho):
                erros.append(f'falta {rel}; rode "gerar"')
            else:
                with open(caminho, encoding='utf-8', newline='') as f:
                    if f.read() != novo:
                        erros.append(f'{rel} difere do que os dados geram; rode "gerar"')
    if erros:
        raise SystemExit('FALHOU\n  ' + '\n  '.join(erros))
    print('OK: entradas íntegras' + ('' if so_entradas else '; saídas reproduzidas byte a byte'))


def gerar(quais):
    for col in quais:
        if not pronta(col):
            print(f'{col["coluna"]}: faltam leituras'); continue
        for caminho, texto in saidas(col):
            gravar(caminho, texto)
        r = resolver(col)
        print(f'{col["coluna"]}: {r[2]}, {len(r[3])} pendência(s)')


def estado():
    for col in colunas():
        n = col['coluna']
        falta = [x for x in ('A.txt', 'B.txt') if not os.path.exists(P('leituras', n, x)) or not os.path.getsize(P('leituras', n, x))]
        sel = [x for x in ('A.json', 'B.json') if not os.path.exists(P('leituras', n, x))]
        if falta: print(f'{n}: escreva {" e ".join(falta)} com prompts/leitura.md')
        elif sel: print(f'{n}: sele as leituras com "registrar"')
        else:
            _, _, nivel, pend = resolver(col)
            print(f'{n}: {nivel}' + (f'; {len(pend)} pendência(s): abra revisao/{n}.html' if pend else '; nada pendente'))


def novo(nome):
    if nome not in {c['coluna'] for c in colunas()}:
        raise SystemExit('registre a coluna em colunas.csv primeiro')
    for l in 'AB':
        if not os.path.exists(P('leituras', nome, l + '.txt')):
            gravar(P('leituras', nome, l + '.txt'), '')
    os.makedirs(P('decisoes', nome), exist_ok=True)
    print(f'criados leituras/{nome}/A.txt e B.txt; siga prompts/leitura.md')


def registrar(nome, letra, leitor, versao):
    col = next((c for c in colunas() if c['coluna'] == nome), None)
    if not col or letra not in ('A', 'B'):
        raise SystemExit('uso: registrar COLUNA A|B LEITOR VERSAO')
    if not leitura(nome, letra):
        raise SystemExit('a leitura está vazia')
    if os.path.exists(P('leituras', nome, letra + '.json')):
        raise SystemExit('leitura já selada; não se altera')
    with open(P('leituras', nome, letra + '.txt'), 'rb') as f, open(P('prompts', 'leitura.md'), 'rb') as g:
        meta = {'leitor': leitor, 'versao': versao, 'data': datetime.date.today().isoformat(),
                'instrucao': 'prompts/leitura.md sha256:' + sha256(g.read()), 'imagem_hash': col['imagem_hash'], 'sha256_leitura': sha256(f.read())}
    gravar(P('leituras', nome, letra + '.json'), json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
    print('selada')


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
    pontos = [i for i in range(1, n) if .06 * alt < st[i][2] < .5 * alt and .06 * alt < st[i][3] < .4 * alt and .006 * alt * alt < st[i][4] < .08 * alt * alt]
    R.shuffle(pontos)
    alvo = R.choice((4, 5, 6))
    for i in pontos:                         # ponto ou traço de vogal/acento apagado
        if sum(k['tipo'] == 'sinal' for k in chave) >= alvo: break
        if longe(i):
            mascara |= (rot == i).astype(np.uint8) * 255; registra('sinal', i)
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
    for t in ('encurtada', 'apagada', 'sinal'):
        g = [k for k in reais if k['tipo'] == t]
        print(f'{t}: {sum(any(dentro(r, k) for r in resp) for k in g)} de {len(g)} detectadas')
    print('alarmes falsos:', sum(not any(dentro(r, k) for k in reais) for r in resp))
    perdidas = sum(not any(dentro(r, k) for r in resp) for k in reais)
    if reais:
        print(f'limite superior de 95% para a taxa de alterações não vistas: {limite(perdidas, len(reais)):.1%}')


def main(a):
    if not a or a[0] in ('-h', '--help'):
        print(__doc__)
        return
    cmd, r = a[0], a[1:]
    if cmd == 'gerar':
        q = [c for c in colunas() if not r or c['coluna'] == r[0]]
        if not q:
            raise SystemExit('coluna não registrada em colunas.csv')
        gerar(q)
    elif cmd == 'verificar': verificar('--entradas' in r)
    elif cmd == 'estado': estado()
    elif cmd == 'novo' and len(r) == 1: novo(*r)
    elif cmd == 'registrar' and len(r) == 4: registrar(*r)
    elif cmd == 'controle':
        total = 0
        for l in sorted(trava()['sha256']):
            ids = [v.get('osisID') for v in ET.fromstring(livro_controle(l)).iter(NS + 'verse')]
            total += len(controle(ids[0], ids[-1]))
        print(f'controle completo, conferido e legível: {total} versículos')
    elif cmd == 'cego' and len(r) == 2: cego(*r)
    elif cmd == 'medir' and len(r) == 2: medir(*r)
    elif cmd == 'limite' and len(r) == 2: print(f'{limite(int(r[0]), int(r[1])):.4%}')
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
