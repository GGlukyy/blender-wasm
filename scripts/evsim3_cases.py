# Random evsim cases (EV_SEED=<n> [EV_N=100] scripts/evsim_win.sh): appended to evsim2_cases.py, whose helpers it uses. Each case = a scene + 12 random actions with
# real events (clicks, drags, G R S E I K ... with the mouse or numbers, menus, undo, view); the scene is compared after EVERY action ("s03 ..." lines), so the first
# line that differs names the action ("s03 do ..."). The same seed gives the same case on both sides.
import random
SEED3, N3 = int('@SEED@'), int('@N@')
_F, _vl = F, viewline
def big3(): return max(win().screen.areas, key=lambda a: a.width * a.height * (2 if a.type == 'VIEW_3D' else 1))
def F(x, y, t='VIEW_3D'):   # the area can have become another editor by now
    def f():
        a = big3() if t == 'VIEW_3D' else area(t); r = reg(a); return (int(r.x + r.width * x), int(r.y + r.height * y))
    return f
def viewline():
    if big3().type == 'VIEW_3D': _vl()
def corner(): return lambda: (big3().x + big3().width - 7, big3().y + big3().height - 7)
def edge(): return lambda: (big3().x + big3().width, big3().y + big3().height // 2)
def case3(seed):
    q = random.Random(seed); R1 = q.random; ch = q.choice
    kind = ch(['mesh'] * 9 + ['object'] * 6 + ['uv'] * 2 + ['curve', 'arm', 'pose', 'nodes', 'graph']) if SEED3 < 100 else ch(['sculpt', 'sculpt', 'wpaint', 'vpaint', 'tpaint', 'gpdraw', 'gpedit', 'seq', 'dope', 'outl', 'layout', 'layout'])   # seeds from 100: strokes, time, windows
    ax = ch(['TOP', 'TOP', 'TQ', 'FRONT']); persp = ax == 'TQ' and R1() < .7; smode = ch([(True, False, False), (False, True, False), (False, False, True), (True, False, False), (True, True, False)])
    shape = ch(['grid', 'grid', 'cube', 'sphere']) if ax == 'TOP' else ch(['cube', 'cube', 'sphere', 'two']); cuts = ch([0, 0, 1, 2]) if shape == 'cube' else 0
    if kind == 'mesh' and shape == 'two': shape = 'cube'
    def more():   # objects of other types around, some hidden behind others
        with ov():
            O.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=(1.5, 1, .5), radius=.7); O.object.modifier_add(type='SUBSURF'); O.object.empty_add(location=(-1.5, 1.2, 0)); O.object.light_add(type='POINT', location=(0, -1.8, 1)); O.curve.primitive_bezier_circle_add(location=(-1, -1.5, .3), radius=.6); O.object.select_all(action='DESELECT')
    b = {'mesh': base(ax, shape, 'EDIT', ch(['SELECT', 'DESELECT', 'DESELECT']), smode, persp, 8, cuts), 'object': base(ax, ch(['two', 'cube', 'none']), None, persp=persp), 'uv': uvs, 'curve': base('TOP', 'bez', 'EDIT'), 'arm': base('FRONT', 'arm', 'EDIT'), 'pose': rig, 'nodes': linked_nodes, 'graph': keys,
         'sculpt': SC, 'wpaint': base('FRONT', 'sphere', 'WEIGHT_PAINT'), 'vpaint': base('FRONT', 'sphere', 'VERTEX_PAINT'), 'tpaint': paint3d, 'gpdraw': base('FRONT', 'gp', 'PAINT_GREASE_PENCIL'), 'gpedit': gpstroke('EDIT'), 'seq': seqs, 'dope': dope, 'outl': base('FRONT', 'two'), 'layout': base('TQ', 'two')}[kind]
    A = {'uv': 'IMAGE_EDITOR', 'nodes': 'NODE_EDITOR', 'graph': 'GRAPH_EDITOR', 'seq': 'SEQUENCE_EDITOR', 'dope': 'DOPESHEET_EDITOR'}.get(kind, 'VIEW_3D')
    def build():
        b(); bpy.context.preferences.view.smooth_view = 0
        if kind in ('object', 'outl'): more()
    def pt():   # on an element of the 2 x 2 / 4 x 4 shapes (a bit beside it), or anywhere
        if kind == 'nodes' and R1() < .7:
            p, z = NX(ch(['Principled BSDF', 'Noise Texture', 'Material Output']), 30 + q.randrange(60), 10), F(.5, .5, A)
            def f():   # the node can be deleted or inside of a group by now
                try: return p()
                except KeyError: return z()
            return f
        if kind == 'uv': return V('IMAGE_EDITOR', q.randrange(9) / 8 + q.uniform(-.01, .01), q.randrange(9) / 8 + q.uniform(-.01, .01)) if R1() < .7 else F(q.uniform(.2, .8), q.uniform(.2, .8), A)
        if kind == 'seq' and R1() < .8: return V(A, q.randrange(1, 70), q.randrange(1, 4) + .5)
        if kind == 'dope' and R1() < .8: return lambda x=ch([1, 20, 40]), y=ch([-10, -10, -30, -50]): V(A, x, y)()
        if kind == 'outl' and R1() < .8: return outl(q.randrange(1, 8))
        if A != 'VIEW_3D': return F(q.uniform(.2, .8), q.uniform(.25, .8), A)
        if ax == 'TQ' or kind == 'layout' or R1() < .25: return F(q.uniform(.25, .75), q.uniform(.2, .8))
        x, y = (q.randrange(-8, 9) / 4 + q.uniform(-.04, .04) for _ in 'xy'); return P(x, y, 0) if ax == 'TOP' or kind == 'curve' else P(x, 0, y)
    near = lambda p, d=90: off(p, q.randrange(-d, d), q.randrange(-d, d)); num_ = lambda: ch([['PERIOD', 'FIVE'], ['ONE'], ['TWO'], ['MINUS', 'PERIOD', 'THREE'], ['PERIOD', 'TWO'], ['THREE', 'ZERO']])
    def end(p):   # confirm or cancel a tool that follows the mouse
        z = R1(); return M(p) + (C(p)[1:] if z < .6 else K('RET') if z < .85 else K('ESC') if z < .93 else C(p, b='RIGHTMOUSE')[1:])
    def modal(k, axes=True, wheel=False):
        def f():
            p = pt(); r = M(p) + K(k) + [None] * 2
            if axes and R1() < .4: r += K(ch(['X', 'Y', 'Z', 's.Z', 's.X']))
            if R1() < .35: return r + K(*num_()) + K('RET')
            p = near(p); r += M(p)
            if wheel or R1() < .1: r += W(q.randrange(2), 1 + q.randrange(3))
            return r + end(near(p))
        return f
    keys_ = lambda *k: lambda: M(pt()) + [x for j in k for x in K(j) + WAIT]
    menu = lambda k, opts: lambda: M(pt()) + K(k) + WAIT * 2 + K(ch(opts)) + WAIT
    click = lambda m='': lambda: C(pt(), m) + WAIT
    def box(m=''): return lambda: DR([pt(), pt()], m, n=8) + WAIT
    def loopcut(): p = pt(); p2 = near(p, 20); return M(p) + K('c.R') + WAIT + M(p2) + WAIT + W(1, q.randrange(4)) + C(p2)[1:] + (K('ESC') if R1() < .4 else M(near(p2, 60)) + K('RET'))
    def knife(): p = [pt() for _ in range(2 + q.randrange(3))]; return M(p[0]) + K('K') + WAIT + (K('C') if R1() < .15 else []) + [x for a in p for x in C(a) + [None]] + K('RET' if R1() < .85 else 'ESC') + WAIT
    def prop(): p = pt(); return M(p) + K('O', 'G') + M(near(p)) + W(q.randrange(2), 2) + end(near(p)) + K('O')
    def circle(): p = pt(); return M(p) + K('C') + W(q.randrange(2), 2) + DR_([p, pt()], ch(['', '', 's'])) + K('ESC')
    def lasso(): return DR([pt() for _ in range(5)], 'c', 'RIGHTMOUSE') + WAIT
    def orbit(): p = F(.5, .5); return DR_([p, near(p, 120)], ch(['', '', 's', 'c']), 'MIDDLEMOUSE') + PY(viewline)
    def snapmove(): p = pt(); return M(p) + K('s.TAB', 'G') + M(near(p)) + end(near(p)) + K('s.TAB')
    def vmenu(): k = K('c.V') + WAIT * 2 + K(ch(['S', 'V', 'C'])) + WAIT; return M(pt()) + [lambda x=x: x and act() and act().mode == 'EDIT' and x() for x in k]   # in Object Mode Ctrl+V pastes what an earlier case (or program) copied
    def ctx():   # P = Paste in Object Mode + Outliner: what an earlier case copied
        p = pt(); return C(p, b='RIGHTMOUSE') + WAIT * 2 + K(ch(['S', 'U', 'E', 'D', 'P' if kind == 'mesh' else 'H', 'M', 'ESC'])) + WAIT + K('ESC')
    view_ = [orbit, orbit, lambda: W(q.randrange(2), 2) + WAIT + PY(viewline), lambda: M(F(.5, .5)) + K(ch(['NUMPAD_1', 'NUMPAD_3', 'NUMPAD_7', 'NUMPAD_5', 'NUMPAD_4', 'NUMPAD_8', 'NUMPAD_PERIOD', 'HOME', 'c.NUMPAD_1'])) + WAIT * 2 + PY(viewline)]
    undo = [keys_('c.Z'), keys_('c.Z', 'c.Z'), keys_('c.Z', 'cs.Z'), keys_('cs.Z')]; sel = [click(), click(), click('s'), box(), box(), box('s'), box('c')]
    def stroke(m=''): return lambda: DR([F(q.uniform(.32, .68), q.uniform(.25, .75)) for _ in range(2 + q.randrange(3))], m, n=8) + WAIT
    def size(k='F'): return lambda: (lambda p: M(p) + K(k) + M(off(p, q.randrange(10, 80), 0)) + [None] + K('RET'))(F(.5, .5))
    paint = [stroke()] * 6 + [stroke('c'), stroke('s'), size(), size('s.F'), orbit, view_[2]]
    G = {'mesh': sel + [click('a'), click('sa'), click('ca'), click('c'), modal('G'), modal('G'), modal('R'), modal('S'), modal('E', 0), modal('E', 0), modal('I', 0), modal('I', 0), modal('c.B', 0, True), modal('cs.B', 0, True), modal('s.D'), modal('V', 0), modal('a.S', 0), modal('s.V', 0), modal('s.E', 0),
                loopcut, loopcut, knife, knife, prop, circle, lasso, snapmove, ctx, menu('X', ['V', 'E', 'F', 'O', 'D']), menu('X', ['V', 'E', 'F']), menu('M', ['C', 'B', 'S', 'P']), menu('c.E', ['S', 'U', 'B', 'P', 'M']), menu('c.F', ['T', 'P', 'S', 'I']), vmenu, menu('U', ['U', 'C', 'P']), menu('a.N', ['F', 'R', 'M']), menu('a.E', ['E', 'V', 'I', 'N']), menu('P', ['S', 'P']),
                keys_('F'), keys_('F'), keys_('J'), keys_('Y'), keys_('c.X'), keys_('L'), keys_('c.L'), keys_('c.I'), keys_('c.NUMPAD_PLUS'), keys_('c.NUMPAD_MINUS'), keys_('A'), keys_('A'), keys_('a.A'), keys_('ONE'), keys_('TWO'), keys_('THREE'), keys_('H'), keys_('a.H'), keys_('s.H'), keys_('s.N'), keys_('c.T'), keys_('a.J'), keys_('s.R'), keys_('s.R'), keys_('a.M'), keys_('TAB', 'TAB'), keys_('a.F'), keys_('sc.M')] + undo * 2 + view_,
         'object': sel * 2 + [modal('G'), modal('G'), modal('R'), modal('S'), modal('s.D'), modal('a.D'), lasso, circle, ctx, orbit, menu('X', ['D']), menu('s.A', ['M', 'C', 'L', 'E']), menu('c.A', ['A', 'L', 'R', 'S']), menu('c.P', ['O', 'K', 'V']), menu('a.P', ['C', 'K']), menu('c.L', ['O', 'M']), menu('PERIOD', ['ONE', 'THREE', 'FIVE', 'SEVEN']), menu('COMMA', ['ONE', 'TWO', 'FOUR']), menu('s.S', ['ONE', 'TWO', 'EIGHT', 'SIX']),
                keys_('A'), keys_('a.A'), keys_('c.I'), keys_('H'), keys_('s.H'), keys_('a.H'), keys_('c.J'), keys_('a.G'), keys_('a.R'), keys_('a.S'), keys_('c.ONE'), keys_('c.TWO'), keys_('SLASH'), keys_('TAB'), keys_('s.R'), keys_('I', 'RIGHT_ARROW'), keys_('s.C'), keys_('LEFT_BRACKET'), keys_('RIGHT_BRACKET'), snapmove, prop, lambda: C(pt(), 's', 'RIGHTMOUSE')] + undo * 2 + view_,
         'uv': sel + [click('a'), modal('G'), modal('G'), modal('R'), modal('S'), circle, prop, menu('U', ['U', 'C', 'P']), menu('M', ['C', 'B']), menu('s.W', ['X', 'Y', 'S']), keys_('A'), keys_('a.A'), keys_('L'), keys_('c.L'), keys_('c.I'), keys_('P'), keys_('a.P'), keys_('ONE'), keys_('TWO'), keys_('THREE'), keys_('FOUR'), keys_('H'), keys_('a.H'), keys_('V'), keys_('Y'), keys_('c.NUMPAD_PLUS')] + undo,
         'curve': sel + [modal('G'), modal('R'), modal('S'), modal('E'), modal('E'), modal('a.S', 0), modal('c.T', 0), modal('s.D'), menu('V', ['A', 'V', 'L', 'F']), menu('X', ['V', 'S', 'D']), keys_('A'), keys_('a.A'), keys_('a.C'), keys_('F'), keys_('L'), keys_('c.I'), keys_('H'), keys_('a.H'), keys_('Y'), lambda: C(pt(), 'c', 'RIGHTMOUSE') + WAIT, circle, prop] + undo + view_,
         'arm': sel + [modal('G'), modal('R'), modal('S'), modal('E'), modal('E'), modal('E'), modal('s.D'), modal('c.R', 0), menu('X', ['B', 'D']), menu('c.P', ['C', 'K']), menu('a.P', ['C', 'D']), menu('s.N', ['X', 'Z', 'V']), keys_('A'), keys_('a.A'), keys_('F'), keys_('L'), keys_('Y'), keys_('H'), keys_('a.H'), keys_('LEFT_BRACKET'), keys_('RIGHT_BRACKET'), keys_('c.I')] + undo + view_,
         'pose': sel + [modal('G'), modal('R'), modal('R'), modal('R'), modal('S'), keys_('a.G'), keys_('a.R'), keys_('a.S'), keys_('A'), keys_('a.A'), keys_('I', 'RIGHT_ARROW'), keys_('c.C', 'cs.V'), keys_('c.C', 'c.V'), keys_('H'), keys_('a.H'), keys_('LEFT_BRACKET'), keys_('RIGHT_BRACKET'), keys_('L'), keys_('c.I'), menu('s.G', ['C', 'P'])] + undo + view_,
         'nodes': sel + [modal('G'), modal('G'), modal('s.D'), modal('R', 0), modal('S'), keys_('X'), keys_('c.X'), keys_('M'), keys_('H'), keys_('F'), keys_('A'), keys_('a.A'), keys_('L'), keys_('s.L'), keys_('c.J'), keys_('c.G', 'TAB'), keys_('a.P'), lambda: DR([pt(), pt()], 'c', 'RIGHTMOUSE') + WAIT, lambda: W(q.randrange(2), 1) + WAIT] + undo,
         'graph': sel + [modal('G'), modal('G'), modal('S'), modal('R'), modal('s.D'), menu('T', ['L', 'B', 'C']), menu('V', ['V', 'A', 'F']), menu('s.E', ['C', 'L']), keys_('X'), keys_('A'), keys_('a.A'), keys_('HOME'), keys_('LEFT_ARROW'), keys_('UP_ARROW'), keys_('c.I'), lambda: C(pt(), 's', 'RIGHTMOUSE')] + undo,
         'sculpt': paint + [keys_(k) for k in ('X', 'C', 'G', 'K', 'S', 'M', 'I', 'P', 'L', 'V', 'c.I', 'a.M')] + [menu('A', ['ONE', 'TWO', 'THREE']), lambda: M(pt()) + K('B') + DR([pt(), pt()]) + WAIT],   # no undo: with simulated events desktop 5.3.1 dies there
         'wpaint': paint + [keys_('s.K'), keys_('c.I')] + undo * 2, 'vpaint': paint + [keys_('X'), keys_('c.X')] + undo * 2, 'tpaint': paint + [keys_('X')] + undo * 2, 'gpdraw': paint + undo * 2,
         'gpedit': sel * 2 + [modal('G'), modal('R'), modal('S'), modal('a.S', 0), modal('s.D'), circle, prop, menu('X', ['P', 'S', 'D']), keys_('A'), keys_('a.A'), keys_('L'), keys_('ONE'), keys_('TWO'), keys_('c.I'), keys_('F'), keys_('Y'), keys_('H'), keys_('a.H')] + undo + view_,
         'seq': sel * 2 + [modal('G', 0), modal('G', 0), modal('s.D', 0), modal('S', 0), keys_('K'), keys_('K'), keys_('s.K'), keys_('X'), keys_('H'), keys_('a.H'), keys_('A'), keys_('a.A'), keys_('c.G'), keys_('ca.G'), keys_('c.I'), keys_('PAGE_UP'), keys_('PAGE_DOWN'), keys_('LEFT_ARROW'), lambda: C(pt(), 's', 'RIGHTMOUSE'), lambda: DR([pt(), pt()]) + WAIT] + undo,
         'dope': sel * 2 + [modal('G', 0), modal('G', 0), modal('S', 0), modal('s.D', 0), menu('T', ['L', 'B', 'C']), menu('V', ['V', 'A', 'F']), menu('s.E', ['C', 'L']), menu('c.M', ['X']), keys_('X'), keys_('A'), keys_('a.A'), keys_('c.I'), keys_('LEFT_ARROW'), keys_('UP_ARROW'), keys_('M'), keys_('c.C', 'c.V'), lambda: C(pt(), 's', 'RIGHTMOUSE')] + undo,
         'outl': [click()] * 4 + [click('s'), click('c'), click('c'), box(), lambda: DD(pt(), pt()), lambda: DD(pt(), pt()), keys_('H'), keys_('a.H'), keys_('X'), keys_('A'), keys_('a.A'), keys_('c.I'), keys_('DOWN_ARROW'), keys_('UP_ARROW'), keys_('s.A'), keys_('PERIOD'), keys_('NUMPAD_MINUS'), ctx, lambda: (lambda p: C(p) + C(p)[1:] + K('Q', 'W', 'RET'))(pt())] + undo * 2,
         'layout': [orbit, click(), box(), modal('G'), keys_('N'), keys_('T'), keys_('c.SPACE'), keys_('c.SPACE'), keys_('ca.Q'), keys_('c.PAGE_DOWN'), keys_('c.PAGE_UP'), keys_('s.F3'), keys_('s.F5'), keys_('s.F9'), keys_('s.F10'), keys_('s.F11'), keys_('s.F12'), keys_('s.F6'), menu('Z', ['FOUR', 'SIX', 'EIGHT', 'TWO']), keys_('a.Z'), keys_('NUMPAD_0'), keys_('SLASH'),
                    lambda: DR_([corner(), off(corner(), -q.randrange(60, 300), -q.randrange(5, 200))], n=10) + WAIT * 2, lambda: DR_([edge(), off(edge(), q.randrange(-200, 60), 0)], n=10) + WAIT * 2, ctx] + undo + view_}[kind]
    ev_ = []
    if kind in ('uv', 'nodes', 'graph', 'seq', 'dope'): ev_ += PY({'uv': uview, 'nodes': nview, 'graph': gview, 'seq': sview, 'dope': dview}[kind]) + WAIT * 3
    def step(i, j): return PY(lambda: [out('EV', names[st['i']], 's%02d %s' % (i, l)) for l in ['do %d %s' % (j, kind)] + canon()])
    for i in range(12):
        j = q.randrange(len(G)); ev_ += G[j]() + WAIT + step(i, j)
        if R1() < .12: ev_ += K('ESC') + WAIT
    return build, ev_
CASES2 = {'r%d' % (SEED3 * 1000 + k): case3(SEED3 * 1000 + k) for k in range(N3)}
