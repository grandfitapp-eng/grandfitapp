"""Costas: puxadas, remadas, barra fixa, encolhimentos e levantamentos. Usa os blocos dos demais arquivos."""

OVER = lambda s: V3(-SX[s], 0, 0)  # pegada pronada
UNDER = lambda s: V3(SX[s], 0, 0)  # pegada supinada


# ------------------------------------------------------------------ barra fixa
def pull_bar(g, bar=2.20, w=0.62):
    g.rod((-w, 0, bar), (w, 0, bar), 0.016)
    for sx in (-1, 1):
        g.beam((sx * w, 0.0, 0.03), (sx * w, 0.0, bar + 0.06), 0.06)
        g.box((sx * w, 0.0, 0.025), (0.08, 0.8, 0.05), mat="frame")


def hang_pull(t, hands, y=(0.03, 0.16), gap=0.16, lean=(2, -10), head=-14, x=0.0, bar=2.20, knee=0.45, clav=(22, 2)):
    """Pendurado, puxa até os ombros ficarem `gap` abaixo da barra. `hands`: lado -> (x, altura, eixo, polo)."""
    P = body((0, 1.0), mix(lean[0], lean[1] * 0.4, t), mix(*lean, t), mix(-2, head, t))
    for s, (hx, dz, ax, pole) in hands.items():
        P["hand"][s] = dict(pos=(hx, 0, bar + dz), axis=ax, pole=pole, clav=mix(*clav, t))
    dx = max(abs(h[0]) for h in hands.values()) - 0.21
    low = max(h[1] for h in hands.values())
    full = math.sqrt(0.600 ** 2 - dx * dx) - low
    at = shift(P, "shoL", (None, mix(*y, t), bar - mix(full, gap, t)))
    P["p"][0] += x * t
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.03, -0.10, -1)), fore=nrm(V3(0, knee, -1)), plantar=28)
    P["gear"] = lambda g, at: pull_bar(g, bar)
    return P


def both(x, axis, pole):
    return {s: (SX[s] * x, 0.0, axis(s), pole(s)) for s in "LR"}


wide_pole = lambda s: V3(SX[s] * 0.8, 0.1, -1)


@move("wide-grip-rear-pull-up", 152, 4)
def _(t):
    return hang_pull(t, both(0.42, OVER, wide_pole), (0.02, -0.075), 0.13, (4, 14), 34)


@move("rocky-pull-ups-pulldowns", 152, 4, cycle=20)
def _(u):
    k = bump(u * 2) + bump(u * 2 - 1)
    if u < 0.5:
        return hang_pull(k, both(0.42, OVER, wide_pole), (0.02, 0.15), 0.15, (3, -12), -14)
    return hang_pull(k, both(0.42, OVER, wide_pole), (0.02, -0.075), 0.13, (3, 14), 34)


@move("band-assisted-pull-up", 148, 6)
def _(t):
    P = hang_pull(t, both(0.32, OVER, wide_pole))
    P["foot"]["R"] = dict(up=nrm(V3(0.02, -0.42, -1)), fore=nrm(V3(0, 1, -0.10)), plantar=28)
    base = P["gear"]

    def gear(g, at):
        base(g, at)
        k = at["kneeR"] + V3(0, 0.03, -0.065)
        for q in (-1, 1):
            g.rod((q * 0.02, 0, 2.20), k + V3(q * 0.045, 0, 0), 0.008, "band")
        g.rod(k - V3(0.05, 0, 0), k + V3(0.05, 0, 0), 0.010, "band")
        g.disc((0, 0, 2.20), (1, 0, 0), 0.026, 0.05, "band", 0.004)
    P["gear"] = gear
    return P


@move("mixed-grip-chin", 152, 4)
def _(t):
    return hang_pull(t, {"L": (0.25, 0, V3(1, 0, 0), V3(0.35, -0.8, -1)), "R": (-0.25, 0, V3(1, 0, 0), V3(-0.8, 0.1, -1))})


@move("weighted-pull-ups", 132, 4)
def _(t):
    P = hang_pull(t, both(0.27, OVER, wide_pole), knee=0.15)
    base = P["gear"]

    def gear(g, at):
        base(g, at)
        h = at["hip"]
        c = h + V3(0, -0.20, -0.47)
        for q in (-1, 1):
            g.rod(h + P["Rp"] @ V3(q * 0.15, -0.09, 0.09), c + V3(0, 0, 0.10), 0.007, "iron")
        g.disc(h + P["Rp"] @ V3(0, 0.0, 0.10), P["Rp"] @ UP, 0.158, 0.05, "pad", 0.008)
        g.disc(c, (0, 1, 0), 0.15, 0.04)
        g.disc(c, (0, 1, 0), 0.03, 0.045, "steel", 0.003)
    P["gear"] = gear
    return P


@move("v-bar-pullup", 146, 6)
def _(t):
    P = hang_pull(t, {s: (SX[s] * 0.055, -0.10, FWD, V3(SX[s] * 0.7, 0.2, -1)) for s in "LR"}, (0.05, 0.24), 0.27, (0, -24), -30, bar=2.28)
    base = P["gear"]

    def gear(g, at):
        base(g, at)
        for s in "LR":
            h = at["grip" + s]
            g.rod(h + V3(0, 0.06, 0), h - V3(0, 0.06, 0), 0.016, "iron")
            for q in (-0.06, 0.06):
                g.rod(h + V3(0, q, 0), (0, 0, 2.305), 0.009)
    P["gear"] = gear
    return P


@move("side-to-side-chins", 160, 4, cycle=20)
def _(u):
    k, sd = bump(u * 2) + bump(u * 2 - 1), (1 if u < 0.5 else -1)
    return hang_pull(k, both(0.40, OVER, wide_pole), (0.03, 0.14), 0.19, (2, -10), -12, x=0.17 * sd)


@move("scapular-pull-up", 152, 4)
def _(t):
    return hang_pull(t, both(0.30, OVER, wide_pole), (0.03, 0.045), 0.600, (2, -3), -4, clav=(24, -6))


@move("gironda-sternum-chins", 128, 6)
def _(t):
    return hang_pull(t, both(0.20, UNDER, lambda s: V3(SX[s] * 0.45, 0.4 * t - 0.4, -1)), (0.06, 0.30), 0.10, (-6, -56), -48, knee=0.55)


@move("one-arm-chin-up", 152, 4)
def _(t):
    P = hang_pull(t, {"L": (0.13, 0, V3(1, 0, 0), V3(0.35, -0.8, -1)), "R": (-0.15, -0.20, V3(0, -0.3, 1), V3(-0.6, 0.2, -1))}, gap=0.20)
    base = P["gear"]

    def gear(g, at):
        base(g, at)
        for q in (-0.018, 0.018):
            g.rod((-0.15, q, 2.21), (-0.15, q, 1.84), 0.018, "rope")
        g.disc((-0.15, 0, 2.20), (1, 0, 0), 0.03, 0.05, "rope", 0.004)
    P["gear"] = gear
    return P


@move("bodyweight-mid-row", 112, 6)
def _(t):
    bar = 2.10
    P = body((0, 1.5), -112, -98, -92)
    shift(P, "shoL", (None, 0.10, bar - 0.585 + 0.24 * t))
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.02, -0.10 + 0.06 * t, 1)), fore=nrm(V3(0, 0.42 - 0.2 * t, 1)), plantar=30, pole=(0, -1, 0))
        P["hand"][s] = dict(pos=(SX[s] * 0.30, 0, bar), axis=(-SX[s], 0, 0), pole=(SX[s], 0.35, -0.5), clav=0, prot=8 - 20 * t)
    P["gear"] = lambda g, at: pull_bar(g, bar)
    return P


# ------------------------------------------------------------------ argolas e corda
def rings(g, at, top=2.95):
    for s in "LR":
        h, a = at["grip" + s], at["axis" + s]
        n = nrm(np.cross(a, V3(0, 0, 1)))
        c = h + V3(0, 0, 0.095)
        for i in range(16):
            p, q = (V3(0, 0, -math.cos(k)) * 0.095 + a * math.sin(k) * 0.095 for k in (i * math.pi / 8, (i + 1) * math.pi / 8))
            g.rod(c + p, c + q, 0.013, "rope")
        g.rod(c + V3(0, 0, 0.095), (c[0], c[1], top), 0.007, "band", fit=False)


def ring_up(u, swing):
    ring = 2.20
    y, z, lean, legs, clav = keyed(u, [(0, 0.03, -0.600, 2, 0.0, 20), (0.12, 0.05, -0.600, 2, -0.5, 20), (0.34, 0.20, -0.20, -20, 1.0, 4), (0.46, 0.03, 0.03, 12, 0.6, 0),
                                       (0.56, -0.12, 0.12, 24, 0.2, 0), (0.72, 0.0, 0.555, 3, 0.0, -4), (0.84, 0.0, 0.555, 3, 0.0, -4), (1.0, 0.03, -0.600, 2, 0.0, 20)])
    P = body((0, 1.2), lean * 0.7, lean, lean * 0.3)
    for s in "LR":
        ax = nrm(V3(-SX[s] * 0.5, 0.8, 0))
        up = float(smooth(z, -0.35, 0.10))
        P["hand"][s] = dict(pos=(SX[s] * mix(0.20, 0.23, up), 0, ring), axis=ax, pole=mix((SX[s] * 0.6, 0.3, -1), (SX[s] * 0.25, 1, 0.25), up), clav=clav)
        d = legs * swing
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.02, -0.12 - 0.85 * d, -1)), fore=nrm(V3(0, 0.22 - 0.75 * d, -1)), plantar=30)
    shift(P, "shoL", (None, y, ring + z))
    P["gear"] = rings
    return P


@move("muscle-up", 118, 4, cycle=26)
def _(u):
    return ring_up(u, 0.12)


@move("kipping-muscle-up", 112, 4, cycle=26)
def _(u):
    return ring_up(u, 1.0)


@move("rope-climb", 118, 4, cycle=20)
def _(u):
    """Um ciclo: joelhos sobem, os pés travam a corda, o corpo estende e as mãos sobem uma de cada vez."""
    tuck = float(smooth(u, 0.0, 0.30) * (1 - smooth(u, 0.42, 0.78)))
    P = body((0.17, 1.1), -4 + 6 * tuck, -4 - 4 * tuck, -8)
    rise = 0.34 * float(smooth(u, 0.42, 0.78))  # a corda desce na imagem, como se a câmera subisse junto
    z0 = {"L": 1.93, "R": 1.80}
    shift(P, "chest", (None, 0.13, 1.42))
    for s in "LR":
        a, b = (0.72, 0.86) if s == "L" else (0.86, 1.0)
        P["hand"][s] = dict(pos=(0, 0.0, z0[s] - rise + 0.34 * float(smooth(u, a, b))), axis=(SX[s] * 0.25, 0, 1), pole=(SX[s], 0.3, -0.7), clav=10)
        P["foot"][s] = dict(pos=(SX[s] * 0.075, 0.075 - 0.04 * tuck, mix(0.42, 0.86, tuck)), R=rz(SX[s] * 14) @ rx(22), pole=V3(SX[s] * 0.6, -1, 0.1))
    P["gear"] = lambda g, at: (g.rod((0, 0, 0.12), (0, 0, 2.55), 0.019, "rope", fit=False), [g.disc((0, 0, z), UP, 0.0205, 0.02, "band", 0.004, fit=False)
                                                                                            for z in [(0.17 + 0.17 * i - rise) % 2.38 + 0.15 for i in range(14)]])
    return P


@move("london-bridges", 104, 6)
def _(t):
    """Corpo reto que desce e sobe na corda, mão após mão, com os pés no apoio."""
    top = 0.42
    th = mix(84, 24, t)  # inclinação da linha do corpo com o chão
    R = -90 + th
    P = body((0, 0.5), R, R, R + 8)
    rp = rx(R)
    P["p"] = P["p"] + V3(0, -0.50, top + 0.085) - (look(P)["hip"] + rp @ (V3(0, ANK[1], ANK[2]) - V3(0, HIP[1], HIP[2])))
    sh = look(P)["shoL"]
    y = -0.40 + 0.52 * t
    along = [0.42, 0.30]
    for s, k in zip("LR", along):
        P["foot"][s] = dict(along_body(P, s), plantar=8 - 6 * t)
        zz = sh[2] + math.sqrt(max(0.50 ** 2 - (sh[1] - y) ** 2, 0.02)) - (0.0 if s == "L" else 0.13)
        P["hand"][s] = dict(pos=(0, y, zz), axis=(SX[s] * 0.2, 0, 1), pole=(SX[s], 0.4, -0.6), clav=6)

    def gear(g, at):
        step_box(g, (0, -0.58), (0.7, 0.45, top))
        g.rod((0, y, 0.10), (0, mix(y, -0.2, 0.0), 2.35), 0.019, "rope", fit=False)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ puxadas na polia
def lat_bar(w, bend=True):
    def bar(g, at, m):
        g.rod(m + V3(-w, 0, 0), m + V3(w, 0, 0), 0.015)
        if bend:
            for sx in (-1, 1):
                g.rod(m + V3(sx * w, 0, 0), m + V3(sx * (w + 0.22), 0, -0.07), 0.015)
        g.rod(m, m + V3(0, 0, 0.10), 0.01)
    return bar


@move("wide-grip-pulldown-behind-the-neck", 146, 8)
def _(t):
    return pulldown(t, lat_bar(0.33), 0.43, 0.43, lambda s, t: V3(-SX[s], 0, 0.28 - 0.1 * t), lambda s, t: V3(SX[s] * 0.6, 0.15, -1), 4, 14, (0.085, 0.10), 34)


@move("v-bar-pulldown", 136, 8)
def _(t):
    def vee(g, at, m):
        apex = m + V3(0, 0, 0.13)
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.055, h + a * 0.055, 0.016, "iron")
            g.rod(h + a * 0.055, apex, 0.009)
            g.rod(h - a * 0.055, apex, 0.009)
    return pulldown(t, vee, 0.055, 0.055, lambda s, t: nrm(V3(0, 1, 0.45 * t)), lambda s, t: V3(SX[s] * 0.55, -0.2 + 0.6 * t, -1), -12, -30, (-0.17, -0.03))


@move("underhand-cable-pulldowns", 140, 8)
def _(t):
    return pulldown(t, lat_bar(0.45, False), 0.15, 0.15, lambda s, t: V3(SX[s], 0, 0), lambda s, t: V3(SX[s] * 0.35, -0.4 + 0.7 * t, -1), -12, -28, (-0.17, -0.02))


def one_hand_low(P, at, s="R"):
    """Mão livre apoiada na coxa."""
    k = at["knee" + s]
    h = at["hip"]
    P["hand"][s] = dict(pos=mix(h, k, 0.62) * V3(0, 1, 1) + V3(SX[s] * 0.13, 0, 0.085), axis=(-SX[s], 0, 0), fingers=FWD, pole=(SX[s], 0.5, 0.1), flat=True, clav=0)


@move("one-arm-lat-pulldown", 146, 8)
def _(t):
    def bar(g, at, m):
        h, a = at["gripL"], at["axisL"]
        g.rod(h - a * 0.06, h + a * 0.06, 0.016, "iron")
        for q in (-1, 1):
            g.rod(h + a * 0.06 * q, h + V3(0, 0, 0.12), 0.006, "iron")
    P = pulldown(t, bar, 0.12, 0.27, lambda s, t: nrm(mix((-SX[s], 0, 0), (-0.25 * SX[s], 0.9, 0.1), t)), lambda s, t: V3(SX[s] * 0.6, 0.1, -1), 0, -6, (-0.13, 0.0), -4)
    solve(P)
    one_hand_low(P, P["at"])
    base = P["gear"]
    # o cabo sai da mão que trabalha
    P["gear"] = lambda g, at: base(g, dict(at, gripR=at["gripL"]))
    return P


@move("full-range-of-motion-lat-pulldown", 160, 8)
def _(t):
    P = body(chest=mix(0, -5, t), head=-4, feet=dict(L=foot("L", 0.14, 0.0, 10), R=foot("R", 0.14, 0.0, 10)))
    at = look(P)
    for s in "LR":
        sx = SX[s]
        hi = at["sho" + s] + nrm(V3(-sx * 0.42, -0.30, 1)) * 0.60
        lo = at["sho" + s] + V3(sx * 0.15, -0.10, -0.22)
        p = mix(hi, lo, t) + V3(sx * 0.10, -0.16, 0) * math.sin(math.pi * t)
        P["hand"][s] = dict(pos=p, axis=nrm(mix((-sx, 0, 0.1), (0, 1, 0.1), t)), pole=(sx * 0.9, 0.0, -0.8), clav=20 * (1 - t))

    def gear(g, at):
        side_posts(g, 0.0, 2.05, top=2.2)
        g.beam((-1.18, 0, 2.2), (1.18, 0, 2.2), 0.06, fit=False)
        for s in "LR":
            handle(g, at, s, V3(-SX[s] * 1.05, 0.0, 2.05))
    P["gear"] = gear
    return P


def front_pulley(g, z, y=-1.02, h=2.1):
    pul = V3(0, y, z)
    g.pulley(pul)
    g.tower(0, y - 0.10, h)
    return pul


@move("rope-straight-arm-pulldown", 122, 8)
def _(t):
    P = body((0.12, 0.885), 24 - 6 * t, 24 - 6 * t, 8, feet=dict(L=foot("L", 0.12, -0.14, 8), R=foot("R", 0.12, 0.14, 14)))
    a = 120 - 104 * t
    for s in "LR":
        P["hand"][s] = dict(up=nrm(down_fwd(a - 5, SX[s], 0.06 * t - 0.12)), fore=nrm(down_fwd(a + 7, SX[s], 0.10 * t - 0.12)), axis=nrm(V3(0, -math.cos(math.radians(a)), math.sin(math.radians(a)))))
    P["gear"] = lambda g, at: rope(g, at, front_pulley(g, 2.0), 0.18)
    return P


@move("cable-incline-pushdown", 62, 12)
def _(t):
    P = incline_body()
    for s in "LR":
        b = math.radians(148 - 124 * t)
        sh = look(P)["sho" + s]
        P["hand"][s] = dict(pos=sh + V3(SX[s] * 0.04, -math.cos(b) * 0.55, math.sin(b) * 0.55), axis=TO_FEET(s), pole=(SX[s], 0, -0.3))

    def gear(g, at):
        incline_bench(g)
        m = grips(at)
        pul = V3(0, 1.38, 1.85)
        d = nrm(pul - m)
        g.rod(m - V3(0.30, 0, 0), m + V3(0.30, 0, 0), 0.015)
        g.rod(m, m + d * 0.08, 0.01)
        g.cable(m + d * 0.08, pul)
        g.pulley(pul)
        g.tower(0, 1.48, 2.0, -1)
    P["gear"] = gear
    return P


@move("leverage-high-row", 132, 10)
def _(t):
    hip = (0.12, 0.60)
    P = body(hip, 4 - 8 * t, 10 - 18 * t, 2)
    P["foot"] = {s: foot(s, 0.17, hip[0] - 0.40, 12) for s in "LR"}
    at = look(P)
    for s in "LR":
        sx, sh = SX[s], at["sho" + s]
        P["hand"][s] = dict(pos=mix(sh + V3(sx * 0.06, -0.42, 0.42), sh + V3(sx * 0.10, -0.12, -0.10), t), axis=nrm(V3(-sx, 0, 0.1)), pole=(sx * 0.7, 0.6, -1), clav=14 * (1 - t),
                            prot=10 - 22 * t)

    def gear(g, at):
        g.box((0, hip[0] - 0.04, hip[1] - 0.14), (0.36, 0.40, 0.07), bevel=0.025)
        g.beam((0, hip[0] - 0.04, hip[1] - 0.17), (0, hip[0] - 0.04, 0.03), 0.07)
        th = (at["kneeL"] + at["kneeR"]) / 2 + V3(0, 0.11, 0.12)
        g.disc(th, (1, 0, 0), 0.055, 0.50, "pad", 0.012)
        g.beam(th, (0, -0.55, th[2]), 0.045)
        g.beam((0, -0.55, 0.03), (0, -0.55, 1.95), 0.07)
        g.box((0, -0.25, 0.025), (0.10, 1.0, 0.05), mat="frame")
        g.box((0, -0.62, 0.025), (0.9, 0.09, 0.05), mat="frame")
        g.beam((-0.36, -0.55, 1.95), (0.36, -0.55, 1.95), 0.055)
        for s in "LR":
            sx, h = SX[s], at["grip" + s]
            p, out = V3(sx * 0.36, -0.55, 1.95), h + V3(sx * 0.10, 0, 0)
            g.rod(h - V3(sx * 0.06, 0, 0), out, 0.017, "iron")
            g.beam(p, out, 0.045)
            d = nrm(p - out)
            g.beam(p, p + d * 0.30, 0.05)
            g.disc(p + d * 0.26 + V3(sx * 0.06, 0, 0), (1, 0, 0), 0.14, 0.04)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ de joelhos na polia
def kneel_at(y=0.30, chest=0.0):
    P = tall_kneel(2, chest, 0, y)
    P["p"] = P["p"] + V3(0, 0, 0.012)
    return P


@move("kneeling-high-pulley-row", 128, 10)
def _(t):
    P = kneel_at(chest=4 - 10 * t)
    at = look(P)
    for s in "LR":
        sx, sh = SX[s], at["sho" + s]
        P["hand"][s] = dict(pos=mix(V3(sx * 0.05, sh[1] - 0.44, sh[2] + 0.36), sh + V3(sx * 0.05, -0.20, -0.02), t), axis=nrm(mix((0, 0.6, 0.8), (-sx * 0.5, 0.3, 0.8), t)),
                            pole=(sx * 1.2, 0.3, -0.3), clav=8 * (1 - t), prot=10 - 22 * t)
    P["gear"] = lambda g, at: (rope(g, at, front_pulley(g, 1.92, -0.95), 0.18), mat_(0.05, 0.85)(g))
    return P


@move("kneeling-single-arm-high-pulley-row", 132, 10)
def _(t):
    P = kneel_at(chest=4 - 8 * t)
    P["Rc"] = P["Rc"] @ rz(-10 + 20 * t)
    at = look(P)
    sh = at["shoL"]
    P["hand"]["L"] = dict(pos=mix(sh + V3(-0.05, -0.44, 0.36), sh + V3(0.06, -0.13, -0.20), t), axis=nrm(mix((-1, 0, 0.1), (0.8, 0.6, 0.2), t)), pole=(0.5, 0.5, -1), clav=8 * (1 - t),
                          prot=12 - 24 * t)
    P["hand"]["R"] = dict(pos=at["hip"] + V3(-0.175, -0.05, 0.10), axis=nrm(V3(0.2, -0.75, 0.5)), fingers=(0.35, -0.7, -0.6), pole=(-1, 0.5, 0), curl=(14, 20, 12))
    P["gear"] = lambda g, at: (handle(g, at, "L", front_pulley(g, 1.92, -0.95), True), mat_(0.05, 0.85)(g))
    return P


# ------------------------------------------------------------------ encolhimentos
def shrug_hands(P, t, up, fore, axis):
    for s in "LR":
        P["hand"][s] = dict(up=nrm(up(SX[s])), fore=nrm(fore(SX[s])), axis=axis(s), clav=-4 + 28 * t)
    return P


behind_up, behind_fore = lambda sx: V3(sx * 0.12, 0.30, -1), lambda sx: V3(sx * 0.02, 0.20, -1)
front_up, front_fore = lambda sx: V3(sx * 0.10, -0.24, -1), lambda sx: V3(sx * 0.02, -0.24, -1)


@move("barbell-shrug-behind-the-back", 146, 8, pri=["traps"])
def _(t):
    P = shrug_hands(body((-0.03, None), chest=3, head=0), t, behind_up, behind_fore, OVER)
    P["gear"] = lambda g, at: g.barbell(grips(at))
    return P


@move("smith-machine-behind-the-back-shrug", 158, 8, pri=["traps"])
def _(t):
    P = shrug_hands(body((-0.03, None), chest=3, head=0), t, behind_up, behind_fore, OVER)
    P["gear"] = lambda g, at: (g.barbell(grips(at)), smith(g, at))
    return P


@move("snatch-shrug", 140, 8, pri=["traps"])
def _(t):
    P = shrug_hands(body((0.10, 0.86), 20, 20, 4), t, lambda sx: V3(sx * 0.62, -0.16, -1), lambda sx: V3(sx * 0.58, -0.12, -1), OVER)
    P["gear"] = lambda g, at: g.barbell(grips(at), length=2.0)
    return P


@move("clean-shrug", 140, 8, pri=["traps"])
def _(t):
    P = shrug_hands(body((0.10, 0.86), 20, 20, 4), t, lambda sx: V3(sx * 0.12, -0.14, -1), lambda sx: V3(sx * 0.05, -0.10, -1), OVER)
    P["gear"] = lambda g, at: g.barbell(grips(at))
    return P


@move("cable-shrugs", 140, 8, pri=["traps"])
def _(t):
    P = shrug_hands(body(chest=1, head=0), t, front_up, front_fore, OVER)

    def gear(g, at):
        m, pul = grips(at), front_pulley(g, 0.16, -0.72, 1.7)
        g.rod(m - V3(0.33, 0, 0), m + V3(0.33, 0, 0), 0.015)
        d = nrm(pul - m)
        g.rod(m, m + d * 0.08, 0.01)
        g.cable(m + d * 0.08, pul)
    P["gear"] = gear
    return P


@move("leverage-shrug", 140, 8, pri=["traps"])
def _(t):
    P = shrug(t)

    def gear(g, at):
        for s in "LR":
            sx, h = SX[s], at["grip" + s]
            g.rod(h - V3(0, 0.07, 0), h + V3(0, 0.07, 0), 0.016, "iron")
            out = V3(h[0] + sx * 0.10, h[1], h[2])
            for q in (-0.07, 0.07):
                g.rod(h + V3(0, q, 0), out + V3(0, q, 0), 0.012, "iron")
            piv = V3(out[0], 0.85, 0.55)
            g.beam(piv, out + V3(0, -0.40, (out[2] - piv[2]) * 0.45), 0.05)
            g.disc(out + V3(sx * 0.07, -0.33, (out[2] - piv[2]) * 0.36), (1, 0, 0), 0.19, 0.05)
            g.beam(piv, (out[0], 0.85, 0.03), 0.06)
            g.box((out[0], 0.35, 0.025), (0.07, 1.5, 0.05), mat="frame")
        g.beam((-0.30, 0.85, 0.55), (0.30, 0.85, 0.55), 0.05)
    P["gear"] = gear
    return P


@move("calf-machine-shoulder-shrug", 134, 10, pri=["traps"])
def _(t):
    P = shrug_hands(body(chest=1, head=0), t, lambda sx: V3(sx * 0.12, 0, -1), lambda sx: V3(sx * 0.04, -0.10, -1), lambda s: FWD)
    for s in "LR":
        P["hand"][s]["curl"] = (20, 26, 16)

    def gear(g, at):
        top = at["shoL"][2] + 0.115
        for s in "LR":
            x = at["sho" + s][0] - SX[s] * 0.045
            g.box((x, -0.02, top), (0.11, 0.26, 0.07), mat="pad", bevel=0.025)
            g.beam((x, 0.02, top + 0.045), (x, -0.55, top - 0.06), 0.045)
        g.box((0, -0.36, 0.03), (0.56, 0.8, 0.05), mat="frame")
        for sx in (-0.2, 0.2):
            g.beam((sx, -0.62, 0.03), (sx, -0.62, 1.85), 0.055)
        g.beam((-0.2, -0.62, 1.85), (0.2, -0.62, 1.85), 0.055)
        g.box((0, -0.58, top - 0.06), (0.42, 0.07, 0.10), mat="frame")
        for i in range(8):
            g.box((0, -0.62, 0.10 + 0.05 * i), (0.26, 0.12, 0.044), mat="iron", bevel=0.005)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ remada alta
def upright(t, x0, x1, y=-0.185, axis=OVER):
    P = body(chest=0, head=2)
    at = look(P)
    sh = at["shoL"]
    for s in "LR":
        lo, hi = V3(SX[s] * x0, y, 0.815), V3(SX[s] * x1, y - 0.015, sh[2] - 0.03)
        p = mix(lo, hi, t)
        p[1] -= 0.03 * math.sin(math.pi * t)
        P["hand"][s] = dict(pos=p, axis=axis(s), pole=(SX[s], 0.12, 0.10 + 0.55 * t), clav=2 + 12 * t)
    return P


@move("standing-dumbbell-upright-row", 112, 6)
def _(t):
    P = upright(t, 0.13, 0.15)
    P["gear"] = dumbbells
    return P


@move("smith-machine-upright-row", 112, 8)
def _(t):
    P = upright(t, 0.19, 0.19)
    P["gear"] = lambda g, at: (g.barbell(grips(at), plate=0.15), smith(g, at))
    return P


@move("upright-cable-row", 118, 8)
def _(t):
    P = upright(t, 0.13, 0.13, -0.20)

    def gear(g, at):
        m, pul = grips(at), front_pulley(g, 0.16, -0.78, 1.7)
        g.rod(m - V3(0.27, 0, 0), m + V3(0.27, 0, 0), 0.015)
        d = nrm(pul - m)
        g.rod(m, m + d * 0.08, 0.01)
        g.cable(m + d * 0.08, pul)
    P["gear"] = gear
    return P


@move("upright-row-with-bands", 112, 6)
def _(t):
    P = upright(t, 0.12, 0.13)

    def gear(g, at):
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.06, h + a * 0.06, 0.016, "iron")
            for q in (-1, 1):
                g.rod(h + a * 0.055 * q, (SX[s] * 0.12, -0.06, 0.012), 0.007, "band")
        g.rod((-0.13, -0.06, 0.010), (0.13, -0.06, 0.010), 0.009, "band")
    P["gear"] = gear
    return P


@move("kettlebell-sumo-high-pull", 34, 8)
def _(t):
    leg, arm = float(smooth(t, 0.0, 0.62)), float(smooth(t, 0.42, 1.0))
    P = body((0.12 * (1 - leg), mix(0.60, HIP[2] - 0.045, leg)), 48 * (1 - leg), 46 * (1 - leg), 14 * (1 - leg), feet={s: foot(s, 0.33, 0.02, 34) for s in "LR"})
    at = look(P)
    m = V3(0, 0, 0)
    sh = at["shoL"]
    lo = V3(0, sh[1] - 0.02 - 0.10 * leg, sh[2] - 0.555)
    m = mix(lo, V3(0, -0.24, sh[2] - 0.06), arm)
    for s in "LR":
        P["hand"][s] = dict(pos=m + V3(SX[s] * 0.036, 0, 0), axis=(-SX[s], 0, 0), pole=(SX[s], 0.12, 0.05 + 0.6 * arm), clav=2 + 10 * arm)
    P["gear"] = lambda g, at: g.kettlebell(m, (1, 0, 0), DOWN)
    return P


# ------------------------------------------------------------------ remadas curvadas
def kettlebells(g, at):
    for s in "LR":
        g.kettlebell(at["grip" + s], at["axis" + s], DOWN)


@move("two-arm-kettlebell-row", 122, 14)
def _(t):
    P = bent_row(t, 0.20, lambda s: FWD, -0.16, (0.28, 0.03, 0.80))
    P["gear"] = kettlebells
    return P


@move("alternating-kettlebell-row", 122, 14, cycle=16)
def _(u):
    P = bent_row(0, 0.20, lambda s: FWD, -0.16, (0.28, 0.03, 0.80))
    for s, k in (("L", bump(u * 2)), ("R", bump(u * 2 - 1))):
        P["hand"][s] = bent_row(k, 0.20, lambda s: FWD, -0.16, (0.28, 0.03, 0.80))["hand"][s]
    P["gear"] = kettlebells
    return P


def brace_knee(P, at, s="R"):
    """Mão livre apoiada na coxa, logo acima do joelho."""
    k = mix(at["knee" + s], at["hip"] + V3(SX[s] * 0.10, 0, 0), 0.16)
    P["hand"][s] = dict(pos=k + V3(0, -0.055, 0.075), axis=(-SX[s], 0, 0), fingers=nrm(V3(SX[s] * 0.2, -0.75, -0.6)), pole=(SX[s] * 0.8, 0.6, 0.4), flat=True, clav=0)


@move("one-arm-kettlebell-row", 118, 14)
def _(t):
    P = bent_row(t, 0.18, lambda s: FWD, -0.16, (0.27, 0.03, 0.80))
    solve(P)
    brace_knee(P, P["at"])
    P["gear"] = lambda g, at: g.kettlebell(at["gripL"], at["axisL"], DOWN)
    return P


@move("bent-over-two-dumbbell-row-with-palms-in", 118, 14)
def _(t):
    P = bent_row(t, 0.17, lambda s: FWD, -0.16, (0.23, 0.05, 0.80))
    P["gear"] = dumbbells
    return P


@move("smith-machine-bent-over-row", 146, 12)
def _(t):
    P = bent_row(t, 0.27, OVER, -0.12, (0.27, -0.12, 0.86))
    P["gear"] = lambda g, at: (g.barbell(grips(at)), smith(g, at))
    return P


@move("reverse-grip-bent-over-rows", 122, 14)
def _(t):
    P = bent_row(t, 0.22, UNDER, -0.16, (0.20, -0.02, 0.82))
    P["gear"] = lambda g, at: g.barbell(grips(at))
    return P


@move("straight-bar-bench-mid-rows", 118, 12)
def _(t):
    P = bent_row(t, 0.27, OVER, -0.17, (0.27, -0.08, 0.84))
    up = V3(0, 0, 0.44)
    P["p"] = P["p"] + up
    for s in "LR":
        P["foot"][s] = foot(s, 0.09, 0.0, 6, z=0.44)
        P["hand"][s]["pos"] = P["hand"][s]["pos"] + up

    def gear(g, at):
        g.bench(-0.42, 0.72, 0.44, 0.34)
        g.barbell(grips(at))
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ barra presa ao chão
def landmine(g, m, x=0.0, y=1.15, plates=True):
    """Barra com uma ponta no apoio de solo atrás e a outra carregada à frente."""
    piv = V3(x, y, 0.06)
    d = nrm(np.asarray(m, float) - piv)
    end = np.asarray(m, float) + d * 0.36
    g.rod(piv, end, 0.0145)
    g.box((x, y, 0.03), (0.16, 0.20, 0.06), mat="frame")
    if plates:
        for k in (0.05, 0.095):
            g.disc(end - d * k, d, 0.15, 0.038)


@move("t-bar-row-with-handle", 118, 14)
def _(t):
    P = bent_row(t, 0.055, lambda s: FWD, -0.14, (0.055, -0.10, 0.80))
    for s in "LR":
        P["foot"][s] = foot(s, 0.21, 0.0, 14)
        P["hand"][s]["pole"] = (SX[s] * 0.6, 1, 0.5)

    def gear(g, at):
        m = grips(at)
        landmine(g, m - V3(0, 0, 0.075))
        for s in "LR":
            h = at["grip" + s]
            g.rod(h - V3(0, 0.06, 0), h + V3(0, 0.06, 0), 0.016, "iron")
            for q in (-0.055, 0.055):
                g.rod(h + V3(0, q, 0), m + V3(0, q, -0.085), 0.008)
    P["gear"] = gear
    return P


@move("bent-over-two-arm-long-bar-row", 118, 14)
def _(t):
    P = bent_row(t, 0.02, lambda s: FWD, -0.14, (0.02, -0.10, 0.80))
    for s in "LR":
        P["foot"][s] = foot(s, 0.21, 0.0, 14)
        d = nrm(V3(0, 1.15, 0.06) - P["hand"][s]["pos"])
        P["hand"][s].update(pos=P["hand"][s]["pos"] * V3(0, 1, 1) + d * (0.0 if s == "L" else 0.09) + V3(0, 0, 0.035 * (1 - t)), axis=-d, pole=(SX[s] * 0.6, 1, 0.5))
    P["gear"] = lambda g, at: landmine(g, at["gripL"])
    return P


def one_arm_landmine(t, x, brace, hip=None):
    P = bent_row(t, x, lambda s: FWD, -0.14, (0.25, -0.03, 0.78))
    solve(P)
    if brace:
        brace_knee(P, P["at"])
    else:
        P["hand"]["R"] = dict(pos=P["at"]["hip"] + V3(-0.175, -0.05, 0.08), axis=nrm(V3(0.2, -0.9, 0.2)), fingers=(0.35, -0.5, -0.8), pole=(-0.6, 1, 0.5), curl=(14, 20, 12))
    P["gear"] = lambda g, at: landmine(g, at["gripL"], x)
    return P


@move("bent-over-one-arm-long-bar-row", 112, 14)
def _(t):
    return one_arm_landmine(t, 0.20, True)


@move("one-arm-long-bar-row", 128, 14)
def _(t):
    P = one_arm_landmine(t, 0.24, False)
    P["foot"] = dict(L=foot("L", 0.10, 0.16, 8, 18), R=foot("R", 0.12, -0.14, 8))
    return P


# ------------------------------------------------------------------ deitado de bruços no banco inclinado
def prone_incline(phi=30, x=0.09):
    """De bruços no banco inclinado, com a ponta dos pés no chão."""
    P = plank_line(phi, 0.86, 0, -8)
    for s in "LR":
        P["foot"][s]["R"] = rx(62)
    return P


def prone_bench(g, P, at):
    u, n = P["Rc"] @ UP, P["Rc"] @ FWD
    c = at["chest"] + n * 0.20 - u * 0.17
    g.box(c, (0.27, 0.07, 0.62), P["Rc"], bevel=0.025)
    b = c - u * 0.10 + n * 0.03
    g.beam(b, (0, b[1] + 0.02, 0.04), 0.06)
    g.beam(c + u * 0.18 + n * 0.03, (0, b[1] + 0.02, 0.30), 0.04)
    g.box((0, b[1] + 0.05, 0.025), (0.09, 0.75, 0.05), mat="frame")
    for q in (-0.32, 0.36):
        g.box((0, b[1] + 0.05 + q, 0.02), (0.5, 0.07, 0.04), mat="frame")


def prone_row(t, low, high, axis, pole):
    P = prone_incline()
    at = look(P)
    for s in "LR":
        r = mix(low, high, t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=axis(s), pole=pole(s), clav=0, prot=8 - 20 * t)
    P["gear"] = lambda g, at: (prone_bench(g, P, at), dumbbells(g, at))
    return P


@move("incline-bench-pull", 128, 16)
def _(t):
    return prone_row(t, (0.05, -0.03, -0.555), (0.27, 0.03, -0.225), OVER, lambda s: V3(SX[s], 0.1, 0.6))


@move("dumbbell-incline-row", 122, 14)
def _(t):
    return prone_row(t, (0.02, -0.03, -0.560), (0.07, 0.17, -0.17), lambda s: FWD, lambda s: V3(SX[s] * 0.35, 1, 0.6))


@move("middle-back-shrug", 128, 16, pri=["traps", "back"])
def _(t):
    P = prone_incline()
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.05, -0.02, -1)), fore=nrm(V3(SX[s] * 0.02, -0.05, -1)), axis=FWD, clav=0, prot=14 - 40 * t)
    P["gear"] = lambda g, at: (prone_bench(g, P, at), dumbbells(g, at))
    return P


@move("lying-cambered-barbell-row", 118, 12)
def _(t):
    top = 0.72
    P = body((0.30, top + 0.125), 90, 90, 72)
    for s in "LR":
        P["foot"][s] = dict(along_body(P, s), plantar=45)
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + mix((SX[s] * 0.13, 0.10, -0.55), (SX[s] * 0.15, 0.17, -0.24), t), axis=OVER(s), pole=(SX[s] * 0.7, 0.8, 0.5), clav=0, prot=8 - 20 * t)

    def gear(g, at):
        g.box((0, 0.42, top - 0.035), (0.28, 1.55, 0.07), bevel=0.025)
        for y in (-0.28, 1.08):
            g.beam((0, y, 0.03), (0, y, top - 0.07), 0.05)
            g.box((0, y, 0.02), (0.5, 0.07, 0.04), mat="frame")
        m = grips(at)
        for sx in (-1, 1):  # barra curva: o meio baixa para não bater no banco
            g.rod(m + V3(sx * 0.22, 0, 0), m + V3(sx * 0.80, 0, 0), 0.0145)
            g.rod(m + V3(sx * 0.22, 0, 0), m + V3(sx * 0.12, 0, -0.09), 0.0145)
            g.disc(m + V3(sx * 0.68, 0, 0), (1, 0, 0), 0.17, 0.035)
            g.disc(m + V3(sx * 0.72, 0, 0), (1, 0, 0), 0.12, 0.03)
        g.rod(m + V3(-0.12, 0, -0.09), m + V3(0.12, 0, -0.09), 0.0145)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ sentado, em pé e com o peso do corpo
@move("elevated-cable-rows", 118, 10)
def _(t):
    return low_row(t, 0.13)


@move("seated-one-arm-cable-pulley-rows", 122, 10)
def _(t):
    return low_row(t, single=True)


class BackLine:
    """Corpo reto de costas para o chão, apoiado nos calcanhares e puxado pelas mãos."""

    def __init__(self, ank, hand, stop=80):
        self.ank, self.hand, self.stop = V3(*ank), V3(*hand), stop

    def sho(self, th):
        return self.ank + rx(-90 + th) @ V3(0, SHO[1] - ANK[1], SHO[2] - ANK[2])

    def pose(self, d, x, axis, pole, prot=0.0):
        """`d` é a distância entre ombro e mão no plano do corpo."""
        th = bisect(lambda a: d - np.linalg.norm(self.sho(a) - self.hand), 2, self.stop)
        R = -90 + th
        P = body((0, 0.5), R, R, R + 8)
        P["p"] = P["p"] + self.ank - (look(P)["hip"] + P["Rp"] @ (V3(0, ANK[1], ANK[2]) - V3(0, HIP[1], HIP[2])))
        for s in "LR":
            P["foot"][s] = dict(along_body(P, s), plantar=8)
            P["hand"][s] = dict(pos=self.hand + V3(SX[s] * x, 0, 0), axis=axis(s), pole=pole(s), clav=0, prot=prot)
        return P


def strap_pair(g, at, top, x):
    for s in "LR":
        h, a = at["grip" + s], at["axis" + s]
        k = h + nrm(V3(SX[s] * x, *top) - h) * 0.20
        g.rod(h - a * 0.065, h + a * 0.065, 0.017, "iron")
        for q in (-1, 1):
            g.rod(h + a * 0.06 * q, k, 0.008, "band")
        g.rod(k, (SX[s] * x, *top), 0.010, "band", fit=False)


@move("suspended-row", 112, 8)
def _(t):
    k = BackLine((0, -0.62, 0.085), (0, -0.42, 1.12))
    P = k.pose(mix(0.55, 0.20, t), mix(0.15, 0.21, t), lambda s: nrm(V3(-SX[s] * (1 - t), 0.9 * t, 0.12)), lambda s: V3(SX[s] * 0.5, 0.7, -0.8), 8 - 20 * t)

    def gear(g, at):
        strap_pair(g, at, (-0.72, 2.35), 0.08)
        g.beam((-0.55, -0.72, 2.36), (0.55, -0.72, 2.36), 0.06, fit=False)
        for sx in (-0.55, 0.55):
            g.beam((sx, -0.90, 0.03), (sx, -0.72, 2.36), 0.06, fit=False)
            g.box((sx, -0.90, 0.025), (0.08, 0.7, 0.05), mat="frame", fit=False)
    P["gear"] = gear
    return P


@move("inverted-row-with-straps", 60, 8)
def _(t):
    k = BackLine((0, -1.06, 0.085), (0, 0.10, 0.80), 36)
    P = k.pose(mix(0.53, 0.23, t), 0.24, lambda s: V3(0, -1, 0.0), lambda s: V3(SX[s] * 0.8, 0.3, -1), 8 - 20 * t)

    def gear(g, at):
        for s in "LR":
            h = at["grip" + s]
            for q in (-0.05, 0.05):
                g.rod(h + V3(0, q, 0), (SX[s] * 0.24, 0.12, 1.02), 0.010, "rope")
            g.rod(h - V3(0, 0.06, 0), h + V3(0, 0.06, 0), 0.017, "iron")
            g.rod((SX[s] * 0.24, 0.12, 1.0), (SX[s] * 0.24, 0.12, 1.40), 0.012, "rope")
        g.rod((-0.72, 0.12, 1.40), (0.72, 0.12, 1.40), 0.0145)
        for sx in (-0.66, 0.66):
            g.beam((sx, 0.36, 0.03), (sx, 0.36, 1.55), 0.055)
            g.beam((sx, 0.12, 1.38), (sx, 0.36, 1.38), 0.04)
            g.box((sx, 0.30, 0.025), (0.08, 0.8, 0.05), mat="frame")
    P["gear"] = gear
    return P


@move("leverage-iso-row", 124, 10)
def _(t):
    hip = (0.20, 0.60)
    P = body(hip, 6, 8 - 6 * t, 0)
    P["foot"] = {s: foot(s, 0.20, hip[0] - 0.40, 16) for s in "LR"}
    at = look(P)
    for s in "LR":
        sx, sh = SX[s], at["sho" + s]
        P["hand"][s] = dict(pos=sh + mix((sx * 0.02, -0.53, -0.14), (sx * 0.07, -0.15, -0.23), t), axis=nrm(V3(-sx * 0.15, 0.1, 1)), pole=(sx * 0.4, 0.8, -1), clav=0, prot=12 - 26 * t)

    def gear(g, at):
        g.box((0, hip[0] - 0.02, hip[1] - 0.14), (0.34, 0.36, 0.07), bevel=0.025)
        g.beam((0, hip[0] - 0.02, hip[1] - 0.17), (0, hip[0] - 0.02, 0.03), 0.07)
        pad = V3(0, at["chest"][1] - 0.235, at["chest"][2] - 0.10)
        g.box(pad, (0.24, 0.07, 0.40), rx(8), bevel=0.025)
        g.beam(pad + V3(0, -0.03, 0), (0, -0.62, pad[2]), 0.05)
        g.beam((0, -0.62, 0.03), (0, -0.62, 1.70), 0.07)
        g.box((0, -0.20, 0.025), (0.10, 1.05, 0.05), mat="frame")
        g.box((0, -0.68, 0.025), (0.95, 0.09, 0.05), mat="frame")
        g.beam((-0.34, -0.62, 1.70), (0.34, -0.62, 1.70), 0.055)
        for s in "LR":
            sx, h, a = SX[s], at["grip" + s], at["axis" + s]
            piv, out = V3(sx * 0.34, -0.62, 1.70), h + V3(sx * 0.09, -0.02, 0.10)
            g.rod(h - a * 0.065, h + a * 0.065, 0.017, "iron")
            g.rod(h + a * 0.065, out, 0.013, "iron")
            g.beam(piv, out, 0.045)
            g.disc(mix(piv, out, 0.45) + V3(sx * 0.055, 0, 0), (1, 0, 0), 0.15, 0.04)
    P["gear"] = gear
    return P


@move("alternating-renegade-row", 58, 14, cycle=18)
def _(u):
    k = Plank(0.225, x=0.20, feet=0.22)
    P = k.at(0)
    at = look(P)
    for s, v in (("L", bump(u * 2)), ("R", bump(u * 2 - 1))):
        lo = k.hand + V3(SX[s] * 0.20, 0, 0)
        hi = V3(SX[s] * 0.235, k.hand[1] + 0.27, at["shoL"][2] - 0.16)
        P["hand"][s] = dict(pos=mix(lo, hi, v), axis=FWD, pole=(SX[s] * 0.35, 1, 0.4), clav=0, prot=6 - 18 * v)
    P["gear"] = kettlebells
    return P


def sled(g, y, face=1):
    """Trenó com anilhas; `face` é o lado de onde ele é puxado."""
    for sx in (-0.22, 0.22):
        g.beam((sx, y - 0.37, 0.04), (sx, y + 0.37, 0.04), 0.055)
        g.beam((sx, y + face * 0.37, 0.04), (sx, y + face * 0.47, 0.13), 0.05)
    g.box((0, y, 0.085), (0.52, 0.40, 0.04), mat="frame", bevel=0.008)
    g.rod((0, y, 0.10), (0, y, 0.52), 0.022)
    for i in range(3):
        g.disc((0, y, 0.13 + 0.047 * i), UP, 0.19, 0.04)


@move("sled-row", 112, 10)
def _(t):
    P = body((0.14, 0.84), 12 - 16 * t, 18 - 26 * t, 6 - 6 * t, feet={s: foot(s, 0.15, -0.02, 12) for s in "LR"})
    at = look(P)
    for s in "LR":
        sx, sh = SX[s], at["sho" + s]
        P["hand"][s] = dict(pos=mix(sh + V3(sx * 0.0, -0.44, -0.35), sh + V3(sx * 0.06, -0.10, -0.30), t), axis=nrm(V3(-sx * 0.2, 0.3, 1)), pole=(sx * 0.4, 0.8, -0.7), clav=0, prot=12 - 26 * t)

    def gear(g, at):
        y = -1.62 + 0.36 * t
        sled(g, y, 1)
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.055, h + a * 0.055, 0.016, "iron")
            for q in (-1, 1):
                g.rod(h + a * 0.05 * q, (SX[s] * 0.22, y + 0.47, 0.13), 0.007, "band")
    P["gear"] = gear
    return P


@move("shotgun-row", 122, 8)
def _(t):
    P = body((0.10, 0.82), 14 - 6 * t, 20 - 12 * t, 6, feet=dict(L=foot("L", 0.13, 0.30, 24, 10), R=foot("R", 0.12, -0.28, 6)))
    P["Rc"] = rz(-16 + 30 * t) @ P["Rc"]
    at = look(P)
    sh = at["shoL"]
    P["hand"]["L"] = dict(pos=mix(sh + V3(-0.08, -0.46, -0.28), sh + V3(0.04, -0.02, -0.33), t), axis=nrm(mix((-1, 0.1, 0.2), (0.9, 0.5, 0.1), t)), pole=(0.35, 1, -0.5), clav=0, prot=14 - 28 * t)
    P["hand"]["R"] = dict(pos=at["hip"] + V3(-0.175, -0.05, 0.10), axis=nrm(V3(0.2, -0.75, 0.5)), fingers=(0.35, -0.7, -0.6), pole=(-1, 0.5, 0), curl=(14, 20, 12))
    P["gear"] = lambda g, at: handle(g, at, "L", front_pulley(g, 0.30, -1.15, 1.8), True)
    return P


# ------------------------------------------------------------------ levantamento terra
def deadlift(t, start=0.0, lift=0.0, x=0.25, axis=OVER, gear=None, bar=True):
    """`start` pula a parte de baixo (barra nos pinos); `lift` sobe a pessoa num apoio."""
    t = start + (1 - start) * t
    P = body((0.25 * (1 - t) ** 1.2 + 0.01, 0.8), (64 + 60 * lift) * (1 - t) + 1, (61 + 60 * lift) * (1 - t) + 1, 26 * (1 - t), feet={s: foot(s, 0.13, 0.0, 12, z=lift) for s in "LR"})
    at = shift(P, "shoL", (None, None, 0.803 + (1.397 + lift - 0.803) * t))
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=-0.175, x=x), axis=axis(s), pole=(SX[s] * 0.4, 1, 0), clav=0)
    P["gear"] = lambda g, at: (bar and g.barbell(grips(at), plate=0.205), gear and gear(g, at))
    return P


MIXED = lambda s: V3(-1, 0, 0)  # uma palma para a frente e outra para trás


@move("axle-deadlift", 110, 8)
def _(t):
    def gear(g, at):
        m = grips(at)
        g.rod(m - V3(0.875, 0, 0), m + V3(0.875, 0, 0), 0.025)
        for sx in (-1, 1):
            g.disc(m + V3(sx * 0.745, 0, 0), (1, 0, 0), 0.205, 0.045)
            g.disc(m + V3(sx * 0.79, 0, 0), (1, 0, 0), 0.205, 0.045)
    return deadlift(t, axis=MIXED, gear=gear, bar=False)


@move("deadlift-with-chains", 110, 8)
def _(t):
    return deadlift(t, gear=lambda g, at: [chain(g, grips(at) + V3(sx * 0.84, 0, -0.01)) for sx in (-1, 1)])


def band_loops(top=None, x=0.62):
    """Elásticos da barra até o chão ou até o alto da gaiola."""
    def gear(g, at):
        m = grips(at)
        for sx in (-1, 1):
            c = m + V3(sx * x, 0, 0)
            g.disc(c, (1, 0, 0), 0.024, 0.05, "band", 0.004)
            for q in (-0.022, 0.022):
                g.rod(c + V3(0, q, 0), (sx * x, m[1] + q, top or 0.02), 0.009, "band", fit=top is None)
    return gear


def rack(g, y, x=0.52, top=2.15, pins=None):
    """Gaiola: quatro colunas e, se houver, pinos de apoio na altura `pins`."""
    for sx in (-x, x):
        for yy in (y - 0.42, y + 0.42):
            g.beam((sx, yy, 0.03), (sx, yy, top), 0.055, fit=False)
        g.beam((sx, y - 0.42, top), (sx, y + 0.42, top), 0.05, fit=False)
        g.box((sx, y, 0.025), (0.07, 0.95, 0.05), mat="frame")
        if pins:
            g.beam((sx, y - 0.42, pins), (sx, y + 0.42, pins), 0.035)
    g.beam((-x, y - 0.42, top), (x, y - 0.42, top), 0.05, fit=False)
    g.beam((-x, y + 0.42, top), (x, y + 0.42, top), 0.05, fit=False)


@move("deadlift-with-bands", 110, 8)
def _(t):
    return deadlift(t, gear=band_loops(x=0.20))


@move("reverse-band-deadlift", 161, 8)
def _(t):
    return deadlift(t, gear=lambda g, at: (band_loops(2.12, 0.52)(g, at), rack(g, -0.175)))


@move("deficit-deadlift", 110, 8)
def _(t):
    return deadlift(t, lift=0.07, gear=lambda g, at: g.box((0, -0.03, 0.035), (0.60, 0.42, 0.07), mat="step", bevel=0.01))


def rack_pull(t, extra=None):
    base = deadlift(0.0, 0.40)
    solve(base)
    pin = grips(base["at"])[2] - 0.032
    return deadlift(t, 0.40, gear=lambda g, at: (rack(g, -0.175, pins=pin), extra and extra(g, at)))


@move("rack-pulls", 161, 8)
def _(t):
    return rack_pull(t)


@move("rack-pull-with-bands", 161, 8)
def _(t):
    return rack_pull(t, band_loops(x=0.40))


# ------------------------------------------------------------------ good morning e extensão lombar
def bar_on_back(P, grip=0.38):
    """Barra apoiada atrás dos ombros, com as mãos nela."""
    b = look(P)["chest"] + P["Rc"] @ (V3(0, hd("spine01")[1] + 0.125, SHO[2] + 0.005) - hd("spine01"))
    for s in "LR":
        P["hand"][s] = dict(pos=b + V3(SX[s] * grip, 0, 0), axis=(-SX[s], 0, 0), fingers=P["Rc"] @ V3(0, 0.25, 1), pole=P["Rc"] @ V3(SX[s] * 0.25, 0.5, -1), clav=4, prot=-12)
    return b


@move("stiff-leg-barbell-good-morning", 112, 8)
def _(t):
    P = body((0.01 + 0.25 * t, HIP[2] - 0.012 - 0.02 * t), 78 * t + 2, 76 * t + 2, 48 * t, feet={s: foot(s, 0.15, 0.0, 10) for s in "LR"})
    b = bar_on_back(P)
    P["gear"] = lambda g, at: g.barbell(b, plate=0.19)
    return P


@move("seated-good-mornings", 108, 8)
def _(t):
    hip = (0.20, 0.56)
    P = body(hip, 4 + 34 * t, 6 + 50 * t, 34 * t)
    P["foot"] = {s: foot(s, 0.24, hip[0] - 0.42, 18) for s in "LR"}
    b = bar_on_back(P)
    P["gear"] = lambda g, at: (g.barbell(b, plate=0.19), g.box((0, hip[0] + 0.02, 0.225), (0.46, 0.42, 0.45), mat="step", bevel=0.012))
    return P


@move("weighted-ball-hyperextension", 108, 10)
def _(t):
    r = 0.29
    P = body((0.13, 0.60 + 0.015 * t), 72 - 6 * t, 104 - 46 * t, 98 - 52 * t)
    for s in "LR":
        P["foot"][s] = foot(s, 0.18, 1.02, 6, 62, pole=V3(SX[s] * 0.1, -1, -0.5))
    at = look(P)
    c = at["head"] + P["Rh"] @ V3(0, 0.115, 0.06)
    for s in "LR":
        P["hand"][s] = dict(pos=c + P["Rh"] @ V3(SX[s] * 0.10, 0.015, 0), axis=P["Rh"] @ UP, fingers=P["Rh"] @ V3(-SX[s], 0, 0.1), pole=P["Rc"] @ V3(SX[s], 0.3, 0), flat=True, clav=8, curl=(16, 20, 12))
    P["gear"] = lambda g, at: (g.ball((0, -0.03, r), r, "step"), g.disc(c, P["Rh"] @ BACK, 0.115, 0.025))
    return P


@move("hyperextensions-with-no-hyperextension-bench", 112, 10)
def _(t):
    top = 0.62
    P = body((0.0, top + 0.125), 90, 90 + 46 * (1 - t), 82 + 46 * (1 - t))
    P["Rp"] = rx(90 + 14 * (1 - t))
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.03, 1, -0.03)), fore=nrm(V3(0, 1, -0.03)), pole=DOWN, plantar=40)
        P["hand"][s] = dict(pos=look(P)["chest"] + P["Rc"] @ V3(-SX[s] * 0.06, -0.235 - (0.03 if s == "L" else 0), 0.02), axis=P["Rc"] @ nrm(V3(-SX[s] * 0.3, 0, 1)),
                            fingers=P["Rc"] @ V3(-SX[s], 0, 0.35), pole=P["Rc"] @ V3(SX[s] * 0.8, -0.5, -0.8), flat=True, clav=0)

    def gear(g, at):
        g.box((0, 0.53, top - 0.035), (0.30, 1.12, 0.07), bevel=0.025)
        for y in (0.12, 0.94):
            g.beam((0, y, 0.03), (0, y, top - 0.07), 0.05)
            g.box((0, y, 0.02), (0.5, 0.07, 0.04), mat="frame")
        an = (at["ankleL"] + at["ankleR"]) / 2 - V3(0, 0.05, 0)
        g.box(an + V3(0, 0, 0.065), (0.34, 0.07, 0.014), mat="band", bevel=0.004)  # faixa no lugar do parceiro
        for sx in (-0.17, 0.17):
            g.box((sx, an[1], (an[2] + 0.065 + top - 0.08) / 2), (0.014, 0.07, an[2] + 0.065 - top + 0.09), mat="band", bevel=0.004)
    P["gear"] = gear
    return P


@move("bent-arm-barbell-pullover", 74, 16)
def _(t):
    P = supine()
    for s in "LR":
        overhead_arc(P, s, 82 + 96 * t, 0.43, 0.06, TO_FEET(s), pole=(SX[s] * 0.8, 0.0 - 0.5 * (1 - t), 0.35 * t))
    P["gear"] = lambda g, at: (flat_bench(g), g.barbell(grips(at), length=1.4, plate=0.12))
    return P


# ------------------------------------------------------------------ força bruta e arremessos
def hug(P, c, r, low=0.0):
    """Braços em volta de um objeto redondo."""
    for s in "LR":
        P["hand"][s] = dict(pos=np.asarray(c, float) + V3(SX[s] * r * 0.80, -r * 0.62, -r * 0.30 - low), axis=nrm(V3(0, -0.35, 1)), fingers=nrm(V3(-SX[s] * 0.9, -0.55, -0.2)),
                            pole=(SX[s], 0.4, 0.2), flat=True, clav=0, prot=16, curl=(18, 22, 14))


def stone_lift(t, r, draw):
    hy, hz, pel, ch, cy, cz = keyed(t, [(0, 0.34, 0.56, 88, 96, -0.10, r), (0.34, 0.32, 0.62, 66, 72, -0.16, 0.50), (0.55, 0.26, 0.50, 26, 36, -0.12, 0.76), (1.0, -0.01, 0.875, -4, -4, -0.33, 1.13)])
    P = body((hy, hz), pel, ch, ch * 0.45, feet={s: foot(s, 0.27, 0.02, 22) for s in "LR"})
    c = V3(0, cy, cz)
    hug(P, c, r)
    P["gear"] = lambda g, at: draw(g, c)
    return P


@move("atlas-stones", 74, 8)
def _(t):
    return stone_lift(t, 0.215, lambda g, c: g.ball(c, 0.215, "frame"))


@move("atlas-stone-trainer", 74, 8)
def _(t):
    def draw(g, c):
        g.rod(c - V3(0, 0, 0.17), c + V3(0, 0, 0.17), 0.185, "pad", 0.05)
        g.rod(c - V3(0, 0, 0.21), c + V3(0, 0, 0.26), 0.022)
        g.disc(c - V3(0, 0, 0.19), UP, 0.20, 0.04)
    return stone_lift(t, 0.215, draw)


@move("keg-load", 78, 8, cycle=26)
def _(u):
    P = travel(u, [(0, 1.32, 0.56, 82, 92, 40), (0.06, 1.32, 0.56, 82, 92, 40), (0.24, 1.05, 0.86, 2, 0, 0), (0.40, 0.62, 0.86, -3, -5, 0), (0.56, 0.18, 0.86, -3, -5, 0), (0.70, -0.20, 0.86, 0, 0, 0),
                       (0.86, -0.30, 0.89, 14, 16, 4), (1.0, -0.30, 0.89, 10, 10, 4)],
               [(0, 1.02, 0, 0), (0.24, 1.02, 0, 8), (0.31, 0.75, 0.08, 15), (0.38, 0.42, 0, 0), (0.52, 0.42, 0, 35), (0.60, 0.05, 0.08, 20), (0.69, -0.30, 0, 0), (1.0, -0.30, 0, 6)],
               [(0, 1.02, 0, 0), (0.36, 1.02, 0, 35), (0.45, 0.45, 0.08, 15), (0.53, 0.05, 0, 0), (0.66, 0.05, 0, 35), (0.76, -0.24, 0.05, 15), (0.82, -0.30, 0, 0), (1.0, -0.30, 0, 6)])
    at = look(P)
    ground, plat = V3(0, 0.80, 0.29), V3(0, -0.92, 1.13)
    up, put = float(smooth(u, 0.06, 0.24)), float(smooth(u, 0.70, 0.88))
    c = mix(mix(ground, at["chest"] + V3(0, -0.36, -0.10), up), plat, put)
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.185, -0.05, -0.12 + 0.04 * SX[s]), axis=nrm(V3(0, -0.3, 1)), fingers=nrm(V3(-SX[s] * 0.35, -1, -0.1)), pole=(SX[s], 0.5, -0.1), flat=True, clav=0, prot=14)

    def gear(g, at):
        for q, r in ((-0.21, 0.155), (-0.10, 0.178), (0.0, 0.182), (0.10, 0.178), (0.21, 0.155)):
            g.disc(c + V3(0, 0, q), UP, r, 0.115, "step", 0.012)
        for q in (-0.13, 0.13):
            g.disc(c + V3(0, 0, q), UP, 0.186, 0.022, "iron", 0.004)
        g.box((0, -0.98, 0.42), (0.75, 0.62, 0.84), mat="step", bevel=0.012)
    P["gear"] = gear
    return P


def ball_overhead(P, c, tilt):
    """Mãos na bola com os dedos para cima, inclinadas junto com os braços."""
    f = nrm(V3(0, math.sin(math.radians(tilt)), math.cos(math.radians(tilt))))
    for s in "LR":
        P["hand"][s] = dict(pos=np.asarray(c, float) + V3(SX[s] * (BALL_R + 0.004), 0, 0) - f * 0.03, axis=nrm(np.cross(f, V3(1, 0, 0)) * -1 + V3(0, 0, 0.001)), fingers=f,
                            pole=(SX[s] * 0.8, -0.5, -0.2), flat=True, clav=10, curl=(14, 16, 10))


@move("overhead-slam", 66, 6, cycle=22)
def _(u):
    a, bend, hold = keyed(u, [(0, 40, 0.35, 0), (0.26, 178, 0.0, 0), (0.36, 178, 0.0, 0), (0.50, 56, 0.85, 0), (0.62, 46, 1.0, 0), (0.74, 46, 1.0, 0), (1.0, 40, 0.35, 0)])
    P = body((0.02 + 0.22 * bend, HIP[2] - 0.012 - 0.20 * bend), 44 * bend, 58 * bend - 4 * (1 - bend), 22 * bend, feet={s: foot(s, 0.19, 0.02, 16) for s in "LR"})
    at = look(P)
    sh = (at["shoL"] + at["shoR"]) / 2
    r = math.radians(a)
    m = sh + P["Rc"] @ V3(0, -math.sin(r) * 0.50, -math.cos(r) * 0.50)
    floor_ = V3(0, m[1], BALL_R)
    if u < 0.46 or u > 0.72:
        c = m
    elif u < 0.52:
        c = mix(V3(0, -0.60, 0.78), V3(0, -0.52, BALL_R), (u - 0.46) / 0.06)
    else:
        q = (u - 0.52) / 0.20
        c = mix(V3(0, -0.52, BALL_R), m, float(smooth(q, 0, 1))) + V3(0, 0, 0.10 * math.sin(math.pi * q))
    if a > 95:
        ball_overhead(P, m, (178 - a) * -1)
    else:
        hold_ball(P, m, 0.0 if (u < 0.46 or u > 0.72) else 0.03)
        for s in "LR":
            P["hand"][s]["fingers"] = nrm(P["Rc"] @ V3(-SX[s] * 0.25, -math.sin(r), -math.cos(r)))
            P["hand"][s]["axis"] = nrm(P["Rc"] @ V3(0, -math.cos(r), math.sin(r)))
    return with_ball(P, c)


@move("catch-and-overhead-throw", 82, 6, cycle=22)
def _(u):
    a, lean = keyed(u, [(0, 118, 0), (0.24, 208, -12), (0.30, 208, -12), (0.44, 112, 12), (0.66, 116, 8), (0.80, 118, 0), (1.0, 118, 0)])
    P = body((0.0 - 0.05 * (lean > 0) * lean / 12, 0.895), lean * 0.5, lean, lean * 0.3, feet=dict(L=foot("L", 0.12, -0.22, 8), R=foot("R", 0.13, 0.18, 16, 20)))
    at = look(P)
    sh = (at["shoL"] + at["shoR"]) / 2
    r = math.radians(a)
    m = sh + V3(0, -math.sin(r) * 0.46, -math.cos(r) * 0.46)
    hit = V3(0, -1.60 + BALL_R, 1.62)
    go = sh + V3(0, -0.44, 0.17)
    if 0.42 < u < 0.74:
        q = (u - 0.42) / 0.32
        c = mix(go, hit, q * 2.2) if q < 1 / 2.2 else mix(hit, m, (q - 1 / 2.2) / (1 - 1 / 2.2)) + V3(0, 0, 0.06 * math.sin(math.pi * (q - 0.45) / 0.55))
    else:
        c = m
    ball_overhead(P, m, a - 180 if a > 180 else (a - 180) * 0.9)
    for s in "LR":
        P["hand"][s]["pole"] = (SX[s] * 0.7, -0.6, 0.5 if a > 170 else -0.3)
    return with_ball(P, c, wall(-1.60))
