import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thp-tilt-val-cv.py')).read())
AA=D(['c4','c8']); L=np.load('lobo.npz'); px,py=L['TXp'],L['TYp']
ex=np.abs(px-AA['TX']); ey=np.abs(py-AA['TY']); s=AA['sess']
print('|dr| q',np.quantile(np.abs(AA['dr']),[.5,.8,.9,.95,.99]).round(2),'la q',np.quantile(AA['la'],[.5,.8,.9,.95,.99]).round(2))
def conf(dr,la):
    cx=1/(1+np.exp((np.abs(dr)-1.8)/0.4))     # TX baja con |dr| grande
    cy=1/(1+np.exp((la-6.9)/0.25))            # TY baja con la alto (saturacion/extremo)
    return cx,cy
cx,cy=conf(AA['dr'],AA['la'])
for nm,c,e in (('TX',cx,ex),('TY',cy,ey)):
    for thr in (0,0.3,0.5,0.7):
        k=c>thr
        print(nm,'conf>%.1f cobertura %.0f%% (c4 %.0f%%, c8 %.0f%%) MAE %.2f (c4 %.2f c8 %.2f)'%(thr,100*k.mean(),100*k[s==0].mean(),100*k[s==1].mean(),e[k].mean(),e[k&(s==0)].mean(),e[k&(s==1)].mean()))
