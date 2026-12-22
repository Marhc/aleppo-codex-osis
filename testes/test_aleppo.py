import csv, os, shutil, sys, tempfile, unittest
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import aleppo


def ler(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def gravar(p, t):
    with open(p, 'w', encoding='utf-8') as f:
        f.write(t)


class Base(unittest.TestCase):
    def setUp(self):
        aleppo.livro_controle('Deut')
        self.d = tempfile.mkdtemp()
        self.r = os.path.join(self.d, 'r')
        shutil.copytree(RAIZ, self.r, ignore=shutil.ignore_patterns('.git'))
        self.antes, aleppo.RAIZ = aleppo.RAIZ, self.r
        self.col = aleppo.colunas()[0]

    def tearDown(self):
        aleppo.RAIZ = self.antes
        shutil.rmtree(self.d)

    def troca(self, leitor, a, b):
        p = os.path.join(self.r, 'leituras', 'exemplo-deut33', leitor + '.txt')
        t = ler(p)
        self.assertIn(a, t)
        gravar(p, t.replace(a, b, 1))

    def decide(self, **por_tipo):
        with open(os.path.join(self.r, 'decisoes', 'exemplo-deut33.csv'), 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f); w.writerow(['id', 'decisao', 'revisor1', 'revisor2', 'nota'])
            for d in aleppo.divergencias(self.col):
                if d['tipo'] != 'lacuna':
                    w.writerow([d['id'], por_tipo.get(d['tipo'], d['A'] or '∅'), 'x', 'y', ''])


class Testes(Base):
    def test_acha_variante_de_leningrado(self):
        v = [d for d in aleppo.divergencias(self.col) if d['tipo'] == 'variante?']
        self.assertEqual([(d['A'], d['controle']) for d in v], [('', 'י')])

    def test_exemplo_e_reproduzivel(self):
        aleppo.verificar()

    def test_sem_decisao_nao_monta(self):
        os.remove(os.path.join(self.r, 'decisoes', 'exemplo-deut33.csv'))
        with self.assertRaises(SystemExit):
            aleppo.osis(self.col)

    def test_mesmo_revisor_e_recusado(self):
        p = os.path.join(self.r, 'decisoes', 'exemplo-deut33.csv')
        t = ler(p).replace('exemplo-2', 'exemplo-1')
        gravar(p, t)
        with self.assertRaises(SystemExit):
            aleppo.osis(self.col)

    def test_leitura_editada_e_denunciada(self):
        self.troca('A', 'שמש', 'שמס')
        with self.assertRaises(SystemExit):
            aleppo.verificar()

    def test_lacuna_nao_e_preenchida(self):
        for l in 'AB':
            self.troca(l, 'לבטח', 'ל[2]ח')
        self.decide()
        x = aleppo.osis(self.col)
        self.assertIn('ל<seg type="x-lacuna" subType="x-2">[..]</seg>ח', x)
        self.assertNotIn('לבטח', x)

    def test_duvida_pede_decisao_mesmo_igual_ao_controle(self):
        self.troca('A', 'גרש', 'גר?ש')
        self.assertIn('duvida', [d['tipo'] for d in aleppo.divergencias(self.col)])
        self.decide(duvida='ר?')
        self.assertIn('ג<seg type="x-duvidosa">ר</seg>ש', aleppo.osis(self.col))

    def test_letra_trocada_em_todos_os_pontos(self):
        """Uma troca em A, em qualquer posição, sempre vira divergência."""
        A, a, *_ = aleppo.preparar(self.col)
        base = {d['id'] for d in aleppo.divergencias(self.col)}
        original = aleppo.leitura
        for i in range(len(a)):
            def falsa(c, l, i=i):
                s = original(c, l)
                if l == 'A':
                    s[i] = dict(s[i], c='ט' if s[i]['c'] != 'ט' else 'ס')
                return s
            aleppo.leitura = falsa
            try:
                self.assertTrue({d['id'] for d in aleppo.divergencias(self.col)} - base, i)
            finally:
                aleppo.leitura = original

    def test_controle_usa_ketiv(self):
        t = dict(aleppo.controle('Deut.2.33', 'Deut.2.33'))['Deut.2.33']
        self.assertIn('ואתבנוואת', t)

    def test_limite(self):
        self.assertAlmostEqual(aleppo.limite(0, 60), 1 - .05 ** (1 / 60), 6)
        self.assertLess(aleppo.limite(1, 30000), .00016)


if __name__ == '__main__':
    unittest.main()
