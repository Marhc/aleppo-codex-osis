"""Faz uma leitura com um leitor descrito em leitores/NOME.json e a sela. Chamado por: aleppo.py ler COLUNA PARTE LEITOR

tipo "api": manda recortes da foto e a instrução de prompts/ a um serviço. Protocolos:
    anthropic   Messages API
    openai      chat completions; serve para OpenAI, Gemini, Ollama e outros serviços compatíveis
  A chave vem da variável de ambiente cujo nome está em "chave". Nunca a escreva em arquivo.
tipo "programa": roda um comando qualquer, que escreve em {saida} uma linha "NÚMERO TEXTO" por linha do manuscrito.
  Troca: {python} {coluna} {parte} {pasta} {saida} {foto} {recortes} (pasta com N-M.jpg, um recorte por grupo de linhas).

Requer pillow, só para recortar. As fotos ficam em trabalho/, fora do repositório.
"""
import http.client, base64, hashlib, io, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

import aleppo as A

AGENTE = 'aleppo-codex-osis/1.0 (https://github.com/Marhc/aleppo-codex-osis)'
ESPERA, VEZES = 5, 10                       # até uns 10 minutos por recorte, se o serviço estiver sobrecarregado


def endereco(url):
    m = re.search(r'/wiki/File:(.+)$', url)
    return 'https://commons.wikimedia.org/wiki/Special:Redirect/file/' + urllib.parse.quote(urllib.parse.unquote(m[1])) if m else url


def baixar_foto(col, pasta):
    alg, esperado = col['imagem_hash'].split(':', 1)
    if alg == 'pdf':                                        # página tirada do PDF do códice: pdf:SHA1-DO-PDF:PÁGINA
        import sys
        sys.path.insert(0, A.P('leitor'))
        import codice
        sha, n = esperado.split(':')
        destino = os.path.join(pasta, f'foto-pdf-{n}.jpg')
        return destino if os.path.exists(destino) else codice.pagina_do_pdf(sha, int(n), int(col['largura']), destino)
    destino = os.path.join(pasta, 'foto-' + esperado[:20] + '.jpg')       # as colunas de uma página usam a mesma
    if not os.path.exists(destino):
        req = urllib.request.Request(endereco(col['imagem_url']), headers={'User-Agent': AGENTE})
        with A.abrir(req, 120) as r, open(destino + '.tmp', 'wb') as f:
            f.write(r.read())
        os.replace(destino + '.tmp', destino)
    with open(destino, 'rb') as f:
        if hashlib.new(alg, f.read()).hexdigest() != esperado:
            raise SystemExit(f'{destino}: a imagem não é a registrada em colunas.csv')
    return destino


def recortes(foto, col, parte, por):
    """[(primeira linha, última linha, JPEG)], com folga para os sinais das linhas de cima e de baixo."""
    try:
        from PIL import Image
    except ImportError:
        raise SystemExit('falta a biblioteca de imagem: pip install pillow')
    n = {k: int(col[k]) for k in ('x', 'y', 'l', 'a', 'margem_x', 'margem_l', 'linha_ini', 'linha_fim')}
    im = Image.open(foto).convert('RGB')
    if im.width != int(col['largura']):
        raise SystemExit(f'a imagem tem {im.width} px de largura, e colunas.csv diz {col["largura"]}')
    passo = n['a'] / (n['linha_fim'] - n['linha_ini'] + 1)
    x0, x1 = (n['margem_x'], n['margem_x'] + n['margem_l']) if 'margem' in parte else (n['x'] - passo / 2, n['x'] + n['l'] + passo / 2)
    out = []
    for i in range(n['linha_ini'], n['linha_fim'] + 1, por):
        f = min(i + por - 1, n['linha_fim'])
        y0, y1 = n['y'] + (i - n['linha_ini'] - .7) * passo, n['y'] + (f - n['linha_ini'] + 1.7) * passo
        r = im.crop((max(0, int(x0)), max(0, int(y0)), min(im.width, int(x1)), min(im.height, int(y1))))
        k = min(4, 1500 / max(r.size))
        b = io.BytesIO()
        r.resize((round(r.width * k), round(r.height * k)), Image.LANCZOS).save(b, 'JPEG', quality=92)
        out.append((i, f, b.getvalue()))
    return out


def pedir(ficha, chave, texto, jpeg):
    """(resposta, modelo que respondeu). jpeg é uma imagem, ou uma lista de (legenda, imagem)."""
    local = urllib.parse.urlparse(ficha['url'])
    partes = [(None, jpeg)] if isinstance(jpeg, bytes) else jpeg
    b64 = lambda j: base64.b64encode(j).decode()
    if local.scheme != 'https' and local.hostname not in ('localhost', '127.0.0.1', '::1'):
        raise SystemExit('só se usa http com um serviço no próprio computador')
    cab = {'Content-Type': 'application/json', 'User-Agent': AGENTE}
    if ficha['protocolo'] == 'anthropic':
        cab.update({'x-api-key': chave, 'anthropic-version': '2023-06-01'})
        corpo = {'max_tokens': 16000, 'messages': [{'role': 'user', 'content': [
            *(x for t, j in partes for x in ([{'type': 'text', 'text': t}] if t else []) + [{'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': b64(j)}}]),
            {'type': 'text', 'text': texto}]}]}
    elif ficha['protocolo'] == 'openai':
        if chave:
            cab['Authorization'] = 'Bearer ' + chave
        corpo = {'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': texto},
            *(x for t, j in partes for x in ([{'type': 'text', 'text': t}] if t else []) + [{'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + b64(j)}}])]}]}
    else:
        raise SystemExit(f'protocolo desconhecido: {ficha["protocolo"]}')
    dados = json.dumps({**corpo, **ficha.get('extra', {}), 'model': ficha['modelo']}).encode()
    for vez in range(VEZES):
        try:
            with urllib.request.urlopen(urllib.request.Request(ficha['url'], dados, cab), timeout=600) as r:
                d = json.load(r)
            break
        except urllib.error.HTTPError as e:
            print(f'tentativa {vez + 1}: erro {e.code}', flush=True)
            motivo = e.read().decode('utf-8', 'replace')
            if e.code not in (408, 429, 500, 502, 503, 504, 529) or vez == VEZES - 1 or 'per day' in motivo or 'per-day' in motivo or 'insufficient_quota' in motivo:
                raise SystemExit(f'o serviço recusou o pedido ({e.code}): {motivo[:700]}')      # cota do dia ou crédito acabado: não adianta insistir
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError) as e:      # inclui resposta cortada no meio
            if vez == VEZES - 1:
                raise SystemExit(f'sem resposta de {local.hostname}: {getattr(e, "reason", e)!r}')
        time.sleep(min(ESPERA * 2 ** vez, 120))
    u = d.get('usage') or {}
    print(f"tokens: entrada {u.get('input_tokens', u.get('prompt_tokens'))} saída {u.get('output_tokens', u.get('completion_tokens'))}", flush=True)
    try:
        t = ''.join(b.get('text', '') for b in d['content']) if ficha['protocolo'] == 'anthropic' else d['choices'][0]['message']['content']
    except (KeyError, IndexError, TypeError):
        t = None
    return t or '', d.get('model') or ficha['modelo']


def aproveitar(resposta, i, f, parte):
    """As linhas da resposta, ou None se ela não segue o formato. Nunca se corrige o que o leitor escreveu."""
    resposta = re.sub(r"^\s*<(think|thought|thinking)>.*</\1>", "", resposta, flags=re.S)      # raciocínio que alguns modelos põem antes da resposta
    ls = [x.strip() for x in resposta.splitlines() if x.strip() and not x.strip().startswith('```')]
    if 'margem' in parte:
        if ls == ['nenhuma']:
            return []
        return ls if ls and all(re.match(r'\d+\s+\+?[^=]+=\s*\S', x) and i <= int(re.match(r'\d+', x)[0]) <= f for x in ls) else None
    m = [re.match(r'(\d+)[\t .:)]+(.+)$', x) for x in ls]
    if not all(m) or [int(x[1]) for x in m] != list(range(i, f + 1)):
        return None
    try:
        for x in m:
            A.ler_sinais(x[2])
    except SystemExit:
        return None
    return [f'{x[1]} {x[2]}' for x in m]


def por_api(ficha, nome, col, parte, pasta, foto):
    chave = os.environ.get(ficha['chave'], '') if ficha.get('chave') else ''
    if ficha.get('chave') and not chave:
        raise SystemExit(f'defina a variável de ambiente {ficha["chave"]} com a sua chave de API')
    with open(A.P('prompts', 'margem.md' if 'margem' in parte else 'leitura.md'), encoding='utf-8') as f:
        base = f.read().split('\n---\n', 1)[1].strip()
    texto = {}
    if 'margem' in parte:                                   # a margem se ancora na leitura do texto feita pela mesma parte
        with open(A.P('leituras', col['coluna'], ('A' if A.continua(col['coluna'], parte[0]) else parte[0]) + '.txt'), encoding='utf-8') as f:
            texto = {re.match(r'\s*(\d+)', x)[1]: x for x in f.read().splitlines() if re.match(r'\s*\d', x)}
        if not texto:
            raise SystemExit('leia primeiro o texto; a margem se ancora nele')
    linhas, modelos = [], set()
    for i, f, jpeg in recortes(foto, col, parte, ficha.get('linhas_por_recorte', 3)):
        pedido = base + f'\n\nA imagem mostra as linhas {i} a {f}. Escreva só essas, com esses números. Ignore os pedaços das linhas vizinhas, em cima e embaixo.'
        if texto:
            pedido += '\n\nTranscrição do texto dessas linhas:\n' + '\n'.join(texto[str(k)] for k in range(i, f + 1) if str(k) in texto)
        marca = A.sha256(json.dumps([ficha['url'], ficha['modelo'], ficha.get('extra'), pedido]).encode() + jpeg)[:16]
        guardado = os.path.join(pasta, f'{col["coluna"]}-{parte}-{marca}.json')     # interrompido, continua de onde parou
        if os.path.exists(guardado):
            with open(guardado, encoding='utf-8') as g:
                r = json.load(g)
            achadas, modelo = r['linhas'], r['modelo']
        else:
            for vez in range(3):
                resposta, modelo = pedir(ficha, chave, pedido, jpeg)
                achadas = aproveitar(resposta, i, f, parte)
                if achadas is not None:
                    break
                print(f'linhas {i} a {f}, fora do formato: {resposta[:150]!r} ... {resposta[-500:]!r}', flush=True)
            else:
                raise SystemExit(f'linhas {i} a {f}: o leitor não seguiu o formato em 3 tentativas. Última resposta:\n{resposta[:600]}')
            A.gravar(guardado, json.dumps({'linhas': achadas, 'modelo': modelo, 'resposta': resposta}, ensure_ascii=False))
        linhas += achadas
        modelos.add(modelo)
        print(f'linhas {i} a {f} lidas\n' + '\n'.join(achadas), flush=True)
    return '\n'.join(linhas or ['nenhuma']) + '\n', ' '.join(sorted(modelos))


def main(nome_col, parte, nome):
    col = next((c for c in A.colunas() if c['coluna'] == nome_col), None)
    if not col or parte not in ('A', 'B', 'A-margem', 'B-margem'):
        raise SystemExit('uso: ler COLUNA A|B|A-margem|B-margem LEITOR (a coluna precisa estar em colunas.csv)')
    ficha, alvo = A.ficha('leitores', nome), A.P('leituras', nome_col, parte)
    if parte not in ficha.get('partes', [parte]):
        raise SystemExit(f'{nome} só faz a parte {" ou ".join(ficha["partes"])}')
    if os.path.exists(alvo + '.json'):
        raise SystemExit('leitura já selada; não se altera')
    if os.path.exists(alvo + '.txt') and os.path.getsize(alvo + '.txt'):
        raise SystemExit(f'{parte}.txt já tem conteúdo; sele-o com "registrar" ou apague-o')
    pasta = A.P('trabalho')
    os.makedirs(pasta, exist_ok=True)
    extra = {k: ficha[k] for k in ('escrita_continua', 'treinado_com') if ficha.get(k)}
    if os.environ.get('MODELO'):
        raise SystemExit('a variável MODELO serve só para comparar modelos; retire-a antes de fazer uma leitura que será selada')
    if ficha['tipo'] == 'api':
        if not ficha['modelo']:
            raise SystemExit(f'preencha "modelo" em leitores/{nome}.json com o nome que o serviço usa')
        saida, versao = por_api(ficha, nome, col, parte, pasta, baixar_foto(col, pasta))
        leitor, instrucao = ficha['modelo'], None
        extra['parametros'] = {'servico': urllib.parse.urlparse(ficha['url']).hostname, 'linhas_por_recorte': ficha.get('linhas_por_recorte', 3), **ficha.get('extra', {})}
    elif ficha['tipo'] == 'programa':
        arq, cmd = os.path.join(pasta, f'{nome_col}-{parte}-{nome}.txt'), ficha['comando']
        if os.path.exists(arq):
            os.remove(arq)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        troca = {'{python}': sys.executable, '{coluna}': nome_col, '{parte}': parte, '{pasta}': pasta, '{saida}': arq}
        if any('{foto}' in x or '{recortes}' in x for x in cmd):
            troca['{foto}'] = baixar_foto(col, pasta)
        if any('{recortes}' in x for x in cmd):
            troca['{recortes}'] = os.path.join(pasta, f'{nome_col}-{parte}-recortes')
            os.makedirs(troca['{recortes}'], exist_ok=True)
            for i, f, jpeg in recortes(troca['{foto}'], col, parte, ficha.get('linhas_por_recorte', 1)):
                with open(os.path.join(troca['{recortes}'], f'{i}-{f}.jpg'), 'wb') as g:
                    g.write(jpeg)
        for k, v in troca.items():
            cmd = [x.replace(k, v) for x in cmd]
        subprocess.run(cmd, cwd=A.RAIZ, check=True)
        with open(arq, encoding='utf-8') as f:
            saida = f.read()
        if os.path.exists(arq + '.lugares.json'):
            os.replace(arq + '.lugares.json', alvo + '-lugares.json')
        leitor, versao, instrucao = nome, ficha.get('versao', ''), f'leitores/{nome}.json sha256:' + A.sha256(json.dumps(ficha, sort_keys=True).encode())
        if ficha.get('modelo'):
            with open(A.P(*ficha['modelo'].split('/')), encoding='utf-8') as f:
                m = json.load(f)
            versao, instrucao = m['versao'], f'{ficha["modelo"]} sha256:{m["sha256"]}'
            if m.get('treinado_com'):
                extra['treinado_com'] = m['treinado_com']
    else:
        raise SystemExit(f'leitores/{nome}.json: tipo deve ser "api" ou "programa"')
    A.gravar(alvo + '.txt', saida)
    try:
        A.registrar(nome_col, parte, leitor, versao, instrucao, **extra)
    except SystemExit:
        os.remove(alvo + '.txt')
        raise
