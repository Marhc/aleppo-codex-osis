"""Experimento: maneiras de ajustar os pedaços de linha dos Salmos. Uso: experimento.py MODELOS"""
import collections, glob, json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(AQUI), AQUI]
import aleppo as A, codice as X, calibrar_poeticos as Q, pagina, testar as T, treinar as R
import cv2, pypdfium2
from PIL import Image
from kraken.configs import RecognitionInferenceConfig
from kraken.tasks import RecognitionTaskModel
os.makedirs('trabalho', exist_ok=True)
def baixa(f):
    m = json.load(open(os.path.join(AQUI, f))); return T.baixar(m['url'], os.path.join('trabalho', m['arquivo']), 'sha256', m['sha256'])
novos = {os.path.basename(a)[7:-12]: a for a in glob.glob(sys.argv[1] + '/**/*.safetensors', recursive=True)}
pdf, ped, fotos = pypdfium2.PdfDocument(X.PDF), [], {}
for n in range(485, 489):
    fotos[n] = f'trabalho/{n}.jpg'; X.foto(pdf, n, 2 * X.LARGURA).save(fotos[n], quality=95)
    ped += [dict({k: v.item() if hasattr(v, 'item') else v for k, v in q.items()}, pagina=n) for q in pagina.segmentar(cv2.imread(fotos[n]), True, nome=n, duas=True)]
C = A.controle('Ps.1.1', 'Ps.14.7', None, 'mam'); K = [s for _, x in C for s in x]; V = [a for a, x in C for _ in x]
ims = {n: Image.open(a).convert('RGB') for n, a in fotos.items()}
def mede(nome, qs):
    for m in ('s1-a', 's1-b'):
        ler, t = R.leitor(novos[m]), []
        for n in fotos: t += ler(fotos[n], [q for q in qs if q['pagina'] == n], R.CIMA, R.BAIXO)
        qq = [q for n in fotos for q in qs if q['pagina'] == n]
        S = Q.ler_letras({'pedacos': qq, 'leituras': {m: t}}, m); E = Q.encaixar(S, K)
        f = collections.Counter(v for v, e in zip(V, E) if e is None)
        tro = sum(e is not None and S[e][0]['c'].translate(Q.RETA) != k['c'].translate(Q.RETA) for e, k in zip(E, K))
        sin = sum(e is not None and A.forma(S[e][0]['s'] - Q.F) != A.forma(k['s'] - Q.F) for e, k in zip(E, K))
        print(f'## {nome} {m}: pedaços {len(qq)} faltam {sum(f.values())} trocadas {tro} sinais {sin} a mais {len(S) - sum(e is not None for e in E)}', sorted((v[3:], k) for v, k in f.items() if k > 2), flush=True)
def varia(net, qs_por, tent):
    """tent(q) -> [(custo, q')]; devolve por pedaço as notas."""
    out = {}
    for n, qs in qs_por.items():
        ts = [(i, c, z) for i, q in enumerate(qs) for c, z in tent(q)]
        nota = [[] for _ in qs]
        for (i, c, z), r in zip(ts, net.predict(ims[n], R.segmentacao(fotos[n], [t[2] for t in ts], R.CIMA, R.BAIXO), RecognitionInferenceConfig())):
            nota[i].append((sum(p for x, p in zip(r.prediction, r.confidences) if 'א' <= x <= 'ת') - c, z))
        out[n] = nota
    return out
def muda(q, d, g, e=0, f=0):
    alt = q['base'] - q['topo']; y = round(d * alt - g * (q['x1'] - q['x0']) / 2)
    z = dict(q, topo=q['topo'] + y, base=q['base'] + y, g=round(float(q['g']) + g, 4), desvio=1)
    if e or f:                                              # as pontas: x0 anda e a altura vai junto
        z['topo'] = round(z['topo'] - e * z['g']); z['base'] = round(z['base'] - e * z['g']); z['x0'] = max(0, z['x0'] - e); z['x1'] += f
    return z
def escolhe(notas):
    out = []
    for n, nota in notas.items():
        fica = []
        for ns in sorted((sorted(ns, key=lambda x: -x[0]) for ns in nota), key=lambda ns: -ns[0][0]):
            for v, q in ns:
                if v >= 1.5 and not any(X.mesmo(q, z) for z in fica): fica.append(q); break
        out += X.em_ordem(fica)
    return out
por = lambda qs: {n: [q for q in qs if q['pagina'] == n] for n in fotos}
grossa = lambda q: [(1.5 if d or g else 0, muda(q, d, g)) for d in (0, -.35, .35, -.7, .7, -1, 1) for g in (0, -.015, .015)]
fina = lambda q: [(.3 if d or g else 0, muda(q, d, g)) for d in (0, -.12, .12, -.24, .24) for g in (0, -.0075, .0075, -.015, .015)]
pontas = lambda q: [(.5 * bool(e) + .5 * bool(f), muda(q, 0, 0, e, f)) for e in (0, 20, 40) for f in (0, 20, 40)]
for nome, arq in (('prosa', baixa('modelo-codice-1.json')), ('poetico', baixa('modelo-jp-a.json'))):
    net = RecognitionTaskModel.load_model(arq)
    q0 = escolhe(varia(net, por(ped), grossa)); mede(nome + ' grossa', q0)
    q1 = escolhe(varia(net, por(q0), fina)); mede(nome + ' fina', q1)
    q2 = escolhe(varia(net, por(q1), pontas)); mede(nome + ' pontas', q2)
