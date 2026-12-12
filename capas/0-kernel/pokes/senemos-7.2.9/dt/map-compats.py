#!/usr/bin/env python3
# compatible -> fichero .c (tabla of_device_id) -> simbolo Kconfig (Makefile) -> valor en .config
import os, re, subprocess, sys
K, CFG, COMPATS = sys.argv[1:4]
cfg = {}
for l in open(CFG):
    m = re.match(r'(CONFIG_\w+)=(.*)', l)
    if m: cfg[m.group(1)] = m.group(2)
    m = re.match(r'# (CONFIG_\w+) is not set', l)
    if m: cfg[m.group(1)] = 'n'
compats = [l.split('\t')[0].strip() for l in open(COMPATS) if l.strip()]
pat = '/tmp/claude-1000/compat-pat.txt'
open(pat, 'w').write('\n'.join('"%s"' % c for c in compats) + '\n')
r = subprocess.run(['grep', '-rFo', '-f', pat, '--include=*.c', 'drivers', 'sound', 'arch/arm64', 'net', 'lib', 'kernel', 'fs'],
                   cwd=K, capture_output=True, text=True)
hits = {}
for line in r.stdout.splitlines():
    fn, s = line.split(':', 1)
    hits.setdefault(s.strip('"'), set()).add(fn)
def sym_for(fn):
    d, b = os.path.split(fn); obj = b[:-2] + '.o'
    mk = os.path.join(K, d, 'Makefile')
    if not os.path.exists(mk): mk = os.path.join(K, d, 'Kbuild')
    try: txt = open(mk).read().replace('\\\n', ' ')
    except OSError: return '?'
    for l in txt.splitlines():
        if re.search(r'(^|[\s=])' + re.escape(obj) + r'(\s|$)', l):
            m = re.match(r'\s*obj-\$\((CONFIG_\w+)\)', l)
            if m: return m.group(1)
            m = re.match(r'\s*obj-y', l)
            if m: return 'obj-y'
            m = re.match(r'\s*([\w-]+?)-(?:y|objs|\$\((CONFIG_\w+)\))\s*[:+]?=', l)
            if m:
                comp = m.group(1) + '.o'
                for l2 in txt.splitlines():
                    if re.search(r'(^|[\s=])' + re.escape(comp) + r'(\s|$)', l2):
                        m2 = re.match(r'\s*obj-\$\((CONFIG_\w+)\)', l2)
                        if m2: return m2.group(1) + (('(+' + m.group(2) + ')') if m.group(2) else '')
                return '?comp:' + comp
    return '?'
for c in compats:
    fs = sorted(hits.get(c, []))
    if not fs:
        print('%s\t-\t(sin driver)' % c); continue
    for fn in fs:
        s = sym_for(fn)
        base = re.match(r'(CONFIG_\w+)', s)
        v = cfg.get(base.group(1), 'n') if base else ''
        print('%s\t%s\t%s\t%s' % (c, v, s, fn))
