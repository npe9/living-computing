"""The text of a file a program wrote in kl0's file tree (OURS, for the
tests of psi/app_link.py's applications)."""


def text(m, path):
    """the newest version of PATH, `>a>b>name.ext`, newlines as `\\n`"""
    import kl0 as K
    node = K.deref(m.get_slot(K.ClassRef('simpos##directory'), 'root'))
    *dirs, name = path.strip('>').split('>')
    for part in dirs + [name]:
        found, e = None, K.deref(m.get_slot(node, 'entries'))
        while isinstance(e, K.Cons):
            v = K.deref(e.args[0])
            if K.deref(v.args[0]).text == part:
                found = K.deref(v.args[1])
            e = K.deref(e.args[1])
        if found is None:
            raise FileNotFoundError('%s: no %r' % (path, part))
        node = found
    return K.deref(m.get_slot(node, 'contents')).text.replace('<000a>', '\n')
