#!/usr/bin/env python3
"""The program the drawing-class generator writes (TM-785 ch. 3, PDF
p28-40).  PRINTED: the text is the manual's own example, class
graph_drawing, with the parts the sheet sets (p26-27) put in; read by eye
from the page images.  The face prints `_` with space around it and the
last long data lines folded at the page's edge: both normalised.

WHAT THE PRINTED PROGRAM DOES WRONG (found by running it, psi/readme/
drawing.md "Findings"):
  1. get_font/4's second clause ends `!,` then `;` (p37): not ESP; the
     comma is left out here in both forms;
  2. modify/6 for draw_filled_fan (p36) is draw_polygon's body, which
     takes argument 0 as a list of points: with a base other than 0 it
     fails, so the figure is silently not drawn;
  3. modify/6 for draw_characters (p36) gives adjusts/5 argument 2, the
     font's name, for the list of characters, argument 0: the same;
  4. there is no modify/6 clause for draw_filled_polygon, a figure the
     tool draws: never drawn.
text(..., printed=True) writes 2-4 as printed; the default writes them
repaired (OURS), so that no figure is lost.
"""
SAME = ('draw_line', 'draw_rectangle', 'draw_circle', 'draw_arc', 'draw_fan', 'draw_ellipse',
        'draw_elliptical_arc', 'draw_graph', 'draw_polygon', 'draw_filled_rectangle',
        'draw_filled_circle', 'draw_filled_ellipse', 'draw_filled_fan', 'draw_characters')

HEAD = """class {cls} has
{section}
% {what}属性スロット
  attribute
    base_x := {x},     % スロット値だけ図形全体をX方向に移動する。
    base_y := {y},     % スロット値だけ図形全体をY方向に移動する。
    font_bank          % フォントオブジェクトを保持する。
    ;

% {what}述語
% :get_window/2
%       ウインドウの初期化を行う。
%       第2引数が未定義変数の場合は、ウインドウ・オブジェクトの生成及
%     びカラー設定を行い、オブジェクトを返す。
%       第2引数にウインドウ・オブジェクトを指定した場合は、カラー設定
%     のみ行う。描画時のOperationにカラー番号を指定している場合は、図
%     形描画メソッド(:{name}/2)を呼ぶ前にカラー設定をしなければならない。

:get_window(Object,Window) :-
    get_window(Window)
    ;

% :{name}/2
%       ウインドウに図形を描画する。
%       第2引数は、ウインドウ・オブジェクトを指定する。
:{name}(Object,Window) :-
    draw(Window,Object!base_x,Object!base_y,Object)
    ;

% :reset_base/3
%       スロットbase_x、base_yを変更する。
:reset_base(Object,X,Y) :-
    Object!base_x := X,
    Object!base_y := Y
    ;

local

% ローカル述語
% get_window/1
%       ウインドウの初期化を行う。
%       第1引数が未定義変数の場合は、ローカル述語window_class/1,init
%     iation_parameter/1の情報に従ってウインドウを生成し、カラー設定
%     を行う。
%       第1引数にウインドウ・オブジェクトが指定されている場合は、その
%     ウインドウに対してカラー設定を行う。
get_window(Window) :-
    unbound(Window), !,
    window_class(Class),
    initiation_parameter(Init),
    :create(Class, Init, Window),
    set_color(Window)
    ;
get_window(Window) :-
    set_color(Window)
    ;

% window_class/1
window_class(Class) :-
    Class = #standard_window
    ;

% initiation_parameter/1
initiation_parameter(Init) :-
    Init = [
            size({w},{h})
           ]
    ;

% set_color/1, set_color/2
%       ローカル述語color_pairs_list/1の情報に従ってウインドウにカ
%     ラーを登録する。
set_color(Window) :-
    color_pairs_list(Color_pairs_list),
    set_color(Color_pairs_list, Window)
    ;
set_color([], Window) :- ! ;
set_color([{{Even_number,Colors}} | Color_pairs_list], Window) :-
    :set_color_pair(Window, Even_number, Colors),
    set_color(Color_pairs_list, Window)
    ;

% color_pairs_list/1
color_pairs_list(Color_pairs_list) :-
    Color_pairs_list =
     [{pairs}]
     ;

% draw/4
%       ローカル述語data/2に記述されている図形描画情報のX座標及びY座
%     標の値にそれぞれのベース値を足し込み、後戻り機能を利用して図形描
%     画を行なう。
draw(Window, Base_x, Base_y, Object) :-
    data(Method, Args),
    modify(Method, Base_x, Base_y, Args, Arguments, Object),
    :refute(Window, Method, Arguments),
    fail
    ;
draw(Window, Base_x, Base_y, Object) ;

% modify/6
%       各描画メソッド毎にX座標及びY座標の値にそれぞれのベース値を足
%     し込む。
"""

CLAUSE = """modify({method}, Base_x, Base_y,
                       Args, Arguments, Object) :- !,
{body}
    ;
"""

FIRST = """    stack_vector(Args, Length),
    new_stack_vector(Arguments, Length),
"""
XY = """    adjust(Base_x, 0, Args, Arguments),
    adjust(Base_y, 1, Args, Arguments),
"""
X2Y2 = """    adjust(Base_x, 2, Args, Arguments),
    adjust(Base_y, 3, Args, Arguments),
"""
COPY = '    copy_element(Length-1, Args, Arguments)'
POINTS = """    adjusts(Base_x, 0, 1, Args, Arguments0),
    adjusts(Base_y, 0, 2, Arguments0, Arguments)"""
CHARACTERS = """    adjusts(Base_x, {i}, 1, Args, Arguments0),
    adjusts(Base_y, {i}, 2, Arguments0, Arguments1),
    stack_vector(Args, Length),
    new_stack_vector(Arguments, Length),
    vector_element(Args,2,Font_name),
    get_font(Object!font_bank,Font_name,Font,Object),
    vector_element(Arguments,2,Font),
    copy_element(Length-1, Arguments1,Arguments)"""

TAIL = """
% get_font/4
%       フォントのパス名からフォント・オブジェクトを生成する。生成した
%     フォント・オブジェクトはフォント・バンク(クラスlist_indexのイ
%     ンスタンス)に保持しておく。
get_font(0, Font_name, Font, Object):- !,
    :create(#list_index, Font_bank),
    Object!font_bank := Font_bank,
    :create(#font, Font_name, Font),
    :add_at(Font_bank, Font, Font_name)
    ;
get_font(Font_bank, Font_name, Font, Object) :-
    :get_at(Font_bank, Font, Font_name), !
    ;
get_font(Font_bank, Font_name, Font, Object) :-
    :create(#font, Font_name, Font),
    :add_at(Font_bank, Font, Font_name)
    ;

% adjust/4
%       ソース引数ベクタArgsのPosition番目の要素にベース値Baseを足して、
%     引数ベクタArgumentsのPosition番目の要素とユニファイする。
%       ベース値が0の場合は何もしない。
adjust(0, Position, Args, Arguments) :- ! ;
adjust(Base, Position, Args, Arguments) :-
    vector_element(Args, Position, Current),
    New = Current + Base,
    vector_element(Arguments, Position, New)
    ;

% adjusts/5, adjusts/4
%       ソース引数ベクタArgsのPosition番目の要素であるPrologリストの各
%     要素(スタック・ベクタ)InfoのV_position番目の要素にベース値Ba
%     seを足し、引数ベクタArgumentsのV_position番目の要素とユニファ
%     イし、他要素をcopy_element/3によりArgumentsにコピーする。
adjusts(0, Info_position, V_position, Args, Arguments) :- ! ,
    Arguments = Args
    ;
adjusts(Base, Info_position, V_position, Args, Arguments) :-
    stack_vector(Args, Length),
    vector_element(Args, Info_position, Current_info),
    adjusts(Current_info, V_position, Base, New_info),
    new_stack_vector(Arguments, Length),
    vector_element(Arguments, Info_position, New_info),
    copy_element(Length-1, Args, Arguments)
    ;

adjusts([], Position, Base, []) :- ! ;
adjusts([Info | Rem], Position, Base, [New_info | New]) :-
    adjusts(Rem, Position, Base, New),
    stack_vector(Info, Length),
    new_stack_vector(New_info, Length),
    vector_element(Info, Position, Current),
    New_value = Current + Base,
    vector_element(New_info, Position, New_value),
    copy_element(Length-1, Info, New_info)
    ;

% copy_element/3
%       スタック・ベクタ(Source)の要素を別のスタック・ベクタ(Dest)
%     にコピーする。
%       コピーはユニフィケーションによって行い、未定義変数の要素にだけ
%     コピーする。
copy_element(Position, Source, Dest) :-
    Position < 0, !
    ;
copy_element(Position, Source, Dest) :-
    vector_element(Source, Position, Element),
    vector_element(Dest, Position, Element), !,
    copy_element(Position-1, Source, Dest)
    ;
copy_element(Position, Source, Dest) :-
    copy_element(Position-1, Source, Dest)
    ;

% data/2
%       描画メソッドのメソッド名と引数の情報を有する。
%       第1引数がメソッド名、第2引数がメソッドの引数情報を要素とする
%     スタック・ベクタ。
%       フォントはパス名を表す2バイト・ストリングで記述されている。
"""


def modify(method, printed):
    if method in ('draw_graph', 'draw_polygon', 'draw_filled_polygon') or \
            (method == 'draw_filled_fan' and printed):
        body = POINTS
    elif method == 'draw_characters':
        body = CHARACTERS.format(i=2 if printed else 0)
    else:
        body = FIRST + XY + (X2Y2 if method == 'draw_line' else '') + COPY
    return CLAUSE.format(method=method, body=body)


def element(v):
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return '[%s]' % ','.join('(%d,%d)' % p for p in v)
    return str(v)


def vector(fig):
    """a figure's argument vector as p40 prints it"""
    method, a = fig
    if method == 'draw_characters':
        cs = ','.join('{16#"%04X",%d,%d,%d,%d}' % tuple(c) for c in a[0])
        return '{[%s],%s,"%s"}' % (cs, a[1], a[2])
    return '{%s}' % ','.join(element(v) for v in a)


def data(figs):
    return ''.join('data(%s, %s) ;\n' % (f[0], vector(f)) for f in figs)


def pairs_text(pairs):
    """[(even, 0 or ((r,g,b),(r,g,b)))] as p31 prints color_pairs_list"""
    return ','.join('{%d,%s}' % (n, '0' if not c else '{{%d,%d,%d},{%d,%d,%d}}' % (c[0] + c[1]))
                    for n, c in pairs)


def text(cls, base, size, figs, pairs=((0, 0),), method='instance', name='draw', printed=False):
    """the program; METHOD `class` puts the slots and predicates in the
    class part (p27 (5); its form INTERPOLATED: only the instance form is
    printed)"""
    inst = method == 'instance'
    methods = [m for m in SAME]
    if not printed:
        methods.insert(methods.index('draw_filled_fan'), 'draw_filled_polygon')
    return (HEAD.format(cls=cls, section='\ninstance\n' if inst else '',
                        what='インスタンス' if inst else 'クラス', x=base[0], y=base[1],
                        w=size[0], h=size[1], name=name, pairs=pairs_text(pairs))
            + ''.join(modify(m, printed) for m in methods) + TAIL + data(figs) + '\nend.\n')
