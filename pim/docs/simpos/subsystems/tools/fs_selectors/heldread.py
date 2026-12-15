"""Read every held archive under docs/nonlocal IN MEMORY (OURS, read-only).

Same approach as psi/esp_census.py read_archive (ifs_sweep.archive + one
level of nested tar), but over every tar.Z / tar.gz / tgz / tar under
docs/nonlocal (ifs/, top level, cmu/, icot-other/) plus plain files under
ifs/, cmu/, icot-other/.  Nothing is written or executed.

iter_sources() yields (archive_rel, {member: bytes}).
"""
import io
import os
import subprocess
import tarfile

import sys  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5, 'tools', 'ocr'))
import ocr_lib  # noqa: E402  (main_checkout(): the gitignored archives live in the main checkout)

NONLOCAL = os.environ.get('PIM_NONLOCAL') or ocr_lib.nonlocal_dir()
ARCH_EXT = ('.tar.z', '.tar.gz', '.tgz', '.tar', '.taz')
PLAIN_ROOTS = ('ifs', 'cmu', 'icot-other')
SKIP_PLAIN_EXT = ('.pdf', '.gif', '.png', '.jpg', '.jpeg', '.ps', '.dvi', '.zip', '.lzh', '.exe')


def _untar_bytes(raw):
    t = tarfile.open(fileobj=io.BytesIO(raw))
    out = {}
    for e in t.getmembers():
        if e.isfile():
            f = t.extractfile(e)
            if f is not None:
                out[e.name.lstrip('./')] = f.read()
    return out


def _decompress(path_or_raw, name):
    low = name.lower()
    if isinstance(path_or_raw, str):
        if low.endswith('.tar'):
            return open(path_or_raw, 'rb').read()
        return subprocess.run(['gzip', '-dc', path_or_raw], capture_output=True, check=True).stdout
    if low.endswith('.tar'):
        return path_or_raw
    return subprocess.run(['gzip', '-dc'], input=path_or_raw, capture_output=True, check=True).stdout


def read_archive(full):
    files = _untar_bytes(_decompress(full, full))
    for n in sorted(files):
        if n.lower().endswith(ARCH_EXT):
            try:
                inner = _untar_bytes(_decompress(files[n], n))
            except Exception:  # noqa: BLE001
                continue
            for m, v in inner.items():
                files['%s!%s' % (n, m)] = v
    return files


def archives():
    out = []
    for dp, dn, fn in os.walk(NONLOCAL):
        dn.sort()
        for f in sorted(fn):
            if f.lower().endswith(ARCH_EXT):
                out.append(os.path.relpath(os.path.join(dp, f), NONLOCAL))
    return out


def iter_sources():
    for rel in archives():
        try:
            files = read_archive(os.path.join(NONLOCAL, rel))
        except Exception as e:  # noqa: BLE001
            yield rel, {'__ERROR__': repr(e).encode()}
            continue
        yield rel, files
    # plain files, grouped per top-level directory two levels deep
    groups = {}
    for root in PLAIN_ROOTS:
        for dp, dn, fn in os.walk(os.path.join(NONLOCAL, root)):
            dn.sort()
            for f in sorted(fn):
                low = f.lower()
                if low.endswith(ARCH_EXT) or low.endswith(SKIP_PLAIN_EXT):
                    continue
                full = os.path.join(dp, f)
                if os.path.getsize(full) > 4_000_000:
                    continue
                rel = os.path.relpath(full, NONLOCAL)
                key = 'plain:' + '/'.join(rel.split('/')[:3])
                groups.setdefault(key, {})[rel] = full
    for key in sorted(groups):
        yield key, {r: open(p, 'rb').read() for r, p in groups[key].items()}
