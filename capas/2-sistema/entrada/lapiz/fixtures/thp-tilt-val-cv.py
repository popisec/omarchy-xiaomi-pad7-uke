import numpy as np, pickle
R=pickle.load(open('feat.pkl','rb'))
def cat(*ss):
    return {k:np.concatenate([R[s][k] for s in ss]) for k in R['c4']}
def blocks(s):
    t=R[s]['m'][:,0]
    if s=='c4':
        b=np.concatenate([[0],np.cumsum(np.diff(t)>0.25)])
    else:
        b=np.floor((t-t[0])/1.5).astype(int)
    return b
def D(ss):
    A=cat(*ss); b=[];off=0
    for s in ss:
        bb=blocks(s); b.append(bb+off); off+=bb.max()+1
    A['blk']=np.concatenate(b); A['sess']=np.concatenate([[i]*len(R[s]['m']) for i,s in enumerate(ss)])
    A['X']=A['m'][:,1]; A['Y']=A['m'][:,2]; A['P']=A['m'][:,3]; A['TX']=A['m'][:,4]; A['TY']=A['m'][:,5]
    A['la']=np.log1p(np.maximum(A['a2'],0)); A['dp']=A['p2']-A['p1']
    A['la1']=np.log1p(np.maximum(A['a1'],0))
    A['lr']=np.log((A['gmax2']+1)/(A['gmax1']+1)); A['lrs']=np.log(A['rs2']/A['rs1'])
    return A
def design(A,spec):
    cols=[]
    for s in spec:
        if '*' in s: a,b=s.split('*'); cols.append(A[a]*A[b])
        elif s.endswith('^2'): cols.append(A[s[:-2]]**2)
        else: cols.append(A[s])
    return np.c_[tuple(cols)]
def fit(X,y,lam):
    mu=X.mean(0); sd=X.std(0)+1e-9; Z=(X-mu)/sd; ym=y.mean()
    w=np.linalg.solve(Z.T@Z+lam*len(Z)*np.eye(Z.shape[1]),Z.T@(y-ym))
    return lambda Xn:((Xn-mu)/sd)@w+ym
def metr(y,p,base):
    return dict(r=np.corrcoef(y,p)[0,1] if p.std()>0 else np.nan, mae=np.abs(y-p).mean(), base=np.abs(y-base).mean())
def clipf(p): return np.clip(p,-60,60)
def cross(Atr,Ate,spec,tgt,lam):
    f=fit(design(Atr,spec),Atr[tgt],lam); p=clipf(f(design(Ate,spec)))
    return metr(Ate[tgt],p,Atr[tgt].mean())
def cvgroups(A,spec,tgt,lam,g):
    P=np.zeros(len(A[tgt]))
    for u in np.unique(g):
        te=g==u; tr=~te
        if tr.sum()<30: P[te]=A[tgt][tr].mean(); continue
        f=fit(design(A,spec)[tr],A[tgt][tr],lam); P[te]=clipf(f(design(A,spec)[te]))
    y=A[tgt]
    # baseline LOGO media
    B=np.array([A[tgt][g!=gg].mean() for gg in g])
    return metr(y,P,B),P
def zones(A,n=3):
    qx=np.quantile(A['X'],np.linspace(0,1,n+1)[1:-1]); qy=np.quantile(A['Y'],np.linspace(0,1,n+1)[1:-1])
    return np.digitize(A['X'],qx)*n+np.digitize(A['Y'],qy)
