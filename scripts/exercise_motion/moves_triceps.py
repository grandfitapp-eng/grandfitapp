"""Tríceps. Usa os blocos dos demais arquivos."""


# ------------------------------------------------------------------ blocos
def yz(a):
    """Direção no plano lateral: 0 = para cima, 90 = para trás (ou para o lado da cabeça, deitado), 180 = para baixo."""
    return V3(0, math.sin(math.radians(a)), math.cos(math.radians(a)))


def ext(P, t, up, a0, a1, axis=OVER, lean=0.10, xin=0.06, sides="LR", clav=0, **kw):
    """Cotovelo estende (t=0) e dobra (t=1) com o braço parado na direção `up` (graus)."""
    a = mix(a0, a1, t)
    for s in sides:
        fo = nrm(yz(a) - X(s, xin))
        ax = nrm(np.cross(V3(1, 0, 0), yz(a))) * -1 if axis == "in" else axis(s)
        P["hand"][s] = dict(up=nrm(yz(up) - X(s, lean)), fore=fo, axis=ax, clav=clav, **kw)
    return P


def both_on(P, t, up, a0, a1, x=0.035, lean=0.16, sink=0.03, clav=20, side=0.8, curl=(30, 40, 25)):
    """As duas mãos juntas no mesmo peso, com os braços parados na direção `up`."""
    at = look(P)
    a = mix(a0, a1, t)
    for s in "LR":
        u = nrm(yz(up) - X(s, lean))
        c = at["sho" + s] + V3(0, 0, 0.0014 * clav) + u * L_ARM
        p = V3(SX[s] * x, 0, 0) + c * V3(0, 1, 1) + yz(a) * (L_FORE + 0.09 - sink)
        n = nrm(np.cross(V3(1, 0, 0), yz(a)))
        P["hand"][s] = dict(pos=p, axis=nrm(-n - X(s, 0.3)), pole=u + X(s, side - 0.8), curl=curl, clav=clav)
    return P


def brace(P, s="R", o="L", k=0.80, back=0.045):
    """Mão livre segura o braço que trabalha, logo antes do cotovelo."""
    at = look(P)
    a, b = at["sho" + o], at["elbow" + o]
    u = nrm(b - a)
    n = nrm(X(o) - u * (X(o) @ u))
    p = mix(a, b, k) - n * back
    touch(P, s, p, n, nrm(np.cross(u, n) * (1 if s == "R" else -1) + u * 0.5), X(s) - V3(0, 0, 0.3), clav=14, curl=(34, 40, 24))
    return P


def gear_(P, *parts):
    """Junta partes de equipamento; cada uma recebe (g, at)."""
    base = P["gear"]
    P["gear"] = lambda g, at: (base(g, at), [p(g, at) for p in parts])
    return P


bar_ = lambda plate=0.14, length=1.5: lambda g, at: g.barbell(grips(at), plate=plate, length=length)
ez_ = lambda g, at: ez_bar(g, grips(at))
bells = lambda g, at: dumbbells(g, at)
bell_L = lambda g, at: g.dumbbell(at["gripL"], at["axisL"])
flat_ = lambda g, at: flat_bench(g)


def tall_bell(g, at):
    m = grips(at)
    g.dumbbell(m, nrm(m - (at["elbowL"] + at["elbowR"]) / 2))


def standing(chest=-2, head=6, split=False, x=0.14):
    feet = dict(L=foot("L", 0.11, -0.22, 8), R=foot("R", 0.11, 0.24, 12, 28)) if split else {s: foot(s, x, -0.02, 12) for s in "LR"}
    return body((0.01, 0.905 if split else 0.922), chest * 0.6, chest, head, feet=feet)


def straight(tgt, w=0.20):
    """Barra curta presa ao cabo."""
    def part(g, at):
        m = grips(at)
        d = nrm(V3(*tgt) - m)
        g.rod(m - V3(w, 0, 0), m + V3(w, 0, 0), 0.015)
        g.rod(m, m + d * 0.09, 0.01)
        g.cable(m + d * 0.09, V3(*tgt))
    return part


def behind_post(y, z, h=1.6):
    return lambda g, at: (g.pulley(V3(0, y, z)), g.tower(0, y + 0.10, h, -1))


# ------------------------------------------------------------------ francês (acima da cabeça)
@move("standing-overhead-barbell-triceps-extension", 122, 6)
def _(t):
    return gear_(ext(standing(), t, -4 - 4 * t, 2, 128, lean=0.06, clav=20), bar_(0.13, 1.4))


@move("incline-barbell-triceps-extension", 66, 12)
def _(t):
    P = body((0, 0.565), -38, -36, -30)
    P["foot"] = {s: foot(s, 0.24, -0.46, 18, pole=V3(SX[s] * 0.35, -0.7, 1)) for s in "LR"}
    ext(P, t, 26, 28, 148, lean=0.06, clav=14)
    return gear_(P, bar_(0.13, 1.4), lambda g, at: g.bench(-0.25, 0.08, 0.46, back=(54, 0.72)))


@move("seated-triceps-press", 126, 8)
def _(t):
    P = both_on(seated_bench(), t, -6 - 4 * t, 0, 126)
    return gear_(P, tall_bell, back_bench)


@move("dumbbell-one-arm-triceps-extension", 136, 8)
def _(t):
    P = seated_bench()
    ext(P, t, -6, 0, 118, axis=lambda s: V3(-SX[s], 0, 0), lean=-0.02, xin=0.10 + 0.25 * t, sides="L", clav=20)
    return gear_(brace(P), bell_L, back_bench)


@move("standing-one-arm-dumbbell-triceps-extension", 138, 6)
def _(t):
    P = standing()
    ext(P, t, -6, 0, 124, axis=lambda s: V3(-SX[s], 0, 0), lean=-0.02, xin=0.08 + 0.25 * t, sides="L", clav=20)
    on_hip(P, "R")
    return gear_(P, bell_L)


@move("standing-low-pulley-one-arm-triceps-extension", 118, 6)
def _(t):
    P = standing(2, 6, True)
    ext(P, t, -8, 0, 124, axis=lambda s: V3(-SX[s], 0, 0), lean=0.0, xin=0.04, sides="L", clav=20)
    tgt = V3(0.10, 0.85, 0.18)

    def part(g, at):
        handle(g, at, "L", tgt)
        g.pulley(tgt)
        g.tower(0.10, 0.95, 1.7, -1)
    return gear_(brace(P), part)


@move("cable-rope-overhead-triceps-extension", 112, 6)
def _(t):
    P = both_on(standing(2, 6, True), t, -6 - 4 * t, 0, 122, x=0.05, sink=0.0, curl=(62, 78, 50))
    tgt = (0, 0.95, 0.18)
    return gear_(P, lambda g, at: rope(g, at, tgt, 0.2), behind_post(0.95, 0.18))


@move("triceps-overhead-extension-with-rope", 76, 6)
def _(t):
    P = body((0.02, 0.885), 16, 24, 14, feet=dict(L=foot("L", 0.11, -0.34, 8), R=foot("R", 0.11, 0.26, 12, 32)))
    both_on(P, t, -30, -34, 88, x=0.05, sink=0.0, clav=16, curl=(62, 78, 50))
    tgt = (0, 1.05, 0.18)
    return gear_(P, lambda g, at: rope(g, at, tgt, 0.2), behind_post(1.05, 0.18))


@move("sled-overhead-triceps-extension", 70, 6)
def _(t):
    P = body((0.02, 0.885), 12, 16, 8, feet=dict(L=foot("L", 0.11, -0.32, 8), R=foot("R", 0.11, 0.26, 12, 32)))
    both_on(P, t, -20, -24, 98, x=0.06, sink=0.0, clav=16, curl=(62, 78, 50))
    y = 1.75

    def part(g, at):
        sled(g, y, -1)
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.055, h + a * 0.055, 0.016, "iron")
            for q in (-1, 1):
                g.rod(h + a * 0.05 * q, (SX[s] * 0.22, y - 0.47, 0.13), 0.007, "band")
    return gear_(P, part)


@move("speed-band-overhead-triceps", 122, 6)
def _(t):
    P = ext(standing(0, 6), t, -6 - 4 * t, 0, 122, lean=0.08, xin=0.05, clav=20)
    P["foot"] = {s: foot(s, 0.11, 0.0, 8) for s in "LR"}

    def part(g, at):
        for s in "LR":
            h = at["grip" + s]
            g.rod(h, (SX[s] * 0.13, 0.12, 0.014), 0.009, "band")
        g.rod(at["gripL"] + V3(0.05, 0, 0), at["gripR"] - V3(0.05, 0, 0), 0.010, "band")
        g.rod((-0.13, 0.12, 0.014), (0.13, 0.12, 0.014), 0.009, "band")
    return gear_(P, part)


@move("kettlebell-overhead-triceps-extension", 122, 6)
def _(t):
    P = both_on(standing(), t, -6 - 4 * t, 0, 118, x=0.045, sink=0.0, curl=(62, 78, 50))
    for s in "LR":
        P["hand"][s]["axis"] = -X(s)

    def part(g, at):
        m = grips(at)
        d = nrm(m - (at["elbowL"] + at["elbowR"]) / 2)
        g.kettlebell(m, (1, 0, 0), nrm(V3(0, 0.75, -1) - d * 0.0) if d[2] > 0 else nrm(V3(0, 0.35, -1)))
    return gear_(P, part)


@move("standing-towel-triceps-extension", 84, 6)
def _(t):
    P = both_on(standing(0, 6), t, -6 - 4 * t, 0, 118, x=0.035, sink=0.0, curl=(62, 78, 50))
    at = look(P)
    m = grips(at)
    e = mix(V3(0, 0.44, 1.18), V3(0, 0.46, 0.92), t)
    Q = place(body((0.0, 0.905 - 0.03 * t), 4, 4 + 6 * t, 18, feet={s: foot(s, 0.16, -0.02, 12) for s in "LR"}), rz(0), (0, 0.86, 0))
    d = nrm(m - e)
    for s, k in (("L", 0.05), ("R", -0.05)):
        Q["hand"][s] = dict(pos=e + d * k, axis=d, pole=(SX[s], 0.6, -0.5), clav=0)
    P["partner"] = Q

    def part(g, at):
        g.rod(m + d * 0.10, e - d * 0.14, 0.020, "rope")
    return gear_(P, part)


# ------------------------------------------------------------------ testa (deitado)
def skull(t, up=8, a0=10, a1=124, axis=OVER, lean=0.10, P=None, **kw):
    P = P or supine()
    return ext(P, t, up, a0, a1, axis, lean, **kw)


@move("lying-triceps-press", 62, 16)
def _(t):
    return gear_(skull(t, 6, 8, 124, lean=0.02, xin=0.02), flat_, bar_())


@move("lying-close-grip-barbell-triceps-press-to-chin", 62, 16)
def _(t):
    return gear_(skull(t, -8, -4, 128, lean=0.16, xin=0.10), flat_, bar_())


@move("lying-close-grip-barbell-triceps-extension-behind-the-head", 62, 12)
def _(t):
    P = supine()
    ext(P, t, 80, 84, 172, lean=0.16, xin=0.10, clav=14)
    return gear_(P, lambda g, at: g.bench(-0.12, 0.70), bar_(0.12))


@move("cable-lying-triceps-extension", 62, 14)
def _(t):
    tgt = (0, 1.45, 0.18)
    return gear_(skull(t, 8, 8, 122, lean=0.12, xin=0.08), flat_, straight(tgt), behind_post(1.45, 0.18))


@move("low-cable-triceps-extension", 66, 14)
def _(t):
    P = body((0, 0.42), -88, -90, -88)
    P["foot"] = {s: foot(s, 0.17, -0.47, 10, pole=V3(SX[s] * 0.2, -0.4, 1)) for s in "LR"}
    ext(P, t, 4, 4, 96, "in", lean=0.12, xin=0.14)
    tgt = (0, 1.40, 0.24)
    return gear_(P, lambda g, at: (g.bench(-0.12, 0.95, 0.32, 0.36), rope(g, at, tgt, 0.2)), behind_post(1.40, 0.24))


@move("chain-handle-extension", 60, 14)
def _(t):
    P = skull(t, 6, 6, 118, lean=0.0, xin=-0.10)

    def part(g, at):
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.06, h + a * 0.06, 0.016, "iron")
            for q in (-0.055, 0.055):
                chain(g, h + a * q - V3(0, 0, 0.03))
    return gear_(P, flat_, part)


@move("band-skull-crusher", 62, 14)
def _(t):
    P = skull(t, 6, 6, 118, lean=0.06, xin=0.02)

    def part(g, at):
        c = V3(0, 0.98, 0.07)
        for s in "LR":
            h = at["grip" + s]
            g.rod(h - V3(0.06, 0, 0), h + V3(0.06, 0, 0), 0.016, "iron")
            for q in (-0.05, 0.05):
                g.rod(h + V3(q, 0, 0), c + X(s, 0.10), 0.007, "band")
        g.rod(c - V3(0.12, 0, 0), c + V3(0.12, 0, 0), 0.009, "band")
    return gear_(P, flat_, part)


@move("lying-dumbbell-tricep-extension", 58, 16)
def _(t):
    return gear_(skull(t, 4, 6, 126, "in", lean=0.0, xin=0.0), flat_, bells)


@move("dumbbell-tricep-extension-pronated-grip", 58, 16)
def _(t):
    return gear_(skull(t, 4, 6, 126, lean=0.0, xin=0.0), flat_, bells)


@move("one-arm-pronated-dumbbell-triceps-extension", 50, 18)
def _(t):
    P = skull(t, 4, 4, 122, lean=0.0, xin=0.10 + 0.22 * t, sides="L")
    return gear_(brace(P), flat_, bell_L)


@move("one-arm-supinated-dumbbell-triceps-extension", 50, 18)
def _(t):
    P = skull(t, 4, 4, 118, UNDER, lean=0.0, xin=0.02, sides="L")
    return gear_(brace(P), flat_, bell_L)


@move("decline-ez-bar-triceps-extension", 62, 14)
def _(t):
    P = decline_body()
    return gear_(ext(P, t, 8, 10, 124, lean=0.10), lambda g, at: decline_bench(g, P, at), ez_)


@move("decline-dumbbell-triceps-extension", 58, 14)
def _(t):
    P = decline_body()
    return gear_(ext(P, t, 6, 8, 126, "in", lean=0.0, xin=0.0), lambda g, at: decline_bench(g, P, at), bells)


@move("cable-incline-triceps-extension", 72, 8)
def _(t):
    P = incline_body()
    ext(P, t, 34, 36, 138, lean=0.14, xin=0.08, clav=14)
    tgt = (0, 1.50, 1.60)
    return gear_(P, lambda g, at: incline_bench(g), straight(tgt), behind_post(1.50, 1.60, 2.0))


@move("tate-press", 20, 26)
def _(t):
    P = supine()
    b = math.radians(4 + 112 * t)
    for s in "LR":
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.42, -0.12, 0.9)), fore=nrm(V3(-SX[s] * math.sin(b), -0.05 - 0.10 * t, math.cos(b))),
                            axis=nrm(V3(-SX[s] * math.cos(b), 0, -math.sin(b))), clav=0)
    return gear_(P, flat_, bells)


@move("kneeling-cable-triceps-extension", 72, 12)
def _(t):
    k = 1 - t  # começa com os cotovelos dobrados
    P = body((0.36, 0.43), 58, 84, 78)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.11, 0.70, 0.090), R=rx(164), pole=V3(0, -1, -0.6))
    at = shift(P, "shoL", (None, None, 0.545))
    for s in "LR":
        a = mix(-88, 22, k)
        P["hand"][s] = dict(up=nrm(V3(-SX[s] * 0.10, -1, -0.06)), fore=nrm(yz(a) - X(s, 0.10)), axis=OVER(s), clav=16)
    y = at["shoL"][1] - 0.13
    tgt = (0, 1.45, 1.95)
    return gear_(P, lambda g, at: cross_bench(g, y, 0.455, 1.0), straight(tgt), behind_post(1.45, 1.95, 2.1))


@move("machine-triceps-extension", 66, 10)
def _(t):
    k = 1 - t
    hip = (0.24, 0.60)
    P = body(hip, 6, 10, 6)
    P["foot"] = {s: foot(s, 0.18, hip[0] - 0.44, 12) for s in "LR"}
    a = mix(-108, -8, k)
    for s in "LR":
        P["hand"][s] = dict(up=nrm(V3(-SX[s] * 0.10, -0.86, -0.46)), fore=nrm(yz(a) - X(s, 0.05)), axis=nrm(np.cross(V3(1, 0, 0), yz(a))) * -1, clav=2)

    def part(g, at):
        g.box((0, hip[0] - 0.06, hip[1] - 0.14), (0.38, 0.40, 0.07), bevel=0.025)
        g.beam((0, hip[0] - 0.05, hip[1] - 0.17), (0, hip[0] - 0.05, 0.03), 0.07)
        g.box((0, -0.18, 0.025), (0.10, 1.05, 0.05), mat="frame")
        g.box((0, hip[0], 0.02), (0.5, 0.4, 0.04), mat="frame")
        u = nrm((at["elbowL"] + at["elbowR"] - at["shoL"] - at["shoR"]) * V3(0, 1, 1))
        n = V3(0, u[2], -u[1])
        n = n if n[2] < 0 else -n
        m = ((at["elbowL"] + at["elbowR"]) * 0.62 + (at["shoL"] + at["shoR"]) * 0.38) / 2
        c = m + n * 0.085
        Rm = np.stack([V3(1, 0, 0), u, np.cross(V3(1, 0, 0), u)], 1)
        g.box(c, (0.52, 0.30, 0.06), Rm, bevel=0.025)
        g.beam(c + n * 0.03, (0, c[1] - 0.12, 0.05), 0.06)
        e = (at["elbowL"] + at["elbowR"]) / 2
        for s in "LR":
            sx = SX[s]
            h, ax = at["grip" + s], at["axis" + s]
            q = V3(sx * 0.33, h[1], h[2])
            g.rod(h - ax * 0.06, h + ax * 0.06, 0.017, "iron")
            g.rod(h + ax * 0.055, q + ax * 0.055, 0.014, "iron")
            p = V3(sx * 0.33, e[1], e[2])
            g.beam(p, q + ax * 0.055, 0.04)
            g.disc(p, (1, 0, 0), 0.05, 0.06, "frame", 0.006)
            g.beam(p, (sx * 0.33, c[1] - 0.12, c[2] - 0.10), 0.045)
        g.beam((-0.33, c[1] - 0.12, c[2] - 0.10), (0.33, c[1] - 0.12, c[2] - 0.10), 0.045)
        g.tower(0, -0.72, 1.5)
    return gear_(P, part)


# ------------------------------------------------------------------ polia alta
def pushdown(t, axis, pul=(0, -0.52, 1.98), sides="LR", yaw=0.0):
    P = body((0.02, None), 9, 11, 6, feet={s: foot(s, 0.13, -0.02, 10) for s in "LR"})
    for s in sides:
        fo = nrm(down_fwd(112 - 100 * t, SX[s], -0.10))
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.05, -0.10, -1)), fore=fo, axis=axis(s), clav=-2)

    def post_(g, at):
        g.pulley(V3(*pul))
        g.beam(V3(*pul) + V3(0, 0, 0.05), (pul[0], -0.80, 2.03), 0.05, fit=False)
        g.tower(pul[0], -0.70, 2.08)
    P["gear"] = post_
    return P


@move("reverse-grip-triceps-pushdown", 128, 8)
def _(t):
    return gear_(pushdown(t, UNDER), straight((0, -0.52, 1.98), 0.24))


@move("triceps-pushdown-v-bar-attachment", 124, 8)
def _(t):
    P = pushdown(t, OVER)
    for s in "LR":
        f = P["hand"][s]["fore"]
        P["hand"][s]["axis"] = nrm(-X(s) * 0.8 + nrm(np.cross(V3(1, 0, 0), f)) * -0.55)
        P["hand"][s]["fore"] = nrm(f - X(s, 0.12))

    def vee(g, at):
        tgt = V3(0, -0.52, 1.98)
        m = grips(at)
        d = nrm(tgt - m)
        k = m + d * 0.10
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.06, h + a * 0.05, 0.015)
            g.rod(h + a * 0.05, k, 0.015)
        g.cable(k, tgt)
    return gear_(P, vee)


@move("cable-one-arm-tricep-extension", 124, 8)
def _(t):
    P = pushdown(t, UNDER, (0.20, -0.52, 1.98), "L")
    P["foot"] = dict(L=foot("L", 0.12, 0.14, 10, 10), R=foot("R", 0.12, -0.20, 10))
    on_hip(P, "R")
    return gear_(P, lambda g, at: handle(g, at, "L", V3(0.20, -0.52, 1.98)))


# ------------------------------------------------------------------ coice
def kickback(P, t, sides="LR", up=86):
    """`up`: direção do braço em graus, junto ao tronco."""
    a = 186 - (186 - up - 2) * t
    for s in sides:
        fo = yz(a)
        P["hand"][s] = dict(up=nrm(yz(up) + X(s, 0.08)), fore=fo, axis=nrm(np.cross(V3(1, 0, 0), fo)), clav=0, prot=-10)
    return P


def bent_over():
    return body((0.24, 0.875), 68, 72, 44, feet={s: foot(s, 0.13, 0.0, 10) for s in "LR"})


def bent_seat():
    P = body((0.02, 0.555), 56, 68, 40)
    P["foot"] = {s: foot(s, 0.12, -0.36, 8, pole=V3(SX[s] * 0.15, -1, 0.4)) for s in "LR"}
    return gear_(P, lambda g, at: g.bench(-0.16, 0.95, 0.45))


@move("standing-bent-over-two-arm-dumbbell-triceps-extension", 104, 10)
def _(t):
    return gear_(kickback(bent_over(), t), bells)


@move("standing-bent-over-one-arm-dumbbell-triceps-extension", 104, 10)
def _(t):
    P = kickback(bent_over(), t, "L")
    one_hand_low(P, look(P))
    return gear_(P, bell_L)


@move("seated-bent-over-two-arm-dumbbell-triceps-extension", 104, 10)
def _(t):
    return gear_(kickback(bent_seat(), t), bells)


@move("seated-bent-over-one-arm-dumbbell-triceps-extension", 104, 10)
def _(t):
    P = kickback(bent_seat(), t, "L")
    one_hand_low(P, look(P))
    return gear_(P, bell_L)


# ------------------------------------------------------------------ mergulhos
def dip(t, lean=(4, 8), bar=1.22, x=0.27, legs=(-0.10, 0.10), axis=lambda s: FWD, drop=0.29):
    P = body((0, 1.2), lean[0] + (lean[1] - lean[0]) * t * 0.6, mix(*lean, t), 4)
    shift(P, "shoL", (None, -0.02 - 0.09 * t, bar + 0.585 - drop * t))
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.02, legs[0], -1)), fore=nrm(V3(0, legs[1], -1 if legs[1] < 0.9 else -0.3)), plantar=28)
        P["hand"][s] = dict(pos=(SX[s] * x, 0.0, bar), axis=axis(s), pole=(SX[s] * 0.3, 1, 0.1), clav=-4)
    return P


def dip_bars(x=0.27, bar=1.22):
    def part(g, at):
        for sx in (-x, x):
            g.rod((sx, -0.24, bar), (sx, 0.42, bar), 0.018)
            g.beam((sx, 0.42, 0.03), (sx, 0.42, bar + 0.02), 0.055)
            g.box((sx, 0.25, 0.025), (0.08, 0.85, 0.05), mat="frame")
        g.beam((-x, 0.42, 0.35), (x, 0.42, 0.35), 0.05)
    return part


@move("dips-triceps-version", 60, 6)
def _(t):
    return gear_(dip(t, legs=(-0.05, 1)), dip_bars())


@move("parallel-bar-dip", 40, 6)
def _(t):
    def part(g, at):
        for sx in (-0.27, 0.27):
            g.rod((sx, -0.75, 1.22), (sx, 0.75, 1.22), 0.019)
            for y in (-0.55, 0.55):
                g.beam((sx, y, 0.03), (sx, y, 1.21), 0.05)
        for y in (-0.55, 0.55):
            g.beam((-0.42, y, 0.025), (0.42, y, 0.025), 0.05)
    return gear_(dip(t), part)


@move("ring-dips", 40, 4)
def _(t):
    ring = 1.30
    P = dip(t, (3, 12), ring, 0.25 + 0.03 * t, axis=lambda s: nrm(V3(-SX[s] * 0.35, 0.9, 0)))
    return gear_(P, lambda g, at: rings(g, at, 2.5))


@move("weighted-bench-dip", 62, 14)
def _(t):
    P = MOVES["bench-dips"]["pose"](t)
    P["Rp"] = rx(-6)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.10, -0.92, 0.45 + 0.065), R=rx(-24), pole=V3(SX[s] * 0.1, 0, 1))

    def part(g, at):
        cross_bench(g, -0.86, 0.45, 1.0)
        m = mix(at["hip"], (at["kneeL"] + at["kneeR"]) / 2, 0.55)
        u = nrm(((at["kneeL"] + at["kneeR"]) / 2 - at["hip"]) * V3(0, 1, 1))
        n = V3(0, -u[2], u[1])
        n = n if n[2] > 0 else -n
        for k in (0, 1):
            g.disc(m + n * (0.135 + 0.036 * k), n, 0.17, 0.034)
    return gear_(P, part)


@move("dip-machine", 62, 10)
def _(t):
    k = 1 - t
    hip = (0.10, 0.62)
    P = body(hip, -4, 0, 4)
    P["foot"] = {s: foot(s, 0.17, hip[0] - 0.43, 12) for s in "LR"}
    at = look(P)
    for s in "LR":
        r = mix((0.12, -0.12, -0.545), (0.12, -0.16, -0.30), k)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=FWD, pole=(SX[s] * 0.25, 1, 0.1), clav=-4 + 6 * k)

    def part(g, at):
        seat_machine(g, hip, -2, 0.72)
        piv = V3(0, hip[0] + 0.46, 0.86)
        for s in "LR":
            sx = SX[s]
            h = at["grip" + s]
            b = V3(h[0], h[1] + 0.09, h[2])
            p = V3(sx * 0.36, piv[1], piv[2])
            g.rod(h + V3(0, -0.07, 0), b, 0.017, "iron")
            g.beam(b, p, 0.045)
            g.disc(p, (1, 0, 0), 0.05, 0.07, "frame", 0.006)
            g.beam(p, (sx * 0.36, piv[1], 0.03), 0.055)
        g.beam((-0.36, *piv[1:]), (0.36, *piv[1:]), 0.05)
        g.beam((-0.36, piv[1], 0.05), (0.36, piv[1], 0.05), 0.05)
        g.tower(0, piv[1] + 0.12, 1.5, -1)
        g.disc((0, hip[0] - 0.02, hip[1] + 0.17), (1, 0, 0), 0.05, 0.42, "pad", 0.012)
        for sx in (-0.23, 0.23):
            g.beam((sx, hip[0] - 0.02, hip[1] + 0.17), (sx, hip[0] + 0.02, hip[1] - 0.16), 0.035)
    return gear_(P, part)


# ------------------------------------------------------------------ flexões
@move("push-ups-close-triceps-position", 60, 14)
def _(t):
    return floor_push(t, 0.11, 0.17, out=0.35)[0]


@move("close-grip-push-up-off-of-a-dumbbell", 62, 12)
def _(t):
    z = 0.285
    k = Plank(z + 0.045, x=0.05, lean=0.8)
    P = k.at(t, 0.20)
    for s in "LR":
        palms(P, s, SX[s] * 0.052, k.hand[1], z + 0.045, out=0.35)
    return gear_(P, lambda g, at: g.dumbbell((0, k.hand[1] - 0.02, z / 2), UP))


@move("incline-push-up-close-grip", 40, 8)
def _(t):
    return bar_push(t, 0.10, 0.22)


@move("body-tricep-press", 70, 6)
def _(t):
    k = Plank(1.02, x=0.15, lean=1.35)
    P = k.at(t, 0.36)
    for s in "LR":
        P["hand"][s] = dict(pos=k.hand + X(s, 0.15), axis=OVER(s), pole=(SX[s] * 0.15, -0.4, -1), clav=2)
    return gear_(P, lambda g, at: (g.barbell(k.hand, plate=0.16), rack(g, k.hand[1] - 0.36, 0.60)))


@move("body-up", 66, 12)
def _(t):
    k = Plank()
    P = k.pose(k.height(mix(0.300, 0.452, t)))
    y = float(k.sho(k.height(0.300))[1]) - 0.262
    for s in "LR":
        palms(P, s, SX[s] * 0.17, y, 0.045, out=0.25)
        P["hand"][s]["pole"] = V3(SX[s] * 0.15, 1, -0.9)
    return P


# ------------------------------------------------------------------ supinos
CLOSE = ((-0.03, -0.16, 0.17), (-0.03, -0.01, 0.585))
TUCK = lambda s: V3(SX[s] * 0.35, -1, -0.5)


def press(P, t, low, high, *parts, axis=OVER, pole=TUCK):
    press_hands(P, look(P), low, high, t, axis, pole)
    return gear_(P, *parts)


both_chains = lambda g, at: [chain(g, grips(at) + V3(sx * 0.70, 0, -0.01)) for sx in (-1, 1)]
bench_rack = lambda g, at: rack(g, 0.62, 0.60, 1.75)


@move("bench-press-with-chains", 56, 14)
def _(t):
    return press(supine(), t, (0.12, -0.15, 0.17), (0.12, -0.01, 0.565), flat_, bar_(0.19, 1.75), both_chains)


@move("reverse-band-bench-press", 56, 12)
def _(t):
    P = press(supine(), t, (0.12, -0.15, 0.17), (0.12, -0.01, 0.565), flat_, bar_(0.19, 1.75))
    y = look(P)["shoL"][1]
    return gear_(P, lambda g, at: (rack(g, y, 0.56, 2.0), g.beam((-0.56, y, 2.0), (0.56, y, 2.0), 0.05, fit=False), [g.rod((sx * 0.50, grips(at)[1] + q, grips(at)[2]), (sx * 0.50, y + q, 1.98), 0.009, "band") for sx in (-1, 1) for q in (-0.022, 0.022)]))


@move("reverse-triceps-bench-press", 60, 18)
def _(t):
    return press(supine(), t, (0.02, -0.17, 0.17), (0.02, -0.02, 0.58), flat_, bar_(0.17, 1.7), axis=UNDER, pole=lambda s: V3(SX[s] * 0.15, -1, -0.5))


@move("board-press", 60, 16)
def _(t):
    P = press(supine(), t, (0.08, -0.13, 0.27), (0.08, -0.01, 0.575), flat_, bar_(0.19, 1.7))
    at = look(P)
    c = at["chest"] + P["Rc"] @ V3(0, -0.150, 0.035)
    return gear_(P, lambda g, at: [g.box(c + V3(0, 0, 0.022 + 0.040 * i), (0.13, 0.30, 0.036), mat="step", bevel=0.004) for i in range(2)])


@move("close-grip-ez-bar-press", 60, 18)
def _(t):
    return press(supine(), t, (-0.09, -0.17, 0.17), (-0.09, -0.01, 0.58), flat_, ez_)


@move("smith-machine-close-grip-bench-press", 40, 16)
def _(t):
    return press(supine(), t, (-0.02, -0.09, 0.17), (-0.02, -0.09, 0.565), flat_, bar_(0.17, 1.7), smith)


@move("bench-press-powerlifting", 66, 14)
def _(t):
    P = supine(arch=12)
    P["foot"] = {s: foot(s, 0.27, -0.24, 26, 22, pole=V3(SX[s] * 0.35, -1, 0.5)) for s in "LR"}
    return press(P, t, (0.18, -0.17, 0.17), (0.18, -0.02, 0.545), flat_, bar_(0.21, 1.85), bench_rack, pole=lambda s: V3(SX[s] * 0.7, -0.9, -0.7))


@move("pin-presses", 60, 12)
def _(t):
    P = press(supine(), t, (0.14, -0.10, 0.30), (0.14, -0.05, 0.56), flat_, bar_(0.19, 1.75))
    at = look(P)
    z = at["shoL"][2] + 0.30 - 0.035
    y = at["shoL"][1] - 0.08
    return gear_(P, lambda g, at: rack(g, y, 0.56, 1.75, z))


@move("jm-press", 64, 14, cycle=26)
def _(u):
    y, z = keyed(u, [(0, -0.01, 0.58), (0.10, -0.01, 0.58), (0.46, 0.09, 0.245), (0.62, -0.10, 0.235), (0.90, -0.01, 0.58), (1, -0.01, 0.58)])
    P = supine()
    return press(P, 0, (0, 0, 0), (-0.02, float(y), float(z)), flat_, bar_(0.16, 1.6), pole=lambda s: V3(SX[s] * 0.25, -0.6, 0.35))


@move("decline-close-grip-bench-to-skull-crusher", 62, 14, cycle=30)
def _(u):
    """Uma descida até o peito e uma até a testa."""
    P = decline_body()
    top = (-0.04, -0.01, 0.58)
    if u < 0.5:
        k = bump(u * 2)
        return press(P, k, (-0.04, -0.17, 0.15), top, lambda g, at: decline_bench(g, P, at), bar_())
    k = bump(u * 2 - 1)
    a = 0 + 122 * k
    r = yz(4 * min(1, k * 4)) * 0.252 + yz(a) * 0.335
    w = float(smooth(k, 0, 0.12))
    return press(P, 0, top, mix(top, (-0.04, r[1], r[2]), w), lambda g, at: decline_bench(g, P, at), bar_(), pole=lambda s: V3(SX[s] * 0.15, -0.25, 1) if k > 0.02 else TUCK(s))


def floor_bar(t, x=0.10):
    P = press(floor_supine(), t, (x, -0.15, 0.225), (x, -0.02, 0.565), bar_(0.19, 1.75))
    return P


floor_rack = lambda g, at: rack(g, 0.50, 0.58, 1.55)


@move("floor-press", 56, 16)
def _(t):
    return gear_(floor_bar(t), floor_rack)


@move("floor-press-with-chains", 44, 16)
def _(t):
    return gear_(floor_bar(t), both_chains)


@move("dumbbell-floor-press", 56, 18)
def _(t):
    return press(floor_supine(), t, (0.08, -0.17, 0.225), (-0.07, -0.02, 0.57), bells)


@move("one-arm-floor-press", 36, 20)
def _(t):
    P = floor_supine()
    at = look(P)
    press_hands(P, at, (0.10, -0.15, 0.225), (0.06, -0.02, 0.57), t, FACE_IN, TUCK)
    beside_hips(P)
    keep = P["hand"]["R"]
    press_hands(P, at, (0.10, -0.15, 0.225), (0.06, -0.02, 0.57), t, FACE_IN, TUCK)
    P["hand"]["R"] = keep
    return gear_(P, lambda g, at: g.barbell(at["gripL"], (0, 1, 0), 1.5, 0.12))


@move("close-grip-dumbbell-press", 66, 14)
def _(t):
    P = MOVES["straight-arm-dumbbell-pullover"]["pose"](0.0)
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    c = m + mix((0, -0.02, 0.555), (0, -0.14, 0.30), t)
    for s in "LR":
        P["hand"][s] = dict(pos=c + X(s, 0.045), axis=nrm(V3(-SX[s] * 0.45, 0.9, 0)), fingers=nrm(V3(-SX[s] * 0.6, -0.2, 0.55)), pole=TUCK(s), curl=(30, 40, 25), clav=0)
    y = float(at["chest"][1])
    P["gear"] = lambda g, at: (cross_bench(g, 0.23, 0.46), g.dumbbell(grips(at) - V3(0, 0, 0.075), UP))
    return P


# ------------------------------------------------------------------ arremesso
@move("supine-chest-throw", 66, 14, cycle=24)
def _(u):
    h, f = keyed(u, [(0, 0.165, 0), (0.12, 0.155, 0), (0.30, 0.46, 0), (0.36, 0.46, 0), (0.64, 0.44, 0), (0.72, 0.42, 0), (0.92, 0.17, 0), (1, 0.165, 0)])
    P = floor_supine()
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    c = m + V3(0, -0.10, float(h) + BALL_R)
    fly_ = 0.30 < u < 0.70
    for s in "LR":
        touch(P, s, c + V3(SX[s] * 0.085, 0, -BALL_R * 0.80 - (0.02 if fly_ else 0)), nrm(V3(-SX[s] * 0.55, 0, 0.85)), nrm(V3(-SX[s] * 0.25, 0.9, 0.2)), V3(SX[s] * 0.7, -0.9, -0.4), curl=(16, 18, 10))
    if fly_:
        q = (u - 0.30) / 0.40
        c = c + V3(0, 0, 0.62 * 4 * q * (1 - q))
    P["gear"] = lambda g, at: g.ball(c, BALL_R, "step")
    return on_mat(P)
