"""Glúteos e panturrilhas. Usa os blocos dos demais arquivos."""


# ------------------------------------------------------------------ glúteos
def bridge(t, ball=False):
    th = 27 * t
    P = body((0, 0.3), -90 - th, -90 - th * 0.75, -88)
    shift(P, "chest", (None, 0.30, 0.100 + 0.01 * t))
    P["foot"] = {s: foot(s, 0.15, -0.53, 10, pole=V3(SX[s] * 0.15, -0.4, 1)) for s in "LR"}
    return P


@move("butt-lift-bridge", 72, 12)
def _(t):
    P = bridge(t)
    y = look(P)["shoL"][1] - 0.44
    for s in "LR":
        touch(P, s, (SX[s] * 0.36, y, 0.042), DOWN, FWD, (SX[s], 0, 0.3))
    return on_mat(P)


@move("hip-lift-with-band", 58, 12)
def _(t):
    P = bridge(t)
    at = look(P)
    y = at["shoL"][1] - 0.44
    for s in "LR":
        touch(P, s, (SX[s] * 0.33, y + 0.05, 0.042), DOWN, FWD, (SX[s], 0, 0.3))
    b = at["hip"] + P["Rp"] @ V3(0, -0.135, 0.03)

    def part(g, at):
        for sx in (-1, 1):
            e = V3(sx * 0.72, b[1], 0.062)
            for q in (-0.02, 0.02):
                g.rod(b + V3(sx * 0.13, q, 0), e + V3(-sx * 0.02, q, 0), 0.008, "band")
            g.rod(e - V3(0, 0.12, 0), e + V3(0, 0.12, 0), 0.016)
            for q in (-0.14, 0.14):
                g.disc(e + V3(0, q, 0), FWD, 0.075, 0.09, bevel=0.012)
        for q in (-0.02, 0.02):
            g.rod(b + V3(-0.13, q, 0), b + V3(0.13, q, 0), 0.008, "band")
    return gear_(P, part)


@move("physioball-hip-bridge", 70, 10)
def _(t):
    r = 0.275
    P = body((0, 0.3), -62 - 28 * t, -70 - 20 * t, -60 - 22 * t)
    shift(P, "chest", (None, 0.04, 2 * r + 0.10))
    P["foot"] = {s: foot(s, 0.18, -0.78, 12, pole=V3(SX[s] * 0.2, -0.2, 1)) for s in "LR"}
    crossed_arms(P)
    return gear_(P, lambda g, at: swiss(g, (0, 0.10, r), r))


@move("glute-kickback", 74, 10)
def _(t):
    P = plant(on_fours(pel=86 - 4 * t, chest=88))
    k = float(t)
    a = math.radians(mix(0, 88, k))
    if k > 0.01:
        up = nrm(V3(0.03, math.sin(a), -math.cos(a)))
        b = a + math.radians(90)
        P["foot"]["L"] = dict(up=up, fore=nrm(V3(0, math.sin(b), -math.cos(b))), plantar=10)
    return on_mat(P)


def kick_back(t, bend=10):
    """Em pé de frente para o apoio; a perna esquerda vai para trás."""
    P = body((0.02 + 0.02 * t, 0.925), 8 + 12 * t, 10 + 16 * t, 6 + 6 * t)
    P["foot"]["R"] = foot("R", 0.11, 0.0, 8)
    a = mix(10, -42, t)
    P["foot"]["L"] = dict(up=nrm(down_fwd(a, 1, 0.03)), fore=nrm(down_fwd(a - bend * (1 - 0.6 * t))), pole=(0, -1, 0.1), plantar=4 - 20 * (1 - t))
    lift = 1 - float(smooth(t, 0, 0.7))
    if lift > 0.02:
        P["foot"]["L"]["fore"] = nrm(down_fwd(a - mix(bend * (1 - 0.6 * t), 24, float(smooth(t, 0.0, 0.3)) * lift)))
    return P


@move("one-legged-cable-kickback", 74, 8)
def _(t):
    P = kick_back(t, 30)
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.13, -0.56, 1.10), axis=UP, pole=(SX[s] * 0.5, 0.6, -1), clav=0)
    tgt = V3(0.11, -0.58, 0.14)

    def part(g, at):
        g.tower(0, -0.74, 1.9)
        for sx in (-0.13, 0.13):
            g.rod((sx, -0.56, 0.95), (sx, -0.56, 1.25), 0.016, "iron")
            for z in (0.96, 1.24):
                g.rod((sx, -0.56, z), (sx, -0.80, z), 0.014, "iron")
        g.pulley(tgt)
        ankle_cuff(g, at, "L", tgt, False)
    P["gear"] = part
    return P


@move("hip-extension-with-bands", 74, 8)
def _(t):
    P = kick_back(t, 24)
    y = -0.60
    for s, z in (("L", 1.22), ("R", 1.10)):
        P["hand"][s] = dict(pos=(SX[s] * 0.035, y, z), axis=UP, pole=(SX[s] * 0.5, 0.6, -1), clav=0)
    in_reach(P, 0.585)
    tgt = V3(0.03, y, 0.15)

    def part(g, at):
        g.rod((0, y, 0.03), (0, y, 1.55), 0.025, "frame")
        g.box((0, y, 0.025), (0.45, 0.45, 0.05), mat="frame")
        g.disc((0, y, 0.15), UP, 0.05, 0.03, "band", 0.006)
        ankle_cuff(g, at, "L", tgt, True)
    P["gear"] = part
    return P


@move("leg-lift", 74, 8)
def _(t):
    P = body((0.0, 0.919), 2 + 4 * t, 2 + 6 * t, 2)
    P["foot"]["R"] = foot("R", 0.10, 0.0, 8)
    P["foot"]["L"] = dict(up=nrm(down_fwd(14 * (1 - t) - 18 * t, 1, 0.02)), fore=nrm(down_fwd(-32 - 72 * t)), pole=(0, -1, 0), plantar=14 * t)
    y = -0.46
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.17, y, 1.05), axis=OVER(s), pole=(SX[s] * 0.6, 0.6, -0.8), clav=0)

    def part(g, at):
        g.rod((-0.42, y, 1.05), (0.42, y, 1.05), 0.018, "iron")
        for sx in (-0.42, 0.42):
            g.beam((sx, y, 0.03), (sx, y, 1.06), 0.05)
            g.box((sx, y, 0.02), (0.07, 0.46, 0.04), mat="frame")
    P["gear"] = part
    return P


@move("flutter-kicks", 74, 10, cycle=16)
def _(u):
    w = math.sin(2 * math.pi * u)
    top = 0.44
    P = body((0.30, top + 0.125), 88, 90, 72)
    at = look(P)
    for s in "LR":
        a = math.radians(4 + 11 * w * SX[s])
        d = V3(SX[s] * 0.02, math.cos(a), math.sin(a))
        P["foot"][s] = dict(up=nrm(d), fore=nrm(d - V3(0, 0, 0.03)), plantar=46, pole=DOWN)
        P["hand"][s] = dict(pos=(SX[s] * 0.165, at["shoL"][1] - 0.18, top - 0.03), axis=FWD, fingers=nrm(V3(-SX[s] * 0.9, 0, -0.5)), pole=(SX[s], 0.3, 0.3), curl=HOLD, clav=0)
    return gear_(P, lambda g, at: g.bench(-0.62, 0.32, top))


@move("downward-facing-balance", 76, 10)
def _(t):
    r = 0.275
    P = body((0.02, 0.625), 85 + 4 * t, 97 - 1 * t, 68 + 3 * t)
    at = look(P)
    y = at["shoL"][1] - 0.03
    for s in "LR":
        palms(P, s, SX[s] * 0.20, y, 0.045, out=0.5)
        a = math.radians(mix(-29, 6, t))
        d = V3(SX[s] * 0.04, math.cos(a), math.sin(a))
        P["foot"][s] = dict(up=nrm(d), fore=nrm(d), plantar=46, pole=DOWN)
    return gear_(P, lambda g, at: swiss(g, (0, 0.0, r), r))


@move("pull-through", 74, 8)
def _(t):
    k = 1 - t
    P = body((0.02 + 0.25 * k, 0.905 - 0.10 * k), 74 * k, 72 * k - 2 * t, 40 * k, feet={s: foot(s, 0.24, 0.0, 16) for s in "LR"})
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    c = mix(V3(0, at["hip"][1] - 0.18, 0.86), V3(0, 0.16, 0.40), k)
    d = c - m
    c = m + nrm(d) * min(float(np.linalg.norm(d)), 0.57)
    tgt = V3(0, 1.30, 0.18)
    ax = nrm(mix(V3(0, 0.45, 1), V3(0, -0.8, 0.6), k))
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.045, 0, 0), axis=nrm(FWD * 1.0 + V3(0, 0, 0.1)), pole=(SX[s], 0.4, 0.1), clav=0)
    in_reach(P, 0.585)

    def part(g, at):
        m = grips(at)
        knot = V3(0, max(m[1] + 0.13, 0.05), m[2] - 0.07)
        for s in "LR":
            h = at["grip" + s]
            g.rod(h + V3(0, -0.08, 0.0), h, 0.012, "rope")
            g.rod(h, knot, 0.012, "rope")
            g.disc(h + V3(0, -0.08, 0), FWD, 0.02, 0.03, "iron", 0.004)
        g.cable(knot, tgt)
        g.pulley(tgt)
        g.tower(0, 1.40, 1.7, -1)
    P["gear"] = part
    return P


def kneel_sit(b, lean, head=None):
    """De joelhos; `b` leva o quadril em direção aos calcanhares."""
    return on_fours(b, lean, lean, lean * 0.4 if head is None else head, 0.10, 0.15)


@move("kneeling-squat", 62, 8)
def _(t):
    P = kneel_sit(4 + 58 * t, 4 + 32 * t)
    return on_mat(loaded(P, lambda g, at: rack(g, -0.75, 0.62, 1.5), 0.17), -0.35, 0.75)


@move("kneeling-jump-squat", 58, 8, cycle=30)
def _(u):
    """De joelhos com a barra, salta para o agachamento e fica de pé."""
    k = [(0, 0.0, 0.0), (0.16, 1.0, 0.0), (0.24, 0.1, 0.0)]
    if u < 0.24:
        b, _z = keyed(u, k)
        return loaded(kneel_sit(4 + 60 * float(b), 6 + 30 * float(b)), None, 0.14)
    lo = (0.16, 0.50, 30, 34, 10)
    kn = (0.10 + L_THIGH * math.sin(math.radians(10)), 0.068 + L_THIGH * math.cos(math.radians(10)), 9, 9, 4)
    # pés: (y, altura) dos tornozelos; do chão atrás até apoiados à frente
    y, z, pit, ch, he, f, up_ = keyed(u, [(0.24, *kn, 0.0, 0.0), (0.34, 0.14, 0.66, 14, 16, 6, 0.55, 0.12), (0.44, *lo, 1.0, 0.0), (0.52, *lo, 1.0, 0.0), (0.68, 0.0, 0.919, 2, 2, 0, 1.0, 0.0), (0.76, 0.0, 0.919, 2, 2, 0, 1.0, 0.0), (0.86, 0.16, 0.60, 22, 22, 8, 1.0, 0.0), (0.94, 0.20, 0.50, 12, 12, 5, 0.45, 0.06), (1, 0.10 + L_THIGH * math.sin(math.radians(4)), 0.068 + L_THIGH * math.cos(math.radians(4)), 6, 6, 2.4, 0.0, 0.0)])
    P = body((float(y), float(z)), float(pit), float(ch), float(he))
    f = float(f)
    for s in "LR":
        a = V3(SX[s] * 0.15, 0.515, 0.090)
        b = foot(s, 0.18, 0.02, 20)
        if f > 0.985:
            P["foot"][s] = b
        else:
            P["foot"][s] = dict(pos=mix(a, b["pos"], f) + V3(0, 0, float(up_)), R=rx(164 * (1 - float(smooth(f, 0.05, 0.9)))), pole=nrm(mix(V3(0, -1, -0.45), b["pole"], f)))
    return loaded(P, None, 0.14)


@move("monster-walk", 28, 8, cycle=20)
def _(u):
    P = walk(u, (0.06, 0.80, 22, 20, 4), -0.12, 0.12, 0.23, lift=0.06, heel=16, sway=0.02, yaw=10)
    goes(P, (22, 22), 74, 0.16)
    m = marks(u, speed(-0.12, 0.12), 2)

    def part(g, at):
        m(g)
        for a, b, dz, r in (("ankleL", "ankleR", 0.07, 0.052), ("kneeL", "kneeR", 0.07, 0.066)):
            p, q = at[a] + V3(0, 0, dz), at[b] + V3(0, 0, dz)
            for e, n in ((p, "L"), (q, "R")):
                g.disc(e + V3(0, 0.012 if "knee" not in a else 0.03, 0), nrm(at["knee" + n] - at["ankle" + n]) if "knee" not in a else nrm(at["hip"] + V3(SX[n] * 0.1, 0, 0) - at["knee" + n]), r + 0.012, 0.035, "band", 0.006)
            for w in (-0.045, 0.05):
                g.rod(p + V3(0, w, 0), q + V3(0, w, 0), 0.008, "band")
    return gear_(P, part)


def in_leg(P, s, limit=0.862):
    """Aproxima do quadril o tornozelo cujo ponto está fora do alcance da perna."""
    h = look(P)["hip"] + P["Rp"] @ V3(SX[s] * 0.11, 0, 0)
    f = P["foot"][s]
    d = f["pos"] - h
    f["pos"] = h + nrm(d) * min(limit, float(np.linalg.norm(d)))
    return f


@move("step-up-with-knee-raise", 62, 8)
def _(t):
    top = 0.42
    k = float(smooth(t, 0.0, 0.62))
    r = float(smooth(t, 0.22, 1.0))
    hz = 0.905 + (top + 0.925 - 0.905) * k
    P = body((-0.07 - 0.27 * k, hz), 15 * (1 - k) + 1, 15 * (1 - k), 3, feet=dict(L=foot("L", 0.10, -0.36, 6, z=top), R=foot("R", 0.10, 0.02, 6)))
    at = look(P)
    hip = at["hip"] + V3(-0.10, 0, 0)
    end = hip + nrm(down_fwd(96)) * L_THIGH + nrm(down_fwd(4)) * L_SHIN
    a = V3(-0.10, 0.075, 0.10)
    p = mix(P["foot"]["R"]["pos"], end, r) + V3(0, 0.10, 0.06) * math.sin(math.pi * r)
    if r > 0.01:
        P["foot"]["R"] = dict(pos=p, R=rx(34 * math.sin(math.pi * min(1, r * 1.1)) * (r < 0.9)), pole=V3(0, -1, 0.2))
        P["foot"]["R"] = in_leg(P, "R")
    goes(P, (mix(-6, 46, k), mix(20, -26, k)), 60)

    def part(g, at):
        g.box((0, -0.45, top - 0.03), (0.62, 0.42, 0.06), mat="pad", bevel=0.02)
        for sx in (-0.26, 0.26):
            for y in (-0.62, -0.28):
                g.beam((sx, y, 0), (sx, y, top - 0.06), 0.045)
    P["gear"] = part
    return P


# ------------------------------------------------------------------ panturrilhas em pé
def toes_up(t, step=0.0, x=0.13, lo=-17, hi=38, lean=2, yaw=6):
    """Sobe na ponta dos pés; com `step`, o calcanhar desce abaixo do degrau."""
    lo = lo if step else 0
    ft = {s: foot(s, x, -0.02, yaw, mix(lo, hi, t), step) for s in "LR"}
    a = (ft["L"]["pos"] + ft["R"]["pos"]) / 2
    return body((a[1] + 0.02, a[2] + 0.850), lean, lean - 1, 0, feet=ft)


toe_step = lambda step, w=0.56: lambda g, at: g.box((0, -0.24, step / 2), (w, 0.24, step), mat="step")


@move("standing-barbell-calf-raise", 118, 8)
def _(t):
    return loaded(toes_up(t, 0.07), toe_step(0.07), 0.19)


@move("standing-dumbbell-calf-raise", 118, 8)
def _(t):
    P = carry(toes_up(t, 0.09))
    return gear_(P, toe_step(0.09))


@move("smith-machine-calf-raise", 130, 8)
def _(t):
    P = toes_up(t, 0.09)
    return loaded(P, lambda g, at: (smith(g, at), toe_step(0.09)(g, at)), 0.18, y=0.09)


@move("smith-machine-reverse-calf-raises", 62, 8)
def _(t):
    step = 0.10
    P = body((0.02, step + 0.905), 3, 2, 0)
    h = mix(16, -20, t)  # a ponta do pé desce e sobe girando no calcanhar
    heel = V3(0, ANK[1] + 0.035, 0)
    for s in "LR":
        R = rx(h)
        off = (V3(ANK[0], ANK[1], ANK[2]) - V3(ANK[0], heel[1], 0)) * V3(0, 1, 1)
        P["foot"][s] = dict(pos=V3(SX[s] * 0.13, 0.09, step) + R @ off, R=R, pole=V3(SX[s] * 0.1, -1, 0))
    return loaded(P, lambda g, at: (smith(g, at), g.box((0, 0.09, step / 2), (0.56, 0.16, step), mat="step")), 0.18, y=0.09)


@move("rocking-standing-calf-raise", 112, 8, cycle=24)
def _(u):
    w = math.sin(2 * math.pi * u)
    up_, dn = max(0.0, w), max(0.0, -w)
    if dn < 0.01:
        P = toes_up(up_, 0.0, 0.15)
        return loaded(P, None, 0.19)
    P = body((0.03 + 0.03 * dn, 0.916), 3 + 5 * dn, 2 + 5 * dn, 0)
    for s in "LR":
        f = foot(s, 0.15, -0.02, 6)
        q = V3(f["pos"][0], f["pos"][1] + 0.035, 0.0)
        R = rx(-17 * dn)
        P["foot"][s] = dict(pos=q + R @ (f["pos"] - q), R=R @ f["R"], pole=f["pole"])
    return loaded(P, None, 0.19)


@move("calf-raises-with-bands", 40, 8)
def _(t):
    P = toes_up(t, 0.0)
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * 0.06, -0.13, 0.04), axis=OVER(s), pole=(SX[s] * 0.35, -0.2, -1), clav=2)
    return gear_(P, lambda g, at: foot_band(g, at, 0.13, y=-0.12))


@move("calf-raise-on-a-dumbbell", 100, 10)
def _(t):
    y0 = -0.13
    z = 0.075
    roll = mix(-0.03, 0.03, t)
    P = toes_up(t, z, 0.10, -20, 30)
    P["p"] = P["p"] + V3(0, roll, 0)
    for s in "LR":
        P["foot"][s]["pos"] = P["foot"][s]["pos"] + V3(0, roll, 0)
        P["foot"][s]["toes"] = None
    b = (foot("L", 0.10, -0.02, 6, 0, z)["ball"] + foot("R", 0.10, -0.02, 6, 0, z)["ball"]) / 2 + V3(0, roll, 0)
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.17, -0.56, 1.12), axis=OVER(s), pole=(SX[s] * 0.6, 0.6, -0.8), clav=0)
    in_reach(P, 0.585)

    def part(g, at):
        c = V3(0, b[1], 0.058)
        g.rod(c - V3(0.19, 0, 0), c + V3(0.19, 0, 0), 0.017)
        for sx in (-0.22, 0.22):
            g.disc(c + V3(sx, 0, 0), (1, 0, 0), 0.058, 0.075, bevel=0.012)
        g.rod((-0.42, -0.56, 1.12), (0.42, -0.56, 1.12), 0.018, "iron")
        for sx in (-0.42, 0.42):
            g.beam((sx, -0.56, 0.03), (sx, -0.56, 1.13), 0.05)
            g.box((sx, -0.56, 0.02), (0.07, 0.46, 0.04), mat="frame")
    return gear_(P, part)


@move("balance-board", 32, 8, cycle=24)
def _(u):
    w = math.sin(2 * math.pi * u)
    h, tilt = 0.115, 6.5 * w
    R = ry(tilt)
    c = V3(0, 0, h)
    P = body((0.03, h + 0.875), 8, 6, 2, x=0.012 * w)
    P["Rc"] = ry(-2.5 * w) @ P["Rc"]
    for s in "LR":
        f = foot(s, 0.17, 0.02, 10)
        P["foot"][s] = dict(pos=c + R @ V3(*f["pos"]), R=R @ f["R"], pole=f["pole"])
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.85, -0.10, -0.60 + 0.16 * w * SX[s])), fore=nrm(V3(SX[s] * 0.75, -0.40, -0.10 + 0.16 * w * SX[s])), axis=FWD, curl=(16, 20, 12))

    def part(g, at):
        n = R @ UP
        g.disc(c - n * 0.014, n, 0.33, 0.028, "step", 0.008)
        for k in range(6):
            q = (k + 0.5) / 6
            g.disc((0.0, 0, 0.082 * (1 - q)), UP, 0.10 * math.sqrt(max(1 - (1 - q) ** 2, 0.05)) + 0.012, 0.016, "iron", 0.003)
    P["gear"] = part
    return P


@move("donkey-calf-raises", 104, 8)
def _(t):
    step = 0.10
    ft = {s: foot(s, 0.11, -0.02, 6, mix(-17, 36, t), step) for s in "LR"}
    a = (ft["L"]["pos"] + ft["R"]["pos"]) / 2
    P = body((a[1] + 0.03, a[2] + 0.848), 80, 86, 66, feet=ft)
    at = look(P)
    y = at["shoL"][1] - 0.10
    for s in "LR":
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.15, -0.35, -1)), fore=nrm(V3(-SX[s] * 0.10, -1, 0.0)), axis=X(s, -1), clav=0)
    h0 = look(P)
    hz = (h0["gripL"][2] + h0["gripR"][2]) / 2

    def part(g, at):
        g.box((0, -0.24, step / 2), (0.56, 0.24, step), mat="step")
        m = grips(at)
        e = (at["elbowL"] + at["elbowR"]) / 2
        g.box((0, e[1] - 0.10, e[2] - 0.075), (0.52, 0.30, 0.06), bevel=0.02)
        g.rod(m - V3(0.24, 0, 0), m + V3(0.24, 0, 0), 0.016, "iron")
        g.beam((0, m[1], m[2]), (0, m[1] + 0.02, e[2] - 0.10), 0.04)
        x = 0.36
        g.beam((0, e[1] - 0.14, e[2] - 0.10), (0, e[1] - 0.14, 0.04), 0.07)
        g.box((0, (e[1] - 0.14) / 2, 0.025), (0.09, abs(e[1]) + 0.55, 0.05), mat="frame")
        pad = at["hip"] + P["Rp"] @ V3(0, 0.15, 0.06)
        g.box(pad, (0.34, 0.08, 0.20), P["Rp"], bevel=0.03)
        piv = V3(x, e[1] - 0.14, 0.86)
        for sx in (-x, x):
            g.beam((sx, pad[1], pad[2] + 0.05), (sx, piv[1], piv[2]), 0.045)
            g.beam((sx, piv[1], piv[2]), (sx, piv[1], 0.04), 0.055)
            g.disc((sx, piv[1], piv[2]), (1, 0, 0), 0.05, 0.07, "frame", 0.006)
        g.beam((-x, pad[1], pad[2] + 0.05), (x, pad[1], pad[2] + 0.05), 0.045)
        g.beam((-x, piv[1], 0.05), (x, piv[1], 0.05), 0.05)
        g.rod((0, pad[1], pad[2] + 0.06), (0, pad[1], pad[2] + 0.26), 0.02)
        for i in range(3):
            g.disc((0, pad[1], pad[2] + 0.10 + 0.045 * i), UP, 0.14, 0.04)
    P["gear"] = part
    return P


# ------------------------------------------------------------------ panturrilhas sentado
def knee_load(t, one=False):
    step = 0.11
    P = body((0.02, 0.555), 4, 3, 6)
    for s in "LR":
        P["foot"][s] = foot(s, 0.13, -0.40, 6, mix(-14, 30, t), step, pole=V3(SX[s] * 0.05, -0.6, 1))
    if one:
        P["foot"]["R"] = foot("R", 0.20, -0.36, 14, pole=V3(-0.15, -0.6, 1))
    return P


@move("barbell-seated-calf-raise", 58, 12)
def _(t):
    P = knee_load(t)
    at = look(P)
    kn, h = (at["kneeL"] + at["kneeR"]) / 2, at["hip"]
    b = mix(kn, h, 0.20) + V3(0, 0, 0.125)
    for s in "LR":
        P["hand"][s] = dict(pos=b + X(s, 0.28), axis=OVER(s), pole=(SX[s], 0.7, -0.2), clav=0)
    return gear_(P, lambda g, at: (g.bench(-0.12, 0.85, 0.45), g.box((0, -0.62, 0.055), (0.56, 0.24, 0.11), mat="step"), g.barbell(b, plate=0.17, length=1.5), g.disc(b, (1, 0, 0), 0.042, 0.40, "pad", 0.01)))


@move("dumbbell-seated-one-leg-calf-raise", 46, 12)
def _(t):
    P = knee_load(t, True)
    at = look(P)
    b = mix(at["kneeL"], at["hip"] + V3(0.1, 0, 0), 0.20) + V3(0, 0, 0.150)
    P["hand"]["L"] = dict(pos=b, axis=nrm(V3(-0.2, -1, 0)), pole=(1, 0.6, -0.1), clav=0)
    one_hand_low(P, look(P))
    return gear_(P, lambda g, at: (g.bench(-0.12, 0.85, 0.45), g.box((0.10, -0.62, 0.055), (0.40, 0.24, 0.11), mat="step"), bell_L(g, at)))


def ball_press(P, hip, d, u, dist, base, h, x=0.11):
    """Pernas quase esticadas na direção `d`; só o tornozelo se move. Devolve o ponto da plataforma."""
    R = rx(base + h)
    ank = hip + d * dist
    ball = ank + R @ ((BALL - ANK) * V3(0, 1, 1))
    for s in "LR":
        P["foot"][s] = dict(pos=ank + X(s, x), R=R, pole=nrm(V3(SX[s] * 0.05, 0, 0) + u))
    return ball


@move("calf-press-on-the-leg-press-machine", 66, 12)
def _(t):
    d, u = nrm(V3(0, -1, 1)), nrm(V3(0, 1, 1))
    hip = V3(0, 0.0, 0.40)
    P = MOVES["leg-press"]["pose"](0.0)
    ball = ball_press(P, hip, d, u, 0.850, -135, mix(-16, 30, t))
    c = ball + d * 0.02 + u * 0.12

    def part(g, at):
        R = np.stack([V3(1, 0, 0), u, np.cross(V3(1, 0, 0), u)], 1)
        g.box(c, (0.56, 0.40, 0.04), R, "step", 0.01)
        for sx in (-1, 1):
            a = V3(sx * 0.36, -0.12, 0.10)
            g.beam(a, a + d * 1.40, 0.05)
            g.beam(a + d * 1.38, (sx * 0.36, -1.10, 0.03), 0.045)
            g.box((sx * 0.36, -0.48, 0.025), (0.06, 1.40, 0.05), mat="frame")
            g.rod(c + V3(sx * 0.27, 0, 0) + d * 0.05, c + V3(sx * 0.58, 0, 0) + d * 0.05, 0.02)
            for k in range(2):
                g.disc(c + V3(sx * (0.44 + k * 0.045), 0, 0) + d * 0.05, (1, 0, 0), 0.19, 0.038)
            g.rod((sx * 0.31, 0.03, 0.34), (sx * 0.31, -0.10, 0.39), 0.014)
            g.beam((sx * 0.31, 0.03, 0.34), (sx * 0.31, 0.03, 0.05), 0.03)
        Rb = rx(-52)
        g.box(hip + Rb @ V3(0, 0.145, 0.36), (0.36, 0.07, 0.80), Rb, bevel=0.025)
        g.box(hip + V3(0, -0.02, -0.145), (0.40, 0.34, 0.07), rx(18), bevel=0.025)
        g.beam((0, 0.0, 0.22), (0, 0.0, 0.03), 0.07)
        g.beam(hip + Rb @ V3(0, 0.18, 0.55), (0, 0.55, 0.03), 0.06)
        g.box((0, 0.28, 0.025), (0.5, 0.7, 0.05), mat="frame")
    P["gear"] = part
    return P


@move("calf-press", 62, 10)
def _(t):
    d, u = nrm(V3(0, -1, 0.04)), nrm(V3(0, 0.04, 1))
    hip = V3(0, 0.36, 0.58)
    P = body(hip[1:], -16, -14, -4)
    ball = ball_press(P, hip, d, u, 0.850, -90, mix(-16, 30, t))
    c = ball - d * -0.02 + u * 0.10
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.25, hip[1] - 0.04, hip[2] - 0.10), axis=FWD, pole=(SX[s], 1, 0), clav=0)

    def part(g, at):
        seat_machine(g, (hip[1], hip[2]), -15, 0.76)
        g.box(c, (0.50, 0.04, 0.36), rx(0), "step", 0.01)
        piv = V3(0, c[1] - 0.16, 1.20)
        g.beam(c + V3(0, -0.02, 0.10), piv, 0.05)
        for sx in (-0.24, 0.24):
            g.beam((sx, piv[1], 0.03), (sx, piv[1], piv[2] + 0.03), 0.055)
        g.rod((-0.26, piv[1], piv[2]), (0.26, piv[1], piv[2]), 0.022, "iron")
        g.box((0, (piv[1] + hip[1]) / 2, 0.025), (0.12, hip[1] - piv[1] + 0.1, 0.05), mat="frame")
        g.box((0, piv[1], 0.02), (0.60, 0.10, 0.04), mat="frame")
        g.tower(0, piv[1] - 0.10, 1.45)
        for sx in (-0.25, 0.25):
            g.rod((sx, hip[1] + 0.05, hip[2] - 0.10), (sx, hip[1] - 0.12, hip[2] - 0.10), 0.016, "iron")
            g.rod((sx, hip[1] + 0.05, hip[2] - 0.10), (sx * 0.5, hip[1] + 0.05, hip[2] - 0.13), 0.014)
    P["gear"] = part
    return P
