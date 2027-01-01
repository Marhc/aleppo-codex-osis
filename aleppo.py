#!/usr/bin/env python3
"""Códice de Alepo: texto com vogais e acentos a partir das imagens.

Uso: python3 aleppo.py <comando> [argumentos]
  estado              mostra em que pé está cada coluna e o próximo passo
  novo COLUNA         cria os arquivos de uma coluna já registrada em colunas.csv
  registrar COLUNA PARTE LEITOR VERSAO   sela uma leitura pronta (hash e metadados);
                      PARTE é A, B, A-margem ou B-margem
  gerar [COLUNA]      refaz divergências, páginas de revisão e textos OSIS
  verificar [--entradas]   confere integridade; sem a opção, refaz as saídas byte a byte
  ler COLUNA PARTE LEITOR   lê a foto com um leitor de leitores/ (API ou programa) e sela o resultado
  triagem             mostra o que cada arranjo já provou e o que ainda pede revisão de todos os pontos
  controle [TEXTO]    baixa e confere um texto de textos/ (padrão: o do arranjo padrao)
  texto NOME FORMATO ENDERECO LIVRO...   registra outro texto (osis ou linhas), com o SHA-256 de cada livro;
                      ENDERECO é uma URL ou um caminho no repositório, com {livro} no lugar do nome
  examinar COLUNA     manda ao examinador do arranjo os pontos que a triagem não resolveu
  fila exame          colunas já lidas que esperam exame, na ordem de colunas.csv
  prontos             livros lidos por programa que já podem ir a revisão, um JSON por linha
  primeira LIVRO [PÁGINAS] escreve revisao/primeira/LIVRO.html, a página da primeira revisão, que é só do proprietário; PÁGINAS: só estas do PDF, como 489,491-494
  omissoes LIVRO      trechos que o controle tem e o texto pronto não, sem aviso, para olhar na foto
  diferencas LIVRO    palavras do texto pronto com letra ou vogal diferente do controle, para a conferência gramatical
  segunda LIVRO       escreve a issue que chama um segundo revisor para o livro, em JSON
  importar ARQUIVO LOGIN [--conferir]   grava em decisoes/ o resultado de uma página de revisao/livros/; LOGIN é a conta do
                      GitHub que publicou o comentário, e não algo que o texto diga; com --conferir, não grava;
                      com --reexame, são as respostas do primeiro revisor aos pontos em que a maioria discorda dele
  reexame LIVRO       lista esses pontos, no texto de uma issue
  livro LIVRO         refaz só os textos de um livro
  notas LIVRO         notas da publicação de um livro, em português e inglês
  edicao LIVRO N PASTA   arquivos do livro com a citação da versão N no cabeçalho, e a citação para as notas
  situacao LIVRO      nível do livro, nas duas línguas
  formas TEXTO        refaz a lista de palavras de um texto de controle, usada na triagem
  cego IMAGEM PASTA   cria imagem alterada e gabarito (requer opencv-python-headless)
  medir GABARITO RESPOSTAS   detecção no teste cego, com limite de 95%
  limite ERROS TOTAL  limite superior de 95% para uma taxa de erro
"""
import collections, csv, datetime, difflib, hashlib, html, io, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

RAIZ = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(RAIZ, *a)
NS = '{http://www.bibletechnologies.net/2003/OSIS/namespace}'
LACUNA = '□'
sha256 = lambda b: hashlib.sha256(b).hexdigest()
CAMPOS = ['id', 'tipo', 'camadas', 'linha', 'contexto', 'A', 'B', 'controle', 'classe', 'triagem']
NIVEL = ['rascunho', 'automatico', 'triado', 'provisorio', 'revisto']

VOGAIS = {chr(x) for x in range(0x5B0, 0x5BC)} | set('\u05bc\u05c1\u05c2\u05c7')
ACENTOS = {chr(x) for x in range(0x591, 0x5AF)} | set('\u05bd\u05be\u05c0\u05c3\u05c4\u05c5')   # inclui os pontos extraordinários
FINAIS = '\u05be\u05c0\u05c3'                     # maqqef, paseq/legarmeh, sof pasuq
ATALHOS = {'-': '\u05be', '|': '\u05c0', ':': '\u05c3'}
# Sinais de mesma forma, que o Unicode separa pela função. Comparam-se pela forma.
FORMA = {'\u05bd': '\u05a5',           # gaʿya e silluq como merkha
         '\u0599': '\u05a8', '\u059a': '\u05a4', '\u05ad': '\u0596', '\u05ae': '\u0598', '\u059d': '\u059c', '\u05a2': '\u05aa', '\u05ba': '\u05b9', '\u05c7': '\u05b8'}
ORDEM = '\u05c1\u05c2\u05bc'
GUTURAIS = 'אהחע'
SEM_NOTA, ILEGIVEL, NAO_LIDO = 'sem nota', 'ilegível', 'não se lê'
AVISO_CONTINUA = ('A divisão de palavras, o maqqef e o paseq são do controle, não lidos no manuscrito. ',
                  'A divisão de palavras, o maqqef e o paseq são do controle, salvo onde a foto mostrou outra coisa. ')
AVISO_SOF = ('O sof pasuq não foi transcrito. ', 'O sof pasuq foi lido na foto, por uma pessoa ou por um classificador. ')
AVISO_MARGEM = 'Da margem, só se conferiram os lugares em que o controle tem qere. '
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


# ---------- arranjos e textos ----------
def ficha(pasta, nome):
    """Uma ficha de arranjos/, textos/ ou leitores/."""
    p = P(pasta, nome + '.json')
    if not re.fullmatch(r'[\w.-]+', nome) or not os.path.exists(p):
        raise SystemExit(f'não existe {pasta}/{nome}.json')
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def arranjo(col=None):
    nome = (col or {}).get('arranjo') or 'padrao'
    a = ficha('arranjos', nome)
    t = a.get('triagem')
    if t and not (0 < t['limite'] <= .2 and .05 <= t['amostra'] <= 1 and t['semente']):
        raise SystemExit(f'arranjos/{nome}.json: a triagem pede limite até 0.2, amostra de pelo menos 0.05 e uma semente')
    return a


def trava(texto=None):
    return ficha('textos', texto or arranjo()['controle'])


def abrir(pedido, limite):
    """urlopen que insiste: a Wikimedia limita quem baixa muitas páginas seguidas, e às vezes um servidor falha por um instante."""
    import random
    for vez in range(9):
        try:
            return urllib.request.urlopen(pedido, timeout=limite)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or vez == 8:
                raise
            pede = (e.headers or {}).get('Retry-After') or ''
            espera = int(pede) if pede.isdigit() else 0
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if vez == 8:
                raise
            espera = 0
        time.sleep(min(600, max(espera, 5 * 2 ** vez)) * random.uniform(1, 1.4))


def buscar(t, livro):
    lugar = t['url'].format(commit=t.get('commit', ''), livro=t.get('arquivos', {}).get(livro, [livro])[0])
    if '://' in lugar:
        with abrir(lugar, 60) as r:
            return r.read()
    with open(P(lugar), 'rb') as f:
        return f.read()


# versículos dos textos de comparação que Alepo não traz: na foto, a linha seguinte à do anterior já é a do posterior. Não é folha perdida
OMITIDOS = {'Josh': ('21:36–37', ('Josh.21.36', 'Josh.21.37'))}


def livro_controle(livro, texto=None):
    """Um livro de um texto registrado, conferido pelo SHA-256 e sempre em OSIS."""
    texto = texto or arranjo()['controle']
    t = trava(texto)
    if livro not in t['sha256']:
        raise SystemExit(f'livro desconhecido em textos/{texto}.json: {livro}')
    if '://' in t['url']:
        destino = P('.cache', texto, livro)
        if not os.path.exists(destino):
            dados = buscar(t, livro)
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with open(destino, 'wb') as f:
                f.write(dados)
        with open(destino, 'rb') as f:
            dados = f.read()
    else:
        dados = buscar(t, livro)
    if sha256(dados) != t['sha256'][livro]:
        raise SystemExit(f'{texto}/{livro}: SHA-256 não confere; se o texto vem da internet, apague .cache e tente de novo')
    if t.get('formato') == 'mam-json':
        dados = mam_em_osis(dados, livro, t['arquivos'][livro][1])
    elif t.get('formato') == 'linhas':
        dados = linhas_em_osis(dados, livro)
    for v in OMITIDOS.get(livro, ('', ()))[1]:
        dados = re.sub(rf'<verse osisID="{v}">.*?</verse>\s*'.encode() if isinstance(dados, bytes) else rf'<verse osisID="{v}">.*?</verse>\s*', b'' if isinstance(dados, bytes) else '', dados, flags=re.S)
    return dados


def mam_em_osis(dados, livro, parte):
    """JSON do MAM-parsed-plus e do near-Aleppo. Lê só os campos de texto; um modelo desconhecido é erro, nunca palpite."""
    def ler(x):
        if isinstance(x, str):
            return re.sub('[\u034f\u05af\u05bf\u05c6\ufb1e{}|]', '', x)
        if isinstance(x, list):
            return ''.join(map(ler, x))
        n, p = x['tmpl_name'], x.get('tmpl_params', {})
        if n.startswith('נוסח') or n.startswith('הערה-2') or n in ('מ:הערה-2', 'מ:קו״כ-אם-2', 'מ:אות-מיוחדת-במילה', 'מ:אות תלויה', 'מ:אות-ג', 'מ:אות-ק'):
            return ler(p['1'])
        if n in ('סס', 'ססס', 'פפ', 'פפפ', 'מ:ששש', 'ר0', 'ר1', 'ר2', 'ר3'):
            return ' '
        if n in ('כו״ק', 'קו״כ', 'מ:כו״ק מיוחד'):
            return ' {' + letras(ler(p['1'])) + '|' + ler(p['2']) + '} '
        if n in ('כתיב ולא קרי', 'קרי ולא כתיב'):
            return ' {' + letras(ler(p['2'])) + '|} ' if n[0] == 'כ' else ' {|' + ler(p['2']) + '} '
        if n == 'מ:קמץ':                                    # qamats qatan e gadol: no manuscrito o sinal é um só
            return ler(p['ס'])
        if n in ('מ:דחי', 'מ:צינור', 'מ:סילוק לפני געיה', 'מ:נו״ן הפוכה'):      # o segundo campo repete o acento na sílaba tônica
            return ler(p['1'])
        if n in ('ש', 'מ:לגרמיה-2', 'מ:פסק'):
            return ''
        if n == 'מ:מקף אפור':
            return '\u05be'
        if n in ('רווח בלי ניקוד', 'ניקוד בלי אות', 'ניקוד בלי אות ובלי רווח'):
            return ''
        raise SystemExit(f'{livro}: modelo desconhecido no JSON: {n}')
    out = [f'{livro}.{c}.{v} {ler(cel[2])}' for b in json.loads(dados)['book39s'] if parte is None or b['sub_book_name'] == parte
           for c, vs in b['chapters'].items() for v, cel in vs.items()]
    return linhas_em_osis('\n'.join(out).encode(), livro)


def linhas_em_osis(dados, livro):
    """Formato simples: um versículo por linha, "Jer.1.5 texto". {ketiv|qere}; {|qere} lê-se sem estar escrito; {ketiv|} não se lê."""
    def pedacos(t, tipo=''):
        for x in re.split('([-\u05be|\u05c0:\u05c3]|\\s+)', t):
            y = {'-': 'maqqef', '\u05be': 'maqqef', '|': 'paseq', '\u05c0': 'paseq', ':': 'sof-pasuq', '\u05c3': 'sof-pasuq'}.get(x)
            if y:
                yield f'<seg type="x-{y}">{x}</seg>'
            elif x.strip():
                yield f'<w{tipo}>{escape(x)}</w>'
    out = []
    for n, bruto in enumerate(dados.decode('utf-8-sig').splitlines(), 1):
        if not bruto.strip() or bruto.startswith('#'):
            continue
        m = re.match(r'(\w+\.\d+\.\d+)\s+(.+)$', bruto.strip())
        if not m or m[1].split('.')[0] != livro:
            raise SystemExit(f'{livro}, linha {n}: esperado "{livro}.1.1 texto"')
        x = ''
        for i, p in enumerate(re.split(r'(\{[^{}|]*\|[^{}]*\})', m[2])):
            if i % 2:
                k, q = p[1:-1].split('|', 1)
                x += ''.join(pedacos(k, ' type="x-ketiv"')) + '<note type="variant"><rdg type="x-qere">' + ''.join(pedacos(q)) + '</rdg></note>'
            else:
                x += ''.join(pedacos(p))
        out.append(f'<verse osisID="{m[1]}">{x}</verse>')
    return (f'<osis xmlns="{NS[1:-1]}">' + ''.join(out) + '</osis>').encode()


def registrar_texto(nome, formato, endereco, *livros):
    if formato not in ('osis', 'linhas') or '{livro}' not in endereco or not livros:
        raise SystemExit('uso: texto NOME osis|linhas ENDERECO_COM_{livro} LIVRO...')
    if os.path.exists(P('textos', nome + '.json')):
        raise SystemExit(f'textos/{nome}.json já existe; um texto registrado não muda, use outro nome')
    t = {'nome': nome, 'licenca': 'PREENCHER', 'formato': formato, 'url': endereco}
    t['sha256'] = {l: sha256(buscar(t, l)) for l in livros}
    gravar(P('textos', nome + '.json'), json.dumps(t, ensure_ascii=False, indent=1) + '\n')
    print(f'criado textos/{nome}.json; preencha a licença e confira com "controle {nome}"')


def letras(t):
    return ''.join(x for x in t if 'א' <= x <= 'ת')


def qere_do_controle(nota):
    """Letras do qere em uma <note>, ou None se a nota for de outro assunto."""
    for r in nota.iter(NS + 'rdg'):
        if r.get('type') == 'x-qere':
            return ' '.join(letras(w.text or '') for w in r.iter(NS + 'w')) or NAO_LIDO
    return None


def controle(inicio, fim, qeres=None, texto=None):
    """[(osisID, sinais)] entre dois versículos do mesmo livro.

    Letras do ketiv. O controle digital não lhe dá vogais, mas nos códices elas estão ali e são as do qere:
    por isso as do qere vão para as letras iguais. Em qeres, acrescenta (início, fim, qere) contados em letras."""
    if inicio.split('.')[0] != fim.split('.')[0]:
        raise SystemExit('uma coluna com dois livros deve ser registrada em duas partes')
    out, dentro, n = [], False, 0          # n: letras já passadas
    for v in ET.fromstring(livro_controle(inicio.split('.')[0], texto)).iter(NS + 'verse'):
        i = v.get('osisID')
        dentro = dentro or i == inicio
        if dentro:
            base, veste = n, []
            t, k = '', None                # k: onde começa o ketiv que espera seu qere
            for e in v:   # filhos diretos: inclui o ketiv e exclui o qere, que fica dentro de <note>
                if e.tag == NS + 'w':
                    if e.get('type') != 'x-ketiv':
                        k = None
                    elif k is None:
                        k = n
                    t += ' ' + ''.join(e.itertext()).replace('/', '')
                    n += len(letras(''.join(e.itertext())))
                elif e.tag == NS + 'note' and qere_do_controle(e):
                    if qeres is not None:
                        qeres.append((n if k is None else k, n, qere_do_controle(e)))   # início = fim: qere sem ketiv
                    if k is not None:
                        rdg = next(x for x in e.iter(NS + 'rdg') if x.get('type') == 'x-qere')
                        veste.append((k - base, n - base, ler_sinais(' '.join((x.text or '').replace('/', '') for x in rdg if x.text != '׀'), i)))
                    k = None
                elif e.get('type') in ('x-maqqef', 'x-paseq', 'x-sof-pasuq'):
                    t += {'x-maqqef': '-', 'x-paseq': '|', 'x-sof-pasuq': ':'}[e.get('type')]
            S = ler_sinais(t, i)
            for a, b, q in veste:
                for x, y in pares(alinhar(''.join(s['c'] for s in S[a:b]), ''.join(s['c'] for s in q))).items():
                    S[a + x]['s'] |= q[y]['s'] - set(FINAIS)
            out.append((i, S))
        if i == fim:
            return out
    raise SystemExit(f'intervalo não encontrado no controle: {inicio}–{fim}')


# ---------- leituras e comparação ----------
def releituras(coluna):
    """{linha: registro} de releituras.csv: linhas de tinta gasta que os dois leitores não conseguiram ler e uma IA geral leu na foto com o
    contraste tratado, com o texto de comparação à vista. Valem no lugar das duas leituras, que ficam como estavam em leituras/."""
    return {x['linha']: x for x in ler_csv(P('releituras.csv')) if x['coluna'] == coluna}


def leitura(coluna, leitor):
    out, outra = [], releituras(coluna)
    with open(P('leituras', coluna, leitor + '.txt'), encoding='utf-8-sig') as f:
        for bruto in f.read().splitlines():
            if not bruto.strip() or bruto.startswith('#'):
                continue
            m = re.match(r'\s*(\d+)[\t .:)]+(.*)$', bruto)
            if not m:
                raise SystemExit(f'{coluna}/{leitor}: falta o número da linha em {bruto[:30]!r}')
            x = outra.get(m[1])
            out += [dict(s, linha=m[1]) for s in ler_sinais(x['texto'] if x else m[2], f'{coluna}/{leitor}, linha {m[1]}')]
    return out


def continua(coluna, leitor):
    """O leitor automático não separa palavras nem escreve maqqef, paseq e sof pasuq; o selo da leitura diz isso."""
    p = P('leituras', coluna, leitor + '.json')
    if not os.path.exists(p):
        return False
    with open(p, encoding='utf-8') as f:
        return bool(json.load(f).get('escrita_continua'))


def valor_qere(texto, onde=''):
    """Letras do qere (com ? nas incertas) ou uma das três expressões fixas."""
    t = ' '.join(texto.split()).replace('ilegivel', ILEGIVEL).replace('nao se le', NAO_LIDO)
    if t in (SEM_NOTA, ILEGIVEL, NAO_LIDO):
        return t
    t = t.replace('-', ' ').replace('\u05be', ' ')
    if not t or not all('א' <= x <= 'ת' or x in ' ?' for x in t):
        raise SystemExit(f'{onde}: qere inválido {texto!r}; use só letras, "{SEM_NOTA}", "{ILEGIVEL}" ou "{NAO_LIDO}"')
    return t


def palavras(S):
    """[(início, fim)] de cada palavra; o maqqef separa."""
    ini = [i for i, s in enumerate(S) if s['novo'] or not i]
    return list(zip(ini, ini[1:] + [len(S)]))


def margem(coluna, leitor, S):
    """Notas de qere lidas na margem: {(início em S, é acréscimo): (nº de palavras, qere)}; None se ninguém leu a margem.

    Linhas:  5 בנו = בניו    5 בנו#2 = בניו (segunda ocorrência)    5 +בנו = פרת (lê-se a mais, depois da palavra)
             8 אצורך = יתיר ו (letra a mais: o qere é a palavra sem ela)
             nenhuma         (a margem foi lida e não traz qere)"""
    p = P('leituras', coluna, leitor + '-margem.txt')
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8-sig') as f:
        linhas = [x.strip() for x in f.read().splitlines() if x.strip() and not x.startswith('#')]
    if not linhas:
        return None
    if linhas == ['nenhuma']:
        return {}
    out, ps = {}, palavras(S)
    for x in linhas:
        onde = f'{coluna}/{leitor}-margem: {x!r}'
        m = re.match(r'(\d+)\s+(\+?)([^=#]+?)(?:#(\d+))?\s*=\s*(.+)$', x)
        if not m:
            raise SystemExit(f'{onde}: formato esperado "LINHA PALAVRA = QERE"')
        alvo = letras(m[3])
        n = len(m[3].replace('-', ' ').replace('\u05be', ' ').split())
        achados = [a for i, (a, _) in enumerate(ps) if S[a]['linha'] == m[1] and i + n <= len(ps)
                   and ''.join(s['c'] for s in S[a:ps[i + n - 1][1]]) == alvo]
        if not achados or len(achados) > 1 and not m[4] or int(m[4] or 1) not in range(1, len(achados) + 1):
            raise SystemExit(f'{onde}: a palavra aparece {len(achados)} vez(es) nessa linha da leitura {leitor}; use #1, #2 se houver repetição')
        chave = (achados[int(m[4] or 1) - 1], bool(m[2]))
        if chave in out:
            raise SystemExit(f'{onde}: nota repetida')
        valor = valor_qere(m[5], onde)
        if valor.startswith('יתיר '):
            sobra = valor.split()[1]
            if alvo.count(sobra) != 1:
                raise SystemExit(f'{onde}: a letra {sobra} aparece {alvo.count(sobra)} vez(es) na palavra; escreva o qere por extenso')
            valor = alvo.replace(sobra, '')
        out[chave] = (n, valor)
    return out


def alinhar(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()


def alinhar_linhas(A, B):
    """Alinha linha por linha, para que letras a mais no fim de uma não se confundam com o começo da outra."""
    def partes(S):
        out = []
        for s in S:
            if not out or out[-1][0] != s['linha']:
                out.append([s['linha'], ''])
            out[-1][1] += s['c']
        return out
    a, b = partes(A), partes(B)
    if [n for n, _ in a] != [n for n, _ in b]:
        return alinhar(''.join(t for _, t in a), ''.join(t for _, t in b))
    ops, i, j = [], 0, 0
    for (_, x), (_, y) in zip(a, b):
        ops += [(op, i + i1, i + i2, j + j1, j + j2) for op, i1, i2, j1, j2 in alinhar(x, y)]
        i, j = i + len(x), j + len(y)
    return ops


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


def cabe(ops, j):
    """A letra j de b tem uma letra de a no mesmo lugar? Em trechos trocados de tamanho diferente, só a primeira tem."""
    return any(j1 <= j < j2 and (i2 - i1 == j2 - j1 or j == j1 and i2 > i1) for _, i1, i2, j1, j2 in ops)


def pares(ops):
    """Índice de a -> índice de b, onde a letra é a mesma."""
    return {i1 + n: j1 + n for op, i1, i2, j1, _ in ops if op == 'equal' for n in range(i2 - i1)}


def trecho(a, c, solto_ini, solto_fim):
    """(começo, fim) do pedaço do controle que mais se parece com uma parte de poucas letras. A ponta que não é parcial fica presa: uma
    palavra que se repete no versículo cai assim no lugar certo, e o que há entre as duas ocorrências não entra no texto."""
    ant = [(0, i) if solto_ini else (i, 0) for i in range(len(c) + 1)]
    for k, x in enumerate(a, 1):
        lin = [(k, 0)]
        for i, y in enumerate(c, 1):
            lin.append(min((ant[i - 1][0] + (x != y), ant[i - 1][1]), (ant[i][0] + 1, ant[i][1]), (lin[-1][0] + 1, lin[-1][1])))
        ant = lin
    fim = min(range(len(c) + 1), key=lambda i: ant[i][0]) if solto_fim else len(c)
    return ant[fim][1], fim


def preparar(col):
    A, B, qeres, corte = leitura(col['coluna'], 'A'), leitura(col['coluna'], 'B'), [], 0
    versos = controle(col['inicio'], col['fim'], qeres, arranjo(col)['controle'])
    C = [s for _, t in versos for s in t]
    dono = [i for i, t in versos for _ in t]
    let = lambda x: ''.join(s['c'] for s in x)
    if arranjo(col).get('certeza') and A:
        # a coluna corta um versículo ao meio: do controle fica só o trecho que está nela, pelo encaixe das últimas (ou primeiras) letras
        if len(A) < 60 and '1' in (col['parcial_inicio'], col['parcial_fim']):
            corte, fica = trecho(let(A), let(C), col['parcial_inicio'] == '1', col['parcial_fim'] == '1')
            C, dono = C[corte:fica], dono[corte:fica]
        elif col['parcial_fim'] == '1':
            fica = len(C) - sobra(let(A)[-60:], let(C)[-420:])
            C, dono = C[:fica], dono[:fica]
        if len(A) >= 60 and col['parcial_inicio'] == '1':
            corte = sobra(let(A)[:60][::-1], let(C)[:420][::-1])
            C, dono = C[corte:], dono[corte:]
    antes = corte
    ac = alinhar(let(A), let(C))
    # versículo cortado pela coluna sobra no controle; só se ignora se colunas.csv o declarar
    if col['parcial_inicio'] == '1' and ac and ac[0][0] in ('insert', 'replace'):
        mais = max(0, ac[0][4] - (ac[0][2] - ac[0][1]))
        corte = antes + mais
        C, dono = C[mais:], dono[mais:]
        ac = alinhar(let(A), let(C))
    if col['parcial_fim'] == '1' and ac and ac[-1][0] == 'insert':
        C, dono = C[:ac[-1][3]], dono[:ac[-1][3]]
        ac = alinhar(let(A), let(C))
    qeres = [(a - corte, b - corte, q) for a, b, q in qeres if a >= corte and b <= corte + len(C) and b > corte]
    if continua(col['coluna'], 'A'):                       # divisão de palavras e sinais que A não lê vêm do controle; a saída avisa
        for s in C:                                        # em Alepo falta em muitos fins de versículo: copiá-lo do controle seria inventar
            s['s'].discard('\u05c3')
        col_certeza = arranjo(col).get('certeza')
        certo = pares(ac)
        inverso = {j: i for i, j in certo.items()}
        for s in A:
            s['novo'], s['s'] = False, s['s'] - set(FINAIS)
        for j, s in enumerate(C):
            if s['novo'] or s['s'] & set(FINAIS):
                i = inverso[j] if j in inverso else projetar(ac, j)
                if col_certeza and s['novo'] and j not in inverso and not cabe(ac, j):
                    continue                               # começo de palavra que A não leu: não se põe no meio de outra
                if i < len(A):
                    A[i]['novo'] = A[i]['novo'] or s['novo']
                    A[i]['s'] = A[i]['s'] | s['s'] & set(FINAIS)
    ab = alinhar_linhas(A, B)
    if continua(col['coluna'], 'B'):                       # o que B não lê não conta como discordância
        for i, j in pares(ab).items():
            B[j]['s'] = B[j]['s'] - set(FINAIS) | A[i]['s'] & set(FINAIS)
    return A, B, C, dono, ab, ac, qeres


def sobra(a, c):
    """Quantas letras de c sobram depois do melhor lugar para o fim de a, com a inteiro dentro de c."""
    ant = [0] * (len(c) + 1)
    for i, x in enumerate(a, 1):
        at = [i]
        for j, y in enumerate(c, 1):
            at.append(min(ant[j - 1] + (x != y), ant[j] + 1, at[-1] + 1))
        ant = at
    m = min(ant)
    return len(c) - max(j for j, z in enumerate(ant) if z == m)


def projetar(ops, j):
    """Índice de a que corresponde ao índice j de b."""
    for op, i1, i2, j1, j2 in ops:
        if j1 <= j < j2:
            return i1 + j - j1 if op == 'equal' else min(i1 + j - j1, max(i1, i2 - 1))
    return 0


def divergencias_qere(col, dados=None):
    """(todas as notas {chave: (n, qere)} em que não há dúvida, itens a decidir, margem lida pelos dois?)"""
    A, B, C, dono, ab, ac, qeres = dados or preparar(col)
    so_controle = arranjo(col).get('margem') == 'qere do controle'
    junto = so_controle or continua(col['coluna'], 'B')    # sem palavras em B, a nota se ancora nas de A
    # sem leitura completa da margem, A-margem.txt traz só o qere achado nela que o controle não tem
    ma, mb = (margem(col['coluna'], 'A', A) or {}, {}) if so_controle else (margem(col['coluna'], 'A', A), margem(col['coluna'], 'B', A if junto else B))
    if ma is None or mb is None:
        return {}, [], False
    ps = palavras(A)
    def ancora(ops, j):
        i = projetar(ops, j)
        return next((a for a, b in ps if a <= i < b), ps[-1][0])
    if not junto:
        mb = {(ancora(ab, i), mais): v for (i, mais), v in mb.items()}
    mc = {}
    for a, b, q in qeres:
        n = sum(1 for x in C[a:b] if x['novo']) or 1
        mc[(ancora(ac, a if b > a else b - 1), a == b)] = (n, q)
    certos, itens = {}, []
    for ch in sorted({*ma, *mb, *mc}):
        n = next(m[ch][0] for m in (ma, mb, mc) if ch in m)
        a, b, c = (m.get(ch, (n, SEM_NOTA))[1] for m in (ma, mb, mc))
        if a == b == c and '?' not in a:
            certos[ch] = (n, a)
            continue
        tipo = 'leitura' if a != b else 'duvida' if '?' in a else 'qere esperado' if a == SEM_NOTA else 'variante?'
        k = next(i for i, p in enumerate(ps) if p[0] == ch[0])
        texto = ' '.join(''.join(grupo(s) for s in A[x:y]) for x, y in ps[k:k + n]).replace('\u05be ', '\u05be')
        lin = A[ch[0]]['linha']
        ident = sha256('|'.join(['qere', col['coluna'], lin, str(ch), a, b, c, tipo]).encode())[:10]
        itens.append({'id': ident, 'tipo': tipo, 'camadas': 'qere', 'linha': lin, 'contexto': texto + (' [+]' if ch[1] else ''),
                      'A': a, 'B': b, 'controle': c, '_ch': ch, '_n': n})
    return certos, itens, True


def apontados(coluna, S):
    """Posições que uma pessoa mandou rever, embora leituras e controle concordem (apontados.csv; a letra conta da direita, a partir de 1)."""
    out = set()
    for x in ler_csv(P('apontados.csv')):
        if x['coluna'] != coluna:
            continue
        achadas = [a for a, b in palavras(S) if S[a]['linha'] == x['linha'] and ''.join(s['c'] for s in S[a:b]) == x['palavra']]
        if len(achadas) != 1 or not 1 <= int(x['letra']) <= len(x['palavra']):
            raise SystemExit(f'apontados.csv: {coluna}, linha {x["linha"]}: {x["palavra"]} (letra {x["letra"]}) não se acha uma única vez')
        out.add(achadas[0] + int(x['letra']) - 1)
    return out


def outra_leitura(col, d):
    """Uma segunda opção para o ponto em que leituras e controle concordam: com uma opção só, a página empurraria a resposta.

    A de apontados.csv, que diz o que a foto deixa em dúvida; num ḥatef, a vogal sem o sheva."""
    S = preparar(col)[0]
    for x in ler_csv(P('apontados.csv')):
        if x['coluna'] == col['coluna'] and d['_i'][0] in apontados(col['coluna'], S) and x['linha'] == d['linha'] and x.get('outra') and x['outra'][0] == S[d['_i'][0]]['c']:
            return x['outra']
    return d['A'].translate({0x5b1: 0x5b6, 0x5b2: 0x5b7, 0x5b3: 0x5b8}) if d['A'] else ''


def lugares_divisao(coluna):
    """[{id, linha, palavra, sinal, nota, nota_en, votos}]: onde uma pessoa conferiu na foto se há maqqef depois da palavra (divisao.csv).

    Os outros revisores respondem em decisoes/COLUNA/divisao/REVISOR.csv, com "maqqef" ou "espaço". Vale o primeiro, até o reexame dele."""
    pasta, votos, out = P('decisoes', coluna, 'divisao'), {}, []
    for arq in sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []:
        for d in ler_csv(os.path.join(pasta, arq)):
            if d['decisao'] not in SINAIS_DIVISAO:
                raise SystemExit(f'{coluna}/divisao/{arq}: a decisão é "maqqef" ou "espaço"')
            votos.setdefault(d['id'], {})[arq[:-4]] = d['decisao']
    for x in ler_csv(P('divisao.csv')):
        if x['coluna'] == coluna:
            if x['sinal'] not in SINAIS_DIVISAO:
                raise SystemExit(f'divisao.csv: {coluna}, linha {x["linha"]}: o sinal é "maqqef" ou "espaço"')
            i = sha256(f'maqqef {coluna} {x["linha"]} {x["palavra"]}'.encode())[:10]
            out.append(dict(x, id=i, votos={'revisor-1': x['sinal'], **votos.pop(i, {})}))
    if votos:
        raise SystemExit(f'{coluna}/divisao: decisões sem lugar em divisao.csv: {", ".join(sorted(votos))}')
    return out


SINAIS_DIVISAO = ('maqqef', 'espaço')


def acha_palavra(coluna, sinais, x):
    """(início, fim) da palavra de divisao.csv, que tem de estar uma única vez naquela linha."""
    achadas = [(a, b) for a, b in palavras(sinais) if sinais[a]['linha'] == x['linha'] and ''.join(s['c'] for s in sinais[a:b]) == x['palavra']]
    if not achadas:                     # a leitura crua pode trazer uma letra que depois se corrigiu
        achadas = [(a, b) for a, b in palavras(sinais) if sinais[a]['linha'] == x['linha'] and b - a == len(x['palavra']) and sum(s['c'] != c for s, c in zip(sinais[a:b], x['palavra'])) == 1]
    if len(achadas) != 1:
        raise SystemExit(f'divisao.csv: {coluna}, linha {x["linha"]}: {x["palavra"]} não se acha uma única vez')
    return achadas[0]


def divisao(coluna, final, completa=lambda x, k: x):
    """Põe ou tira o maqqef onde uma pessoa viu na foto o contrário do controle.

    Sem o maqqef, a palavra passa a ter acento próprio: o traço sob a tônica, que o controle conta como gaʿya, é merkha."""
    for x in lugares_divisao(coluna):
        a, b = acha_palavra(coluna, final, x)
        sinal = x['votos'].get('desempate', x['sinal'])
        if x['nota'] and sinal == x['sinal']:
            final[b - 1]['notas'] = final[b - 1].get('notas', []) + [completa((x['nota'], x['nota_en']), b - 1)]
        if sinal == 'maqqef':
            final[b - 1]['s'] = final[b - 1]['s'] | {'\u05be'}
            continue
        sem_maqqef(final, a, b)


def sem_maqqef(final, a, b):
    """Tira o maqqef da palavra a:b, que passa a ter acento próprio: o traço sob a tônica, que o controle conta como gaʿya, é merkha."""
    tinha = '\u05be' in final[b - 1]['s']
    final[b - 1]['s'] = final[b - 1]['s'] - {'\u05be'}
    traco = [i for i in range(a, b) if '\u05bd' in final[i]['s']]
    if tinha and len(traco) == 1 and not any(s['s'] & (ACENTOS - set(FINAIS) - {'\u05bd'}) for s in final[a:b]):
        final[traco[0]]['s'] = final[traco[0]]['s'] - {'\u05bd'} | {'\u05a5'}


POETICOS = ('Ps', 'Prov', 'Job')


def gaya_secundaria(final, donos, C, mapa, inteira=True):
    """Merkha que o controle não tem, em palavra que já tem o seu acento ou que o maqqef liga à seguinte: marca tom secundário, e o código é o da gaʿya.

    Nos livros de prosa e nos Salmos. Nos Salmos, só o traço que vem antes do acento da palavra: depois do ole, por exemplo, a merkha é o
    próprio acento (ole we-yored). A palavra com tevir segue depois a regra dela (merkha_do_tevir). inteira: a última letra acaba o versículo?"""
    outros, i = ACENTOS - set(FINAIS) - {'\u05bd', '\u05c4', '\u05c5'}, 0
    ps = palavras(final)
    while i < len(ps):
        u = [ps[i]]                                         # a palavra e as que o maqqef lhe junta
        while '\u05be' in final[u[-1][1] - 1]['s'] and i + len(u) < len(ps):
            u.append(ps[i + len(u)])
        i, fim = i + len(u), u[-1][1]
        livro = donos[fim - 1].split('.')[0]
        if livro in POETICOS and livro != 'Ps':
            continue
        acaba_verso = donos[fim] != donos[fim - 1] if fim < len(final) else inteira      # ali o traço que o código chama gaʿya é silluq
        acento = outros | ({'\u05bd'} if acaba_verso else set())
        solto = '\u05be' in final[fim - 1]['s']             # a palavra seguinte está na outra coluna
        troca = [k for a, b in u for k in range(a, b) if '\u05a5' in final[k]['s'] and k in mapa and not C[mapa[k]]['s'] & {'\u05a5', '\u05bd'}
                 and (solto or any(s['s'] & acento for s in final[k + 1:fim]) or livro != 'Ps' and any(s['s'] & (outros - {'\u05a5'}) for s in final[a:k]))]
        for k in troca:
            final[k]['s'] = final[k]['s'] - {'\u05a5'} | {'\u05bd'}


def merkha_do_tevir(final, donos, comeca=True):
    """Traço antes do tevir, na mesma palavra: é merkha, serva do tevir, e não gaʿya, sob ṣere, ḥolam ou qamats antes de sheva ou ḥatef.

    Só se a palavra anterior do versículo não tem acento conjuntivo, que já seria o servo. A regra é da Horayat ha-Qore e de Heidenheim
    (Mishpete ha-Teʿamim). comeca: a primeira letra começa o versículo? Se não, não se sabe qual é a palavra anterior."""
    ps, conjuntivos = palavras(final), set(map(chr, range(0x5A3, 0x5AA))) - {'\u05aa'}
    for w, (a, b) in enumerate(ps):
        t = next((i for i in range(a, b) if '\u059b' in final[i]['s']), a)
        if donos[a].split('.')[0] in POETICOS or not w and not comeca:
            continue
        x, y = ps[w - 1] if w and donos[ps[w - 1][0]] == donos[a] else (a, a)
        if any(s['s'] & conjuntivos for s in final[x:y]):
            continue
        for i in range(a, t):
            n = i + 1 + (final[i + 1]['c'] in 'וי' and not final[i + 1]['s'] - {'\u05b9'})       # a mater lectionis não conta
            vogal = final[i]['s'] | (final[i + 1]['s'] if n == i + 2 else set())
            if final[i]['s'] & {'\u05a5', '\u05bd'} and vogal & set('\u05b5\u05b8\u05b9\u05ba') and final[n]['s'] & SHEVAS:
                final[i]['s'] = final[i]['s'] - {'\u05bd'} | {'\u05a5'}


ENTRE = {'maqqef': '\u05be', 'espaço': '', 'paseq': '\u05c0', 'sem paseq': ''}


def entre_palavras(col, final, C, dono, mapa, completa=lambda x, k: x):
    """Põe ou tira o maqqef e o paseq dos lugares de maqqef.csv, lidos na foto por uma pessoa ou pelo classificador (leitor/sinais.py).

    A letra é a última da palavra e conta no versículo inteiro do controle, a partir de 0."""
    onde = {j: k for k, j in mapa.items()}
    junta = lambda t: ''.join(s['c'] for s in t)
    for x in ler_csv(P('maqqef.csv')):
        if x['coluna'] != col['coluna']:
            continue
        lugar = f'maqqef.csv: {x["coluna"]}, {x["verso"]}, {x["palavra"]}'
        js = [j for j, v in enumerate(dono) if v == x['verso']]
        if not js or x['sinal'] not in ENTRE:
            raise SystemExit(f'{lugar}: versículo ou sinal que não existe')
        inteiro = junta(controle(x['verso'], x['verso'], None, arranjo(col)['controle'])[0][1])
        k = onde.get(js[0] + int(x['letra']) - inteiro.find(junta(C[j] for j in js)))
        a, b = next(((a, b) for a, b in palavras(final) if k == b - 1), (0, 0))
        if junta(final[a:b]) != x['palavra']:
            raise SystemExit(f'{lugar}: a palavra não se acha ali')
        if x['sinal'] == 'espaço':
            sem_maqqef(final, a, b)
        else:
            final[k]['s'] = final[k]['s'] - ({'\u05be', '\u05c0'} if x['sinal'] == 'maqqef' else {'\u05c0'}) | set(ENTRE[x['sinal']])
        if x['nota']:
            final[k]['notas'] = final[k].get('notas', []) + [completa((x['nota'], x['nota_en']), k)]


def aviso_divisao(cs):
    return AVISO_CONTINUA[bool({x['coluna'] for x in ler_csv(P('maqqef.csv'))} & set(cs))] + AVISO_SOF[tem_sof_pasuq(cs)]


def por_pessoa(cs):
    """Num livro automático: se uma pessoa conferiu nele algum maqqef ou paseq."""
    return any(x['coluna'] in cs and x['por'] != 'classificador' for x in ler_csv(P('maqqef.csv')))


def tem_trechos(cs):
    return bool({x['coluna'] for x in ler_csv(P('trechos.csv'))} & set(cs))


def tem_sof_pasuq(cs):
    return bool({x['coluna'] for x in ler_csv(P('sof-pasuq.csv'))} & set(cs))


def sof_pasuq(coluna, final, donos, completa=lambda x, k: x):
    """Põe ou tira o sof pasuq no fim dos versículos de sof-pasuq.csv, lidos na foto por uma pessoa ou pelo classificador (leitor/sinais.py)."""
    for x in ler_csv(P('sof-pasuq.csv')):
        if x['coluna'] != coluna:
            continue
        ks = [k for k, v in enumerate(donos) if v == x['verso']]
        if not ks or x['sinal'] not in ('sof pasuq', 'sem sinal'):
            raise SystemExit(f'sof-pasuq.csv: {coluna}, {x["verso"]}: versículo ou sinal que não existe')
        final[ks[-1]]['s'] = final[ks[-1]]['s'] - {'\u05c3'} | ({'\u05c3'} if x['sinal'] == 'sof pasuq' else set())
        if x['nota']:
            final[ks[-1]]['notas'] = final[ks[-1]].get('notas', []) + [completa((x['nota'], x['nota_en']), ks[-1])]


def ler_trecho(texto, lugar=''):
    """[(sinais, nº da linha a partir de 0, nota aqui?)] ou o nº por palavra, de trechos.csv. '=2' repete a segunda palavra de 'de' como está; '/' passa à linha
    seguinte, e '/0', '/-1' são linhas acima da primeira que os programas leram; '…' é pergaminho perdido, ligado à palavra quando não há espaço entre os dois; '*' marca a palavra que leva a nota."""
    out, linha, antes = [], 0, None
    for t in texto.split():
        if t[0] == '/':
            linha = t[1:] or linha + 1
            continue
        if t == '…':
            if out and out[-1][1] == linha:
                out[-1][3]['fim'] = 'solto'
            else:
                antes = 'solto'
            continue
        marca = {'antes': 'junto' if t.startswith('…') else antes, 'fim': 'junto' if t.endswith('…') else None}
        antes, t = None, t.strip('…')
        out.append([int(t[1:]) if t[0] == '=' else ler_sinais(t.replace('*', ''), lugar), linha, '*' in t, marca])
    return out


def trechos(col, final, donos, mapa):
    """(final, donos, mapa) com os trechos de trechos.csv, em que uma pessoa leu na foto o que os programas perderam ou completaram sem ver.

    Troca as palavras 'de', que têm de estar uma única vez na coluna, pelas de 'texto'. A nota termina com as palavras do controle que
    'controle' numera, a partir de 1, porque o trecho pode não ter lugar no alinhamento."""
    for x in ler_csv(P('trechos.csv')):
        if x['coluna'] != col['coluna']:
            continue
        lugar, de, ps = f'trechos.csv: {x["coluna"]}, {x["verso"]}, {x["de"]}', x['de'].split(), palavras(final)
        junta = [''.join(s['c'] for s in final[a:b]) for a, b in ps]
        achadas = [i for i in range(len(ps)) if junta[i:i + len(de)] == de]
        if len(achadas) != 1:
            raise SystemExit(f'{lugar}: o trecho não se acha uma única vez')
        velhas = ps[achadas[0]:achadas[0] + len(de)]
        a, b = velhas[0][0], velhas[-1][1]
        linhas, novo, onde, de_quem = list(dict.fromkeys(s['linha'] for s in final[a:b])), [], [], []
        for S, n, com_nota, marca in ler_trecho(x['texto'], lugar):
            if isinstance(n, int) and n >= len(linhas):
                raise SystemExit(f'{lugar}: linhas demais')
            n = n if isinstance(n, str) else linhas[n]
            if isinstance(S, int):
                c, d = velhas[S - 1]
                S, ks = [dict(s) for s in final[c:d]], list(range(c, d))
                S[0]['novo'] = True
            else:
                S, ks = [dict(s, linha=n, novo=not k or s['novo'], qere=[]) for k, s in enumerate(S)], [None] * len(S)
            if marca['antes']:
                S[0]['buraco'] = marca['antes']
            if marca['fim']:
                S[-1]['buraco_fim'] = marca['fim']
            if com_nota:
                nota = (x['nota'], x['nota_en'])
                if x['controle']:
                    C = controle(x['verso'], x['verso'], None, arranjo(col)['controle'])[0][1]
                    i, j = [int(z) for z in (x['controle'].split('-') * 2)[:2]]
                    C = C[palavras(C)[i - 1][0]:palavras(C)[j - 1][1]]
                    C[0]['novo'] = True
                    nota = com_controle(nota, col, C, 0, len(C) - 1, fins='\u05be\u05c0')
                S[-1]['notas'] = S[-1].get('notas', []) + [nota]
            novo += S
            onde += ks
            de_quem += [x['verso'] if k is None else donos[k] for k in ks]
        if not a:
            novo[0]['novo'] = True
        antigos = list(range(a)) + onde + list(range(b, len(final)))
        final = final[:a] + novo + final[b:]
        donos = donos[:a] + de_quem + donos[b:]
        mapa = {k: mapa[i] for k, i in enumerate(antigos) if i in mapa}
    return final, donos, mapa


def pendencias_divisao(coluna):
    """[(id, motivo)] dos maqqef que ainda não têm um segundo revisor de acordo."""
    out = []
    for x in lugares_divisao(coluna):
        v = x['votos']
        outros = [t for r, t in v.items() if r not in ('revisor-1', 'desempate')]
        vale = v.get('desempate', x['sinal'])
        if vale in outros and ('desempate' in v or set(outros) == {vale}):
            continue
        contra = sum(t != x['sinal'] for t in outros)
        out.append((x['id'], MAIORIA if contra > 1 and contra > len(outros) - contra + 1 and 'desempate' not in v else DISCORDA if contra else 'falta um segundo revisor'))
    return out


def prosa(col, S):
    """{letra de A: sinais} em que os dois leitores de prosa, treinados com o near-Aleppo, viram um ḥatef, ou o ḥolam do Nome no he; vazio no dalet de אדני sem ḥolam.

    Os leitores dos livros poéticos aprenderam de outros textos hábitos que não são do códice: o ḥolam em todo Nome (MAM) e em אדני, e o sheva
    simples onde Alepo põe ḥatef (Leningrado). Nisso, e só nisso, ouvem-se os de prosa (leituras/COLUNA/prosa.json)."""
    p = P('leituras', col['coluna'], 'prosa.json')
    if not arranjo(col).get('prosa') or not os.path.exists(p):
        return {}
    with open(p, encoding='utf-8') as f:
        lidas = json.load(f)['leituras']
    ver, reta = [], str.maketrans('ךםןףץ', 'כמנפצ')
    for t in lidas.values():
        x = {}
        for linha, texto in t.items():
            ks = [i for i, s in enumerate(S) if s['linha'] == linha]
            T = ler_sinais(texto) if texto else []
            junta = lambda q: ''.join(s['c'] for s in q).translate(reta)
            for op, i1, i2, j1, j2 in alinhar(junta(S[i] for i in ks), junta(T)):
                if op == 'equal' or i2 - i1 == j2 - j1:     # uma letra trocada por outra parecida ainda diz que sinal está ali
                    x.update((ks[i1 + z], (T[j1 + z]['s'], op == 'equal')) for z in range(i2 - i1))
        ver.append(x)
    hatef, tudo, out = SHEVAS - {'\u05b0'}, ''.join(s['c'] for s in S), {}
    certas = {i for x in ver for i, (_, igual) in x.items() if igual}
    ver = [{i: q for i, (q, _) in x.items()} for x in ver]
    for i in set(ver[0]) & set(ver[1]) & certas:
        if tudo[i - 1:i + 3] == 'יהוה' and i:
            if all('\u05b9' in x[i] for x in ver):
                out[i] = {'\u05b9'}
        elif ver[0][i] & hatef and ver[0][i] & hatef == ver[1][i] & hatef and not S[i]['s'] & hatef:
            out[i] = ver[0][i] & hatef
    for i, s in enumerate(S):
        if 0 < i and tudo[i - 1:i + 3] == 'אדני' and '\u05b9' in s['s'] and S[i + 1]['s'] & {'\u05b7', '\u05b8'} and not all('\u05b9' in x.get(i, ()) for x in ver):
            out[i] = set()                                  # אדני, que o códice escreve sem ḥolam; não o plural אדני, com tsere no nun
    return out


def ouvir_prosa(col, div):
    """Nos pontos em que os leitores de prosa sabem mais, troca o valor aceito. O Nome fica sem ḥolam, salvo se os dois o viram."""
    S = preparar(col)[0]
    ps = prosa(col, S)
    for d in div:
        if d['camadas'] == 'qere' or d['tipo'] == 'lacuna' or d['_i'][1] - d['_i'][0] != 1:
            continue
        i, a = d['_i'][0], ler_sinais(d['A'])
        nome = i and ''.join(s['c'] for s in S[i - 1:i + 3]) == 'יהוה'
        if nome and '\u05b9' in a[0]['s'] and i not in ps:
            a[0]['s'] -= {'\u05b9'}
            d.update(_valor=''.join(map(grupo, a)), certeza=PROSA_NOME, _prosa='nome')
        elif i in ps and not ps[i]:
            a[0]['s'] -= {'\u05b9'}
            d.update(_valor=''.join(map(grupo, a)), certeza=PROSA_NOME, _prosa='adonai')
        elif i in ps and not nome:
            a[0]['s'] = a[0]['s'] - SHEVAS | ps[i]
            d.update(_valor=''.join(map(grupo, a)), certeza=PROSA_HATEF, _prosa='hatef')


PROSA_NOME, PROSA_HATEF = .9, .9      # dos dois vai a revisão só uma amostra: uma pessoa confirmou os 12 ḥatef dos Salmos 1 a 14


def divergencias(col, dados=None):
    A, B, C, dono, ab, ac, _ = dados or preparar(col)
    trechos = sorted((i1, i2) for ops in (ab, ac) for op, i1, i2, _, _ in ops if op != 'equal')
    juntos = []
    for i1, i2 in trechos:
        if juntos and i1 <= juntos[-1][1]:
            juntos[-1][1] = max(juntos[-1][1], i2)
        else:
            juntos.append([i1, i2])
    dentro = {i for i1, i2 in juntos for i in range(i1, i2)}
    pb, pc = pares(ab), pares(ac)
    itens, troca = [], {}
    for i1, i2 in juntos:
        (j1, j2), (k1, k2) = recorte(ab, i1, i2), recorte(ac, i1, i2)
        itens.append((i1, i2, A[i1:i2], B[j1:j2], C[k1:k2], ['consoantes']))
        if 0 < i2 - i1 == k2 - k1:                          # a palavra do controle com as letras que A leu
            a, b = k1, k2
            while a > 0 and not C[a]['novo']:
                a -= 1
            while b < len(C) and not C[b]['novo']:
                b += 1
            troca[i1, i2] = ''.join(s['c'] for s in C[a:k1] + A[i1:i2] + C[k2:b]) if not any(s['novo'] for s in C[k1 + 1:k2]) else ''
    for i, s in enumerate(A):
        if i in dentro:
            continue
        b, c = B[pb[i]], C[pc[i]]
        cam = [n for n, k in (('vogais', VOGAIS), ('acentos', ACENTOS)) if len({forma(x['s'], k) for x in (s, b, c)}) > 1]
        guarda = s['c'] in GUTURAIS and any(x['s'] & SHEVAS for x in (s, b, c))
        if cam or s['duvida'] or b['duvida'] or guarda:
            itens.append((i, i + 1, [s], [b], [c], cam))
    marcados = apontados(col['coluna'], A)
    cobertos = {i for i1, i2, *_ in itens for i in range(i1, i2)}
    if marcados & cobertos:
        raise SystemExit(f'{col["coluna"]}: apontados.csv traz letra que já é ponto de revisão')
    marcados |= {i for i, x in prosa(col, A).items() if x != {'\u05b9'}} - cobertos
    itens += [(i, i + 1, [A[i]], [B[pb[i]]], [C[pc[i]]], []) for i in marcados]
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
        elif i1 in marcados:
            tipo = 'apontado'     # todos concordam, mas uma pessoa estranhou a foto
        else:
            tipo = 'conferir'     # sheva ou hataf em gutural: confere-se sempre
        g = lambda x: ''.join(grupo(s) for s in x)
        # letras que só B leu, no fim de uma linha, são dessa linha e não da seguinte
        no_fim = not a and b and 0 < i1 < len(A) and b[0]['linha'] == A[i1 - 1]['linha'] != A[i1]['linha']
        ini = i1 - 1 if no_fim else i1
        while ini > 0 and not (ini < len(A) and A[ini]['novo']):
            ini -= 1
        fim = i2 if no_fim else max(i2, ini + 1)
        while not no_fim and fim < len(A) and not A[fim]['novo']:
            fim += 1
        ctx = g(A[ini:i1]) + '[' + g(a) + ']' + g(A[i2:fim])
        lin = A[i1 - 1 if no_fim else min(i1, len(A) - 1)]['linha']
        chave = '|'.join([col['coluna'], lin, str(i1), g(a), g(b), g(c), tipo])
        out.append({'id': sha256(chave.encode())[:10], 'tipo': tipo, 'camadas': ' '.join(cam), 'linha': lin, 'contexto': ctx,
                    'A': g(a), 'B': g(b), 'controle': g(c), '_novo': [s['novo'] for s in c], '_i': (i1, i2), '_troca': troca.get((i1, i2), '')})
    return out


def csv_divergencias(div):
    s = io.StringIO()
    w = csv.DictWriter(s, CAMPOS, extrasaction='ignore', lineterminator='\n')
    w.writeheader()
    w.writerows(div)
    return s.getvalue()


# ---------- triagem ----------
# Nenhum leitor ou controle merece confiança de antemão. Um tipo de ponto só deixa de ir inteiro para revisão depois que
# revisores decidiram bastantes pontos desse tipo, com esses leitores e esse controle, e quase nunca contrariaram a regra.
def selo(nome, leitor):
    p = P('leituras', nome, leitor + '.json')
    if not os.path.exists(p):
        return {'leitor': '', 'instrucao': ''}
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def identidade(col):
    """Quem produziu a comparação. Mudou um leitor, a instrução ou o controle, recomeça a contagem."""
    def quem(m):
        return ' '.join([m['leitor'], m['instrucao']] + ([json.dumps(m['parametros'], sort_keys=True)] if m.get('parametros') else []))
    c = arranjo(col)['controle']
    return quem(selo(col['coluna'], 'A')), quem(selo(col['coluna'], 'B')), c + ' ' + sha256(json.dumps(trava(c)['sha256'], sort_keys=True).encode())[:12]


def exame(col):
    """({id: escolha}, quem examinou) do examinador do arranjo; vazio se ainda não houve exame."""
    nome = arranjo(col).get('examinador')
    p = P('exames', col['coluna'], (nome or '') + '.csv')
    if not nome or not os.path.exists(p):
        return {}, ''
    with open(p, 'rb') as f, open(p[:-3] + 'json', encoding='utf-8') as g:
        bruto, m = f.read(), json.load(g)
    if sha256(bruto) != m['sha256']:
        raise SystemExit(f'{p}: o exame mudou depois de gravado')
    return {d['id']: d['escolha'] for d in ler_csv(p)}, f"{m['modelo']} {m['instrucao'][:12]}"


def classificar(d, col, ex=None):
    """(classe, valor que a regra aceitaria), ou (None, None) se o ponto vai sempre para revisão.

    Primeiro valem as leituras. No que elas não resolvem, o exame conta só quando confirma o controle: se o contraria, ou
    fica em dúvida, decide uma pessoa."""
    cl, valor = pelas_leituras(d, col)
    escolhas, quem = exame(col) if ex is None else ex
    e = escolhas.get(d['id'])
    if cl or not e or '?' in e or d['camadas'] == 'qere' or d['tipo'] == 'lacuna':
        return cl, valor
    v = lambda t: [(s['c'], forma(s['s'])) for s in ler_sinais('' if t == '∅' else t)]
    if v(e) != v(d['controle']):
        return None, None
    com = 'um leitor' if v(e) in (v(d['A']), v(d['B'])) else 'nenhum leitor'
    return f'exame e controle concordam, com {com} ({quem})', e


_FORMAS = {}


def formas(texto):
    """Todas as palavras do controle, só consoantes (textos/formas-TEXTO.txt; refaz-se com aleppo.py formas TEXTO)."""
    if texto not in _FORMAS:
        p = P('textos', f'formas-{texto}.txt')
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                _FORMAS[texto] = set(f.read().split())
        else:
            _FORMAS[texto] = None
    return _FORMAS[texto] or _Todas()


class _Todas:
    """Sem a lista não se pode dizer que uma palavra não existe."""
    def __contains__(self, _):
        return True


def gravar_formas(texto):
    out = set()
    for livro in trava(texto)['sha256']:
        ids = [v.get('osisID') for v in ET.fromstring(livro_controle(livro, texto)).iter(NS + 'verse')]
        S = [s for _, x in controle(ids[0], ids[-1], None, texto) for s in x]
        out |= {''.join(s['c'] for s in S[a:b]) for a, b in palavras(S)}
    gravar(P('textos', f'formas-{texto}.txt'), '\n'.join(sorted(out)) + '\n')
    print(len(out), 'formas')


def pelas_leituras(d, col):
    if d['camadas'] == 'qere' or d['tipo'] not in ('leitura', 'conferir'):
        return None, None                                  # dúvidas, lacunas, qere e tudo em que Alepo parece diferir do controle
    v = {k: [(s['c'], forma(s['s'])) for s in ler_sinais(d[k])] for k in ('A', 'B', 'controle')}
    quem = 'todos' if d['tipo'] == 'conferir' else 'A' if v['A'] == v['controle'] else 'B' if v['B'] == v['controle'] else None
    if not quem:
        return None, None
    if quem != 'todos' and selo(col['coluna'], quem).get('treinado_com') == arranjo(col)['controle']:
        # Quem aprendeu com o controle não é outra testemunha. Só há um caso com regra: a outra leitura traz letras diferentes, em
        # mesmo número, e com elas a palavra não existe em nenhum lugar do controle. Aí o erro deve ser dela. Diferenças só de
        # sinais ficam de fora: é nelas que Alepo tem hábitos próprios.
        outra = 'A' if quem == 'B' else 'B'
        if outra == 'A' and d.get('_troca') and [c for c, _ in v['A']] != [c for c, _ in v['B']] and d['_troca'] not in formas(arranjo(col)['controle']):
            return 'A leu palavra que não existe, contra B e controle', d['controle']
        return None, None
    onde = 'letras' if 'consoantes' in d['camadas'] else 'sinais'
    return ('conferência' if quem == 'todos' else f'{quem} e controle concordam') + f', {onde}', d['B' if quem == 'B' else 'A'] or '∅'


def evidencias():
    """{(identidade, classe): [pontos decididos por pessoas, vezes em que contrariaram a regra]}"""
    out = {}
    for col in filter(pronta, colunas()):
        dec = decisoes(col['coluna'])
        if not dec:
            continue
        ex = exame(col)
        for d in divergencias(col):
            cl, valor = classificar(d, col, ex)
            votos = dict(dec.get(d['id'], {}))
            if not cl or not votos:
                continue
            um = 'desempate' if 'desempate' in votos else primeiro(votos)
            votos = [votos[um]] if um else list(votos.values())
            r = lambda t: [] if t == '∅' else [(s['c'], forma(s['s']), s['duvida']) for s in ler_sinais(t)]
            e = out.setdefault((identidade(col), cl), [0, 0])
            e[0] += 1
            e[1] += any(r(x) != r(valor) for x in votos)
    return out


def tracos(d, x, exames=()):
    """O que se sabe de cada opção de um ponto, em números: notas dos leitores A e B, se é a do controle (e, nesse caso, se a
    diferença é só um traço vertical que o controle tem a mais, ou se é de letras) e, para cada (escolha, segurança) em exames, se o
    examinador a escolheu e com que segurança."""
    v = lambda t: [(s['c'], forma(s['s'] - set(FINAIS))) for s in ler_sinais('' if t == '∅' else t)]
    nota = lambda k: [max(o[k] - max(y[k] for y in x), -30) / 10 for o in x]
    fs, c = [v(o[0]) for o in x], v(d['controle'])
    traco = forma({'\u05bd'})
    menos = lambda t: [(l, forma(set(z) - set(traco))) for l, z in t]
    a_mais = any(f != c and menos(f) == menos(c) and sum(len(z) for _, z in f) < sum(len(z) for _, z in c) for f in fs)
    letras_ = any([l for l, _ in f] != [l for l, _ in c] for f in fs)
    es = [(v(e), q / 100 - .5) for e, q in exames]
    return [[na, nb, f == c, f == c and a_mais, f == c and letras_, *(z for e, q in es for z in (f == e, (f == e) * q))]
            for f, na, nb in zip(fs, nota(1), nota(2))]


def chances(T, pesos):
    from math import exp
    n = [sum(p * t for p, t in zip(pesos, l)) for l in T]
    e = [exp(x - max(n)) for x in n]
    return [x / sum(e) for x in e]


def exames(col):
    """{examinador: {id: (escolha, segurança)}} dos examinadores do arranjo, na ordem dele."""
    out = {}
    for nome in arranjo(col).get('examinadores', ()):
        p = P('exames', col['coluna'], nome + '.csv')
        if os.path.exists(p):
            with open(p, 'rb') as f, open(p[:-3] + 'json', encoding='utf-8') as g:
                if sha256(f.read()) != json.load(g)['sha256']:
                    raise SystemExit(f'{p}: o exame mudou depois de gravado')
            out[nome] = {x['id']: (x['escolha'], float(x.get('certeza') or 50)) for x in ler_csv(p)}
    return out


def certezas(col, div):
    """{id: (valor, certeza, apoio dos examinadores a esse valor, certeza só dos leitores)} no arranjo que decide sem revisor; None nos outros.

    As notas vêm de leitor/pesar.py; os pesos, de leitor/calibrar.py, que os ajusta num texto já decidido por uma pessoa."""
    c, p = arranjo(col).get('certeza'), P('pesos', col['coluna'] + '.json')
    if not c or not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as f, open(P(*c['pesos'].split('/')), encoding='utf-8') as g:
        notas, w = json.load(f), json.load(g)
    ex = exames(col)
    v = lambda t: [(s['c'], forma(s['s'] - set(FINAIS))) for s in ler_sinais('' if t == '∅' else t)]
    out = {}
    for d in div:
        if d['camadas'] == 'qere' or d['tipo'] == 'lacuna':
            continue
        x = notas.get(d['id'])
        if not x:                                            # não se pôde medir: fica a leitura A, sem certeza
            out[d['id']] = d['A'] or '∅', 0.0, '', 0.0
            continue
        so = q = chances(tracos(d, x), w[''])
        viram = {n: e[d['id']] for n, e in ex.items() if d['id'] in e and e[d['id']][0] != '?'}
        grupo_ = [n for n in viram if n in w]                # só conta o examinador já medido no texto de calibração
        if grupo_:
            k = ' '.join(grupo_)
            if k not in w:                                   # combinação ainda não medida: vale o examinador de maior peso
                grupo_ = [max(grupo_, key=lambda n: w[n][5])]
                k = grupo_[0]
            q = chances(tracos(d, x, [viram[n] for n in grupo_]), w[k])
        k = max(range(len(x)), key=q.__getitem__)
        apoio = [c if v(e) == v(x[k][0]) else 100 - c for e, c in viram.values()]
        if not apoio and any(d['id'] in e for e in ex.values()):
            apoio = [0]                                      # viu e não soube dizer
        out[d['id']] = x[k][0], round(q[k], 3), round(sum(apoio) / len(apoio)) if apoio else '', round(so[k], 3)
    return out


# Onde o leitor A, contra o B e o controle, já se mostrou certo: 57 de 58 pontos que uma pessoa decidiu pela foto (27/12/2026).
SEGUE_A = .98
AMOSTRA_A = 6                                             # quantos deles vão à primeira revisão de cada livro


def segue_a(d):
    """O ponto é um dos três em que Leningrado e o leitor treinado com ele têm hábito diferente do de Alepo? O Nome com ḥolam no he,
    אדנָי sem ḥolam, e ḥatef onde o controle tem sheva. O contrário, A com sheva e o controle com ḥatef, não entra: ali A errou."""
    if d['camadas'] == 'qere' or '[' not in d['contexto']:
        return False
    a, k = (ler_sinais('' if t in ('', '∅') else t) for t in (d['A'], d['controle']))
    if len(a) != 1 or len(k) != 1 or a[0]['c'] != k[0]['c'] or a[0]['duvida']:
        return False
    a, k, c, (antes, depois) = a[0]['s'], k[0]['s'], a[0]['c'], re.fullmatch(r'(.*?)\[.*\](.*)', d['contexto'], re.S).groups()
    so = lambda t: ''.join(x for x in t if 'א' <= x <= 'ת')
    if '\u05b9' in a and '\u05b9' not in k:
        return c == 'ה' and so(antes).endswith('י') and so(depois) == 'וה'
    if '\u05b9' in k and '\u05b9' not in a:
        return c == 'ד' and so(antes).endswith('א') and so(depois) == 'ני' and '\u05b8' in depois.split('י')[0]
    return bool(a & (SHEVAS - {'\u05b0'})) and '\u05b0' in k


def triar(col, div, ev=None):
    """Preenche 'classe', 'triagem' e o valor aceito em cada divergência."""
    t = arranjo(col).get('triagem')
    ev = evidencias() if ev is None and t else ev or {}
    ident, ex, cz = identidade(col), exame(col), certezas(col, div)
    for d in div:
        if cz is not None and d['camadas'] != 'qere' and d['tipo'] != 'lacuna':
            valor, p, pe, pl = cz[d['id']]
            d['_segue_a'] = not arranjo(col).get('prosa') and segue_a(d)
            if d['_segue_a']:
                valor, p = d['A'], max(p, SEGUE_A) if valor == d['A'] else SEGUE_A
            d.update(classe='', _valor=valor, triagem='certeza', certeza=p, certeza_exame=pe, certeza_leitores=pl, _marca=arranjo(col)['certeza']['marca'])
            continue
        cl, valor = classificar(d, col, ex)
        n, falhas = ev.get((ident, cl), (0, 0))
        solta = bool(t and cl and n and limite(falhas, n) <= t['limite'])
        sorteio = int(sha256(f'{t["semente"]}|{d["id"]}'.encode())[:8], 16) / 2 ** 32 if t else 0
        d.update(classe=cl or '', _valor=valor, triagem='' if d['tipo'] == 'lacuna' else 'revisar' if not solta else 'amostra' if sorteio < t['amostra'] else 'regra')
    if cz is not None and arranjo(col).get('prosa'):
        ouvir_prosa(col, div)
    return div


def triagem():
    ev, total = evidencias(), {}
    for col in filter(pronta, colunas()):
        for d in triar(col, divergencias(col) + divergencias_qere(col)[1], ev):
            if d['tipo'] != 'lacuna':
                x = total.setdefault((identidade(col), (col.get('arranjo') or 'padrao')), {}).setdefault(d['classe'], [0, 0])
                x[0] += 1
                x[1] += d['triagem'] == 'regra'
    for (ident, nome), cs in total.items():
        t = arranjo({'arranjo': nome}).get('triagem')
        print(f'arranjo {nome}\n  A: {ident[0]}\n  B: {ident[1]}\n  controle: {ident[2]}')
        for cl, (n, aceitos) in sorted(cs.items()):
            if not cl:
                print(f'  sempre revisão: {n} ponto(s)')
                continue
            k, f = ev.get((ident, cl), (0, 0))
            print(f'  {cl}: {n} ponto(s), {k} decidido(s), {f} contra a regra, limite de 95%: {limite(f, k) if k else 1:.1%}'
                  + (f' (pede {t["limite"]:.1%})' if t else ' (triagem desligada)') + (f'; {aceitos} aceito(s) por regra' if aceitos else ''))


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
                out[d['id']][r] = t
    return out


DISCORDA = 'o segundo revisor discorda; vale o primeiro até haver desempate.csv'


MAIORIA = 'dois ou mais revisores concordam contra o primeiro: falta o reexame dele'


def primeiro(votos):
    """O revisor do projeto, se há um só: quem não veio pelas issues (gh-CONTA)."""
    da_casa = [r for r in votos if not r.startswith('gh-') and r != 'desempate']
    return da_casa[0] if len(da_casa) == 1 else None


def maioria(votos, igual):
    """(leitura, quantos) em que dois ou mais revisores concordam contra o primeiro, e são mais do que os que ficam com ele; ou None."""
    um = primeiro(votos)
    if not um:
        return None
    outros = [t for r, t in votos.items() if r not in (um, 'desempate')]
    com = 1 + sum(igual(t, votos[um]) for t in outros)
    n, t = max(((sum(igual(t, x) for x in outros), k) for k, t in enumerate(outros) if not igual(t, votos[um])), default=(0, 0))
    return (outros[t], n) if n >= 2 and n > com else None


def votar(d, dec, ler, igual, velho, incerto):
    """(nível, valor, pendência) de um item, conforme quantos revisores decidiram e se concordam. Um segundo revisor pode elevar o nível,
    nunca baixá-lo: se discorda, vale o primeiro, com o nível que já tinha, e o ponto vai para revisao/discordancias.csv. Se dois ou mais
    concordam contra o primeiro, ele reexamina a foto (desempate.csv): se muda, o ponto está revisto; se mantém, o nível não sobe."""
    votos = {r: ler(t, f'decisão de {r} em {d["id"]}') for r, t in dec.get(d['id'], {}).items()}
    desempate, um, mais = votos.pop('desempate', None), primeiro(votos), maioria(votos, igual)
    if mais and desempate is None:
        return 3, votos[um], MAIORIA
    if mais and not igual(desempate, mais[0]):              # o juiz é o próprio primeiro revisor: a leitura dele não vira revista
        return 3, desempate, None
    v = sorted(votos, key=lambda r: r != um)
    v = [votos[r] for r in v]
    if desempate is not None and len(v) >= 2:
        return 4, desempate, None
    if len(v) >= 2 and all(igual(x, v[0]) for x in v):
        return 4, v[0], None
    if len(v) >= 2 and um:
        return 3, v[0], DISCORDA
    if len(v) >= 2 and d.get('triagem') != 'certeza':       # sem primeiro revisor nem valor automático, não há a que voltar
        return 0, incerto(velho), 'revisores discordam: falta desempate.csv'
    if len(v) == 1:
        return 3, v[0], 'falta o segundo revisor'
    if d.get('triagem') == 'regra':
        return 2, ler(d['_valor'] or '∅', d['id']), None
    if d.get('triagem') == 'certeza':
        x = ler(d['_valor'] or '∅', d['id'])
        return 2 if d.get('_visto') else 1, incerto(x) if d['certeza'] < d['_marca'] else x, None
    return 0, velho if d['tipo'] == 'conferir' else incerto(velho), 'sem revisão'   # fica a leitura A, marcada


def inverter(ops):
    troca = {'insert': 'delete', 'delete': 'insert'}
    return [(troca.get(op, op), j1, j2, i1, i2) for op, i1, i2, j1, j2 in ops]


def com_controle(nota, col, C, j, ate=None, fins='\u05c0'):
    """Toda nota termina com a palavra do controle naquele lugar, para comparar."""
    nome = {'leningrado': ('Leningrado', 'Leningrad')}.get(arranjo(col)['controle'], (arranjo(col)['controle'],) * 2)
    ps = [(a, b) for a, b in palavras(C) if a <= max(j, ate or j) and j < b]                  # o ponto pode pegar duas palavras
    palavra = ' '.join(''.join(grupo(dict(s, s=s['s'] - set(FINAIS) | s['s'] & set(fins))) for s in C[a:b]) for a, b in ps)
    return tuple(f'{t} {n}: {palavra}.' for t, n in zip(nota, nome))


_FEITAS = None                                              # em gerar e verificar, cada coluna se resolve uma vez só


def resolver(col, ev=None):
    if _FEITAS is None:
        return _resolver(col, ev)
    if col['coluna'] not in _FEITAS:
        _FEITAS[col['coluna']] = _resolver(col, ev)
    f, *resto = _FEITAS[col['coluna']]
    return ([dict(s, s=set(s['s'])) for s in f], *resto)


def divisao_do_controle(final, C, mapa):
    """Refaz a divisão das palavras, o maqqef e o paseq pelo controle, de onde vêm: uma letra decidida, a mais ou a menos os tirava do lugar."""
    onde, fins, antes = {j: i for i, j in mapa.items()}, {'\u05be', '\u05c0'}, -1
    perdida = False
    for a, b in palavras(C):
        ks = [onde[j] for j in range(a, b) if j in onde]
        if not ks:
            perdida = True
            continue
        # o códice traz אדני onde o controle traz o Nome: só o yod tem par, e as outras letras são da mesma palavra
        if ''.join(s['c'] for s in C[a:b]) == 'יהוה' and len(ks) == 1 and ks[0] >= 3 and ''.join(s['c'] for s in final[ks[0] - 3:ks[0] + 1]) == 'אדני' and not any(k in mapa for k in range(ks[0] - 3, ks[0])):
            ks = [*range(ks[0] - 3, ks[0]), ks[0]]
        for k in range(ks[0], ks[-1] + 1):
            final[k]['novo'], final[k]['s'] = not k and final[k]['novo'], final[k]['s'] - fins
        if perdida and antes + 1 < ks[0]:       # no lugar da palavra que falta há outra coisa, uma lacuna por exemplo: é palavra à parte
            final[antes + 1]['novo'] = antes >= 0
            final[ks[0]]['novo'] = True
        elif ks[0] and not any(final[k]['novo'] for k in range(antes + 1, ks[0])):
            final[ks[0]]['novo'] = True
        perdida = False
        final[ks[-1]]['s'] = final[ks[-1]]['s'] | set().union(*(C[j]['s'] for j in range(a, b))) & fins
        antes = ks[-1]
    if perdida and antes + 1 < len(final) and all(s['c'] == LACUNA for s in final[antes + 1:]):     # a coluna acaba numa palavra perdida
        for k in range(antes + 1, len(final)):
            final[k]['novo'] = k == antes + 1


def _resolver(col, ev=None):
    """Aplica as decisões. Devolve sinais finais, donos dos versículos, nível e pendências."""
    dados = preparar(col)
    A, B, C, dono, ab, ac, _ = dados
    div, dec = triar(col, divergencias(col, dados), ev), decisoes(col['coluna'])
    # no arranjo sem revisor: uma pessoa já decidiu todos os pontos abaixo da marca desta coluna (ou não havia nenhum)?
    pasta = P('decisoes', col['coluna'])
    visto = os.path.isdir(pasta) and any(x.endswith('.csv') for x in os.listdir(pasta)) and all(d['id'] in dec for d in div if d.get('triagem') == 'certeza' and d['certeza'] < d['_marca'])
    for d in div:
        d['_visto'] = visto
    notas, divq, lida = divergencias_qere(col, dados)
    notas = {ch: (n, q, False) for ch, (n, q) in notas.items()}
    orfas = set(dec) - {d['id'] for d in div + divq}
    if orfas:
        raise SystemExit(f'{col["coluna"]}: decisões sem divergência correspondente: {", ".join(sorted(orfas))}')
    explica = {x['id']: (x['nota'], x['nota_en']) for x in ler_csv(P('notas.csv')) if x['coluna'] == col['coluna']}
    if set(explica) - {d['id'] for d in div + divq}:
        raise SystemExit(f'notas.csv, {col["coluna"]}: nota sem ponto correspondente: {", ".join(sorted(set(explica) - {d["id"] for d in div + divq}))}')
    igual = lambda x, y: [(s['c'], forma(s['s'] - set(FINAIS))) for s in x] == [(s['c'], forma(s['s'] - set(FINAIS))) for s in y]      # a marca de incerto não é desacordo
    final, pos, nivel, pend = [], 0, 4 if div or divq else 0, []
    for d in divq:
        n, q, falta = votar(d, dec, valor_qere, lambda x, y: x.replace('?', '') == y.replace('?', ''), (d['A'], False), lambda x: (x[0], True))
        if not n and falta and arranjo(col).get('certeza'):       # a margem não foi lida: a nota sai como não conferida
            n, falta = 2 if visto else 1, None
        q, incerto = q if isinstance(q, tuple) else (q, '?' in q)
        notas[d['_ch']] = (d['_n'], q, incerto)
        if d['id'] in explica:                          # nota sobre a margem: fica na letra que leva o qere
            i = d['_ch'][0]
            A[i] = dict(A[i], notas=A[i].get('notas', []) + [com_controle(explica[d['id']], col, C, projetar(inverter(ac), i))])
        nivel = min(nivel, n)
        if falta:
            pend.append((d['id'], falta))
    if not lida:
        nivel = 0
        pend.append(('margem', 'faltam as leituras da margem'))
    for (i, mais), nota in notas.items():
        A[i] = dict(A[i], qere=A[i].get('qere', []) + [(mais, *nota)])
    for d in div:
        i1, i2 = d['_i']
        final += A[pos:i1]
        pos, velho = i2, A[i1:i2]
        if d['tipo'] == 'lacuna':                      # nunca se preenche com o controle
            final += velho
            continue
        n, novo, falta = votar(d, dec, lambda t, o: [] if t == '∅' else ler_sinais(t, o), igual, velho,
                               lambda x: [dict(s, duvida=True) for s in x])
        if falta:
            pend.append((d['id'], falta))
        nivel = min(nivel, n)
        for k, s in enumerate(novo):
            base = velho[k] if k < len(velho) else {'novo': k > 0 and s['novo'] or len(novo) == len(d.get('_novo', ())) and d['_novo'][k], 'linha': d['linha']}
            final.append(dict(s, linha=base['linha'], novo=base['novo'], qere=base.get('qere', [])))
        mais = maioria({r: [] if t == '∅' else ler_sinais(t) for r, t in dec.get(d['id'], {}).items()}, igual)
        if mais and final and not igual(novo, mais[0]):     # quem lê a transcrição sempre fica sabendo
            t = ''.join(grupo(dict(s, s=s['s'] - set(FINAIS))) for s in mais[0])
            aviso = (f'{mais[1]} revisores leram aqui {t}.', f'{mais[1]} reviewers read {t} here.') if t else (f'{mais[1]} revisores não leram letra nenhuma aqui.', f'{mais[1]} reviewers read no letter here.')
            final[-1]['notas'] = final[-1].get('notas', []) + [com_controle(aviso, col, C, projetar(inverter(ac), i1))]
        if d['id'] in explica and final:
            # letras que só o controle tem: a palavra é a delas, e não a da letra seguinte
            falta_ali = next((j1 for op, a1, a2, j1, j2 in ac if op == 'insert' and a1 == i1), None) if i1 == i2 else None
            final[-1]['notas'] = final[-1].get('notas', []) + [com_controle(explica[d['id']], col, C, falta_ali if falta_ali is not None else projetar(inverter(ac), i1), projetar(inverter(ac), i2 - 1) if i2 > i1 + 1 else None)]
        resto = [q for s in velho[len(novo):] for q in s.get('qere', [])]   # a letra que levava a nota caiu
        if resto and pos < len(A):
            A[pos] = dict(A[pos], qere=resto + A[pos].get('qere', []))
        elif resto and final:
            final[-1]['qere'] = final[-1].get('qere', []) + resto
        if len(novo) < len(velho) and any(s['novo'] for s in velho[len(novo):]) and pos < len(A):
            A[pos] = dict(A[pos], novo=True)
    final += A[pos:]
    # no nome divino, o ponto do ḥolam fica entre o he e o vav: se o vav já tem vogal, o ponto é do he
    for h, v in zip(final, final[1:]):
        if h['c'] == 'ה' and v['c'] == 'ו' and '\u05b9' in v['s'] and v['s'] & VOGAIS - {'\u05b9', '\u05bc'}:
            h['s'], v['s'] = h['s'] | {'\u05b9'}, v['s'] - {'\u05b9'}
    for lin, x in releituras(col['coluna']).items():
        na = [i for i, s in enumerate(A) if s['linha'] == lin]
        i = max((i for i in na if A[i]['duvida']), default=None)
        nf = [k for k, s in enumerate(final) if s['linha'] == lin]
        if x['nota'] and i is not None and len(nf) == len(na):       # a nota fica na última letra incerta da linha
            k = nf[na.index(i)]
            final[k]['notas'] = final[k].get('notas', []) + [com_controle((x['nota'], x['nota_en']), col, C, projetar(inverter(ac), i))]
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
    divisao_do_controle(final, C, mapa)
    entre = lambda x, k: com_controle(x, col, C, mapa.get(k, 0), fins='\u05be\u05c0')     # a nota é sobre esses sinais: a palavra os leva
    divisao(col['coluna'], final, entre)
    entre_palavras(col, final, C, dono, mapa, entre)
    final, donos, mapa = trechos(col, final, donos, mapa)
    gaya_secundaria(final, donos, C, mapa, col['parcial_fim'] != '1')
    merkha_do_tevir(final, donos, col['parcial_inicio'] != '1')
    no_fim = lambda x, k: tuple(re.sub(r'\.$', '\u05c3.', y) for y in com_controle(x, col, C, mapa.get(k, 0)))      # Leningrado o traz ali
    sof_pasuq(col['coluna'], final, donos, no_fim)
    if arranjo(col).get('certeza') and not div + divq:      # nada a decidir nesta coluna
        nivel = 2 if visto else 1
    falta = pendencias_divisao(col['coluna'])
    if falta:
        nivel, pend = min(nivel, 3), pend + falta
    return final, donos, NIVEL[nivel], pend, sum(d['triagem'] == 'regra' and d['id'] not in dec for d in div)


# ---------- OSIS ----------
def nota_osis(ketiv, q):
    mais, _, valor, incerto = q
    if valor in (SEM_NOTA, ILEGIVEL):
        lido = f'<rdg type="x-qere-{"sem-nota" if valor == SEM_NOTA else "ilegivel"}"/>'
    elif valor == NAO_LIDO:
        lido = '<rdg type="x-qere"/>'              # escrito e não lido
    else:
        v = escape(valor.replace('?', ''))
        lido = '<rdg type="x-qere">' + (f'<seg type="x-duvidosa">{v}</seg>' if incerto else v) + '</rdg>'
    cat = '' if mais else f'<catchWord>{ketiv}</catchWord>'
    return f'<note type="variant"{" subType=" + chr(34) + "x-incerta" + chr(34) if incerto else ""}>{cat}{lido}</note>'


def osis(col, camada, res=None):
    final, donos, nivel, _, regra = res or resolver(col)
    return em_osis(final, donos, camada, f'Códice de Alepo: {col["coluna"]} ({camada})',
                   f'Nível: {nivel}. ' + (f'{regra} ponto(s) aceito(s) por regra, sem revisor. ' if regra else '') + (aviso_divisao([col['coluna']]) if continua(col['coluna'], 'A') else '') + (AVISO_MARGEM if arranjo(col).get('margem') else '') + col['nota'])


FOLHA_PERDIDA = '<seg type="x-lacuna" subType="x-folha-perdida">[…]</seg>'   # nos livros lidos por programa, também trecho não achado


REPO = 'https://github.com/Marhc/aleppo-codex-osis'
DIREITOS = 'CC0 1.0'


def em_osis(final, donos, camada, titulo, descricao, corte=('', ''), origem=False):
    """OSIS de letras já decididas. Se elas dizem de que página e coluna são ('pagina'), cada mudança vira um marco.

    corte: se o códice perdeu a folha antes do começo, ou depois do fim, no meio de um versículo."""
    ver = {'consoantes': set(), 'vogais': VOGAIS, 'completo': VOGAIS | ACENTOS}[camada]
    livro, cap = donos[0].split('.')[0], None
    obra = 'AleppoImg'
    L = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace">',
         f'<osisText osisIDWork="{obra}" osisRefWork="Bible" xml:lang="he">',
         f'<header><work osisWork="{obra}">',
         f'<title>{escape(titulo)}</title>',
         f'<description>{escape(descricao)}</description>',
         f'<identifier type="OSIS">Bible.{obra}</identifier>' + (f'<identifier type="URL">{REPO}</identifier><rights>{DIREITOS}</rights>' if origem else '') + '<refSystem>Bible</refSystem></work></header>',
         f'<div type="book" osisID="{livro}">']
    aberto, linha, onde, texto, i = None, None, None, '', 0
    espera = []                                   # notas de qere à espera da última palavra do ketiv: [faltam, ketiv, nota]
    def fecha():
        if aberto:
            L.append(f'<verse osisID="{aberto}">{texto.strip()}</verse>')
    while i < len(final):
        k = i + 1
        while k < len(final) and not final[k]['novo'] and donos[k] == donos[i]:
            k += 1
        if donos[i] != aberto:
            fecha()
            texto, aberto = FOLHA_PERDIDA + ' ' if corte[0] and not i else '', donos[i]
            if aberto.split('.')[1] != cap:
                if cap:
                    L.append('</chapter>')
                cap = aberto.split('.')[1]
                L.append(f'<chapter osisID="{livro}.{cap}">')
        p, dentro = FOLHA_PERDIDA + ' ' * (final[i]['buraco'] != 'junto') if final[i].get('buraco') else '', ''
        for s in final[i:k]:
            if (s.get('pagina'), s['linha']) != (onde, linha):
                marco = f'<milestone type="column" n="{escape(s["pagina"])}"/>' if s.get('pagina') != onde else ''
                onde, linha = s.get('pagina'), s['linha']
                marco += f'<milestone type="line" n="{escape(linha)}"/>'
                if dentro:
                    dentro += marco
                else:
                    p += marco
            dentro += LACUNA + ordenar(s['s'] & ver & set(FINAIS)) if s['c'] == LACUNA else s['c'] + ordenar(s['s'] & ver)
        dentro = re.sub(LACUNA + '+', lambda m: f'<seg type="x-lacuna" subType="x-{len(m[0])}">[{"." * len(m[0])}]</seg>', dentro)
        if any(s['duvida'] for s in final[i:k]):
            dentro = f'<seg type="x-duvidosa">{dentro}</seg>'
        if final[k - 1].get('buraco_fim'):
            dentro += ' ' * (final[k - 1]['buraco_fim'] != 'junto') + FOLHA_PERDIDA
        novas = [q for s in final[i:k] for q in s.get('qere', []) if q[2] != SEM_NOTA or q[3]]
        espera += [[q[1], '', q] for q in novas]
        so_letras = ''.join(s['c'] for s in final[i:k]).replace(LACUNA, '.')
        if any(not q[0] for _, _, q in espera):
            dentro = f'<seg type="x-ketiv">{dentro}</seg>'
        for e in espera:
            e[0] -= 1
            e[1] = (e[1] + ' ' + so_letras).strip()
            if not e[0]:
                dentro += nota_osis(e[1], e[2])
        espera = [e for e in espera if e[0]]
        dentro += ''.join(f'<note type="x-leitura" xml:lang="{l}">{escape(t)}</note>' for s in final[i:k] for par in s.get('notas', []) for l, t in zip(('pt', 'en'), par))
        if texto and not re.sub('<note.*?</note>|<[^>]*>', '', texto).endswith('\u05be'):
            texto += ' '
        texto += p + dentro
        i = k
    if corte[1]:
        texto += ' ' + FOLHA_PERDIDA
    fecha()
    L += ['</chapter>', '</div>', '</osisText>', '</osis>', '']
    xml = '\n'.join(L)
    ET.fromstring(xml.encode())
    return xml


# ---------- livros ----------
SITUACAO = {'rascunho': 'draft', 'automatico': 'automatic', 'triado': 'triaged', 'provisorio': 'provisional', 'revisto': 'reviewed'}
POR_EXTENSO = {'automatico': 'automático', 'provisorio': 'provisório'}               # o código do nível não leva acento


def livros():
    p = P('livros.csv')
    return ler_csv(p) if os.path.exists(p) else []


NOMES = {'Deut': ('Deuteronômio', 'Deuteronomy'), 'Josh': ('Josué', 'Joshua'), 'Judg': ('Juízes', 'Judges'), '1Sam': ('1 Samuel', '1 Samuel'), '2Sam': ('2 Samuel', '2 Samuel'),
         '1Kgs': ('1 Reis', '1 Kings'), '2Kgs': ('2 Reis', '2 Kings'), 'Isa': ('Isaías', 'Isaiah'), 'Jer': ('Jeremias', 'Jeremiah'), 'Ezek': ('Ezequiel', 'Ezekiel'),
         'Hos': ('Oseias', 'Hosea'), 'Joel': ('Joel', 'Joel'), 'Amos': ('Amós', 'Amos'), 'Obad': ('Obadias', 'Obadiah'), 'Jonah': ('Jonas', 'Jonah'), 'Mic': ('Miqueias', 'Micah'),
         'Nah': ('Naum', 'Nahum'), 'Hab': ('Habacuque', 'Habakkuk'), 'Hag': ('Ageu', 'Haggai'), 'Zech': ('Zacarias', 'Zechariah'), 'Mal': ('Malaquias', 'Malachi'),
         '1Chr': ('1 Crônicas', '1 Chronicles'), '2Chr': ('2 Crônicas', '2 Chronicles'), 'Ruth': ('Rute', 'Ruth'), 'Song': ('Cântico dos Cânticos', 'Song of Songs'), 'Ps': ('Salmos', 'Psalms'), 'Job': ('Jó', 'Job'), 'Prov': ('Provérbios', 'Proverbs')}


def livros_sozinhos(preparo=False):
    """Livros que os leitores leram página a página, na ordem do códice. Podem ter buracos: folhas perdidas ou trechos não lidos.
    Os de arranjo em preparo só entram com preparo: não se avisa, não se publica e não se gera nada deles."""
    por, tem = {}, {x['livro'] for x in livros()}
    ordem = lambda c: (lambda m: (int(m[1]), int(m[2]), int(c['y'])))(re.match(r'p(\d+)-(\d)(\w)$', c['coluna']))
    cols = [c for c in colunas() if re.match(r'p\d+-\d\w$', c['coluna']) and arranjo(c).get('certeza') and bool(arranjo(c).get('preparo')) <= preparo and pronta(c)]
    for c in sorted(cols, key=ordem):
        por.setdefault(c['inicio'].split('.')[0], []).append(c['coluna'])
    return [{'livro': l, 'nome': NOMES.get(l, (l, l))[0], 'nome_en': NOMES.get(l, (l, l))[1], 'colunas': ' '.join(ns), 'sozinho': '1',
             'nota': 'Texto lido e decidido por programas, sem revisão humana. […] marca o que falta: folha perdida ou trecho que os leitores não acharam.',
             'nota_en': 'Read and decided by programs, with no human review. […] marks what is missing: a lost leaf or a passage the readers did not find.'}
            for l, ns in por.items() if l not in tem]


PRONTO = (0.47, 0.4)       # abaixo do primeiro corte, o ponto pede um examinador; abaixo do segundo, dois. Pago ou gratuito, tanto faz


def faltam(livro, cs):
    """(versículos achados, os que faltam, como '22:51-22:54, 23:1') num livro lido por programa."""
    vs, g = _versos(livro['livro'], arranjo(cs[0])['controle']), []
    vistos = {v for c in cs for v in vs[vs.index(c['inicio']):vs.index(c['fim']) + 1]} | {x['verso'] for x in ler_csv(P('trechos.csv')) if x['coluna'] in {c['coluna'] for c in cs}}
    for i, v in enumerate(vs):
        if v not in vistos:
            g = g[:-1] + [[g[-1][0], i]] if g and g[-1][1] == i - 1 else g + [[i, i]]
    curto = lambda i: vs[i].split('.', 1)[1].replace('.', ':')
    return len(vistos), ', '.join(curto(a) + ('' if a == b else '-' + curto(b)) for a, b in g)


def por_ler(livro, cs, pg):
    """Falta algum versículo numa página que existe, mas de que o programa retirou ou não achou um trecho (aviso em paginas.csv)?
    Sem aviso, a falta é de folha perdida."""
    vs = _versos(livro['livro'], arranjo(cs[0])['controle'])
    ruido = r'p\S+ retirada \([12] linha\(s\)\).*|.*livro poético.*'     # uma ou duas linhas: Massorá ou borda; ou trecho de outro livro
    com = {int(x['pagina']) for x in ler_csv(P('paginas.csv')) if any(not re.fullmatch(ruido, y) for y in x['avisos'].split('; ') if y)}
    fx = [(vs.index(c['inicio']), vs.index(c['fim']), p) for c, p in zip(cs, pg)]
    for i in set(range(len(vs))) - {i for a, b, _ in fx for i in range(a, b + 1)}:
        antes, depois = [p for _, b, p in fx if b < i], [p for a, _, p in fx if a > i]
        if com & set(range(max(antes) if antes else min(pg) - 1, (min(depois) if depois else max(pg) + 1) + 1)):
            return True
    return False


def sem_nota(col):
    """Há ponto que leitor/pesar.py ainda não mediu, e poderia?"""
    with open(P('pesos', col['coluna'] + '.json'), encoding='utf-8') as f:
        notas, S = json.load(f), preparar(col)[0]
    return any(d['id'] not in notas and d['tipo'] != 'lacuna' and len({x['linha'] for x in S[d['_i'][0]:d['_i'][1]]}) < 2 for d in divergencias(col))


def faltam_exames(col, div, ex):
    """Quantos pontos já triados ainda não tiveram os examinadores que PRONTO pede. Certeza 0 é ponto que não se pôde medir: não vai a exame."""
    cortes = arranjo(col).get('examinadores', {})
    viu = lambda n, d: d['id'] in ex[n] or d['certeza_leitores'] < cortes.get(n, 0)      # o examinador vê de uma vez a coluna, até o corte dele
    return sum(sum(viu(n, d) for n in ex) < sum(d['certeza_leitores'] < c for c in PRONTO)
               for d in div if d.get('triagem') == 'certeza' and d['certeza_leitores'])


def curtos(livro):
    """Versículos em que a leitura tem 10 letras ou mais a menos que o controle, quase sempre uma linha que o programa não achou na foto,
    ou 8 ou mais a mais, quase sempre um trecho repetido.
    Dos curtos, ficam fora os que têm lacuna e os vizinhos de folha perdida."""
    final, donos = montar(livro)[:2]
    tem = collections.Counter(v for s, v in zip(final, donos) if 'א' <= s['c'] <= 'ת')
    lac = {v for s, v in zip(final, donos) if s['c'] == LACUNA}
    texto = lambda e: '' if e.tag == NS + 'note' else (e.text or '') + ''.join(texto(x) + (x.tail or '') for x in e)
    vs = [(v.get('osisID'), len(re.findall('[א-ת]', texto(v)))) for v in ET.fromstring(livro_controle(livro['livro'], arranjo(next(c for c in colunas() if c['coluna'] == livro['colunas'].split()[0]))['controle'])).iter(NS + 'verse')]
    borda = lambda i: any(v not in tem for v, _ in vs[max(i - 1, 0):i + 2])
    return [v.split('.', 1)[1].replace('.', ':') for i, (v, n) in enumerate(vs) if v in tem and (n - tem[v] >= 10 and v not in lac and not borda(i) or tem[v] - n >= 8)]


def prontos():
    """Livros que uma pessoa já pode rever: todas as páginas lidas, os pontos menos certos examinados e nenhuma nota por refazer."""
    sys.path.insert(0, P('leitor'))
    import registrar
    cols, falta = {c['coluna']: c for c in colunas()}, set(map(int, registrar.pendentes()))
    for livro in livros_sozinhos():
        cs = [cols[n] for n in livro['colunas'].split()]
        pg = [int(re.match(r'p(\d+)', c['coluna'])[1]) for c in cs]
        if falta & set(range(min(pg) - 1, max(pg) + 2)) or por_ler(livro, cs, pg) or any(map(sem_nota, cs)):
            continue
        n = 0
        for c in cs:
            div = triar(c, divergencias(c), {})
            if faltam_exames(c, div, exames(c)):
                break
            dec = decisoes(c['coluna'])
            n += sum(d.get('triagem') == 'certeza' and d['certeza'] < d['_marca'] and d['id'] not in dec for d in div)
        else:
            vistos, g = faltam(livro, cs)
            yield {'faltam': g, 'curtos': ', '.join(curtos(livro)), 'versiculos': vistos, 'livro': livro['livro'], 'nome': livro['nome'], 'nome_en': livro['nome_en'], 'paginas': f'{min(pg)}-{max(pg)}', 'pontos': n}


def montar(livro, ev=None):
    """(letras, versículos, nível, números) de um livro inteiro de livros.csv, ou None se ainda falta leitura. O nível é o da pior coluna."""
    cols = {c['coluna']: c for c in colunas()}
    partes = [cols[n] for n in livro['colunas'].split()]
    if not all(map(pronta, partes)):
        return None
    final, donos, niveis, regra, dec, cert, disc, folha = [], [], [], 0, 0, 0, 0, '?'
    for c in partes:
        f, d, n, pend, r = resolver(c, ev)
        disc += sum(p[1] in (DISCORDA, MAIORIA) for p in pend)
        if livro.get('sozinho') and f:
            if donos and not emenda(livro, anterior, c, partes):
                f[0].update(buraco=f[0].get('buraco') or 'solto', novo=True)
                if anterior['parcial_fim'] and donos[-1] != d[0] and not acaba(final, donos[-1], arranjo(c)['controle']):       # a folha acaba no meio de um versículo, e o resto dele se perdeu
                    final[-1]['buraco_fim'] = final[-1].get('buraco_fim') or 'solto'
            anterior = c
        pg = re.search(r'/page(\d+)-', c['imagem_url'])
        k = 3 - int((int(c['x']) + int(c['l']) / 2) / int(c['largura']) * 3)
        folha = pg[1] if pg else folha                      # recorte avulso: está na mesma página da parte anterior
        for s in f:
            s['pagina'] = f'{folha}.{k}'
        final += f
        donos += d
        regra += r
        dec += len(decisoes(c['coluna']))
        # num livro que uma pessoa reviu, a parte sem nenhum ponto a decidir não baixa o nível
        if n != 'automatico' or livro.get('sozinho') or any(d['triagem'] == 'certeza' and d['certeza'] < d['_marca'] and d['id'] not in decisoes(c['coluna']) for d in triar(c, divergencias(c), ev)):
            niveis.append(n)
        cert += sum(d.get('triagem') == 'certeza' and d['id'] not in decisoes(c['coluna']) for d in triar(c, divergencias(c), ev)) if arranjo(c).get('certeza') else 0
    vistos = [v for i, v in enumerate(donos) if not i or donos[i - 1] != v]
    inteiro = lambda k, c, v: '1' if c['parcial_' + k] or c[k] != v else ''
    todos = [v.get('osisID') for v in ET.fromstring(livro_controle(livro['livro'], arranjo(partes[0])['controle'])).iter(NS + 'verse')]
    i = todos.index(vistos[0]) if vistos and vistos[0] in todos else 0
    if not livro.get('sozinho') and (vistos != todos[i:i + len(vistos)] or i + len(vistos) != len(todos) and not livro.get('perdido') or i and not livro.get('perdido')):
        raise SystemExit(f'livros.csv, {livro["livro"]}: faltam ou sobram versículos: {sorted(set(vistos) ^ set(todos)) or "fora de ordem"}')
    nivel = min(niveis or ['automatico'], key=list(SITUACAO).index)
    duv = [donos[a] for a, b in palavras(final) if any(s['duvida'] for s in final[a:b])]
    lac = sum(s['c'] == LACUNA for s in final)
    return final, donos, nivel, {'versiculos': len(set(vistos)), 'palavras': len(palavras(final)), 'decididos': dec, 'regra': regra, 'certeza': cert, 'duvidas': duv, 'lacunas': lac, 'discordam': disc, 'corte': (inteiro('inicio', partes[0], todos[0]), inteiro('fim', partes[-1], todos[-1]))}


def acaba(final, verso, texto):
    """O texto chega às últimas letras do versículo?"""
    return ''.join(s['c'] for s in final[-4:]) == ''.join(s['c'] for s in controle(verso, verso, None, texto)[0][1][-4:])


def emenda(livro, a, b, partes):
    """A coluna b continua a coluna a, sem que falte versículo entre as duas?"""
    ids = _versos(livro['livro'], arranjo(partes[0])['controle'])
    i, j = ids.index(a['fim']), ids.index(b['inicio'])
    return i == j and a['parcial_fim'] == b['parcial_inicio'] == '1' or j == i + 1 and not a['parcial_fim'] and not b['parcial_inicio']


_VERSOS = {}


def _versos(livro, texto):
    if (livro, texto) not in _VERSOS:
        _VERSOS[livro, texto] = [v.get('osisID') for v in ET.fromstring(livro_controle(livro, texto)).iter(NS + 'verse')]
    return _VERSOS[livro, texto]


SO_SINAIS = '# Uma pessoa conferiu só alguns sinais entre palavras / A person has checked only some signs between words'
SO_SINAIS_E_TRECHOS = '# Uma pessoa conferiu só alguns sinais entre palavras e poucos trechos / A person has checked only some signs between words and a few passages'


def saidas_livro(livro, ev=None):
    m = montar(livro, ev)
    if not m:
        return
    final, donos, nivel, q = m
    for cam in ('consoantes', 'vogais', 'completo'):
        desc = (f'Situação: {nivel} / Status: {SITUACAO[nivel]}. ' + (f'{q["regra"]} ponto(s) aceito(s) por regra, sem revisor. ' if q['regra'] else '')
                + ''.join(a for a, ha in ((aviso_divisao(livro['colunas'].split()), livro.get('sozinho') and any(continua(c, 'A') for c in livro['colunas'].split())), (AVISO_MARGEM, livro.get('sozinho') and any(arranjo(c).get('margem') for c in colunas() if c['coluna'] in livro['colunas'].split()))) if ha)
                + 'Marcos de coluna: página do PDF do Commons e coluna, da direita para a esquerda. ' + livro['nota'])
        yield P('saida', 'livros', f'{livro["livro"]}.{cam}.osis.xml'), em_osis(final, donos, cam, f'Códice de Alepo: {livro["nome"]} / Aleppo Codex: {livro["nome_en"]} ({cam})', desc, q['corte'], True)
    L = [f'# Códice de Alepo: {livro["nome"]} / Aleppo Codex: {livro["nome_en"]}', f'# Situação: {nivel} / Status: {SITUACAO[nivel]}', f'# {DIREITOS}. {REPO}', '# [?] depois da palavra: leitura incerta / uncertain reading', '# […]: folha perdida / lost leaf' + ('; ou trecho não achado / or passage not found' if livro.get('sozinho') else ''), *([(SO_SINAIS_E_TRECHOS if tem_trechos(livro['colunas'].split()) else SO_SINAIS) if por_pessoa(livro['colunas'].split()) else '# Nenhuma pessoa reviu este texto / No person has reviewed this text'] if livro.get('sozinho') else []), '']
    porv = {}
    for a, b in palavras(final):
        antes, fim = final[a].get('buraco'), final[b - 1].get('buraco_fim')
        t = (('[…]' if antes == 'junto' else '[…] ') if antes else '') + grupo_texto(final[a:b]) + ('[?]' if any(s['duvida'] for s in final[a:b]) else '') + (('[…]' if fim == 'junto' else ' […]') if fim else '')
        v = porv.setdefault(donos[a], '')
        porv[donos[a]] = v + ('' if not v or v.endswith('\u05be') else ' ') + t
    rodape = [f'# {donos[a].replace(".", " ", 1).replace(".", ":")} {grupo_texto(final[a:b])}: {pt} / {en}' for a, b in palavras(final) for s in final[a:b] for pt, en in s.get('notas', [])]
    if q['corte'][0]:
        porv[donos[0]] = '[…] ' + porv[donos[0]]
    if q['corte'][1]:
        porv[donos[-1]] += ' […]'
    L += [f'{v.replace(".", " ", 1).replace(".", ":")}\t{t}' for v, t in porv.items()]
    if rodape:
        L += ['', '# Notas / Notes', *rodape]
    yield P('saida', 'livros', f'{livro["livro"]}.txt'), '\n'.join(L) + '\n'
    if not livro.get('sozinho'):
        yield P('revisao', 'livros', f'{livro["livro"]}.html'), pagina_livro(livro, ev)


def diferencas(livro):
    """Palavras de saida/livros/ que diferem do controle em letra, vogal ou daguesh. Acentos não entram. Serve só para achar o que conferir na foto."""
    fora = re.compile('[^\u05d0-\u05ea\u05b0-\u05bc\u05c1\u05c2\u05c7]')
    partes = lambda t: [g[0] + ''.join(sorted(fora.sub('', g[1:]))) for g in re.findall('[\u05d0-\u05ea][^\u05d0-\u05ea]*', t)]
    vs = _versos(livro, 'leningrado')
    ctl = {v: partes(grupo_texto(x)) for v, x in controle(vs[0], vs[-1], None, 'leningrado')}
    with open(P('saida', 'livros', livro + '.txt'), encoding='utf-8') as f:
        linhas = [l.rstrip('\n').split('\t') for l in f if l.startswith(livro + ' ') and '\t' in l]
    for r, t in linhas:
        palavras_, letras_, dono, visto = re.split('[ \u05be]', re.sub(r'\{.*?\}', '', t)), [], [], {}
        for i, w in enumerate(palavras_):
            g = partes(w)
            letras_ += g
            dono += [i] * len(g)
        c = ctl[r.replace(' ', '.').replace(':', '.')]
        for op, i, j, k, m in difflib.SequenceMatcher(None, letras_, c, False).get_opcodes():
            if op != 'equal' and dono:
                visto.setdefault(dono[min(i, len(dono) - 1)], []).append(f'{" ".join(letras_[i:j]) or "∅"} / {" ".join(c[k:m]) or "∅"}')
        for i, x in visto.items():
            print(r, palavras_[i], '; '.join(x)[:100], sep='\t')


def omissoes(livro):
    """Trechos de duas letras ou mais que o controle tem e saida/livros/ não, em versículos sem […] nem [.]: a pessoa olha a foto."""
    with open(P('saida', 'livros', livro + '.txt'), encoding='utf-8') as f:
        linhas = [l.rstrip('\n').split('\t') for l in f if l.startswith(livro + ' ') and '\t' in l]
    letras_ = lambda t: ''.join(c for c in t if 'א' <= c <= 'ת')
    for r, t in linhas:
        v = r.replace(' ', '.').replace(':', '.')
        a, b = ''.join(s['c'] for s in controle(v, v, None, 'leningrado')[0][1]), letras_(re.sub(r'\{.*?\}', '', t))
        if '…' in t or '[.' in t:
            continue
        for op, i, j, k, m in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
            if op != 'equal' and (j - i) - (m - k) >= 2:
                print(f'{r}\t{a[max(0, i - 8):i]}[{a[i:j]}]{a[j:j + 8]}\t{b[k:m]}')


def edicao(livro, n, pasta):
    """Copia para a pasta os arquivos do livro com a citação desta versão no cabeçalho, e escreve a citação para o texto da publicação."""
    nivel, ano = montar(livro)[2], datetime.date.today().year
    url = f'{REPO}/releases/tag/texto-{livro["livro"]}-{SITUACAO[nivel]}-v{n}'
    cita = [f'Códice de Alepo: {livro["nome"]}. Transcrição diplomática, situação: {POR_EXTENSO.get(nivel, nivel)}, versão {n}. {ano}. {url}',
            f'Aleppo Codex: {livro["nome_en"]}. Diplomatic transcription, status: {SITUACAO[nivel]}, version {n}. {ano}. {url}']
    marca = {'txt': (f'# {DIREITOS}. {REPO}\n', ''.join(f'# {t}: {c}\n' for t, c in zip(('Como citar', 'How to cite'), cita))),
             'xml': (f'<rights>{DIREITOS}', f'. Como citar: {escape(cita[0])} / How to cite: {escape(cita[1])}')}
    os.makedirs(pasta, exist_ok=True)
    for arq in ('txt', 'consoantes.osis.xml', 'vogais.osis.xml', 'completo.osis.xml'):
        with open(P('saida', 'livros', f'{livro["livro"]}.{arq}'), encoding='utf-8') as f:
            t = f.read()
        a, b = marca[arq[-3:]]
        if t.count(a) != 1:
            raise SystemExit(f'{livro["livro"]}.{arq}: sem o cabeçalho esperado; refaça com "livro"')
        gravar(os.path.join(pasta, f'{livro["livro"]}.{arq}'), t.replace(a, a + b))
    print(f"""
## Como citar / How to cite

A CC0 não exige crédito, mas pedimos que cite a versão usada. / CC0 does not require credit, but please cite the version you used.

> {cita[0]}

> {cita[1]}""")


def grupo_texto(S):
    return re.sub(LACUNA + '+', lambda m: f'[{"." * len(m[0])}]', ''.join(LACUNA + ordenar(s['s'] & set(FINAIS)) if s['c'] == LACUNA else grupo(s) for s in S))


def notas_sozinho(livro, m):
    """Texto da publicação de um livro que nenhuma pessoa reviu."""
    final, _, nivel, q = m
    if nivel != 'automatico':
        raise SystemExit(f'{livro["livro"]}: nível {nivel}; não se publica por aqui')
    cols, L = {c['coluna']: c for c in colunas()}, livro['livro']
    cs = [cols[n] for n in livro['colunas'].split()]
    _, falta = faltam(livro, cs)
    ler = falta and por_ler(livro, cs, [int(re.match(r'p(\d+)', c['coluna'])[1]) for c in cs])
    cortes, inc, mil = sum(bool(s.get('buraco')) + bool(s.get('buraco_fim') and not t.get('buraco')) for s, t in zip(final, final[1:] + [{}])), len(q['duvidas']), lambda n, p: f'{n:,}'.replace(',', p)
    x = next((x for x in ler_csv(P('medidas.csv')) if x['livro'] == L), None)
    pc = lambda n: f'{100 - 100 * int(n) / int(x["sinais"]):.2f}%'
    mam = x and x.get('por') == 'mam'
    n = sum(len(releituras(c['coluna'])) for c in cs)
    reler = (f'- {n} linhas foram lidas por uma IA geral, comparando a leitura com Leningrado. A lista está em releituras.csv.\n',
             f'- {n} lines were read by a general AI, comparing the reading with Leningrad. They are listed in releituras.csv.\n') if n else ('', '')
    pessoa = ('uma pessoa conferiu só alguns sinais entre palavras', 'a person has checked only some signs between words') if por_pessoa(livro['colunas'].split()) else ('nenhuma pessoa reviu', 'no person has reviewed it')
    if tem_trechos(livro['colunas'].split()):
        pessoa = ('uma pessoa conferiu só alguns sinais entre palavras e poucos trechos', 'a person has checked only some signs between words and a few passages')
    sof = ('O sof pasuq não foi transcrito, e as notas', 'The sof pasuq is not transcribed, and the marginal')
    mudou = ('', '')
    if tem_sof_pasuq(livro['colunas'].split()):
        vistos = sum(y['coluna'] in cs_ and y['por'] != 'classificador' for cs_ in [set(livro['colunas'].split())] for y in ler_csv(P('sof-pasuq.csv')))
        sof = (f'O sof pasuq foi lido na foto: em {vistos} fins de versículo por uma pessoa, e nos demais por um classificador treinado no próprio códice. Onde o códice não o traz, o texto também não. As notas',
               f'The sof pasuq was read on the photograph: at {vistos} verse ends by a person, and at the others by a classifier trained on the codex itself. Where the codex does not have it, neither does the text. The marginal')
        tr = (', e trechos que os leitores tinham pulado entraram ou levam […]', ', and passages that the readers had skipped were added or carry […]') if tem_trechos(livro['colunas'].split()) else ('', '')
        mudou = (f'- **Mudou, em relação às versões de dezembro de 2026:** entrou o sof pasuq; maqqef e paseq duvidosos foram conferidos na foto{tr[0]}. O traço de tom secundário recebe o código de gaʿya ou de merkha conforme a acentuação da palavra, como explica o METODO.md.\n',
                 f'- **Changed since the December 2026 versions:** the sof pasuq was added; doubtful maqqefs and paseqs were checked on the photograph{tr[1]}. The stroke of secondary stress is encoded as gaʿya or merkha according to the accentuation of the word, as METODO.md explains.\n')
    print(f"""**Situação: automático** (lido e decidido por programas; {pessoa[0]}).
**Status: automatic** (read and decided by programs; {pessoa[1]}).

## Português

{livro['nome']}, {'o que os leitores acharam nas fotografias' if ler else 'em tudo o que resta dele, transcrito das fotografias' if falta else 'inteiro, transcrito das fotografias'} do Códice de Alepo: {mil(q['versiculos'], '.')} versículos, {mil(q['palavras'], '.')} palavras (contando à parte as unidas por maqqef), com vogais, acentos e quebras de linha do manuscrito.

- **Pode ter erros.** Serve para consulta e para quem quiser ajudar a rever; não o cite como leitura segura do códice.
- Palavras incertas (certeza calculada abaixo de 90%): {mil(inc, '.')}, {f"{100 * inc / q['palavras']:.1f}".replace('.', ',')}% do total. Levam [?] no texto.
- Versículos que faltam: {falta + (' (folha perdida, ou trecho que os leitores não acharam)' if ler else ' (folhas perdidas do códice)') if falta else 'nenhum'}.{f' Há ainda {cortes} ponto(s) marcados com […], onde pode faltar uma linha ou mais.' if cortes else ''}{f' O códice não traz {OMITIDOS[L][0]}, e não é folha perdida: o texto passa direto ao versículo seguinte.' if L in OMITIDOS else ''}
""" + (f"- Medida: {pc(x['near']).replace('.', ',')} de concordância com o {'MAM (Miqra according to the Masorah)' if mam else 'near-Aleppo'} e {pc(x['leningrado']).replace('.', ',')} com o Códice de Leningrado, em {mil(int(x['sinais']), '.')} letras, vogais e acentos ({x['data']}). O {'MAM' if mam else 'near-Aleppo'} serviu só para medir{' e para escolher que maqqef conferir na foto' if por_pessoa(livro['colunas'].split()) else ''}.\n" if x else '') + f"""- Dois modelos treinados em Alepo fizeram as leituras, e IAs gerais examinaram os pontos menos certos. A divisão de palavras, o maqqef e o paseq vêm do Códice de Leningrado{', salvo onde a foto mostrou outra coisa' if por_pessoa(livro['colunas'].split()) else ''}. Leningrado também pesa na escolha: onde Alepo difere dele, o risco de erro é maior.
{reler[0]}{mudou[0]}- {sof[0]} da margem não foram lidas: o qere, quando há, vem de Leningrado e sai como não conferido.

## English

{livro['nome_en']}, {'as far as the readers found it in the photographs' if ler else 'all that survives of it, transcribed from photographs' if falta else 'complete, transcribed from photographs'} of the Aleppo Codex: {mil(q['versiculos'], ',')} verses, {mil(q['palavras'], ',')} words (those joined by maqqef counted apart), with vowels, accents and the manuscript's line breaks.

- **It may contain errors.** Use it for consultation, or to help review it; do not cite it as a secure reading of the codex.
- Uncertain words (computed certainty below 90%): {mil(inc, ',')}, {100 * inc / q['palavras']:.1f}% of the total. They carry [?] in the text.
- Missing verses: {falta + (' (a lost leaf, or a passage the readers did not find)' if ler else ' (lost leaves of the codex)') if falta else 'none'}.{f' There are also {cortes} place(s) marked […], where one or more lines may be missing.' if cortes else ''}{f' The codex does not have {OMITIDOS[L][0]}, and no leaf is lost there: the text goes straight on to the next verse.' if L in OMITIDOS else ''}
""" + (f"- Measure: {pc(x['near'])} agreement with {'MAM (Miqra according to the Masorah)' if mam else 'near-Aleppo'} and {pc(x['leningrado'])} with the Leningrad Codex, over {mil(int(x['sinais']), ',')} letters, vowels and accents ({x['data']}). {'MAM' if mam else 'Near-Aleppo'} was used only for measuring{' and for choosing which maqqefs to check in the photograph' if por_pessoa(livro['colunas'].split()) else ''}.\n" if x else '') + f"""- Two models trained on Aleppo made the readings, and general AIs examined the least certain points. Word division, maqqef and paseq come from the Leningrad Codex{', except where the photograph showed otherwise' if por_pessoa(livro['colunas'].split()) else ''}. Leningrad also weighs in the choice: where Aleppo differs from it, the risk of error is higher.
{reler[1]}{mudou[1]}- {sof[1]} notes were not read: qere, where present, comes from Leningrad and is marked as unchecked.

## Arquivos / Files

- `{L}.completo.osis.xml`: texto completo / full text
- `{L}.vogais.osis.xml`: sem acentos / without accents
- `{L}.consoantes.osis.xml`: só consoantes / consonants only
- `{L}.txt`: um versículo por linha / one verse per line

Licença / License: CC0 1.0.""")


def notas_livro(osisid):
    """Texto da publicação de um livro, nas duas línguas."""
    livro = next((x for x in livros() + livros_sozinhos() if x['livro'] == osisid), None)
    m = livro and montar(livro)
    if not m:
        raise SystemExit(f'{osisid}: não está em livros.csv nem foi lido por programa, ou falta leitura')
    if livro.get('sozinho'):
        return notas_sozinho(livro, m)
    _, _, nivel, q = m
    if nivel == 'rascunho':
        raise SystemExit(f'{osisid} ainda é rascunho; não se publica')
    en, pela_certeza = SITUACAO[nivel], q['certeza']
    diz = {'automatico': ('lido e decidido por programas; nenhuma pessoa reviu', 'read and decided by programs; no person has reviewed it'),
           'triado': ('uma pessoa decidiu os pontos menos certos; os demais foram aceitos pela certeza calculada', 'one person decided the least certain points; the others were accepted by the computed certainty') if pela_certeza else ('parte dos pontos foi aceita por uma regra já provada, sem revisor', 'some flagged points were accepted by a rule already proved, with no reviewer'),
           'provisorio': ('um revisor humano decidiu todos os pontos apontados; falta um segundo revisor', 'one human reviewer decided every flagged point; a second reviewer is still needed'),
           'revisto': ('dois revisores independentes concordam em todos os pontos, ou uma terceira pessoa desempatou', 'two independent reviewers agree on every flagged point, or a third person settled it')}[nivel]
    onde = lambda: ', '.join(dict.fromkeys(v.split('.', 1)[1].replace('.', ':') for v in q['duvidas']))
    sem_nota = any(any(s['duvida'] for s in m[0][a:b]) and not any(s.get('notas') for s in m[0][a:b]) for a, b in palavras(m[0]))
    mudou = lambda campo, titulo: f'\n- {titulo}: {livro[campo]}' if livro.get(campo) else ''
    print(f"""**Situação: {POR_EXTENSO.get(nivel, nivel)}** ({diz[0]}).
**Status: {en}** ({diz[1]}).

## Português

{livro['nome'] + (', em tudo o que resta dele, transcrito' if any(q['corte']) else ', inteiro, transcrito')} das fotografias do Códice de Alepo: {q['versiculos']} versículos, {q['palavras']} palavras (contando à parte as unidas por maqqef), com vogais, acentos e quebras de linha do manuscrito.

- Pontos decididos por pessoas: {q['decididos']}. {'Aceitos pela certeza calculada: ' + str(pela_certeza) if pela_certeza else 'Aceitos por regra: ' + str(q['regra'])}.
{'- Pontos em que o segundo revisor discorda do primeiro: ' + str(q['discordam']) + '. Vale o primeiro até um desempate; a lista está em revisao/discordancias.csv.' + chr(10) if q['discordam'] else ''}- Palavras de leitura incerta: {len(q['duvidas'])}{' (' + onde() + '). Estão marcadas no texto' + ('' if sem_nota else ', com nota') if q['duvidas'] else ''}.
- Letras perdidas nas folhas que restam: {q['lacunas']}.{' Versículos em folhas perdidas do códice: ' + livro['perdido'] + '.' if livro.get('perdido') else ''}
- {livro['nota']}{mudou('mudou', 'O que mudou desde a versão anterior')}
- Só foram a revisão os pontos em que as leituras e o controle (Códice de Leningrado, OSHB/WLC) divergiam ou havia dúvida. Um erro em que todos coincidam pode ter passado.

## English

{'All that survives of ' + livro['nome_en'] if any(q['corte']) else livro['nome_en'] + ', complete'}, transcribed from photographs of the Aleppo Codex: {q['versiculos']} verses, {q['palavras']} words (those joined by maqqef counted apart), with vowels, accents and the manuscript's line breaks.

- Points decided by people: {q['decididos']}. {'Accepted by the computed certainty: ' + str(pela_certeza) if pela_certeza else 'Accepted by rule: ' + str(q['regra'])}.
{'- Points where the second reviewer disagrees with the first: ' + str(q['discordam']) + '. The first stands until a third person settles it; the list is in revisao/discordancias.csv.' + chr(10) if q['discordam'] else ''}- Words with an uncertain reading: {len(q['duvidas'])}{' (' + onde() + '). They are marked in the text' + ('' if sem_nota else ', with a note') if q['duvidas'] else ''}.
- Letters lost in the surviving leaves: {q['lacunas']}.{' Verses on lost leaves of the codex: ' + livro['perdido'] + '.' if livro.get('perdido') else ''}
- {livro['nota_en']}{mudou('mudou_en', 'Changes since the previous version')}
- Only points where the readings and the control text (Leningrad Codex, OSHB/WLC) differed, or were in doubt, went to review. An error shared by all of them may have gone unnoticed.

## Arquivos / Files

- `{osisid}.completo.osis.xml`: texto completo / full text
- `{osisid}.vogais.osis.xml`: sem acentos / without accents
- `{osisid}.consoantes.osis.xml`: só consoantes / consonants only
- `{osisid}.txt`: um versículo por linha / one verse per line

Licença / License: CC0 1.0.""")


# ---------- página de revisão ----------
def pagina(col, div, divq):
    itens = []
    for d in div:
        if d['tipo'] == 'lacuna':
            continue
        # opções sem dizer de quem são, em ordem que não denuncia a origem
        ops = sorted({d['A'] or '∅', d['B'] or '∅', d['controle'] or '∅'}, key=lambda o: sha256((d['id'] + o).encode()))
        itens.append({'id': d['id'], 'linha': d['linha'], 'contexto': re.sub(r'\[.*\]', '[ ]', d['contexto']) , 'opcoes': ops})
    for d in divq:
        ops = sorted({d['A'], d['B'], d['controle'], SEM_NOTA, ILEGIVEL}, key=lambda o: sha256((d['id'] + o).encode()))
        itens.append({'id': d['id'], 'linha': d['linha'], 'contexto': d['contexto'], 'opcoes': ops, 'qere': True})
    itens.sort(key=lambda x: int(x['linha']))
    dados = {'coluna': col['coluna'], 'url': col['imagem_url'], 'hash': col['imagem_hash'], 'regiao': [int(col[k]) for k in ('x', 'y', 'l', 'a')], 'margem': [int(col['margem_x']), int(col['margem_l'])],
             'linhas': [int(col['linha_ini']), int(col['linha_fim'])], 'largura': int(col['largura']), 'itens': itens}
    with open(P('revisao.modelo.html'), encoding='utf-8') as f:
        t = f.read()
    return t.replace('__TITULO__', html.escape(col['coluna'])).replace('__DADOS__', json.dumps(dados, ensure_ascii=False).replace('</', '<\\/'))


def _lugares(col, S):
    """Onde está cada letra da leitura A na foto: {índice: (linha, posição na linha)} e as linhas achadas por programa, ou None."""
    n = col['coluna']
    for nome in (n, 'auto-' + n):
        p = P('leituras', nome, 'A-lugares.json')
        if os.path.exists(p):
            break
    else:
        return None
    with open(p, encoding='utf-8') as f:
        lug = json.load(f)
    T = S if nome == n else leitura(nome, 'A')              # as posições são das letras desta leitura
    onde, ult = {}, {}
    for i, s in enumerate(T):
        ult[s['linha']] = k = ult.get(s['linha'], -1) + 1
        onde[i] = s['linha'], k
    if T is S:
        return lug, onde
    m = {}
    for op, i1, i2, j1, j2 in alinhar_linhas(S, T):
        for z in range(i2 - i1):
            m[i1 + z] = onde.get(min(j1 + z, max(j2 - 1, j1)))
    return lug, {i: x for i, x in m.items() if x}


def caixa(col, S, onde, linha, i1, i2):
    """(retângulo, altura da linha, começo e fim da linha) em pixels da foto registrada."""
    x, y, l, a, p, u = (int(col[k]) for k in ('x', 'y', 'l', 'a', 'linha_ini', 'linha_fim'))
    q = onde and onde[0].get(linha)
    if not q:                                               # sem as posições das letras: a linha inteira, por conta
        h = a / (u - p + 1)
        t = y + (int(linha) - p) * h
        return [x, round(t - .1 * h), x + l, round(t + 1.1 * h)], round(h * .45), [x, x + l]
    xs, h = q['x'], q['base'] - q['topo']
    ks = [onde[1][i][1] for i in range(i1, i2) if i in onde[1] and onde[1][i][0] == linha]
    if ks:
        f, g = min(ks), min(max(ks), len(xs) - 1)
        f = min(f, g)
        dir_, esq = (xs[f - 1] + xs[f]) / 2 if f else xs[f] + 42, (xs[g + 1] + xs[g]) / 2 if g + 1 < len(xs) else xs[g] - 45
    else:                                                   # a leitura A não tem a letra: o lugar entre as vizinhas
        antes = [onde[1][i][1] for i in range(max(0, i1 - 40), i1) if i in onde[1] and onde[1][i][0] == linha]
        f = min(antes[-1] + 1, len(xs)) if antes else 0
        z = xs[0] + 40 if not f else xs[-1] - 60 if f >= len(xs) else (xs[f - 1] + xs[f]) / 2
        esq, dir_ = z - 32, z + 32
    esq, dir_ = esq + .1 * h, dir_ + .25 * h                # o leitor aponta um pouco à esquerda do meio da letra
    t = q['topo'] + q['g'] * ((esq + dir_) / 2 - q['x0'])
    r = [round(esq - 8), round(t - .9 * h), round(dir_ + 8), round(t + 1.95 * h)]
    return r, round(h), [min(q['x0'], r[0]) - 40, max(q['x1'], r[2]) + 40]


def caixas(col, S, onde, linha, i1, i2):
    """Os lugares a mostrar, na ordem da leitura: um por linha, se o ponto passa de uma linha a outra; e, se a leitura A não tem a letra
    e o ponto está no começo de uma linha, também o fim da linha anterior."""
    if i1 < i2:
        ls = list(dict.fromkeys(S[i]['linha'] for i in range(i1, i2)))
        return [caixa(col, S, onde, l, *(lambda k: (k[0], k[-1] + 1))([i for i in range(i1, i2) if S[i]['linha'] == l])) for l in ls]
    ls = []
    if i1 and S[i1 - 1]['linha'] != linha or i1 and i1 < len(S) and S[i1]['linha'] != S[i1 - 1]['linha']:
        ant, x = S[i1 - 1]['linha'], onde and onde[0].get(S[i1 - 1]['linha'])
        r, h, l = caixa(col, S, onde, ant, i1 - 1, i1)
        if x:                                               # a última letra da linha e o espaço logo depois dela
            r = [r[0] - round(.6 * h), r[1], r[2], r[3]]
            l = [min(l[0], r[0] - 40), l[1]]
        ls.append((r, h, l))
        if i1 < len(S):
            r, h, l = caixa(col, S, onde, S[i1]['linha'], i1, i1 + 1)
            if onde and onde[0].get(S[i1]['linha']):
                r = [r[0], r[1], r[2] + round(.6 * h), r[3]]
                l = [l[0], max(l[1], r[2] + 40)]
            ls.append((r, h, l))
        return ls
    return [caixa(col, S, onde, linha, i1, i2)]


def foto(url):
    """Endereço da própria imagem no Commons. O projeto não guarda cópia dela."""
    m = re.search(r'/wiki/File:(.+)$', url)
    return 'https://commons.wikimedia.org/wiki/Special:FilePath/' + m[1] if m else url


def _no_verso(col, dados, d):
    """{(versículo, letra dentro dele)} do ponto, contadas no controle: serve para achar o mesmo ponto noutra leitura da mesma coluna."""
    S, dono, ops = dados[0], dados[3], inverter(dados[5])
    i1, i2 = d['_i']
    ks = {min(projetar(ops, min(i, len(S) - 1)), len(dono) - 1) for i in range(i1, max(i2, i1 + 1))}
    # o versículo cortado pela coluna já saiu do controle dos dois lados: a conta começa no mesmo lugar
    return {(dono[k], k - dono.index(dono[k])) for k in ks}


def duvidosos(col, dados, div, dec, v):
    """Ids que vão a segunda revisão, pelo mesmo critério em todos os livros: certeza abaixo da marca, ou os dois leitores contra o
    controle que o programa preferiu; e tudo o que saiu com nota ou marca de incerto. Se a coluna é de antes do cálculo de certeza
    (Sofonias), a certeza vem da leitura de calibração da mesma coluna; sem ela, contam os pontos em que a leitura A difere do controle."""
    pede = lambda d: d['certeza'] < d['_marca'] or v(d['A']) == v(d['B']) != v(d['controle']) and v(d['_valor']) == v(d['controle'])
    if arranjo(col).get('certeza'):
        return {d['id'] for d in div if d['id'] in dec or d.get('triagem') == 'certeza' and pede(d)}
    fica = {x['id'] for x in ler_csv(P('notas.csv')) if x['coluna'] == col['coluna']} | {i for i, r in dec.items() if any(t[-1] in '~?' for t in r.values())}
    irma = next((c for c in colunas() if c['coluna'] == 'cal1-' + col['coluna']), None)
    if not irma:
        return fica | {d['id'] for d in div if v(d['A']) != v(d['controle'])}
    di = preparar(irma)
    baixos = set().union(*(_no_verso(irma, di, d) for d in triar(irma, divergencias(irma, di), {}) if d.get('triagem') == 'certeza' and pede(d)))
    return fica | {d['id'] for d in div if _no_verso(col, dados, d) & baixos}


ISSUES = 'https://github.com/Marhc/aleppo-codex-osis/issues?q='
PAGINAS = 'https://marhc.github.io/aleppo-codex-osis/'


def pagina_livro(livro, ev=None, primeira=False):
    """Página de segunda revisão de um livro inteiro. Não diz o que o primeiro revisor decidiu, nem quais pontos ele decidiu."""
    F, cols, itens = set(FINAIS), {c['coluna']: c for c in colunas()}, []
    v = lambda t: [(s['c'], forma(s['s'] - F)) for s in ler_sinais('' if t in ('', '∅') else t)]
    limpa = lambda t: ''.join(grupo(dict(s, s=s['s'] - F)) for s in ler_sinais('' if t in ('', '∅') else t))
    amostra = set()
    if primeira:
        # de cada regra, e do que só passou da marca por causa do examinador
        regra = {}
        for n in livro['colunas'].split():
            for d in triar(cols[n], divergencias(cols[n]), ev):
                q = 'a' if d.get('_segue_a') else d.get('_prosa') or (arranjo(cols[n]).get('prosa') and d.get('triagem') == 'certeza' and d['certeza_leitores'] < d['_marca'] <= d['certeza'] and 'exame')
                if q:
                    regra.setdefault(q, []).append(d['id'])
        amostra = {i for q in regra.values() for i in sorted(q, key=lambda i: sha256(i.encode()))[:AMOSTRA_A]}
    for n in livro['colunas'].split():
        col = cols[n]
        dados = preparar(col)
        S, dono, ac = dados[0], dados[3], dados[5]
        dec, onde, url = decisoes(n), _lugares(col, S), foto(col['imagem_url'])
        verso = lambda i: dono[min(projetar(inverter(ac), min(i, len(S) - 1)), len(dono) - 1)].split('.', 1)[1].replace('.', ':')
        div = triar(col, divergencias(col, dados), ev)
        quais = duvidosos(col, dados, div, dec, v)
        if primeira and arranjo(col).get('prosa'):          # nos poéticos vai só o que ficou abaixo da marca e ninguém decidiu ainda
            quais = {d['id'] for d in div if d.get('triagem') == 'certeza' and d['certeza'] < d['_marca'] and d['id'] not in dec}
        if primeira:                                        # uma amostra do que a regra decidiu, para ela continuar sendo conferida
            quais |= {d['id'] for d in div if d['id'] in amostra and d['id'] not in dec}
        for d in div:
            if d['tipo'] == 'lacuna' or d['id'] not in quais:
                continue
            i1, i2 = d['_i']
            fim = ''.join(sorted(ler_sinais(d['A'])[-1]['s'] & F)) if d['A'] else ''
            ops = {}
            for t in (d['A'], d['B'], d['controle'], d['_valor']) if d.get('_prosa') else (d['A'], d['B'], d['controle']) if len({str(v(t)) for t in (d['A'], d['B'], d['controle'])}) > 1 else (d['A'], outra_leitura(col, d)):
                m = limpa(t)
                if any(s['s'] & F for s in ler_sinais('' if t in ('', '∅') else t)[:-1]):      # o maqqef está no meio da opção: fica no lugar dele
                    ops.setdefault(tuple(v(t)), (m, ''.join(map(grupo, ler_sinais(t)))))
                elif m and fim:                             # o fim da palavra (maqqef, paseq) não está em questão
                    g = ler_sinais(m)
                    g[-1]['s'] |= set(fim)
                    ops.setdefault(tuple(v(t)), (m, ''.join(map(grupo, g))))
                else:
                    ops.setdefault(tuple(v(t)), (m or '∅', m or '∅'))
            a, b = re.fullmatch(r'(.*?)\[.*\](.*)', d['contexto'], re.S).groups()
            nov = d.get('_novo')
            if a and nov and nov[0]:     # começa palavra: separa da anterior
                a += ' '
            if b and i2 < len(S) and S[i2]['novo']:
                b = ' ' + b
            (r_, h, l), *mais = caixas(col, S, onde, d['linha'], i1, i2)
            if len(mais) == 1:                              # dois pedaços vizinhos da mesma linha: um retângulo só
                q, _, z = mais[0]
                if abs(q[1] - r_[1]) < h and r_[0] - q[2] < 2 * h and q[0] - r_[2] < 2 * h:
                    r_, l, mais = [min(r_[0], q[0]), min(r_[1], q[1]), max(r_[2], q[2]), max(r_[3], q[3])], [min(l[0], z[0]), max(l[1], z[1])], []
            if arranjo(col).get('prosa'):                   # no Nome, o ḥolam que o leitor A põe por hábito não aparece em volta do ponto
                a, b = (re.sub('(י[\u0591-\u05c7]*ה[\u0591-\u05c7]*?)\u05b9(?=[\u0591-\u05c7]*ו)', r'\1', x) for x in (a, b))
                # com o revia, o geresh é o do revia mugrash, no começo da palavra: com o outro código, o desenho o esconde
                mug = lambda x: re.sub('[\u0591-\u05c7]+', lambda m: m[0].replace('\u059c', '\u059d') if '\u0597' in m[0] else m[0], x)
                ops = {k: (o[0] if o[0] == '∅' else ''.join(map(grupo, ler_sinais(mug(o[0])))), o[1]) for k, o in ops.items()}
            itens.append({'k': f'{n}:{d["id"]}', 'v': verso(i1), 'a': a, 'b': b, 'o': sorted(ops.values(), key=lambda o: sha256((d['id'] + o[0]).encode())),
                          'f': url, 'w': int(col['largura']), 'r': r_, 'h': h, 'l': l, **({'s': [{'r': x, 'l': z} for x, _, z in mais]} if mais else {})})
        for d in divergencias_qere(col, dados)[1]:
            if primeira and d['id'] in dec:
                continue
            i = d['_ch'][0]
            r_, h, _ = caixa(col, S, onde, d['linha'], i, i + 1)
            m0, m1 = max(0, int(col['margem_x']) - 160), int(col['margem_x']) + int(col['margem_l'])      # a nota pode começar antes da margem medida
            if int(col['x']) < .2 * int(col['largura']):       # a terceira coluna tem notas também na margem de fora, à esquerda
                m0 = 0
            ops = {d['controle'], d['contexto'] and ''.join(x for x in d['contexto'] if 'א' <= x <= 'ת'), SEM_NOTA, ILEGIVEL}
            itens.append({'k': f'{n}:{d["id"]}', 'v': verso(i), 'q': 1, 'o': [(o, o) for o in sorted(ops, key=lambda o: sha256((d['id'] + o).encode()))],
                          'f': url, 'w': int(col['largura']), 'r': [int(col['x']) + int(col['l']) - 260, r_[1], m1, r_[3] + h], 'h': h, 'l': [m0, m1],
                          'e': [m0, int(col['x']) + 260]})      # a margem da esquerda, que também traz qere
        for x in () if primeira else lugares_divisao(n):         # há maqqef? o retângulo vai da última letra da palavra à primeira da seguinte
            a, b = acha_palavra(n, S, x)
            r_, h, l = caixa(col, S, onde, x['linha'], b - 1, b)
            if b < len(S) and S[b]['linha'] == x['linha']:
                esq = caixa(col, S, onde, x['linha'], b, b + 1)[0][0]
            else:
                esq = max(0, r_[0] - 110)
            seg = next((q for q in palavras(S) if q[0] == b), None)
            itens.append({'k': f'{n}:{x["id"]}', 'v': verso(b - 1), 'm': 1, 'a': limpa(''.join(map(grupo, S[a:b]))) if ''.join(s['c'] for s in S[a:b]) == x['palavra'] else x['palavra'], 'b': limpa(''.join(map(grupo, S[slice(*seg)]))) if seg else '',
                          'o': [('\u05be', 'maqqef'), (' ', 'espaço')], 'f': url, 'w': int(col['largura']), 'r': [esq, *r_[1:]], 'h': h, 'l': l})
    dados = {'livro': livro['livro'], 'nome': livro['nome'], 'nome_en': livro['nome_en'], 'issue': ISSUES + urllib.parse.quote(f'is:issue is:open in:title "Segunda revisão" {livro["nome"]}'), 'cod': sha256(json.dumps([(i['k'], i['o']) for i in itens]).encode())[:12], 'itens': itens, **({'primeira': 1} if primeira else {})}
    with open(P('revisao-livro.modelo.html'), encoding='utf-8') as f:
        t = f.read()
    return t.replace('__TITULO__', html.escape(f'{livro["nome"]} / {livro["nome_en"]}')).replace('__DADOS__', json.dumps(dados, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))


def segunda(livro):
    """A issue que chama um segundo revisor para um livro já revisto por uma pessoa, em JSON para a API do GitHub. Nada, se não há o que rever."""
    _, donos, nivel = montar(livro)[:3]
    t = pagina_livro(livro, evidencias())
    n = len(json.JSONDecoder().raw_decode(t, t.index('"itens":') + 8)[0])
    if nivel not in ('triado', 'provisorio') or not n:
        return
    v = '–'.join(donos[i].split('.', 1)[1].replace('.', ':') for i in (0, -1))
    t = f'''Procuramos uma segunda pessoa para rever **{n} pontos de {livro['nome']} {v}** no Códice de Alepo. É preciso ler hebraico com vogais e acentos; não é preciso programar.

1. Abra a [página de revisão]({PAGINAS}{livro['livro']}.html) e responda pelo que vê na foto. Dá para parar e continuar.
2. Não veja antes as decisões do primeiro revisor nem o texto publicado.
3. No fim, copie o resultado e cole aqui, num comentário. Um robô confere e responde; depois, o responsável pelo projeto aceita.

A revisão fica no nome da sua conta do GitHub, e as respostas são publicadas em CC0 1.0. Onde você discordar do primeiro revisor, o ponto fica listado para uma terceira pessoa desempatar.

---

We are looking for a second person to review **{n} points of {livro['nome_en']} {v}** in the Aleppo Codex. You need to read Hebrew with vowels and accents; no programming is needed.

1. Open the [review page]({PAGINAS}{livro['livro']}.html) and answer from what you see in the photograph. You can stop and continue later.
2. Please do not look at the first reviewer's decisions or the published text beforehand.
3. When you finish, copy the result and paste it here as a comment. A bot checks it and replies; the project owner then accepts it.

The review is credited to your GitHub account, and the answers are published under CC0 1.0. Where you disagree with the first reviewer, the point is listed for a third person to settle.
'''
    print(json.dumps({'title': f'Segunda revisão / Second review: {livro["nome"]} / {livro["nome_en"]}', 'body': t, 'labels': ['help wanted']}, ensure_ascii=False))


def reexames(livro):
    """[(coluna:id, versículo, palavra, leitura do primeiro, leitura da maioria, quantos)] que esperam o reexame do primeiro revisor."""
    cols, out = {c['coluna']: c for c in colunas()}, []
    for n in livro['colunas'].split():
        col, dec = cols[n], decisoes(n)
        falta = {p[0] for p in resolver(col)[3] if p[1] == MAIORIA}
        for x in lugares_divisao(n):
            if x['id'] in falta:
                S, dono, ac = (preparar(col)[k] for k in (0, 3, 5))
                v = dono[min(projetar(inverter(ac), acha_palavra(n, S, x)[0]), len(dono) - 1)].split('.', 1)[1].replace('.', ':')
                contra = next(t for t in SINAIS_DIVISAO if t != x['sinal'])
                out.append((f'{n}:{x["id"]}', v, x['palavra'], x['sinal'], contra, sum(t == contra for t in x['votos'].values())))
        if not falta:
            continue
        dados = preparar(col)
        for d in divergencias(col, dados) + divergencias_qere(col, dados)[1]:
            if d['id'] in falta:
                q = d['camadas'] == 'qere'
                t = {r: x if q else [] if x == '∅' else ler_sinais(x) for r, x in dec[d['id']].items()}
                ig = (lambda x, y: x.replace('?', '') == y.replace('?', '')) if q else (lambda x, y: [(s['c'], forma(s['s'] - set(FINAIS))) for s in x] == [(s['c'], forma(s['s'] - set(FINAIS))) for s in y])
                m, k = maioria(t, ig)
                i = d['_ch'][0] if q else min(d['_i'][0], len(dados[0]) - 1)
                v = dados[3][min(projetar(inverter(dados[5]), i), len(dados[3]) - 1)].split('.', 1)[1].replace('.', ':')
                out.append((f'{n}:{d["id"]}', v, d['contexto'], dec[d['id']][primeiro(t)], m if q else ''.join(map(grupo, m)) or '∅', k))
    return out


def reexaminar(livro):
    """Texto da issue que chama o primeiro revisor a olhar de novo; nada, se não há o que reexaminar."""
    r = reexames(livro)
    if r:
        print(f"""Em {len(r)} ponto(s) de {livro['nome']}, dois ou mais revisores concordam entre si contra a primeira leitura. Olhe a foto de novo na [página de reexame]({PAGINAS}{livro['livro']}.html?p={','.join(x[0].split(':')[1] for x in r)}) e cole o resultado aqui, num comentário. Mantenha a sua leitura, se continuar vendo o mesmo: ela vale, e a transcrição dirá em nota o que os outros leram. Se mudar para a deles, o ponto passa a revisto.

| Versículo | Palavra | Primeira leitura | Os outros | Quantos |
|---|---|---|---|---|""")
        for _, v, c, a, b, k in r:
            print(f'| {v} | {c} | {a} | {b} | {k} |')


def importar(caminho, login, conferir=False, reexame=False):
    """Lê o resultado de uma página de segunda revisão e grava decisoes/COLUNA/gh-LOGIN.csv. 'Não dá para ver' não é decisão: só se avisa.
    O texto vem de qualquer pessoa: nada dele é usado sem conferir, e o revisor é a conta que o publicou, nunca um nome escrito nele."""
    login = login.lower()
    if not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,38})', login):
        raise SystemExit('conta do GitHub inválida')
    dono = login == ISSUES.split('/')[3].lower()
    if reexame and not dono:
        raise SystemExit('só o primeiro revisor reexamina')
    if dono and not reexame:
        raise SystemExit('o dono do projeto é o primeiro revisor; a segunda revisão tem de ser de outra pessoa')
    with open(caminho, encoding='utf-8') as f:
        m = re.search(r'ALEPPO-REVIEW ([A-Za-z0-9]+) ([0-9a-f]{12}) (\{.*\})', f.read(200000), re.S)
    livro = m and next((x for x in livros() if x['livro'] == m[1]), None)
    if not livro:
        raise SystemExit('não achei o resultado de uma página de revisão')
    try:
        resp = json.loads(m[3])
        assert all(isinstance(v, list) and 1 <= len(v) <= 2 and all(isinstance(t, str) and len(t) <= 500 for t in v) for v in resp.values())
    except (ValueError, AssertionError):
        raise SystemExit('o texto está incompleto ou foi alterado; copie-o inteiro da página')
    d = json.loads(re.search(r'const D=(\{.*?\}),\$=', pagina_livro(livro), re.S)[1].replace('<\\/', '</'))
    ha, por, cegos, fora, ruins = {i['k']: i for i in d['itens']}, {}, [], 0, []
    if reexame:
        ha = {x[0]: ha[x[0]] for x in reexames(livro) if x[0] in ha}
    for k, v in resp.items():
        t = v[0].strip()
        if k not in ha:
            fora += 1
        elif t in ('?', ''):
            cegos.append(ha[k]['v'])
        else:
            try:                                            # recusa o que não é leitura
                if ha[k].get('m'):
                    assert t in SINAIS_DIVISAO
                else:
                    valor_qere(t, k) if ha[k].get('q') else t == '∅' or ler_sinais(t, k)
            except (SystemExit, Exception):
                ruins.append(ha[k]['v'])
                continue
            c, i = k.split(':')
            por.setdefault(c + ('/divisao' if ha[k].get('m') else ''), []).append([i, t, ' '.join(v[1].split()) if len(v) > 1 else ''])
    n = sum(map(len, por.values()))
    for c, ls in por.items() if not conferir else ():
        s = io.StringIO()
        w = csv.writer(s, lineterminator='\n')
        w.writerow(['id', 'decisao', 'nota'])
        w.writerows(ls)
        os.makedirs(P('decisoes', c), exist_ok=True)
        arq = P('decisoes', c, 'desempate.csv' if reexame else f'gh-{login}.csv')
        if reexame and os.path.exists(arq):
            w.writerows([x['id'], x['decisao'], x['nota']] for x in ler_csv(arq) if x['id'] not in {l[0] for l in ls})
        gravar(arq, s.getvalue())
    lista = lambda x: ', '.join(x) or '0'
    print(f'{livro["nome"]}: {n} de {len(ha)} pontos decididos. Não deu para ver: {lista(cegos)}. Resposta que não é leitura em hebraico: {lista(ruins)}. Pontos que a página já não tem: {fora}.')
    print(f'{livro["nome_en"]}: {n} of {len(ha)} points decided. Could not tell: {lista(cegos)}. Answers that are not a Hebrew reading: {lista(ruins)}. Points no longer on the page: {fora}.')


COPIAS = ('auto-', 'cal1-', 'cal2-')      # releituras de Sofonias: dão o lugar das letras na foto e calibram a certeza; o texto delas não se gera


def saidas(col, ev=None):
    ev = evidencias() if ev is None else ev
    div, divq = triar(col, divergencias(col), ev), triar(col, divergencias_qere(col)[1], ev)
    dec = decisoes(col['coluna'])
    yield P('divergencias', col['coluna'] + '.csv'), csv_divergencias(div + divq)
    yield P('revisao', col['coluna'] + '.html'), pagina(col, [d for d in div if d['id'] in dec or d['triagem'] != 'regra' and not (d['triagem'] == 'certeza' and d['certeza'] >= d['_marca'])], divq)
    res = resolver(col, ev)                                 # roda sempre: acusa decisões inválidas
    if col['coluna'].startswith(COPIAS):
        return
    for cam in ('consoantes', 'vogais', 'completo'):
        yield P('saida', cam, col['coluna'] + '.osis.xml'), osis(col, cam, res)


def pronta(col):
    return (all(os.path.exists(P('leituras', col['coluna'], x)) for x in ('A.txt', 'B.txt', 'A.json', 'B.json'))
            and (not arranjo(col).get('certeza') or os.path.exists(P('pesos', col['coluna'] + '.json'))))


# ---------- comandos ----------
def entradas(col):
    erros, nome = [], col['coluna']
    for k in ('x', 'y', 'l', 'a', 'largura', 'linha_ini', 'linha_fim', 'margem_x', 'margem_l'):
        if not col[k].isdigit():
            erros.append(f'colunas.csv, {nome}: "{k}" deve ser número inteiro')
    for sufixo in ('', '-margem'):
        metas = []
        for leitor in ('A' + sufixo, 'B' + sufixo):
            if sufixo and not os.path.exists(P('leituras', nome, leitor + '.txt')):
                continue                                    # margem ainda não lida: o nível fica em rascunho
            if not os.path.getsize(P('leituras', nome, leitor + '.txt')):
                continue
            if not os.path.exists(P('leituras', nome, leitor + '.json')):
                erros.append(f'{nome}/{leitor}: falta selar com "registrar"')
                continue
            with open(P('leituras', nome, leitor + '.json'), encoding='utf-8') as f:
                m = json.load(f)
            metas.append(m)
            erros += [f'{nome}/{leitor}.json: falta "{k}"' for k in ('leitor', 'versao', 'data', 'instrucao', 'imagem_hash') if not m.get(k)]
            if m.get('imagem_hash') != col['imagem_hash']:
                erros.append(f'{nome}/{leitor}: lida de outra imagem')
            with open(P('leituras', nome, leitor + '.txt'), 'rb') as f:
                if sha256(f.read()) != m.get('sha256_leitura'):
                    erros.append(f'{nome}/{leitor}.txt mudou depois de selada; leituras brutas não se editam')
        if len(metas) == 2 and (metas[0].get('leitor'), metas[0].get('versao')) == (metas[1].get('leitor'), metas[1].get('versao')):
            erros.append(f'{nome}: A{sufixo} e B{sufixo} têm o mesmo leitor')
    return erros


def verificar(so_entradas=False):
    """Refaz tudo e compara. No arranjo sem revisor os robôs gravam leituras a toda hora, e as saídas podem estar um passo atrás:
    ali a diferença se avisa, mas não é falha."""
    global _FEITAS
    _FEITAS = {}
    try:
        erros, atras, ev = [], [], evidencias()
        feitas = [(c, *x) for c in filter(pronta, colunas()) if not (erros.extend(e := entradas(c)) or e) for x in saidas(c, ev)]   # roda sempre: acusa decisões inválidas
        if not so_entradas and not erros:
            for col, caminho, novo in feitas + [(None, *x) for x in finais(ev)]:
                rel = os.path.relpath(caminho, RAIZ)
                if not os.path.exists(caminho) or sem_mudar(caminho) != novo:
                    robo = arranjo(col).get('certeza') if col else not any(os.path.basename(caminho).startswith(x['livro'] + '.') for x in livros())
                    (atras if robo else erros).append(f'{rel} falta ou difere do que os dados geram; rode "gerar"')
    finally:
        _FEITAS = None
    if erros:
        raise SystemExit('FALHOU\n  ' + '\n  '.join(erros))
    print('OK: entradas íntegras' + ('' if so_entradas else '; saídas reproduzidas byte a byte') + (f' ({len(atras)} do arranjo sem revisor ainda por refazer)' if atras else ''))


def sem_mudar(caminho):
    with open(caminho, encoding='utf-8', newline='') as f:
        return f.read()


def finais(ev=None):
    """O que se faz com todas as colunas juntas: os livros e a lista de pontos a rever primeiro."""
    for livro in livros() + livros_sozinhos():
        yield from saidas_livro(livro, ev)
    t = prioridades(ev)
    if t:
        yield P('revisao', 'prioridades.csv'), t
    linhas = []
    for livro in livros():
        for n in livro['colunas'].split():
            col = next(c for c in colunas() if c['coluna'] == n)
            fora, dec, dados = {p[0]: p[1] for p in resolver(col, ev)[3] if p[1] in (DISCORDA, MAIORIA)}, decisoes(n), preparar(col)
            for d in divergencias(col, dados) + divergencias_qere(col, dados)[1] if fora else ():
                if d['id'] in fora:
                    um = primeiro(dec[d['id']])
                    linhas.append(['reexame' if fora[d['id']] == MAIORIA else 'desempate', livro['livro'], n, d['linha'], d['id'], d['contexto'], dec[d['id']][um], ' | '.join(f'{r}: {t}' for r, t in dec[d['id']].items() if r != um)])
    if linhas or os.path.exists(P('revisao', 'discordancias.csv')):
        s = io.StringIO()
        w = csv.writer(s, lineterminator='\n')
        w.writerow(['falta', 'livro', 'coluna', 'linha', 'id', 'contexto', 'primeiro', 'outros'])
        w.writerows(sorted(linhas, key=lambda x: x[0] != 'reexame'))
        yield P('revisao', 'discordancias.csv'), s.getvalue()


def prioridades(ev=None):
    """Pontos do arranjo sem revisor que ninguém decidiu e cuja certeza não alcança a marca: primeiro os de menor segurança do
    examinador, depois os de menor certeza dos leitores. Os que o examinador ainda não viu ficam no fim."""
    out = []
    for col in colunas():
        if not col['coluna'].startswith('p') or not arranjo(col).get('certeza') or not pronta(col):
            continue
        dec, dados = decisoes(col['coluna']), preparar(col)
        for d in triar(col, divergencias(col, dados), ev):
            if d.get('triagem') == 'certeza' and d['id'] not in dec and d['certeza'] < d['_marca']:
                q = d['certeza_exame']
                out.append(dict(d, coluna=col['coluna'], _ordem=(q == '', float(q or 0), d['certeza_leitores'], col['coluna'], int(d['linha'])),
                                versos=col['inicio'] + '-' + col['fim'], valor=d['_valor'], foto=col['imagem_url']))
    if not out:
        return ''
    s = io.StringIO()
    w = csv.DictWriter(s, ['coluna', 'linha', 'versos', 'contexto', 'valor', 'certeza_exame', 'certeza_leitores', 'certeza', 'A', 'B', 'controle', 'id', 'foto'], extrasaction='ignore', lineterminator='\n')
    w.writeheader()
    w.writerows(sorted(out, key=lambda x: x['_ordem']))
    return s.getvalue()


def gerar(quais):
    global _FEITAS
    _FEITAS = {}
    ev = evidencias()
    iguais = {identidade(c) for c in quais if pronta(c)}       # uma decisão muda a triagem de todas as colunas do mesmo arranjo
    quais = quais + [c for c in colunas() if c not in quais and pronta(c) and identidade(c) in iguais]
    for col in quais:
        if not pronta(col):
            print(f'{col["coluna"]}: faltam leituras'); continue
        for caminho, texto in saidas(col, ev):
            gravar(caminho, texto)
        r = resolver(col, ev)
        print(f'{col["coluna"]}: {r[2]}, {len(r[3])} pendência(s)')
    for caminho, texto in finais(ev):
        gravar(caminho, texto)
    _FEITAS = None


def estado():
    ev = evidencias()
    for col in colunas():
        n = col['coluna']
        falta = [x for x in ('A.txt', 'B.txt') if not os.path.exists(P('leituras', n, x)) or not os.path.getsize(P('leituras', n, x))]
        sel = [x for x in ('A.json', 'B.json') if not os.path.exists(P('leituras', n, x))]
        if falta: print(f'{n}: escreva {" e ".join(falta)} com prompts/leitura.md')
        elif sel: print(f'{n}: sele as leituras com "registrar"')
        else:
            _, _, nivel, pend, _ = resolver(col, ev)
            if any(p[0] == 'margem' for p in pend):
                print(f'{n}: escreva e sele A-margem.txt e B-margem.txt com prompts/margem.md')
            print(f'{n}: {nivel}' + (f'; {len(pend)} pendência(s): abra revisao/{n}.html' if pend else '; nada pendente'))


def novo(nome):
    if nome not in {c['coluna'] for c in colunas()}:
        raise SystemExit('registre a coluna em colunas.csv primeiro')
    for l in ('A', 'B', 'A-margem', 'B-margem'):
        if not os.path.exists(P('leituras', nome, l + '.txt')):
            gravar(P('leituras', nome, l + '.txt'), '')
    os.makedirs(P('decisoes', nome), exist_ok=True)
    print(f'criados em leituras/{nome}/: A.txt e B.txt (prompts/leitura.md), A-margem.txt e B-margem.txt (prompts/margem.md)')


def registrar(nome, letra, leitor, versao, instrucao=None, **extra):
    col = next((c for c in colunas() if c['coluna'] == nome), None)
    if not col or letra not in ('A', 'B', 'A-margem', 'B-margem'):
        raise SystemExit('uso: registrar COLUNA A|B|A-margem|B-margem LEITOR VERSAO')
    guia = 'margem.md' if 'margem' in letra else 'leitura.md'
    S = leitura(nome, 'A' if 'margem' in letra and continua(nome, letra[0]) else letra[0])
    if guia == 'margem.md' and continua(nome, 'A'):          # leitura sem espaços: as palavras vêm do controle
        S = preparar(col)[0]
    if not S or guia == 'margem.md' and margem(nome, letra[0], S) is None:
        raise SystemExit('a leitura está vazia; se a margem não traz qere, escreva "nenhuma"')
    if os.path.exists(P('leituras', nome, letra + '.json')):
        raise SystemExit('leitura já selada; não se altera')
    with open(P('leituras', nome, letra + '.txt'), 'rb') as f, open(P('prompts', guia), 'rb') as g:
        meta = {'leitor': leitor, 'versao': versao, 'data': datetime.date.today().isoformat(),
                'instrucao': instrucao or f'prompts/{guia} sha256:' + sha256(g.read()), 'imagem_hash': col['imagem_hash'], 'sha256_leitura': sha256(f.read()), **extra}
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
    elif cmd == 'triagem': triagem()
    elif cmd == 'texto' and len(r) >= 4: registrar_texto(*r)
    elif cmd == 'ler' and len(r) == 3:
        sys.path.insert(0, P('leitores'))
        import executar
        executar.main(*r)
    elif cmd == 'examinar' and len(r) in (1, 2):
        sys.path.insert(0, P('leitores'))
        import examinar
        examinar.main(*r)
    elif cmd == 'prontos' and not r:
        for x in prontos():
            print(json.dumps(x, ensure_ascii=False), flush=True)
    elif cmd == 'importar' and (len(r) == 2 or len(r) == 3 and r[2] in ('--conferir', '--reexame')):
        importar(r[0], r[1], r[2:] == ['--conferir'], r[2:] == ['--reexame'])
    elif cmd == 'reexame' and len(r) == 1:
        reexaminar(next(x for x in livros() if x['livro'] == r[0]))
    elif cmd == 'omissoes' and len(r) == 1:
        omissoes(r[0])
    elif cmd == 'diferencas' and len(r) == 1:
        diferencas(r[0])
    elif cmd == 'segunda' and len(r) == 1:
        segunda(next(x for x in livros() if x['livro'] == r[0]))
    elif cmd == 'primeira' and len(r) in (1, 2):
        os.makedirs(P('revisao', 'primeira'), exist_ok=True)
        x = next(x for x in livros_sozinhos(True) + livros() if x['livro'] == r[0])
        if r[1:]:                                           # só as colunas destas páginas do PDF: um lote de cada vez
            pgs = {n for q in r[1].split(',') for n in range(int(q.split('-')[0]), int(q.split('-')[-1]) + 1)}
            x = dict(x, colunas=' '.join(c for c in x['colunas'].split() if (m := re.match(r'p(\d+)-', c)) and int(m[1]) in pgs))
        gravar(P('revisao', 'primeira', r[0] + '.html'), pagina_livro(x, {}, True))
    elif cmd == 'livro' and len(r) == 1:
        for caminho, texto in saidas_livro(next(x for x in livros() + livros_sozinhos() if x['livro'] == r[0])):
            gravar(caminho, texto)
    elif cmd == 'notas' and len(r) == 1:
        notas_livro(*r)
    elif cmd == 'edicao' and len(r) == 3:
        edicao(next(x for x in livros() + livros_sozinhos() if x['livro'] == r[0]), r[1], r[2])
    elif cmd == 'situacao' and len(r) == 1:
        n = montar(next(x for x in livros() + livros_sozinhos() if x['livro'] == r[0]))[2]
        print(POR_EXTENSO.get(n, n), SITUACAO[n])
    elif cmd == 'formas' and len(r) == 1:
        gravar_formas(*r)
    elif cmd == 'fila' and r == ['pesos']:
        for c in filter(pronta, colunas()):
            if arranjo(c).get('certeza'):
                if sem_nota(c):
                    print(c['coluna'])
    elif cmd == 'fila' and r[:1] == ['exame'] and len(r) == 2:
        cs = [c for c in filter(pronta, colunas()) if r[1] in arranjo(c).get('examinadores', ()) and not arranjo(c).get('preparo') and not os.path.exists(P('exames', c['coluna'], r[1] + '.json'))]
        # primeiro as que seguram um livro: falta-lhes outro examinador, e um ponto pede dois
        falta = lambda c: any(not os.path.exists(P('exames', c['coluna'], n + '.json')) for n in arranjo(c)['examinadores'] if n != r[1])
        segura = {c['coluna'] for c in cs if falta(c) and faltam_exames(c, triar(c, divergencias(c), {}), exames(c))}
        for c in sorted(cs, key=lambda c: c['coluna'] not in segura):
            print(c['coluna'])
    elif cmd == 'controle' and len(r) <= 1:
        total, texto = 0, r[0] if r else None
        for l in sorted(trava(texto)['sha256']):
            ids = [v.get('osisID') for v in ET.fromstring(livro_controle(l, texto)).iter(NS + 'verse')]
            total += len(controle(ids[0], ids[-1], None, texto))
        print(f'controle completo, conferido e legível: {total} versículos')
    elif cmd == 'cego' and len(r) == 2: cego(*r)
    elif cmd == 'medir' and len(r) == 2: medir(*r)
    elif cmd == 'limite' and len(r) == 2: print(f'{limite(int(r[0]), int(r[1])):.4%}')
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
