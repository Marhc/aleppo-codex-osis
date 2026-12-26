import sys,os,json;sys.path[:0]=['.','leitor','leitores']
import aleppo as A,cv2,numpy as np,codice,ler,pagina as P,testar as T,treinar as R,registrar as G
def cl(im,c): 
    l=cv2.cvtColor(im,cv2.COLOR_BGR2LAB);l[...,0]=cv2.createCLAHE(c,(8,8)).apply(l[...,0]);return cv2.cvtColor(l,cv2.COLOR_LAB2BGR)
def fundo(im):
    g=im.astype(np.float32);b=cv2.GaussianBlur(cv2.dilate(im,np.ones((41,41),np.uint8)),(0,0),25).astype(np.float32);return np.clip(g/np.maximum(b,1)*235,0,255).astype(np.uint8)
def preto(im,k=1.6):
    f=fundo(im).astype(np.float32);return np.clip(235-(235-f)*k,0,255).astype(np.uint8)
def fecha(im): return cv2.morphologyEx(im,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
V={'orig':lambda x:x,'clahe2':lambda x:cl(x,2.),'fundo':fundo,'preto':preto,'fecha':fecha,'preto+fecha':lambda x:fecha(preto(x)),'borra':lambda x:cv2.GaussianBlur(x,(0,0),1.5)}
cols=sys.argv[1:];os.makedirs('trabalho',exist_ok=True)
C={c['coluna']:c for c in A.colunas()}
rs={}
for m in ('modelo-codice-1','modelo-codice-2','modelo'):
    d=json.load(open(f'leitor/{m}.json'));rs[m]=R.leitor(T.baixar(d['url'],f"trabalho/{d['versao']}-{d['arquivo']}",'sha256',d['sha256']))
tot={}
for n in cols:
    c=C[n];pg=n.split('-')[0][1:]
    f=codice.pagina_do_pdf(codice.conferido(),int(pg),3840,f'trabalho/f{pg}.jpg');im=cv2.imread(f)
    ls=ler.escolher(P.segmentar(im,True,True,n),c);A_=G.leitor_de(n)
    K=''.join(s['c'] for _,t in A.controle(c['inicio'],c['fim'],None,'leningrado') for s in t)
    for v,g in V.items():
        q='trabalho/v.png';cv2.imwrite(q,g(im))
        for m in rs:
            t=''.join(x for l in rs[m](q,ls,R.CIMA,R.BAIXO) for x in l if 'א'<=x<='ת')
            e=[i2-i1 for op,i1,i2,_,_ in A.alinhar(t,K) if op=='equal']
            err=len(t)-sum(e)+max(0,len(e)-1);tot.setdefault((v,m),[]).append(err)
    print(n,A_,{f'{v}/{m[-8:]}':x[-1] for (v,m),x in tot.items()},flush=True)
for k,x in sorted(tot.items(),key=lambda z:sum(z[1])): print(k,sum(x),x)
