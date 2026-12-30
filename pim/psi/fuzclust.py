#!/usr/bin/env python3
"""GRAPE and its fuzzy clustering tool (IFS No.29, `solver-prover/simpos/
fuzclust.tar.Z`, Fujitsu IIAS 1992): an ESP application for SIMPOS alone
(docs/apps_plan.md §4), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/fuzclust.py compile
        every source under src/ (INSTALL 2.2 "Catalogue> *.*"), compiled by
        psi/espc.py into the package `user` (install/login.com's
        `package :- user`); the dropped, failed and refused items listed
    python3 -I psi/fuzclust.py run [--upto STAGE] [--png DIR] [--report]
        README 5: "GRAPE system" clicked in the system menu, then the
        session (SESSION below: the cordinator "me", the problem menu's
        新規, a problem typed, 参加者決定 単数 and 実行) to the first
        send to the empty party (the OURS loopback refuses it);
        --route self: 複数, this node's own item and 実行 (SELF below),
        through the loopback datagrams to the participant's window;
        prints where it stopped (--report: one JSON line, for
        psi/test_fuzclust.py; --png DIR: a screen per stage, the self
        route's own from fuzclust_7);
        --route whole: the self route, then every later phase to the
        objective decision tree and 終了 (WHOLE below; screens grape_27 on)

The installation (INSTALL 2, HELD):
  2.1 the fonts and icons of install/ copied to >sys>font and >sys>icon
     (grape.font, grape_16.font, grape_28.font, grape.icon: HELD files,
     placed as INSTALL says; each .font converted to the device's f822
     layout, f822_of below, OURS: the records and dots the held file's);
  2.2 every file under src/ catalogued: here espc compiles them and the
     classes are put in the machine's library before login (OURS, as
     psi/disc.py).  The sources have no .esp name (.grape, .graph, .comp,
     .clu, ...): each is ESP (every one opens with `class` after its
     comments; psi/esp_census.py reads them by content too);
  2.3 the TCP/IP ports: not done (no network here); GRAPE's datagrams
     (ndatagram, sdatagram) go through an OURS loopback on this PSI
     (psi/standin/sdatagram.esp; owner decision 2026-12-09, option (b));
  2.4 the menu item `{ "GRAPE system", grape_system }` (HELD,
     install/login.com) added at the end of the menu's second column
     (OURS place), and install/login.com's define `"me" := [ "user:grape"
     ]` after the held last define (HELD line, OURS place).

Third-party files: the archive (docs/nonlocal/ifs/solver-prover/simpos/
fuzclust.tar.Z) is read in memory only; nothing from it is written to the
repository.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'solver-prover/simpos/fuzclust.tar.Z'
PACKAGE = 'user'                                   # install/login.com (HELD)
SRC = 'fuzclust/src/'
DEFINE = '"me"    := [ "user:grape" ]'             # install/login.com (HELD)
MENU_ITEM = '{ "GRAPE system", grape_system }'     # INSTALL 2.4 (HELD)
FONTS = ('grape.font', 'grape_16.font', 'grape_28.font')
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


_FILES = None


def archive():
    """{member: bytes} of the held archive, read in memory"""
    global _FILES
    if _FILES is None:
        import ifs_sweep as X
        _FILES = dict(X.archive(ARCHIVE))
    return _FILES


# The GRAPE mark (2026-12-12; owner rule "Fonts", tools/agent_rules.md).
# The bytes A0 A0 outside ESC $ (window.net:104, sh_window.net:53,
# matrix.clu:126, 959, each `"\xa0\xa0"` drawn in grape_font's font2, the
# held install/grape_28.font) are one character, the PSI code 0x2020
# written as EUC writes a JIS pair (both bytes with bit 7 set): grape_28
# holds a record for 0x2020 and none for 〓 (0x222E), and esplex read the
# pair as 〓〓, drawn as two boxes.  Code 0x2020: INFERENCE (the held font
# corroborates it).  The device's glyph index (winfb.jis_indexable, plan
# §2.5; WinFbBox indexOf) has no row 0x20, so 0x2020 would still draw
# grape_28's 0xffff box: the character is read as 0x2121 (JIS's
# ideographic space, ESC $ B ! !), which grape_28 also holds, its dots
# equal to 0x2020's bit for bit (and to 0x0000, 0x0001, 0x0100, 0x0101:
# six records, one GRAPE mark; test_grape_mark).  The glyph HELD, the
# alias OURS.  One character, so one mark (matrix.clu:126's comment 閉 is
# the close button's place).  FINDING for the window device: row 0x20
# codes are not indexable.
MARK_RAW = b'\xa0\xa0'
MARK_AS = b'\x1b$B!!\x1b(B'


# the help item of the tree windows' menus, "{" and "  {  " in the archive
# (menu.graph:85, 101, 117; ahp_menu.comp:82, 98, 114), is the GRAPE mark:
# ICOT TM-997 Figs. 12 to 14 (PDF p.19-21, folios 18-20) show the mark
# there, and grape_16 holds it (13 x 16) at 0x237b, a code with no JIS
# character, which a conversion of row 0x23 to ASCII by the low byte makes
# `{` (DERIVED: the letters and digits of the archive are ASCII, the held
# compiled strings' row 0x23).  `<237b>` is kl0's token for the code
# (kl0._letter).
HELP_MARK = re.compile(r'"( *)\{( *)",common,help')


def text(member):
    import espc
    raw = archive()[member]
    if MARK_RAW in raw:
        raw = raw.replace(MARK_RAW, MARK_AS)
    s = espc.esplex.decode(raw)[0].replace('\x00', '')
    return HELP_MARK.sub(r'"\1<237b>\2",common,help', s)


def sources():
    """the files under src/, in directory order (Catalogue> *.*)"""
    return sorted(n for n in archive() if n.startswith(SRC) and not n.endswith('/'))


# Class average_tree, INTERPOLATED (owner decision 2026-12-12, "do
# recommended"; psi/readme/fuzclust.md "The average tree").  No held member
# defines it: the content search (every member of fuzclust.tar.Z, both
# Manifests, the census docs/simpos/required/classes.tsv row average_tree,
# tier D one-program-unconfirmed, no compiled SIMPOS package naming it)
# finds only senders.  It is GRAPE's, not SIMPOS's: its every use is a
# message class tree (tree.tree) or its nature matrix (matrix.tree)
# defines, sent in the same clause pattern GRAPE sends to a tree:
#   datamng.grape:507-510 make_tree/4's [] clause, the end of the party:
#     :create_average_tree(#average_tree,"average",AverageTree),
#     :init_matrix(AverageTree,Size)   (matrix.tree:37), as :511-513 sends
#     create_tree/3 (tree.tree:16) and init_matrix/2 to #tree;
#   datamng.grape:309-320 make_average_tree/1 and :88-99, :109-112:
#     average_matrix/3, create_total_matrix/4, set_matrix/2 (matrix.tree:
#     24-34), make_tree/3, get_tree/3, display_window/1,
#     del_display_window/1 (tree.tree:41-59);
#   the commented first version, datamng.grape:178-193, the same sends;
#   tool.graph:317, 780-785 average_tree_message/2: only the window
#     "平均木作成中" the tree window shows meanwhile, no message to the class.
# So: nature tree, and create_average_tree/3 is create_tree/3 (the
# Psinode "average", the key datamng.grape:83, 89, 106, 110 test for).
# The later phases' messages (owner decision 11 (a), 2026-12-26, "do
# recommended"; readme "The later phases' tree messages"), INTERPOLATED
# from their call sites, every body OURS.  A fork is a node of the drawn
# tree with two children or more; a node with one child is the same
# cluster repeated a level down (fuzzy/4 gives a level per value), and
# stands for the node below it.  That rule is the held readers': get_rui.att
# and get_zoku.att make_data/3 number the clusters of the name tree from 0
# in level order (count_and_data/3), drop those of one object, and of equal
# clusters keep the last number (ready_register/2), so the N they send in
# get_same_att(N) is the deepest node's; and node.tree
# get_child_daitaian_name/2 needs a name of every child, which only such
# nodes and the objects get.
#   make_oyako_relation/2 (:202)  [(Id, Children)], the forks, Id
#     ascending; [] children: an object
#   make_node_tree/2 (:203)  one held `node` (node.tree) per entry: its id,
#     oya (the fork above it), ko (the children's nodes by id), an object's
#     daitaian_name its name (extended_ism/1's Bottoms; no phase asks a
#     name of it); and ko_index (:286, 291: a fork's children's ids)
#   get_window_node/3 (:101 and 20 more)  the node of an id
#   get_name_tree/2 (:123)  the levels of clusters of names, fuzzy/4's own
#     output form, as get_rui.att change_data/3 reads it
#   get_same_att_index_contents/2 (:127), get_att_index_contents/2 (:130)
#     [{Attribute, Id}], put_contents_with_key/2's form (get_zoku.att:28,
#     struct.eism:27)
#   get_fork_node_id/2 (:133)  the ids of the forks that have a sub tree, the
#     last first (the order the other phases take them in; INFERENCE).  A
#     fork no attribute was given for has none (struct.eism:73 loop/4 passes
#     over it, so extended_ism/1 is not sent), and :136-139 and :240-244
#     need one
#   init_priority/1 (:236)  an empty id_priority_list (:524)
#   write_priority/2 (:493)  the priorities composed from the root (1.0)
#     down, as subtree.tree set_ave_compose_priority/2 does in a subtree,
#     and shown as hikaku.comp write_ave_priority_1/4 shows them (a hundred
#     times, rounded), one dmng(write_priority(Id,String)) a node
#     (tool.graph:433, 467); a fork with no list yet ends its branch
AVERAGE_TREE = '''
class average_tree has
nature
  tree;
    :create_average_tree(My,Psinode,Tree):-
        :create_tree(My,Psinode,Tree);
instance
attribute
    (window_node := Index :- :create(#monogyny_hash_index,Index,64)),
    (ko_index := Index :- :create(#hash_index,Index,64)),
    id_priority_list;

    :make_oyako_relation(Obj,List) :-
        children(Obj!arc,0,Pairs),
        node_ids(Obj!node,0,Ids),
        relation(Ids,Pairs,List),!;

    :make_node_tree(Obj,List) :-
        :clear(Obj!window_node),
        :clear(Obj!ko_index),
        make_nodes(List,Obj),
        link_nodes(List,Obj),!;

    :get_window_node(Obj,Node,N) :-
        :get_at(Obj!window_node,Node,N),!;

    :get_name_tree(Obj,NameTree) :-
        children(Obj!arc,0,Pairs),
        node_ids(Obj!node,0,Ids),
        roots(Ids,Pairs,Roots),
        name_levels(Roots,Pairs,Obj!node,NameTree),!;

    :get_same_att_index_contents(Obj,Contents) :-
        fork_ids(Obj,Ids),
        same_atts(Ids,Obj,Contents),!;

    :get_att_index_contents(Obj,Contents) :-
        fork_ids(Obj,Ids),
        atts(Ids,Obj,Contents),!;

    :get_fork_node_id(Obj,Ids) :-
        fork_ids(Obj,Ids1),
        with_sub_tree(Ids1,Obj,Ids),!;

    :init_priority(Obj) :-
        :create(#monogyny_list_index,Index),
        :set_slot(Obj,id_priority_list,Index),!;

    :write_priority(Obj,Window) :-
        fork_ids(Obj,Ids),
        last(Ids,Root),
        write_priority(Root,1.0,Obj,Window),!;
local
    append([],L,L) :- !;
    append([H|T],L,[H|R]) :- append(T,L,R);

    last([X],X) :- !;
    last([_|T],X) :- last(T,X);

    children(Arc,K,[(Oya,Ko)|Pairs]) :-
        :get_at(Arc,Heap,K),!,
        vector_element(Heap,0,Oya),
        vector_element(Heap,1,Ko),
        K1 = K + 1,
        children(Arc,K1,Pairs);
    children(_,_,[]);

    node_ids(Node,K,[K|Ids]) :-
        :get_at(Node,_,K),!,
        K1 = K + 1,
        node_ids(Node,K1,Ids);
    node_ids(_,_,[]);

    children_of(_,[],[]) :- !;
    children_of(Id,[(Oya,Ko)|Pairs],[Ko|Kos]) :- Oya == Id,!,
        children_of(Id,Pairs,Kos);
    children_of(Id,[_|Pairs],Kos) :- children_of(Id,Pairs,Kos);

    deepest(Id,Pairs,Last) :-
        children_of(Id,Pairs,Kos),
        deepest(Kos,Id,Pairs,Last);
    deepest([Ko],_,Pairs,Last) :- !, deepest(Ko,Pairs,Last);
    deepest(_,Id,_,Id);

    deepest_all([],_,[]) :- !;
    deepest_all([Id|Ids],Pairs,[Last|Lasts]) :-
        deepest(Id,Pairs,Last),
        deepest_all(Ids,Pairs,Lasts);

    relation([],_,[]) :- !;
    relation([Id|Ids],Pairs,List) :-
        children_of(Id,Pairs,Kos),
        relation(Kos,Id,Pairs,List,List1),
        relation(Ids,Pairs,List1);
    relation([_],_,_,List,List) :- !;
    relation(Kos,Id,Pairs,[(Id,Lasts)|List],List) :-
        deepest_all(Kos,Pairs,Lasts);

    make_nodes([],_) :- !;
    make_nodes([(Id,Kos)|List],Obj) :-
        :new(#node,Node),
        :set_slot(Node,id,Id),
        object_name(Kos,Id,Node,Obj),
        :put_at(Obj!window_node,Node,Id),
        make_nodes(List,Obj);

    object_name([],Id,Node,Obj) :- !,
        :get_at(Obj!node,Heap,Id),
        vector_element(Heap,0,Name),
        :set_slot(Node,daitaian_name,Name);
    object_name(_,_,_,_);

    link_nodes([],_) :- !;
    link_nodes([(Id,Kos)|List],Obj) :-
        :get_at(Obj!window_node,Node,Id),
        link_kos(Kos,Id,Node,Obj),
        link_nodes(List,Obj);
    link_kos([],_,_,_) :- !;
    link_kos([Ko|Kos],Id,Node,Obj) :-
        :get_at(Obj!window_node,KoNode,Ko),
        :set_slot(KoNode,oya,Node),
        :add_at(Node!ko,KoNode,Ko),
        :add_at(Obj!ko_index,Ko,Id),
        link_kos(Kos,Id,Node,Obj);

    roots([],_,[]) :- !;
    roots([Id|Ids],Pairs,Roots) :- is_ko(Id,Pairs),!,
        roots(Ids,Pairs,Roots);
    roots([Id|Ids],Pairs,[Id|Roots]) :- roots(Ids,Pairs,Roots);
    is_ko(Id,[(_,Ko)|_]) :- Ko == Id,!;
    is_ko(Id,[_|Pairs]) :- is_ko(Id,Pairs);

    name_levels([],_,_,[]) :- !;
    name_levels(Ids,Pairs,Node,[Level|Levels]) :-
        clusters(Ids,Pairs,Node,Level),
        next_ids(Ids,Pairs,Next),
        name_levels(Next,Pairs,Node,Levels);
    next_ids([],_,[]) :- !;
    next_ids([Id|Ids],Pairs,Next) :-
        children_of(Id,Pairs,Kos),
        next_ids(Ids,Pairs,Next1),
        append(Kos,Next1,Next);
    clusters([],_,_,[]) :- !;
    clusters([Id|Ids],Pairs,Node,[Names|Level]) :-
        names([Id],Pairs,Node,Names),
        clusters(Ids,Pairs,Node,Level);
    names([],_,_,[]) :- !;
    names([Id|Ids],Pairs,Node,Names) :-
        children_of(Id,Pairs,Kos),
        names_of(Kos,Id,Pairs,Node,Names1),
        names(Ids,Pairs,Node,Names2),
        append(Names1,Names2,Names);
    names_of([],Id,_,Node,[Name]) :- !,
        :get_at(Node,Heap,Id),
        vector_element(Heap,0,Name);
    names_of(Kos,_,Pairs,Node,Names) :- names(Kos,Pairs,Node,Names);

    fork_ids(Obj,Ids) :-
        :make_oyako_relation(Obj,List),
        forks(List,[],Ids);
    forks([],Ids,Ids) :- !;
    forks([(_,[])|List],Ids0,Ids) :- !, forks(List,Ids0,Ids);
    forks([(Id,_)|List],Ids0,Ids) :- forks(List,[Id|Ids0],Ids);

    with_sub_tree([],_,[]) :- !;
    with_sub_tree([Id|Ids],Obj,[Id|Ids1]) :-
        :get_at(Obj!window_node,Node,Id),
        Node!sub_tree \\== 0,!,
        with_sub_tree(Ids,Obj,Ids1);
    with_sub_tree([_|Ids],Obj,Ids1) :- with_sub_tree(Ids,Obj,Ids1);

    same_atts([],_,[]) :- !;
    same_atts([Id|Ids],Obj,Contents) :-
        :get_at(Obj!window_node,Node,Id),
        :get_keys(Node!same_att,Atts),
        with_id(Atts,Id,Contents1),
        same_atts(Ids,Obj,Contents2),
        append(Contents1,Contents2,Contents);
    atts([],_,[]) :- !;
    atts([Id|Ids],Obj,Contents) :-
        :get_at(Obj!window_node,Node,Id),
        :get_keys(Node!att,Atts),
        with_id(Atts,Id,Contents1),
        atts(Ids,Obj,Contents2),
        append(Contents1,Contents2,Contents);
    with_id([],_,[]) :- !;
    with_id([Att|Atts],Id,[{Att,Id}|Contents]) :- with_id(Atts,Id,Contents);

    write_priority(Id,Value,Obj,Window) :-
        V100 = Value * 100.0,
        floating_point_to_integer(V100+0.5,V),
        :get_number_string(#symbolizer,V,String),
        :put_msg(Window,dmng(write_priority(Id,String))),
        :get_contents_at(Obj!ko_index,Kos,Id),
        ko_priorities(Kos,Id,Value,Obj,Window);
    ko_priorities([],_,_,_,_) :- !;
    ko_priorities(Kos,Id,Value,Obj,Window) :-
        :get_at(Obj!id_priority_list,List,Id),!,
        ko_priority(Kos,List,Value,Obj,Window);
    ko_priorities(_,_,_,_,_);
    ko_priority([],_,_,_,_) :- !;
    ko_priority([Ko|Kos],List,Value,Obj,Window) :-
        :get_at(List,P,Ko),!,
        V = Value * P,
        write_priority(Ko,V,Obj,Window),
        ko_priority(Kos,List,Value,Obj,Window);
    ko_priority([_|Kos],List,Value,Obj,Window) :-
        ko_priority(Kos,List,Value,Obj,Window);
end.
'''
AVERAGE_TREE_NAME = 'OURS:average_tree (INTERPOLATED)'

# Class fuzzy_clustering, RECONSTRUCTED-FROM-MANUAL (owner decision 5,
# 2026-12-12, option (a); psi/readme/fuzclust.md "The fuzzy clustering").
# No held member defines it (the content search of "Past the average
# tree" item 1; census tier D, GRAPE alone).  Its one sender, tree.tree:
# 65-72 make_tree/4: `:new(#fuzzy_clustering,F), :fuzzy(F,Matrix,Objlist,
# List)`, then `:fuzzy_tree(FT,Count,Problem,List,Node,Arc)` (held
# sh_tree.clu).  The bases, each cited:
#  - the method (PRINTED): Kunifuji, Ueda et al., "Group Decision Support
#    Systems for Creative Problem Solving", FGCS'94 workshop (docs/
#    nonlocal/lit/fgcs/1994/FGCS94en-work3/94eCSCW2.pdf) p.229 "Fuzzy
#    Clustering[13,14]" and p.231 (2.2) "acquisition of the similarity
#    value between each candidates, structuring the candidates using
#    Fuzzy Clustering", Table 1 "Fuzzy Clustering based on Similarity";
#    its reference [13] (p.236) is L.A. Zadeh, "Similarity Relations and
#    Fuzzy Ordering", Inf. Sci. 3 (1971) 177-200 (not held): a similarity
#    relation is reflexive, symmetric and max-min transitive, and its
#    alpha-level sets are nested partitions, a partition tree;
#  - README 1 (HELD): similarities 0.0 (independent) to 1.0 (the same);
#  - the held input enforces that relation: matrix.clu data_check/8
#    ("new suiisei check", 推移性, :730ff.) sets both (X,Y) and (Y,X) and
#    fills each implied entry with the min (get_or_set/6, :640-657);
#    input_mat.clu refuses a value above the last ("it's too large!!",
#    max_value); matrix.tree create_total_mat/4 builds the average tree's
#    matrix the same max-min way (:113-286);
#  - the output's shape (HELD sh_tree.clu fuzzy_tree/6, node_input/6,
#    comp_node/3): a list of levels, the first the coarsest; each level a
#    list of clusters, each a list of object names; the last level's
#    clusters give the named leaves by their first name (node_data_inputx/
#    6), the others unnamed fork nodes (node_data_input/7, type d); an arc
#    joins a cluster to the cluster of the level above that holds its
#    first name.
#  - PRINTED since 2026-12-28 (GRAPE's own reports, page images read):
#    ICOT TR-795 (Ueda and Kunifuji, 1992) Fig. 1 (PDF p.10, folio 9): a
#    5 x 5 matrix and its tree, a level at each value of the matrix, its
#    1.0 among them: 1 and 3, alike 1.0, are one leaf.  Fig. 4 (p.13, folio
#    12): GRAPE's screens of a four-object matrix, the first object
#    leftmost.  TM-860 Appendix A: at most n values in an n x n matrix.
#    psi/test_grape_printed.py runs them.
# So: the matrix made symmetric (each pair's larger value) and closed
# max-min transitively (the input already is, so this changes nothing
# there; matrix.tree's average may not be); one level per distinct value,
# 0.0 and 1.0 among them, from the smallest up, its clusters the
# alpha-cut's classes: the first level is every object in one cluster when
# 0.0 occurs, the last the classes of equivalents (Fig. 1).  A level's
# clusters are listed from the right: the held sketch.graph lays a level
# out from the right, and Fig. 4 has the first object leftmost.  The order
# of objects is Objlist's with each cluster kept together, so no arc
# crosses another.  Labels: the method, the levels and the direction
# PRINTED (the figures above); making a one-sided matrix symmetric OURS;
# the body OURS.
FUZZY_CLUSTERING = '''
class fuzzy_clustering has
instance
    :fuzzy(F, Matrix, Objlist, List) :-
        transpose(Matrix, T),
        larger_rows(Matrix, T, S),
        count(S, N),
        closure(S, 0, N, C),
        values(C, 0, [1.0], Alphas),
        indices(0, N, All),
        order(All, C, Alphas, Order),
        cuts(Alphas, Order, C, Objlist, List), !;
local
    count([], 0) :- !;
    count([_ | T], N) :- count(T, M), N = M + 1;

    nth([X | _], 0, X) :- !;
    nth([_ | T], I, X) :- I1 = I - 1, nth(T, I1, X);

    append([], L, L) :- !;
    append([H | T], L, [H | R]) :- append(T, L, R);

    indices(I, N, []) :- I >= N, !;
    indices(I, N, [I | Is]) :- I1 = I + 1, indices(I1, N, Is);

    larger(X, Y, X) :- X >= Y, !;
    larger(_, Y, Y);
    smaller(X, Y, X) :- X =< Y, !;
    smaller(_, Y, Y);

    transpose([], []) :- !;
    transpose([[] | _], []) :- !;
    transpose(M, [Col | Cols]) :- heads(M, Col, Rest), transpose(Rest, Cols);
    heads([], [], []) :- !;
    heads([[H | T] | Rs], [H | Hs], [T | Ts]) :- heads(Rs, Hs, Ts);

    larger_rows([], [], []) :- !;
    larger_rows([A | As], [B | Bs], [C | Cs]) :-
        larger_row(A, B, C), larger_rows(As, Bs, Cs);
    larger_row([], [], []) :- !;
    larger_row([X | Xs], [Y | Ys], [Z | Zs]) :-
        larger(X, Y, Z), larger_row(Xs, Ys, Zs);

    closure(C, K, N, C) :- K >= N, !;
    closure(C, K, N, D) :-
        nth(C, K, RowK), step(C, K, RowK, C1),
        K1 = K + 1, closure(C1, K1, N, D);
    step([], _, _, []) :- !;
    step([R | Rs], K, RowK, [R1 | R1s]) :-
        nth(R, K, Cik), through(R, RowK, Cik, R1), step(Rs, K, RowK, R1s);
    through([], [], _, []) :- !;
    through([A | As], [B | Bs], Cik, [X | Xs]) :-
        smaller(Cik, B, M), larger(A, M, X), through(As, Bs, Cik, Xs);

    values([], _, Vs, Vs) :- !;
    values([R | Rs], I, Vs0, Vs) :-
        row_values(R, 0, I, Vs0, Vs1), I1 = I + 1, values(Rs, I1, Vs1, Vs);
    row_values([], _, _, Vs, Vs) :- !;
    row_values([V | R], J, I, Vs0, Vs) :- J > I, !,
        insert(V, Vs0, Vs1), J1 = J + 1, row_values(R, J1, I, Vs1, Vs);
    row_values([_ | R], J, I, Vs0, Vs) :- J1 = J + 1, row_values(R, J1, I, Vs0, Vs);
    insert(V, [], [V]) :- !;
    insert(V, [W | Ws], [V, W | Ws]) :- V < W, !;
    insert(V, [W | Ws], [W | Xs]) :- V > W, !, insert(V, Ws, Xs);
    insert(_, Ws, Ws);

    order(Cl, _, [], Cl) :- !;
    order(Cl, C, [A | As], L) :- split(Cl, C, A, Gs), order_all(Gs, C, As, L);
    order_all([], _, _, []) :- !;
    order_all([G | Gs], C, As, L) :-
        order(G, C, As, L1), order_all(Gs, C, As, L2), append(L1, L2, L);

    split([], _, _, []) :- !;
    split([X | Xs], C, A, [[X | G] | Gs]) :-
        nth(C, X, Row), part(Xs, Row, A, G, Rest), split(Rest, C, A, Gs);
    part([], _, _, [], []) :- !;
    part([Y | Ys], Row, A, [Y | G], R) :- nth(Row, Y, V), V >= A, !,
        part(Ys, Row, A, G, R);
    part([Y | Ys], Row, A, G, [Y | R]) :- part(Ys, Row, A, G, R);

    cuts([], _, _, _, []) :- !;
    cuts([A | As], L, C, Ns, [Lv | Lvs]) :-
        split(L, C, A, Gs), named_all(Gs, Ns, [], Lv), cuts(As, L, C, Ns, Lvs);
    named_all([], _, Lv, Lv) :- !;
    named_all([G | Gs], Ns, Hs, Lv) :- named(G, Ns, H), named_all(Gs, Ns, [H | Hs], Lv);
    named([], _, []) :- !;
    named([I | Is], Ns, [N | Rest]) :- nth(Ns, I, N), named(Is, Ns, Rest);
end.
'''
FUZZY_CLUSTERING_NAME = 'OURS:fuzzy_clustering (RECONSTRUCTED-FROM-MANUAL)'

# Class ahp, INTERPOLATED (2026-12-26; owner decision 11 (a), "fixing each
# next stop the same way").  No held member defines it; its one sender is
# cliant.grape:191-201: with the AHP sub tree window open, `:new(#ahp,AHP),
# :ahp(AHP,ClassL,Sender,Input,Output,PRO,INS,OBJ)`, ClassL the forks' ids
# (get_fork_node_id/2), OBJ the cliant.  It is the AHP phase's loop over the
# forks, as get_rui.att, get_zoku.att and struct.eism are the others', and
# both of its sides are held:
#  - datamng.grape: command(get_ahp(N)) :238-245, get_predata(ahp(N))
#    :135-140, answered start(ahp(N,SNode,SArc,SMatrix)); the data
#    ahp(N,end) :498, whose data_end(ahp(N)) comes back when the party is
#    done; command(end_ahp(N)) :246-255, answered answer(end_ahp(N)); the
#    data ahp, end :492-494, which writes the priorities on the tree;
#  - ctl.grape:183-185: report data_end(ahp(N)) answered command(next_ahp);
#  - comp.comp:51 `:comp(Comp,OldData,Node,Party)`, the comparison of one
#    sub tree, its slots graph, graph_pro, sender, input and output read
#    there and set nowhere held; tool.comp:67 redraw_tree/3, sent by no
#    held class: the sub tree drawn in the AHP window;
#  - a message for the cliant itself goes on its queue, as douki/5 does
#    (get_rui.att:331-338).  start_pro(ahp(..)) does not empty that queue
#    (after_att/5, as the other phases' clauses do), so a kept message is
#    handled after the next phase that does (FINDING, HELD behaviour).
# The order of the messages INFERENCE (the other phases'); the body OURS.
AHP = '''
class ahp has
instance
    :ahp(A,Ids,Sender,Input,Output,Pro,Graph,Cliant) :-
        forks(Ids,Sender,Input,Output,Pro,Graph,Cliant),
        :send_data(Sender,ahp,end),!;
local
    forks([],_,_,_,_,_,_) :- !;
    forks([N|Ids],Sender,Input,Output,Pro,Graph,Cliant) :-
        :put_msg(Output,command(get_ahp(N))),
        :put_msg(Output,get_predata(ahp(N))),
        wait_for(start(ahp(N,Node,Arc,Matrix)),Input,Cliant),
        :redraw_tree(Graph,Node,Arc),
        compare(N,Matrix,Sender,Input,Output,Pro,Graph,Cliant),
        :send_data(Sender,ahp(N,end),end),
        wait_for(data_end(ahp(N)),Input,Cliant),
        :put_msg(Output,command(end_ahp(N))),
        wait_for(answer(end_ahp(N)),Input,Cliant),
        :send_report(Sender,data_end(ahp(N))),
        wait_for(command(next_ahp),Input,Cliant),!,
        forks(Ids,Sender,Input,Output,Pro,Graph,Cliant);

    compare(N,Matrix,Sender,Input,Output,Pro,Graph,Cliant) :-
        :new(#comp,Comp),
        :set_slot(Comp,graph,Graph),
        :set_slot(Comp,graph_pro,Pro),
        :set_slot(Comp,sender,Sender),
        :set_slot(Comp,input,Input),
        :set_slot(Comp,output,Output),
        melt(Cliant!party,Party),
        :comp(Comp,Matrix,N,Party),!;

    wait_for(Wanted,Input,Cliant) :-
        :get_msg(Input,Msg),
        waited(Msg,Wanted,Input,Cliant);
    waited(Wanted,Wanted,_,_) :- !;
    waited(Msg,Wanted,Input,Cliant) :-
        freeze(Msg,FMsg),
        :put(Cliant!queue,FMsg),
        wait_for(Wanted,Input,Cliant);
end.
'''
AHP_NAME = 'OURS:ahp (INTERPOLATED)'
# the GRAPE-local classes and their source names, in compile order
OURS_SOURCES = ((AVERAGE_TREE, AVERAGE_TREE_NAME), (FUZZY_CLUSTERING, FUZZY_CLUSTERING_NAME),
                (AHP, AHP_NAME))
# the names the held compile binds to them, not to SIMPOS
OURS_KNOWN = {'average_tree': PACKAGE + '##average_tree',
              'fuzzy_clustering': PACKAGE + '##fuzzy_clustering',
              'ahp': PACKAGE + '##ahp'}

_OURS = None


def ours_classes():
    """the GRAPE-local classes no held member defines (OURS_SOURCES),
    compiled into package user apart from the held 79 (compile_package)"""
    global _OURS
    if _OURS is None:
        import espc
        ts, _rep = compile_package()
        _OURS = []
        for text_, name in OURS_SOURCES:
            d, nerr = espc.parse_text(text_, name)
            assert not nerr, '%s: not parsed' % name
            out, failed = espc.compile_classes(d, PACKAGE, known={t.id.split('##')[1]: t.id for t in ts})
            assert not failed, failed
            _OURS += out
    return _OURS


# The Extended ISM's pools (2026-12-26): the held uti.eism and
# uniq_list.eism classes take the chained stand-ins for the SIMPOS natures
# they name, because the held code copies a list's own slots first and last
# (froms.eism:41, 385, trans.eism:121), which the shared list and set
# stand-ins do not have (psi/standin/chained_pool.esp).  OURS: the binding;
# {held class: {nature: stand-in}}.
POOL_NATURES = {'uti_list': {'list': 'chained_list'},
                'uti_set': {'set': 'chained_set'},
                'uniq_list': {'sorted_sequence': 'chained_sequence'}}
# comp_window's inside units are its font's cell (OURS: the binding; the
# stand-in's head has the held uses): a nature put first
ADDED_NATURES = {'comp_window': 'with_cell_units'}


def bind_pools(defs):
    for d in defs:
        for old, new in POOL_NATURES.get(d['name'], {}).items():
            assert ('', old) in d['natures'], '%s: nature %s moved' % (d['name'], old)
            d['natures'] = [('', new) if n == ('', old) else n for n in d['natures']]
        if d['name'] in ADDED_NATURES:
            d['natures'] = [('', ADDED_NATURES[d['name']])] + d['natures']


_COMPILED = None


def compile_package():
    """-> (templates, report)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[], replaced=[])
        defs = []
        for name in sources():
            d, nerr = espc.parse_text(text(name), name)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        last = {}
        for i, d in enumerate(defs):
            if d['kw'] == 'class':
                if d['name'] in last:
                    rep['replaced'].append('%s##%s' % (PACKAGE, d['name']))
                last[d['name']] = i
        defs = [d for i, d in enumerate(defs) if d['kw'] != 'class' or last[d['name']] == i]
        # #average_tree (datamng.grape:508) and #fuzzy_clustering
        # (tree.tree:67) name the GRAPE-local classes (ours_classes), not
        # SIMPOS's
        bind_pools(defs)
        ts, failed = espc.compile_classes(defs, PACKAGE, known=dict(OURS_KNOWN))
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


def login_com_text(held):
    """this session's login.com: install/login.com's define after the held
    last one, its GRAPE item after the second column's last (OURS places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


def f822_of(data):
    """The held 32-bit .font DATA (GRAPE's grape*.font; its layout as
    psi/kanji_font.py grape_glyphs decodes it, gap G9: 16 header words,
    w0/w3 strip A's rows and width, w9/w6 strip B's, w10/w8 strip C's;
    8-word records (code, x, y, w, h, bias, 0, 0), codes ascending; the
    strips, x counted across them) as an f822 font for the device model
    (winfb.Font).  OURS: a conversion of the layout only; the records and
    every glyph dot are the held file's.  The strips are stacked one band
    under another in the one f822 bitmap; a strip cut short in the file
    (grape_16's C) is padded with zeros.  Header words 1-3 and 13-16:
    the tallest glyph, the widest, bias 0 (OURS, as kanji_font.build's
    cell words)."""
    import struct
    w = struct.unpack('>%dI' % (len(data) // 4), data)
    recs, i, last = [], 16, -1
    while i + 8 <= len(w) and w[i] <= 0xffff and w[i] > last:
        recs.append(list(w[i:i + 8]))
        last = w[i]
        i += 8
    off, strips, band = i * 4, [], 0
    for xs, wid, h in ((0, w[3], w[0]), (w[3], w[6], w[9]), (w[3] + w[6], w[8], w[10])):
        stride = (wid + 15) // 16 * 2
        strips.append((xs, wid, h, off, stride, band))
        off += h * stride
        band += h
    width = max(1, max(st[1] for st in strips))
    wpr = (width + 15) // 16
    height = band
    rows = []
    for xs, wid, h, o, stride, _b in strips:
        for j in range(h):
            chunk = data[o + j * stride:o + (j + 1) * stride].ljust(stride, b'\0')
            v = int.from_bytes(chunk, 'big') if chunk else 0
            rows.append(v << (wpr * 16 - stride * 8))
    out = []
    for code, x, y, gw, gh, bias, _z0, _z1 in recs:
        for xs, wid, h, o, stride, b in strips:
            if xs <= x < xs + wid:
                out.append([code, x - xs, y + b, gw, gh, bias, 0, 0])
                break
    tall = max([r[4] for r in out] or [1])
    wide = max([r[3] for r in out] or [1])
    head = [0xf822, tall, tall, tall, len(out), width, height] + [0] * 6 + \
        [wide, tall, 0, wide] + [0] * 4
    bitmap = []
    for v in rows:
        bitmap += [(v >> (16 * (wpr - 1 - k))) & 0xffff for k in range(wpr)]
    words = head + [x for r in out for x in r] + bitmap
    return struct.pack('>%dH' % len(words), *words)


def place_font(m, name, data):
    """NAME placed in >sys>font with the bytes DATA, version 1 (INSTALL 2.1,
    HELD placement; the way psi/kanji_font.py install places its file)"""
    import kl0 as K
    import simpos_fs as FS
    import kanji_font as KF
    path = FS.FONT + '>' + name
    FS.PLACED[path] = data
    d = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    for part in FS.FONT.strip('>').split('>'):
        d = dict(KF._entries(m, d))[part]
    if name in dict(KF._entries(m, d)):
        return
    f = K.make_instance(m, 'simpos##binary_file')
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', len(data))
    m.set_slot(f, 'full_name', K.Str('%s.%d' % (path, 1)))
    m.set_slot(f, 'directory', d)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


def install(m):
    """INSTALL 2 on machine M"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    import windev
    # the owner's fonts rule (2026-12-12): a code the default font lacks
    # is drawn from kanji_16 scaled, not as a box (windev.fallback, opt-in
    # per device as KWIC's; psi/fonts/README.md): the matrix's confirm
    # menu title 本当ですか? (matrix.clu:38-43; its label_font(#grape_font!
    # font) is not taken by the temporary_menu stand-in, the font
    # sweep's), and the status band's kanji window names
    windev.device(m).fallback = True
    ts, rep = compile_package()
    ts = ts + ours_classes()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    # the create options font(F), label_font(F) of a standard_io_window
    # are its own fonts (TM-125 Table 1; g_menu_pro.ctl:17-25,
    # g_menu_par.ctl, window.net:106-114 give grape_16 so): the stand-in's
    # OURS switch, off for the other runs (psi/standin/
    # standard_io_window.esp font_option/2; owner rule "Fonts", 2026-12-12)
    import kl0 as K
    m.set_slot(K.ClassRef('simpos##standard_io_window'), 'font_options', K.Atom('on'))
    # a size(ch(C), ch(R)) in the default font counts font_13's printed
    # 13 x 19 cell (TM-125 p20), not test_11's: the meter's size
    # (input_mat.clu:23-46; owner decision 7, 2026-12-12; psi/standin/
    # basic_window.esp ch_cell/3)
    m.set_slot(K.ClassRef('simpos##basic_window'), 'font_13_cells', K.Atom('on'))
    # a menu made with no size grows to the items added after
    # (syncer.grape:68-77, the state window; basic_window.esp
    # regrow_menu/1, OURS switch)
    m.set_slot(K.ClassRef('simpos##basic_window'), 'menu_regrow', K.Atom('on'))
    # a pmacs_window sized in dots keeps its size under set_font/2 (the
    # input window 700 x 349, window.net:130; pmacs_window.esp
    # fitted_again/1, OURS switch, 2026-12-26)
    m.set_slot(K.ClassRef('simpos##pmacs_window'), 'font_refit', K.Atom('on'))
    # the right button is a window's input, mouse#r (draw.graph:531-541,
    # compare.comp:104; basic_window.esp right_click/3, OURS switch,
    # 2026-12-26)
    m.set_slot(K.ClassRef('simpos##basic_window'), 'right_button', K.Atom('on'))
    # draw_string with the op reset: reverse video for every run since the
    # window clean-up milestone (owner decision 10 (b), 2026-12-13;
    # window_pane.esp string_op/3); GRAPE's switch string_reset_opaque
    # (decision 6 (a), opaque) is gone
    for name in FONTS:
        place_font(m, name, f822_of(archive()['fuzclust/install/' + name]))


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'grape_item': (977, 637),
}
SESSION = [('me', ['click l 424 328', 'quiet', 'click l 424 328', 'quiet']),  # the cordinator menu's "me": select, then pick (OURS)
           ('new', ['click l 434 432', 'quiet', 'click l 434 432', 'quiet']),  # the problem menu's 新規 (new)
           ('problem', ['click l 700 450', 'quiet', ('text', 'lunch'), 'key enter', 'quiet']),  # a problem (OURS text)
           ('single', ['click l 434 450', 'quiet', 'click l 434 504', 'quiet'])]  # 参加者決定 (selected already): 単数 (single), 実行 (do_it)
# The one-PSI route the held code gives a party (2026-12-10): 複数 (multi),
# then in the participant menu this node's own item (decide_par.ctl
# set_menu_user/4's [] clause) and 実行 (do_it).  OURS clicks.
SELF = SESSION[:3] + [
    ('multi', ['click l 434 432', 'quiet', 'click l 434 504', 'quiet']),  # 複数 (multi), 実行
    ('own', ['click l 440 503', 'quiet']),       # the participant menu's "psi :" (on)
    ('do_it', ['click l 434 450', 'quiet']),     # its 実行 (do_it)
    ('object', ['click l 500 800', 'quiet', ('text', 'rice'), 'key enter', 'quiet']),  # the input window: an object (OURS text)
    # more objects (the held flow: get_obj.grape reads one a line until
    # `end`; OURS texts), so the similarity matrix has more than one row
    ('object2', ['click l 500 800', 'quiet', ('text', 'noodles'), 'key enter', 'quiet']),
    ('object3', ['click l 500 800', 'quiet', ('text', 'bread'), 'key enter', 'quiet']),
    # the message window names `end` (dispmsg.grape:21, HELD screen text);
    # get_obj.grape:62-65 then asks 以上でよろしいですか? (yes/no) (HELD)
    ('end', ['click l 500 800', 'quiet', ('text', 'end'), 'key enter', 'quiet']),
    ('yes', ['click l 500 800', 'quiet', ('text', 'yes'), 'key enter', 'quiet']),
    # the confirm menu's next state (cliant.grape:219-235, HELD menus):
    # クラスタリング, then the clustering menu's 類以度クラスタリング
    # (fuzzy) and the range menu's いいえ (no: fuzzy_clustering(20),
    # cliant.grape:245-266).  OURS clicks
    ('cluster', ['click l 575 270', 'quiet']),
    ('fuzzy', ['click l 575 270', 'quiet']),
    ('range', ['click l 630 288', 'quiet']),
    # the similarity matrix (matrix.clu:57-66, 102-136; README 1: "the
    # similarity value between objects ranged in 0.0 to 1.0", HELD): the
    # cell of rice and noodles (read_code/10's set element clause,
    # :182-235), the meter it opens (input_mat.clu:23-46, 53-83: its bar
    # 86-106 dots down, 600 dots for the range 20) clicked at half way,
    # 0.5 (x_data/4, :204-208), then its do_it (Y =< 65, X 450-540).
    # OURS clicks and value
    ('cell', ['click l 283 133', 'quiet']),
    ('similarity', ['click l 610 228', 'quiet']),
    ('meter_do_it', ['click l 785 177', 'quiet']),
    # (2026-12-12, past fuzzy_clustering) a second similarity, rice and
    # bread, 0.2: not above the last (input_mat.clu max_value, "it's too
    # large!!"), and the held data_check/8 fills noodles and bread with
    # the min (matrix.clu "new suiisei check"); the meter opens at the
    # mouse, its bar 0.2 along (x_data/4: 30 dots a step of 0.05).  OURS
    # clicks and value
    # the tree window was drawn since, so the matrix is no longer the
    # selected window: the first click selects it, the second is its
    # (coordinator.esp clicked/4, as for "me" above)
    ('cell2', ['click l 373 133', 'quiet', 'click l 373 133', 'quiet']),
    ('similarity2', ['click l 520 228', 'quiet']),
    ('meter_do_it2', ['click l 875 177', 'quiet']),
    # the matrix's 終了 (read_code/10's end clause, matrix.clu:166-180:
    # left click, Y < 30, X from Xw*(N+1)-30 to Xw*(N+1)), then its
    # confirm menu's yes.  OURS clicks
    ('matrix_end', ['click l 345 12', 'quiet', 'click l 345 12', 'quiet']),
    ('matrix_yes', ['click l 396 40', 'quiet']),
    # the confirm menu's next state, 類似属性 (similar attributes;
    # cliant.grape:219-235, HELD menus).  OURS click
    ('same_att', ['click l 575 270', 'quiet']),
]
# The whole session (2026-12-26, owner decision 11 (a)): SELF, then the
# phases README 1's flowchart names after the clustering: similar
# attributes, attributes, the Extended ISM, AHP and the objective decision
# tree, to 終了.  What to type and choose is what the held windows ask; no
# held screen shows an input, so the texts, the values and the clicks'
# places are OURS.  The first click on a window that is not selected only
# selects it, so some are sent twice.


def _c(x, y, n=1):
    return ['click l %d %d' % (x, y), 'quiet'] * n


def _say(*texts):
    out = _c(500, 800)              # the input window
    for t in texts:
        out += ([('text', t)] if t else []) + ['key enter', 'quiet']
    return out


CONFIRM = _c(575, 270)              # the confirm menu's first item, the next state
ISM_DO, ISM_END = _c(235, 562), _c(235, 598)     # the ISM command menu's 実行, 終了
WHOLE = SELF + [
    # get_rui.att: a similar attribute for each fork, the deepest first; an
    # empty line goes on
    ('same_1', _say('grain')), ('same_1_next', _say('')),
    ('same_2', _say('staple')), ('same_2_next', _say('')),
    ('same_yes', _say('yes')),
    # get_zoku.att: a concept that tells the children apart, the wanted
    # direction and its opposite
    ('att', CONFIRM),
    ('att_1', _say('price', 'cheap', 'dear')), ('att_1_next', _say('')),
    ('att_2', _say('health', 'light', 'heavy')),
    ('att_3', _say('quickness', 'fast', 'slow')),
    ('att_4', _say('speed', 'fast', 'slow')), ('att_2_next', _say('')),
    ('att_yes', _say('yes')),
    # struct.eism: 消す / 残す (a concept given twice: speed goes, quickness
    # stays), then the start and the end of a dependency (quickness to
    # health); the first fork has one concept, so its two steps are ended
    ('ism', CONFIRM),
    ('ism_1a', ISM_END), ('ism_1b', ISM_END * 2),
    ('ism_drop', _c(260, 469, 2) + _c(460, 451)), ('ism_drop_do', ISM_DO), ('ism_2a', ISM_END),
    ('ism_dep', _c(260, 451, 2) + _c(460, 432)), ('ism_dep_do', ISM_DO), ('ism_2b', ISM_END),
    # comp.comp's menu, 一対比較; a node: the left button shows its name,
    # another takes it (draw.graph:531-541); the table's cell (row 1, column
    # 2); the bar toward the first object (4 to 1); 終; 閉; the whole
    # party's weights; 終了
    ('ahp', CONFIRM),
    ('pair_1', _c(540, 331)), ('name_1', _c(313, 749)),
    ('table_1', ['click r 313 740', 'quiet']), ('bar_1', _c(300, 111, 2)),
    ('value_1', _c(355, 97)), ('weights_1', _c(538, 41)), ('close_1', _c(410, 12, 2)),
    ('all_weights', _c(540, 368, 2)), ('ahp_1_end', _c(520, 405)),
    # the second fork: quickness, the second object 4 to 1; its name has
    # more than 7 letters, so compare.comp set_menu/3 leaves it out and 終
    # stands further left
    ('pair_2', _c(540, 331)), ('table_2', _c(313, 808) + ['click r 313 808', 'quiet']),
    ('bar_2', _c(300, 111, 2)), ('value_2', _c(520, 97)), ('weights_2', _c(427, 41)),
    ('close_2', _c(410, 12, 2)),
    # the last fork done: write_priority/2, the objective decision tree
    ('decision', _c(520, 405)),
    # the confirm menu's next state, 終了
    ('end_all', CONFIRM),
]
ROUTES = {'single': SESSION, 'self': SELF, 'whole': WHOLE}


def script(upto=None, route='single'):
    """[(stage, lines)] of the session (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('grape', ['click l %d %d' % POS['grape_item'], 'quiet'])] + ROUTES[route]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None, route='single'):
    """Run the session (disc.run's form) by ROUTE (ROUTES).  -> (session,
    stop, {stage: frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, route):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m)
    frames = {}
    pending = list(marks)
    state = {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
            say('stage %s' % name)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        return None
    stop = sess.run(next_batch)
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    return sess, stop, frames


def loopback_ports(m):
    """the addresses with a mailbox in the OURS loopback (psi/standin/
    sdatagram.esp), the first opened first"""
    import kl0 as K
    try:
        t = m.get_slot(K.ClassRef('simpos##sdatagram'), 'mailboxes')
    except Exception:
        return []
    out = []
    while isinstance(t, K.Cons):
        a = K.deref(t.args[0])
        out.append(a.text if isinstance(a, K.Str) else str(a))
        t = K.deref(K.deref(t.args[1]).args[1])
    return out[::-1]


def decision(sess):
    """{fork id: [[child id, its weight in the fork], ...]}: what
    set_priority/3 (datamng.grape:520) kept in the average tree, from which
    write_priority/2 composes the objective decision tree ({} before AHP)"""
    import gc
    import kl0 as K
    m = sess.m

    def pairs(index):
        v = K.Var()
        got = [K.deref(v) for _ in m.solve_send(index, 'get_contents_with_key', [v, index])]
        t, out = got[0], []
        while isinstance(t, K.Cons):
            p = K.deref(t.args[0])
            out.append((K.deref(p.args[1]), K.deref(p.args[0])))
            t = K.deref(t.args[1])
        return out
    gc.unfreeze()
    for o in gc.get_objects():
        if type(o) is K.Instance and o.cid == PACKAGE + '##average_tree':
            index = m.get_slot(o, 'id_priority_list')
            if isinstance(index, K.Instance):
                return {str(i): [[k, round(w.value, 3)] for k, w in pairs(li)]
                        for i, li in sorted(pairs(index))}
    return {}


def where(sess):
    import disc
    return disc.where(sess)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'single'
        sess, stop, frames = run(upto, route)
        print('stop:', stop)
        if '--report' in argv:
            import json
            # the dots set on each stage's screen (the screens' drawn content)
            dots = {k: sum(bin(v).count('1') for v in rows) for k, rows in frames.items()}
            r = dict(stages=list(frames), where=where(sess), dots=dots,
                     ports=loopback_ports(sess.m), decision=decision(sess))
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            # the single route's screens are 1-6; the self route's own
            # stages follow them, from 7 (its first five are the same); the
            # whole route's own (past the self route's) are grape_N, from 27
            names = list(frames)
            own = names if route == 'single' else [n for n in names if n not in dict(script(None, 'single'))]
            stem, first = 'fuzclust', 1 if route == 'single' else 7
            if route == 'whole':
                own = [n for n in own if n not in dict(SELF)]
                stem, first = 'grape', 27
            for i, name in enumerate(own):
                tutorial.png(frames[name], os.path.join(out, '%s_%d_%s.png' % (stem, first + i, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused, %d replaced' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
            len(rep['replaced'])))
        for k in ('dropped', 'replaced'):
            for x in rep[k]:
                print(k, x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
