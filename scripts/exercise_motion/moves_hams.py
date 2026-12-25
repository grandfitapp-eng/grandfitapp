"""Posteriores de coxa. Usa os blocos dos demais arquivos."""


# ------------------------------------------------------------------ levantamento de peso
SN_BAR = (-0.02, -0.535)
CL_BAR = (-0.02, -0.585)


@move("clean", 66, 6, cycle=28)
def _(u):
    return lift_cycle(u, clean_keys(FLOOR_, CL_BAR, front_catch(True)))


@move("power-clean", 62, 6, cycle=26)
def _(u):
    return lift_cycle(u, clean_keys(FLOOR_, CL_BAR, front_catch(False)))


@move("power-clean-from-blocks", 58, 6, cycle=26)
def _(u):
    return lift_cycle(u, clean_keys((0.18, 0.76, 46, 44, 16), (-0.04, -0.58), front_catch(False)), blocks(0.27))


@move("smith-machine-hang-power-clean", 44, 8, cycle=26)
def _(u):
    k = [(a, b, (-0.02 if i in (5, 6) else -0.10, c[1]), *r) for i, (a, b, c, *r) in enumerate(clean_keys((0.10, 0.84, 32, 30, 10), (-0.10, -0.575), front_catch(False)))]
    P = lift_cycle(u, k, plate=0.17)
    at = look(P)
    d = V3(0, -0.16 - grips(at)[1], 0)  # a barra só sobe e desce
    P["p"] = P["p"] + d
    for s in "LR":
        P["hand"][s]["pos"] = P["hand"][s]["pos"] + d
    return gear_(P, smith)


@move("power-snatch", 62, 6, cycle=28)
def _(u):
    return lift_cycle(u, snatch_keys(SN_FLOOR, SN_BAR, False), x=SNX)


@move("hang-snatch-below-knees", 62, 6, cycle=28)
def _(u):
    return lift_cycle(u, snatch_keys((0.20, 0.76, 52, 50, 18), (-0.05, -0.53), True), x=SNX)


@move("hang-snatch", 62, 6, cycle=28)
def _(u):
    return lift_cycle(u, snatch_keys((0.07, 0.87, 24, 22, 8), (-0.11, -0.52), True), x=SNX)


@move("split-snatch", 66, 6, cycle=30)
def _(u):
    c, o = (0.0, 0.72, 4, 2, 0), (0.03, 0.54)
    k = snatch_keys(SN_FLOOR, SN_BAR, False)
    k[6] = (0.52, c, o, OVER_P, 20, SPLIT_FEET)
    k[7] = (0.60, c, o, OVER_P, 20, SPLIT_FEET)
    k.insert(8, (0.66, (0, 0.85, 0, 0, 0), o, OVER_P, 20, STEP_IN))
    return lift_cycle(u, k, x=SNX)


@move("muscle-snatch", 62, 6, cycle=26)
def _(u):
    s = (0.06, 0.88, 20, 18, 6)
    b = (-0.13, -0.51)
    return lift_cycle(u, [(0, s, b, PULL_P, 0, FLAT), (0.10, s, b, PULL_P, 0, FLAT), (0.24, DRIVE, (-0.17, -0.44), PULL_P, 14, TOES), (0.36, STAND, (-0.22, -0.04), HIGH_P, 14, FLAT), (0.46, STAND, (-0.16, 0.30), OVER_P, 18, FLAT), (0.56, STAND, (0.0, 0.545), OVER_P, 20, FLAT),
                          (0.68, STAND, (0.0, 0.545), OVER_P, 20, FLAT), (0.80, STAND, (-0.22, 0.05), HIGH_P, 12, FLAT), (0.90, (0.02, 0.90, 8, 8, 3), (-0.17, -0.46), PULL_P, 0, FLAT), (1, s, b, PULL_P, 0, FLAT)], x=SNX)


@move("snatch-pull", 62, 6, cycle=24)
def _(u):
    f, b = SN_FLOOR, SN_BAR
    return lift_cycle(u, [(0, f, b, PULL_P, 0, FLAT), (0.08, f, b, PULL_P, 0, FLAT), (0.32, (0.18, 0.72, 50, 48, 18), (-0.04, -0.53), PULL_P, 0, FLAT), (0.46, (0.05, 0.87, 20, 18, 6), (-0.12, -0.515), PULL_P, 0, FLAT), (0.56, DRIVE, (-0.17, -0.47), PULL_P, 20, TOES),
                          (0.64, DRIVE, (-0.17, -0.46), PULL_P, 24, TOES), (0.76, (0.05, 0.87, 20, 18, 6), (-0.12, -0.515), PULL_P, 0, FLAT), (1, f, b, PULL_P, 0, FLAT)], x=SNX)


# ------------------------------------------------------------------ levantamento terra
@move("snatch-deadlift", 70, 8)
def _(t):
    """Pegada larga: o tronco começa mais baixo."""
    P = body((0.27 * (1 - t) ** 1.2 + 0.01, 0.8), 66 * (1 - t) + 1, 63 * (1 - t) + 1, 24 * (1 - t), feet={s: foot(s, 0.14, 0.0, 20) for s in "LR"})
    at = shift(P, "shoL", (None, None, 0.745 + (1.397 - 0.745) * t))
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=-0.175, x=0.42), axis=OVER(s), pole=(SX[s] * 0.6, 1, 0), clav=0)
    return with_bar(P, plate=0.205, length=1.75)


@move("clean-deadlift", 62, 8)
def _(t):
    P = body((0.24 * (1 - t) ** 1.2 + 0.01, 0.8), 58 * (1 - t) + 1, 55 * (1 - t) + 1, 18 * (1 - t), feet={s: foot(s, 0.14, 0.0, 22) for s in "LR"})
    at = shift(P, "shoL", (None, None, 0.803 + (1.397 - 0.803) * t))
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=-0.175, x=0.26), axis=OVER(s), pole=(SX[s] * 0.4, 1, 0), clav=0)
    return with_bar(P, plate=0.205, length=1.75)


def sumo(t, extra=None):
    P = body((0.13 * (1 - t) ** 1.2 + 0.01, 0.80), 44 * (1 - t) + 1, 42 * (1 - t) + 1, 10 * (1 - t), feet={s: foot(s, 0.40, 0.0, 42) for s in "LR"})
    at = shift(P, "shoL", (None, None, 0.800 + (1.322 - 0.800) * t))
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=-0.10, x=0.15), axis=OVER(s), pole=(SX[s] * 0.3, 1, 0), clav=0)
    return with_bar(P, extra, plate=0.205, length=1.85)


@move("sumo-deadlift", 40, 8)
def _(t):
    return sumo(t)


@move("sumo-deadlift-with-chains", 34, 8)
def _(t):
    return sumo(t, lambda g, at: [chain(g, grips(at) + V3(sx * 0.885, 0, -0.01)) for sx in (-1, 1)])


@move("sumo-deadlift-with-bands", 30, 10)
def _(t):
    def extra(g, at):
        m = grips(at)
        for sx in (-1, 1):
            for q in (-1, 1):
                g.rod(m + V3(sx * 0.30, 0, 0), (sx * 0.41, 0.06 + 0.04 * q, 0.012), 0.008, "band")
            g.rod((sx * 0.41, 0.02, 0.012), (sx * 0.41, 0.10, 0.012), 0.009, "band")
    return sumo(t, extra)


@move("reverse-band-sumo-deadlift", 26, 8)
def _(t):
    return sumo(t, lambda g, at: (band_loops(2.12, 0.60)(g, at), rack(g, -0.10, 0.60)))


@move("romanian-deadlift-from-deficit", 112)
def _(t):
    P = hinge(t, 0.25, OVER, pit=88, knee=0.05)
    P = place(P, rz(0), (0, 0, 0.16))
    return with_bar(P, lambda g, at: g.box((0, 0.02, 0.08), (0.62, 0.46, 0.16), mat="step", bevel=0.012), plate=0.2)


@move("smith-machine-stiff-legged-deadlift", 112)
def _(t):
    P = hinge(t, 0.25, OVER, pit=76, knee=0.03)
    return with_bar(P, smith, plate=0.18, length=1.7)


@move("wide-stance-stiff-legs", 40, 8)
def _(t):
    P = body((0.01 + 0.25 * t, 0.865 - 0.03 * t), 82 * t + 2, 78 * t + 1, 52 * t, feet={s: foot(s, 0.36, 0.0, 30) for s in "LR"})
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=-0.165 + 0.03 * t, x=0.22), axis=OVER(s), pole=(SX[s] * 0.4, 1, 0), clav=0)
    return with_bar(P, plate=0.2)


@move("kettlebell-one-legged-deadlift", 74, 6)
def _(t):
    P = body((0.01 + 0.13 * t, 0.915 - 0.025 * t), 78 * t + 1, 78 * t, 50 * t, feet=dict(L=foot("L", 0.07, 0.0, 6), R=foot("R", 0.10, 0.03, 8)))
    d = nrm(P["Rp"] @ V3(-0.02, 0.05 * t, -1))
    if t > 0.02:
        P["foot"]["R"] = dict(up=d, fore=nrm(P["Rp"] @ V3(0, 0.10 + 0.14 * (1 - t), -1)), plantar=20)
    at = look(P)
    P["hand"]["L"] = dict(pos=hang(at, "L", y=at["shoL"][1] + 0.02, x=0.20), axis=FWD, pole=(0.4, 1, 0), clav=0)
    P["hand"]["R"] = dict(up=nrm(V3(-0.42 - 0.5 * t, 0.0, -1)), fore=nrm(V3(-0.30 - 0.7 * t, -0.15, -1)), axis=FWD, curl=(26, 34, 20))
    P["gear"] = lambda g, at: g.kettlebell(at["gripL"], at["axisL"], DOWN)
    return P


# ------------------------------------------------------------------ bom-dia
def good_morning(t, extra=None, pit=78, start=0.0, knee=0.04):
    t = start + (1 - start) * t
    P = body((0.01 + 0.25 * t, HIP[2] - 0.012 - knee * t), pit * t + 2, (pit - 2) * t + 2, (pit - 30) * t, feet={s: foot(s, 0.17, 0.0, 12) for s in "LR"})
    return loaded(P, extra, 0.19)


@move("good-morning", 74, 8)
def _(t):
    return good_morning(t, lambda g, at: rack(g, -0.95, 0.62, 1.6))


@move("good-morning-off-pins", 58, 8)
def _(t):
    k = 1 - t  # começa embaixo, com a barra nos pinos
    low = {}

    def extra(g, at):
        g_ = grips(at)
        rack(g, -0.30, 0.52, 2.0, low["z"] - 0.032)
    P = good_morning(1.0)
    low["z"] = look(P)["gripL"][2]
    return good_morning(k, extra)


@move("hanging-bar-good-morning", 58, 8)
def _(t):
    k = 1 - t
    P = good_morning(1.0)
    b0 = grips(look(P))

    def extra(g, at):
        b = grips(at)
        rack(g, -0.30, 0.60, 2.05)
        for sx in (-0.50, 0.50):
            top = V3(sx, b0[1], 2.03)
            g.beam((sx - 0.10 * np.sign(sx), b0[1], 2.05), (0.60 * np.sign(sx), b0[1], 2.05), 0.05, fit=False)
            L = 2.03 - b0[2]
            d = b + V3(sx, 0, 0) - top
            if np.linalg.norm(d) > L - 0.03:
                n = 26
                for i in range(n):
                    g.box(top + d * (i + 0.5) / n, (0.03, 0.012, L / n * 1.25) if i % 2 else (0.012, 0.03, L / n * 1.25), mat="steel", bevel=0.004)
            else:  # corrente frouxa
                h = b + V3(sx, 0, 0)
                pts = [top, mix(top, h, 0.35) + V3(0, 0, -0.18), mix(top, h, 0.75) + V3(0, 0.02, -(L - np.linalg.norm(d)) * 0.62), h]
                for p, q in zip(pts, pts[1:]):
                    g.rod(p, q, 0.011, "steel")
    return good_morning(k, extra)


def neck_band(t, ends, pit=78):
    """Elástico atrás do pescoço, seguro pelas mãos junto aos ombros."""
    P = body((0.01 + 0.25 * t, HIP[2] - 0.012 - 0.03 * t), pit * t + 2, (pit - 2) * t + 2, (pit - 30) * t, feet={s: foot(s, 0.13, 0.0, 10) for s in "LR"})
    at = look(P)
    C = P["Rc"]
    for s in "LR":
        P["hand"][s] = dict(pos=at["chest"] + C @ V3(SX[s] * 0.125, -0.165, 0.165), axis=C @ nrm(V3(SX[s] * 0.1, 0.5, 1)), pole=C @ V3(SX[s] * 0.6, -0.4, -1), clav=4)

    def gear(g, at):
        nk = at["chest"] + C @ V3(0, 0.115, 0.245)
        for s in "LR":
            h = at["grip" + s]
            over = at["chest"] + C @ V3(SX[s] * 0.105, 0.045, 0.235)
            g.rod(nk, over, 0.009, "band")
            g.rod(over, h, 0.009, "band")
            g.rod(h, V3(*ends(s)), 0.009, "band")
    P["gear"] = gear
    return P


@move("band-good-morning", 66, 8)
def _(t):
    P = neck_band(t, lambda s: (SX[s] * 0.10, -0.08, 0.014))
    return gear_(P, lambda g, at: g.rod((-0.17, -0.08, 0.012), (0.17, -0.08, 0.012), 0.009, "band"))


@move("band-good-morning-pull-through", 78, 8)
def _(t):
    P = neck_band(t, lambda s: (SX[s] * 0.02, 1.25, 0.42), 84)
    return gear_(P, lambda g, at: (g.beam((0, 1.29, 0.03), (0, 1.29, 1.3), 0.07), g.box((0, 1.29, 0.02), (0.45, 0.45, 0.04), mat="frame"), g.disc((0, 1.27, 0.42), UP, 0.05, 0.03, "band", 0.004)))


# ------------------------------------------------------------------ kettlebell e halteres
RACK_ = (52, 0.235, -0.03, 1, 1, 1)
K_MID = (72, 0.32, -0.02, 0.5, 0.5, 0.5)


@move("kettlebell-dead-clean", 56, 6, cycle=24)
def _(u):
    return kb_cycle(u, [(0, KB_BOTTOM, LOW_2, FLAT), (0.10, KB_BOTTOM, LOW_2, FLAT), (0.30, DRIVE, K_MID, TOES), (0.40, (0, 0.89, 3, 0, 0), RACK, FLAT), (0.50, STAND, RACK, FLAT), (0.64, STAND, RACK, FLAT), (0.76, STAND, K_MID, FLAT), (1, KB_BOTTOM, LOW_2, FLAT)], "L")


@move("kettlebell-hang-clean", 56, 6, cycle=22)
def _(u):
    lo = (0.20, 0.78, 50, 48, 18)
    return kb_cycle(u, [(0, lo, LOW_2, FLAT), (0.26, DRIVE, K_MID, TOES), (0.38, (0, 0.89, 3, 0, 0), RACK, FLAT), (0.48, STAND, RACK, FLAT), (0.62, STAND, RACK, FLAT), (0.76, STAND, K_MID, FLAT), (0.87, (0.08, 0.87, 18, 16, 6), SWING, FLAT), (1, lo, LOW_2, FLAT)], "L")


@move("one-arm-kettlebell-clean", 40, 6, cycle=22)
def _(u):
    back_ = (0.19, 0.80, 56, 54, 18)
    return kb_cycle(u, [(0, KB_BOTTOM, LOW_2, FLAT), (0.12, back_, (-18, 0.55, -0.10, 0, 0, 0), FLAT), (0.30, DRIVE, K_MID, TOES), (0.40, (0, 0.89, 3, 0, 0), RACK, FLAT), (0.50, STAND, RACK, FLAT), (0.66, STAND, RACK, FLAT), (0.78, STAND, K_MID, FLAT),
                        (0.90, back_, (-14, 0.55, -0.10, 0, 0, 0), FLAT), (1, KB_BOTTOM, LOW_2, FLAT)], "L")


def two_cleans(u, keys):
    """Um kettlebell em cada mão com caminhos diferentes. `keys`: instante, tronco, braço L, braço R, pés."""
    tr, a, b, ft = keyed(u, keys)
    P = stance(tr, ft, 0.25, 20)
    at = look(P)
    turn_ = {}
    for s, arm in (("L", a), ("R", b)):
        q0, r, out, q, k, e = (float(v) for v in arm)
        w = math.radians(q0)
        sx = SX[s]
        P["hand"][s] = dict(pos=at["sho" + s] + V3(sx * out, -math.sin(w) * r, -math.cos(w) * r), axis=nrm(mix(OVER(s), RACKED(s), q)), pole=mix((sx * 0.6, 1, 0.25), (sx * 0.7, -0.3, -1), e), clav=0)
        turn_[s] = k
    P["gear"] = lambda g, at: [kb_in(g, at, s, turn_[s]) for s in "LR"]
    return P


HANG_ = (4, 0.565, 0.03, 0, 0, 0)
MID_ = (68, 0.33, 0.0, 0.5, 0.5, 0.5)


@move("alternating-hang-clean", 40, 6, cycle=30)
def _(u):
    lo, up_ = (0.17, 0.80, 44, 42, 16), (0, 0.921, 0, 0, 0)
    k = [(0, lo, HANG_, HANG_, FLAT), (0.12, DRIVE, MID_, HANG_, TOES), (0.19, up_, RACK, HANG_, FLAT), (0.29, up_, RACK, HANG_, FLAT), (0.38, (0.04, 0.89, 10, 10, 4), MID_, HANG_, FLAT), (0.5, lo, HANG_, HANG_, FLAT)]
    return two_cleans(u, k + [(q + 0.5, t_, b, a, f) for q, t_, a, b, f in k[1:]])


@move("double-kettlebell-alternating-hang-clean", 40, 6, cycle=24)
def _(u):
    dip_, up_ = (0.08, 0.86, 22, 20, 8), (0, 0.921, 0, 0, 0)
    k = [(0, up_, RACK, HANG_, FLAT), (0.10, up_, RACK, HANG_, FLAT), (0.24, dip_, MID_, HANG_, FLAT), (0.32, (0.02, 0.91, 6, 4, 0), HANG_, MID_, FLAT), (0.42, up_, HANG_, RACK, FLAT), (0.5, up_, HANG_, RACK, FLAT)]
    return two_cleans(u, k + [(q + 0.5, t_, b, a, f) for q, t_, a, b, f in k[1:]])


@move("dumbbell-clean", 56, 6, cycle=26)
def _(u):
    lo = (0.25, 0.64, 62, 60, 24)
    low, mid, rk = (10, 0.575, 0.05, 1, 0, 0), (40, 0.40, 0.06, 1, 0, 0.3), (58, 0.215, -0.02, 1, 0, 1)
    tr, a, ft = keyed(u, [(0, lo, low, FLAT), (0.08, lo, low, FLAT), (0.28, DRIVE, (12, 0.55, 0.04, 1, 0, 0), TOES), (0.37, (0.0, 0.90, 6, 4, 0), mid, FLAT), (0.46, (0.12, 0.60, 20, 14, 0), rk, FLAT), (0.54, (0.12, 0.60, 20, 14, 0), rk, FLAT), (0.68, STAND, rk, FLAT), (0.78, STAND, rk, FLAT), (0.86, STAND, mid, FLAT), (1, lo, low, FLAT)])
    P = stance(tr, ft, 0.18, 20)
    at = look(P)
    q0, r, out, _q, _k, e = (float(v) for v in a)
    w = math.radians(q0)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * out, -math.sin(w) * r, -math.cos(w) * r), axis=FWD if e < 0.5 else FWD, pole=mix((SX[s] * 0.5, 1, 0.1), (SX[s] * 0.4, -0.6, -1), e), clav=0)
    return with_dumbbells(P)


def open_palm(u, two):
    """Limpa o kettlebell, solta a alça e apara a bola na palma; depois volta pela alça."""
    lo = KB_BOTTOM
    tr, a, r, op, ft = keyed(u, [(0, lo, 4, 0.555, 0, FLAT), (0.08, lo, 4, 0.555, 0, FLAT), (0.28, DRIVE, 62, 0.36, 0, TOES), (0.36, (0, 0.90, 2, 0, 0), 96, 0.32, 1, FLAT), (0.44, STAND, 92, 0.30, 1, FLAT), (0.60, STAND, 92, 0.30, 1, FLAT), (0.68, STAND, 80, 0.38, 0, FLAT), (0.80, (0.08, 0.87, 20, 18, 6), 26, 0.53, 0, FLAT), (1, lo, 4, 0.555, 0, FLAT)])
    P = stance(tr, ft, 0.23, 20)
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2 if two else at["shoL"] + V3(-0.02, 0, 0)
    a, r, op = float(a), float(r), float(op)
    c = m + down_fwd(a) * r  # ponto da alça (op=0) ou da bola (op=1)
    f = down_fwd(a)
    if two:
        for s in "LR":
            P["hand"][s] = dict(pos=c + V3(SX[s] * 0.036, 0, 0), axis=OVER(s), pole=(SX[s] * 0.7, 0.3 - 0.6 * op, -0.8), clav=0)
            if op > 0.5:
                touch(P, s, c + V3(SX[s] * 0.075, 0.055, -0.045), nrm(V3(-SX[s] * 0.7, -0.6, 0.35)), nrm(V3(-SX[s] * 0.1, -0.35, 1)), V3(SX[s] * 0.7, -0.2, -1), curl=(20, 24, 14))
    else:
        P["hand"]["L"] = dict(pos=c, axis=OVER("L"), pole=(0.6, 0.3 - 0.6 * op, -0.8), clav=0)
        if op > 0.5:
            touch(P, "L", c + V3(0.0, 0.085, -0.030), nrm(V3(0, -0.95, 0.35)), nrm(V3(0, 0.35, 1)), V3(0.6, -0.2, -1), curl=(20, 24, 14))
        P["hand"]["R"] = dict(up=nrm(V3(-0.55, 0.15, -1)), fore=nrm(V3(-0.25, -0.30, -1)), axis=FWD, curl=(26, 34, 20))
    if op > 0.5:
        P["gear"] = lambda g, at: g.kettlebell(c + V3(0, 0, -0.135) + V3(0, -0.02, 0), (1, 0, 0), V3(0, 0.02, 1))
    else:
        P["gear"] = lambda g, at: g.kettlebell(c, (1, 0, 0), f)
    return P


@move("open-palm-kettlebell-clean", 56, 6, cycle=26)
def _(u):
    return open_palm(u, True)


@move("one-arm-open-palm-kettlebell-clean", 56, 6, cycle=26)
def _(u):
    return open_palm(u, False)


@move("one-arm-kettlebell-swings", 74, 6, cycle=20)
def _(u):
    tr, a, r = keyed(u, [(0, (0.20, 0.80, 60, 58, 20), -20, 0.545), (0.24, (0.02, 0.905, 6, 4, 0), 48, 0.585), (0.46, (0, 0.921, -2, -4, 0), 86, 0.585), (0.54, (0, 0.921, -2, -4, 0), 86, 0.585), (0.78, (0.04, 0.90, 12, 10, 2), 42, 0.585), (1, (0.20, 0.80, 60, 58, 20), -20, 0.545)])
    P = stance(tr, FLAT, 0.22, 18)
    at = look(P)
    a = float(a)
    d = down_fwd(a, 0, 0)
    P["hand"]["L"] = dict(pos=at["shoL"] * V3(0, 1, 1) + V3(mix(0.03, 0.10, float(smooth(a, -10, 60))), 0, 0) + d * float(r) * 0.985, axis=OVER("L"), pole=(0.6, 0.6, -0.4), clav=0)
    P["hand"]["R"] = dict(up=nrm(V3(-0.50, 0.35 - a * 0.006, -1)), fore=nrm(V3(-0.25, 0.05 - a * 0.004, -1)), axis=FWD, curl=(26, 34, 20))
    in_reach(P, 0.585, "L")
    P["gear"] = lambda g, at: g.kettlebell(at["gripL"], (1, 0, 0), nrm(at["gripL"] - at["shoL"]))
    return P


@move("vertical-swing", 70, 6, cycle=24)
def _(u):
    lo = (0.20, 0.74, 56, 54, 20)
    tr, a, r, ft = keyed(u, [(0, lo, -16, 0.52, FLAT), (0.30, (-0.01, 0.94, 0, -2, -2), 82, 0.555, TOES), (0.42, (0, 1.06, 0, -3, -4), 150, 0.575, (0, 0.13, 26, 0, 0.13, 26)), (0.50, (0, 1.08, 0, -3, -4), 168, 0.585, (0, 0.15, 26, 0, 0.15, 26)), (0.60, (0, 0.94, 0, -2, -3), 166, 0.58, (0, 0, 14, 0, 0, 14)),
                             (0.72, (0.08, 0.80, 18, 14, 4), 130, 0.50, FLAT), (0.84, (0.08, 0.86, 22, 20, 6), 60, 0.50, FLAT), (1, lo, -16, 0.52, FLAT)])
    P = stance(tr, ft, 0.20, 18)
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    d = down_fwd(float(a))
    c = m + d * float(r) * 0.94
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.040, 0, 0), axis=nrm(d - X(s, 0.5)), pole=(SX[s], 0.4, -0.3), clav=20 * float(smooth(a, 100, 165)), curl=(35, 45, 30))
    in_reach(P, 0.585)
    P["gear"] = lambda g, at: g.dumbbell(grips(at) + d * 0.05, d)
    return P


@move("lunge-pass-through", 46, 10, cycle=28)
def _(u):
    """Avança com a perna esquerda e passa o peso por baixo dela, da mão direita para a esquerda."""
    v = (u * 2) % 1.0
    f = (0, 0.921, 0, 0, 0)
    tr, L, R, k = keyed(v, [(0, f, G(), G(), 0), (0.16, (-0.16, 0.89, 4, 4, 0), G(-0.36, 0.09), G(0, 0, 18), 0), (0.32, (-0.32, 0.60, 14, 18, 8), G(-0.70), G(0.02, 0, 56), 0), (0.40, (-0.34, 0.54, 20, 30, 16), G(-0.70), G(0.02, 0, 60), 0.0),
                            (0.60, (-0.34, 0.54, 20, 30, 16), G(-0.70), G(0.02, 0, 60), 1.0), (0.70, (-0.32, 0.60, 14, 18, 8), G(-0.70), G(0.02, 0, 56), 1), (0.86, (-0.16, 0.89, 4, 4, 0), G(-0.36, 0.09), G(0, 0, 18), 1), (1, f, G(), G(), 1)])
    P = mover(tr, 0, L, R, 0.12, 8)
    fr, bk = "L", "R"
    at = look(P)
    deep = float(smooth(v, 0.22, 0.38) - smooth(v, 0.62, 0.78))
    k = float(k)
    under = V3(mix(-0.10, 0.27, k), -0.46, 0.33)
    out = {}
    for s, w in (("R", k < 0.5), ("L", k >= 0.5)):
        free = hang(at, s, y=at["sho" + s][1] - 0.02, x=0.25)
        reach_ = under + V3(0 if w else SX[s] * 0.03, 0.03 if not w else 0, 0)
        out[s] = mix(free, reach_, deep * (1 if w else float(smooth(1 - abs(k - 0.5) * 2, 0.0, 1.0)) * 1.0))
        P["hand"][s] = dict(pos=out[s], axis=nrm(mix(FWD, V3(-SX[s], -0.3, 0), deep)), pole=(SX[s], 0.6, 0.1), clav=0)
    in_reach(P, 0.58)
    h = "R" if k < 0.5 else "L"
    P["gear"] = lambda g, at: g.kettlebell(at["grip" + h], at["axis" + h], DOWN)
    return P if u < 0.5 else flip(P, h)


def flip(P, h):
    """Espelha a postura (troca esquerda e direita)."""
    M = V3(-1, 1, 1)
    S = np.diag([-1.0, 1.0, 1.0])
    Q = dict(P)
    for n in ("Rp", "Rc", "Rh"):
        Q[n] = S @ P[n] @ S
    Q["p"] = np.asarray(P["p"], float) * M
    for part in ("foot", "hand"):
        Q[part] = {}
        for s, o in (("L", "R"), ("R", "L")):
            m = dict(P[part][s])
            for n in ("pos", "up", "fore", "pole", "fingers"):
                if m.get(n) is not None:
                    m[n] = np.asarray(m[n], float) * M
            if m.get("axis") is not None:
                m["axis"] = np.asarray(m["axis"], float) * M
            for n in ("R", "toes"):
                if m.get(n) is not None:
                    m[n] = S @ m[n] @ S
            Q[part][o] = m
    w = "L" if h == "R" else "R"
    Q["gear"] = lambda g, at: g.kettlebell(at["grip" + w], at["axis" + w], DOWN)
    return Q


# ------------------------------------------------------------------ flexão de joelho
def nordic_hold(g, y, z=0.0):
    g.disc((0, y, z + 0.185), (1, 0, 0), 0.05, 0.46, "pad", 0.012)


def nordic(t, z=0.0, hands=True):
    """Corpo reto que desce girando nos joelhos."""
    th = mix(4, 72, t)
    P = tall_kneel(th, 0, 0, 0.30)
    P["Rh"] = rx(th * 0.86)
    P["p"] = P["p"] + V3(0, 0, z)
    for s in "LR":
        P["foot"][s]["pos"] = P["foot"][s]["pos"] + V3(0, 0, z)
    at = look(P)
    C = P["Rc"]
    for s in "LR":
        a = at["chest"] + C @ V3(SX[s] * 0.14, -0.20, 0.10)
        if hands:
            touch(P, s, a, nrm(mix(C @ FWD, DOWN, t)), nrm(C @ V3(0, -0.15, 1)), C @ V3(SX[s] * 0.8, 0.1, -1), curl=(8, 10, 6))
    if not hands:
        crossed_arms(P)
    return P


@move("floor-glute-ham-raise", 76, 10)
def _(t):
    P = nordic(t)

    def part(g, at):
        nordic_hold(g, 0.62)
        for sx in (-0.26, 0.26):
            g.beam((sx, 0.62, 0.03), (sx, 0.62, 0.20), 0.04)
            g.rod((sx, 0.62, 0.185), (sx * 0.8, 0.62, 0.185), 0.014)
        g.beam((-0.26, 0.76, 0.025), (0.26, 0.76, 0.025), 0.05)
        for sx in (-0.26, 0.26):
            g.beam((sx, 0.60, 0.025), (sx, 0.76, 0.025), 0.05)
    return on_mat(gear_(P, part), -0.85, 0.85)


@move("natural-glute-ham-raise", 72, 8)
def _(t):
    z = 0.44
    P = nordic(t, z)

    def part(g, at):
        g.bench(0.14, 0.86, z, 0.36)
        y = 0.60
        nordic_hold(g, y, z)
        for sx in (-0.27, 0.27):
            g.beam((sx, y, 0.03), (sx, y, z + 0.20), 0.045)
            g.rod((sx, y, z + 0.185), (sx * 0.8, y, z + 0.185), 0.014)
            g.box((sx, y, 0.02), (0.07, 0.5, 0.04), mat="frame")
        g.box((0, -0.52, 0.17), (0.55, 0.45, 0.34), mat="step", bevel=0.012)
    return gear_(P, part)


@move("glute-ham-raise", 76, 8)
def _(t):
    k = 1 - t  # começa embaixo, na horizontal
    th = mix(4, 88, k)
    z = 0.62
    a = math.radians(th)
    kn = V3(0, 0.12, z)
    P = body((kn[1] - L_THIGH * math.sin(a), kn[2] + L_THIGH * math.cos(a)), th, th, th * 0.84)
    for s in "LR":
        P["foot"][s] = dict(up=P["Rp"] @ V3(0, 0.0, -1), fore=nrm(V3(0, 1, -0.04)), plantar=6, pole=V3(0, -1, -1))
    crossed_arms(P)

    def part(g, at):
        kn_ = (at["kneeL"] + at["kneeR"]) / 2
        an = (at["ankleL"] + at["ankleR"]) / 2
        for sx in (-0.10, 0.10):
            g.disc((sx, kn_[1] - 0.11, kn_[2] - 0.10), (1, 0, 0), 0.10, 0.18, "pad", 0.02)
        g.beam((0, kn_[1] - 0.10, kn_[2] - 0.12), (0, kn_[1] - 0.10, 0.04), 0.07)
        g.box((0, an[1] + 0.145, an[2] - 0.02), (0.42, 0.03, 0.34), mat="step", bevel=0.008)
        for q in (-0.095, 0.105):
            g.disc((0, an[1] - 0.02, an[2] + q), (1, 0, 0), 0.045, 0.40, "pad", 0.012)
        for sx in (-0.225, 0.225):
            g.beam((sx, an[1] - 0.02, an[2] - 0.12), (sx, an[1] - 0.02, an[2] + 0.13), 0.035)
            g.beam((sx, an[1] - 0.02, an[2] - 0.05), (sx, an[1] + 0.13, an[2] - 0.05), 0.035)
        g.beam((-0.225, an[1] - 0.02, an[2] - 0.12), (0.225, an[1] - 0.02, an[2] - 0.12), 0.04)
        g.beam((0, an[1] - 0.02, an[2] - 0.12), (0, an[1] - 0.02, 0.04), 0.06)
        g.box((0, (kn_[1] + an[1]) / 2, 0.025), (0.09, an[1] - kn_[1] + 0.6, 0.05), mat="frame")
        for y in (kn_[1] - 0.30, an[1] + 0.20):
            g.box((0, y, 0.02), (0.56, 0.08, 0.04), mat="frame")
    return gear_(P, part)


@move("prone-manual-hamstring", 66, 14)
def _(t):
    P = on_belly(90, 78)
    pillow_arms(P)
    a = math.radians(4 + 104 * t)
    P["foot"]["L"] = dict(up=nrm(V3(0.03, 1, -0.05)), fore=V3(0, math.cos(a), math.sin(a)), plantar=20)
    at = look(P)
    an = at["ankleL"]
    f = nrm(an - at["kneeL"])
    n = V3(0, -f[2], f[1])  # sentido em que o calcanhar sobe
    c = an + n * 0.062 - f * 0.02
    side = V3(1, 0, 0)
    assist(P, (0.02, 1.36 - 0.10 * t), 0, {"L": (c + side * 0.022 + n * 0.0, -n, nrm(-f * 0.3 - side)), "R": (c - side * 0.030 - f * 0.06, -n, nrm(-f * 0.3 + side))}, reach=0.50)
    return on_mat(P, -0.95, 1.0)


@move("standing-leg-curl", 104, 8)
def _(t):
    P = body((0.06, 0.965), 30, 38, 24, feet=dict(L=foot("L", 0.12, 0.10, 6), R=foot("R", 0.12, 0.10, 6)))
    a = math.radians(13 + 84 * t)
    f = V3(0, math.sin(a), -math.cos(a))
    P["foot"]["L"] = dict(up=nrm(V3(0.03, 0.02, -1)), fore=f, plantar=6)
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.21, -0.55, 1.08), axis=nrm(V3(-SX[s], 0, 0)), pole=(SX[s] * 0.8, 0.4, -0.8), clav=0)

    def part(g, at):
        kn, an = at["kneeL"], at["ankleL"]
        n = V3(0, -f[2], f[1])
        c = an - f * 0.05 + n * 0.095
        g.disc(c + V3(0.0, 0, 0), (1, 0, 0), 0.05, 0.17, "pad", 0.012)
        x = 0.30
        g.disc((x, kn[1], kn[2]), (1, 0, 0), 0.055, 0.06, "frame", 0.006)
        g.beam((x, kn[1], kn[2]), V3(x, c[1], c[2]), 0.04)
        g.rod(V3(x, c[1], c[2]), c, 0.015)
        g.box((0, kn[1] - 0.135, kn[2] + 0.13), (0.42, 0.07, 0.24), bevel=0.025)
        C = P["Rc"]
        q = at["chest"] + C @ V3(0, -0.185, -0.06)
        g.box(q, (0.28, 0.07, 0.36), C, bevel=0.025)
        g.beam((0, kn[1] - 0.20, 0.04), (0, kn[1] - 0.20, 1.06), 0.07)
        g.beam((0, kn[1] - 0.20, 0.90), q + C @ V3(0, -0.04, -0.08), 0.05)
        g.beam((x, kn[1], kn[2]), (x, kn[1] - 0.20, kn[2]), 0.045)
        g.beam((x, kn[1] - 0.20, kn[2]), (0, kn[1] - 0.20, kn[2]), 0.045)
        g.rod((-0.28, -0.55, 1.08), (0.28, -0.55, 1.08), 0.016, "iron")
        g.beam((0, -0.55, 1.08), (0, kn[1] - 0.20, 0.92), 0.04)
        g.box((0, 0.0, 0.02), (0.52, 0.85, 0.04), mat="frame", bevel=0.01)
        g.tower(0, -0.68, 1.45)
    P["gear"] = part
    for s in "R":
        P["foot"][s] = foot("R", 0.12, 0.10, 6, z=0.04)
    return P


@move("seated-band-hamstring-curl", 72, 10)
def _(t):
    P = body((0.12, 0.555), -6 + 12 * t, -4 + 14 * t, 2)
    a = 78 - 100 * t
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.04, -1, 0.02 + 0.12 * t)), fore=nrm(down_fwd(a)), plantar=-6)
        P["hand"][s] = dict(pos=(SX[s] * 0.19, 0.14, 0.44), axis=FWD, fingers=nrm(V3(-SX[s] * 0.4, 0, -1)), pole=(SX[s], 0.8, 0.2), curl=HOLD, clav=0)

    def part(g, at):
        cross_bench(g, 0.14, 0.45, 0.9)
        c = V3(0, -1.30, 0.20)
        an = (at["ankleL"] + at["ankleR"]) / 2
        f = nrm(an - (at["kneeL"] + at["kneeR"]) / 2)
        n = V3(0, -f[2], f[1])
        b = an + n * 0.062 - f * 0.02
        g.rod(b - V3(0.16, 0, 0), b + V3(0.16, 0, 0), 0.010, "band")
        for sx in (-1, 1):
            g.rod(b + V3(sx * 0.16, 0, 0), c + V3(sx * 0.03, 0, 0), 0.009, "band")
        g.beam((0, -1.35, 0.03), (0, -1.35, 0.95), 0.07)
        g.box((0, -1.35, 0.02), (0.45, 0.4, 0.04), mat="frame")
    P["gear"] = part
    return P


@move("platform-hamstring-slides", 72, 12)
def _(t):
    P = on_back()
    P["foot"]["L"] = dict(pos=V3(0.10, mix(-0.858, -0.355, t), 0.075), R=rz(6) @ rx(mix(-62, -26, t)), pole=V3(0.1, -0.2, 1))
    return gear_(P, lambda g, at: g.box((0.10, at["ankleL"][1] + 0.02, 0.012), (0.22, 0.28, 0.018), mat="rope", bevel=0.006))


@move("ball-leg-curl", 74, 10)
def _(t):
    r = 0.275
    base = on_back(z=0.110)
    ref = look(base)["chest"].copy()
    ph = mix(20, 33, t)
    P = body((0, 0.3), -90 - ph + 0, -90 - ph * 0.86, -86)
    for s in "LR":
        touch(P, s, (SX[s] * 0.38, 0.05, 0.042), DOWN, FWD, (SX[s], 0, 0.3))
    shift(P, "chest", (None, ref[1], ref[2] + 0.055))
    by = mix(-0.755, -0.36, t)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.09, by - 0.02 + 0.03 * t, 2 * r + 0.045), R=rx(mix(-72, -30, t)), pole=V3(0, -0.2, 1))
    return on_mat(gear_(P, lambda g, at: swiss(g, (0, by + 0.02, r), r)), -1.05, 0.85)


@move("reverse-hyperextension", 104, 10)
def _(t):
    top = 0.98
    P = body((0.0, top + 0.125), 84, 90, 72)
    a = mix(-6, 88, t)
    for s in "LR":
        d = nrm(V3(SX[s] * 0.02, math.sin(math.radians(a)), -math.cos(math.radians(a))))
        P["foot"][s] = dict(up=d, fore=d, plantar=20, pole=nrm(np.cross(V3(1, 0, 0), d)) * -1)
    at = look(P)
    y0, y1 = at["shoL"][1] - 0.06, 0.02
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.24, at["shoL"][1] + 0.10, top - 0.20), axis=UP, pole=(SX[s], 0.6, 0.2), clav=0)

    def part(g, at):
        g.box((0, (y0 + y1) / 2 - 0.02, top - 0.045), (0.36, y1 - y0 + 0.02, 0.09), bevel=0.03)
        for y in (y0 + 0.10, y1 - 0.10):
            for sx in (-0.24, 0.24):
                g.beam((sx, y, 0.03), (sx, y, top - 0.10), 0.05)
            g.beam((-0.24, y, top - 0.12), (0.24, y, top - 0.12), 0.05)
            g.beam((-0.24, y, 0.03), (0.24, y, 0.03), 0.05)
        for sx in (-0.24, 0.24):
            g.beam((sx, y0 + 0.10, 0.10), (sx, y1 - 0.10, 0.10), 0.045)
            g.rod((sx, at["shoL"][1] + 0.10, top - 0.32), (sx, at["shoL"][1] + 0.10, top - 0.10), 0.016, "iron")
        piv = V3(0, 0.04, top - 0.14)
        an = (at["ankleL"] + at["ankleR"]) / 2
        f = nrm(an - at["hip"])
        n = V3(0, -f[2], f[1])
        e = an - f * 0.10
        g.disc(e + n * 0.095, (1, 0, 0), 0.045, 0.34, "pad", 0.012)
        g.disc(e - n * 0.095, (1, 0, 0), 0.045, 0.34, "pad", 0.012)
        for sx in (-0.20, 0.20):
            g.beam(V3(sx, piv[1], piv[2]), e + V3(sx, 0, 0), 0.035)
            g.rod(e + n * 0.095 + V3(sx, 0, 0), e - n * 0.095 + V3(sx, 0, 0), 0.014)
        q = mix(piv, e, 0.62)
        g.rod(q - V3(0.36, 0, 0), q + V3(0.36, 0, 0), 0.018)
        for sx in (-0.31, 0.31):
            g.disc(q + V3(sx, 0, 0), (1, 0, 0), 0.15, 0.04)
        g.beam((-0.24, piv[1], piv[2]), (0.24, piv[1], piv[2]), 0.04)
    P["gear"] = part
    return P


# ------------------------------------------------------------------ corrida e saltos
@move("linear-acceleration-wall-drill", 76, 6, cycle=22)
def _(u):
    """Uma perna sobe enquanto a outra empurra o chão, com troca rápida."""
    w = keyed(u, [(0, 0.0), (0.28, 0.0), (0.42, 1.0), (0.78, 1.0), (0.92, 0.0), (1, 0.0)])[0]
    P = lean_line(40, 0.42, head=0.5)
    at = look(P)
    y = at["shoL"][1] - 0.46
    for s in "LR":
        palms(P, s, SX[s] * 0.20, y, at["shoL"][2] + 0.02, out=0.5)
        P["hand"][s].update(axis=OVER(s), fingers=UP, pole=(SX[s] * 0.5, 0.2, -1), pos=V3(SX[s] * 0.20, y + 0.045, at["shoL"][2] + 0.02))
        touch(P, s, (SX[s] * 0.20, y + 0.045, at["shoL"][2] + 0.03), FWD, UP, (SX[s] * 0.5, 0.2, -1))
    in_reach(P)
    u_ = P["Rp"] @ DOWN
    for s, k in (("L", w), ("R", 1 - w)):  # k=1: joelho no alto
        k = float(k)
        st = foot(s, 0.11, 0.42, 6, 34)
        hi_up = nrm(V3(SX[s] * 0.02, -0.98, 0.10))
        hip = at["hip"] + V3(SX[s] * 0.10, 0, 0)
        ank = hip + hi_up * L_THIGH + nrm(V3(0, 0.62, -0.80)) * L_SHIN
        p = mix(st["pos"], ank, k) + V3(0, 0, 0.05) * math.sin(math.pi * k)
        P["foot"][s] = dict(pos=p, R=rx(mix(34, 22, k)), toes=rz(0) if k < 0.03 else None, pole=V3(0, -1, 0.4))
    return gear_(P, lambda g, at: wall(y)(g))


@move("moving-claw-series", 70, 6, cycle=16)
def _(u):
    P = run_legs(u, (0.0, 0.90, 8, 7, 1), stride_=0.30, arm=46, lift=0.46, heel=84)
    m = marks(u, 1.30, 2)
    return gear_(P, lambda g, at: m(g))


@move("linear-3-part-start-technique", 74, 6, cycle=30)
def _(u):
    """Três apoios, impulsão e primeiras passadas; volta à linha."""
    s0 = (0.18, 0.74, 74, 72, 40)
    y_ = 0.0
    tr, x, a, L, R, hd_ = keyed(u, [(0, s0, 0, (0, -70, 20), G(0.04), G(0.34, 0, 34), 1), (0.26, s0, 0, (0, -70, 20), G(0.04), G(0.34, 0, 34), 1), (0.38, (-0.14, 0.82, 50, 48, 20), 0, (-50, 80, 60), G(0.04, 0, 40), G(-0.16, 0.16, 20), 0), (0.50, (-0.40, 0.86, 40, 38, 14), 0, (80, -50, 70), G(-0.16, 0.18, 40), G(-0.44, 0, 12), 0),
                                    (0.62, (-0.72, 0.88, 32, 30, 10), 0, (-50, 80, 70), G(-0.98, 0.04, 6), G(-0.42, 0, 44), 0), (0.70, (-0.86, 0.90, 22, 20, 8), 0, (0, 20, 50), G(-1.0), G(-0.70, 0.12, 30), 0), (0.84, (-0.40, 0.90, 6, 6, 4), 0, (10, -10, 24), G(-0.40, 0.08, 16), G(-0.55, 0.0, 6), 0), (0.93, (0.10, 0.88, 20, 18, 8), 0, (0, -20, 20), G(0.04), G(0.10, 0.08, 20), 0.3), (1, s0, 0, (0, -70, 20), G(0.04), G(0.34, 0, 34), 1)])
    P = mover(tr, x, L, R, 0.10, 6)
    goes(P, (float(a[1]), float(a[0])), float(a[2]))
    hd_ = float(hd_)
    if hd_ > 0.02:
        at = look(P)
        P["hand"]["R"] = dict(pos=mix(at["shoR"] + V3(-0.03, -0.02, -0.52), V3(-0.19, -0.42, 0.075), hd_), axis=V3(1, 0, 0), fingers=nrm(V3(0.0, -0.15, -1)), pole=(-0.8, 0.6, 0), curl=(14, 20, 12), clav=0)
        in_reach(P, 0.56, "R")
    return gear_(P, lambda g, at: g.box((0, -0.42, 0.003), (0.62, 0.05, 0.006), mat="frame", bevel=0, fit=False))


@move("front-box-jump", 72, 8, cycle=30)
def _(u):
    h, y0, y1 = 0.42, 0.44, -0.34
    return box_hop(u, leap(u, y0, y1, 0.20, 0, h), (0, y1 + 0.02, 0.62, 0.50, h))


@move("box-jump-multiple-response", 72, 8, cycle=22)
def _(u):
    h, y0, y1 = 0.42, 0.42, -0.30
    m = (y0 + y1) / 2
    q = Q_(y0, 0, 0.04)
    keys = [(0, q, 0, BACK_, G(y0), G(y0)), (0.12, (y0 - 0.18, 0.91, 18, 14, 0), 0, (90, 90, 14), G(y0, 0, 30), G(y0, 0, 30)), (0.28, (m, 0.84 + h + 0.12, 24, 20, 4), 0, (130, 130, 14), G(m, h + 0.16, 16), G(m, h + 0.16, 16)), (0.42, Q_(y1, h, 0.02), 0, (60, 60, 14), G(y1, h), G(y1, h)),
            (0.54, (y1 + 0.02, 0.89 + h, 12, 10, 4), 0, (20, 20, 14), G(y1, h), G(y1, h)), (0.64, (y1 + 0.10, 0.92 + h, 4, 4, 4), 0, (30, 30, 30), G(y1, h, 20), G(y1, h, 20)), (0.76, (m + 0.10, 0.90 + h * 0.7, 6, 5, 4), 0, (30, 30, 30), G(m + 0.12, h * 0.7 + 0.08, 14), G(m + 0.12, h * 0.7 + 0.08, 14)),
            (0.88, (y0 + 0.03, 0.86, 14, 13, 4), 0, (-10, -10, 20), G(y0, 0, 6), G(y0, 0, 6)), (1, q, 0, BACK_, G(y0), G(y0))]
    return box_hop(u, keys, (0, y1 + 0.02, 0.62, 0.50, h))


@move("knee-tuck-jump", 74, 6, cycle=22)
def _(u):
    h = 0.30
    flat_h = (52, 52, 44)
    P = run_keys(u, [(0, S_(), 0, flat_h, G(), G()), (0.24, Q_(0, 0, 0.02), 0, flat_h, G(), G()), (0.36, T_(), 0, flat_h, G(0, 0, 26), G(0, 0, 26)), (0.52, (0, 0.92 + h, 6, 10, 6), 0, flat_h, G(-0.20, 0.70, 10), G(-0.20, 0.70, 10)),
                     (0.68, (0, 0.93, 4, 4, 0), 0, flat_h, G(0, 0, 14), G(0, 0, 14)), (0.80, Q_(), 0, flat_h, G(), G()), (1, S_(), 0, flat_h, G(), G())], 0.11)
    at = look(P)
    for s in "LR":
        touch(P, s, at["chest"] + P["Rc"] @ V3(SX[s] * 0.12, -0.42, -0.10), DOWN, FWD, (SX[s], 0.3, -0.5), curl=(8, 10, 6))
    return P


@move("hurdle-hops", 72, 8, cycle=20)
def _(u):
    """Salto no lugar; as barreiras passam por baixo a cada salto."""
    P = hop_line(u, 0.34)
    gap = 1.10
    go = keyed(u, [(0, 0.0), (0.34, 0.03), (0.66, 0.97), (1, 1.0)])[0]

    def part(g, at):
        for i in range(-2, 3):
            y = -gap / 2 + (i + float(go)) * gap
            w = float(smooth(1.75 - abs(y), 0.0, 0.3))
            if w > 0.05:
                g.rod((-0.36, y, 0.26), (0.36, y, 0.26), 0.013 * w, "band", fit=abs(y) < 0.6)
                for sx in (-0.36, 0.36):
                    g.rod((sx, y, 0.02), (sx, y, 0.27), 0.013 * w, "steel", fit=abs(y) < 0.6)
                    g.beam((sx, y - 0.02, 0.012), (sx, y + 0.20, 0.012), 0.025 * w, fit=False)
    return gear_(P, part)


@move("box-skip", 70, 8, cycle=26)
def _(u):
    """Sobe num caixote com uma perna, salta dele e aterrissa entre os caixotes; o chão corre."""
    h = 0.30
    gap = 1.60
    tr, a, L, R, go = keyed(u, [(0, (0.0, 0.87, 12, 10, 2), (-30, 40, 60), G(0.02), G(0.30, 0.26, 50), 0.0), (0.12, (-0.02, 0.93, 8, 6, 0), (70, -40, 70), G(0.10, 0, 34), G(-0.22, 0.42, 10), 0.14), (0.26, (0, 1.02, 6, 5, 0), (50, -20, 70), G(0.30, 0.26, 50), G(-0.20, h + 0.10, 0), 0.32), (0.38, (0.02, 0.86 + h, 12, 10, 2), (0, 20, 60), G(0.32, h + 0.20, 50), G(-0.02, h), 0.46),
                             (0.52, (-0.02, 0.94 + h, 6, 4, -2), (-40, 80, 70), G(-0.22, h + 0.48, 10), G(0.08, h, 36), 0.60), (0.66, (0, 1.02 + h * 0.5, 6, 5, 0), (-20, 50, 70), G(-0.18, h * 0.6 + 0.20, 4), G(0.30, h + 0.10, 50), 0.76), (0.80, (0.02, 0.88, 12, 10, 2), (-10, 10, 60), G(-0.10, 0, 0), G(0.30, 0.22, 46), 0.88), (1, (0.0, 0.87, 12, 10, 2), (-30, 40, 60), G(0.02), G(0.30, 0.26, 50), 1.0)])
    P = mover(tr, 0, L, R, 0.09, 6)
    goes(P, (float(a[0]), float(a[1])), float(a[2]))

    def part(g, at):
        for i in range(-2, 2):
            y = -0.46 * gap + (i + float(go)) * gap
            w = float(smooth(1.5 - abs(y), 0.0, 0.30))
            if w > 0.05:
                g.box((0, y, h / 2 * w), (0.55, 0.50, h * w), mat="step", bevel=0.010, fit=abs(y) < 0.4)
    return gear_(P, part)


@move("power-stairs", 68, 8, cycle=30)
def _(u):
    """Tira o implemento do chão e apoia no degrau de cima."""
    st, dp = 0.22, 0.46
    lo, up_ = (0.16, 0.64, 52, 46, 14), (0.02, 0.905, -4, -8, -6)
    tr, y, z, L, R = keyed(u, [(0, lo, -0.18, 0.40, G(), G()), (0.10, lo, -0.18, 0.40, G(), G()), (0.30, up_, -0.20, 0.66, G(), G()), (0.42, (0.04, 0.89, 6, 2, -2), -0.46, 0.72, G(), G()), (0.52, (0.02, 0.82, 28, 26, 8), -0.18 - dp, 0.42 + st, G(), G()), (0.62, (0.02, 0.82, 28, 26, 8), -0.18 - dp, 0.42 + st, G(), G()),
                               (0.76, (0.02, 0.89, 8, 4, 0), -0.44, 0.74, G(), G()), (0.86, (0.02, 0.90, 4, 0, 0), -0.20, 0.62, G(), G()), (1, lo, -0.18, 0.40, G(), G())])
    P = mover(tr, 0, L, R, 0.24, 22)
    c = V3(0, float(y), float(z))
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.075, 0, 0), axis=OVER(s), pole=(SX[s] * 0.6, 0.8, 0.1), clav=0)
    in_reach(P, 0.585)

    def part(g, at):
        m = grips(at)
        g.rod(m - V3(0.14, 0, 0), m + V3(0.14, 0, 0), 0.017, "iron")
        g.rod(m, m - V3(0, 0, 0.18), 0.02, "iron")
        for i in range(4):
            g.disc(m - V3(0, 0, 0.20 + 0.042 * i), UP, 0.14, 0.038)
        for i in range(1, 4):
            g.box((0, -0.18 - dp * i - 0.02, st * i / 2), (0.95, dp, st * i), mat="step", bevel=0.010)
    P["gear"] = part
    return P
