import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thp-tilt-val-cv.py')).read())
A4=D(['c4']);A8=D(['c8']);AA=D(['c4','c8'])
for A in (A4,A8,AA):
    A['Xp']=A['p1']; A['dpos']=A['r1']
z4=zones(A4,3)
# zone label over pooled: c4 zones 0..8, c8 -> 100 (always train)
zz=np.where(AA['sess']==0,np.r_[z4,np.zeros(len(A8['X']),int)],100)
zz[AA['sess']==0]=z4
def pooled(spec,tgt,lam,g,evalmask):
    P=np.full(len(AA[tgt]),np.nan)
    for u in np.unique(g[evalmask]):
        te=(g==u)&evalmask
        if te.sum()<20: continue
        tr=~te
        if (g==u).sum()>0: tr=~(g==u)
        P[te]=clipf(fit(design(AA,spec)[tr],AA[tgt][tr],lam)(design(AA,spec)[te]))
    ok=~np.isnan(P); return metr(AA[tgt][ok],P[ok],AA[tgt].mean())
S={'TX':{'v2':['dr','r1','dr*la'],'+p1':['dr','r1','p1','dr*la'],'+p1,r1la':['dr','r1','p1','dr*la','r1*la'],'dr,r1,p1':['dr','r1','p1'],'+X,Y':['dr','r1','dr*la','X','Y'],'+p1,dr*r1':['dr','r1','p1','dr*la','dr*r1','dr*p1'],'dr,p1,dr*la':['dr','p1','dr*la']},
   'TY':{'v2':['dp','dp^2','la','dp*la'],'+r1p1':['dp','dp^2','la','dp*la','r1','p1'],'+p1':['dp','dp^2','la','dp*la','p1'],'+r1':['dp','dp^2','la','dp*la','r1']}}
c4m=AA['sess']==0
blk=AA['blk']
for tgt in S:
    for n,sp in S[tgt].items():
        for lam in (0,0.003,0.03):
            a=pooled(sp,tgt,lam,zz,c4m)       # hold out c4 zone (c8 train)
            b=pooled(sp,tgt,lam,blk,np.ones(len(blk),bool))  # LOBO pooled
            c=cross(A8,A4,sp,tgt,lam)
            print(tgt,'%-11s lam %.3f | LOZO(c4,+c8 train) r%.2f MAE%.1f | LOBO r%.2f MAE%.1f | c8->c4 r%.2f MAE%.1f'%(n,lam,a['r'],a['mae'],b['r'],b['mae'],c['r'],c['mae']))
