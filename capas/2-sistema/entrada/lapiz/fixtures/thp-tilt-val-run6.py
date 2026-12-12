import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thp-tilt-val-cv.py')).read())
AA=D(['c4','c8']); L=np.load('lobo.npz'); px,py=L['TXp'],L['TYp']
ex=np.abs(px-AA['TX']); ey=np.abs(py-AA['TY']); t=AA['m'][:,0]; sess=AA['sess']
# 1) EMA sobre predicciones LOBO (por segmentos continuos, gap>50ms reinicia)
def ema(p,t,alpha):
    o=np.empty_like(p); o[0]=p[0]
    for i in range(1,len(p)):
        o[i]=p[i] if t[i]-t[i-1]>0.05 else o[i-1]+alpha*(p[i]-o[i-1])
    return o
print('EMA alpha -> MAE TX / TY (todo) | c4 TX/TY | c8 TX/TY | jitter medio |dp_i - p_i-1| TX/TY | retardo ~ (1-a)/a*4.2ms')
for a in (1.0,0.7,0.5,0.3,0.2,0.1,0.05):
    qx=ema(px,t,a); qy=ema(py,t,a)
    ax=np.abs(qx-AA['TX']); ay=np.abs(qy-AA['TY'])
    jx=np.abs(np.diff(qx)).mean(); jy=np.abs(np.diff(qy)).mean()
    print('a=%.2f %.2f %.2f | %.2f %.2f | %.2f %.2f | %.2f %.2f | %.0f ms'%(a,ax.mean(),ay.mean(),ax[sess==0].mean(),ay[sess==0].mean(),ax[sess==1].mean(),ay[sess==1].mean(),jx,jy,(1-a)/a*4.2))
# 2) confianza: variables
mag=lambda tx,ty:np.maximum(np.abs(tx),np.abs(ty))
cands={'la_alto':AA['la'],'|dr|':np.abs(AA['dr']),'|predmax|':mag(px,py),'sp2':AA['sp2']}
print('jitter local (|p_i-p_{i-1}| suavizado) vs error:')
jit=np.r_[0,np.abs(np.diff(px))]+np.r_[0,np.abs(np.diff(py))]
for nm,v in list(cands.items())+[('jitter',jit)]:
    for tg,e in (('TX',ex),('TY',ey)):
        q=np.quantile(v,[0,.5,.8,.95,1]); s=[e[(v>=q[i])&(v<=q[i+1])].mean() for i in range(4)]
        print(nm,tg,'MAE por cuartil-ish [0-50,50-80,80-95,95-100]%:',np.round(s,1))
