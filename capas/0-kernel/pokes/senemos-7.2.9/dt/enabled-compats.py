#!/usr/bin/env python3
# Lista los compatibles de los nodos HABILITADOS (status okay/ausente, con todos los padres habilitados)
import sys, libfdt
f = libfdt.Fdt(bytearray(open(sys.argv[1],'rb').read()))
def gp(n, p):
    try: return bytes(f.getprop(n, p))
    except libfdt.FdtException: return None
out = {}
def walk(n, path, enabled):
    st = gp(n, 'status')
    en = enabled and (st is None or st.rstrip(b'\0') in (b'okay', b'ok'))
    c = gp(n, 'compatible')
    if en and c:
        for s in c.rstrip(b'\0').split(b'\0'):
            out.setdefault(s.decode(), []).append(path)
    try: ch = f.first_subnode(n)
    except libfdt.FdtException: ch = -1
    while ch >= 0:
        walk(ch, path.rstrip('/') + '/' + f.get_name(ch), en)
        try: ch = f.next_subnode(ch)
        except libfdt.FdtException: ch = -1
walk(0, '/', True)
for k in sorted(out): print('%s\t%s' % (k, out[k][0]))
