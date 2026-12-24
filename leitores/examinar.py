"""Manda a um examinador de IA, um a um, os pontos que a triagem não resolveu. Chamado por: aleppo.py examinar COLUNA

O examinador é uma ficha de leitores/ com tipo "api"; o arranjo diz qual. Ele vê o recorte e as opções embaralhadas, sem saber
de quem são, qual é a palavra ou qual é a do controle. As respostas ficam em exames/COLUNA/EXAMINADOR.csv, e não são decisões:
aleppo.py diz o que elas valem. Os recortes ficam em trabalho/, fora do repositório.
"""
import csv, datetime, io, json, os, re, unicodedata
from concurrent.futures import ThreadPoolExecutor

import aleppo as A
import executar as X

LARGURA = 1000
HATAF, SIMPLES = '\u05b2\u05b1\u05b3', '\u05b7\u05b6\u05b8'     # patah, segol, qamats


def dizer(t):
    """A opção por extenso: "ב (bet, dagesh, tsere, tipeha)"."""
    if t == '∅':
        return 'nenhuma letra nesse lugar'
    nome = lambda x: unicodedata.name(x).replace('HEBREW ', '').replace('LETTER ', '').replace('POINT ', '').replace('ACCENT ', '').replace('PUNCTUATION ', '').lower()
    return ' + '.join(A.grupo(s) + ' (' + ', '.join(map(nome, [s['c'], *A.ordenar(s['s'])])) + ')' for s in A.ler_sinais(t))


def opcoes(d):
    """As formas diferentes entre A, B e controle, numa ordem que não denuncia a origem. Maqqef, paseq e sof pasuq ficam de fora.

    Se todos concordam (sheva ou hataf em gutural), entram as outras formas possíveis: com uma opção só não haveria pergunta."""
    out, vistas, todas = [], set(), [d['A'], d['B'], d['controle']]
    iguais = {tuple((s['c'], A.forma(s['s'] - set(A.FINAIS))) for s in A.ler_sinais('' if t == '∅' else t)) for t in todas}
    if len(iguais) == 1:
        s = A.ler_sinais(d['controle'])[0]
        resto = s['s'] - A.SHEVAS - set(SIMPLES)
        plena = next((SIMPLES[k] for k in range(3) if s['s'] & {HATAF[k], SIMPLES[k]}), SIMPLES[0])
        todas += [A.grupo({'c': s['c'], 's': resto | {v}}) for v in ('\u05b0', plena, HATAF[SIMPLES.index(plena)])]
    for t in todas:
        S = [{'c': s['c'], 's': s['s'] - set(A.FINAIS)} for s in A.ler_sinais(t)] if t else []
        k = tuple((s['c'], A.forma(s['s'])) for s in S)
        if k not in vistas:
            vistas.add(k)
            out.append((''.join(A.grupo(s) for s in S) or '∅', t or '∅'))
    return sorted(out, key=lambda o: A.sha256((d['id'] + 'exame' + o[0]).encode()))


def recortar(im, S, lugares, i1, i2):
    """Trecho ampliado, com o lugar apontado, sobre a linha inteira."""
    from PIL import Image, ImageDraw
    alvo = S[i1]['linha'] if i1 < i2 else S[min(i1, len(S) - 1)]['linha'] if i1 == 0 or i1 < len(S) and S[i1 - 1]['linha'] == S[i1]['linha'] else S[i1 - 1]['linha']
    da = [i for i, s in enumerate(S) if s['linha'] == alvo]
    q, ini = lugares[alvo], da[0]
    if len(q['x']) != len(da):
        raise SystemExit(f'linha {alvo}: {len(da)} letras lidas e {len(q["x"])} lugares')
    larg = (q['x1'] - q['x0']) / max(12, len(da))
    if i1 < i2:
        xs = [q['x'][i - ini] for i in range(i1, i2) if ini <= i <= da[-1]]
        a, b = min(xs), max(xs)
    else:                                                   # entre duas letras lidas
        viz = [q['x'][i - ini] for i in (i1 - 1, i1) if ini <= i <= da[-1]]
        a = b = sum(viz) / len(viz) if len(viz) > 1 else viz[0] - larg if i1 - 1 >= ini else viz[0] + larg
    xm, alt = (a + b) / 2, q['base'] - q['topo']
    meia = max(3.2 * larg, (b - a) / 2 + 2 * larg)
    ym = (q['topo'] + q['base']) / 2 + q['g'] * (xm - q['x0'])
    x0, x1, y0, y1 = xm - meia, xm + meia, ym - 1.35 * alt, ym + 1.8 * alt
    perto = im.crop(tuple(map(round, (x0, y0, x1, y1))))
    perto = perto.resize((LARGURA, round(perto.height * LARGURA / perto.width)), Image.LANCZOS)
    t = ImageDraw.Draw(perto)
    for y, s in ((0, 1), (perto.height, -1)):
        t.polygon([(LARGURA / 2 - 16, y), (LARGURA / 2 + 16, y), (LARGURA / 2, y + s * 30)], fill=(220, 30, 30))
    fx0, fx1 = q['x0'] - 2 * larg, q['x1'] + 2 * larg
    fy0 = min(y0, y0 + q['g'] * (fx1 - xm), y0 + q['g'] * (fx0 - xm)); fy1 = max(y1, y1 + q['g'] * (fx1 - xm), y1 + q['g'] * (fx0 - xm))
    toda = im.crop(tuple(map(round, (fx0, fy0, fx1, fy1))))
    k = LARGURA / toda.width
    toda = toda.resize((LARGURA, round(toda.height * k)), Image.LANCZOS)
    ImageDraw.Draw(toda).rectangle([(x0 - fx0) * k, (y0 - fy0) * k, (x1 - fx0) * k, (y1 - fy0) * k], outline=(220, 30, 30), width=3)
    out = Image.new('RGB', (LARGURA, perto.height + 14 + toda.height), 'white')
    out.paste(perto, (0, 0)); out.paste(toda, (0, perto.height + 14))
    b = io.BytesIO()
    out.save(b, 'JPEG', quality=92)
    return b.getvalue()


def ler_resposta(t, n):
    """(número escolhido ou 0, descrição); None se não seguiu o formato."""
    t = re.sub(r'^\s*<(think|thought|thinking)>.*</\1>', '', t, flags=re.S).strip()
    m = re.search(r'RESPOSTA:\W*(\d+)\W*$', t)
    if not m or int(m[1]) > n:
        return None
    return int(m[1]), ' '.join(t[:m.start()].split())[:400]


def pontos(col):
    dados = A.preparar(col)
    div = A.triar(col, A.divergencias(col, dados))
    return dados[0], [d for d in div if d['tipo'] != 'lacuna' and d['triagem'] != 'regra']


def main(nome_col):
    from PIL import Image
    col = next((c for c in A.colunas() if c['coluna'] == nome_col), None)
    nome = col and A.arranjo(col).get('examinador')
    if not nome:
        raise SystemExit('a coluna precisa estar em colunas.csv, com um arranjo que tenha "examinador"')
    ficha, alvo = A.ficha('leitores', nome), A.P('exames', nome_col, nome)
    if os.path.exists(alvo + '.json'):
        raise SystemExit('exame já gravado; não se altera')
    chave = os.environ.get(ficha.get('chave') or '', '')
    if ficha['tipo'] != 'api' or ficha.get('chave') and not chave:
        raise SystemExit(f'o examinador precisa ser uma ficha "api", com a chave em {ficha.get("chave")}')
    with open(A.P('leituras', nome_col, 'A-lugares.json'), encoding='utf-8') as f:
        lugares = json.load(f)
    with open(A.P('prompts', 'exame.md'), 'rb') as f:
        bruto = f.read()
    base, pasta = bruto.decode().split('\n---\n', 1)[1].strip(), A.P('trabalho')
    os.makedirs(pasta, exist_ok=True)
    im = Image.open(X.baixar_foto(col, pasta)).convert('RGB')
    S, div = pontos(col)
    def um(d):
        ops = opcoes(d)
        jpeg = recortar(im, S, lugares, *d['_i'])
        pedido = base + '\n\nOpções:\n\n' + '\n'.join(f'{k + 1}. {dizer(o)}' for k, (o, _) in enumerate(ops))
        marca = A.sha256(json.dumps([ficha['url'], ficha['modelo'], ficha.get('extra'), pedido]).encode() + jpeg)[:16]
        guardado = os.path.join(pasta, f'exame-{marca}.json')       # interrompido, continua de onde parou
        if os.path.exists(guardado):
            with open(guardado, encoding='utf-8') as g:
                n, nota, modelo = json.load(g)
        else:
            for _ in range(3):
                t, modelo = X.pedir(ficha, chave, pedido, jpeg)
                r = ler_resposta(t, len(ops))
                if r:
                    break
                print(f'{d["id"]}, fora do formato: {t[-200:]!r}', flush=True)
            n, nota = r or (0, 'o examinador não seguiu o formato em 3 tentativas')
            A.gravar(guardado, json.dumps([n, nota, modelo], ensure_ascii=False))
        escolha = ops[n - 1][1] if n else '?'
        print(d['linha'], d['contexto'], [o for o, _ in ops], '->', escolha, flush=True)
        return modelo, {'id': d['id'], 'escolha': escolha, 'nota': nota}
    with ThreadPoolExecutor(ficha.get('ao_mesmo_tempo', 4)) as ex:
        tarefas = [ex.submit(um, d) for d in div]
        try:
            respostas = [t.result() for t in tarefas]
        except BaseException:
            for t in tarefas:
                t.cancel()
            raise
    modelos, linhas = {m for m, _ in respostas}, [x for _, x in respostas]
    s = io.StringIO()
    w = csv.DictWriter(s, ['id', 'escolha', 'nota'], lineterminator='\n')
    w.writeheader(); w.writerows(linhas)
    A.gravar(alvo + '.csv', s.getvalue())
    A.gravar(alvo + '.json', json.dumps({'examinador': nome, 'modelo': ' '.join(sorted(modelos)) or ficha['modelo'], 'data': datetime.date.today().isoformat(),
             'instrucao': A.sha256(bruto), 'parametros': ficha.get('extra', {}), 'sha256': A.sha256(s.getvalue().encode())}, ensure_ascii=False, indent=1) + '\n')
    print(f'{nome_col}: {len(linhas)} ponto(s) examinado(s), {sum(x["escolha"] == "?" for x in linhas)} sem resposta')
