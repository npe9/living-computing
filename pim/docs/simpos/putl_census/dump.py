# Read every held archive under docs/nonlocal (in memory, data only), and write
# each text member that mentions putl( into OUT/<archive>/<member> (decoded ISO-2022-JP crudely).
import io, os, sys, subprocess, tarfile, re
root, out = sys.argv[1], sys.argv[2]
def dec(b):
    if b"\x1b$" not in b and not any(c >= 128 for c in b[:200000]):
        return b.decode('ascii', 'replace')
    out = []
    state = b''
    for line in b.split(b'\n'):
        if b"\x1b" in line or (state and not line.startswith(b"\x1b")):
            l2 = (b"\x1b$B" if state == b'k' else b'') + line
            try:
                out.append(l2.decode('iso2022_jp_ext')); 
            except Exception:
                try: out.append(l2.decode('iso2022_jp_2'))
                except Exception: out.append(dec0(line))
            # track shift state at end of line
            last = max(line.rfind(b"\x1b$"), line.rfind(b"\x1b("))
            if last >= 0: state = b'k' if line[last+1:last+2] == b'$' else b''
            continue
        for enc in ('cp932', 'euc_jp'):
            try: out.append(line.decode(enc)); break
            except Exception: pass
        else: out.append(line.decode('cp932', 'replace'))
    return '\n'.join(out)
def dec0(b):
    # strip JIS escapes; replace 2-byte kanji pairs with a placeholder char
    s = []; i = 0; kanji = False
    while i < len(b):
        if b[i] == 0x1b and i + 2 < len(b):
            seq = b[i+1:i+3]
            if seq[:1] == b'$': kanji = True; i += 3; continue
            if seq[:1] == b'(': kanji = False; i += 3; continue
        if kanji and b[i] not in (10, 13):
            s.append('\u3013'); i += 2; continue
        c = b[i]; s.append(chr(c) if c < 128 else '?'); i += 1
    return ''.join(s)
def walk(tf, prefix, depth=0):
    for m in tf.getmembers():
        if not m.isreg(): continue
        data = tf.extractfile(m).read()
        name = m.name
        if (name.endswith('.tar') or name.endswith('.tar.Z') or name.endswith('.tgz') or name.endswith('.tar.gz')) and depth < 2:
            try:
                raw = data
                if not name.endswith('.tar'):
                    raw = subprocess.run(['gzip','-dc'], input=data, stdout=subprocess.PIPE).stdout
                walk(tarfile.open(fileobj=io.BytesIO(raw)), prefix + '/' + name, depth+1)
            except Exception as e:
                print('skip', prefix, name, e, file=sys.stderr)
            continue
        if b'\0' in data[:4096]: continue
        if b'putl' not in data: continue
        parts = [p for p in name.split('/') if p not in ('', '.', '..')]
        p = os.path.join(out, prefix.strip('/'), *parts)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w') as f: f.write(dec(data))
for dp, dn, fn in os.walk(root):
    for f in fn:
        if not (f.endswith('.tar.Z') or f.endswith('.tgz') or f.endswith('.tar.gz') or f.endswith('.tar')): continue
        a = os.path.join(dp, f)
        try:
            raw = subprocess.run(['gzip','-dc', a], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout if not f.endswith('.tar') else open(a,'rb').read()
            walk(tarfile.open(fileobj=io.BytesIO(raw)), os.path.relpath(a, root))
        except Exception as e:
            print('skip', a, e, file=sys.stderr)
