import contextlib, io, json, os, shutil, sys, tempfile, unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import aleppo as A


class Livros(unittest.TestCase):
    def test_montagem(self):
        livro = next(x for x in A.livros() if x['livro'] == 'Zeph')
        letras, donos, nivel, q = A.montar(livro)
        self.assertEqual(q['versiculos'], 53)
        self.assertIn(nivel, ('provisorio', 'revisto'))
        self.assertEqual(q['corte'], ('', '1'))                         # a folha seguinte se perdeu
        self.assertEqual([s['pagina'] for i, s in enumerate(letras) if not i or letras[i - 1]['pagina'] != s['pagina']],
                         ['400.3', '401.1', '401.2', '401.3', '402.1', '402.2', '402.3'])
        for a, b in A.palavras(letras):                                 # toda leitura incerta diz por quê
            if any(s['duvida'] for s in letras[a:b]):
                self.assertTrue(any(s.get('notas') for s in letras[a:b]), donos[a])
        with self.assertRaises(SystemExit):                             # não se publica livro com versículo faltando
            A.montar(dict(livro, colunas=livro['colunas'].replace('piloto-sofonias ', '')))

    def test_maqqef(self):
        livro = next(x for x in A.livros() if x['livro'] == 'Mic')
        t = A.pagina_livro(livro)
        itens = json.JSONDecoder().raw_decode(t, t.index('"itens":') + 8)[0]
        self.assertTrue(all(len(i['o']) > 1 for i in itens))             # uma opção só empurraria a resposta
        ms = [i['k'] for i in itens if i.get('m')]
        self.assertEqual(len(ms), 3)
        antes = {c: list(A.pendencias_divisao(c)) for c in ('p395-1a', 'p395-1d')}
        pastas = [A.P('decisoes', c, 'divisao') for c in antes]
        self.assertFalse(any(map(os.path.exists, pastas)))
        certo = {f'{c}:{x["id"]}': x['sinal'] for c in antes for x in A.lugares_divisao(c)}
        troca = {'maqqef': 'espaço', 'espaço': 'maqqef'}

        def envia(quem, resp, *resto):
            with tempfile.NamedTemporaryFile('w', suffix='.txt', encoding='utf-8', delete=False) as f:
                f.write('ALEPPO-REVIEW Mic 000000000000 ' + json.dumps(resp, ensure_ascii=False))
            with contextlib.redirect_stdout(io.StringIO()) as o:
                A.importar(f.name, quem, *resto)
            os.unlink(f.name)
            return o.getvalue()
        try:
            self.assertIn('3 de', envia('teste-a', {k: [certo[k]] for k in ms}))
            self.assertEqual([A.pendencias_divisao(c) for c in antes], [[], []])
            for q in ('teste-b', 'teste-c', 'teste-d'):
                envia(q, {ms[0]: [troca[certo[ms[0]]]]})
            self.assertEqual([p[1] for p in A.pendencias_divisao(ms[0].split(':')[0])], [A.MAIORIA])
            self.assertEqual([r[0] for r in A.reexames(livro)], [ms[0]])
            self.assertIn('hebraico: 5:2', envia('teste-b', {ms[0]: ['א']}, True))
            envia(A.ISSUES.split('/')[3], {ms[0]: [troca[certo[ms[0]]]]}, False, True)
            self.assertEqual(A.pendencias_divisao(ms[0].split(':')[0]), [])
            col = next(c for c in A.colunas() if c['coluna'] == ms[0].split(':')[0])
            f = A.resolver(col)[0]
            x = next(x for x in A.lugares_divisao(col['coluna']) if x['id'] == ms[0].split(':')[1])
            self.assertEqual('\u05be' in f[A.acha_palavra(col['coluna'], f, x)[1] - 1]['s'], troca[certo[ms[0]]] == 'maqqef')
        finally:
            for p in pastas:
                shutil.rmtree(p, ignore_errors=True)
                if os.path.isdir(os.path.dirname(p)) and not os.listdir(os.path.dirname(p)):
                    os.rmdir(os.path.dirname(p))

    def test_divisao_do_controle(self):
        sinais = lambda t: [{'c': c, 's': {'\u05be'} if q == '-' else set(), 'novo': n} for c, q, n in t]
        C = sinais([('א', '', True), ('ב', '-', False), ('ג', '', True), ('ד', '', False)])
        F = sinais([('א', '-', True), ('ב', '', False), ('ג', '', False), ('ד', '', True)])
        A.divisao_do_controle(F, C, {i: i for i in range(4)})
        self.assertEqual([(s['novo'], bool(s['s'])) for s in F], [(True, False), (False, True), (True, False), (False, False)])
        F = sinais([('א', '', True), ('ב', '', False), (A.LACUNA, '', False), (A.LACUNA, '', True)])      # a última palavra se perdeu
        A.divisao_do_controle(F, C, {0: 0, 1: 1})
        self.assertEqual([s['novo'] for s in F], [True, False, True, False])

    def test_tabelas_sem_colunas_a_mais(self):
        """Vírgula sem aspas desloca as colunas seguintes: já deixou errado o "O que mudou" de três livros."""
        import csv, glob, os
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for arq in glob.glob(os.path.join(raiz, '*.csv')):
            with open(arq, encoding='utf-8', newline='') as f:
                linhas = [r for r in csv.reader(f) if r]
            for n, r in enumerate(linhas, 1):
                self.assertEqual(len(r), len(linhas[0]), f'{os.path.basename(arq)}, linha {n}')

if __name__ == '__main__':
    unittest.main()
