"""Movimentos dos exercícios. Lido por `engine.py`.

Eixos: a pessoa olha para -Y, a esquerda dela é +X, Z é para cima, medidas em metros.
Cada movimento é uma função de t: 0 é a posição inicial e 1 o fim do movimento
(ou a fase de 0 a 1, nos exercícios alternados, marcados com `cycle`).
"""
DOWN, UP, FWD, BACK = V3(0, 0, -1), V3(0, 0, 1), V3(0, -1, 0), V3(0, 1, 0)
MOVES = {}


def move(slug, az, el=8, **kw):
    def deco(fn):
        MOVES[slug] = dict(pose=fn, az=az, el=el, **kw)
        return fn
    return deco


# ---- blocos de postura
def foot(s, x=0.13, y=-0.02, yaw=14, heel=0, z=0.0, pole=None):
    """Pé no chão (ou sobre algo em z). `heel` sobe o calcanhar girando na ponta do pé."""
    sx = SX[s]
    flip = V3(sx, 1, 1)
    r = rz(sx * (yaw - 8))
    ball = V3(sx * x, y, z) + r @ ((BALL - V3(ANK[0], ANK[1], 0)) * flip)
    rr = r @ rx(heel)
    a = math.radians(yaw)
    return dict(pos=ball + rr @ ((ANK - BALL) * flip), R=rr, ball=ball, toes=r if heel > 0 else None,
                pole=V3(sx * math.sin(a), -math.cos(a), 0.0) if pole is None else pole)


def body(hip=(0.0, None), pelvis=0.0, chest=None, head=None, x=0.0, feet=None):
    chest = pelvis if chest is None else chest
    head = chest * 0.4 if head is None else head
    Rp = rx(pelvis)
    y, z = hip
    hc = V3(x, y, HIP[2] - 0.004 if z is None else z)
    P = dict(Rp=Rp, Rc=rx(chest), Rh=rx(head), p=hc - Rp @ (V3(0, HIP[1], HIP[2]) - ROOT))
    P["foot"] = feet or {s: foot(s) for s in "LR"}
    P["hand"] = {s: dict(up=(SX[s] * 0.12, 0, -1), fore=(SX[s] * 0.05, -0.1, -1), axis=FWD) for s in "LR"}
    P["gear"] = lambda g, at: None
    return P


def look(P):
    """Resolve a postura para saber onde ficaram ombros, cabeça e quadril."""
    solve(P)
    return P["at"]


def shift(P, key, target):
    """Move o corpo inteiro para que o ponto `key` fique em `target` (None mantém a coordenada)."""
    at = look(P)[key]
    P["p"] = P["p"] + V3(*[0 if v is None else v - at[i] for i, v in enumerate(target)])
    return look(P)


neutral = lambda f: V3(0, f[2], -f[1])
down_fwd = lambda deg, sx=0, out=0.0: V3(sx * out, -math.sin(math.radians(deg)), -math.cos(math.radians(deg)))
bump = lambda u: math.sin(math.pi * u) ** 2 if 0 <= u <= 1 else 0.0
grips = lambda at: (at["gripL"] + at["gripR"]) / 2


def dumbbells(g, at):
    for s in "LR":
        g.dumbbell(at["grip" + s], at["axis" + s])


def hang(at, s, y=None, x=None, reach=0.6):
    """Braço pendurado, quase estendido, a partir do ombro."""
    sh = at["sho" + s]
    y = sh[1] if y is None else y
    x = sh[0] + SX[s] * 0.02 if x is None else SX[s] * x
    return V3(x, y, sh[2] - math.sqrt(max(reach ** 2 - (y - sh[1]) ** 2 - (x - sh[0]) ** 2, 0.01)))


def rope(g, at, pulley, lead=0.2):
    m = grips(at)
    d = nrm(np.asarray(pulley, float) - m)
    knot = m + d * lead
    for s in "LR":
        tip = at["grip" + s] - nrm(knot - at["grip" + s]) * 0.09
        g.rod(tip, knot, 0.012, "rope")
        g.disc(tip, knot - tip, 0.02, 0.03, "iron", 0.004)
    g.cable(knot, pulley)


def seat_machine(g, hip, lean=-10.0, tall=0.72):
    """Assento e encosto comuns às máquinas em que se senta."""
    y, z = hip
    top = z - 0.105
    g.box((0, y - 0.10, top - 0.035), (0.38, 0.46, 0.07), bevel=0.025)
    R = rx(lean)
    g.box(V3(0, y, z) + R @ V3(0, 0.145, tall / 2 - 0.02), (0.32, 0.07, tall), R, bevel=0.025)
    g.beam((0, y, top - 0.07), (0, y, 0.03), 0.07)
    g.box((0, y, 0.02), (0.5, 0.5, 0.04), mat="frame", bevel=0.01)


# ------------------------------------------------------------------ pernas
def squat(t, depth=0.43, lean=36, stance=0.20, yaw=24, over=-0.06, key="chest"):
    pit = 4 + (lean - 4) * t
    P = body((0, HIP[2] - 0.012 - depth * t), pit + 3 * t, pit, pit * 0.35,
             feet={s: foot(s, stance, 0.03, yaw) for s in "LR"})
    shift(P, key, (None, mix(0.04, over + 0.02, t), None))
    return P


@move("bodyweight-squat", 50)
def _(t):
    P = squat(t, lean=40, over=-0.09)
    a = 12 + 74 * t
    for s in "LR":
        P["hand"][s] = dict(up=down_fwd(a, SX[s], 0.12 * (1 - t)), fore=down_fwd(a + 4, SX[s], -0.05), axis=(-SX[s], 0, 0),
                            curl=(10, 10, 6))
    return P


@move("goblet-squat", 48)
def _(t):
    P = squat(t, lean=25, over=-0.02)
    at = look(P)
    c = at["chest"] + P["Rc"] @ V3(0, -0.30, 0.02)
    for s in "LR":
        P["hand"][s] = dict(pos=c + P["Rc"] @ V3(SX[s] * 0.055, 0, 0.045), axis=P["Rc"] @ BACK, fingers=P["Rc"] @ V3(0, -0.15, 1),
                            pole=P["Rc"] @ V3(SX[s] * 0.45, 0, -1), curl=(18, 24, 14))
    P["gear"] = lambda g, at: g.dumbbell(c, P["Rc"] @ UP)
    return P


@move("barbell-squat", 50)
def _(t):
    P = squat(t, lean=38)
    on_back = V3(0, hd("spine01")[1] + 0.125, SHO[2] + 0.005) - hd("spine01")
    b = look(P)["chest"] + P["Rc"] @ on_back
    y = mix(0.075, -0.09, min(1, t * 1.6))
    P["p"][1] += y - b[1]
    b[1] = y
    for s in "LR":
        P["hand"][s] = dict(pos=b + V3(SX[s] * 0.38, 0, 0), axis=(-SX[s], 0, 0), fingers=P["Rc"] @ V3(0, 0.25, 1),
                            pole=P["Rc"] @ V3(SX[s] * 0.25, 0.5, -1), clav=4, prot=-12)
    P["gear"] = lambda g, at: g.barbell(b, plate=0.215)
    return P


def hinge(t, grip_x, axis, pit=80, knee=0.07):
    P = body((0.01 + 0.27 * t, HIP[2] - 0.012 - knee * t), pit * t + 2, (pit - 4) * t + 1, (pit - 28) * t,
             feet={s: foot(s, 0.13, 0.0, 10) for s in "LR"})
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=-0.185 + 0.03 * t, x=grip_x), axis=axis(s), pole=(SX[s] * 0.4, 1, 0), clav=0)
    return P


@move("stiff-legged-dumbbell-deadlift", 112)
def _(t):
    P = hinge(t, 0.19, lambda s: V3(-SX[s], 0, 0))
    P["gear"] = dumbbells
    return P


@move("romanian-deadlift", 112)
def _(t):
    P = hinge(t, 0.25, lambda s: V3(-SX[s], 0, 0))
    P["gear"] = lambda g, at: g.barbell(grips(at), plate=0.2)
    return P


def carry(P):
    for s in "LR":
        P["hand"][s] = dict(up=(SX[s] * 0.2, 0.02, -1), fore=(SX[s] * 0.02, -0.06, -1), axis=FWD)
    P["gear"] = dumbbells
    return P


@move("split-squat-with-dumbbells", 62)
def _(t):
    P = body((0.0, 0.80 - 0.28 * t), 4, 3, 0, feet=dict(L=foot("L", 0.11, -0.36, 8), R=foot("R", 0.11, 0.36, 4, 38 + 22 * t)))
    return carry(P)


def lunge_step(t):
    lift = 0.10 * math.sin(math.pi * min(t / 0.55, 1))
    go = smooth(t, 0.0, 0.62)
    low = smooth(t, 0.25, 1.0)
    return body((-0.36 * go, HIP[2] - 0.012 - 0.385 * low), 4 * low, 4 * low, 0,
                feet=dict(L=foot("L", 0.11, -0.02 - 0.72 * go, 8, z=lift), R=foot("R", 0.11, -0.02, 6, 62 * low)))


@move("dumbbell-lunges", 62)
def _(t):
    return carry(lunge_step(t))


@move("bodyweight-walking-lunge", 62, cycle=16)
def _(u):
    first = u < 0.5
    k = (u * 2) % 1.0
    e = k * k * (3 - 2 * k)
    stance, swing = ("L", "R") if first else ("R", "L")
    rise = math.sin(math.pi * e)
    feet = {stance: foot(stance, 0.11, -0.37 + 0.74 * e, 8, 60 * smooth(e, 0.55, 1.0)),
            swing: foot(swing, 0.11, 0.37 - 0.74 * e, 8, 60 * (1 - smooth(e, 0.35, 0.8)), 0.13 * rise)}
    P = body((0.0, 0.535 + 0.355 * rise), 4, 4, 0, feet=feet)
    for s in "LR":
        P["hand"][s] = dict(pos=look(P)["hip"] + V3(SX[s] * 0.175, -0.04, 0.10), axis=nrm(V3(-SX[s] * 0.2, -0.75, 0.5)),
                            fingers=(-SX[s] * 0.35, -0.7, -0.6), pole=(SX[s], 0.5, 0), curl=(14, 20, 12))
    return P


@move("single-leg-glute-bridge", 78, 12)
def _(t):
    th = 27 * t
    P = body((0, 0.3), -90 - th, -90 - th * 0.75, -88)
    at = shift(P, "chest", (None, 0.30, 0.100 + 0.01 * t))
    h = at["hip"]
    up = nrm(V3(0, -0.62, 0.78))
    P["foot"] = dict(L=foot("L", 0.12, -0.53, 6, pole=V3(0, -0.4, 1)), R=dict(up=up, fore=nrm(up + V3(0, -0.06, 0)), plantar=0))
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.40, at["shoL"][1] - 0.46, 0.048), axis=(-SX[s], 0, 0), fingers=FWD, pole=(SX[s], 0, 0.3),
                            flat=True, clav=0)
    return P


@move("barbell-hip-thrust", 66, 12)
def _(t):
    P = body((0, 0.3), -48 - 44 * t, -52 - 34 * t, -48 - 14 * t)
    at = shift(P, "chest", (None, 0.03, 0.50))
    P["foot"] = {s: foot(s, 0.17, -0.80, 14, pole=V3(SX[s] * 0.25, -0.2, 1)) for s in "LR"}
    b = at["hip"] + P["Rp"] @ V3(0, -0.165, 0.045)
    for s in "LR":
        P["hand"][s] = dict(pos=b + V3(SX[s] * 0.34, 0, 0), axis=(-SX[s], 0, 0), pole=(SX[s], 0.6, 0.2), clav=0)

    def gear(g, at):
        g.box((0, 0.23, 0.40), (1.0, 0.30, 0.08), bevel=0.03)
        for sx in (-0.4, 0.4):
            g.beam((sx, 0.23, 0.02), (sx, 0.23, 0.36), 0.05)
            g.box((sx, 0.23, 0.02), (0.06, 0.42, 0.04), mat="frame")
        g.barbell(b, plate=0.2)
        g.disc(b, (1, 0, 0), 0.045, 0.34, "pad", 0.01)
    P["gear"] = gear
    return P


@move("leg-press", 66, 12)
def _(t):
    d, u = nrm(V3(0, -1, 1)), nrm(V3(0, 1, 1))
    hip = V3(0, 0.0, 0.40)
    P = body(hip[1:], -62, -50, -34)
    dist = 0.845 - 0.36 * t
    c = hip + d * dist + u * 0.05
    for s in "LR":
        P["foot"][s] = dict(pos=c + V3(SX[s] * 0.14, 0, 0), R=rz(0) @ rx(-135) @ rz(SX[s] * 4), pole=V3(SX[s] * 0.35, 0.7, 0.7))
        P["hand"][s] = dict(pos=(SX[s] * 0.31, -0.03, 0.36), axis=nrm(V3(0, -1, 0.4)), pole=(SX[s], 0.7, 0), clav=0)

    def gear(g, at):
        plat = c + d * 0.105 + u * 0.09
        R = np.stack([V3(1, 0, 0), u, np.cross(V3(1, 0, 0), u)], 1)
        g.box(plat, (0.56, 0.44, 0.04), R, "step", 0.01)
        for sx in (-1, 1):
            g.beam(V3(sx * 0.36, -0.12, 0.10), V3(sx * 0.36, -0.12, 0.10) + d * 1.32, 0.05)
            g.beam(V3(sx * 0.36, -0.12, 0.10) + d * 1.30, (sx * 0.36, -1.05, 0.03), 0.045)
            g.box((sx * 0.36, -0.45, 0.025), (0.06, 1.35, 0.05), mat="frame")
            g.rod(plat + V3(sx * 0.27, 0, 0) + d * 0.05, plat + V3(sx * 0.58, 0, 0) + d * 0.05, 0.02)
            for k in range(2):
                g.disc(plat + V3(sx * (0.44 + k * 0.045), 0, 0) + d * 0.05, (1, 0, 0), 0.19, 0.038)
            g.rod((sx * 0.31, 0.03, 0.34), (sx * 0.31, -0.10, 0.39), 0.014)
            g.beam((sx * 0.31, 0.03, 0.34), (sx * 0.31, 0.03, 0.05), 0.03)
        Rb = rx(-52)
        g.box(hip + Rb @ V3(0, 0.145, 0.36), (0.36, 0.07, 0.80), Rb, bevel=0.025)
        g.box(hip + V3(0, -0.02, -0.145), (0.40, 0.34, 0.07), rx(18), bevel=0.025)
        g.beam((0, 0.0, 0.22), (0, 0.0, 0.03), 0.07)
        g.beam(hip + Rb @ V3(0, 0.18, 0.55), (0, 0.55, 0.03), 0.06)
        g.box((0, 0.28, 0.025), (0.5, 0.7, 0.05), mat="frame")
    P["gear"] = gear
    return P


def leg_lever(P, hip, shin, side, thigh_pad):
    """Extensora e flexora sentada: alavanca que gira junto com o joelho."""
    f = nrm(shin)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(0, -1, 0.02)), fore=f, plantar=-4)
        P["hand"][s] = dict(pos=(SX[s] * 0.25, hip[0] - 0.02, hip[1] - 0.10), axis=FWD, pole=(SX[s], 1, 0), clav=0)
    n = V3(0, -f[2], f[1]) * side

    def gear(g, at):
        seat_machine(g, hip, -12)
        kn, an = (at["kneeL"] + at["kneeR"]) / 2, (at["ankleL"] + at["ankleR"]) / 2
        c = an - f * 0.05 + n * 0.095
        g.disc(c, (1, 0, 0), 0.055, 0.46, "pad", 0.012)
        for sx in (-0.29,):
            g.disc(kn + V3(sx, 0, 0), (1, 0, 0), 0.06, 0.05, "frame", 0.006)
            g.beam(kn + V3(sx, 0, 0), c + V3(sx, 0, 0), 0.04)
            g.rod(c + V3(sx, 0, 0), c, 0.016)
            g.beam(kn + V3(sx, 0, 0), (sx, hip[0] - 0.12, 0.05), 0.05)
        for sx in (-1, 1):
            g.rod((sx * 0.25, hip[0] + 0.05, hip[1] - 0.10), (sx * 0.25, hip[0] - 0.09, hip[1] - 0.10), 0.014)
            g.rod((sx * 0.25, hip[0] + 0.05, hip[1] - 0.10), (sx * 0.12, hip[0] + 0.05, hip[1] - 0.13), 0.014)
        if thigh_pad:
            tp = kn + V3(0, 0.13, 0.115)
            g.disc(tp, (1, 0, 0), 0.05, 0.44, "pad", 0.012)
            g.rod(tp, tp + V3(-0.29, 0, 0), 0.014)
            g.beam(tp + V3(-0.29, 0, 0), kn + V3(-0.29, 0.02, 0), 0.035)
    P["gear"] = gear
    return P


@move("seated-leg-curl", 62, 10)
def _(t):
    hip = (0.2, 0.66)
    a = 82 - 100 * t
    return leg_lever(body(hip, -13, -10, -2), hip, down_fwd(a), 1, True)


@move("leg-extensions", 58, 10)
def _(t):
    hip = (0.2, 0.66)
    return leg_lever(body(hip, -13, -10, -2), hip, down_fwd(-8 + 94 * t), -1, False)


@move("lying-leg-curls", 122, 16)
def _(t):
    top = 0.56
    P = body((0.05, top + 0.125), 86, 88, 62)
    at = look(P)
    a = math.radians(4 + 112 * t)
    f = V3(0, math.cos(a), math.sin(a))
    n = V3(0, -f[2], f[1])
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(0, 1, -0.05)), fore=f, plantar=18)
        P["hand"][s] = dict(pos=(SX[s] * 0.21, at["shoL"][1] - 0.17, top - 0.16), axis=nrm(V3(-SX[s], 0, 0)),
                            pole=(SX[s], 0.2, 0.2), clav=0)

    def gear(g, at):
        y1 = at["kneeL"][1] - 0.07
        y0 = at["shoL"][1] - 0.02
        g.box((0, (y0 + y1) / 2, top - 0.035), (0.34, y1 - y0, 0.07), bevel=0.025)
        for y in (y0 + 0.12, y1 - 0.12):
            g.beam((0, y, 0.03), (0, y, top - 0.06), 0.06)
            g.box((0, y, 0.02), (0.5, 0.07, 0.04), mat="frame")
        g.beam((0, y0 + 0.12, 0.16), (0, y1 - 0.12, 0.16), 0.05)
        g.rod((-0.29, at["gripL"][1], top - 0.16), (0.29, at["gripL"][1], top - 0.16), 0.014)
        g.beam((0, at["gripL"][1], top - 0.16), (0, y0 + 0.12, top - 0.16), 0.035)
        kn, an = (at["kneeL"] + at["kneeR"]) / 2, (at["ankleL"] + at["ankleR"]) / 2
        c = an - f * 0.05 + n * 0.095
        g.disc(c, (1, 0, 0), 0.055, 0.46, "pad", 0.012)
        k = kn + V3(-0.29, 0, 0)
        g.disc(k, (1, 0, 0), 0.06, 0.05, "frame", 0.006)
        g.beam(k, c + V3(-0.29, 0, 0), 0.04)
        g.rod(c + V3(-0.29, 0, 0), c, 0.016)
        g.beam(k, (-0.29, y1 - 0.12, 0.04), 0.05)
    P["gear"] = gear
    return P


@move("standing-calf-raises", 128, 10)
def _(t):
    step = 0.13
    ft = {s: foot(s, 0.11, -0.02, 6, -17 + 55 * t, step) for s in "LR"}
    a = (ft["L"]["pos"] + ft["R"]["pos"]) / 2
    P = body((a[1] + 0.02, a[2] + 0.855), 2, 1, 0, feet=ft)
    at = look(P)
    pads = {s: at["sho" + s] + V3(-SX[s] * 0.045, 0.0, 0.10) for s in "LR"}
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * 0.02, -0.24, 0.03), axis=UP, pole=(SX[s] * 0.6, 0.2, -1), clav=2)

    def gear(g, at):
        g.box((0, -0.24, step / 2), (0.56, 0.24, step), mat="step")
        g.box((0, -0.38, 0.03), (0.56, 0.7, 0.05), mat="frame")
        top = pads["L"][2]
        for s in "LR":
            g.box(pads[s] + V3(0, -0.02, 0.01), (0.11, 0.26, 0.07), mat="pad", bevel=0.025)
            x = pads[s][0]
            g.beam(pads[s] + V3(0, 0.02, 0.055), (x, -0.62, top - 0.04), 0.045)
            g.rod(at["grip" + s] - V3(0, 0, 0.07), (at["grip" + s][0], at["grip" + s][1], top + 0.03), 0.014)
            g.rod((at["grip" + s][0], at["grip" + s][1], top + 0.02), (x, at["grip" + s][1], top + 0.02), 0.014)
        for sx in (-0.2, 0.2):
            g.beam((sx, -0.68, 0.03), (sx, -0.68, 1.85), 0.055)
        g.beam((-0.2, -0.68, 1.85), (0.2, -0.68, 1.85), 0.055)
        g.box((0, -0.64, top - 0.04), (0.42, 0.07, 0.10), mat="frame")
        for i in range(8):
            g.box((0, -0.68, 0.10 + 0.05 * i), (0.26, 0.12, 0.044), mat="iron", bevel=0.005)
    P["gear"] = gear
    return P


@move("seated-calf-raise", 58, 10)
def _(t):
    step, hip = 0.11, (0.36, 0.60)
    ft = {s: foot(s, 0.11, -0.10, 4, -14 + 42 * t, step, pole=V3(SX[s] * 0.05, -0.6, 1)) for s in "LR"}
    P = body(hip, 3, 2, 4, feet=ft)
    at = look(P)
    kn = (at["kneeL"] + at["kneeR"]) / 2
    pad = kn + V3(0, 0.07, 0.115)
    for s in "LR":
        P["hand"][s] = dict(pos=pad + V3(SX[s] * 0.10, -0.03, 0.12), axis=(-SX[s], 0, 0), pole=(SX[s], 0.6, -0.4), clav=0)

    def gear(g, at):
        g.box((0, hip[0] + 0.02, hip[1] - 0.14), (0.36, 0.34, 0.07), bevel=0.025)
        g.beam((0, hip[0] + 0.02, hip[1] - 0.17), (0, hip[0] + 0.02, 0.03), 0.07)
        g.box((0, -0.32, step / 2 + 0.005), (0.50, 0.24, step), mat="step")
        g.box((0, 0.02, 0.025), (0.12, 0.95, 0.05), mat="frame")
        g.box((0, hip[0] + 0.06, 0.025), (0.5, 0.08, 0.05), mat="frame")
        g.box(pad, (0.42, 0.15, 0.09), bevel=0.03)
        g.rod(pad + V3(-0.17, -0.03, 0.12), pad + V3(0.17, -0.03, 0.12), 0.014)
        g.beam(pad + V3(0, -0.03, 0.03), pad + V3(0, -0.03, 0.12), 0.03)
        piv = V3(0, -0.62, 0.40)
        g.beam(pad + V3(0, -0.05, 0.02), piv, 0.05)
        g.beam(piv, (0, -0.50, 0.03), 0.06)
        g.disc(pad + V3(0, -0.28, 0.0), (1, 0, 0), 0.125, 0.03)
        for sx in (-1, 1):
            g.disc(pad + V3(sx * 0.06, -0.28, -0.0), (1, 0, 0), 0.125, 0.035)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ peito
def supine(top=0.44, y=0.0, arch=2):
    P = body((y, top + 0.10), -87, -90 - arch, -88)
    P["foot"] = {s: foot(s, 0.27, y - 0.45, 18, pole=V3(SX[s] * 0.35, -0.5, 1)) for s in "LR"}
    return P


def press_hands(P, at, low, high, t, axis=lambda s: V3(-SX[s], 0, 0), pole=lambda s: V3(SX[s], -0.6, -0.7)):
    """t=0 braços estendidos, t=1 embaixo. Pontos relativos ao ombro, com X medido para fora."""
    for s in "LR":
        r = mix(high, low, t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=axis(s), pole=pole(s), clav=-4, prot=-8)


@move("barbell-bench-press-medium-grip", 60, 20)
def _(t):
    P = supine()
    at = look(P)
    press_hands(P, at, (0.20, -0.13, 0.17), (0.20, -0.01, 0.555), t)
    P["gear"] = lambda g, at: (g.bench(-0.12, 1.02), g.barbell(grips(at)))
    return P


@move("dumbbell-bench-press", 58, 20)
def _(t):
    P = supine()
    at = look(P)
    press_hands(P, at, (0.24, -0.10, 0.16), (0.0, 0.0, 0.59), t)
    P["gear"] = lambda g, at: (g.bench(-0.12, 1.02), dumbbells(g, at))
    return P


@move("incline-dumbbell-press", 56, 12)
def _(t):
    top = 0.46
    P = body((0, top + 0.10), -58, -56, -50)
    P["foot"] = {s: foot(s, 0.25, -0.46, 18, pole=V3(SX[s] * 0.35, -0.7, 1)) for s in "LR"}
    at = look(P)
    press_hands(P, at, (0.25, -0.24, 0.03), (0.0, -0.06, 0.59), t, pole=lambda s: V3(SX[s], -0.2, -0.9))
    P["gear"] = lambda g, at: (g.bench(-0.25, 0.08, top, back=(35, 0.80)), dumbbells(g, at))
    return P


@move("leverage-chest-press", 48, 12)
def _(t):
    hip = (0.25, 0.62)
    P = body(hip, -12, -10, -4)
    P["foot"] = {s: foot(s, 0.17, -0.18, 14) for s in "LR"}
    at = look(P)
    for s in "LR":
        r = mix((0.12, -0.17, -0.10), (0.02, -0.575, -0.05), t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=(-SX[s], 0, 0), pole=(SX[s], 0.4, -0.45), clav=-3, prot=-8 + 10 * t)

    def gear(g, at):
        seat_machine(g, hip, -11, 0.80)
        for s in "LR":
            sx = SX[s]
            h = at["grip" + s]
            out = h + V3(sx * 0.12, 0, 0)
            piv = V3(sx * 0.42, 0.42, 1.72)
            g.rod(h - V3(sx * 0.06, 0, 0), out, 0.017, "iron")
            elbow = V3(sx * 0.42, out[1] + 0.10, 1.22)
            g.beam(piv, elbow, 0.05)
            g.beam(elbow, out, 0.045)
            g.beam(piv, (sx * 0.42, 0.55, 0.03), 0.06)
            g.disc(mix(piv, elbow, 0.35) + V3(sx * 0.06, 0, 0), (1, 0, 0), 0.14, 0.04)
            g.box((sx * 0.42, 0.42, 0.025), (0.07, 0.6, 0.05), mat="frame")
        g.beam((-0.42, 0.42, 1.72), (0.42, 0.42, 1.72), 0.055)
        g.beam((-0.42, 0.55, 0.05), (0.42, 0.55, 0.05), 0.05)
    P["gear"] = gear
    return P


@move("cable-crossover", 22, 6)
def _(t):
    P = body((0.0, 0.90), 12, 12, 4, feet=dict(L=foot("L", 0.11, -0.24, 8), R=foot("R", 0.12, 0.20, 16, 24)))
    at = look(P)
    for s in "LR":
        sx = SX[s]
        a = mix((sx * 0.70, -0.16, 1.50), (sx * 0.035, -0.50, 0.96), t)
        a[1] -= 0.16 * math.sin(math.pi * t)
        a[0] += sx * 0.06 * math.sin(math.pi * t)
        P["hand"][s] = dict(pos=a, axis=nrm(mix((0, -0.15, 1), (0, -0.8, 0.6), t)), pole=(sx * 0.8, 0.9, 0.25), clav=0)

    def gear(g, at):
        for s in "LR":
            sx = SX[s]
            top = V3(sx * 1.05, 0.05, 1.95)
            h = at["grip" + s]
            d = nrm(top - h)
            ax_ = at["axis" + s]
            g.rod(h - ax_ * 0.06, h + ax_ * 0.06, 0.016, "iron")
            tip = h + d * 0.13
            for k in (-1, 1):
                g.rod(h + ax_ * 0.06 * k, tip, 0.006, "iron")
            g.cable(tip, top, fit=False)
            g.disc(top, (0, 1, 0), 0.05, 0.03, "iron", 0.004, fit=False)
            for y in (-0.08, 0.18):
                g.beam((sx * 1.18, y, 0), (sx * 1.18, y, 2.1), 0.05, fit=False)
            g.beam(top, (sx * 1.18, 0.05, 1.97), 0.04, fit=False)
            for i in range(9):
                g.box((sx * 1.18, 0.05, 0.10 + i * 0.05), (0.12, 0.2, 0.044), mat="iron", bevel=0.005, fit=False)
        g.beam((-1.18, 0.05, 2.1), (1.18, 0.05, 2.1), 0.06, fit=False)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ ombros
@move("dumbbell-shoulder-press", 34, 8)
def _(t):
    top = 0.46
    P = body((0, top + 0.105), -9, -7, -2)
    P["foot"] = {s: foot(s, 0.20, -0.42, 16) for s in "LR"}
    at = look(P)
    for s in "LR":
        r = mix((0.19, -0.04, 0.17), (-0.03, -0.02, 0.60), t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=(-SX[s], 0, 0), fingers=(0, 0, 1) if t < 0.02 else None,
                            pole=(SX[s] * 0.9, -0.25, -1), clav=4 + 18 * t)
    P["gear"] = lambda g, at: (g.bench(-0.24, 0.09, top, back=(80, 0.72)), dumbbells(g, at))
    return P


@move("barbell-shoulder-press", 40, 6)
def _(t):
    P = body((0.0, None), -3 * (1 - t), -5 * (1 - t), -10 * math.sin(math.pi * t) + 2)
    at = look(P)
    y = -0.215 - 0.03 * math.sin(math.pi * t) + 0.18 * smooth(t, 0.45, 1)
    z = mix(1.40, 2.0, t)
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.27, y, z), axis=(-SX[s], 0, 0), pole=(SX[s] * 0.5, -0.45 - 0.3 * (1 - t), -1), clav=3 + 19 * t)
    P["gear"] = lambda g, at: g.barbell(grips(at), length=1.6, plate=0.17)
    return P


@move("side-lateral-raise", 22, 6)
def _(t):
    P = body(chest=2)
    a = math.radians(9 + 78 * t)
    for s in "LR":
        sx = SX[s]
        up = V3(sx * math.sin(a), -0.10 - 0.08 * t, -math.cos(a))
        fo = V3(sx * math.sin(a * 0.98), -0.28 - 0.05 * t, -math.cos(a * 0.98) - 0.04)
        P["hand"][s] = dict(up=up, fore=fo, axis=FWD + V3(0, 0, -0.05), clav=12 * t)
    P["gear"] = dumbbells
    return P


@move("face-pull", 128, 8)
def _(t):
    P = body((0.0, None), 1, -2 - 3 * t, 0, feet=dict(L=foot("L", 0.12, -0.12, 8), R=foot("R", 0.13, 0.14, 16)))
    at = look(P)
    for s in "LR":
        sx = SX[s]
        P["hand"][s] = dict(pos=mix((sx * 0.055, -0.58, 1.50), (sx * 0.21, -0.14, 1.60), t), axis=nrm(mix((0, 0, 1), (-sx * 0.55, 0.35, 0.8), t)),
                            pole=(sx, 0.15, -0.25 + 0.35 * t), clav=4 + 6 * t, prot=8 - 22 * t)

    def gear(g, at):
        pul = V3(0, -1.02, 1.58)
        rope(g, at, pul, 0.20 + 0.03 * t)
        g.pulley(pul)
        g.tower(0, -1.12, 2.05)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ costas
def pulldown(t, slug_bar, x0, x1, axis, pole, lean0=-3, lean1=-16, low=(-0.20, 0.0), nod=-14):
    hip = (0.0, 0.62)
    P = body(hip, -4, lean0 + (lean1 - lean0) * t, -2 + (nod + 2) * t)
    P["foot"] = {s: foot(s, 0.16, -0.40, 10) for s in "LR"}
    at = look(P)
    for s in "LR":
        sx = SX[s]
        sh = at["sho" + s]
        hi = V3(sx * x0, -0.10, sh[2] + math.sqrt(0.625 ** 2 - (x0 - abs(sh[0])) ** 2))
        lo = V3(sx * x1, sh[1] + low[0], sh[2] + low[1])
        P["hand"][s] = dict(pos=mix(hi, lo, t), axis=axis(s, t), pole=pole(s, t), clav=22 * (1 - t) - 2, prot=-10 * t)

    def gear(g, at):
        g.box((0, hip[0] - 0.05, hip[1] - 0.14), (0.36, 0.40, 0.07), bevel=0.025)
        g.beam((0, hip[0] - 0.05, hip[1] - 0.17), (0, hip[0] - 0.05, 0.03), 0.07)
        g.box((0, -0.32, 0.025), (0.10, 0.85, 0.05), mat="frame")
        th = (at["kneeL"] + at["kneeR"]) / 2 + V3(0, 0.11, 0.12)
        g.disc(th, (1, 0, 0), 0.055, 0.50, "pad", 0.012)
        g.beam(th + V3(0, -0.03, 0), (0, -0.62, th[2]), 0.045)
        g.beam((0, -0.62, th[2] + 0.02), (0, -0.62, 0.03), 0.06)
        m = grips(at)
        top = V3(0, -0.16, 2.12)
        slug_bar(g, at, m)
        g.cable(m + V3(0, 0, 0.10), top)
        g.pulley(top)
        g.beam(top + V3(0, 0, 0.05), (0, -0.74, 2.17), 0.06, fit=False)
        g.tower(0, -0.62, 2.2)
    P["gear"] = gear
    return P


@move("wide-grip-lat-pulldown", 146, 8)
def _(t):
    def bar(g, at, m):
        g.rod(m + V3(-0.33, 0, 0), m + V3(0.33, 0, 0), 0.015)
        for sx in (-1, 1):
            g.rod(m + V3(sx * 0.33, 0, 0), m + V3(sx * 0.56, 0, -0.07), 0.015)
        g.rod(m, m + V3(0, 0, 0.10), 0.01)
    P = pulldown(t, bar, 0.43, 0.43, lambda s, t: V3(-SX[s], 0, 0.28), lambda s, t: V3(SX[s] * 0.5, 0.25, -1))
    return P


@move("close-grip-front-lat-pulldown", 146, 8)
def _(t):
    def tri(g, at, m):
        apex = m + V3(0, 0, 0.11)
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.06, h + a * 0.06, 0.016, "iron")
            g.rod(h + a * 0.06, apex, 0.008)
            g.rod(h - a * 0.06, apex, 0.008)
    return pulldown(t, tri, 0.06, 0.06, lambda s, t: nrm(V3(0, 1, 0.35 * t)), lambda s, t: V3(SX[s] * 0.55, -0.35 + 0.5 * t, -1))


def low_row(t, lift=0.0, single=False, attach=None):
    hip = (0.30, 0.50 + lift)
    P = body(hip, 6 - 6 * t, 14 - 19 * t, 6 - 6 * t)
    at = look(P)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.14, hip[0] - 0.81, 0.36), R=rx(-74), pole=V3(SX[s] * 0.15, 0, 1))
        P["hand"][s] = dict(pos=mix((SX[s] * 0.05, at["shoL"][1] - 0.545, 0.80), (SX[s] * 0.05, 0.09, 0.71), t), axis=nrm(V3(0, 0.12, 1)),
                            pole=(SX[s] * 0.35, 0.6, -1), clav=0, prot=10 - 22 * t)
        P["hand"][s]["pos"][2] += lift
    if single:
        P["hand"]["L"].update(pos=P["hand"]["L"]["pos"] + V3(0.10 * t, 0, 0), axis=nrm(mix((-1, 0, 0.1), (0.35, 0.1, 1), t)))
        P["hand"]["R"] = dict(pos=at["hip"] + V3(-0.175, -0.05, 0.10), axis=nrm(V3(0.2, -0.75, 0.5)), fingers=(0.35, -0.7, -0.6), pole=(-1, 0.5, 0), curl=(14, 20, 12))

    def gear(g, at):
        if lift:
            g.box((0, hip[0] - 0.06, 0.395 + lift / 2), (0.36, 0.42, lift), mat="step", bevel=0.01)
        g.box((0, hip[0] - 0.06, 0.36), (0.34, 0.62, 0.07), bevel=0.025)
        for y in (hip[0] + 0.15, hip[0] - 0.28):
            g.beam((0, y, 0.33), (0, y, 0.03), 0.06)
        g.box((0, -0.22, 0.10), (0.09, 1.25, 0.06), mat="frame")
        g.box((0, hip[0] + 0.15, 0.02), (0.5, 0.07, 0.04), mat="frame")
        R = rx(-74)
        for s in "LR":
            g.box(at["ankle" + s] + R @ V3(0, -0.07, -0.092), (0.13, 0.30, 0.03), R, "step", 0.008)
        g.beam((-0.2, -0.60, 0.30), (0.2, -0.60, 0.30), 0.045)
        g.beam((0, -0.60, 0.30), (0, -0.60, 0.12), 0.05)
        m = at["gripL"] if single else grips(at)
        pul = V3(0, -0.92, 0.62)
        g.pulley(pul)
        g.tower(0, -0.98, 1.6)
        if attach:
            attach(g, at, pul)
            return
        apex = m + nrm(pul - m) * 0.11
        for s in "L" if single else "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.06, h + a * 0.06, 0.016, "iron")
            for k in (-1, 1):
                g.rod(h + a * 0.06 * k, apex, 0.008)
        g.cable(apex, pul)
    P["gear"] = gear
    return P


@move("seated-cable-rows", 118, 10)
def _(t):
    return low_row(t)


def bent_row(t, x, axis, low_y, high):
    P = body((0.17, 0.865), 50, 47, 24, feet={s: foot(s, 0.14, 0.0, 10) for s in "LR"})
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=mix(hang(at, s, low_y, x), (SX[s] * high[0], high[1], high[2]), t), axis=axis(s),
                            pole=(SX[s] * 0.45, 0.9, 0.5), clav=0, prot=6 - 18 * t)
    return P


@move("bent-over-two-dumbbell-row", 122, 14)
def _(t):
    P = bent_row(t, 0.20, lambda s: FWD, -0.16, (0.28, 0.03, 0.80))
    P["gear"] = dumbbells
    return P


@move("bent-over-barbell-row", 122, 14)
def _(t):
    P = bent_row(t, 0.27, lambda s: V3(-SX[s], 0, 0), -0.16, (0.27, -0.075, 0.84))
    P["gear"] = lambda g, at: g.barbell(grips(at))
    return P


@move("one-arm-dumbbell-row", 118, 18)
def _(t):
    P = body((0.30, 0.925), 78, 82, 60)
    at = look(P)
    P["foot"] = dict(L=foot("L", 0.24, 0.20, 10), R=dict(pos=(-0.12, 0.30 + 0.41, 0.505), R=rx(168), pole=V3(0, -0.3, -1)))
    sh = at["shoL"]
    P["hand"]["R"] = dict(pos=(-0.17, at["shoR"][1] - 0.02, 0.462), axis=V3(1, 0, 0), fingers=FWD, pole=(-1, 0.3, 0), flat=True, clav=0)
    P["hand"]["L"] = dict(pos=mix((0.20, sh[1] - 0.02, sh[2] - 0.60), (0.215, 0.07, 0.70), t), axis=FWD, pole=(0.25, 1, 0.8), clav=0,
                          prot=8 - 18 * t)

    def gear(g, at):
        g.bench(at["shoR"][1] - 0.22, 0.80, 0.44, x=-0.13)
        g.dumbbell(at["gripL"], at["axisL"])
    P["gear"] = gear
    return P


@move("inverted-row", 60, 6)
def _(t):
    bar = V3(0, 0, 0.92)
    th = 14 + 17 * t
    R = -90 + th
    P = body((0, 0.5), R, R, R + 8)
    rp = rx(R)
    ank = V3(0, -1.06, 0.085)
    P["p"] = P["p"] + ank - (look(P)["hip"] + rp @ (V3(0, ANK[1], ANK[2]) - V3(0, HIP[1], HIP[2])))
    for s in "LR":
        sx = V3(SX[s], 1, 1)
        P["foot"][s] = dict(up=rp @ ((KNEE - HIP) * sx), fore=rp @ ((ANK - KNEE) * sx), pole=rp @ FWD, plantar=6)
        P["hand"][s] = dict(pos=bar + V3(SX[s] * 0.30, 0, 0), axis=(-SX[s], 0, 0), pole=(SX[s] * 0.8, 0.2, -1), clav=0, prot=8 - 20 * t)

    def gear(g, at):
        g.rod(bar - V3(0.72, 0, 0), bar + V3(0.72, 0, 0), 0.0145)
        for sx in (-1, 1):
            g.beam((sx * 0.66, 0.38, 0.03), (sx * 0.66, 0.38, 1.35), 0.055)
            g.beam((sx * 0.66, 0.0, 0.90), (sx * 0.66, 0.38, 0.90), 0.04)
            g.box((sx * 0.66, 0.30, 0.025), (0.08, 0.8, 0.05), mat="frame")
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ braços
def curl_pose():
    return body(chest=-1, head=2)


def curl_arm(s, k, out=0.17):
    """k: 0 braço estendido, 1 halter no alto."""
    sx = SX[s]
    a = 10 + 126 * k
    return down_fwd(-3 + 12 * k, sx, out), down_fwd(a, sx, 0.10 * (1 - k))


@move("dumbbell-alternate-bicep-curl", 32, 6, cycle=16)
def _(u):
    P = curl_pose()
    for s, k in (("L", bump(u * 2)), ("R", bump(u * 2 - 1))):
        up, fo = curl_arm(s, k)
        turn = smooth(k, 0.05, 0.6)
        P["hand"][s] = dict(up=up, fore=fo, axis=nrm(neutral(fo) * (1 - turn) + V3(SX[s], 0, 0) * (turn + 0.001)))
    P["gear"] = dumbbells
    return P


@move("alternate-hammer-curl", 40, 6, cycle=16)
def _(u):
    P = curl_pose()
    for s, k in (("L", bump(u * 2)), ("R", bump(u * 2 - 1))):
        up, fo = curl_arm(s, k)
        P["hand"][s] = dict(up=up, fore=fo, axis=nrm(neutral(fo)))
    P["gear"] = dumbbells
    return P


@move("barbell-curl", 36, 6)
def _(t):
    P = curl_pose()
    for s in "LR":
        up, fo = curl_arm(s, 0.05 + 0.95 * t, 0.05)
        fo[0] = 0
        P["hand"][s] = dict(up=up, fore=fo, axis=(SX[s], 0, 0))
    P["gear"] = lambda g, at: g.barbell(grips(at), length=1.45, plate=0.15)
    return P


def ez_bar(g, c, d=(1, 0, 0), up=(0, 0, 1), plate=0.13):
    c, u = np.asarray(c, float), nrm(up)
    xs = [(-0.62, 0), (-0.21, 0), (-0.13, 1), (-0.05, -1), (0.05, -1), (0.13, 1), (0.21, 0), (0.62, 0)]
    pts = [c + V3(x, 0, 0) + u * k * 0.016 for x, k in xs]
    for a, b in zip(pts, pts[1:]):
        g.rod(a, b, 0.0135)
    for sx in (-1, 1):
        for x in (0.48, 0.52):
            g.disc(c + V3(sx * x, 0, 0), (1, 0, 0), plate, 0.03)


@move("ez-bar-skullcrusher", 62, 16)
def _(t):
    P = supine()
    for s in "LR":
        a = math.radians(14 + 112 * t)
        P["hand"][s] = dict(up=nrm(V3(-SX[s] * 0.10, 0.22 + 0.06 * t, 1)), fore=nrm(V3(-SX[s] * 0.06, math.sin(a), math.cos(a))), axis=(-SX[s], 0, 0), clav=0)
    P["gear"] = lambda g, at: (g.bench(-0.12, 1.02), ez_bar(g, grips(at)))
    return P


@move("standing-dumbbell-triceps-extension", 132, 6)
def _(t):
    P = body(chest=-2, head=6)
    at = look(P)
    for s in "LR":
        sx = SX[s]
        a = math.radians(4 + 128 * t)
        up = nrm(V3(-sx * 0.16, -0.10 - 0.04 * t, 1))
        c = at["sho" + s] + up * L_ARM
        fore_ = V3(0, math.sin(a), math.cos(a))
        pos = V3(sx * 0.035, 0, 0) + V3(0, *(c + fore_ * (L_FORE + 0.09))[1:]) + V3(0, 0, 0.03)
        P["hand"][s] = dict(pos=pos, axis=nrm(V3(-sx * 0.3, -math.cos(a), math.sin(a)) * -1), pole=(sx * 0.45, -0.5 - 0.3 * t, 1), curl=(30, 40, 25), clav=20)

    def gear(g, at):
        m = grips(at)
        d = nrm(m - (at["elbowL"] + at["elbowR"]) / 2)
        g.dumbbell(m + d * 0.0, d)
    P["gear"] = gear
    return P


@move("triceps-pushdown-rope-attachment", 128, 8)
def _(t):
    P = body((0.02, None), 9, 11, 6, feet={s: foot(s, 0.13, -0.02, 10) for s in "LR"})
    for s in "LR":
        sx = SX[s]
        fo = nrm(down_fwd(108 - 98 * t, sx, -0.10 + 0.30 * t))
        P["hand"][s] = dict(up=nrm(V3(sx * 0.06, -0.10, -1)), fore=fo, axis=nrm(neutral(fo)), clav=-2)

    def gear(g, at):
        pul = V3(0, -0.52, 1.98)
        rope(g, at, pul, 0.26 - 0.08 * t)
        g.pulley(pul)
        g.beam(pul + V3(0, 0, 0.05), (0, -0.80, 2.03), 0.05, fit=False)
        g.tower(0, -0.70, 2.08)
    P["gear"] = gear
    return P


@move("bench-dips", 118, 10)
def _(t):
    top = 0.45
    P = body((-0.16, 0.455 - 0.195 * t), 0, 6 + 4 * t, 2)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.12, -0.90, 0.065), R=rx(-24), pole=V3(SX[s] * 0.1, 0, 1))
        P["hand"][s] = dict(pos=(SX[s] * 0.23, 0.045, top + 0.02), axis=(-SX[s], 0, 0), fingers=(0, -1, -0.25), pole=(SX[s] * 0.25, 1, 0.1), flat=True,
                            curl=(30, 25, 10), clav=6 * t)

    def gear(g, at):
        g.box((0, 0.14, top - 0.04), (1.05, 0.29, 0.08), bevel=0.03)
        for sx in (-0.42, 0.42):
            g.beam((sx, 0.14, 0.02), (sx, 0.14, top - 0.07), 0.05)
            g.box((sx, 0.14, 0.02), (0.06, 0.42, 0.04), mat="frame")
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ abdômen e corpo inteiro
@move("cable-crunch", 64, 8)
def _(t):
    P = body((0.13, 0.475), 14 + 22 * t, 16 + 74 * t, 22 + 78 * t)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.11, 0.44, 0.075), R=rx(166), pole=V3(0, -1, -0.45))
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["head"] + P["Rh"] @ V3(SX[s] * 0.125, -0.10, 0.09), axis=P["Rh"] @ nrm(V3(0, 1, 0.3)), fingers=P["Rh"] @ V3(-SX[s] * 0.1, -0.25, 1),
                            pole=P["Rc"] @ V3(SX[s] * 0.55, -1, -0.8), clav=4)

    def gear(g, at):
        pul = V3(0, -0.62, 1.75)
        rope(g, at, pul, 0.24)
        g.pulley(pul)
        g.beam(pul + V3(0, 0, 0.05), (0, -0.92, 1.80), 0.05, fit=False)
        g.tower(0, -0.82, 1.9)
        g.box((0, 0.22, 0.012), (0.62, 0.75, 0.024), mat="pad", bevel=0.008)
    for s in "LR":
        P["foot"][s]["pos"] = P["foot"][s]["pos"] + V3(0, 0, 0.02)
    P["gear"] = gear
    return P


@move("hanging-leg-raise", 58, 4)
def _(t):
    bar = 2.12
    P = body((0.03 + 0.05 * t, 1.115 + 0.03 * t), 2 - 26 * t, 3 + 4 * t, 8)
    for s in "LR":
        d = down_fwd(4 + 88 * t, SX[s], 0.02)
        P["foot"][s] = dict(up=nrm(d), fore=nrm(down_fwd(-2 + 90 * t)), pole=nrm(V3(0, -math.cos(math.radians(88 * t)), math.sin(math.radians(88 * t)))), plantar=24)
        P["hand"][s] = dict(pos=(SX[s] * 0.25, 0.0, bar), axis=(-SX[s], 0, 0), pole=(SX[s], 0.2, -0.4), clav=24)

    def gear(g, at):
        g.rod((-0.62, 0, bar), (0.62, 0, bar), 0.016)
        for sx in (-1, 1):
            g.beam((sx * 0.62, 0.0, 0.03), (sx * 0.62, 0.0, bar + 0.06), 0.06)
            g.box((sx * 0.62, 0.0, 0.025), (0.08, 0.8, 0.05), mat="frame")
    P["gear"] = gear
    return P


@move("mountain-climbers", 74, 10, cycle=12)
def _(u):
    P = body((0.0, 0.50), 79, 85, 66)
    at = look(P)
    for s, ph in (("L", 0.0), ("R", 0.5)):
        k = (1 - math.cos(2 * math.pi * (u + ph))) / 2
        k = k * k * (3 - 2 * k)
        x = SX[s] * 0.10
        y = 0.73 - 0.70 * k
        lift = 0.15 * math.sin(math.pi * k)
        P["foot"][s] = dict(pos=(x, y, 0.172 + 0.02 * k + lift), R=rx(62 + 10 * math.sin(math.pi * k)), toes=rx(4 + 60 * min(1, lift * 12)), pole=V3(SX[s] * 0.12, -1, -0.55))
        P["hand"][s] = dict(pos=(SX[s] * 0.20, at["shoL"][1] - 0.03, 0.048), axis=(-SX[s], 0, 0), fingers=FWD, pole=(SX[s] * 0.6, 1, 0), flat=True, clav=0)
    return P


@move("running-treadmill", 74, 8, cycle=12)
def _(u):
    belt = 0.17
    P = body((0.0, 1.0), 6, 7, 1)
    low = 9.0
    for s, ph in (("L", 0.0), ("R", 0.5)):
        f = 2 * math.pi * (u + ph)
        th = 12 + 34 * math.cos(f)
        kn = 14 + 92 * ((1 + math.cos(f + math.radians(80))) / 2) ** 2
        up, fo = down_fwd(th), down_fwd(th - kn)
        pl = 22 * max(0.0, -math.cos(f))
        P["foot"][s] = dict(up=nrm(up + V3(SX[s] * 0.02, 0, 0)), fore=nrm(fo), pole=nrm(V3(0, -math.cos(math.radians(th)), math.sin(math.radians(th)))), plantar=pl + 6)
        a = -4 - 34 * math.cos(f)
        P["hand"][s] = dict(up=nrm(down_fwd(a, SX[s], 0.16)), fore=nrm(down_fwd(a + 88, SX[s], -0.16)), axis=nrm(neutral(down_fwd(a + 88))), curl=(55, 65, 40))
        low = min(low, (up * L_THIGH + fo * L_SHIN)[2] - 0.035 * (pl > 8))
    P["p"][2] += belt + 0.085 - low - 1.0

    def gear(g, at):
        g.box((0, 0.0, 0.10), (0.62, 1.55, 0.10), mat="frame", bevel=0.02)
        g.box((0, 0.02, belt - 0.008), (0.46, 1.42, 0.02), mat="iron", bevel=0.004)
        g.box((0, -0.80, 0.13), (0.66, 0.24, 0.16), mat="step", bevel=0.03)
        for sx in (-1, 1):
            g.beam((sx * 0.31, -0.76, 0.15), (sx * 0.31, -0.70, 1.15), 0.05)
            g.rod((sx * 0.31, -0.70, 1.05), (sx * 0.31, -0.34, 1.02), 0.02, "iron")
        g.box((0, -0.70, 1.18), (0.66, 0.06, 0.24), rx(-30), mat="pad", bevel=0.015)
    P["gear"] = gear
    return P
