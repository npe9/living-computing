"""FLIB v1.0 (RCN-flib), rebuilt from TR-529: ref/flib/src/*.kl1 compiled
and run by ICOT's PDSS (ref/pdss/build-native, made by ref/pdss/modern.sh
native; skipped when it is not there).

Oracles.  PRINTED: section 9's two example programs (ex1; ex2 and ex3 of
9.2), transcribed in tests/, give what a sequential Python search and sort
give, on 1 to 15 processors; Figs. 3 and 4.  DERIVED: every predicate
against Python on random data (MODEL below), and which results are bound
before their work is over (p. 4).

    python3 -I ref/flib/test_flib.py            on PDSS (about 2 s)
    FLIB_SNAP=DIR python3 -I ref/flib/test_flib.py Pimos
        the same cases on PIMOS 3.6 with mpsi_fel (DIR: a snapshot made by
        ref/native/export_image.py), about 45 s; skipped without FLIB_SNAP

Injections, OBSERVED: tools/injections/flib.json (PDSS, 16 of 16) and
flib_pimos.json (mpsi_fel.kl1 on PIMOS, 6 of 6), their failure sets there.
"""
import os
import random
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import flib as F  # noqa: E402

HAVE = os.path.exists(os.path.join(F.PDSS, 'emulator', 'pdss'))


class S(str):
    """a string of the default type"""


def term(x):
    """a Python value as a KL1 term: list, tuple = vector, S = string, str = atom"""
    if isinstance(x, list):
        return '[%s]' % ','.join(map(term, x))
    if isinstance(x, tuple):
        if len(x) > 1 and isinstance(x[0], str) and not isinstance(x[0], S):
            return '%s(%s)' % (x[0], ','.join(map(term, x[1:])))       # {f,X} is f(X)
        return '{%s}' % ','.join(map(term, x))
    if isinstance(x, S):
        return '"%s"' % x
    return str(x)


def deep(x, f):
    """F at every level, the inner ones first"""
    if isinstance(x, (list, tuple)):
        return f(type(x)(deep(e, f) if isinstance(e, type(x)) and e else e for e in x))
    return x


def replaced(x, old, new):
    return type(x)(new if e == old else e for e in x)


def without(x, e):
    return type(x)(y for y in x if y != e)


def uniq(x):
    return type(x)(e for i, e in enumerate(x) if i == 0 or x[i - 1] != e)


def clip(n, start, lng):
    first = min(max(start, 0), n)
    return first, max(min(start + lng, n), first)


def base(n, b):
    d, s = '0123456789abcdefghijklmnopqrstuvwxyz', ''
    m = abs(n)
    while True:
        s, m = d[m % b] + s, m // b
        if not m:
            return ('-' if n < 0 else '') + s


def found(p, s):
    return [i for i in range(len(s) - len(p) + 1) if s[i:i + len(p)] == p]


def xorshift(x):
    def s32(v):
        v &= 0xffffffff
        return v - (1 << 32) if v >> 31 else v
    x = x or 88675123
    x = s32(x ^ (x << 13))
    x = s32(x ^ ((x >> 17) & 32767))
    return s32(x ^ (x << 5))


CASES = []       # (name, goal, value, expected)


def case(goal, value, want):
    CASES.append((goal, value, term(want).replace(' ', '') if '"' not in term(want) else term(want)))


def model():
    """every predicate of the index (pp. iii-iv) but the devices"""
    r = random.Random(529)

    def some(n=9, k=6):
        return [r.randrange(k) for _ in range(r.randrange(1, n))]
    for _ in range(3):
        xs, ys, k = some(), some(), r.randrange(6)
        nest = [k, [1, [k, 2], k], 3, [k], [[]]]
        t, u, st, ln = term(xs), term(ys), r.randrange(-3, 9), r.randrange(-1, 9)
        for sync in ('', 'sync_'):
            case('list:%slength(%s,C,N)' % (sync, t), '{C,N}', (xs, len(xs)))
            case('list:%sappend(%s,%s,R)' % (sync, t, u), 'R', xs + ys)
            case('list:%ssubst(%s,%d,C,z,R)' % (sync, t, k), '{C,R}', (k, replaced(xs, k, 'z')))
            case('list:%srec_subst(%s,%d,C,z,R)' % (sync, term(nest), k), '{C,R}',
                 (k, deep(nest, lambda x: replaced(x, k, 'z'))))
            case('list:%sremove(%s,%d,C,R)' % (sync, t, k), '{C,R}', (k, without(xs, k)))
            case('list:%srec_remove(%s,%d,C,R)' % (sync, term(nest), k), '{C,R}',
                 (k, deep(nest, lambda x: without(x, k))))
            i = xs.index(k) if k in xs else len(xs)
            case('list:%smember(%s,%d,C,B,[z],G)' % (sync, t, k), '{C,B,G}', (k, xs[:i] + ['z'], xs[i:]))
            a, b = clip(len(xs), st, ln)
            case('list:%ssublist(%s,%d,%d,R,[z])' % (sync, t, st, ln), 'R', xs[a:b] + ['z'])
            case('list:%ssetsublist(%s,%d,%d,O,[p,q],R)' % (sync, t, st, ln), '{O,R}',
                 (xs[a:b], xs[:a] + ['p', 'q'] + xs[b:]))
            p = min(k + 1, len(xs))
            case('list:%ssplit(%s,%d,B,[z],G)' % (sync, t, k), '{B,G}', (xs[:p] + ['z'], xs[p:]))
            new = [y for i, y in enumerate(ys) if y not in xs and y not in ys[:i]]
            case('list:%sunion(%s,%s,R)' % (sync, t, u), 'R', xs + new)
            case('list:%sinter(%s,%s,C,R)' % (sync, t, u), '{C,R}', (ys, [x for x in xs if x in ys]))
            for q in ('', 'quick'):
                case('list:%s%ssort_a(%s,R)' % (sync, q, t), 'R', sorted(xs))
                case('list:%s%ssort_d(%s,R)' % (sync, q, t), 'R', sorted(xs)[::-1])
            case('list:%snodoub(%s,R)' % (sync, t), 'R', uniq(xs))
            for p, f in (('mini', min), ('maxi', max), ('sum', sum)):
                case('list:%s%s(%s,C,M)' % (sync, p, t), '{C,M}', (xs, f(xs)))
            prod = 1
            for x in xs:
                prod *= x
            case('list:%sproduct(%s,C,M)' % (sync, t), '{C,M}', (xs, prod))
            bits = [r.randrange(2) for _ in range(r.randrange(4))]
            case('list:%sandl(%s,C,M)' % (sync, term(bits)), '{C,M}', (bits, int(all(bits))))
            case('list:%sorl(%s,C,M)' % (sync, term(bits)), '{C,M}', (bits, int(any(bits))))
            case('vect:%sandv(%s,C,M)' % (sync, term(tuple(bits))), '{C,M}', (tuple(bits), int(all(bits))))
            case('vect:%sorv(%s,C,M)' % (sync, term(tuple(bits))), '{C,M}', (tuple(bits), int(any(bits))))
            vn = (k, (1, (k, 2)), 3, ())
            case('vect:%srec_reverse(%s,R)' % (sync, term(vn)), 'R', deep(vn, lambda x: x[::-1]))
            case('vect:%srec_subst(%s,%d,C,z,R)' % (sync, term(vn), k), '{C,R}',
                 (k, deep(vn, lambda x: replaced(x, k, 'z'))))
            case('vect:%srec_remove(%s,%d,C,R)' % (sync, term(vn), k), '{C,R}',
                 (k, deep(vn, lambda x: without(x, k))))
            case('vect:%srec_vector_to_list(%s,R)' % (sync, term(vn)), 'R', [k, [1, [k, 2]], 3, []])
            case('vect:%svector_to_list(%s,R)' % (sync, term(vn)), 'R', list(vn))
            case('list:%srec_list_to_vector([%d,[1,[2]],3],R)' % (sync, k), 'R', (k, (1, (2,)), 3))
        case('list:reverse(%s,R)' % t, 'R', xs[::-1])
        for sync in ('', 'sync_'):
            case('list:%srec_reverse([%d,[1,[2,3]],a],R)' % (sync, k), 'R', ['a', [[3, 2], 1], k])
        case('list:list_to_vector(%s,R)' % t, 'R', tuple(xs))
        v, w = tuple(xs), tuple(ys)
        t, u = term(v), term(w)
        case('vect:append(%s,%s,R)' % (t, u), 'R', v + w)
        case('vect:reverse(%s,R)' % t, 'R', v[::-1])
        case('vect:subst(%s,%d,C,z,R)' % (t, k), '{C,R}', (k, replaced(v, k, 'z')))
        case('vect:remove(%s,%d,C,R)' % (t, k), '{C,R}', (k, without(v, k)))
        case('vect:member(%s,V,%d,C,P)' % (t, k), '{V,C,P}', (v, k, v.index(k) if k in v else -1))
        a, b = clip(len(v), st, ln)
        case('vect:subvect(%s,%d,%d,R)' % (t, st, ln), 'R', v[a:b])
        case('vect:setsubvect(%s,%d,%d,O,{p,q},R)' % (t, st, ln), '{O,R}', (v[a:b], v[:a] + ('p', 'q') + v[b:]))
        p = min(k + 1, len(v))
        case('vect:split(%s,%d,B,G)' % (t, k), '{B,G}', (v[:p], v[p:]))
        case('vect:union(%s,%s,R)' % (t, u), 'R', tuple(xs + new))
        case('vect:inter(%s,%s,C,R)' % (t, u), '{C,R}', (w, tuple(x for x in v if x in w)))
        for q in ('', 'quick'):
            case('vect:%ssort_a(%s,R)' % (q, t), 'R', tuple(sorted(v)))
            case('vect:%ssort_d(%s,R)' % (q, t), 'R', tuple(sorted(v))[::-1])
        case('vect:nodoub(%s,R)' % t, 'R', uniq(v))
        for p, f in (('mini', min), ('maxi', max), ('sum', sum)):
            case('vect:%s(%s,C,M)' % (p, t), '{C,M}', (v, f(v)))
        case('vect:product(%s,C,M)' % t, '{C,M}', (v, prod))
        w = tuple(r.randrange(-5, 5) for _ in v)
        case('vect:vector_add(%s,%s,R)' % (t, term(w)), 'R', tuple(x + y for x, y in zip(v, w)))
        case('vect:vector_sub(%s,%s,R)' % (t, term(w)), 'R', tuple(x - y for x, y in zip(v, w)))
        case('vect:vector_scal_product(%s,%s,R)' % (t, term(w)), 'R', sum(x * y for x, y in zip(v, w)))
        case('vect:vector_to_col_matrix(%s,R)' % t, 'R', (v,))
        case('vect:vector_to_line_matrix(%s,R)' % t, 'R', tuple((x,) for x in v))
        case('vect:vector_to_string(%s,C,32,R),string:string_to_list(R,L)' % t, '{C,L}', (v, list(v)))
        # strings and searches
        text = ''.join(r.choice('ab') for _ in range(60))
        pat = text[r.randrange(40):][:r.randrange(1, 5)]
        for f in ('findsubstr', 'findsubstr_bm'):
            case('string:%s("%s","%s",C,R)' % (f, pat, text), 'R', found(pat, text))
            case('string:%s("aab","abab",C,R)' % f, '{C,R}', (S('abab'), found('aab', 'abab')))
        case('vect:findsubvect(%s,_,%s,_,R)' % (term(tuple(pat)), term(tuple(text))), 'R', found(pat, text))
        case('string:reverse("%s",R)' % text, 'R', S(text[::-1]))
        a, b = clip(len(pat), st, ln)
        case('string:sub_string("%s",C,%d,%d,R)' % (pat, st, ln), '{C,R}', (S(pat), S(pat[a:b])))
        case('string:setsubstring("%s",C,%d,%d,O,"xyz",R)' % (pat, st, ln), '{C,O,R}',
             (S(pat), S(pat[a:b]), S(pat[:a] + 'xyz' + pat[b:])))
        case('string:split("%s",%d,B,G)' % (pat, k), '{B,G}', (S(pat[:k]), S(pat[k:])))
        # matrices: columns of rows
        rows, cols, m2 = 2, 3, 2
        ma = tuple(tuple(r.randrange(-9, 9) for _ in range(rows)) for _ in range(cols))
        mb = tuple(tuple(r.randrange(-9, 9) for _ in range(rows)) for _ in range(cols))
        mc = tuple(tuple(r.randrange(-9, 9) for _ in range(cols)) for _ in range(m2))
        A, B, C = term(ma), term(mb), term(mc)
        case('matrix:matrix(%s,C,R,K)' % A, '{C,R,K}', (ma, rows, cols))
        case('matrix:matrix_element(%s,1,2,E,C)' % A, '{E,C}', (ma[2][1], ma))
        case('matrix:set_matrix_element(%s,1,2,O,z,N)' % A, '{O,N}',
             (ma[2][1], ma[:2] + ((ma[2][0], 'z'),)))
        case('matrix:matrix_col(%s,1,V,C)' % A, '{V,C}', (ma[1], ma))
        case('matrix:set_matrix_col(%s,1,O,{x,y},N)' % A, '{O,N}', (ma[1], (ma[0], ('x', 'y'), ma[2])))
        case('matrix:matrix_line(%s,1,V,C)' % A, '{V,C}', (tuple(c[1] for c in ma), ma))
        case('matrix:set_matrix_line(%s,0,O,{x,y,z},N)' % A, '{O,N}',
             (tuple(c[0] for c in ma), tuple((n, c[1]) for n, c in zip('xyz', ma))))
        for op, f in (('add', int.__add__), ('sub', int.__sub__)):
            case('matrix:%s(%s,C,%s,D,R)' % (op, A, B), '{C,D,R}',
                 (ma, mb, tuple(tuple(map(f, x, y)) for x, y in zip(ma, mb))))
        case('matrix:mult(%s,_,%s,_,R)' % (A, C), 'R',
             tuple(tuple(sum(ma[j][i] * col[j] for j in range(cols)) for i in range(rows)) for col in mc))
        case('matrix:transpose(%s,_,R)' % A, 'R', tuple(tuple(c[i] for c in ma) for i in range(rows)))
        case('matrix:trace(%s,C,R)' % term(ma[:2]), '{C,R}', (ma[:2], ma[0][0] + ma[1][1]))
        # numbers and names
        n, b = r.randrange(-99999, 99999), r.randrange(2, 37)
        case('util:bas_int_to_name(%d,%d,R)' % (n, b), 'R', S(base(n, b)))
        case('util:bas_name_to_int("%s",%d,R)' % (base(n, b), b), 'R', n)
        case('util:random(%d,R)' % n, 'R', xorshift(n))
        case('util:random_bound(10,R,%d,N)' % n, '{R,N}', ((xorshift(n) & 0x7fffffff) % 10, xorshift(n)))
    case('matrix:new_matrix(M,2,3)', 'M', ((0, 0),) * 3)
    case('matrix:matrix_to_vector({{1,2}},V),matrix:matrix_to_vector({{1},{2}},W)', '{V,W}', ((1, 2), (1, 2)))
    for n in (0, 255, -255, 2147483647, -2147483648):
        case('util:dec_int_to_name(%d,R)' % n, 'R', S(n))
        case('util:hex_int_to_name(%d,R)' % n, 'R', S(base(n, 16)))
        case('util:dec_name_to_int("%d",R)' % n, 'R', n)
    case('util:hex_name_to_int(" - f F",R)', 'R', -255)
    # any objects: total, and one order for equal ones (p. 9)
    mixed = "[b,[1,2],3,{1},\"x\",[1],b,-1,{0,0}]"
    case('list:sort_a(%s,R),list:sort_d(%s,Q),list:reverse(Q,P)' % (mixed, mixed), '{R,P}',
         ([-1, 3, 'b', 'b', S('x'), [1], [1, 2], (1,), (0, 0)],) * 2)
    case('list:simple_comparator(2,1,A,B,C),list:simple_comparator(1,1,D,E,G)', '{A,B,C,D,E,G}',
         (1, 2, 'yes', 1, 1, 'no'))
    case('list:comparator([1,2],[1,1],A,B,C)', '{A,B,C}', ([1, 1], [1, 2], 'yes'))
    case('vect:comparator({1,2},{1,3},A,B,C)', '{A,B,C}', ((1, 2), (1, 3), 'no'))
    case('string:comparator("ab","a",A,B,C),string:comparator("ab","b",D,E,G)', '{A,B,C,D,E,G}',
         (S('a'), S('ab'), 'yes', S('ab'), S('b'), 'no'))
    case('list:simple_comparator(foo,bar,A,B,C),list:simple_comparator(bar,foo,A1,B1,C1),same(A,A1,B,B1,R)',
         'R', 'yes')
    case('string:string_to_vector("ab",V),string:string_to_list("ab",L),string:sync_string_to_list("ab",M),'
         'list:list_to_vector(L,W),same(V,W,L,M,R)', 'R', 'yes')
    # copies
    obj = [1, S('ab'), (2, 'x', [3]), []]
    case('util:copy(%s,A,B),util:sync_copy(%s,C,D)' % (term(obj), term(obj)), '{A,B,C,D}', (obj,) * 4)
    case('util:flash_copy([1,X,{Y,2}],A,[P,Q,V],S),after(S,X,Y),vector_element(V,1,Z,_)', '{P,A,Z,S}',
         (1, [1, 5, (6, 2)], 2, 'done'))
    case('util:object_to_string(%s,C,S),util:string_to_object(S,_,O)' % '[1,{2,-3,[4,5]},"ab",[],{}]', '{C,O}',
         ([1, (2, -3, [4, 5]), S('ab'), [], ()], [1, (2, -3, [4, 5]), S('ab'), 'E', ()]))
    case('util:object_to_string({foo,foo,bar},_,S),util:string_to_object(S,_,O),fel:atom_to_number(foo,F),'
         'fel:atom_to_number(bar,B),same(O,{F,F,B},0,0,R)', 'R', 'yes')
    # fel
    case('fel:appendstring("ab","cd",A),fel:appendstring(["a","b","c"],B),fel:sub_string("abcd",1,2,C,D),'
         'fel:setsubstring("abcd",1,"xy",E)', '{A,B,C,D,E}', tuple(map(S, ('abcd', 'abc', 'bc', 'abcd', 'axyd'))))
    case('string:string_to_list("aZ0 -",L),ascii(L,R)', 'R', [ord(c) for c in 'aZ0 -'])
    case('fel:mini(3,2,A),fel:maxi(3,2,B),fel:atom_to_name(foo,N),fel:name_to_atom("foo",M)', '{A,B,N,M}',
         (2, 3, S('foo'), 'foo'))
    case('fel:get_code(list,reverse,2,C,A),fel:get_code(list,nothing,2,_,B),apply(C,{[1,2],R})', '{A,B,R}',
         ('normal', 'abnormal', [2, 1]))
    for m in F.MODULES:
        case('%s:version(N,C),string(C,K,_,_),known_length(K,Y)' % m, '{N,Y}', ((1, 0), 'yes'))
    # par (Figs. 3 and 4): the user predicate below shows all it is given
    case('par:create_list_of_p(0,2,[d],L)', 'L', [0, ['d'], 1, ['d'], 2, ['d']])
    case('par:sync_create_list_of_p(3,2,d,L)', 'L', [])
    tree = (0, 'd', (1, 'd', (2, 'd', [], []), []), (3, 'd', [], []))
    for p in ('', 'sync_'):
        case('par:%screate_2_tree_of_p(0,3,d,T)' % p, 'T', tree)
    case('par:create_list_of_p(0,2,5,L),par:apply_list_of_p(L,C,flib_case,user,'
         '{processor_in,data_in,data_out,merge_out,stream_in,stream_out,x},M,O,[end]),list:sort_a(M,N)',
         '{C,N,O}', ([0, 5, 1, 6, 2, 7], [0, 1, 2], [0, 1, 2, 'end']))
    case('par:create_list_of_p(0,1,5,L),par:apply_list_of_p(L,C,flib_case,quiet,{processor_in},M,O,[s])',
         '{C,M,O}', ([0, 5, 1, 5], [], ['s']))
    case('par:create_2_tree_of_p(0,3,d,T),par:apply_2_tree_of_p(T,_,flib_case,place,'
         '{processor_in,rank_in,path_in,children_in,merge_out},M,_,[],_,[],_,[]),list:sort_a(M,N)', 'N',
         [[0, 0, 0, 2], [1, 1, 0, 1], [2, 2, 0, 0], [3, 1, 1, 0]])                   # Fig. 4
    # sums go up; a processor with no child hears its own words (p. 17)
    case('par:create_2_tree_of_p(1,7,d,T),par:apply_2_tree_of_p(T,_,flib_case,up,'
         '{processor_in,tree_left_in,tree_left_out,tree_right_in,tree_right_out,tree_up_out},_,_,[],U,[],_,[])',
         'U', [28])
    # each hears the others and BI, BO hears all but BI
    case('par:create_2_tree_of_p(0,2,d,T),par:apply_2_tree_of_p(T,C,flib_case,talk,'
         '{processor_in,broadcast_in,broadcast_out,data_out},_,_,[],_,[],B,[9]),list:sort_a(B,D)', '{C,D}',
         ((0, [1, 2, 9], (1, [0, 2, 9], [], []), (2, [0, 1, 9], [], [])), [0, 1, 2]))
    case('par:apply_2_tree_of_p({0,a,{1,b,[],[]},[]},C,flib_case,user,'
         '{processor_in,1,data_out,merge_out,stream_in,stream_out,x},_,O,[end],_,[],_,[])', '{C,O}',
         ((0, 1, (1, 2, [], []), []), [0, 1, 'end']))
    case('par:sync_wait_list_of_p([0,a,1,b],A),par:sync_rec_wait_list_of_p([0,[a]],B),'
         'par:sync_wait_2_tree_of_p({0,a,[],[]},C),par:sync_rec_wait_2_tree_of_p({0,a,{1,{b},[],[]},[]},D)',
         '{A,B,C,D}', ([0, 'a', 1, 'b'], [0, ['a']], (0, 'a', [], []), (0, 'a', (1, ('b',), [], []), [])))
    for q in ('util', 'par'):
        case('%s:sync_create_list_of_p(1,2,d,L),%s:sync_wait_list_of_p(L,M),%s:sync_rec_wait_list_of_p(M,N)'
             % (q, q, q), 'N', [1, 'd', 2, 'd'])
    case('util:sync_wait([1,2],A),util:sync_wait({1},B),util:sync_rec_wait([{1}],C)', '{A,B,C}',
         ([1, 2], (1,), [(1,)]))
    # statistics: the three timings are numbers, in the order asked
    case('fel:get_code(flib_case,asks,1,C,_),util:start_stats(C,{D},S),shape(S,R)', '{D,R}',
         ('done', [S('a'), S('b'), S('c'), S('d')]))
    # two requests at once are answered in the order they were made
    case('fel:get_code(flib_case,twice,2,C,_),util:start_stats(C,{A,B},S),shape(S,R),numbers(A,B,D)', '{D,R}',
         ('yes', [S('a'), S('b')]))
    case('util:timer([get_count(A),rel_get_count(B),rel_get_count_start(C),rel_on_at_start(1,D)]),kinds([A,B,C,D],R)',
         'R', ['normal'] * 4)


EXTRA = '''
%% public user/7
%% public quiet/1
%% public place/5
%% public up/6
%% public talk/4
%% public asks/1
%% public twice/2
user(P, D, D1, M, In, Out, x) :- true | D1 := D + P, M = [P], Out = [P|In].
quiet(_) :- true | true.
place(P, R, A, K, M) :- true | M = [[P,R,A,K]].
up(P, L, LO, R, RO, U) :- true | LO = [0], RO = [0], first(L, X), first(R, Y), V := P + X + Y, U = [V].
first([X|_], Y) :- true | Y = X.
talk(P, In, Out, D) :- true | Out = [P], list:sort_a(In, D).
asks(D) :- true | util:req_time("a", A), next1(A, D).
next1({_,_}, D) :- true | util:req_rel_time("b", A), next2(A, D).
next2({_,_}, D) :- true | util:req_red("c", A), next3(A, D).
next3({_,_}, D) :- true | util:req_rel_red("d", A), next4(A, D).
next4({_,V}, D) :- integer(V) | D = done.
twice(A, B) :- true | util:req_red("a", A), util:req_red("b", B).
numbers({_,A}, {_,B}, D) :- integer(A), A =< B | D = yes.
shape([{_,S,V}|L], R) :- integer(V) | R = [S|R1], shape(L, R1).
shape([], R) :- true | R = [].
kinds([normal(_)|L], R) :- true | R = [normal|R1], kinds(L, R1).
kinds([], R) :- true | R = [].
same(A, A, B, B, R) :- true | R = yes.
otherwise.
same(_, _, _, _, R) :- true | R = no.
finish(A, X, V) :- wait(A) | X = V.
after(done, X, Y) :- true | X = 5, Y = 6.
known_length(K, Y) :- K > 10 | Y = yes.
ascii([C|L], R) :- true | R = [A|R1], fel:char_to_ascii(C, A), ascii(L, R1).
ascii([], R) :- true | R = [].
'''
EMPTY = "'E'"            # [] comes back from string_to_object as its number, but at a list's end
model()

# p. 4 and the predicates' texts: a goal on an unfinished argument, T (or
# X), which is finished only when A is known.  The plain predicate gives A;
# the sync_ one waits for the end and never does
OPEN = [('list:%sappend([1,2|T],[3],R),R=[A|_]', '1'), ('list:%ssubst([1,2|T],1,_,z,R),R=[A|_]', 'z'),
        ('list:%ssublist([1,2|T],0,9,R,[]),R=[A|_]', '1'), ('list:%smember([1,2|T],7,_,R,[],_),R=[A|_]', '1'),
        ('list:%sunion([1|T],[2],R),R=[A|_]', '1'), ('list:%snodoub([1,2|T],R),R=[A|_]', '1'),
        ('list:%ssplit([1,2|T],5,R,[],_),R=[A|_]', '1'), ('list:%ssetsublist([1,2|T],3,1,_,[],R),R=[A|_]', '1'),
        ('list:%srec_remove([[1]|T],7,_,R),R=[A|_]', '[1]'), ('list:%sinter([1|T],[1],_,R),R=[A|_]', '1'),
        ('list:%srec_reverse([[1,2|T]],R),R=[A|_],', None),
        # the asynchronous and, or: one 0, or 1, is enough, whatever is before
        # it (p. 10)
        ('list:%sandl([X,0],_,A)', '0'), ('list:%sorl([X,1],_,A)', '1'), ('vect:%sandv({X,0},_,A)', '0')]
OPEN = [(g, w) for g, w in OPEN if w]


class Host:
    """the cases; Pdss and Pimos give run(cases, modules) -> {n: text}"""
    maxDiff = None

    def check(self, cases, modules=None):
        got, text = self.run_cases([(g, v) for g, v, _w in cases], modules or {})
        bad = []
        for i, (g, _v, w) in enumerate(cases):
            have = got.get(i, 'NOTHING')
            if EMPTY[1:-1] + ',' in w:                 # the number of [], any
                w = re.escape(w).replace('E,', r'\d+,')
                ok = re.fullmatch(w, have)
            else:
                ok = have == w
            if not ok:
                bad.append('%s\n    got  %s\n    want %s' % (g, have, w))
        self.assertFalse(bad, '%d of %d\n%s\n%s' % (len(bad), len(cases), '\n'.join(bad[:6]), text[-600:] if bad else ''))

    def test_list(self):
        self.check([c for c in CASES if c[0].startswith('list:')])

    def test_vect_matrix(self):
        self.check([c for c in CASES if c[0].startswith(('vect:', 'matrix:'))])

    def test_string_util_fel(self):
        self.check([c for c in CASES if c[0].startswith(('string:', 'util:', 'fel:'))])

    def test_par(self):
        self.check([c for c in CASES if c[0].startswith('par:')])

    def test_synchronous(self):
        """the plain predicate gives its result as it goes; the sync_ one
        gives none while its work is not over"""
        def cases(sync):
            return [(g % sync + (',finish(A,T,[])' if 'T]' in g else ',finish(A,X,1)'), 'A') for g, _w in OPEN]
        self.check([(g, v, w) for (g, v), (_g, w) in zip(cases(''), OPEN)])
        # the first case, finished, shows that the run came to the goals
        got, _text = self.run_cases([('true', 'ran')] + cases('sync_'), {})
        self.assertEqual(got, {0: 'ran'})

    def examples(self, repair=True):
        out = {}
        for n in ('ex1', 'ex2', 'ex3'):
            with open(os.path.join(HERE, 'tests', n + '.kl1')) as f:
                out[n] = f.read()
        if not repair:
            line = '        string:string_to_list(My_part, My_list),  % REPAIR\n'
            assert out['ex3'].count(line) == 1
            out['ex3'] = out['ex3'].replace(line, '').replace('My_list', 'My_part')
        return out

    def test_section_9_1(self):
        """the printed subvector search, on the printed vocabularies of ex1
        and, atoms and lists, ex2 (p. 31)"""
        r = random.Random(91)
        words = [['a', 'b', 'c', 'd'],
                 [['a', ['b', 'c']], [1, 2, 3, 4], ['apply', 'add', 'a', 'b', 'c', 'd'], 'mult', 5, 6]]
        cases = []
        for voc in words:
            for pro in (1, 2, 5, 15):
                v = [r.choice(voc[:3]) for _ in range(60)]
                p = v[20:22]
                want = found(p, v)
                self.assertTrue(want)
                for prog, tail in (('par_nkmp', 'R'), ('par_kmp', 'R,_')):
                    cases.append(('ex1:%s(%d,%s,%s,%s),list:sort_a(R,Q)'
                                  % (prog, pro, term(tuple(p)), term(tuple(v)), tail), 'Q', term(want)))
        self.check(cases, self.examples())

    def test_section_9_2(self):
        """the printed sorts, Ver1 and Ver2, and what they report"""
        r = random.Random(92)
        cases = []
        for pro in (1, 2, 4, 5, 15):
            xs = [r.randrange(90) for _ in range(60)]
            want = term(sorted(set(xs)))
            cases.append(('ex2:sorted(%s,R)' % term(xs), 'R', want))
            for ex in ('ex2', 'ex3'):
                cases.append(('%s:par_sort(%d,%s,R,S),said(S,T)' % (ex, pro, term(xs)), '{R,T}',
                              '{%s,["compression","data spreading","Total time"]}' % want))
        self.check(cases, self.examples())

    def test_ver2_as_printed(self):
        """FINDING: as printed, Ver2 hands a string to a list predicate"""
        got, _text = self.run_cases([('ex3:par_sort(4,[3,1,2],R,_)', 'R')], self.examples(repair=False))
        self.assertNotEqual(got.get(0), '[1,2,3]')

    def test_devices(self):
        """fel's window, file and console, util's console predicates (their
        lines), and an exception inside start_stats: told, and the rest of
        the program goes on"""
        text = self.run_cases([
            ('util:sync_p_console([1,{a,"s"},[x|y],-5,{}],A),console2(A,B),util:flash_p_console([1,Z,{_}],_,C),'
             'after(C,Z,_),file1(C,D),file2(D,E)', '{B,E}'),
            ('fel:open_window(S,"flib",X),S=[putl("in the window")],opened(X,Y)', 'Y'),
            ('fel:get_code(flib_case,boom,1,C,_),util:start_stats(C,{1},S),told(S,R)', 'R')], {}, DEVICES % self.SENT)[1]
        for line in ('[1,{a,"s"},[x|y],-5,{}]', 'second', '[1,_,{_}]', 'in the window'):
            self.assertRegex(text, r'(?m)^(\[2\] |\| \?- )?%s\s*$' % re.escape(line))
        self.assertEqual(F.results(text), {0: 'second("one")', 1: 'yes', 2: '[%s,"t"]' % self.DIVIDED}, text[-900:])

    def test_index(self):
        """every name/arity of the manual's index (pp. iii-iv) is public in
        its module; the devices, tried by other tests, included"""
        for m, preds in INDEX.items():
            with open(os.path.join(F.SRC, self.FEL if m == 'fel' else m + '.kl1')) as f:
                public = re.search(r':- public(.*?)\.\n', f.read(), re.S).group(1)
            have = set(re.findall(r'(\w+/\d+)', public))
            self.assertEqual(set(preds.split()) - have, set(), m)


SAID = '''
said([{_,S,V}|L], R) :- integer(V) | R = [S|R1], said(L, R1).
said([], R) :- true | R = [].
'''
DEVICES = '''
%%%% public boom/1
console2([_|_], B) :- true | util:sync_p_console(second, B).
file1(done, D) :- true | fel:open_file(S, "flibout.txt", w, normal), S = [putl("one"),%s(D)].
file2(X, E) :- wait(X) | fel:open_file(S, "flibout.txt", r, normal), S = [getl(E)],
    fel:open_file(_, "flibnone.txt", r, abnormal).
opened(normal, X) :- true | X = yes.
boom(X) :- true | _ := X / 0, util:req_time("t", _).
told([{_,exception,{K,_}}|S], R) :- true | R = [K|R1], told(S, R1).
told([{_,S,_}|T], R) :- string(S, _, _) | R = [S|R1], told(T, R1).
told([], R) :- true | R = [].
'''
LISTED = ('append/3 length/3 reverse/2 rec_reverse/2 subst/5 rec_subst/5 remove/4 rec_remove/4 member/6 sublist/5 '
          'setsublist/6 split/5 union/3 inter/4 sort_a/2 sort_d/2 quicksort_a/2 quicksort_d/2 nodoub/2 mini/3 '
          'maxi/3 sum/3 product/3 andl/3 orl/3 rec_list_to_vector/2').split()
INDEX = {
    'fel': 'open_window/3 open_file/4 timer/1 appendstring/3 appendstring/2 sub_string/5 setsubstring/4 '
           'char_to_ascii/2 mini/3 maxi/3 atom_to_name/2 name_to_atom/2 atom_to_number/2 get_code/5 '
           'shoen_execute/7 shoen_raise/3 version/2',
    # sync_reverse/2 is not in the index
    'list': ' '.join(LISTED + ['sync_' + p for p in LISTED if p != 'reverse/2'])
            + ' simple_comparator/5 comparator/5 list_to_string/3 list_to_vector/2 version/2',
    'matrix': 'matrix/4 new_matrix/3 matrix_element/5 set_matrix_element/6 matrix_col/4 set_matrix_col/5 '
              'matrix_line/4 set_matrix_line/5 add/5 sub/5 mult/5 transpose/3 trace/3 matrix_to_vector/2 version/2',
    'par': 'create_list_of_p/4 sync_create_list_of_p/4 apply_list_of_p/8 create_2_tree_of_p/4 '
           'sync_create_2_tree_of_p/4 apply_2_tree_of_p/12 sync_wait_list_of_p/2 sync_rec_wait_list_of_p/2 '
           'sync_wait_2_tree_of_p/2 sync_rec_wait_2_tree_of_p/2 version/2',
    'string': 'reverse/2 findsubstr_bm/4 findsubstr/4 sub_string/5 setsubstring/7 split/4 comparator/5 '
              'string_to_vector/2 string_to_list/2 sync_string_to_list/2 version/2',
    'util': 'dec_int_to_name/2 hex_int_to_name/2 bas_int_to_name/3 dec_name_to_int/2 hex_name_to_int/2 '
            'bas_name_to_int/3 copy/3 sync_copy/3 flash_copy/4 object_to_string/3 string_to_object/3 '
            'create_list_of_p/4 sync_create_list_of_p/4 apply_list_of_p/8 sync_wait_list_of_p/2 '
            'sync_rec_wait_list_of_p/2 sync_wait/2 sync_rec_wait/2 p_console/2 sync_p_console/2 '
            'flash_p_console/3 timer/1 start_stats/3 req_time/2 req_rel_time/2 req_red/2 req_rel_red/2 '
            'random/2 random_bound/4 version/2',
    'vect': 'append/3 reverse/2 rec_reverse/2 sync_rec_reverse/2 subst/5 rec_subst/5 sync_rec_subst/5 remove/4 '
            'rec_remove/4 sync_rec_remove/4 member/5 findsubvect/5 subvect/4 setsubvect/6 split/4 union/3 '
            'inter/4 comparator/5 sort_a/2 sort_d/2 quicksort_a/2 quicksort_d/2 nodoub/2 mini/3 maxi/3 sum/3 '
            'product/3 andv/3 sync_andv/3 orv/3 sync_orv/3 vector_add/3 vector_sub/3 vector_scal_product/3 '
            'vector_to_list/2 sync_vector_to_list/2 rec_vector_to_list/2 sync_rec_vector_to_list/2 '
            'vector_to_string/4 vector_to_col_matrix/2 vector_to_line_matrix/2 version/2'}


@unittest.skipUnless(HAVE, 'PDSS is not built (ref/pdss/modern.sh native)')
class Pdss(Host, unittest.TestCase):
    FEL = 'pdss_fel.kl1'
    SENT, DIVIDED = 'close', '1'                # range_overflow (emulator/pdss.h)

    def run_cases(self, cases, modules, extra=''):
        text = F.run_pdss(dict(modules, flib_case=F.cases_module(cases, 'pdss', EXTRA + SAID + extra)), ['flib_case:go.'])
        return F.results(text), text


@unittest.skipUnless(os.environ.get('FLIB_SNAP'), 'FLIB_SNAP: a PIMOS snapshot (ref/native/export_image.py)')
class Pimos(Host, unittest.TestCase):
    FEL = 'mpsi_fel.kl1'
    SENT, DIVIDED = 'flush', 'integer_zero_division'

    def run_cases(self, cases, modules, extra=''):
        text = F.run_pimos(os.environ['FLIB_SNAP'],
                           dict(modules, flib_case=F.cases_module(cases, 'pimos', EXTRA + SAID + extra)), ['flib_case:go.'])
        return F.results(text), text


if __name__ == '__main__':
    unittest.main()
