"""Movimentos dos exercícios em destaque na biblioteca. Usa os blocos de `moves.py`."""


def along_body(P, s, bend=0.0):
    """Perna esticada na linha da pelve; `bend` dobra o joelho em graus."""
    sx = V3(SX[s], 1, 1)
    return dict(up=P["Rp"] @ ((KNEE - HIP) * sx), fore=P["Rp"] @ rx(bend) @ ((ANK - KNEE) * sx), pole=P["Rp"] @ FWD)


def plank_line(phi, ank_y, chest=0, head=-14, ank_z=0.180):
    """Corpo em linha reta de bruços, apoiado na ponta dos pés; `phi` é a inclinação da linha."""
    P = body((0, 0.5), 90 - phi, 90 - phi + chest, 90 - phi + head)
    goal = V3(0, ank_y, ank_z)
    P["p"] = P["p"] + goal - (look(P)["hip"] + P["Rp"] @ (V3(0, ANK[1], ANK[2]) - V3(0, HIP[1], HIP[2])))
    for s in "LR":
        P["foot"][s] = dict(along_body(P, s), R=rx(76), toes=rx(4))
    return P


# ------------------------------------------------------------------ peito
@move("butterfly", 26, 14)
def _(t):
    hip = (0.25, 0.62)
    P = body(hip, -10, -7, -2)
    P["foot"] = {s: foot(s, 0.18, -0.18, 14) for s in "LR"}
    at = look(P)
    a = math.radians(80 - 97 * t)
    for s in "LR":
        sh = at["sho" + s]
        P["hand"][s] = dict(pos=V3(sh[0] + SX[s] * 0.53 * math.sin(a), sh[1] - 0.53 * math.cos(a) - 0.02, sh[2] - 0.06), axis=UP,
                            pole=(SX[s], 0.8, -0.25), clav=0, prot=-8 + 14 * t)

    def gear(g, at):
        seat_machine(g, hip, -9, 0.80)
        g.beam((0, 0.52, 0.03), (0, 0.52, 1.78), 0.08)
        g.beam((0, 0.52, 1.75), (0, 0.20, 1.75), 0.07)
        for s in "LR":
            h = at["grip" + s]
            piv = V3(SX[s] * 0.14, 0.24, 1.75)
            g.rod(h - V3(0, 0, 0.08), h + V3(0, 0, 0.10), 0.017, "iron")
            top = V3(h[0], h[1], 1.70)
            g.beam(h + V3(0, 0, 0.09), top, 0.035)
            g.beam(top, piv, 0.045)
            g.disc(piv, UP, 0.05, 0.10, "frame", 0.006)
    P["gear"] = gear
    return P


@move("pushups", 68, 10)
def _(t):
    P = plank_line(17.6 - 15.6 * t, 0.75)
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.27, -0.50, 0.048), axis=(-SX[s], 0, 0), fingers=FWD, pole=(SX[s] * 0.9, 1, 0.3), flat=True, clav=0)
    return P


def fly(t, P, bench):
    at = look(P)
    a = math.radians(6 + 76 * t)
    for s in "LR":
        d = P["Rc"] @ V3(SX[s] * math.sin(a), -math.cos(a), -0.12)
        P["hand"][s] = dict(pos=at["sho" + s] + nrm(d) * 0.565, axis=P["Rc"] @ UP, pole=P["Rc"] @ V3(SX[s] * 0.9, 0.9 * t + 0.1, -0.35), clav=-3, prot=-6)
    P["gear"] = lambda g, at: (bench(g), dumbbells(g, at))
    return P


@move("dumbbell-flyes", 40, 24)
def _(t):
    return fly(t, supine(), lambda g: g.bench(-0.12, 1.02))


def incline_body(top=0.46):
    P = body((0, top + 0.10), -58, -56, -50)
    P["foot"] = {s: foot(s, 0.25, -0.46, 18, pole=V3(SX[s] * 0.35, -0.7, 1)) for s in "LR"}
    return P


@move("incline-dumbbell-flyes", 36, 16)
def _(t):
    return fly(t, incline_body(), lambda g: g.bench(-0.25, 0.08, 0.46, back=(35, 0.80)))


@move("barbell-incline-bench-press-medium-grip", 58, 14)
def _(t):
    P = incline_body()
    at = look(P)
    press_hands(P, at, (0.20, -0.21, 0.06), (0.20, -0.06, 0.555), t, pole=lambda s: V3(SX[s], -0.2, -0.9))
    P["gear"] = lambda g, at: (g.bench(-0.25, 0.08, 0.46, back=(35, 0.80)), g.barbell(grips(at)))
    return P


@move("close-grip-barbell-bench-press", 60, 20)
def _(t):
    P = supine()
    at = look(P)
    press_hands(P, at, (-0.06, -0.17, 0.17), (-0.06, -0.01, 0.585), t, pole=lambda s: V3(SX[s] * 0.35, -1, -0.5))
    P["gear"] = lambda g, at: (g.bench(-0.12, 1.02), g.barbell(grips(at)))
    return P


def decline_body():
    P = body((0.0, 0.70), -106, -107, -104)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.10, -1, 0.22)), fore=nrm(V3(0, -0.42, -1)), plantar=-6)
    return P


def decline_bench(g, P, at):
    u, n = P["Rc"] @ UP, P["Rc"] @ BACK
    c = at["hip"] + u * 0.30 + n * 0.125
    g.box(c, (0.30, 0.07, 1.05), P["Rc"], bevel=0.025)
    for k in (-0.36, 0.36):
        q = c + u * k + n * 0.03
        g.beam(q, (0, q[1], 0.03), 0.055)
        g.box((0, q[1], 0.02), (0.46, 0.07, 0.04), mat="frame")
    kn, an = (at["kneeL"] + at["kneeR"]) / 2, (at["ankleL"] + at["ankleR"]) / 2
    r1 = kn + V3(0, 0.05, -0.11)
    r2 = an + V3(0, -0.095, 0.05)
    for r in (r1, r2):
        g.disc(r, (1, 0, 0), 0.05, 0.44, "pad", 0.012)
    g.beam(r1, r2 + V3(0, 0.0, -0.05), 0.04)
    g.beam(r1, c - u * 0.45 + n * 0.03, 0.05)


@move("decline-barbell-bench-press", 62, 16)
def _(t):
    P = decline_body()
    press_hands(P, look(P), (0.20, -0.15, 0.14), (0.20, -0.02, 0.555), t)
    P["gear"] = lambda g, at: (decline_bench(g, P, at), g.barbell(grips(at)))
    return P


@move("dips-chest-version", 52, 6)
def _(t):
    bar = 1.22
    P = body((0, 1.2), 20 + 6 * t, 20 + 12 * t, 8)
    at = shift(P, "shoL", (None, -0.06 - 0.10 * t, bar + 0.585 - 0.30 * t))
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(0, -0.10, -1)), fore=nrm(V3(0, 1, -0.30)), plantar=25)
        P["hand"][s] = dict(pos=(SX[s] * 0.28, 0.0, bar), axis=FWD, pole=(SX[s] * 0.6, 1, 0.1), clav=-4)

    def gear(g, at):
        for sx in (-1, 1):
            g.rod((sx * 0.28, -0.24, bar), (sx * 0.28, 0.42, bar), 0.018)
            g.beam((sx * 0.28, 0.42, 0.03), (sx * 0.28, 0.42, bar + 0.02), 0.055)
            g.box((sx * 0.28, 0.25, 0.025), (0.08, 0.85, 0.05), mat="frame")
        g.beam((-0.28, 0.42, 0.35), (0.28, 0.42, 0.35), 0.05)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ costas e barra fixa
def pull_up(t, x, axis_sign, pole):
    bar = 2.20
    P = body((0, 1.0), 2 - 4 * t, 2 - 12 * t, -2 - 14 * t)
    dx = x - 0.21
    P["hand"] = {s: dict(pos=(SX[s] * x, 0, bar), axis=(axis_sign * SX[s], 0, 0), pole=pole(s), clav=22 - 20 * t) for s in "LR"}
    shift(P, "shoL", (None, 0.03 + 0.13 * t, bar - math.sqrt(0.612 ** 2 - dx * dx) * (1 - t) - 0.16 * t))
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.03, -0.10, -1)), fore=nrm(V3(0, 0.45, -1)), plantar=28)

    def gear(g, at):
        g.rod((-0.62, 0, bar), (0.62, 0, bar), 0.016)
        for sx in (-1, 1):
            g.beam((sx * 0.62, 0.0, 0.03), (sx * 0.62, 0.0, bar + 0.06), 0.06)
            g.box((sx * 0.62, 0.0, 0.025), (0.08, 0.8, 0.05), mat="frame")
    P["gear"] = gear
    return P


@move("pullups", 152, 4)
def _(t):
    return pull_up(t, 0.32, -1, lambda s: V3(SX[s] * 0.8, 0.1, -1))


@move("chin-up", 152, 4)
def _(t):
    return pull_up(t, 0.17, 1, lambda s: V3(SX[s] * 0.35, -0.8, -1))


@move("straight-arm-pulldown", 130, 8)
def _(t):
    P = body((0.10, None), 20 - 6 * t, 20 - 6 * t, 8)
    a = 122 - 104 * t
    for s in "LR":
        P["hand"][s] = dict(up=nrm(down_fwd(a - 5, SX[s], 0.02)), fore=nrm(down_fwd(a + 7, SX[s], 0.0)), axis=(-SX[s], 0, 0))

    def gear(g, at):
        m = grips(at)
        pul = V3(0, -0.92, 2.0)
        g.rod(m - V3(0.33, 0, 0), m + V3(0.33, 0, 0), 0.015)
        d = nrm(pul - m)
        g.rod(m, m + d * 0.08, 0.01)
        g.cable(m + d * 0.08, pul)
        g.pulley(pul)
        g.beam(pul + V3(0, 0, 0.05), (0, -1.22, 2.05), 0.05, fit=False)
        g.tower(0, -1.12, 2.1)
    P["gear"] = gear
    return P


@move("lying-t-bar-row", 118, 12)
def _(t):
    lean = 44
    P = body((0, 0.9), lean, lean, 22)
    goal = V3(0, 0.52, 0.215)
    P["p"] = P["p"] + goal - (look(P)["hip"] + P["Rp"] @ (V3(0, ANK[1], ANK[2]) - V3(0, HIP[1], HIP[2])))
    at = look(P)
    for s in "LR":
        P["foot"][s] = dict(along_body(P, s), R=rx(18))
        low = at["sho" + s] + V3(SX[s] * 0.06, -0.20, -0.545)
        high = at["sho" + s] + P["Rc"] @ V3(SX[s] * 0.12, -0.19, -0.22)
        P["hand"][s] = dict(pos=mix(low, high, t), axis=(-SX[s], 0, 0), pole=(SX[s] * 0.6, 0.9, 0.5), clav=0, prot=8 - 20 * t)

    def gear(g, at):
        c = at["chest"] + P["Rc"] @ V3(0, -0.215, -0.12)
        g.box(c, (0.22, 0.07, 0.46), P["Rc"], bevel=0.025)
        g.beam(c + P["Rc"] @ V3(0, -0.03, -0.1), (0, 0.10, 0.05), 0.06)
        g.box((0, 0.50, 0.075), (0.46, 0.34, 0.03), rx(18), "step", 0.008)
        g.box((0, 0.10, 0.03), (0.09, 1.35, 0.06), mat="frame")
        g.box((0, 0.62, 0.02), (0.6, 0.08, 0.04), mat="frame")
        g.box((0, -0.55, 0.02), (0.6, 0.08, 0.04), mat="frame")
        m = grips(at)
        piv = V3(0, 0.36, 0.16)
        d = nrm(m - piv)
        end = m + d * 0.34
        g.rod(piv, end, 0.022)
        g.rod(at["gripL"] + V3(0.07, 0, 0), at["gripR"] - V3(0.07, 0, 0), 0.016, "iron")
        for k in (0.06, 0.11):
            g.disc(end - d * k, d, 0.15, 0.04)
    P["gear"] = gear
    return P


@move("rowing-stationary", 72, 10)
def _(t):
    legs, trunk_, arms = smooth(t, 0, 0.65), smooth(t, 0.25, 0.85), smooth(t, 0.45, 1.0)
    hip = (0.0 + 0.44 * legs, 0.44)
    lean = 26 - 40 * trunk_
    P = body(hip, lean * 0.8, lean, lean * 0.4)
    at = look(P)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.10, -0.38, 0.27), R=rx(-42 + 16 * (1 - legs)), pole=V3(SX[s] * 0.15, -0.2, 1))
        sh = at["sho" + s]
        reach = V3(SX[s] * 0.14, sh[1] - 0.585, 0.74)
        P["hand"][s] = dict(pos=mix(reach, (SX[s] * 0.16, hip[0] - 0.07, 0.72), arms), axis=(-SX[s], 0, 0), pole=(SX[s] * 0.5, 0.8, -0.8),
                            clav=0, prot=10 - 22 * arms)

    def gear(g, at):
        g.box((0, 0.12, 0.27), (0.09, 1.65, 0.07), mat="frame", bevel=0.01)
        g.beam((0, 0.88, 0.03), (0, 0.88, 0.25), 0.06)
        g.box((0, 0.88, 0.02), (0.5, 0.08, 0.04), mat="frame")
        g.box((0, -0.86, 0.02), (0.5, 0.08, 0.04), mat="frame")
        g.box((0, hip[0], hip[1] - 0.115), (0.30, 0.26, 0.05), bevel=0.02)
        g.disc((0, -0.86, 0.42), (1, 0, 0), 0.27, 0.14, "iron", 0.02)
        g.beam((0, -0.86, 0.05), (0, -0.86, 0.42), 0.08)
        for s in "LR":
            R = P["foot"][s]["R"]
            g.box(at["ankle" + s] + R @ V3(0, -0.07, -0.092), (0.12, 0.30, 0.03), R, "step", 0.008)
        m = grips(at)
        g.rod(m - V3(0.25, 0, 0), m + V3(0.25, 0, 0), 0.015, "iron")
        g.cable(m, (0, -0.74, 0.60))
        g.beam((0, -0.80, 0.55), (0, -0.62, 1.02), 0.035)
        g.box((0, -0.60, 1.05), (0.17, 0.04, 0.13), rx(-20), "iron")
    P["gear"] = gear
    return P


def shrug(t):
    P = body(chest=1, head=0)
    for s in "LR":
        P["hand"][s] = dict(up=(SX[s] * 0.10, -0.03, -1), fore=(SX[s] * 0.03, -0.10, -1), axis=FWD, clav=-4 + 28 * t)
    return P


@move("dumbbell-shrug", 148, 8, pri=["traps"])
def _(t):
    P = shrug(t)
    P["gear"] = dumbbells
    return P


@move("barbell-shrug", 148, 8, pri=["traps"])
def _(t):
    P = shrug(t)
    for s in "LR":
        P["hand"][s].update(up=nrm(V3(SX[s] * 0.10, -0.24, -1)), fore=nrm(V3(SX[s] * 0.02, -0.24, -1)), axis=(-SX[s], 0, 0))
    P["gear"] = lambda g, at: g.barbell(grips(at))
    return P


@move("hyperextensions-back-extensions", 112, 10)
def _(t):
    line = 42
    P = body((0, 0.98), line + 18 * t, line + 74 * t, line + 66 * t)
    leg = rx(line) @ DOWN
    nf = rx(line) @ FWD
    for s in "LR":
        P["foot"][s] = dict(up=leg + V3(SX[s] * 0.08, 0, 0), fore=leg, pole=nf, R=rx(line - 6))
        P["hand"][s] = dict(pos=look(P)["chest"] + P["Rc"] @ V3(-SX[s] * 0.06, -0.235 - (0.03 if s == "L" else 0), 0.02), axis=P["Rc"] @ nrm(V3(-SX[s] * 0.3, 0, 1)),
                            fingers=P["Rc"] @ V3(-SX[s], 0, 0.35), pole=P["Rc"] @ V3(SX[s] * 0.8, -0.5, -0.8), flat=True, clav=0)

    def gear(g, at):
        pad = at["hip"] + leg * 0.10 + nf * 0.165
        for sx in (-0.10, 0.10):
            g.box(pad + V3(sx, 0, 0), (0.17, 0.08, 0.26), rx(line), bevel=0.03)
        an = (at["ankleL"] + at["ankleR"]) / 2
        base = V3(0, an[1] - 0.05, 0.04)
        g.beam(pad + nf * 0.05, base + V3(0, 0.12, 0.0), 0.06)
        g.beam(pad + nf * 0.05, (0, pad[1] - 0.10, 0.04), 0.05)
        g.box((0, (an[1] + pad[1]) / 2 - 0.02, 0.025), (0.09, an[1] - pad[1] + 0.55, 0.05), mat="frame")
        for y in (pad[1] - 0.2, an[1] + 0.16):
            g.box((0, y, 0.02), (0.56, 0.08, 0.04), mat="frame")
        R = rx(line - 6)
        g.box(an + R @ V3(0, -0.07, -0.092), (0.44, 0.30, 0.03), R, "step", 0.008)
        roll = an - leg * 0.05 - nf * 0.095
        g.disc(roll, (1, 0, 0), 0.05, 0.40, "pad", 0.012)
        g.beam(an + R @ V3(0, 0.08, -0.10), (0, an[1] + 0.1, 0.05), 0.05)
        g.beam(roll + V3(0.215, 0, 0), an + R @ V3(0.215, 0.02, -0.10), 0.03)
        g.beam(roll - V3(0.215, 0, 0), an + R @ V3(-0.215, 0.02, -0.10), 0.03)
    P["gear"] = gear
    return P


@move("barbell-deadlift", 110, 8)
def _(t):
    P = body((0.25 * (1 - t) ** 1.2 + 0.01, 0.8), 64 * (1 - t) + 1, 61 * (1 - t) + 1, 26 * (1 - t),
             feet={s: foot(s, 0.13, 0.0, 12) for s in "LR"})
    at = shift(P, "shoL", (None, None, 0.803 + (1.397 - 0.803) * t))
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=-0.175, x=0.25), axis=(-SX[s], 0, 0), pole=(SX[s] * 0.4, 1, 0), clav=0)
    P["gear"] = lambda g, at: g.barbell(grips(at), plate=0.205)
    return P


@move("stiff-legged-barbell-deadlift", 112)
def _(t):
    P = hinge(t, 0.25, lambda s: V3(-SX[s], 0, 0), pit=84, knee=0.03)
    P["gear"] = lambda g, at: g.barbell(grips(at), plate=0.2)
    return P


@move("superman", 74, 12)
def _(t):
    P = body((0.0, 0.180 - 0.030 * t), 90 - 3 * t, 92 - 26 * t, 80 - 24 * t)
    for s in "LR":
        d = nrm(V3(SX[s] * 0.05, 1, -0.03 + 0.27 * t))
        P["foot"][s] = dict(up=d, fore=nrm(d + V3(0, 0, 0.02 * t)), plantar=52, pole=DOWN)
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.16, -1, -0.10 + 0.52 * t)), fore=nrm(V3(SX[s] * 0.04, -1, -0.10 + 0.50 * t)), axis=(-SX[s], 0, 0),
                            curl=(6, 6, 4), clav=16)
    return P


# ------------------------------------------------------------------ ombros
def seated_bench(top=0.46, lean=-7):
    P = body((0, top + 0.105), lean - 2, lean, lean * 0.3)
    P["foot"] = {s: foot(s, 0.20, -0.42, 16) for s in "LR"}
    return P


@move("arnold-dumbbell-press", 28, 8)
def _(t):
    P = seated_bench()
    at = look(P)
    k = smooth(t, 0, 1)
    b = math.radians(180 * smooth(t, 0.02, 0.75))
    for s in "LR":
        sx = SX[s]
        r = mix((-0.05, -0.245, 0.06), (-0.03, -0.02, 0.60), t) + V3(0.17, 0.10, 0) * math.sin(math.pi * k)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(sx * r[0], r[1], r[2]), axis=(sx * math.cos(b), math.sin(b) + 0.001, 0),
                            pole=(sx * (0.25 + 0.7 * k), -0.6 + 0.3 * k, -1), clav=2 + 20 * t)
    P["gear"] = lambda g, at: (g.bench(-0.24, 0.09, 0.46, back=(80, 0.72)), dumbbells(g, at))
    return P


@move("machine-shoulder-military-press", 34, 10)
def _(t):
    hip = (0.20, 0.62)
    P = body(hip, -9, -7, -2)
    P["foot"] = {s: foot(s, 0.18, -0.23, 14) for s in "LR"}
    at = look(P)
    for s in "LR":
        r = mix((0.15, -0.09, 0.11), (0.03, -0.09, 0.57), t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=(-SX[s], 0, 0), pole=(SX[s] * 0.9, -0.2, -1), clav=4 + 16 * t)

    def gear(g, at):
        seat_machine(g, hip, -8, 0.78)
        for s in "LR":
            sx = SX[s]
            h = at["grip" + s]
            out = V3(sx * 0.46, h[1], h[2])
            piv = V3(sx * 0.46, 0.56, 1.30)
            g.rod(h - V3(sx * 0.06, 0, 0), out, 0.017, "iron")
            g.beam(out, piv, 0.05)
            g.disc(piv, (1, 0, 0), 0.06, 0.07, "frame", 0.006)
            g.beam(piv, (sx * 0.46, 0.56, 0.03), 0.06)
            g.box((sx * 0.46, 0.40, 0.025), (0.07, 0.75, 0.05), mat="frame")
        g.beam((-0.46, 0.56, 1.0), (0.46, 0.56, 1.0), 0.055)
        for i in range(9):
            g.box((0, 0.56, 0.10 + 0.05 * i), (0.26, 0.12, 0.044), mat="iron", bevel=0.005)
    P["gear"] = gear
    return P


@move("front-dumbbell-raise", 48, 6)
def _(t):
    P = body(chest=-1 - 2 * t, head=1)
    a = 12 + 78 * t
    for s in "LR":
        P["hand"][s] = dict(up=nrm(down_fwd(a - 4, SX[s], 0.03)), fore=nrm(down_fwd(a + 8, SX[s], 0.0)), axis=(-SX[s], 0, 0), clav=8 * t)
    P["gear"] = dumbbells
    return P


@move("seated-side-lateral-raise", 24, 8)
def _(t):
    P = seated_bench(lean=2)
    a = math.radians(12 + 75 * t)
    for s in "LR":
        sx = SX[s]
        P["hand"][s] = dict(up=nrm(V3(sx * math.sin(a), -0.06 - 0.10 * t, -math.cos(a))),
                            fore=nrm(V3(sx * math.sin(a), -0.16 - 0.14 * t, -math.cos(a) - 0.04)), axis=FWD + V3(0, 0, -0.05), clav=12 * t)
    P["gear"] = lambda g, at: (g.bench(-0.16, 0.95, 0.46), dumbbells(g, at))
    return P


@move("reverse-flyes", 146, 22)
def _(t):
    P = body((0.20, 0.85), 66, 66, 40, feet={s: foot(s, 0.13, 0.02, 10) for s in "LR"})
    at = look(P)
    a = math.radians(5 + 79 * t)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + nrm(V3(SX[s] * math.sin(a), -0.10, -math.cos(a))) * 0.565, axis=FWD,
                            pole=(SX[s] * 0.6, 0.7, 0.6), clav=0, prot=8 - 20 * t)
    P["gear"] = dumbbells
    return P


@move("cable-rear-delt-fly", 158, 10)
def _(t):
    P = body(chest=0, head=0, feet=dict(L=foot("L", 0.12, -0.10, 8), R=foot("R", 0.13, 0.10, 14)))
    at = look(P)
    a = math.radians(-42 + 128 * t)
    for s in "LR":
        sh = at["sho" + s]
        P["hand"][s] = dict(pos=V3(sh[0] + SX[s] * 0.555 * math.sin(a), sh[1] - 0.555 * math.cos(a), sh[2] + (0.02 if s == "L" else -0.05) * (1 - t)),
                            axis=UP, pole=(SX[s], 0.6, -0.3), clav=2, prot=12 - 28 * t)

    def gear(g, at):
        for s in "LR":
            sx = SX[s]
            pul = V3(sx * 0.98, -0.42, 1.52)
            o = "R" if s == "L" else "L"
            g.cable(at["grip" + o], pul)
            g.disc(at["grip" + o], at["axis" + o], 0.022, 0.05, "iron", 0.006)
            g.disc(pul, (0, 0, 1), 0.045, 0.03, "iron", 0.004, fit=False)
            for y in (-0.55, -0.29):
                g.beam((sx * 1.10, y, 0), (sx * 1.10, y, 2.0), 0.05, fit=False)
            g.beam(pul, (sx * 1.10, -0.42, 1.52), 0.04, fit=False)
            for i in range(9):
                g.box((sx * 1.10, -0.42, 0.10 + 0.05 * i), (0.12, 0.2, 0.044), mat="iron", bevel=0.005, fit=False)
        g.beam((-1.10, -0.42, 2.0), (1.10, -0.42, 2.0), 0.06, fit=False)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ braços
@move("dumbbell-bicep-curl", 32, 6)
def _(t):
    P = curl_pose()
    for s in "LR":
        up, fo = curl_arm(s, t)
        P["hand"][s] = dict(up=up, fore=fo, axis=nrm(neutral(fo) * max(0.0, 0.5 - t) + V3(SX[s], 0, 0) * (0.5 + t)))
    P["gear"] = dumbbells
    return P


@move("cable-hammer-curls-rope-attachment", 62, 8)
def _(t):
    P = body((0.02, None), 0, -2, 2)
    for s in "LR":
        up, fo = curl_arm(s, 0.10 + 0.88 * t, 0.06)
        fo = nrm(fo + V3(-SX[s] * 0.10, 0, 0))
        P["hand"][s] = dict(up=up, fore=fo, axis=nrm(neutral(fo)))

    def gear(g, at):
        pul = V3(0, -0.62, 0.14)
        rope_up(g, at, pul)
        g.pulley(pul)
        g.tower(0, -0.76, 1.7)
    P["gear"] = gear
    return P


def rope_up(g, at, pulley):
    """Corda puxada de baixo: os nós ficam acima das mãos e a corda desce até o cabo."""
    m = grips(at)
    d = nrm(np.asarray(pulley, float) - m)
    knot = m + d * 0.20
    for s in "LR":
        h = at["grip" + s]
        a = at["axis" + s]
        g.rod(h + a * 0.075, h - a * 0.05, 0.012, "rope")
        g.rod(h - a * 0.05, knot, 0.012, "rope")
        g.disc(h + a * 0.075, a, 0.02, 0.03, "iron", 0.004)
    g.cable(knot, pulley)


@move("machine-preacher-curls", 58, 10)
def _(t):
    hip = (0.16, 0.60)
    P = body(hip, 10, 17, 12)
    P["foot"] = {s: foot(s, 0.17, -0.22, 14) for s in "LR"}
    ua = nrm(V3(0, -0.80, -0.60))
    for s in "LR":
        P["hand"][s] = dict(up=ua, fore=nrm(down_fwd(62 + 108 * t)), axis=(SX[s], 0, 0), clav=2, prot=10)

    def gear(g, at):
        g.box((0, hip[0] - 0.02, hip[1] - 0.14), (0.36, 0.36, 0.07), bevel=0.025)
        g.beam((0, hip[0], hip[1] - 0.17), (0, hip[0], 0.03), 0.07)
        g.box((0, 0.0, 0.025), (0.5, 0.95, 0.05), mat="frame", bevel=0.01)
        mid = (at["shoL"] + at["shoR"] + at["elbowL"] + at["elbowR"]) / 4
        a = math.degrees(math.atan2(0.60, 0.80))
        R = rx(a)
        g.box(mid + R @ V3(0, -0.06, -0.085), (0.52, 0.33, 0.07), R, bevel=0.025)
        g.beam(mid + R @ V3(0, -0.06, -0.12), (0, -0.34, 0.04), 0.07)
        el = (at["elbowL"] + at["elbowR"]) / 2
        m = grips(at)
        for sx in (-0.33, 0.33):
            g.disc(el + V3(sx, 0, 0), (1, 0, 0), 0.055, 0.05, "frame", 0.006)
            g.beam(el + V3(sx, 0, 0), m + V3(sx, 0, 0), 0.04)
            g.beam(el + V3(sx, 0, 0), mid + V3(sx * 0.7, -0.08, -0.16), 0.035)
        g.rod(m - V3(0.33, 0, 0), m + V3(0.33, 0, 0), 0.016, "iron")
    P["gear"] = gear
    return P


@move("triceps-pushdown", 128, 8)
def _(t):
    P = body((0.02, None), 9, 11, 6, feet={s: foot(s, 0.13, -0.02, 10) for s in "LR"})
    for s in "LR":
        fo = nrm(down_fwd(108 - 96 * t, SX[s], -0.10))
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.05, -0.10, -1)), fore=fo, axis=(-SX[s], 0, 0), clav=-2)

    def gear(g, at):
        m = grips(at)
        pul = V3(0, -0.52, 1.98)
        d = nrm(pul - m)
        g.rod(m - V3(0.24, 0, 0), m + V3(0.24, 0, 0), 0.015)
        g.rod(m, m + d * 0.08, 0.01)
        g.cable(m + d * 0.08, pul)
        g.pulley(pul)
        g.beam(pul + V3(0, 0, 0.05), (0, -0.80, 2.03), 0.05, fit=False)
        g.tower(0, -0.70, 2.08)
    P["gear"] = gear
    return P


@move("tricep-dumbbell-kickback", 112, 14)
def _(t):
    P = body((0.30, 0.925), 78, 82, 60)
    at = look(P)
    P["foot"] = dict(L=foot("L", 0.24, 0.20, 10), R=dict(pos=(-0.12, 0.71, 0.505), R=rx(168), pole=V3(0, -0.3, -1)))
    P["hand"]["R"] = dict(pos=(-0.17, at["shoR"][1] - 0.02, 0.462), axis=V3(1, 0, 0), fingers=FWD, pole=(-1, 0.3, 0), flat=True, clav=0)
    a = math.radians(-14 + 100 * t)
    fo = V3(0, math.sin(a), -math.cos(a))
    P["hand"]["L"] = dict(up=nrm(V3(0.12, 1, 0.06)), fore=fo, axis=nrm(neutral(fo)), clav=0, prot=-10)

    def gear(g, at):
        g.bench(at["shoR"][1] - 0.22, 0.80, 0.44, x=-0.13)
        g.dumbbell(at["gripL"], at["axisL"])
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ pernas e glúteos
@move("front-barbell-squat", 46)
def _(t):
    P = squat(t, lean=17, over=-0.02)
    b = look(P)["chest"] + P["Rc"] @ (V3(0, SHO[1] - 0.115, SHO[2] + 0.025) - hd("spine01"))
    y = mix(-0.115, -0.10, t)
    P["p"][1] += y - b[1]
    b[1] = y
    for s in "LR":
        P["hand"][s] = dict(pos=b + V3(SX[s] * 0.25, -0.005, 0.0), axis=(-SX[s], 0, 0), fingers=P["Rc"] @ V3(0, 0.75, 0.6),
                            pole=P["Rc"] @ V3(SX[s] * 0.15, -1, -0.35), curl=(40, 45, 25), clav=8, prot=8)
    P["gear"] = lambda g, at: g.barbell(b, plate=0.2)
    return P


@move("hack-squat", 62, 10)
def _(t):
    lean = -34
    R = rx(lean)
    u, f = R @ UP, R @ FWD
    ank = V3(0, -0.52, 0.235)
    hip = ank - f * 0.14 + u * (0.835 - 0.36 * t)
    P = body(hip[1:], lean, lean, lean + 14)
    at = look(P)
    for s in "LR":
        P["foot"][s] = dict(pos=ank + V3(SX[s] * 0.17, 0, 0), R=rz(SX[s] * 8) @ rx(-22), pole=f + V3(SX[s] * 0.35, 0, 0))
        P["hand"][s] = dict(pos=at["sho" + s] + R @ V3(SX[s] * 0.05, -0.20, 0.10), axis=R @ UP, pole=R @ V3(SX[s] * 0.7, 0.1, -1), clav=2)

    def gear(g, at):
        c = at["hip"] + R @ V3(0, 0.135, 0.22)
        g.box(c, (0.34, 0.07, 0.86), R, bevel=0.025)
        for s in "LR":
            q = at["sho" + s] + R @ V3(-SX[s] * 0.045, 0.02, 0.105)
            g.box(q, (0.11, 0.24, 0.07), R, bevel=0.025)
            g.rod(at["grip" + s] - u * 0.07, at["grip" + s] + u * 0.07, 0.015, "iron")
            g.beam(at["grip" + s] + u * 0.07, q + u * 0.02, 0.03)
            sx = SX[s]
            low = V3(sx * 0.27, -0.12, 0.10)
            g.beam(low, low + u * 1.95, 0.05)
            g.beam(low + u * 1.92, (sx * 0.27, low[1] + u[1] * 1.92 + 0.12, 0.03), 0.05)
            g.box((sx * 0.27, 0.30, 0.025), (0.06, 1.95, 0.05), mat="frame")
            car = c + R @ V3(sx * 0.27, 0.06, 0.05)
            g.rod(car, car + V3(sx * 0.24, 0, 0), 0.02)
            for k in range(2):
                g.disc(car + V3(sx * (0.13 + 0.045 * k), 0, 0), (1, 0, 0), 0.17, 0.038)
        g.beam(c + R @ V3(-0.29, 0.06, 0.05), c + R @ V3(0.29, 0.06, 0.05), 0.05)
        g.box(ank + rx(-22) @ V3(0, -0.06, -0.10), (0.62, 0.42, 0.04), rx(-22), "step", 0.01)
        g.beam(ank + V3(0, 0, -0.12), (0, -0.50, 0.03), 0.08)
    P["gear"] = gear
    return P


@move("dumbbell-step-ups", 62, 8)
def _(t):
    top = 0.42
    k = smooth(t, 0.0, 0.8)
    r = smooth(t, 0.30, 1.0)
    fl = foot("L", 0.10, -0.36, 6, z=top)
    fr = foot("R", 0.10, 0.02 - 0.38 * r, 6, 34 * math.sin(math.pi * min(1, r * 1.05)) * (r < 0.95), z=top * smooth(r, 0.0, 0.75) + 0.05 * math.sin(math.pi * r))
    hz = 0.905 + (top + 0.929 - 0.905) * k
    fr["pos"][2] = max(fr["pos"][2], hz - 0.835)
    P = body((-0.07 - 0.27 * k, hz), 15 * (1 - k) + 1, 15 * (1 - k), 3, feet=dict(L=fl, R=fr))
    carry(P)

    def gear(g, at):
        dumbbells(g, at)
        g.box((0, -0.45, top - 0.03), (0.62, 0.42, 0.06), mat="pad", bevel=0.02)
        for sx in (-0.26, 0.26):
            for y in (-0.62, -0.28):
                g.beam((sx, y, 0), (sx, y, top - 0.06), 0.045)
    P["gear"] = gear
    return P


@move("barbell-glute-bridge", 68, 12)
def _(t):
    th = 27 * t
    P = body((0, 0.3), -90 - th, -90 - th * 0.75, -88)
    at = shift(P, "chest", (None, 0.30, 0.100 + 0.01 * t))
    P["foot"] = {s: foot(s, 0.15, -0.53, 10, pole=V3(SX[s] * 0.15, -0.4, 1)) for s in "LR"}
    b = at["hip"] + P["Rp"] @ V3(0, -0.17, 0.05)
    for s in "LR":
        P["hand"][s] = dict(pos=b + V3(SX[s] * 0.36, 0, 0), axis=(-SX[s], 0, 0), pole=(SX[s], 0.6, -0.1), clav=0)
    P["gear"] = lambda g, at: (g.barbell(b, plate=0.2), g.disc(b, (1, 0, 0), 0.045, 0.34, "pad", 0.01))
    return P


def hip_machine(a, side):
    hip = (0.20, 0.66)
    P = body(hip, -13, -10, -2)
    r = math.radians(a)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * math.sin(r), -math.cos(r), 0.02)), fore=nrm(V3(SX[s] * 0.02, -0.10, -1)), plantar=0,
                            pole=V3(SX[s] * math.sin(r), -math.cos(r), 0))
        P["hand"][s] = dict(pos=(SX[s] * 0.25, hip[0] - 0.02, hip[1] - 0.10), axis=FWD, pole=(SX[s], 1, 0), clav=0)

    def gear(g, at):
        seat_machine(g, hip, -12)
        piv = V3(0, hip[0] - 0.30, hip[1] - 0.24)
        g.beam((0, hip[0], hip[1] - 0.24), piv, 0.06)
        for s in "LR":
            sx = SX[s]
            th = nrm(P["foot"][s]["up"])
            out = nrm(np.cross(UP, th)) * sx * side
            q = at["knee" + s] - th * 0.07 + out * 0.105
            Rk = np.stack([nrm(np.cross(UP, th)), -th, UP], 1)
            g.box(q, (0.06, 0.24, 0.16), Rk, bevel=0.025)
            g.beam(q + out * 0.03 + V3(0, 0, -0.06), V3(q[0] + out[0] * 0.03, q[1], piv[2]), 0.035)
            g.beam(V3(q[0] + out[0] * 0.03, q[1], piv[2]), piv, 0.045)
            g.rod((sx * 0.25, hip[0] + 0.05, hip[1] - 0.10), (sx * 0.25, hip[0] - 0.09, hip[1] - 0.10), 0.014)
            g.rod((sx * 0.25, hip[0] + 0.05, hip[1] - 0.10), (sx * 0.12, hip[0] + 0.05, hip[1] - 0.13), 0.014)
            an = at["ankle" + s]
            g.box(an + V3(0, -0.06, -0.09), (0.12, 0.26, 0.025), mat="step", bevel=0.006)
            g.beam(an + V3(0, 0.0, -0.10), piv + V3(0, 0, -0.03), 0.03)
    P["gear"] = gear
    return P


@move("thigh-abductor", 34, 28, pri=["abductors", "glutes"])
def _(t):
    return hip_machine(5 + 31 * t, 1)


@move("thigh-adductor", 24, 24, pri=["adductors"])
def _(t):
    return hip_machine(36 - 30 * t, -1)


# ------------------------------------------------------------------ abdômen
@move("plank", 70, 10)
def _(t):
    P = plank_line(7.4 + 0.5 * t, 0.80, chest=1.2 * t)
    for s in "LR":
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.04, 0.05, -1)), fore=nrm(V3(-SX[s] * 0.18, -1, 0)), axis=nrm(V3(-SX[s] * 0.5, 0, 0.9)), clav=0)
    return P


@move("crunches", 66, 14)
def _(t):
    P = body((0, 0.105), -90 + 3 * t, -90 + 36 * t, -86 + 40 * t)
    P["foot"] = {s: foot(s, 0.13, -0.50, 8, pole=V3(SX[s] * 0.05, -0.4, 1)) for s in "LR"}
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["head"] + P["Rh"] @ V3(SX[s] * 0.110, -0.005, 0.075), axis=P["Rh"] @ nrm(V3(0, 0.25, 1)), fingers=P["Rh"] @ V3(-SX[s] * 0.55, 0.7, 0.45),
                            pole=P["Rc"] @ V3(SX[s], -0.25, 0.35), flat=True, curl=(20, 20, 10), clav=8)
    return P


@move("dead-bug", 64, 16, cycle=16)
def _(u):
    P = body((0, 0.105), -90, -90, -86)
    for s, k in (("L", bump(u * 2)), ("R", bump(u * 2 - 1))):
        o = "R" if s == "L" else "L"
        P["foot"][s] = dict(up=nrm(mix((SX[s] * 0.04, -0.05, 1), (SX[s] * 0.02, -1, 0.20), k)), fore=nrm(V3(0, -1, 0.02 + 0.12 * k)), plantar=0,
                            pole=nrm(mix(UP, UP, k)))
        a = math.radians(2 + 80 * k)
        d = V3(SX[o] * 0.02, math.sin(a), math.cos(a))
        P["hand"][o] = dict(up=d, fore=d, axis=nrm(V3(0, math.cos(a), -math.sin(a))), pole=(SX[o], 0, 0), curl=(8, 8, 5), clav=18 * k)
    return P


@move("ab-roller", 74, 10)
def _(t):
    hip = mix((0.40, 0.482), (0.115, 0.335), t)
    P = body(hip, 58 + 10 * t, 80 - 6 * t, 78 - 22 * t)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.11, 0.885, 0.085), R=rx(164), pole=V3(0, -1, -0.45))
        P["hand"][s] = dict(pos=(SX[s] * 0.115, -0.09 - 0.655 * t, 0.095), axis=(-SX[s], 0, 0), pole=(SX[s] * 0.4, 1, 0.2), clav=2 + 14 * t)

    def gear(g, at):
        m = grips(at)
        g.rod(m - V3(0.18, 0, 0), m + V3(0.18, 0, 0), 0.014, "iron")
        g.disc(m, (1, 0, 0), 0.093, 0.05, "pad", 0.012)
        g.disc(m, (1, 0, 0), 0.05, 0.056, "steel", 0.004)
        g.box((0, 0.66, 0.012), (0.55, 0.62, 0.024), mat="pad", bevel=0.008)
    for s in "LR":
        P["foot"][s]["pos"] = P["foot"][s]["pos"] + V3(0, 0, 0.012)
    P["gear"] = gear
    return P


@move("russian-twist", 28, 16, cycle=16)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = body((0.12, 0.110), -32, 0, 0)
    P["Rc"] = rx(-28) @ rz(40 * w)
    P["Rh"] = rx(-6) @ rz(26 * w)
    P["foot"] = {s: foot(s, 0.11, -0.52, 6, pole=V3(SX[s] * 0.08, -0.3, 1)) for s in "LR"}
    at = look(P)
    c = (at["shoL"] + at["shoR"]) / 2 + P["Rc"] @ V3(0.05 * w, -0.40, -0.17)
    for s in "LR":
        P["hand"][s] = dict(pos=c + P["Rc"] @ V3(SX[s] * 0.028, 0, 0), axis=P["Rc"] @ nrm(V3(0, -0.45, 0.9)), pole=P["Rc"] @ V3(SX[s] * 0.7, 0.3, -1), curl=(35, 45, 30), clav=0, prot=8)
    return P


# ------------------------------------------------------------------ condicionamento
@move("jumping-jacks", 16, 6, cycle=14)
def _(u):
    k = (1 - math.cos(2 * math.pi * u)) / 2
    hop = 0.05 * abs(math.sin(2 * math.pi * u))
    x = 0.10 + 0.27 * k
    P = body((0.0, 0.925 - 0.045 * k + hop), 0, 0, 0, feet={s: foot(s, x, -0.02, 10, 200 * hop, hop) for s in "LR"})
    a = math.radians(10 + 152 * k)
    for s in "LR":
        d = V3(SX[s] * math.sin(a), -0.06, -math.cos(a))
        P["hand"][s] = dict(up=nrm(d), fore=nrm(d + V3(-SX[s] * 0.12 * k, -0.08, 0.05)), axis=nrm(V3(-SX[s] * 0.02, -1, 0)), curl=(6, 6, 4))
    return P


@move("rope-jumping", 26, 6, cycle=12)
def _(u):
    hop = 0.055 * max(0.0, math.sin(math.pi * (u * 1.5 - 0.25))) if 1 / 6 < u < 5 / 6 else 0.0
    P = body((0.0, 0.915 + hop), 1, 1, 0, feet={s: foot(s, 0.09, -0.02, 8, 16 + 260 * hop, hop) for s in "LR"})
    f = 2 * math.pi * u
    for s in "LR":
        P["hand"][s] = dict(pos=V3(SX[s] * (0.345 + 0.012 * math.cos(f)), -0.09 + 0.02 * math.sin(f), 0.98 + hop * 0.6), axis=nrm(V3(SX[s] * 0.85, -0.45, 0)),
                            pole=(SX[s] * 0.25, 1, -0.2), clav=0)

    def gear(g, at):
        d = V3(0, -math.sin(f), math.cos(f))
        tips = {}
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            tips[s] = h + a * 0.10
            g.rod(h - a * 0.05, tips[s], 0.014, "iron")
        m = (tips["L"] + tips["R"]) / 2
        half = (tips["L"] - tips["R"]) / 2
        pts = []
        for i in range(29):
            q = math.pi * i / 28
            c = math.cos(q)
            pts.append(m + half * np.sign(c) * abs(c) ** 0.8 + d * (0.985 + hop * 0.6 - 0.0) * math.sin(q) ** 0.75)
        for a, b in zip(pts, pts[1:]):
            g.rod(a, b, 0.0065, "rope")
    P["gear"] = gear
    return P


@move("bicycling-stationary", 70, 8, cycle=12)
def _(u):
    hip, crank = V3(0, 0.10, 1.00), V3(0, -0.10, 0.36)
    P = body(hip[1:], 20, 32, 14)
    pedals = {}
    for s, ph in (("L", 0.0), ("R", 0.5)):
        f = 2 * math.pi * (u + ph)
        ped = crank + V3(SX[s] * 0.12, -0.165 * math.sin(f), 0.165 * math.cos(f))
        pedals[s] = ped
        pt = 14 + 10 * math.sin(f + 2.4)
        R = rx(pt)
        P["foot"][s] = dict(pos=ped + R @ ((ANK - BALL) * V3(0, 1, 1)) + V3(SX[s] * 0.01, 0, 0.022), R=R, pole=V3(SX[s] * 0.03, -1, 0.2))
        P["hand"][s] = dict(pos=(SX[s] * 0.19, -0.50, 1.16), axis=nrm(V3(0, -0.75, 0.65)), pole=(SX[s] * 0.5, 0.6, -1), clav=0, prot=6)

    def gear(g, at):
        g.box((0, hip[1] + 0.02, hip[2] - 0.115), (0.17, 0.27, 0.06), mat="pad", bevel=0.028)
        g.beam((0, hip[1] + 0.02, hip[2] - 0.13), (0, 0.02, 0.30), 0.05)
        g.box((0, -0.12, 0.30), (0.10, 0.95, 0.14), mat="frame", bevel=0.03)
        g.disc((0, -0.52, 0.36), (1, 0, 0), 0.25, 0.07, "iron", 0.015)
        g.beam((0, -0.50, 0.36), (0, -0.46, 1.08), 0.06)
        g.rod((-0.19, -0.46, 1.08), (0.19, -0.46, 1.08), 0.016, "iron")
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.09, h + a * 0.09, 0.016, "iron")
            c = crank + V3(SX[s] * 0.075, 0, 0)
            g.beam(c, pedals[s] - V3(SX[s] * 0.045, 0, 0), 0.028)
            g.box(pedals[s] + V3(0, 0, 0.005), (0.10, 0.09, 0.022), mat="iron", bevel=0.005)
        g.disc(crank, (1, 0, 0), 0.10, 0.13, "frame", 0.01)
        g.box((0, -0.50, 1.18), (0.20, 0.05, 0.14), rx(-25), "iron")
        for y in (-0.55, 0.32):
            g.box((0, y, 0.025), (0.52, 0.08, 0.05), mat="frame")
            g.beam((0, y, 0.04), (0, y * 0.9, 0.28), 0.06)
    P["gear"] = gear
    return P


BURPEE = [  # fase, quadril (y, z), pelve, tronco, cabeça, pé (y, z, calcanhar), mão (x, y, z), mão no chão?, braço no alto?
    (0.00, (0.0, 0.925), 0, 0, 0, (-0.02, 0, 0), (0.24, -0.04, 0.87), 0, 0),
    (0.15, (0.20, 0.40), 66, 70, 40, (0.02, 0, 34), (0.22, -0.40, 0.048), 1, 0),
    (0.28, (0.02, 0.445), 72, 72, 58, (0.99, 0, 74), (0.22, -0.40, 0.048), 1, 0),
    (0.38, (-0.02, 0.215), 85, 85, 70, (0.99, 0, 74), (0.22, -0.40, 0.048), 1, 0),
    (0.48, (0.02, 0.445), 72, 72, 58, (0.99, 0, 74), (0.22, -0.40, 0.048), 1, 0),
    (0.61, (0.20, 0.40), 66, 70, 40, (0.02, 0, 34), (0.22, -0.40, 0.048), 1, 0),
    (0.74, (0.0, 0.925), 2, 0, -4, (-0.02, 0, 12), (0.30, -0.30, 1.62), 0, 1),
    (0.83, (0.0, 1.06), 0, -3, -8, (-0.02, 0.135, 38), (0.22, -0.06, 1.985), 0, 1),
    (0.92, (0.0, 0.885), 6, 6, 0, (-0.02, 0, 4), (0.36, -0.25, 1.25), 0, 0.4),
    (1.00, (0.0, 0.925), 0, 0, 0, (-0.02, 0, 0), (0.24, -0.04, 0.87), 0, 0),
]


@move("burpees", 66, 8, cycle=24)
def _(u):
    i = max(k for k in range(len(BURPEE) - 1) if BURPEE[k][0] <= u)
    a, b = BURPEE[i], BURPEE[i + 1]
    k = (u - a[0]) / (b[0] - a[0])
    k = k * k * (3 - 2 * k)
    m = [mix(x, y, k) for x, y in zip(a[1:], b[1:])]
    hip, pel, ch, he, ft, hand, floor, high = m
    lift = 0.07 * math.sin(math.pi * k) if abs(a[5][0] - b[5][0]) > 0.5 else 0.0
    P = body(hip, float(pel), float(ch), float(he), feet={s: foot(s, 0.13, ft[0], 8, ft[2], ft[1] + lift, pole=V3(SX[s] * 0.2, -1, -0.1)) for s in "LR"})
    for s in "LR":
        sx = SX[s]
        ax = nrm(V3(-sx, 0, 0) * max(floor, high) + FWD * (1 - max(floor, high)) + V3(0, -0.001, 0))
        fi = nrm(FWD * floor + UP * high + DOWN * max(0.0, 1 - floor - high) + V3(0, -0.02, 0))
        P["hand"][s] = dict(pos=V3(sx * hand[0], hand[1], hand[2]), axis=ax, fingers=fi, flat=True, clav=float(18 * high),
                            pole=V3(sx * 0.6, 1 - 1.4 * high, 0.1 - 0.6 * high))
    return P
