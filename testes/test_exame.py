import os, sys, unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, 'leitores')]
import aleppo as A
import examinar as E

COL = {'coluna': 'x', 'arranjo': 'automatico'}


def ponto(a, b, c, tipo='leitura'):
    return {'id': 'i', 'tipo': tipo, 'camadas': 'vogais', 'A': a, 'B': b, 'controle': c}


class Exame(unittest.TestCase):
    def test_opcoes(self):
        self.assertEqual({o for o, _ in E.opcoes(ponto('בָ', 'בַ', 'בָ'))}, {'בָ', 'בַ'})
        self.assertEqual({t for _, t in E.opcoes(ponto('', 'ב', 'ב'))}, {'∅', 'ב'})
        self.assertEqual(len(E.opcoes(ponto('אֱ', 'אֱ', 'אֱ', 'conferir'))), 3)      # nunca uma pergunta de uma opção só

    def test_resposta(self):
        t = 'PONTO 1: Vejo um traço.\nRESPOSTA: 2\n\n**PONTO 2:** Nada: só mancha.\n**RESPOSTA: 0**\n\nPONTO 3: x\nRESPOSTA: 9\n'
        self.assertEqual(E.ler_respostas(t, [2, 3, 2, 2]), [(2, 'Vejo um traço.', None), (0, 'Nada: só mancha.', None), None, None])
        t = 'PONTO 1: Um traço.\nRESPOSTA: 2\nCERTEZA: 80\n\nPONTO 2: Nada.\n**RESPOSTA: 1**\n**CERTEZA: 100**\n'
        self.assertEqual(E.ler_respostas(t, [2, 2]), [(2, 'Um traço.', 80), (1, 'Nada.', 100)])
        self.assertEqual(E.ler_respostas('acho que é a 2', [2]), [None])

    def test_so_conta_quando_confirma_o_controle(self):
        d = ponto('בָ', 'בַ', 'בֶ')
        cl = lambda e: A.classificar(d, COL, ({'i': e}, 'm'))[0]
        self.assertIn('com nenhum leitor', cl('בֶ'))
        self.assertIsNone(cl('בָ'))
        self.assertIsNone(cl('?'))
        self.assertIsNone(A.classificar(d, COL, ({}, ''))[0])


class TrocaDeLetra(unittest.TestCase):
    def test_so_palavra_que_nao_existe(self):
        self.assertTrue('ונגאלה' in A.formas('leningrado'))
        self.assertFalse('וננאלה' in A.formas('leningrado'))
        d = dict(ponto('נְ', 'גְ', 'גְ'), camadas='consoantes', _troca='וננאלה')
        velho = A.selo
        A.selo = lambda n, q: {'treinado_com': 'leningrado' if q == 'B' else 'near-aleppo'}
        try:
            self.assertEqual(A.pelas_leituras(d, COL)[1], 'גְ')
            self.assertIsNone(A.pelas_leituras(dict(d, _troca='ונגאלה'), COL)[0])       # a palavra existe: pode ser de Alepo
            self.assertIsNone(A.pelas_leituras(dict(d, _troca=''), COL)[0])            # letra a mais ou a menos: plena ou defectiva
            self.assertIsNone(A.pelas_leituras(ponto('גֲ', 'גְ', 'גְ'), COL)[0])          # só sinais: hábito possível de Alepo
        finally:
            A.selo = velho


if __name__ == '__main__':
    unittest.main()
