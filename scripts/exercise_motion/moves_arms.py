"""Bíceps e antebraços. Usa os blocos dos demais arquivos."""


# ------------------------------------------------------------------ blocos
def spun(s, a, th):
    """Eixo da pega com o antebraço a `a` graus (0 = para baixo, 90 = para a frente); `th`: 0 palma para cima, 90 martelo, 180 palma para baixo."""
    th = math.radians(th)
    return nrm(X(s) * math.cos(th) + nrm(neutral(down_fwd(a))) * math.sin(th))


def flex(P, k, th=0.0, up=(-3, 9), a=(10, 136), out=(0.12, 0.06), xin=0.0, sides="LR", clav=0, **kw):
    """Flexão do cotovelo: k=0 braço estendido, k=1 dobrado."""
    q = mix(*a, k)
    for s in sides:
        P["hand"][s] = dict(up=nrm(down_fwd(mix(*up, k)) + X(s, mix(*out, k))), fore=nrm(down_fwd(q) + X(s, xin)), axis=spun(s, q, th), clav=clav, **kw)
    return P


def curl_bar(plate=0.15, length=1.45):
    return lambda g, at: g.barbell(grips(at), plate=plate, length=length)


w_bar = lambda g, at: ez_bar(g, grips(at))
sit_bench = lambda g, at: g.bench(-0.20, 0.75, 0.45)


def seated():
    P = body((0.0, 0.555), 0, -1, 2)
    P["foot"] = {s: foot(s, 0.20, -0.42, 16) for s in "LR"}
    return P


def reclined():
    """Sentado no banco inclinado, com os braços livres ao lado."""
    P = body((0, 0.565), -38, -36, -22)
    P["foot"] = {s: foot(s, 0.11, -0.46, 8, pole=V3(SX[s] * 0.06, -0.7, 1)) for s in "LR"}
    return P


recline_bench = lambda g, at: g.bench(-0.25, 0.08, 0.46, back=(54, 0.72))


def low_pulley(tgt=(0, -0.66, 0.14)):
    return lambda g, at: (g.pulley(V3(*tgt)), g.tower(0, tgt[1] - 0.14, 1.7))


# ------------------------------------------------------------------ em pé
@move("hammer-curls", 40, 6)
def _(t):
    return gear_(flex(curl_pose(), t, 90), bells)


@move("cross-body-hammer-curl", 30, 6, cycle=16)
def _(u):
    P = curl_pose()
    for s, k in (("L", bump(u * 2)), ("R", bump(u * 2 - 1))):
        flex(P, k, 90, (-3, 12), (8, 128), xin=-0.75 * k, sides=s, out=(0.14, 0.02))
    return gear_(P, bells)


@move("standing-dumbbell-reverse-curl", 32, 6)
def _(t):
    return gear_(flex(curl_pose(), t, 172, a=(10, 128)), bells)


@move("zottman-curl", 32, 6, cycle=30)
def _(u):
    k, th = keyed(u, [(0, 0, 80), (0.40, 1, 0), (0.50, 1, 0), (0.60, 1, 172), (0.90, 0.02, 172), (1, 0, 80)])
    return gear_(flex(curl_pose(), float(k), float(th), a=(10, 130)), bells)


def outward(P, k, turn=0.62):
    """Rosca com os antebraços abertos para os lados."""
    a = math.radians(10 + 122 * k)
    for s in "LR":
        w = nrm(V3(SX[s] * mix(0.10, turn * 1.3, float(smooth(k, 0, 0.7))), -1 + 0.55 * k, 0))
        fo = w * math.sin(a) - UP * math.cos(a)
        flat_ = nrm(np.cross(w, UP)) * -SX[s]
        flat_ = flat_ if flat_[0] * SX[s] > 0 else -flat_
        side = nrm(np.cross(flat_, fo))
        side = side if side[1] < 0 or k > 0.3 else -side
        q = float(smooth(k, 0.05, 0.55))
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.14, 0.03 - 0.10 * k, -1)), fore=fo, axis=nrm(mix(nrm(neutral(down_fwd(10))), flat_, q)))
    return P


@move("standing-inner-biceps-curl", 14, 6)
def _(t):
    return gear_(outward(curl_pose(), t), bells)


@move("seated-dumbbell-inner-biceps-curl", 16, 8)
def _(t):
    return gear_(outward(seated(), t), sit_bench, bells)


@move("incline-inner-biceps-curl", 24, 10)
def _(t):
    return gear_(outward(reclined(), t), recline_bench, bells)


@move("wide-grip-standing-barbell-curl", 26, 6)
def _(t):
    return gear_(flex(curl_pose(), t, 0, a=(12, 134), out=(0.26, 0.14), xin=0.22), curl_bar(0.15, 1.6))


@move("close-grip-standing-barbell-curl", 34, 6)
def _(t):
    return gear_(flex(curl_pose(), t, 0, a=(14, 134), out=(0.02, 0.02), xin=-0.28), curl_bar())


@move("reverse-barbell-curl", 36, 6)
def _(t):
    return gear_(flex(curl_pose(), t, 180, a=(12, 126), out=(0.05, 0.05)), curl_bar())


@move("drag-curl", 74, 6)
def _(t):
    P = body((0.0, 0.919), 0, -3, 2)
    at = look(P)
    for s in "LR":
        z = mix(-0.555, -0.215, t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * 0.06, -0.135 - 0.02 * math.sin(math.pi * t), z), axis=X(s), pole=(SX[s] * 0.25, 1, 0.05), clav=0)
    return gear_(P, curl_bar())


@move("ez-bar-curl", 34, 6)
def _(t):
    return gear_(flex(curl_pose(), t, 14, a=(12, 134), out=(0.06, 0.05)), w_bar)


@move("close-grip-ez-bar-curl", 34, 6)
def _(t):
    return gear_(flex(curl_pose(), t, 14, a=(14, 134), out=(0.02, 0.02), xin=-0.28), w_bar)


@move("close-grip-ez-bar-curl-with-band", 28, 6)
def _(t):
    def band(g, at):
        m = grips(at)
        for sx in (-1, 1):
            g.rod(m + V3(sx * 0.40, 0, 0), (sx * 0.13, -0.05, 0.012), 0.009, "band")
        g.rod((-0.17, -0.05, 0.010), (0.17, -0.05, 0.010), 0.009, "band")
    return gear_(flex(curl_pose(), t, 14, a=(14, 132), out=(0.02, 0.02), xin=-0.28), w_bar, band)


@move("reverse-plate-curls", 34, 6)
def _(t):
    P = curl_pose()
    q = mix(34, 128, t)
    for s in "LR":
        f = down_fwd(q)
        P["hand"][s] = dict(up=nrm(down_fwd(mix(6, 12, t)) + X(s, 0.02)), fore=nrm(f + X(s, -0.22)), axis=nrm(X(s, -0.35) - f * 1.0), fingers=nrm(f * 0.45 - X(s, 0.9)), curl=(34, 44, 26))

    def part(g, at):
        f = down_fwd(q)
        n = nrm(np.cross(V3(1, 0, 0), f))
        plate_at(g, grips(at) + f * 0.05, n, 0.125)
    return gear_(P, part)


@move("standing-biceps-cable-curl", 58, 8)
def _(t):
    return gear_(flex(body((0.02, None), 0, -2, 2), t, 0, a=(16, 132), out=(0.05, 0.05)), straight((0, -0.66, 0.14)), low_pulley())


@move("reverse-cable-curl", 58, 8)
def _(t):
    return gear_(flex(body((0.02, None), 0, -2, 2), t, 180, a=(16, 124), out=(0.05, 0.05)), straight((0, -0.66, 0.14)), low_pulley())


@move("standing-one-arm-cable-curl", 50, 8)
def _(t):
    P = flex(body((0.02, None), 0, -1, 2), t, 0, a=(14, 134), sides="L")
    on_hip(P, "R")
    tgt = (0.20, -0.72, 0.14)
    return gear_(P, lambda g, at: (handle(g, at, "L", tgt, True), g.pulley(V3(*tgt)), g.tower(0.20, -0.86, 1.7)))


def side_cables(t, z, low=0.0):
    """Entre duas polias, braços abertos na linha dos ombros."""
    P = body((0.0, 0.919), 0, 0, 0, feet=dict(L=foot("L", 0.15, -0.10, 12), R=foot("R", 0.15, 0.12, 14)))
    a = math.radians(mix(4, 132, t))
    for s in "LR":
        P["hand"][s] = dict(up=nrm(V3(SX[s], -0.04, 0.05 + low)), fore=nrm(V3(SX[s] * math.cos(a), -0.05, math.sin(a) + 0.02)), axis=FWD, clav=8)

    def part(g, at):
        side_posts(g, 0.0, z)
        g.beam((-1.18, 0, 2.0), (1.18, 0, 2.0), 0.06, fit=False)
        for s in "LR":
            handle(g, at, s, V3(SX[s] * 1.05, 0.0, z), True)
    return gear_(P, part)


@move("overhead-cable-curl", 14, 8)
def _(t):
    return side_cables(t, 1.55)


@move("high-cable-curls", 30, 6)
def _(t):
    return side_cables(t, 1.86, 0.08)


# ------------------------------------------------------------------ sentado e inclinado
@move("seated-dumbbell-curl", 32, 8)
def _(t):
    return gear_(flex(seated(), t, 88 * (1 - float(smooth(t, 0.12, 0.6))), out=(0.16, 0.08)), sit_bench, bells)


@move("incline-dumbbell-curl", 46, 10)
def _(t):
    return gear_(flex(reclined(), t, 0, (-4, 4), (4, 128), out=(0.34, 0.32)), recline_bench, bells)


@move("incline-hammer-curls", 46, 10)
def _(t):
    return gear_(flex(reclined(), t, 90, (-4, 4), (4, 128), out=(0.34, 0.32)), recline_bench, bells)


@move("alternate-incline-dumbbell-curl", 46, 10, cycle=16)
def _(u):
    P = reclined()
    for s, k in (("R", bump(u * 2)), ("L", bump(u * 2 - 1))):
        flex(P, k, 88 * (1 - float(smooth(k, 0.05, 0.6))), (-4, 4), (4, 128), out=(0.34, 0.32), sides=s)
    return gear_(P, recline_bench, bells)


@move("flexor-incline-dumbbell-curls", 40, 10)
def _(t):
    P = flex(reclined(), t, 0, (-4, 4), (4, 124), out=(0.34, 0.32))
    for s in "LR":
        f = P["hand"][s]["fore"]
        P["hand"][s]["fingers"] = nrm(f - nrm(np.cross(X("L"), f)) * 0.22)
    # a mão encosta no disco de dentro: sobra mais peso para fora
    return gear_(P, recline_bench, lambda g, at: [g.dumbbell(at["grip" + s] + at["axis" + s] * 0.034, at["axis" + s]) for s in "LR"])


@move("barbell-curls-lying-against-an-incline", 46, 10)
def _(t):
    return gear_(flex(reclined(), t, 0, (22, 26), (30, 150), out=(0.06, 0.05)), recline_bench, curl_bar(0.14, 1.4))


def tucked(close=False):
    """Sentado, tronco inclinado e braço apoiado na parte interna da coxa."""
    P = body((0.06, 0.555), 46, 58, 40)
    P["foot"] = {s: foot(s, 0.32, -0.36, 30, pole=V3(SX[s] * 0.55, -1, 0.4)) for s in "LR"}
    return gear_(P, lambda g, at: g.bench(-0.12, 0.85, 0.45))


@move("concentration-curls", 24, 10)
def _(t):
    P = tucked()
    flex(P, t, 0, (6, 10), (8, 134), out=(0.12, 0.12), xin=-0.32 * t, sides="L")
    one_hand_low(P, look(P))
    return gear_(P, bell_L)


@move("seated-close-grip-concentration-barbell-curl", 26, 10)
def _(t):
    return gear_(flex(tucked(), t, 0, (10, 12), (26, 134), out=(0.0, 0.0), xin=-0.26), curl_bar(0.11, 1.25))


@move("standing-concentration-curl", 44, 10)
def _(t):
    P = body((0.24, 0.86), 66, 72, 46, feet={s: foot(s, 0.22, 0.0, 18) for s in "LR"})
    flex(P, t, 0, (2, 4), (4, 128), out=(0.10, 0.16), xin=-0.30 * t, sides="L")
    one_hand_low(P, look(P))
    return gear_(P, bell_L)


# ------------------------------------------------------------------ deitado
@move("lying-supine-dumbbell-curl", 60, 12)
def _(t):
    P = supine()
    a = mix(-146, -6, t)  # 0 = para cima, -90 = para os pés, -180 = para baixo
    for s in "LR":
        fo = nrm(yz(a) + X(s, 0.06))
        n = nrm(np.cross(V3(1, 0, 0), yz(a)))
        q = float(smooth(t, 0.1, 0.6))
        P["hand"][s] = dict(up=nrm(yz(-140) + X(s, 0.42)), fore=fo, axis=nrm(mix(-n, X(s), q)), clav=-4)
    return gear_(P, flat_, bells)


@move("lying-cable-curl", 66, 14)
def _(t):
    P = on_back(arms=False)
    a = mix(-86, 34, t)
    for s in "LR":
        P["hand"][s] = dict(up=nrm(yz(-97) + X(s, 0.10)), fore=nrm(yz(a) - X(s, 0.03)), axis=X(s), clav=0)
    tgt = (0, -1.16, 0.16)

    def part(g, at):
        g.box((0, -1.02, 0.12), (0.46, 0.05, 0.24), mat="step", bevel=0.01)
        g.tower(0, -1.24, 1.5)
        g.pulley(V3(0, -1.08, 0.30))
    return on_mat(gear_(P, straight((0, -1.08, 0.30)), part), -0.95, 0.85)


@move("lying-close-grip-bar-curl-on-high-pulley", 66, 8)
def _(t):
    P = supine()
    a = mix(4, 122, t)
    for s in "LR":
        P["hand"][s] = dict(up=nrm(yz(2) - X(s, 0.04)), fore=nrm(yz(a) - X(s, 0.02)), axis=X(s), clav=0)
    tgt = (0, 0.86, 2.02)
    return gear_(P, flat_, straight(tgt), lambda g, at: (g.pulley(V3(*tgt)), g.beam((0, 0.86, 2.08), (0, 1.36, 2.08), 0.05, fit=False), g.tower(0, 1.24, 2.1, -1)))


@move("lying-high-bench-barbell-curl", 72, 10)
def _(t):
    top = 0.86
    P = body((0.30, top + 0.125), 88, 90, 74)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.02, 1, -0.03)), fore=nrm(V3(0, 1, -0.02)), plantar=40, pole=DOWN)
    flex(P, t, 0, (0, 2), (6, 128), out=(0.05, 0.05))
    at = look(P)
    y0 = at["shoL"][1] + 0.06

    def part(g, at):
        g.box((0, (y0 + 1.12) / 2, top - 0.04), (0.32, 1.12 - y0, 0.08), bevel=0.025)
        for y in (y0 + 0.14, 0.98):
            for sx in (-0.13, 0.13):
                g.beam((sx, y, 0.03), (sx, y, top - 0.08), 0.045)
            g.box((0, y, 0.02), (0.55, 0.07, 0.04), mat="frame")
        g.beam((0, y0 + 0.14, 0.20), (0, 0.98, 0.20), 0.045)
    return gear_(P, part, curl_bar(0.14, 1.4))


@move("dumbbell-prone-incline-curl", 62, 8)
def _(t):
    P = prone_incline(42)
    flex(P, t, 0, (2, 4), (4, 128), out=(0.08, 0.06))
    return gear_(P, lambda g, at: prone_bench(g, P, at), bells)


@move("spider-curl", 66, 8)
def _(t):
    P = prone_incline(48)
    flex(P, t, 0, (2, 3), (6, 130), out=(0.02, 0.02), xin=-0.04)

    def part(g, at):
        C = P["Rc"]
        u, n = C @ UP, C @ FWD
        c = at["chest"] + n * 0.19 - u * 0.12
        g.box(c, (0.42, 0.07, 0.42), C, bevel=0.025)  # face inclinada que apoia o peito
        e = c + u * 0.20
        g.box((0, e[1] + 0.005, e[2] - 0.17), (0.50, 0.06, 0.34), bevel=0.02)  # face reta atrás dos braços
        g.beam(c + n * 0.04 - u * 0.05, (0, c[1] - 0.02, 0.04), 0.07)
        g.box((0, c[1], 0.02), (0.50, 0.70, 0.04), mat="frame", bevel=0.01)
        g.beam((0, c[1] - 0.02, 0.36), (0, c[1] - 0.42, 0.36), 0.05)
        g.box((0, c[1] - 0.46, 0.40), (0.32, 0.30, 0.06), bevel=0.02)
        g.beam((0, c[1] - 0.46, 0.03), (0, c[1] - 0.46, 0.37), 0.05)
    return gear_(P, part, curl_bar(0.12, 1.35))


# ------------------------------------------------------------------ banco Scott
def preacher(k, th=0.0, sides="LR", xin=0.0, lo=50, hi=168):
    hip = (0.16, 0.60)
    P = body(hip, 10, 17, 12)
    P["foot"] = {s: foot(s, 0.17, -0.22, 14) for s in "LR"}
    for s in "LR":
        q = mix(lo, hi, k if s in sides else 0.0)
        P["hand"][s] = dict(up=nrm(V3(0, -0.80, -0.60)), fore=nrm(down_fwd(q) + X(s, xin)), axis=spun(s, q, th), clav=2, prot=10)

    def part(g, at):
        g.box((0, hip[0] - 0.02, hip[1] - 0.14), (0.36, 0.36, 0.07), bevel=0.025)
        g.beam((0, hip[0], hip[1] - 0.17), (0, hip[0], 0.03), 0.07)
        g.box((0, 0.0, 0.025), (0.5, 0.95, 0.05), mat="frame", bevel=0.01)
        mid = (at["shoL"] * 2 + at["elbowL"] * 2) / 4 * V3(0, 1, 1)
        a = math.degrees(math.atan2(0.60, 0.80))
        R = rx(a)
        g.box(mid + R @ V3(0, -0.06, -0.085), (0.52, 0.33, 0.07), R, bevel=0.025)
        g.beam(mid + R @ V3(0, -0.06, -0.12), (0, -0.34, 0.04), 0.07)
    P["gear"] = part
    return P


def off_hand(P):
    """Mão livre segura a borda da almofada."""
    at = look(P)
    e = at["elbowL"] * V3(0, 1, 1)
    touch(P, "R", (-0.17, e[1] + 0.13, e[2] + 0.085), nrm(V3(0, 0.6, -0.8)), nrm(V3(0.9, -0.3, -0.2)), (-1, 0.4, -0.3), curl=(16, 20, 12))
    return P


@move("preacher-curl", 52, 10)
def _(t):
    return gear_(preacher(1 - t, 14, xin=-0.16), w_bar)


@move("reverse-barbell-preacher-curls", 52, 10)
def _(t):
    return gear_(preacher(t, 170, hi=158), w_bar)


@move("two-arm-dumbbell-preacher-curl", 44, 12)
def _(t):
    return gear_(preacher(1 - t, 0), bells)


@move("preacher-hammer-dumbbell-curl", 44, 12)
def _(t):
    return gear_(preacher(1 - t, 90), bells)


@move("one-arm-dumbbell-preacher-curl", 44, 12)
def _(t):
    return gear_(off_hand(preacher(1 - t, 0, "L")), bell_L)


@move("zottman-preacher-curl", 44, 12, cycle=30)
def _(u):
    k, th = keyed(u, [(0, 1, 172), (0.36, 0, 172), (0.48, 0, 0), (0.54, 0, 0), (0.86, 1, 0), (1, 1, 172)])
    return gear_(preacher(float(k), float(th), hi=160), bells)


@move("cable-preacher-curl", 62, 10)
def _(t):
    tgt = (0, -1.10, 0.16)
    return gear_(preacher(t, 0), straight(tgt), low_pulley(tgt))


@move("machine-bicep-curl", 40, 12)
def _(t):
    P = MOVES["machine-preacher-curls"]["pose"](t)
    for s in "LR":
        P["hand"][s]["axis"] = spun(s, 62 + 108 * t, 18)
    return gear_(P, lambda g, at: (g.tower(0, -0.62, 1.45), g.beam((0, -0.72, 0.05), (0, -0.34, 0.05), 0.05)))


@move("standing-one-arm-dumbbell-curl-over-incline-bench", 52, 8)
def _(t):
    k = 1 - t
    P = body((0.36, 0.86), 24, 30, 14, feet=dict(L=foot("L", 0.10, 0.10, 8), R=foot("R", 0.20, 0.50, 16, 12)), x=0.0)
    at = look(P)
    sl = nrm(V3(0, -0.59, -0.81))
    q = mix(40, 160, k)
    P["hand"]["L"] = dict(up=nrm(sl + V3(0.02, 0, 0)), fore=nrm(down_fwd(q)), axis=X("L"), clav=0, prot=6)
    sh = at["shoL"]
    # encosto passa sob o braço esquerdo
    a = math.radians(54)
    u, n = V3(0, math.cos(a), math.sin(a)), V3(0, -math.sin(a), math.cos(a))
    top = sh - V3(0, 0, 0) - n * 0.075 + u * 0.02
    z0 = 0.46
    ln = (top[2] - z0) / math.sin(a)
    y1 = top[1] - math.cos(a) * ln - 0.02
    P["hand"]["R"] = dict(pos=(sh[0] - 0.155, top[1] - 0.02, top[2] - 0.05), axis=nrm(u), pole=(-1, 0.3, -0.5), curl=HOLD, clav=0)
    return gear_(P, lambda g, at: g.bench(y1 - 0.34, y1, z0, back=(54, ln), x=sh[0]), bell_L)


# ------------------------------------------------------------------ punhos
def wrist_hand(P, s, E, w, over, curl=None, x_in=0.0, th=None):
    """Antebraço parado com o cotovelo em `E`; `w` é o ângulo do punho para cima."""
    at = look(P)
    f = down_fwd(90 + w)
    m = dict(up=nrm(V3(*E) - at["sho" + s]), fore=nrm(V3(x_in * SX[s], -1, -0.02)), axis=X(s, -1.0 if over else 1.0), fingers=f, clav=0)
    if curl:
        m["curl"] = curl
    P["hand"][s] = m
    return P


def on_thighs(w, over, sides="LR", curl=None, x=0.17):
    """Sentado, antebraços sobre as coxas e punhos além dos joelhos."""
    P = body((0.08, 0.555), 38, 47, 30)
    P["foot"] = {s: foot(s, x, -0.33, 10, pole=V3(SX[s] * 0.12, -1, 0.35)) for s in "LR"}
    at = look(P)
    for s in sides:
        wrist_hand(P, s, (SX[s] * x, at["shoL"][1] + 0.05, 0.665), w, over, curl)
    if len(sides) == 1:
        one_hand_low(P, look(P))
    return gear_(P, lambda g, at: g.bench(-0.10, 0.85, 0.45))


def over_bench(w, over):
    """Ajoelhado, antebraços atravessados no banco."""
    P = body((0.33, 0.47), 34, 44, 26)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.12, 0.74, 0.090), R=rx(164), pole=V3(0, -1, -0.6))
    at = look(P)
    E = at["shoL"][1] + 0.02
    for s in "LR":
        wrist_hand(P, s, (SX[s] * 0.17, E, 0.505), w, over)
    return gear_(P, lambda g, at: cross_bench(g, E - 0.115, 0.455, 1.0))


UPW, DNW = (-44, 46), (-46, 38)
short_bar = lambda g, at: g.barbell(grips(at), plate=0.12, length=1.3)


@move("seated-palm-up-barbell-wrist-curl", 48, 14)
def _(t):
    return gear_(on_thighs(mix(*UPW, t), False), short_bar)


@move("seated-palms-down-barbell-wrist-curl", 48, 14)
def _(t):
    return gear_(on_thighs(mix(*DNW, t), True), short_bar)


@move("seated-dumbbell-palms-up-wrist-curl", 44, 14)
def _(t):
    return gear_(on_thighs(mix(*UPW, t), False, x=0.21), bells)


@move("seated-dumbbell-palms-down-wrist-curl", 44, 14)
def _(t):
    return gear_(on_thighs(mix(*DNW, t), True, x=0.21), bells)


@move("seated-one-arm-dumbbell-palms-up-wrist-curl", 40, 14)
def _(t):
    return gear_(on_thighs(mix(*UPW, t), False, "L"), bell_L)


@move("seated-one-arm-dumbbell-palms-down-wrist-curl", 40, 14)
def _(t):
    return gear_(on_thighs(mix(*DNW, t), True, "L"), bell_L)


@move("cable-wrist-curl", 62, 12)
def _(t):
    tgt = (0, -1.15, 0.16)
    return gear_(on_thighs(mix(*UPW, t), False), straight(tgt), low_pulley(tgt))


@move("seated-two-arm-palms-up-low-pulley-wrist-curl", 40, 12)
def _(t):
    tgt = (0, -1.40, 0.16)
    return gear_(on_thighs(mix(*UPW, t), False, x=0.13), straight(tgt, 0.26), low_pulley(tgt))


@move("finger-curls", 44, 14)
def _(t):
    k = 1 - t  # começa fechando e abre os dedos
    op = float(smooth(k, 0.35, 0.0))
    w = mix(-34, 34, float(smooth(k, 0.35, 1.0)))
    c = tuple(mix((62, 78, 50), (24, 34, 26), op))
    P = on_thighs(w, False, curl=c)
    f = down_fwd(90 + w)
    n = nrm(np.cross(V3(1, 0, 0), f))
    n = n if n[2] > 0 else -n
    return gear_(P, lambda g, at: g.barbell(grips(at) + (f * 0.042 + n * 0.004) * op, plate=0.12, length=1.3))


@move("palms-up-barbell-wrist-curl-over-a-bench", 52, 12)
def _(t):
    return gear_(over_bench(mix(*UPW, t), False), short_bar)


@move("palms-down-wrist-curl-over-a-bench", 52, 12)
def _(t):
    return gear_(over_bench(mix(*DNW, t), True), short_bar)


@move("palms-up-dumbbell-wrist-curl-over-a-bench", 48, 12)
def _(t):
    return gear_(over_bench(mix(*UPW, t), False), bells)


@move("palms-down-dumbbell-wrist-curl-over-a-bench", 48, 12)
def _(t):
    return gear_(over_bench(mix(*DNW, t), True), bells)


@move("standing-palms-up-barbell-behind-the-back-wrist-curl", 132, 6)
def _(t):
    P = body((0.0, 0.919), 2, 1, 2)
    w = mix(6, 66, t)
    for s in "LR":
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.12, 0.34, -1)), fore=nrm(V3(SX[s] * 0.02, 0.24, -1)), axis=OVER(s), fingers=V3(0, math.sin(math.radians(w)), -math.cos(math.radians(w))), clav=0)
    return gear_(P, curl_bar(0.16, 1.5))


@move("wrist-rotations-with-straight-bar", 34, 8, cycle=18)
def _(u):
    P = curl_pose()
    at = look(P)
    for s in "LR":
        w = 30 * SX[s] * math.sin(2 * math.pi * u)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * 0.02, -0.33, -0.24), axis=OVER(s), fingers=down_fwd(92 + w), pole=(SX[s] * 0.3, 1, -0.3), clav=0)
    return gear_(P, curl_bar(0.10, 1.2))


@move("wrist-roller", 60, 8, cycle=32)
def _(u):
    k = 0.5 - 0.5 * math.cos(2 * math.pi * u)  # peso sobe e desce
    P = body((0.02, 0.919), -2, -3, 4)
    at = look(P)
    c = V3(0, at["shoL"][1] - 0.555, at["shoL"][2] - 0.04)
    for s in "LR":
        w = 24 * SX[s] * math.sin(2 * math.pi * u * 6)
        P["hand"][s] = dict(pos=c + X(s, 0.13), axis=OVER(s), fingers=down_fwd(94 + w), pole=(SX[s], 0.3, -0.5), clav=6)
    z = mix(0.26, c[2] - 0.22, k)

    def part(g, at):
        m = grips(at)
        g.rod(m - V3(0.23, 0, 0), m + V3(0.23, 0, 0), 0.018, "iron")
        g.rod(m - V3(0.03, 0, 0), m + V3(0.03, 0, 0), 0.020 + 0.012 * k, "rope")
        q = V3(0, m[1] - 0.02, z)
        g.rod(V3(0, m[1] - 0.02, m[2]), q, 0.006, "rope")
        g.disc(q - V3(0, 0, 0.12), (1, 0, 0), 0.13, 0.035)
        g.disc(q - V3(0, 0, 0.12), (1, 0, 0), 0.026, 0.045, "steel", 0.003)
    return gear_(P, part)


def pinch(P, s, r=0.19, two=False, curl=(26, 34, 20)):
    """Anilha em pé pendurada pela borda."""
    def part(g, at):
        h = at["grip" + s]
        c = h - V3(0, 0, r - 0.02)
        for q in ((-0.021, 0.021) if two else (0.0,)):
            g.disc(c + V3(q, 0, 0), (1, 0, 0), r, 0.038)
            g.disc(c + V3(q, 0, 0), (1, 0, 0), 0.027, 0.044, "steel", 0.003)
    P["hand"][s]["curl"] = curl
    return gear_(P, part)


@move("standing-olympic-plate-hand-squeeze", 34, 8)
def _(t):
    P = curl_pose()
    for s in "LR":
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.20, 0.02, -1)), fore=nrm(V3(SX[s] * 0.10, -0.04, -1)), axis=FWD, clav=0)
        c = tuple(mix((14, 22, 20), (52, 62, 38), t))
        drop = 0.030 * (1 - t)

        def part(g, at, s=s):
            c_ = at["grip" + s] - V3(0, 0, 0.165 + drop)
            g.disc(c_, (1, 0, 0), 0.17, 0.034)
            g.disc(c_, (1, 0, 0), 0.027, 0.040, "steel", 0.003)
        P["hand"][s]["curl"] = c
        gear_(P, part)
    return P


@move("plate-pinch", 40, 8)
def _(t):
    P = body(*[mix(a, b, t) if not isinstance(a, tuple) else tuple(mix(a, b, t)) for a, b in (((0.20, 0.655), (0.0, 0.919)), (46, 0), (44, 0), (18, 2))], feet={s: foot(s, 0.17, 0.0, 14) for s in "LR"})
    at = look(P)
    y = mix(-0.20, -0.04, t)
    P["hand"]["L"] = dict(pos=hang(at, "L", y=y, x=0.26), axis=FWD, pole=(0.3, 1, 0), clav=0)
    P["hand"]["R"] = dict(up=nrm(V3(-0.24, 0.02, -1)), fore=nrm(V3(-0.10, -0.16, -1)), axis=FWD, curl=(26, 34, 20))
    return pinch(P, "L", two=True)


# ------------------------------------------------------------------ caminhadas com carga
@move("farmers-walk", 44, 8, cycle=16)
def _(u):
    P = walk(u, (0.02, 0.885, 3, 3, 0), -0.20, 0.20, 0.10, lift=0.06, heel=26)
    at = look(P)
    m = marks(u, speed(-0.20, 0.20), 2)
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=at["sho" + s][1] - 0.01, x=0.29), axis=FWD, pole=(SX[s] * 0.4, 1, 0), clav=0)

    def part(g, at):
        for s in "LR":
            h = at["grip" + s]
            g.rod(h - V3(0, 0.07, 0), h + V3(0, 0.07, 0), 0.017, "iron")
            for q in (-0.10, 0.10):
                g.beam(h + V3(0, q * 0.75, 0), h + V3(0, q, -0.20), 0.025)
            g.rod(h + V3(0, -0.52, -0.20), h + V3(0, 0.52, -0.20), 0.024)
            for q in (-0.44, -0.39, 0.39, 0.44):
                g.disc(h + V3(0, q, -0.20), FWD, 0.17, 0.04)
        m(g)
    return gear_(P, part)


@move("rickshaw-carry", 48, 10, cycle=16)
def _(u):
    P = walk(u, (0.02, 0.885, 3, 3, 0), -0.18, 0.18, 0.10, lift=0.06, heel=26)
    at = look(P)
    m = marks(u, speed(-0.18, 0.18), 2)
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=at["sho" + s][1] - 0.01, x=0.34), axis=FWD, pole=(SX[s] * 0.4, 1, 0), clav=0)
    P["gear"] = MOVES["rickshaw-deadlift"]["pose"](1.0)["gear"]
    return gear_(P, lambda g, at: m(g))


@move("bottoms-up-clean-from-the-hang-position", 56, 6, cycle=26)
def _(u):
    up_ = (98, 0.315, -0.05, 1, 0, 1)
    back_ = (0.18, 0.80, 54, 52, 18)
    P = kb_cycle(u, [(0, back_, (-20, 0.55, -0.10, 0, 0, 0), FLAT), (0.24, DRIVE, (40, 0.46, 0.0, 0.5, 0, 0.4), TOES), (0.38, STAND, up_, FLAT), (0.64, STAND, up_, FLAT), (0.80, STAND, (50, 0.46, 0.0, 0.5, 0, 0.4), FLAT), (0.90, (0.08, 0.87, 20, 18, 6), (10, 0.56, -0.02, 0, 0, 0), FLAT), (1, back_, (-20, 0.55, -0.10, 0, 0, 0), FLAT)], "L")
    P["gear"] = lambda g, at: g.kettlebell(at["gripL"], at["axisL"], nrm(at["wristL"] - at["elbowL"]))
    return P
