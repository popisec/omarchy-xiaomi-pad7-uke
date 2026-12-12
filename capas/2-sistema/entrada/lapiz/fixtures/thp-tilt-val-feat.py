import numpy as np, sys
sys.path.insert(0,'/home/usuario/proyectos/otro-proyecto/omarchy-uke/capas/2-sistema/entrada/lapiz')
import thp_tilt as T
d=np.load('ds.npz')
def pk(seg):
    k=int(seg.argmax()); m=seg[k]
    if 0<k<len(seg)-1:
        y0,y1,y2=seg[k-1],seg[k],seg[k+1]; dd=y0-2*y1+y2
        if dd: return k+0.5*(y0-y2)/dd,m
    return float(k),m
def ext(F):
    w=np.frombuffer(F,dtype='<i2').astype(float)
    out={}
    for gi,off in ((1,T.GRID1),(2,T.GRID2)):
        g=np.clip(w[off//2:off//2+480].reshape(40,12),0,None)
        rs=g.sum(1); cs=g.sum(0); tot=max(rs.sum(),1)
        out['rs%d'%gi]=tot; out['gmax%d'%gi]=g.max()
        out['cc%d'%gi]=(cs*np.arange(12)).sum()/max(cs.sum(),1)
        rc=(rs*np.arange(40)).sum()/tot; out['rc%d'%gi]=rc
        out['rw%d'%gi]=np.sqrt(((np.arange(40)-rc)**2*rs).sum()/tot)
    f=T.features(bytes(F)); out['r1'],out['p1'],out['dr'],out['a2'],out['p2']=f
    g1=[pk(w[(T.PL1+T.PSTEP*i)//2:(T.PL1+T.PSTEP*i)//2+60]) for i in range(8)]
    g2=[pk(w[(T.PL2+T.PSTEP*i)//2:(T.PL2+T.PSTEP*i)//2+60]) for i in range(8)]
    out['a1']=np.mean([m for _,m in g1]); 
    out['sp1']=np.std([p for p,_ in g1]); out['sp2']=np.std([p for p,_ in g2])   # dispersion entre planos (forma)
    out['pxa']=np.mean([p for p,_ in g1[:4]])-np.mean([p for p,_ in g1[4:]])      # pendiente entre planos
    out['pxb']=np.mean([p for p,_ in g2[:4]])-np.mean([p for p,_ in g2[4:]])
    # anchura del pico del plano 2 (FWHM aprox, pico medio)
    wd=[]
    for i in range(8):
        seg=w[(T.PL2+T.PSTEP*i)//2:(T.PL2+T.PSTEP*i)//2+60]; seg=np.clip(seg,0,None); m=seg.max()
        wd.append((seg>m/2).sum() if m>0 else 0)
    out['fw2']=np.mean(wd)
    wd=[]
    for i in range(8):
        seg=np.clip(w[(T.PL1+T.PSTEP*i)//2:(T.PL1+T.PSTEP*i)//2+60],0,None); m=seg.max()
        wd.append((seg>m/2).sum() if m>0 else 0)
    out['fw1']=np.mean(wd)
    return out
res={}
for s in ('c4','c8'):
    L=[ext(bytes(F)) for F in d[s+'_F']]
    res[s]={k:np.array([l[k] for l in L]) for k in L[0]}
    res[s]['m']=d[s+'_m']
import pickle; pickle.dump(res,open('feat.pkl','wb'))
for s in res: print(s,{k:(round(float(np.mean(v)),2)) for k,v in res[s].items() if k!='m'})
