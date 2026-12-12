# Validacion v3 (21-oct-2026). Orden: THP_TILT_WORK=<dir> python3 thp-tilt-val-build.py (necesita f4.bin/f8.bin de thp-parse.py), -feat.py, luego run2/run3/run5/run6/run7. Los 'cv' usan bloques (trazos cap4, tramos 1,5 s cap8).
import os; S=os.environ.get('THP_TILT_WORK', '.')
import numpy as np, struct, re, sys, importlib.util
sys.path.insert(0,'/home/usuario/proyectos/otro-proyecto/omarchy-uke/capas/2-sistema/entrada/lapiz')
import thp_tilt as T
base='/home/usuario/proyectos/otro-proyecto/omarchy-uke/android/lapiz-20261019/'
def load(fr, ev):
    b=open(fr,'rb').read(); N=len(b)//8200
    ts=[];F=[]
    for i in range(N):
        f=b[i*8200+8:(i+1)*8200]
        if struct.unpack_from('<I',f,8)[0]==0x509: ts.append(struct.unpack_from('<d',b,i*8200)[0]); F.append(bytes(f[:0x1440]))
    ts=np.array(ts)
    E=[];st={};touch=0
    for l in open(ev):
        m=re.match(r'\[\s*([\d.]+)\]\s+(\w+)\s+(\w+)\s+(\w+)',l)
        if not m: continue
        t=float(m.group(1)); typ,code,val=m.group(2),m.group(3),m.group(4)
        if typ=='EV_SYN':
            if st.get('ABS_X',0)>0 and st.get('ABS_Y',0)>0 and st.get('ABS_PRESSURE',0)>0 and 'ABS_TILT_X' in st: d=dict(st); d['t']=t; E.append(d)
        elif typ=='EV_ABS':
            v=int(val,16); v=v-(1<<32) if v>=1<<31 else v; st[code]=v
    rows=[]
    for e in E:
        i=int(np.searchsorted(ts,e['t']+0.008-0.003))
        if i<len(ts) and abs(ts[i]-(e['t']+0.008))<=0.003:
            rows.append((i,e))
    return ts,F,rows
out={}
for name,fr,ev in (('c4',S+'/f4.bin',base+'cap4/getevent-event12.txt'),('c8',S+'/f8.bin',base+'cap8/getevent-t1-event12.txt')):
    ts,F,rows=load(fr,ev)
    keep=[(i,e) for i,e in rows if struct.unpack_from('<H',F[i],0x44)[0]==16]
    print(name,len(ts),len(rows),len(keep))
    out[name+'_F']=np.frombuffer(b''.join(F[i] for i,_ in keep),dtype=np.uint8).reshape(len(keep),0x1440)
    out[name+'_m']=np.array([[e['t'],e['ABS_X'],e['ABS_Y'],e['ABS_PRESSURE'],e['ABS_TILT_X'],e['ABS_TILT_Y']] for _,e in keep],float)
np.savez_compressed('ds.npz',**out)
