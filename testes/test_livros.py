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

    def test_gaya_secundaria(self):
        def f(palavra, controle, inteira=True, livro='Amos'):
            s, c = A.ler_sinais(palavra), A.ler_sinais(controle)
            A.gaya_secundaria(s, [f'{livro}.1.1'] * len(s), c, {i: i for i in range(len(s))}, inteira)
            return ''.join(map(A.grupo, s))
        g = lambda x: ''.join(map(A.grupo, A.ler_sinais(x)))
        self.assertEqual(f('תִ֥הְיֶ֖ה', 'תִהְיֶ֖ה'), g('תִֽהְיֶ֖ה'))
        self.assertEqual(f('כִּ֥י־אָבַ֨ל', 'כִּי־אָבַ֨ל'), g('כִּֽי־אָבַ֨ל'))
        self.assertEqual(f('יִ֥חְיֶֽה', 'יִחְיֶֽה'), g('יִֽחְיֶֽה'))                 # silluq no fim do versículo
        for igual in (('תִ֥הְיֶ֖ה', 'תִ֥הְיֶ֖ה'), ('הֶ֥בֶל', 'הֶבֶל')):    # o controle tem merkha; é o acento da palavra
            self.assertEqual(f(*igual), g(igual[0]))
        self.assertEqual(f('תִ֥הְיֶ֖ה', 'תִהְיֶ֖ה', livro='Ps'), g('תִֽהְיֶ֖ה'))      # nos Salmos também
        self.assertEqual(f('הַגּ֫וֹיִ֥ם', 'הַגּ֫וֹיִם', livro='Ps'), g('הַגּ֫וֹיִ֥ם'))      # depois do ole, a merkha é o acento
        self.assertEqual(f('תִ֥הְיֶ֖ה', 'תִהְיֶ֖ה', livro='Job'), g('תִ֥הְיֶ֖ה'))

    def test_merkha_do_tevir(self):
        def f(texto, comeca=True):
            s = A.ler_sinais(texto)
            A.merkha_do_tevir(s, ['Hos.5.6'] * len(s), comeca)
            return ''.join(map(A.grupo, s))
        g = lambda x: ''.join(map(A.grupo, A.ler_sinais(x)))
        for a, b in (('יֵֽלְכ֛וּ', 'יֵ֥לְכ֛וּ'), ('הָאֽוֹצְרִ֛ים', 'הָא֥וֹצְרִ֛ים'), ('תִּלָּֽחֲמ֛וּ', 'תִּלָּ֥חֲמ֛וּ')):
            self.assertEqual(f(a), g(b))
        for igual in ('נִֽאֲצ֛וּ', 'הַֽמֲמַלְאִ֛ים', 'אֲשֶׁ֧ר יֵֽלְכ֛וּ', 'יֵֽלְכ֖וּ'):          # vogal breve; servo na palavra anterior; não é tevir
            self.assertEqual(f(igual), g(igual))
        self.assertEqual(f('יֵֽלְכ֛וּ', False), g('יֵֽלְכ֛וּ'))

    def test_notas_de_livro_automatico(self):
        """A descrição não pode negar o sof pasuq que o texto traz."""
        import contextlib, io
        l = next(x for x in A.livros_sozinhos() if x['livro'] == 'Ruth')
        with contextlib.redirect_stdout(io.StringIO()) as s:
            A.notas_livro('Ruth')
        tem = A.tem_sof_pasuq(l['colunas'].split())
        self.assertEqual('O sof pasuq não foi transcrito' in s.getvalue(), not tem)
        self.assertEqual('The sof pasuq was read on the photograph' in s.getvalue(), tem)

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

    def test_trechos(self):
        S = lambda t: [dict(s, linha='1', qere=[]) for s in A.ler_sinais(t)]
        col = {'coluna': 'p1-1a'}
        linhas = [{'coluna': 'p1-1a', 'verso': 'Jer.32.5', 'de': 'ושם יהיה עד', 'texto': '=1 מ[1]־… … הו*', 'controle': '', 'nota': 'n', 'nota_en': 'n'}]
        antes = A.ler_csv
        A.ler_csv = lambda p: linhas if p.endswith('trechos.csv') else antes(p)
        try:
            f, d, m = A.trechos(col, S('אב ושם יהיה עד גד'), ['Jer.32.5'] * 13, {i: i for i in range(13)})
            self.assertEqual([A.grupo_texto(f[a:b]) for a, b in A.palavras(f)], ['אב', 'ושם', 'מ[.]־', 'הו', 'גד'])
            self.assertEqual([(s.get('buraco'), s.get('buraco_fim')) for s in f if s.get('buraco') or s.get('buraco_fim')], [(None, 'solto')])
            self.assertEqual((len(d), m[9], m[10], 5 in m), (11, 11, 12, False))
            self.assertEqual(f[8]['notas'], [('n', 'n')])
            with self.assertRaises(SystemExit):
                A.trechos(col, S('אב גד'), ['x'] * 4, {})
        finally:
            A.ler_csv = antes

if __name__ == '__main__':
    unittest.main()
