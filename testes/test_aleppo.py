import csv, io, os, re, shutil, sys, tempfile, unicodedata, unittest
from contextlib import redirect_stdout
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import aleppo
N = 'exemplo-deut33'


class Base(unittest.TestCase):
    def setUp(self):
        aleppo.livro_controle('Deut')
        self.d = tempfile.mkdtemp()
        r = os.path.join(self.d, 'r')
        shutil.copytree(RAIZ, r, ignore=shutil.ignore_patterns('.git'))
        shutil.rmtree(os.path.join(r, 'decisoes'), ignore_errors=True)
        self.antes, aleppo.RAIZ = aleppo.RAIZ, r
        self.col = next(c for c in aleppo.colunas() if c['coluna'] == N)

    def tearDown(self):
        aleppo.RAIZ = self.antes
        shutil.rmtree(self.d)

    def troca(self, leitor, a, b):
        p = aleppo.P('leituras', self.col['coluna'], leitor + '.txt')
        with open(p, encoding='utf-8') as f:
            t = f.read()
        a, b, t = (unicodedata.normalize('NFD', x) for x in (a, b, t))
        self.assertIn(a, t)
        aleppo.gravar(p, t.replace(a, b, 1))

    def decide(self, revisor, **troca):
        s = io.StringIO()
        w = csv.writer(s)
        w.writerow(['id', 'decisao', 'nota'])
        for d in aleppo.divergencias(self.col):
            if d['tipo'] != 'lacuna':
                w.writerow([d['id'], troca.get(d['id'], d['A'] or '∅'), ''])
        for d in aleppo.divergencias_qere(self.col)[1]:
            w.writerow([d['id'], troca.get(d['id'], d['A']), ''])
        aleppo.gravar(aleppo.P('decisoes', N, revisor + '.csv'), s.getvalue())

    def silencio(self, f, *a):
        with redirect_stdout(io.StringIO()):
            return f(*a)


class Testes(Base):
    def test_erros_plantados_e_variantes(self):
        t = [(d['tipo'], d['camadas']) for d in aleppo.divergencias(self.col)]
        self.assertEqual(sorted(c for k, c in t if k == 'leitura'), ['acentos', 'consoantes', 'vogais'])
        self.assertEqual(sorted(c for k, c in t if k == 'variante?'), ['consoantes', 'vogais', 'vogais'])
        self.assertEqual([k for k, _ in t].count('duvida'), 1)

    @unittest.skipIf(os.environ.get('SAIDAS_PENDENTES'), 'as saídas serão refeitas pela automação')
    def test_reproduz_byte_a_byte(self):
        aleppo.RAIZ = self.antes   # o repositório como está
        self.silencio(aleppo.verificar)

    def test_niveis(self):
        self.assertEqual(aleppo.resolver(self.col)[2], 'rascunho')
        self.decide('ana')
        self.assertEqual(aleppo.resolver(self.col)[2], 'provisorio')
        self.decide('bia')
        _, _, n, p, _ = aleppo.resolver(self.col)
        self.assertEqual((n, p), ('revisto', []))
        self.assertNotIn('x-duvidosa">כ', aleppo.osis(self.col, 'completo'))

    def test_desacordo_e_desempate(self):
        i = next(d['id'] for d in aleppo.divergencias(self.col) if d['tipo'] == 'variante?' and 'consoantes' in d['camadas'])
        self.decide('ana')
        self.decide('bia', **{i: 'י'})
        self.assertEqual(aleppo.resolver(self.col)[2], 'rascunho')
        aleppo.gravar(aleppo.P('decisoes', N, 'desempate.csv'), f'id,decisao,nota\n{i},∅,\n')
        self.assertEqual(aleppo.resolver(self.col)[2], 'revisto')

    def test_segundo_revisor_nao_rebaixa(self):
        i = next(d['id'] for d in aleppo.divergencias(self.col) if d['tipo'] == 'variante?' and 'consoantes' in d['camadas'])
        self.decide('ana')
        so = aleppo.resolver(self.col)
        self.decide('gh-bia', **{i: 'י'})
        f, _, nivel, pend, _ = aleppo.resolver(self.col)
        self.assertEqual((nivel, pend[-1:] and [p for p in pend if p[1] == aleppo.DISCORDA]), ('provisorio', [(i, aleppo.DISCORDA)]))
        self.assertEqual([(s['c'], s['s']) for s in f], [(s['c'], s['s']) for s in so[0]])

    def test_maioria_contra_o_primeiro_pede_reexame(self):
        i = next(d['id'] for d in aleppo.divergencias(self.col) if d['tipo'] == 'variante?' and 'consoantes' in d['camadas'])
        ve = lambda: (lambda r: (r[2], [p[1] for p in r[3] if p[0] == i], [(s['c'], s['s']) for s in r[0]], any('2 revisores leram' in n[0] for s in r[0] for n in s.get('notas', []))))(aleppo.resolver(self.col))
        self.decide('ana')
        texto = ve()[2]
        self.decide('gh-bia', **{i: 'י'})
        self.decide('gh-caio', **{i: 'י'})
        self.assertEqual(ve(), ('provisorio', [aleppo.MAIORIA], texto, True))     # nada muda sozinho, mas a nota já diz
        p = aleppo.P('decisoes', N, 'desempate.csv')
        aleppo.gravar(p, f'id,decisao,nota\n{i},∅,\n')                            # o primeiro mantém a sua
        self.assertEqual(ve(), ('provisorio', [], texto, True))
        aleppo.gravar(p, f'id,decisao,nota\n{i},י,\n')                            # o primeiro muda
        nivel, pend, novo, nota = ve()
        self.assertEqual((nivel, pend, nota), ('revisto', [], False))
        self.assertNotEqual(novo, texto)
        os.remove(p)
        self.decide('gh-davi')                                                    # dois a dois: não há maioria
        self.assertEqual(ve(), ('provisorio', [aleppo.DISCORDA], texto, False))

    def test_decisao_orfa_e_recusada(self):
        aleppo.gravar(aleppo.P('decisoes', N, 'ana.csv'), 'id,decisao,nota\n0000000000,א,\n')
        with self.assertRaises(SystemExit):
            aleppo.resolver(self.col)

    def test_leitura_selada(self):
        self.troca('A', 'שָׁ֑מֶשׁ', 'שָׁ֣מֶשׁ')
        with self.assertRaises(SystemExit):
            self.silencio(aleppo.verificar)

    def test_lacuna_nao_e_preenchida(self):
        for l in 'AB':
            self.troca(l, 'לָבֶ֖טַח', 'לָ[2]ח')
        self.assertIn('לָ<seg type="x-lacuna" subType="x-2">[..]</seg>ח', aleppo.osis(self.col, 'completo'))

    def test_perturba_cada_letra_e_cada_sinal(self):
        """Toda troca, perda ou acréscimo em A vira divergência."""
        base = {d['id'] for d in aleppo.divergencias(self.col)}
        original, casos = aleppo.leitura, 0
        ref = original(N, 'A')
        def testa(i, muda):
            nonlocal casos
            def falsa(c, l):
                s = original(c, l)
                if l == 'A':
                    muda(s[i])
                return s
            aleppo.leitura = falsa
            try:
                self.assertTrue({d['id'] for d in aleppo.divergencias(self.col)} - base, i)
            finally:
                aleppo.leitura = original
            casos += 1
        for i, s in enumerate(ref):
            testa(i, lambda x: x.update(c='ט' if x['c'] != 'ט' else 'ס'))
            for m in s['s']:
                testa(i, lambda x: x['s'].discard(m))
            testa(i, lambda x: x['s'].symmetric_difference_update((x['s'] & {'\u05a5', '\u05bd'}) or {'\u05bd'}))   # traço vertical a mais ou a menos
        self.assertGreater(casos, 400)

    def test_mesma_forma_nao_e_divergencia(self):
        # yetiv lido como mahpakh, por exemplo, não é erro de leitura
        self.assertEqual(aleppo.forma({'\u059a'}), aleppo.forma({'\u05a4'}))
        self.assertEqual(aleppo.forma({'\u05bd'}), aleppo.forma({'\u05a5'}))
        self.assertNotEqual(aleppo.forma({'\u05bd'}), aleppo.forma({'\u0596'}))

    def test_camadas(self):
        x = {c: aleppo.osis(self.col, c) for c in ('consoantes', 'vogais', 'completo')}
        self.assertFalse(any(a in x['consoantes'] for a in aleppo.VOGAIS | aleppo.ACENTOS))
        self.assertTrue(any(a in x['vogais'] for a in aleppo.VOGAIS))
        self.assertFalse(any(a in x['vogais'] for a in aleppo.ACENTOS))
        self.assertTrue(any(a in x['completo'] for a in aleppo.ACENTOS))

    def test_controle_usa_ketiv(self):
        t = ''.join(s['c'] for s in aleppo.controle('Deut.2.33', 'Deut.2.33')[0][1])
        self.assertIn('ואתבנוואת', t)

    def test_controle_inteiro_e_legivel(self):
        self.assertEqual(len(aleppo.controle('Deut.1.1', 'Deut.34.12')), 959)

    # ---------- qere ----------
    def usa(self, nome, inicio=None, fim=None):
        """Passa a trabalhar com outra coluna; com intervalo, cria uma coluna fictícia a partir do controle."""
        if inicio is None:
            self.col = next(c for c in aleppo.colunas() if c['coluna'] == nome)
        else:
            self.col = dict(self.col, coluna=nome, inicio=inicio, fim=fim, parcial_inicio='', parcial_fim='')
            t = ''
            for _, S in aleppo.controle(inicio, fim):
                for s in S:
                    t += (' ' if s['novo'] and not t.endswith('\u05be') else '') + aleppo.grupo(s)
            for l in 'AB':
                aleppo.gravar(aleppo.P('leituras', nome, l + '.txt'), '1 ' + t.strip() + '\n')

    def nota(self, a, b=None):
        for l, x in (('A', a), ('B', a if b is None else b)):
            aleppo.gravar(aleppo.P('leituras', self.col['coluna'], l + '-margem.txt'), x + '\n')

    def itens(self):
        return [(d['tipo'], d['A'], d['B'], d['controle']) for d in aleppo.divergencias_qere(self.col)[1]]

    def test_qere_do_exemplo(self):
        self.usa('exemplo-deut33-9')
        self.assertEqual(aleppo.divergencias(self.col), [])      # as vogais do ketiv não geram suspeita falsa
        self.assertEqual(self.itens(), [('leitura', 'בניו', 'sem nota', 'בניו')])
        for quem in ('ana', 'bia'):
            p = aleppo.P('decisoes', self.col['coluna'], quem + '.csv')
            aleppo.gravar(p, 'id,decisao,nota\n' + aleppo.divergencias_qere(self.col)[1][0]['id'] + ',בניו,\n')
        self.assertEqual(aleppo.resolver(self.col)[2], 'revisto')
        nfd = lambda x: unicodedata.normalize('NFD', x)
        self.assertIn(nfd('<seg type="x-ketiv">בָּנָ֖ו</seg><note type="variant"><catchWord>בנו</catchWord><rdg type="x-qere">בניו</rdg></note>'),
                      nfd(aleppo.osis(self.col, 'completo')))

    def test_qere_esperado_nunca_e_preenchido(self):
        self.usa('exemplo-deut33-9')
        self.nota('nenhuma')
        self.assertEqual(self.itens(), [('qere esperado', 'sem nota', 'sem nota', 'בניו')])
        self.assertNotIn('בניו', aleppo.osis(self.col, 'completo'))

    def test_qere_so_de_alepo(self):
        self.nota('11 קמיו = קמו')
        self.assertEqual(self.itens(), [('variante?', 'קמו', 'קמו', 'sem nota')])

    def test_letra_apontada_por_uma_pessoa(self):
        """Uma letra em que todos concordam vira ponto quando alguém a aponta; palavra que não existe na linha é erro."""
        self.usa('t5', 'Jer.1.5', 'Jer.1.5')
        S = aleppo.preparar(self.col)[0]
        antes = aleppo.divergencias(self.col)
        tomadas = {i for d in antes for i in range(*d['_i'])}
        i, a, b = next((i, a, b) for a, b in aleppo.palavras(S) for i in range(a, b) if i not in tomadas
                       and sum(''.join(s['c'] for s in S[x:y]) == ''.join(s['c'] for s in S[a:b]) for x, y in aleppo.palavras(S)) == 1)
        reg = lambda p: aleppo.gravar(aleppo.P('apontados.csv'), f'coluna,linha,palavra,letra,motivo\nt5,{S[a]["linha"]},{p},{i - a + 1},teste\n')
        reg(''.join(s['c'] for s in S[a:b]))
        depois = aleppo.divergencias(self.col)
        self.assertEqual([d['_i'] for d in depois if d['tipo'] == 'apontado'], [(i, i + 1)])
        self.assertEqual([d['id'] for d in depois if d['tipo'] != 'apontado'], [d['id'] for d in antes])
        reg('אאאא')
        with self.assertRaises(SystemExit):
            aleppo.divergencias(self.col)

    def test_funcao_do_traco_vertical_vem_do_controle(self):
        """Merkha lida como gaʿya: não é divergência, e a saída traz a merkha."""
        self.usa('t5', 'Jer.1.5', 'Jer.1.5')
        for l in 'AB':
            p = aleppo.P('leituras', 't5', l + '.txt')
            with open(p, encoding='utf-8') as f:
                t = unicodedata.normalize('NFD', f.read())
            self.assertIn('\u05a5', t)
            aleppo.gravar(p, t.replace('\u05a5', '\u05bd'))
        self.assertEqual([d for d in aleppo.divergencias(self.col) if d['tipo'] != 'conferir'], [])
        self.assertIn('\u05a5', unicodedata.normalize('NFD', aleppo.osis(self.col, 'completo')))

    def test_letra_a_mais(self):
        aleppo.livro_controle('Jer')
        self.usa('t3', 'Jer.1.5', 'Jer.1.5')
        self.nota('1 אצורך = יתיר ו')
        self.assertEqual(self.itens(), [])
        self.assertIn('<catchWord>אצורך</catchWord><rdg type="x-qere">אצרך</rdg>', aleppo.osis(self.col, 'completo'))

    def test_margem_nao_lida_limita_o_nivel(self):
        os.remove(aleppo.P('leituras', N, 'B-margem.txt'))
        self.decide('ana')
        self.decide('bia')
        self.assertEqual(aleppo.resolver(self.col)[2], 'rascunho')

    def test_lido_sem_estar_escrito_e_o_contrario(self):
        aleppo.livro_controle('2Sam')
        self.usa('t1', '2Sam.8.3', '2Sam.8.3')
        self.nota('1 +בנהר = פרת')
        self.assertEqual(self.itens(), [])
        self.assertIn('<note type="variant"><rdg type="x-qere">פרת</rdg></note>', aleppo.osis(self.col, 'completo'))
        aleppo.livro_controle('2Kgs')
        self.usa('t2', '2Kgs.5.18', '2Kgs.5.18')
        self.nota('1 נא = não se lê')
        self.assertEqual(self.itens(), [])
        self.assertIn('<catchWord>נא</catchWord><rdg type="x-qere"/>', aleppo.osis(self.col, 'completo'))

    def test_nota_malfeita_e_recusada(self):
        for ruim in ('11 xyz = קמו', '11 שלום = קמו', '11 קמיו', '14 עליו = עלו', '11 קמיו = abc'):
            self.nota(ruim)
            with self.assertRaises(SystemExit, msg=ruim):
                aleppo.divergencias_qere(self.col)
        self.nota('14 עליו#2 = עלו')
        self.assertEqual(len(self.itens()), 1)

    def test_nota_sobrevive_a_decisao_sobre_a_palavra(self):
        self.usa('exemplo-deut33-9')
        self.nota('5 בנו = בניו')
        self.troca('B', 'בָּנָ֖ו', 'כָּנָ֖ו')
        self.nota('5 בנו = בניו', '5 כנו = בניו')
        self.assertEqual(self.itens(), [])
        d = aleppo.divergencias(self.col)
        self.assertEqual(len(d), 1)
        aleppo.gravar(aleppo.P('decisoes', self.col['coluna'], 'ana.csv'), f'id,decisao,nota\n{d[0]["id"]},∅,\n')
        self.assertIn('<rdg type="x-qere">בניו</rdg>', aleppo.osis(self.col, 'completo'))

    def test_escrita_continua(self):
        """Leitor automático: sem espaços, maqqef e sof pasuq, e com letras de enchimento no fim da linha."""
        self.usa('t4', 'Jer.1.6', 'Jer.1.7')
        p = aleppo.P('leituras', 't4', 'A.txt')
        with open(p, encoding='utf-8') as f:
            t = f.read()[2:].strip()
        corte = t.index(' ', len(t) // 2)
        aleppo.gravar(p, '1 ' + t[:corte] + '\n2 ' + t[corte + 1:] + '\n')
        nu = lambda x: re.sub('[ \u05be\u05c0\u05c3]', '', x)
        enche = aleppo.letras(t[corte:])[:3]
        aleppo.gravar(aleppo.P('leituras', 't4', 'B.txt'), '1 ' + nu(t[:corte]) + enche + '\n2 ' + nu(t[corte:]) + '\n')
        aleppo.gravar(aleppo.P('leituras', 't4', 'B.json'), '{"escrita_continua": true}')
        d = [x for x in aleppo.divergencias(self.col) if x['tipo'] != 'conferir']
        self.assertEqual([(x['A'], x['B'], x['linha']) for x in d], [('', enche, '1')])

    def test_limite(self):
        self.assertLess(aleppo.limite(1, 30000), .0002)
        self.assertLess(aleppo.limite(5, 10000), .0011)
        self.assertLess(aleppo.limite(10, 10000), .0018)


if __name__ == '__main__':
    unittest.main()
