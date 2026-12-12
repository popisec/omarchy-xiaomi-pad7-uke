import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thp-tilt-val-cv.py')).read())
A4=D(['c4']);A8=D(['c8']);AA=D(['c4','c8'])
z4=zones(A4,3)
print('zone sizes c4',np.bincount(z4,minlength=9))
print('c8 zone (c4 quantile edges):')
qx=np.quantile(A4['X'],[1/3,2/3]);qy=np.quantile(A4['Y'],[1/3,2/3]); print(qx,qy, np.bincount(np.digitize(A8['X'],qx)*3+np.digitize(A8['Y'],qy),minlength=9))
specs={'TX':{'v2':['dr','r1','dr*la'],'dr,dr*la':['dr','dr*la'],'dr':['dr'],'+X,Y':['dr','r1','dr*la','X','Y']},
       'TY':{'v2':['dp','dp^2','la','dp*la'],'dp,dp*la,la':['dp','la','dp*la'],'+X,Y':['dp','dp^2','la','dp*la','X','Y']}}
for tgt in specs:
    for n,sp in specs[tgt].items():
        # c8->c4 per zone
        f=fit(design(A8,sp),A8[tgt],0.0); p=clipf(f(design(A4,sp))); e=np.abs(p-A4[tgt])
        zs=' '.join('%4.1f'%e[z4==z].mean() if (z4==z).sum()>20 else '  - ' for z in range(9))
        # c4-only leave-zone-out
        m,_=cvgroups(A4,sp,tgt,0.01,z4)
        # pooled: c8 always in train, hold out c4 zones
        P=np.zeros(len(A4[tgt]))
        for z in range(9):
            te=z4==z
            if te.sum()<20: continue
            Xtr=np.r_[design(A4,sp)[~te],design(A8,sp)]; ytr=np.r_[A4[tgt][~te],A8[tgt]]
            P[te]=clipf(fit(Xtr,ytr,0.0)(design(A4,sp)[te]))
        ok=np.isin(z4,[z for z in range(9) if (z4==z).sum()>=20])
        pm=metr(A4[tgt][ok],P[ok],A8[tgt].mean())
        print(tgt,'%-12s'%n,'c8->c4 MAE por zona(X0Y0..X2Y2):',zs,'| c4 LOZO r%.2f MAE%.1f (base %.1f)'%(m['r'],m['mae'],m['base']),'| c8+c4 menos zona: r%.2f MAE %.1f'%(pm['r'],pm['mae']))
# position dependence: residual vs X,Y of c8->c4 model v2
for tgt,sp in (('TX',specs['TX']['v2']),('TY',specs['TY']['v2'])):
    f=fit(design(A8,sp),A8[tgt],0.0); p=clipf(f(design(A4,sp))); res=A4[tgt]-p
    print(tgt,'residual c8->c4: corr con X %.2f, con Y %.2f; media %.2f sd %.2f'%(np.corrcoef(res,A4['X'])[0,1],np.corrcoef(res,A4['Y'])[0,1],res.mean(),res.std()))
# features vs position within c4 (does la, dr depend on position at fixed tilt?) partial: regress feature on X,Y,TX,TY
for k in ('dr','dp','la','r1','p1'):
    M=np.c_[np.ones(len(A4['X'])),A4['X'],A4['Y'],A4['TX'],A4['TY']]
    for nm,cols in (('tilt',[3,4]),('tilt+pos',[1,2,3,4])):
        c=np.linalg.lstsq(M[:,[0]+cols],A4[k],rcond=None)[0]; r2=1-((A4[k]-M[:,[0]+cols]@c)**2).sum()/((A4[k]-A4[k].mean())**2).sum()
        print(' feat',k,nm,'R2 %.2f'%r2,end=';')
    print()
