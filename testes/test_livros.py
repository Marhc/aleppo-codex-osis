import os, sys, unittest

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


if __name__ == '__main__':
    unittest.main()
