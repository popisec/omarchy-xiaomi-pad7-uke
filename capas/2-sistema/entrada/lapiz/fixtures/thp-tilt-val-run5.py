from cv import *
AA=D(['c4','c8'])
t=AA['m'][:,0]; print('dt mediana ms',np.median(np.diff(t))*1000, 'gaps>50ms',(np.diff(t)>0.05).sum())
spTX=['dr','r1','dr*la']; spTY=['dp','dp^2','la','dp*la']
P={}
for tgt,sp in (('TX',spTX),('TY',spTY)):
    _,P[tgt]=cvgroups(AA,sp,tgt,0,AA['blk'])
E={k:np.abs(P[k]-AA[k]) for k in P}
cand=['sp2','fw2','fw1','la','dp','dr','r1','rs2','gmax2','lr','sp1','pxb']
for k in ('TX','TY'):
    print(k,'corr |err| con:',' '.join('%s %.2f'%(c,np.corrcoef(np.abs(AA[c]-np.median(AA[c])),E[k])[0,1]) for c in cand))
# la distribution & saturation
print('la quantiles',np.quantile(AA['la'],[0,.05,.5,.95,1]).round(2),'a2 max',AA['a2'].max())
# error by TRUE tilt bin
for k in ('TX','TY'):
    y=AA[k]; 
    for lo,hi in ((-70,-45),(-45,-25),(-25,-10),(-10,10),(10,25),(25,45),(45,70)):
        m=(y>=lo)&(y<hi); 
        if m.sum()>10: print(k,'bin',lo,hi,'n',m.sum(),'MAE %.1f bias %.1f'%(E[k][m].mean(),(P[k]-y)[m].mean()))
np.savez('lobo.npz',TXp=P['TX'],TYp=P['TY'])
