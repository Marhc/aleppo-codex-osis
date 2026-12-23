"""O método tem de valer com outros leitores, outro controle e outros serviços."""
import io, json, os, sys, threading, unicodedata, unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, 'leitores'), os.path.join(RAIZ, 'testes')]
import aleppo
import executar
from test_aleppo import Base, N

try:
    import PIL
except ImportError:
    PIL = None


def escreve(caminho, dados):
    aleppo.gravar(caminho, json.dumps(dados, ensure_ascii=False))


class Triagem(Base):
    def prova(self, n, falhas):
        """Evidência simulada: n pontos de cada classe já decididos."""
        i = aleppo.identidade(self.col)
        return {(i, aleppo.classificar(d, self.col)[0]): [n, falhas] for d in aleppo.divergencias(self.col)}

    def aceitos(self, ev):
        return [d for d in aleppo.triar(self.col, aleppo.divergencias(self.col), ev) if d['triagem'] == 'regra']

    def sem_sorteio(self, **troca):
        a = aleppo.arranjo()
        a['triagem'].update(semente='nenhum', amostra=.05, **troca)
        escreve(aleppo.P('arranjos', 'padrao.json'), a)

    def test_sem_evidencia_tudo_vai_para_revisao(self):
        self.assertEqual(self.aceitos({}), [])
        self.assertEqual(self.aceitos(self.prova(58, 0)), [])        # 58 acertos ainda não bastam para 5%

    def test_com_evidencia_so_passa_o_que_a_regra_cobre(self):
        self.sem_sorteio()
        ok = self.aceitos(self.prova(1000, 0))
        self.assertTrue(ok)
        for d in ok:
            self.assertIn(d['tipo'], ('leitura', 'conferir'))
            self.assertIn(d['controle'], (d['A'], d['B']))
        self.assertEqual(self.aceitos(self.prova(1000, 100)), [])    # a regra falha 10%: volta tudo para revisão

    def test_aceito_por_regra_nao_sobe_de_nivel(self):
        self.sem_sorteio()
        ev = self.prova(1000, 0)
        ok = {d['id'] for d in self.aceitos(ev)}
        self.decide('ana')
        p = aleppo.P('decisoes', N, 'ana.csv')
        with open(p, encoding='utf-8') as f:
            ls = f.read().splitlines()
        aleppo.gravar(p, '\n'.join(x for x in ls if x[:10] not in ok) + '\n')
        r = aleppo.resolver(self.col, ev)
        self.assertEqual((r[2], r[4]), ('triado', len(ok)))
        self.assertIn(f'{len(ok)} ponto(s) aceito(s) por regra', aleppo.osis(self.col, 'completo', r))

    def test_sorteados_continuam_na_pagina(self):
        self.sem_sorteio()
        ev = self.prova(1000, 0)
        poucos = len(self.aceitos(ev))
        a = aleppo.arranjo()
        a['triagem']['amostra'] = 1
        escreve(aleppo.P('arranjos', 'padrao.json'), a)
        self.assertEqual((poucos > 0, self.aceitos(ev)), (True, []))

    def test_evidencia_vem_das_decisoes(self):
        self.decide('ana')
        ev = aleppo.evidencias()
        self.assertTrue(ev)
        self.assertEqual(sum(f for _, f in ev.values()), 0)
        d = next(d for d in aleppo.divergencias(self.col) if aleppo.classificar(d, self.col)[0])
        self.decide('bia', **{d['id']: 'ט'})
        self.assertEqual(sum(f for _, f in aleppo.evidencias().values()), 1)

    def test_trocar_leitor_zera_a_evidencia(self):
        self.sem_sorteio()
        ev = self.prova(1000, 0)
        m = aleppo.selo(N, 'B')
        escreve(aleppo.P('leituras', N, 'B.json'), dict(m, leitor='outro'))
        self.assertEqual(self.aceitos(ev), [])

    def test_quem_aprendeu_com_o_controle_nao_e_testemunha(self):
        d = next(d for d in aleppo.divergencias(self.col) if (aleppo.classificar(d, self.col)[0] or '').startswith('A e controle'))
        escreve(aleppo.P('leituras', N, 'A.json'), dict(aleppo.selo(N, 'A'), treinado_com='leningrado'))
        self.assertEqual(aleppo.classificar(d, self.col), (None, None))

    def test_amostra_nao_pode_ser_zero(self):
        a = aleppo.arranjo()
        a['triagem']['amostra'] = 0
        escreve(aleppo.P('arranjos', 'padrao.json'), a)
        with self.assertRaises(SystemExit):
            aleppo.arranjo()


class OutroTexto(Base):
    def linhas(self, muda=lambda t: t):
        """Deuteronômio 33 do controle, reescrito no formato simples e registrado como outro texto."""
        q, out = [], []
        versos, n = aleppo.controle('Deut.33.9', 'Deut.33.14', q), 0
        for i, S in versos:
            t = ''.join((' ' if s['novo'] else '') + aleppo.grupo(s) for s in S)
            for a, b, qere in q:
                if n <= a < n + len(S):
                    k = ''.join(s['c'] for s in S[a - n:b - n])
                    pedaco = ' ' + ''.join(aleppo.grupo(s) for s in S[a - n:b - n])
                    t = t.replace(pedaco, ' {' + k + '|' + qere + '}')
            n += len(S)
            out.append(f'{i}\t{muda(t.strip())}')
        aleppo.gravar(aleppo.P('meu', 'Deut.txt'), '\n'.join(out) + '\n')
        with redirect_stdout(io.StringIO()):
            aleppo.registrar_texto('meu', 'linhas', 'meu/{livro}.txt', 'Deut')
        escreve(aleppo.P('arranjos', 'outro.json'), {'controle': 'meu'})

    def test_mesmo_texto_em_outro_formato_da_o_mesmo_resultado(self):
        antes = [(d['tipo'], d['A'], d['B'], d['controle']) for d in aleppo.divergencias(self.col)]
        self.linhas()
        outra = dict(self.col, arranjo='outro')
        self.assertEqual([(d['tipo'], d['A'], d['B'], d['controle']) for d in aleppo.divergencias(outra)], antes)
        self.assertNotEqual(aleppo.identidade(outra), aleppo.identidade(self.col))
        self.assertEqual(len(aleppo.controle('Deut.33.9', 'Deut.33.9', x := [], 'meu')) + len(x), 2)

    def test_arranjo_sem_triagem_revisa_tudo(self):
        self.linhas()
        outra = dict(self.col, arranjo='outro')
        self.assertNotIn('regra', {d['triagem'] for d in aleppo.triar(outra, aleppo.divergencias(outra))})

    def test_texto_alterado_e_recusado(self):
        self.linhas()
        with open(aleppo.P('meu', 'Deut.txt'), 'a', encoding='utf-8') as f:
            f.write('# mudou\n')
        with self.assertRaises(SystemExit):
            aleppo.livro_controle('Deut', 'meu')


class JsonDoMam(unittest.TestCase):
    def osis(self, *cel):
        d = {'book39s': [{'sub_book_name': None, 'chapters': {'1': {'1': [[], [], list(cel)]}}}]}
        return aleppo.mam_em_osis(json.dumps(d).encode(), 'Jer', None).decode()

    def test_so_o_texto_entra(self):
        nota = {'tmpl_name': 'נוסח', 'tmpl_params': {'1': 'אָב', '2': 'nota com דד'}}
        kq = {'tmpl_name': 'כו״ק', 'tmpl_params': {'1': 'שבותם', '2': 'שְׁבִיתָֽם', 'כתיב מנוקד': 'שְׁבִותָֽם'}}
        x = self.osis(nota, ' ', kq, '׃')
        self.assertNotIn('דד', x)
        self.assertIn('<w type="x-ketiv">שבותם</w>', x)
        self.assertIn('שְׁבִיתָֽם', x)

    def test_modelo_desconhecido_e_erro(self):
        with self.assertRaises(SystemExit):
            self.osis({'tmpl_name': 'novo', 'tmpl_params': {'1': 'אב'}})


class Servico(BaseHTTPRequestHandler):
    pedidos, respostas = [], []

    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        Servico.pedidos.append((self.path, dict(self.headers), corpo))
        codigo, texto = Servico.respostas.pop(0)
        r = {'model': 'modelo-x', 'content': [{'type': 'text', 'text': texto}]} if 'messages' in self.path \
            else {'model': 'modelo-x', 'choices': [{'message': {'content': texto}}]}
        dados = json.dumps(r).encode()
        self.send_response(codigo)
        self.send_header('Content-Length', str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def log_message(self, *a):
        pass


class Leitores(Base):
    def setUp(self):
        super().setUp()
        self.s = HTTPServer(('127.0.0.1', 0), Servico)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.s.server_port}'
        Servico.pedidos, Servico.respostas, executar.ESPERA = [], [], 0
        for x in ('B.txt', 'B.json'):
            os.remove(aleppo.P('leituras', N, x))
        with open(aleppo.P('leituras', N, 'A.txt'), encoding='utf-8') as f:
            self.texto = [x for x in f.read().splitlines() if x[:1].isdigit()]
        self.foto, executar.baixar_foto = executar.baixar_foto, lambda col, pasta: self.falsa(pasta)
        os.environ['CHAVE_DE_TESTE'] = 'segredo-123'

    def tearDown(self):
        executar.baixar_foto = self.foto
        self.s.shutdown()
        self.s.server_close()
        super().tearDown()

    def falsa(self, pasta):
        from PIL import Image
        p = os.path.join(pasta, 'f.jpg')
        Image.new('RGB', (int(self.col['largura']), int(self.col['altura'])), 'white').save(p)
        return p

    def ficha(self, protocolo, caminho, **mais):
        escreve(aleppo.P('leitores', 'teste.json'), dict({'tipo': 'api', 'protocolo': protocolo, 'url': self.url + caminho, 'chave': 'CHAVE_DE_TESTE',
                                                          'modelo': 'modelo-x', 'linhas_por_recorte': 3, 'extra': {}}, **mais))

    def grupos(self):
        return [(200, '\n'.join(self.texto[i:i + 3])) for i in range(0, len(self.texto), 3)]

    @unittest.skipUnless(PIL, 'requer pillow')
    def test_os_dois_protocolos(self):
        for protocolo, caminho in (('anthropic', '/v1/messages'), ('openai', '/v1/chat/completions')):
            self.ficha(protocolo, caminho)
            Servico.respostas = [(429, '')] + self.grupos()          # um "espere" no começo não derruba a leitura
            self.silencio(executar.main, N, 'B', 'teste')
            self.assertEqual([aleppo.grupo(s) for s in aleppo.leitura(N, 'A')], [aleppo.grupo(s) for s in aleppo.leitura(N, 'B')])
            m = aleppo.selo(N, 'B')
            self.assertEqual((m['leitor'], m['parametros']['linhas_por_recorte']), ('modelo-x', 3))
            for raiz, _, arqs in os.walk(aleppo.RAIZ):               # a chave não vai parar em arquivo nenhum
                for a in arqs:
                    if a.endswith(('.json', '.txt', '.csv')):
                        with open(os.path.join(raiz, a), encoding='utf-8') as f:
                            self.assertNotIn('segredo-123', f.read())
            pedido = json.dumps(Servico.pedidos[-1][2], ensure_ascii=False)
            self.assertNotIn('Deut', pedido)                         # não se conta ao leitor de que passagem se trata
            for x in ('B.txt', 'B.json'):
                os.remove(aleppo.P('leituras', N, x))
        self.assertEqual({k.lower(): v for k, v in Servico.pedidos[0][1].items()}['x-api-key'], 'segredo-123')
        self.assertEqual(Servico.pedidos[-1][1]['Authorization'], 'Bearer segredo-123')

    @unittest.skipUnless(PIL, 'requer pillow')
    def test_resposta_fora_do_formato_nao_vira_leitura(self):
        self.ficha('openai', '/v1/chat/completions')
        Servico.respostas = [(200, 'Claro! Aqui está a transcrição:')] * 3
        with self.assertRaises(SystemExit):
            self.silencio(executar.main, N, 'B', 'teste')
        self.assertFalse(os.path.exists(aleppo.P('leituras', N, 'B.txt')))

    @unittest.skipUnless(PIL, 'requer pillow')
    def test_programa_qualquer(self):
        with open(aleppo.P('leituras', N, 'A.txt'), encoding='utf-8') as f:
            aleppo.gravar(aleppo.P('pronto.txt'), f.read())
        aleppo.gravar(aleppo.P('meu.py'), 'import os, shutil, sys\nassert os.listdir(sys.argv[1])\nshutil.copy("pronto.txt", sys.argv[2])\n')
        escreve(aleppo.P('leitores', 'meu.json'), {'tipo': 'programa', 'comando': ['{python}', 'meu.py', '{recortes}', '{saida}'], 'versao': '1'})
        self.silencio(executar.main, N, 'B', 'meu')
        self.assertEqual(aleppo.selo(N, 'B')['leitor'], 'meu')

    def test_chave_ausente_e_http_externo(self):
        with self.assertRaises(SystemExit):
            executar.pedir({'url': 'http://exemplo.com/x', 'protocolo': 'openai', 'modelo': 'm'}, 'k', 't', b'')
        self.ficha('openai', '/x', chave='NAO_DEFINIDA')
        with self.assertRaises(SystemExit):
            executar.por_api(aleppo.ficha('leitores', 'teste'), 'teste', self.col, 'B', self.d, '')

    def test_raciocinio_antes_da_resposta(self):
        self.assertEqual(executar.aproveitar('<thought>1 אב talvez\n2 גד</thought>1 אָב\n2 גַּד', 1, 2, 'A'), ['1 אָב', '2 גַּד'])
        self.assertIsNone(executar.aproveitar('<thought>1 אָב\n2 גַּד', 1, 2, 'A'))      # raciocínio que não terminou não é leitura

    def test_margem(self):
        self.assertEqual(executar.aproveitar('nenhuma', 4, 6, 'B-margem'), [])
        self.assertEqual(executar.aproveitar('5 בנו = בניו', 4, 6, 'B-margem'), ['5 בנו = בניו'])
        self.assertIsNone(executar.aproveitar('9 בנו = בניו', 4, 6, 'B-margem'))


if __name__ == '__main__':
    unittest.main()
