import json, os, random, sys, unittest
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [AQUI, os.path.join(AQUI, 'leitor')]
import alinhar as L


class Alinhar(unittest.TestCase):
    def test_leituras_com_erros(self):
        """Linhas com 10% de erro, Massorá no meio e um trecho ausente: nenhuma pode ser associada ao texto errado."""
        R = random.Random(5)
        ab = 'אבגדהוזחטילמנסעפצקרשת'
        P = [('X.1.%d' % n, [R.choice(ab) for _ in range(R.randint(2, 6))], True) for n in range(3000)]
        lidas, certo, k = [], [], 0
        while k < len(P):
            j, n, alvo = k, 0, R.randint(12, 17)
            while j < len(P) and n < alvo:
                n += len(P[j][1])
                j += 1
            if len(lidas) % 28 == 0:
                lidas.append(''.join(R.choice(ab) for _ in range(17)))
                certo.append(None)
            if not 300 < len(lidas) < 302:
                s = ''.join(g for w in P[k:j] for g in w[1])
                lidas.append(''.join(R.choice(ab) if R.random() < .1 else c for c in s))
                certo.append((k, j))
            else:
                j = min(len(P), j + 300)
            k = j
        meio = len(lidas) // 2                              # uma página repetida no meio não pode interromper a sequência
        lidas[meio:meio], certo[meio:meio] = lidas[meio - 90:meio], certo[meio - 90:meio]
        q = L.alinhar(lidas, P)
        certas = sum(bool(a) and a[:2] == c for a, c in zip(q, certo))
        erradas = sum(bool(a) and a[:2] != c for a, c in zip(q, certo))
        self.assertGreater(certas, .6 * len(lidas))              # das 90 repetidas, só uma cópia pode valer
        self.assertLess(erradas, .02 * len(lidas))

    def test_ketiv_sem_sinais_fica_fora_do_treino(self):
        d = {'type': 'verse', 'osisID': 'Jer.1.5', 'contents': [
            {'type': 'text', 'text': 'בְּטֶ֨רֶם '}, {'type': 'kq', 'contents': [{'type': 'kq-k', 'text': 'אצורך'}, {'type': 'kq-q', 'text': 'אֶצׇּרְךָ֤'}]},
            {'type': 'text', 'text': ' בַבֶּ֙טֶן֙'}]}
        self.assertEqual([(''.join(g[0] for g in w[1]), w[2]) for w in L.palavras(d, ['Jer'])], [('בטרם', True), ('אצורך', False), ('בבטן', True)])


if __name__ == '__main__':
    unittest.main()
