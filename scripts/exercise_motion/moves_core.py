"""Abdômen. Usa os blocos dos demais arquivos."""


# ------------------------------------------------------------------ blocos
def lying(pel=-90, chest=-90, head=-86, tw=0.0, side=0.0, y=0.0, z=0.110, legs="bent", arms=None):
    """De costas; `tw` gira o tronco para a esquerda da pessoa e `side` inclina para a esquerda."""
    P = body((y, z), pel, chest, head)
    P["Rc"] = rx(chest) @ rz(tw) @ ry(side)
    P["Rh"] = rx(head) @ rz(tw * 0.8) @ ry(side)
    for s in "LR":
        if legs == "bent":
            P["foot"][s] = foot(s, 0.14, y - 0.47, 8, pole=V3(SX[s] * 0.15, -0.3, 1))
        elif legs == "flat":
            flat_leg(P, s, y)
        elif legs == "wings":
            P["foot"][s] = dict(pos=(SX[s] * 0.045, y - 0.42, 0.075), pole=V3(SX[s], -0.05, 0.22), R=rz(SX[s] * 40) @ ry(SX[s] * 60))
        elif isinstance(legs, tuple):
            air_leg(P, s, legs[0], legs[1], plantar=legs[2] if len(legs) > 2 else 10)
    if arms:
        arms(P)
    return P


def at_ears(P, sides="LR"):
    """Pontas dos dedos ao lado da cabeça, cotovelos abertos."""
    at = look(P)
    H, C = P["Rh"], P["Rc"]
    for s in sides:
        touch(P, s, at["head"] + H @ V3(SX[s] * 0.088, 0.055, 0.045), H @ IN(s), H @ V3(-SX[s] * 0.1, 0.55, 0.8), C @ V3(SX[s], -0.10, 0.12), clav=10, curl=(16, 18, 10))
    return P


def beside_hips(P, y=0.02, x=0.33):
    for s in "LR":
        touch(P, s, (SX[s] * x, y, 0.042), DOWN, FWD, (SX[s], 0, 0.3))
    return P


def line_arms(P, d, gap=0.10, r=0.50, sides="LR", clav=8):
    """Braços estendidos na direção `d`."""
    at = look(P)
    d = nrm(d)
    n = nrm(np.cross(V3(1, 0, 0), d))
    for s in sides:
        touch(P, s, at["sho" + s] * V3(0, 1, 1) + X(s, gap) + d * r, IN(s), d, X(s) + n * 0.3, clav=clav)
    return P


def pin_chest(P, ref):
    """Mantém o alto das costas no lugar enquanto a pelve se enrola."""
    c = look(ref)["chest"]
    shift(P, "chest", (None, c[1], c[2]))
    return P


def anchored(P, y=-0.47, z=0.17):
    """Pés presos sob um rolo."""
    base = P["gear"]

    def gear(g, at):
        base(g, at)
        g.disc((0, y - 0.075, z), (1, 0, 0), 0.05, 0.52, "pad", 0.012)
        for sx in (-0.30, 0.30):
            g.beam((sx, y - 0.075, 0.02), (sx, y - 0.075, z + 0.03), 0.04)
            g.rod((sx, y - 0.075, z), (sx * 0.8, y - 0.075, z), 0.014)
        g.beam((-0.30, y - 0.13, 0.02), (0.30, y - 0.13, 0.02), 0.04)
    P["gear"] = gear
    return P


def on_mat(P, y0=-1.0, y1=0.85):
    return with_mat(P, y0, y1)


def sit_up(t, arms, pel=(-88, -6), chest=(-90, 12), head=(-84, 16), **kw):
    """Flexiona a coluna primeiro e depois o quadril."""
    k = float(smooth(t, 0.12, 1.0))
    c = float(smooth(t, 0.0, 0.88))
    return lying(mix(*pel, k), mix(*chest, c), mix(*head, c), arms=arms, **kw)


def plate_on(P, c, n):
    """Anilha segurada pelas bordas com as duas mãos; `n` é a direção da face."""
    x = V3(1, 0, 0)
    for s in "LR":
        P["hand"][s] = dict(pos=c + X(s, 0.118), axis=np.cross(n, x) * 1.0, fingers=nrm(n * 0.9 - X(s) * 0.5), pole=(SX[s], -0.1, -0.6), curl=(34, 44, 26), clav=0)
    base = P["gear"]
    P["gear"] = lambda g, at: (base(g, at), plate_at(g, c, n, 0.115))
    return P


def cable_hands(P, c, axis, pole=(0.6, 0.2, -1), gap=0.045):
    """Duas mãos na mesma alça."""
    a = nrm(axis)
    for s in "LR":
        P["hand"][s] = dict(pos=np.asarray(c, float) + a * gap * SX[s], axis=-a * SX[s], pole=(SX[s] * pole[0], pole[1], pole[2]), clav=float(np.clip((c[2] - 1.35) * 40, 0, 20)))
    return P


def handle_to(P, tgt, post_gear):
    def gear(g, at):
        post_gear(g)
        m = grips(at)
        d = nrm(at["gripL"] - at["gripR"])
        g.rod(m - d * 0.10, m + d * 0.10, 0.015, "iron")
        k = m + nrm(np.asarray(tgt, float) - m) * 0.10
        for q in (-1, 1):
            g.rod(m + d * 0.09 * q, k, 0.006, "iron")
        g.cable(k, tgt, fit=False)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ supra e variações no chão
@move("crunch-hands-overhead", 72, 12)
def _(t):
    P = lying(-90, -90 + 34 * t, -84 + 34 * t)
    u = P["Rh"] @ V3(0, -0.12, 1)
    return on_mat(line_arms(P, u, 0.035, 0.50, clav=20))


@move("weighted-crunches", 72, 12)
def _(t):
    P = lying(-90, -90 + 34 * t, -82 + 36 * t)
    c = look(P)["chest"] + P["Rc"] @ V3(0, -0.215, -0.02)
    return on_mat(plate_on(P, c, P["Rc"] @ FWD))


@move("tuck-crunch", 72, 12)
def _(t):
    P = lying(-90 - 4 * t, -90 + 40 * t, -82 + 40 * t, legs=(92, 70), arms=crossed_arms)
    for s in "LR":  # tornozelos cruzados
        P["foot"][s]["fore"] = nrm(air(22) + V3(-SX[s] * 0.26, 0, 0.03 * SX[s]))
    return on_mat(P)


@move("frog-sit-ups", 62, 14)
def _(t):
    return on_mat(lying(-90, -90 + 38 * t, -82 + 40 * t, legs="wings", arms=crossed_arms))


@move("toe-touchers", 74, 12)
def _(t):
    P = lying(-90, -90 + 44 * t, -80 + 40 * t, legs=(86, 6))
    return on_mat(line_arms(P, mix((0, -0.35, 1), (0, -0.80, 0.95), t), 0.09, 0.50))


@move("crunch-legs-on-exercise-ball", 74, 12)
def _(t):
    P = lying(-90, -90 + 32 * t, -84 + 34 * t, arms=at_ears)
    r = 0.235
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.10, -0.50, 2 * r + 0.072), R=rz(-SX[s] * 14) @ rx(-2), pole=V3(SX[s] * 0.1, -0.2, 1))
    P["gear"] = lambda g, at: swiss(g, (0, -0.56, r), r)
    return P


@move("alternate-heel-touchers", 20, 30, cycle=20)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = lying(-90, -66, -58, side=22 * w)
    for s in "LR":
        P["foot"][s] = foot(s, 0.24, -0.44, 8, pole=V3(SX[s] * 0.1, -0.3, 1))
    at = look(P)
    for s in "LR":
        k = max(0.0, SX[s] * w)
        touch(P, s, mix((SX[s] * 0.33, -0.10, 0.13), (SX[s] * 0.35, -0.36, 0.09), k), IN(s), FWD, (SX[s], 0, 0.4))
    in_reach(P)
    return on_mat(P)


def twist_crunch(P, s, k, elbow=0.0):
    """Mão na cabeça com o cotovelo apontando para o joelho oposto."""
    return at_ears(P, s)


@move("cross-body-crunch", 58, 16, cycle=24)
def _(u):
    s = "R" if u < 0.5 else "L"  # ombro que sobe
    k = math.sin(math.pi * ((u * 2) % 1.0)) ** 2
    o = "L" if s == "R" else "R"
    P = lying(-90, -90 + 44 * k, -82 + 40 * k, tw=-SX[s] * 34 * k, arms=at_ears)
    if k > 0.01:
        a, f = foot(o, 0.14, -0.47, 8), None
        q = lying(legs=(mix(58, 112, k), mix(108, 118, k)))
        g_ = solve(q) and q["at"]["ankle" + o]
        P["foot"][o] = dict(pos=mix(a["pos"], g_, float(smooth(k, 0, 0.9))), pole=V3(0, -0.3, 1), plantar=8)
    return on_mat(P)


@move("elbow-to-knee", 58, 16)
def _(t):
    P = lying(-90, -90 + 46 * t, -82 + 42 * t, tw=-36 * t, arms=at_ears)
    k = look(P)["kneeL"]
    P["foot"]["R"] = dict(pos=k + V3(0.03, 0.05, 0.095), pole=(-1, -0.35, 0.45), plantar=0)
    return on_mat(P)


@move("oblique-crunches", 58, 14)
def _(t):
    P = lying(-90, -90 + 44 * t, -82 + 42 * t, tw=34 * t, legs=(82, 84))
    at_ears(P, "R")
    sh = look(lying())["shoL"]
    touch(P, "L", (sh[0] + 0.42, sh[1] - 0.18, 0.042), DOWN, X("L") + FWD * 0.4, (0, 1, 0.3))
    in_reach(P, sides="L")
    # apoio sob as panturrilhas
    P["gear"] = lambda g, at: cross_bench(g, at["ankleL"][1] + 0.12, at["ankleL"][2] - 0.055, 0.9)
    return P


@move("air-bike", 60, 14, cycle=24)
def _(u):
    w = math.cos(2 * math.pi * u)
    P = lying(-92, -52, -46, tw=30 * w)
    for s in "LR":
        k = (1 - SX[s] * w) / 2  # 1 = joelho recolhido
        k = k * k * (3 - 2 * k)
        air_leg(P, s, mix(24, 108, k), mix(8, 112, k), plantar=20)
    return on_mat(at_ears(P))


# ------------------------------------------------------------------ abdominal completo
@move("sit-up", 74, 10)
def _(t):
    return on_mat(anchored(sit_up(t, lambda P: nape(P, 0.8))))


@move("3-4-sit-up", 74, 10)
def _(t):
    return on_mat(anchored(sit_up(0.42 + 0.58 * t, at_ears, pel=(-88, 2), chest=(-90, 6))))


@move("janda-sit-up", 74, 10, frames=14)
def _(t):
    return on_mat(sit_up(t, crossed_arms, pel=(-90, -10)))


@move("otis-up", 74, 10)
def _(t):
    P = sit_up(t, None, chest=(-88, 2), head=(-82, -2))
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    c = mix(at["chest"] + P["Rc"] @ V3(0, -0.22, -0.02), m + V3(0, -0.06, 0.52), float(smooth(t, 0.15, 1)))
    n = nrm(mix(P["Rc"] @ FWD, V3(0, -0.4, 1), float(smooth(t, 0.2, 1))))
    return on_mat(anchored(plate_on(P, c, n)))


def ball_throw(u, single):
    """Deitado, puxa a bola de trás da cabeça, sobe o tronco e lança à frente."""
    pel, ch, he, a, fly_ = keyed(u, [(0, -88, -88, -80, 172, 0), (0.12, -88, -90, -82, 178, 0), (0.30, -46, -30, -24, 112, 0), (0.40, -14, 4, 4, 62, 0), (0.56, -10, 6, 4, 50, 1), (0.66, -10, 4, 2, 62, 1), (0.74, -16, 0, 0, 66, 0), (0.90, -88, -86, -78, 160, 0), (1, -88, -88, -80, 172, 0)])
    P = lying(pel, ch, he)
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    d = air(a)
    air_ = 0.40 < u < 0.72
    c = m + d * 0.50
    if single:
        c = c + X("R", 0.12)
        touch(P, "R", at["shoR"] * V3(0, 1, 1) + X("R", 0.12) + d * 0.50 - V3(0, 0, 0.0) + np.cross(d, V3(1, 0, 0)) * -0.0, np.cross(V3(1, 0, 0), d) * -1 if a < 90 else np.cross(V3(1, 0, 0), d) * -1, d, X("R") + V3(0, 0, -0.2), clav=8, curl=(26, 30, 18))
        n = np.cross(P["hand"]["R"]["fingers"], P["hand"]["R"]["axis"]) * -SX["R"] * -1
        c = P["hand"]["R"]["pos"] + nrm(np.cross(d, V3(1, 0, 0))) * 0.0
        c = P["hand"]["R"]["pos"] + nrm(np.cross(V3(1, 0, 0), d)) * -0.115
        sh = at["shoL"]
        touch(P, "L", in_floor(P, "L"), DOWN, FWD, (1, 0.3, 0.3))
    else:
        for s in "LR":
            touch(P, s, c + X(s, BALL_R + 0.004 + (0.03 if air_ else 0)), IN(s), d, X(s) + V3(0, 0.2, -0.2), clav=8, curl=(14, 16, 10))
    if air_:
        q = (u - 0.40) / 0.32
        far_ = min(q, 1 - q) * 2
        c = c + V3(0, -0.85 * far_, 0.16 * math.sin(math.pi * far_) + 0.05 * far_)
    P["gear"] = lambda g, at: g.ball(c, BALL_R, "step")
    return on_mat(P, -0.85, 0.95)


def in_floor(P, s):
    """Ponto do chão ao lado do quadril ao alcance da mão."""
    sh = look(P)["sho" + s]
    y = float(np.clip(sh[1] - 0.42, 0.02, 0.2))
    p = V3(SX[s] * 0.34, y, 0.045)
    d = p - sh
    return sh + nrm(d) * min(0.50, float(np.linalg.norm(d)))


@move("supine-two-arm-overhead-throw", 74, 10, cycle=28)
def _(u):
    return ball_throw(u, False)


@move("supine-one-arm-overhead-throw", 106, 10, cycle=28)
def _(u):
    return ball_throw(u, True)


# ------------------------------------------------------------------ pernas ao tronco, no chão
@move("jackknife-sit-up", 76, 10)
def _(t):
    P = lying(-90 + 22 * t, -90 + 58 * t, -84 + 58 * t, legs=(2 + 42 * t, 0, 20))
    return on_mat(line_arms(P, air(176 - 138 * float(smooth(t, 0, 1))), 0.10, 0.50, clav=16 * (1 - t)))


@move("cocoons", 76, 10)
def _(t):
    P = lying(-90 - 10 * t, -90 + 48 * t, -82 + 48 * t, legs=(3 + 112 * t, 2 + 118 * t, 20), z=0.110 + 0.015 * t)
    return on_mat(line_arms(P, air(176 - 160 * float(smooth(t, 0, 1))), 0.24, 0.50, clav=16 * (1 - t)))


@move("leg-pull-in", 76, 10)
def _(t):
    return on_mat(beside_hips(lying(-90 - 6 * t, legs=(4 + 104 * t, 2 + 108 * t, 14))))


def roll_up(k, a, phi, tilt=36, z=0.110, legs=None, plantar=14):
    """Enrola a pelve tirando o quadril do chão; os ombros ficam."""
    P = lying(-90 - tilt * k, -90 - 6 * k, -86, legs=(a, phi, plantar), z=z)
    return pin_chest(P, lying(z=z))


@move("reverse-crunch", 76, 10)
def _(t):
    return on_mat(beside_hips(roll_up(t, 92 + 44 * t, 92 + 20 * t), 0.06))


@move("bent-knee-hip-raise", 76, 10)
def _(t):
    return on_mat(beside_hips(roll_up(float(smooth(t, 0.45, 1)), 52 + 82 * t, 98), 0.06))


@move("bottoms-up", 76, 9, frames=14)
def _(t):
    a, phi, k = keyed(t, [(0, 3, 0, 0), (0.45, 112, 112, 0.15), (1.0, 100, 4, 1)])
    return on_mat(beside_hips(roll_up(k, a, phi, 26), 0.06))


@move("cable-reverse-crunch", 76, 10)
def _(t):
    P = roll_up(t, 90 + 46 * t, 90 + 16 * t)
    nape(P, 0.9)

    def gear(g, at):
        tgt = V3(0, -1.30, 0.20)
        g.pulley(tgt)
        g.tower(0, -1.40, 1.35)
        for s in "LR":
            q = at["ankle" + s] + nrm(at["knee" + s] - at["ankle" + s]) * 0.05
            g.disc(q, nrm(at["knee" + s] - at["ankle" + s]), 0.056, 0.05, "pad", 0.008)
            g.cable(q, tgt)
    P["gear"] = gear
    return on_mat(P, -0.75, 0.85)


@move("scissor-kick", 76, 10, cycle=16)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = lying(-90, legs="flat")
    for s in "LR":
        air_leg(P, s, 26 + 18 * w * SX[s], 6, plantar=30)
    return on_mat(wide_arms(P))


# ------------------------------------------------------------------ pernas no banco
def edge_bench(g, at=None):
    g.bench(-0.02, 1.08, 0.44)


def hold_bench(P, y=0.12):
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.165, y, 0.415), axis=FWD, fingers=nrm(V3(-SX[s] * 0.9, 0, -0.5)), pole=(SX[s], 0.4, 0.2), curl=HOLD, clav=0)
    return P


@move("flat-bench-leg-pull-in", 72, 10)
def _(t):
    P = hold_bench(lying(-90 - 6 * t, legs=(-2 + 110 * t, 2 + 108 * t, 14), z=0.545, y=0.03))
    P["gear"] = edge_bench
    return P


@move("flat-bench-lying-leg-raise", 72, 10)
def _(t):
    P = hold_bench(lying(-90, legs=(-4 + 92 * t, 8, 16), z=0.545, y=0.03))
    P["gear"] = edge_bench
    return P


def seated_tuck(t, gear):
    P = body((0.03, 0.548), -42 + 22 * t, -44 + 40 * t, -30 + 36 * t)
    for s in "LR":
        air_leg(P, s, -8 + 72 * t, 6 + 104 * t, plantar=18)
        P["hand"][s] = dict(pos=(SX[s] * 0.17, 0.20, 0.44), axis=FWD, fingers=nrm(V3(-SX[s] * 0.5, 0, -0.8)), pole=(SX[s] * 0.6, 1, 0.2), curl=HOLD, clav=0)
    P["gear"] = gear
    return in_reach(P, 0.575)


@move("seated-flat-bench-leg-pull-in", 72, 10)
def _(t):
    return seated_tuck(t, edge_bench)


@move("seated-leg-tucks", 72, 10)
def _(t):
    return seated_tuck(t, lambda g, at: cross_bench(g, 0.09, 0.44, 1.05))


@move("smith-machine-hip-raise", 60, 12)
def _(t):
    P = roll_up(t, 91 + 4 * t, 4, 16, z=0.545, plantar=0)
    up_ = look(P)
    for s in "LR":
        a = up_["ankle" + s]
        P["foot"][s] = dict(pos=a, R=rz(0) @ rx(-178), pole=V3(SX[s] * 0.1, 1, 0.1))
        P["hand"][s] = dict(pos=(SX[s] * 0.165, 0.10, 0.415), axis=FWD, fingers=nrm(V3(-SX[s] * 0.9, 0, -0.5)), pole=(SX[s], 0.4, 0.2), curl=HOLD, clav=0)

    def gear(g, at):
        b = V3(0, at["ankleL"][1] - 0.07, at["ankleL"][2] + 0.105)
        g.barbell(b, plate=0.16)
        smith(g, dict(at, gripL=b, gripR=b))
        g.bench(-0.12, 1.02)
    P["gear"] = gear
    return P


@move("decline-reverse-crunch", 72, 10)
def _(t):
    # cabeça na parte alta do banco
    phi = 24
    P = lying(-90 + phi - 34 * t, -90 + phi - 5 * t, -84 + phi, legs=(4 + 118 * t, 10 + 92 * t, 14), y=-0.05, z=0.60)
    ref = lying(-90 + phi, -90 + phi, -84 + phi, y=-0.05, z=0.60)
    pin_chest(P, ref)
    u = rx(-90 + phi) @ UP
    n = rx(-90 + phi) @ BACK
    c0 = look(ref)["hip"] + n * 0.135
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["head"] + u * 0.13 + n * 0.07 + X(s, 0.15), axis=nrm(V3(SX[s] * 0.1, 0, 0) + u), fingers=nrm(n * 0.6 - X(s)), pole=X(s) - n, curl=HOLD, clav=18)

    def gear(g, at):
        a, b = c0 - u * 0.20, c0 + u * 0.92
        R = np.stack([V3(1, 0, 0), n, np.cross(V3(1, 0, 0), n)], 1)
        g.box((a + b) / 2, (0.30, 0.07, 1.12), rx(-90 + phi), bevel=0.025)
        for k in (0.10, 0.80):
            q = c0 + u * k + n * 0.03
            g.beam(q, (0, q[1], 0.03), 0.055)
            g.box((0, q[1], 0.02), (0.46, 0.07, 0.04), mat="frame")
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ banco declinado
DECL = -106


def declined(pel, chest, head, tw=0.0, arms=None, extra=None):
    P = decline_body()
    base = look(P)["hip"].copy()
    P["Rp"], P["Rc"], P["Rh"] = rx(pel), rx(chest) @ rz(tw), rx(head) @ rz(tw * 0.8)
    P["p"] = base - P["Rp"] @ (V3(0, HIP[1], HIP[2]) - ROOT)
    if arms:
        arms(P)
    ref = decline_body()
    at0 = look(ref)
    P["gear"] = lambda g, at: (decline_bench(g, ref, at0), extra and extra(g, at))
    return P


@move("decline-crunch", 70, 10)
def _(t):
    return declined(DECL + 2 * t, -107 + 38 * t, -98 + 38 * t, arms=at_ears)


@move("decline-oblique-crunch", 58, 12)
def _(t):
    P = declined(-94 + 34 * t, -78 + 56 * t, -70 + 52 * t, tw=34 * t, arms=lambda P: at_ears(P, "R"))
    k = look(P)["kneeL"]
    touch(P, "L", mix(k, look(P)["hip"] + X("L", 0.11), 0.35) + V3(0.02, 0.0, 0.085), DOWN, FWD, (1, 0.3, 0.3), curl=(18, 22, 12))
    return in_reach(P, sides="L")


@move("weighted-sit-ups-with-bands", 70, 10)
def _(t):
    k = float(smooth(t, 0, 1))
    P = declined(DECL + 90 * k, -107 + 100 * k, -98 + 96 * k)
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + P["Rc"] @ V3(-SX[s] * 0.06, -0.155, 0.0), axis=P["Rc"] @ IN(s) * -1, fingers=P["Rc"] @ V3(0, 0.1, 1), pole=P["Rc"] @ V3(SX[s] * 0.5, -0.2, -1), clav=0)
    base = P["gear"]

    def gear(g, at):
        base(g, at)
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.06, h + a * 0.06, 0.016, "iron")
            for q in (-1, 1):
                g.rod(h + a * 0.055 * q, (SX[s] * 0.22, 1.00, 0.06), 0.007, "band")
        g.beam((-0.28, 1.0, 0.04), (0.28, 1.0, 0.04), 0.05)
    P["gear"] = gear
    return P


@move("press-sit-up", 66, 10)
def _(t):
    k = float(smooth(t, 0, 1))
    P = declined(DECL + 92 * k, -107 + 103 * k, -100 + 96 * k)
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    c = mix(m + P["Rc"] @ V3(0, -0.20, -0.05), m + V3(0, -0.02, 0.565), float(smooth(t, 0.25, 1)))
    for s in "LR":
        P["hand"][s] = dict(pos=c + X(s, 0.27), axis=OVER(s), pole=P["Rc"] @ V3(SX[s], -0.1, -0.9), clav=16 * t)
    base = P["gear"]
    P["gear"] = lambda g, at: (base(g, at), g.barbell(c, plate=0.14, length=1.5))
    return P


# ------------------------------------------------------------------ polia ajoelhado, em pé e sentado
def kneel_crunch(t, tw=0.0, ears=False):
    P = tall_kneel(-10 - 8 * t, 0, 0, 0.36)
    P["Rp"] = rx(-2 + 26 * t)
    h = look(P)["hip"]
    P = body((0.36 + L_THIGH * math.sin(math.radians(10 + 12 * t)), 0.074 + L_THIGH * math.cos(math.radians(10 + 12 * t))), 2 + 26 * t, 6 + 74 * t, 10 + 74 * t)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.11, 0.775, 0.090), R=rx(164), pole=V3(0, -1, -0.45))
    P["Rc"] = P["Rc"] @ rz(tw)
    P["Rh"] = P["Rh"] @ rz(tw * 0.8)
    at = look(P)
    H = P["Rh"]
    for s in "LR":
        spot = V3(SX[s] * 0.105, -0.01, 0.10) if ears else V3(SX[s] * 0.075, -0.13, 0.24)
        P["hand"][s] = dict(pos=at["head"] + H @ spot, axis=H @ nrm(V3(SX[s] * 0.15, 0.15, 1)), pole=P["Rc"] @ V3(SX[s] * 0.6, -1, -0.2), clav=14)

    def gear(g, at):
        pul = front_pulley(g, 1.95, -0.62, 2.1)
        rope_up(g, at, pul) if False else None
        m = grips(at)
        knot = m + nrm(pul - m) * 0.20
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.09, knot, 0.012, "rope")
            g.disc(h - a * 0.09, a, 0.02, 0.03, "iron", 0.004)
        g.cable(knot, pul)
    P["gear"] = gear
    return on_mat(P, 0.0, 1.0)


@move("rope-crunch", 72, 9)
def _(t):
    return kneel_crunch(t)


@move("kneeling-cable-crunch-with-alternating-oblique-twists", 58, 10, cycle=26)
def _(u):
    v = (u * 2) % 1.0
    k = math.sin(math.pi * v) ** 2
    return kneel_crunch(k, (1 if u < 0.5 else -1) * 34 * k, True)


def rope_behind(P, y, top=2.05):
    """Corda sobre os ombros, com a polia atrás."""
    at = look(P)
    C = P["Rc"]
    for s in "LR":
        P["hand"][s] = dict(pos=at["chest"] + C @ V3(SX[s] * 0.105, -0.165, 0.150), axis=C @ nrm(V3(SX[s] * 0.1, 0.35, 1)), pole=C @ V3(SX[s] * 0.6, -0.6, -1), clav=6)
    base = P["gear"]

    def gear(g, at):
        base(g, at)
        pul = V3(0, y, top)
        neck = at["chest"] + C @ V3(0, 0.12, 0.25)
        knot = neck + nrm(pul - neck) * 0.12
        for s in "LR":
            h = at["grip" + s]
            over = at["chest"] + C @ V3(SX[s] * 0.105, 0.0, 0.215)
            g.rod(h - at["axis" + s] * 0.07, h + at["axis" + s] * 0.04, 0.012, "rope")
            g.rod(h + at["axis" + s] * 0.04, over, 0.012, "rope")
            g.rod(over, knot, 0.012, "rope")
            g.disc(h - at["axis" + s] * 0.07, at["axis" + s], 0.02, 0.03, "iron", 0.004)
        g.cable(knot, pul)
        g.pulley(pul)
        g.tower(0, y + 0.10, 2.2, -1)
    P["gear"] = gear
    return P


@move("standing-rope-crunch", 66)
def _(t):
    P = body((0.02 + 0.05 * t, 0.905), 4 + 14 * t, 2 + 60 * t, 6 + 58 * t, feet={s: foot(s, 0.15, -0.02, 10) for s in "LR"})
    return rope_behind(P, 0.62)


@move("cable-seated-crunch", 66)
def _(t):
    P = body((0.0, 0.555), 0 + 8 * t, -4 + 60 * t, 2 + 58 * t)
    P["foot"] = {s: foot(s, 0.17, -0.42, 12) for s in "LR"}
    P["gear"] = lambda g, at: g.bench(-0.22, 0.20, 0.45)
    return rope_behind(P, 0.70)


@move("ab-crunch-machine", 68, 10)
def _(t):
    hip = (0.12, 0.66)
    P = body(hip, -12 + 6 * t, -10 + 48 * t, -4 + 44 * t)
    at = look(P)
    C = P["Rc"]
    for s in "LR":
        P["foot"][s] = dict(up=nrm(down_fwd(86 + 24 * t, SX[s], 0.03)), fore=nrm(down_fwd(-4 + 20 * t)), plantar=0)
        P["hand"][s] = dict(pos=at["sho" + s] + C @ V3(SX[s] * 0.02, -0.17, 0.27), axis=C @ nrm(V3(-SX[s] * 0.1, 0.1, 1)), pole=C @ V3(SX[s] * 0.5, -1, -0.5), clav=12)

    def gear(g, at):
        g.box((0, hip[0] - 0.10, hip[1] - 0.14), (0.38, 0.46, 0.07), bevel=0.025)
        g.beam((0, hip[0], hip[1] - 0.17), (0, hip[0], 0.03), 0.07)
        g.box((0, hip[0] - 0.05, 0.02), (0.5, 0.8, 0.04), mat="frame", bevel=0.01)
        c = at["chest"] + C @ V3(0, 0.155, -0.02)
        g.box(c, (0.32, 0.07, 0.40), C, bevel=0.025)
        piv = V3(0, hip[0] + 0.14, hip[1] + 0.12)
        g.beam((0, hip[0] + 0.20, 0.03), piv + V3(0, 0.06, 0), 0.07)
        g.beam(piv + V3(0, 0.06, 0), c + C @ V3(0, 0.05, 0), 0.05)
        for s in "LR":
            e = at["elbow" + s]
            h, a = at["grip" + s], at["axis" + s]
            q = h + a * 0.09
            r0 = c + C @ V3(SX[s] * 0.27, 0.05, 0.36)
            g.rod(h - a * 0.08, q, 0.015, "iron")
            g.rod(q, r0, 0.015)
            g.rod(r0, c + C @ V3(SX[s] * 0.27, 0.05, 0.0), 0.015)
            g.rod(c + C @ V3(SX[s] * 0.27, 0.05, 0.0), c + C @ V3(0, 0.05, 0.0), 0.015)
        an = (at["ankleL"] + at["ankleR"]) / 2
        f = nrm(at["ankleL"] - at["kneeL"])
        n = V3(0, f[2], -f[1])
        r = an - n * 0.085 - f * 0.05
        g.disc(r, (1, 0, 0), 0.05, 0.44, "pad", 0.012)
        for sx in (-0.26, 0.26):
            kn = V3(sx, (at["kneeL"][1] + at["kneeR"][1]) / 2, hip[1])
            g.beam(r * V3(0, 1, 1) + V3(sx, 0, 0), V3(sx, hip[0] - 0.20, hip[1] - 0.15), 0.04)
            g.rod(r * V3(0, 1, 1) + V3(sx, 0, 0), r, 0.014)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ bola suíça e meia bola
@move("exercise-ball-crunch", 74, 10)
def _(t):
    r = 0.275
    P = body((-0.14, 0.545), -92 + 6 * t, -114 + 62 * t, -108 + 62 * t)
    P["foot"] = {s: foot(s, 0.16, -0.56, 10, pole=V3(SX[s] * 0.15, -0.5, 1)) for s in "LR"}
    crossed_arms(P)
    P["gear"] = lambda g, at: swiss(g, (0, 0.05, r), r)
    return P


def half_ball(g, c, r=0.30, h=0.20):
    g.disc((c[0], c[1], 0.02), UP, r + 0.015, 0.04, "iron", 0.008)
    n = 9
    for i in range(n):
        a0 = i / n
        g.disc((c[0], c[1], 0.04 + h * (a0 + 0.5 / n)), UP, r * math.sqrt(max(1 - a0 ** 2, 0.02)), h / n * 1.05, "step", 0.008)


@move("bosu-ball-cable-crunch-with-side-bends", 74, 11)
def _(t):
    P = body((-0.12, 0.27), -86 + 8 * t, -98 + 64 * t, -90 + 62 * t)
    P["foot"] = {s: foot(s, 0.24, -0.56, 12, pole=V3(SX[s] * 0.2, -0.4, 1)) for s in "LR"}
    line_arms(P, mix((0, -0.80, 0.70), (0, -1, 0.12), t), 0.13, 0.555)
    for s in "LR":
        m = P["hand"][s]
        m.update(flat=False, curl=(62, 78, 50), axis=nrm(np.cross(V3(1, 0, 0), nrm(m["fingers"])) * 1.0), fingers=None)
        m["axis"] = nrm(V3(0, m["axis"][1], m["axis"][2]))

    def gear(g, at):
        half_ball(g, (0, 0.05))
        g.tower(0, 1.45, 1.35, -1)
        for s in "LR":
            tgt = V3(SX[s] * 0.20, 1.33, 0.22)
            g.disc(tgt, (1, 0, 0), 0.045, 0.025, "iron", 0.004)
            handle(g, at, s, tgt, True)
        g.beam((-0.20, 1.40, 0.22), (0.20, 1.40, 0.22), 0.04)
    P["gear"] = gear
    return P


@move("cable-russian-twists", 34, 14, frames=12)
def _(t):
    r = 0.275
    a = 72 * t
    P = body((-0.40, 0.53), -90, -90, -80)
    P["Rc"] = ry(-0.72 * a) @ rx(-90)
    P["Rh"] = ry(-0.45 * a) @ rx(-80)
    P["foot"] = {s: foot(s, 0.20, -0.84, 10, pole=V3(SX[s] * 0.1, -0.3, 1)) for s in "LR"}
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    d = V3(-math.sin(math.radians(a)), -0.04, math.cos(math.radians(a)))
    c = m + d * 0.56
    cable_hands(P, c, V3(0, 1, 0), (0.3, 0.6, 0.1))
    for s in "LR":
        P["hand"][s].update(clav=0, prot=10, pole=V3(SX[s] * 0.6, 0.2, 0.1) - d * 0.0)
    tgt = V3(1.0, m[1], 0.85)
    base_ball = lambda g: (swiss(g, (0, 0.02, r), r), one_pulley(g, 1.0, m[1], 0.85, 1.7))
    return handle_to(P, tgt, base_ball)


@move("weighted-ball-side-bend", -28, 10)
def _(t):
    r = 0.29
    phi = 26
    R = rx(-90 + phi) @ rz(-90)
    P = free_body((0, -0.08, 0.60), R, R @ ry(-24 + 44 * t), R @ ry(-26 + 50 * t))
    P["foot"]["R"] = dict(pos=(0.16, -0.80, 0.075), R=rz(-90), pole=V3(-1, 0, 0.3))
    P["foot"]["L"] = dict(pos=(-0.24, -0.72, 0.075), R=rz(-90), pole=V3(-1, 0, 0.6))
    at = look(P)
    H, C = P["Rh"], P["Rc"]
    c = at["head"] + H @ V3(0.115, 0.0, 0.085)
    touch(P, "L", c + H @ V3(0.032, 0.0, 0.0), H @ V3(-1, 0, 0), H @ V3(0, 0.3, 1), C @ V3(1, -0.3, 0.2), clav=16, curl=(16, 20, 12))
    touch(P, "R", at["hip"] + R @ V3(0.02, -0.155, 0.22), R @ V3(0.2, 1, 0), R @ V3(1, 0, 0.2), C @ V3(-0.3, -1, -0.2), curl=(14, 18, 10))
    P["gear"] = lambda g, at: (swiss(g, (0, 0.16, r), r), plate_at(g, c, H @ V3(1, 0, 0), 0.10))
    return P


@move("exercise-ball-pull-in", 80, 9)
def _(t):
    r = 0.25
    hy, hz = mix(-0.08, -0.12, t), mix(0.615, 0.74, t)
    P = body((hy, hz), 84 + 18 * t, 84 + 10 * t, 62 + 14 * t)
    shift(P, "shoL", (None, -0.55, 0.60))
    ay = mix(0.72, 0.20, t)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.08, ay, 2 * r + 0.055), R=rx(150 - 40 * t), pole=V3(0, -0.6, -1))
        palms(P, s, SX[s] * 0.20, -0.57, 0.045, out=0.4)
    P["gear"] = lambda g, at: swiss(g, (0, ay - 0.14 + 0.02 * t, r), r)
    return P


# ------------------------------------------------------------------ fita de suspensão, barra e pranchas
@move("suspended-reverse-crunch", 80, 9)
def _(t):
    P = body((-0.08, 0.5), 80 + 22 * t, 80 + 16 * t, 60 + 16 * t)
    shift(P, "shoL", (None, -0.55, 0.60))
    ay, az = mix(0.70, 0.20, t), mix(0.33, 0.36, t)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.09, ay, az), R=rx(92), pole=V3(0, -0.6, -1))
        palms(P, s, SX[s] * 0.20, -0.57, 0.045, out=0.4)

    def gear(g, at):
        top = V3(0, 0.48, 2.25)
        for s in "LR":
            c = at["ankle" + s] + V3(0, 0.0, -0.02)
            k = c + nrm(top - c) * 0.28
            for q in (-0.05, 0.05):
                g.rod(c + V3(q, 0.03, -0.03), k, 0.008, "band")
            g.rod(c + V3(-0.055, 0.03, -0.03), c + V3(0.055, 0.03, -0.03), 0.012, "band")
            g.rod(k, top, 0.009, "band", fit=False)
    P["gear"] = gear
    return P


@move("suspended-fallout", 78, 9)
def _(t):
    P = lean_line(34 + 20 * t, 0.70, head=0.85)
    at = look(P)
    a = math.radians(40 + 98 * t)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] * V3(1, 1, 1) + V3(0, -math.sin(a), -math.cos(a)) * 0.575, axis=OVER(s), pole=(SX[s], 0.3, -0.4), clav=8 * t)
    P["gear"] = lambda g, at: strap_pair(g, at, (-0.62, 2.45), 0.20)
    return P


def roll_bar(P, reach=0.575, plate=0.155, x=0.24, ahead=-1):
    """Barra no chão ao alcance dos braços estendidos."""
    sh = look(P)["shoL"]
    z = plate
    y = sh[1] + ahead * math.sqrt(max(reach ** 2 - (sh[2] - z) ** 2 - (x - 0.188) ** 2, 0.0004))
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * x, y, z), axis=OVER(s), pole=(SX[s], 0.4, 0.2), clav=0)
    base = P["gear"]
    P["gear"] = lambda g, at: (base(g, at), g.barbell(V3(0, y, z), plate=plate, length=1.4))
    return P


@move("barbell-ab-rollout-on-knees", 80, 9)
def _(t):
    th = 6 + 40 * t
    a = math.radians(th)
    P = body((0.42 - L_THIGH * math.sin(a), 0.074 + L_THIGH * math.cos(a)), 48 + 26 * t, 56 + 30 * t, 48 + 22 * t)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.11, 0.835, 0.090), R=rx(164), pole=V3(0, -1, -0.45))
    z = look(P)["shoL"][2]
    return on_mat(roll_bar(P, min(0.575, 0.575)), 0.15, 1.0)


@move("barbell-ab-rollout", 80, 9)
def _(t):
    sh = (-0.62 + 0.42 * t, 0.70 - 0.06 * t)
    P = body((0, 0.6), 74 + 34 * t, 74 + 58 * t, 56 + 76 * t)
    shift(P, "shoL", (None, mix(-0.70, -0.24, t), mix(0.725, 0.665, t)))
    for s in "LR":
        P["foot"][s] = foot(s, 0.10, 0.62 - 0.05 * t, 4, 56 - 16 * t)
    return roll_bar(P, 0.575)


@move("barbell-rollout-from-bench", 80, 9)
def _(t):
    top = 0.42
    th = -36 + 78 * t
    a = math.radians(th)
    P = body((0.24 - L_THIGH * math.sin(a), top + 0.066 + L_THIGH * math.cos(a)), 96 - 4 * t, 108 - 4 * t, 84 - 2 * t)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.09, 0.655, top + 0.085), R=rx(164), pole=V3(0, -1, -0.45))
    P["gear"] = lambda g, at: g.bench(0.10, 1.05, top, 0.36)
    return roll_bar(P, 0.575, x=0.20)


@move("butt-ups", 80, 9)
def _(t):
    P = body((0, 0.5), 90 + 20 * t, 89 + 31 * t, 64 + 38 * t)
    shift(P, "shoL", (None, -0.44 + 0.02 * t, 0.297))
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.09, 0.885, 0.165), R=rx(80), toes=rx(4), pole=V3(0, -1, -0.3))
    return forearms(P, -0.44)


@move("spider-crawl", 48, 16, cycle=26)
def _(u):
    s = "L" if u < 0.5 else "R"
    k = math.sin(math.pi * ((u * 2) % 1.0)) ** 2
    P, _k = floor_push(0.62, 0.25)
    if k > 0.01:
        f = P["foot"][s]
        at = look(P)
        rest_u, rest_f = nrm(at["knee" + s] - at["hip"] - P["Rp"] @ X(s, HIP[0])), nrm(at["ankle" + s] - at["knee" + s])
        mid = float(math.sin(math.pi * k))
        up_ = nrm(mix(rest_u, (SX[s] * 0.80, -0.60, 0.02), k) + V3(SX[s] * 0.7, 0, 0.0) * mid * 0.5)
        fo = nrm(mix(rest_f, (-SX[s] * 0.06, 1, -0.10), k) + V3(0, 0, 0.10) * mid)
        P["foot"][s] = dict(up=up_, fore=fo, plantar=30)
    return P


@move("side-bridge", -26, 9)
def _(t):
    R = lambda f: rx(-90 + f) @ rz(-90)
    P = free_body((0, 0, 0.3), R(mix(-3, 13, t)), R(mix(28, 13, t)), R(mix(34, 20, t)))
    shift(P, "shoR", (0, 0.50, 0.300))
    for s in "LR":
        P["foot"][s] = dict(pos=(0.0 if s == "R" else -0.02, -0.845, 0.068 if s == "R" else 0.155), R=R(0) @ rx(12), pole=R(0) @ FWD)
    sh = look(P)["shoR"]
    P["hand"]["R"] = dict(up=nrm(V3(sh[0], 0.50, 0.045) - sh), fore=nrm(V3(-1, 0.15, 0)), axis=nrm(V3(0.1, 1, 0)), fingers=nrm(V3(-1, 0.1, 0)), curl=(16, 20, 12), clav=0)
    rest_on_hip(P, P["Rp"])
    return on_mat(P, -1.0, 0.95)


@move("gorilla-chin-crunch", 62, 6)
def _(t):
    P = hang_pull(t, both(0.17, UNDER, lambda s: V3(SX[s] * 0.35, -1, -0.6)), lean=(4, -8), head=-8)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(down_fwd(8 + 104 * t)), fore=nrm(down_fwd(-80 + 74 * t)), plantar=20)
    return P


def hanging(lean=0.0, x=0.22):
    return hang_pull(0.0, both(x, OVER, wide_pole), lean=(lean, lean), head=0)


@move("wind-sprints", 58, 6, cycle=20)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = hanging(4)
    for s in "LR":
        k = max(0.0, SX[s] * w)
        k = k * k * (3 - 2 * k)
        P["foot"][s] = dict(up=nrm(down_fwd(2 + 112 * k)), fore=nrm(down_fwd(-4 + 8 * k)), plantar=20)
    return P


@move("hanging-pike", 72, 6, frames=14)
def _(t):
    a, f, lean = keyed(t, [(0, 88, -2, 4), (0.45, 128, 60, -14), (1, 156, 166, -34)])
    P = hang_pull(0.0, both(0.22, OVER, wide_pole), lean=(float(lean), float(lean)), head=float(lean) * 0.5, y=(0.03 + 0.10 * t, 0.0))
    P["Rp"] = rx(float(lean) - 14 * t)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(down_fwd(float(a), SX[s], 0.02)), fore=nrm(down_fwd(float(f))), plantar=24)
    return P


@move("knee-hip-raise-on-parallel-bars", 66, 6)
def _(t):
    P = body((0.0, 1.02), -2 - 12 * t, 0, 4)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(down_fwd(2 + 88 * t, SX[s], 0.03)), fore=nrm(down_fwd(-8 + 26 * t)), plantar=20)
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.16, -0.10, -1)), fore=nrm(V3(-SX[s] * 0.06, -1, 0.02)), axis=UP, clav=-2)

    def gear(g, at):
        e = (at["elbowL"] + at["elbowR"]) / 2
        z = e[2] - 0.075
        for s in "LR":
            x = at["elbow" + s][0]
            g.box((x, e[1] - 0.10, z), (0.11, 0.36, 0.06), bevel=0.02)
            h = at["grip" + s]
            g.rod(h - V3(0, 0, 0.13), h + V3(0, 0, 0.06), 0.016, "iron")
            g.beam((x, e[1] + 0.10, z - 0.04), (x, 0.30, z - 0.04), 0.045)
            g.beam((SX[s] * 0.33, 0.30, 0.03), (SX[s] * 0.33, 0.30, z + 0.0), 0.06)
            g.box((SX[s] * 0.33, 0.05, 0.025), (0.07, 1.0, 0.05), mat="frame")
        g.box((0, 0.175, 1.22), (0.32, 0.07, 0.62), bevel=0.025)
        g.beam((-0.33, 0.27, 1.10), (0.33, 0.27, 1.10), 0.05)
        g.beam((-0.33, 0.30, 0.05), (0.33, 0.30, 0.05), 0.05)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ deitado de lado
def on_flank(side, both_knees):
    """Deitado sobre o lado direito; `side` inclina o tronco para cima."""
    R = rx(-90) @ rz(-90)
    P = free_body((0, 0, 0.180), R, rx(-84) @ rz(-90) @ ry(side), rx(-78) @ rz(-90) @ ry(side * 1.1))
    b = math.radians(38 if both_knees else 4)
    for s in "LR":
        P["foot"][s] = dict(up=R @ nrm(V3(-SX[s] * 0.02, -math.sin(b), -math.cos(b))), fore=R @ nrm(V3(-SX[s] * 0.03, 0.55 if both_knees else 0.03, -0.84)), plantar=22, pole=R @ FWD)
    at = look(P)
    H = P["Rh"]
    touch(P, "L", at["head"] + H @ V3(0.055, 0.095, 0.05), H @ V3(-0.5, -1, 0), H @ V3(-0.5, 0.2, 1), P["Rc"] @ V3(1, 0.25, 0.25), clav=12, curl=(16, 20, 12))
    return P, R


@move("oblique-crunches-on-the-floor", -30, 14)
def _(t):
    P, R = on_flank(2 + 30 * t, True)
    touch(P, "R", (-0.38, 0.22, 0.045), DOWN, V3(-1, -0.3, 0), (0, 1, 0.1))
    return on_mat(in_reach(P, sides="R"), -0.75, 0.95)


@move("side-jackknife", -30, 12)
def _(t):
    P, R = on_flank(2 + 28 * t, False)
    a = math.radians(2 + 40 * t)
    d = R @ V3(math.sin(a), -0.05, -math.cos(a))
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(d), plantar=20, pole=R @ FWD)
    touch(P, "R", (-0.40, 0.20, 0.045), DOWN, V3(-1, -0.3, 0), (0, 1, 0.1))
    return on_mat(in_reach(P, sides="R"), -1.0, 0.95)


# ------------------------------------------------------------------ em pé: inclinação e rotação
def tilt_stand(w, x=0.17):
    """Inclina o tronco de lado; positivo é para a esquerda da pessoa."""
    P = body((0.0, 0.915), 0, 0, 0, x=-0.0012 * w, feet={s: foot(s, x, -0.02, 14) for s in "LR"})
    P["Rp"], P["Rc"], P["Rh"] = ry(0.12 * w), ry(w), ry(0.95 * w)
    return P


@move("barbell-side-bend", 10, cycle=24)
def _(u):
    P = tilt_stand(30 * math.sin(2 * math.pi * u), 0.20)
    C = P["Rc"]
    b = look(P)["chest"] + C @ (V3(0, hd("spine01")[1] + 0.125, SHO[2] + 0.005) - hd("spine01"))
    for s in "LR":
        P["hand"][s] = dict(pos=b + C @ X(s, 0.40), axis=C @ IN(s), fingers=C @ V3(0, 0.25, 1), pole=C @ V3(SX[s] * 0.25, 0.5, -1), clav=4, prot=-12)
    P["gear"] = lambda g, at: g.barbell(b, C @ V3(1, 0, 0), plate=0.16, length=1.6)
    return P


@move("dumbbell-side-bend", 12)
def _(t):
    P = tilt_stand(14 - 44 * t)
    on_hip(P, "R")
    at = look(P)
    P["hand"]["L"] = dict(pos=at["shoL"] + nrm(mix((0.16, -0.02, -1), (0.06, -0.03, -1), t)) * 0.585, axis=FWD, pole=(1, 0.6, 0), clav=0)
    P["gear"] = lambda g, at: g.dumbbell(at["gripL"], FWD)
    return P


@move("one-arm-high-pulley-cable-side-bends", 14)
def _(t):
    P = tilt_stand(-6 + 38 * t, 0.13)
    on_hip(P, "R")
    at = look(P)
    C = P["Rc"]
    P["hand"]["L"] = dict(pos=at["shoL"] + C @ V3(0.20, -0.12, 0.05), axis=C @ nrm(V3(0.1, 1, 0.1)), pole=C @ V3(0.1, 0.2, -1), clav=0)
    tgt = V3(0.86, -0.12, 1.98)
    P["gear"] = lambda g, at: (one_pulley(g, *tgt, 2.1), handle(g, at, "L", tgt))
    return P


def turn(P, a, hips=0.35, lean=0.0):
    """Gira o tronco `a` graus para a esquerda; o quadril acompanha em parte."""
    P["Rp"], P["Rc"], P["Rh"] = rz(a * hips) @ P["Rp"], rz(a) @ P["Rc"], rz(a * 0.95) @ P["Rh"]
    return P


def side_tower(tgt, top=2.1):
    return lambda g: one_pulley(g, *tgt, top)


@move("standing-cable-wood-chop", 14, frames=12)
def _(t):
    P = turn(body((0.02 + 0.05 * t, 0.905 - 0.10 * t), 4 + 14 * t, 4 + 28 * t, 6 + 16 * t, x=0.05 - 0.12 * t, feet=dict(L=foot("L", 0.22, 0.0, 12, 34 * t), R=foot("R", 0.22, -0.02, 18))), 46 - 92 * t, 0.45)
    c = mix((0.42, -0.30, 1.66), (-0.42, -0.34, 0.66), t) + V3(0, -0.24, 0.05) * math.sin(math.pi * t)
    cable_hands(P, c, mix((0.7, 0.5, 0), (0.7, -0.5, 0), t))
    in_reach(P, 0.585)
    tgt = V3(0.92, -0.10, 1.95)
    return handle_to(P, tgt, side_tower(tgt))


@move("standing-cable-lift", 14, frames=12)
def _(t):
    P = turn(body((0.08 - 0.06 * t, 0.76 + 0.155 * t), 22 - 20 * t, 34 - 32 * t, 18 - 16 * t, x=0.09 - 0.14 * t, feet=dict(L=foot("L", 0.22, 0.0, 12, 34 * t), R=foot("R", 0.22, -0.02, 18))), 44 - 88 * t, 0.45)
    c = mix((0.46, -0.26, 0.56), (-0.40, -0.28, 1.74), t) + V3(0, -0.26, 0.0) * math.sin(math.pi * t)
    cable_hands(P, c, mix((0.7, 0.5, 0), (0.7, -0.5, 0), t))
    in_reach(P, 0.585)
    tgt = V3(0.92, -0.10, 0.18)
    return handle_to(P, tgt, side_tower(tgt, 1.8))


def pallof(ext, a):
    P = turn(body((0.02, 0.90), 3, 2, 0, feet={s: foot(s, 0.17, -0.02, 12) for s in "LR"}), a, 0.15)
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    c = m + rz(a) @ V3(0, -mix(0.20, 0.545, ext), -0.13)
    cable_hands(P, c, UP, (0.9, 0.3, -0.7), 0.045)
    for s in "LR":
        P["hand"][s].update(axis=UP, pos=c + V3(0, 0, 0.045 * SX[s]), fingers=rz(a) @ nrm(V3(-SX[s] * 0.5, -1, 0)), clav=0)
    tgt = V3(0.98, -0.18, 1.26)
    return handle_to(P, tgt, side_tower(tgt, 1.8))


@move("pallof-press", 24)
def _(t):
    return pallof(t, 0.0)


@move("pallof-press-with-rotation", 18, frames=14)
def _(t):
    return pallof(float(smooth(t, 0, 0.42)), -78 * float(smooth(t, 0.38, 1.0)))


@move("cable-judo-flip", 16, frames=14)
def _(t):
    k = keyed(t, [(0, 40, 0.80, 26, 34, 0.07, V3(0.44, -0.30, 0.66)), (0.5, -34, 0.90, 4, 6, -0.04, V3(-0.16, -0.24, 1.46)), (1, -58, 0.80, 26, 44, -0.08, V3(-0.44, -0.30, 0.74))])
    P = turn(body((0.05, float(k[1])), float(k[2]), float(k[3]), float(k[3]) * 0.6, x=float(k[4]), feet={s: foot(s, 0.29, -0.02, 18) for s in "LR"}), float(k[0]), 0.4)
    c = k[5]
    cable_hands(P, c, mix((0.6, 0.6, 0.3), (0.6, -0.6, 0.3), t))
    in_reach(P, 0.585)
    tgt = V3(0.98, -0.05, 0.18)

    def gear(g, at):
        one_pulley(g, *tgt, 1.8)
        rope(g, at, tgt, 0.17)
    P["gear"] = gear
    return P


@move("landmine-180s", 32, 10, cycle=24)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = turn(body((0.03, 0.875 - 0.03 * abs(w)), 6, 6 + 4 * abs(w), 0, x=0.02 * w, feet={s: foot(s, 0.27, -0.02, 16) for s in "LR"}), 66 * w, 0.45)
    c = V3(0.31 * w, -0.50 + 0.10 * w * w, 1.36 - 0.38 * w * w)
    piv = V3(0, -1.75, 0.06)
    d = nrm(c - piv)
    side_ = nrm(np.cross(d, UP))
    for s in "LR":
        P["hand"][s] = dict(pos=c + side_ * -SX[s] * 0.012 + d * (0.045 * SX[s]), axis=d * 1.0, fingers=nrm(side_ * SX[s] * 0.8 + V3(0, -0.5, 0)), pole=(SX[s], 0.3, -0.6), clav=2)
    in_reach(P, 0.585)

    def gear(g, at):
        g.rod(piv, c + d * 0.10, 0.0145)
        g.box((0, piv[1], 0.03), (0.20, 0.20, 0.06), mat="frame")
        for k in (0.42, 0.465):
            g.disc(c - d * k, d, 0.15, 0.038)
    P["gear"] = gear
    return P


@move("spell-caster", 20, cycle=22)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = turn(body((0.02, 0.89), 4, 4, 0, x=0.03 * w, feet={s: foot(s, 0.24, -0.02, 16) for s in "LR"}), 56 * w, 0.4)
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    a = rz(74 * w)
    for s in "LR":
        P["hand"][s] = dict(pos=m + a @ V3(SX[s] * 0.125, -0.42 + 0.03 * abs(w), -0.36 - 0.05 * abs(w)), axis=a @ IN(s), pole=(SX[s], 0.6, -0.2), clav=0)
    in_reach(P, 0.58)
    return with_dumbbells(P)


@move("seated-barbell-twist", 22, 12, cycle=22)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = body((0.0, 0.555), 0, 0, 0)
    P["Rc"], P["Rh"] = rz(42 * w), rz(6 * w)
    P["foot"] = {s: foot(s, 0.21, -0.42, 16) for s in "LR"}
    C = P["Rc"]
    b = look(P)["chest"] + C @ (V3(0, hd("spine01")[1] + 0.125, SHO[2] + 0.005) - hd("spine01"))
    for s in "LR":
        P["hand"][s] = dict(pos=b + C @ X(s, 0.50), axis=C @ IN(s), fingers=C @ V3(0, 0.25, 1), pole=C @ V3(SX[s] * 0.4, 0.4, -1), clav=4, prot=-12)
    P["gear"] = lambda g, at: (g.barbell(b, C @ V3(1, 0, 0), plate=0.11, length=1.55), g.bench(-0.20, 0.75, 0.45))
    return P


@move("plate-twist", 12, 20, cycle=22)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = body((0.05, 0.120), -30, -22, -10)
    P["Rc"], P["Rh"] = rz(48 * w) @ rx(-20), rz(34 * w) @ rx(-8)
    for s in "LR":
        air_leg(P, s, 38, 52, SX[s] * 0.02, -SX[s] * 0.20, plantar=6)
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    k = abs(w) ** 1.5
    c = mix(m + V3(0, -0.40, -0.06), V3(np.sign(w) * 0.42, -0.02, 0.17), k)
    n = nrm(mix(V3(0, -1, 0.3), V3(np.sign(w) * 1, -0.35, 0.0), k))
    ax = nrm(np.cross(UP, n))
    for s in "LR":
        P["hand"][s] = dict(pos=c + ax * SX[s] * 0.112, axis=nrm(np.cross(n, ax)), fingers=nrm(n * 0.9 - ax * SX[s] * 0.5), pole=(SX[s], 0.2, -0.1), curl=(34, 44, 26), clav=0)
    in_reach(P, 0.575)
    P["gear"] = lambda g, at: plate_at(g, c, n, 0.112)
    return on_mat(P, -0.85, 0.45)


@move("stomach-vacuum", 78)
def _(t):
    P = body((0.0, 0.919), 0, -3 * t, 0, feet={s: foot(s, 0.17, -0.02, 14) for s in "LR"})
    for s in "LR":
        on_hip(P, s)
        P["hand"][s]["clav"] = 5 * t
    P["belly"] = -0.022 + 0.070 * t
    return P


# ------------------------------------------------------------------ arremessos e marreta
@move("one-arm-medicine-ball-slam", 58, cycle=24)
def _(u):
    """Bola na mão direita, perna direita atrás."""
    tr, a, r, ft, hz = keyed(u, [
        (0, (0.02, 0.86, 12, 10, 4), 40, 0.42, (-0.24, 0, 0, 0.24, 0, 22), 0), (0.24, (-0.02, 0.93, -4, -10, -10), 168, 0.545, (-0.24, 0, 14, 0.24, 0, 40), 0), (0.32, (-0.02, 0.93, -5, -12, -10), 178, 0.545, (-0.24, 0, 14, 0.24, 0, 40), 0),
        (0.44, (0.10, 0.80, 34, 42, 20), 70, 0.55, (-0.24, 0, 0, 0.24, 0, 26), 0), (0.52, (0.18, 0.72, 54, 64, 34), 24, 0.55, (-0.24, 0, 0, 0.24, 0, 26), 1), (0.66, (0.18, 0.71, 54, 62, 32), 30, 0.53, (-0.24, 0, 0, 0.24, 0, 26), 0),
        (1, (0.02, 0.86, 12, 10, 4), 40, 0.42, (-0.24, 0, 0, 0.24, 0, 22), 0)])
    P = stance(tuple(tr), tuple(ft), 0.13, 8)
    at = look(P)
    sh = at["shoR"]
    d = down_fwd(float(a))
    c = sh + d * float(r) + V3(0.03, 0, 0)
    n = nrm(np.cross(d, V3(1, 0, 0)))
    n = n if (a > 90) == (n[1] < 0) else n
    palm = nrm(mix(V3(0, -math.cos(math.radians(float(a))), math.sin(math.radians(float(a)))) * -1, V3(0, -0.2, -1), float(smooth(a, 100, 30))))
    touch(P, "R", c, palm, d if abs(palm @ d) < 0.9 else FWD, (-1, 0.4, -0.2), clav=16 * float(smooth(a, 90, 170)), curl=(26, 30, 18))
    g_ = c + palm * 0.115
    if 0.46 < u < 0.66:  # quica no chão
        q = (u - 0.46) / 0.20
        lo = V3(g_[0], g_[1], BALL_R)
        g_ = mix(g_, lo, 1 - abs(2 * q - 1) ** 1.6)
    goes(P, 60 - 0.35 * float(a), 40, 0.25, "L")
    P["gear"] = lambda g, at: g.ball(g_, BALL_R, "step")
    return P


def tire(g, c, e, n, r=0.45, w=0.22):
    """Pneu: anel de blocos; `e` é uma direção no plano da roda e `n` o eixo."""
    N = 36
    f = np.cross(n, e)
    for i in range(N):
        k = 2 * math.pi * (i + 0.5) / N
        d, tn = f * math.cos(k) + e * math.sin(k), -f * math.sin(k) + e * math.cos(k)
        Rm = np.stack([d, tn, np.cross(d, tn)], 1)
        g.box(c + d * (r - 0.08), (0.14, 2 * math.pi * r / N * 1.06, w * 0.96), Rm, "pad", 0.02, fit=i % 6 == 0)
        g.box(c + d * (r - 0.012), (0.035, 2 * math.pi * r / N * 0.62, w * 0.86), Rm, "iron", 0.006, fit=False)


@move("sledgehammer-swings", 62, 8, cycle=26)
def _(u):
    """Mão esquerda na ponta do cabo; a direita desliza da cabeça da marreta até ela."""
    tr, base, ang, slide, tw = keyed(u, [
        # tronco, ponta do cabo relativa ao ombro médio, ângulo do cabo (0 = para baixo, 180 = para o alto), distância da mão direita, giro
        (0, (0.10, 0.78, 34, 38, 14), V3(0.02, -0.36, -0.34), 62, 0.10, 0), (0.16, (0.06, 0.82, 26, 28, 8), V3(0.02, -0.34, -0.36), 80, 0.40, -8), (0.34, (0.0, 0.90, 4, 2, -4), V3(0.06, -0.30, -0.02), 165, 0.48, -14),
        (0.46, (-0.02, 0.915, 0, -6, -6), V3(0.04, -0.20, 0.36), 196, 0.34, -6), (0.58, (0.04, 0.86, 16, 18, 4), V3(0.02, -0.46, 0.02), 128, 0.14, 0), (0.68, (0.12, 0.76, 38, 42, 16), V3(0.0, -0.38, -0.36), 62, 0.09, 0),
        (0.76, (0.12, 0.76, 38, 42, 16), V3(0.0, -0.38, -0.34), 68, 0.09, 0), (1, (0.10, 0.78, 34, 38, 14), V3(0.02, -0.40, -0.34), 62, 0.10, 0)])
    base = base * V3(1, 0.93, 0.95)
    P = body((tr[0], tr[1]), tr[2], tr[3], tr[4], feet=dict(L=foot("L", 0.15, -0.12, 8), R=foot("R", 0.15, 0.20, 10, 14)))
    P["Rc"] = rz(float(tw)) @ P["Rc"]
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    a = m + base
    d = nrm(down_fwd(float(ang)) + V3(-0.02, 0, 0))
    L = 0.80
    hl, hr = a + d * 0.03, a + d * (0.03 + float(slide))
    P["hand"]["L"] = dict(pos=hl, axis=d, pole=(1, 0.2, -0.6), clav=float(np.clip((hl[2] - m[2]) * 40, 0, 18)))
    P["hand"]["R"] = dict(pos=hr, axis=d, pole=(-1, 0.2, -0.6), clav=float(np.clip((hr[2] - m[2]) * 30, 0, 18)))
    in_reach(P, 0.585)

    def gear(g, at):
        g.rod(a - d * 0.05, a + d * L, 0.015, "rope")
        h = a + d * L
        x = nrm(np.cross(V3(1, 0, 0), d))
        g.rod(h - x * 0.085, h + x * 0.085, 0.036, "iron", 0.008)
        tire(g, V3(0, -1.22, 0.115), V3(0, 1, 0), V3(0, 0, 1))
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ kettlebell
def low_hinge(x=0.33):
    return body((0.24, 0.74), 52, 50, 22, feet={s: foot(s, x, 0.0, 22) for s in "LR"})


def kb_path(P, th):
    """Oito em volta das pernas. A mão do lado em que o peso está é a que segura."""
    r = math.radians(th)
    c = V3(0.50 * math.sin(r), 0.03 + 0.27 * math.sin(2 * r), 0.47 - 0.05 * math.cos(2 * r))
    s = "L" if math.sin(r) > 0 else "R"
    o = "R" if s == "L" else "L"
    near = float(smooth(abs(math.sin(r)), 0.35, 0.0))
    fwd_ = nrm(V3(math.cos(r) * 0.5, 0.54 * math.cos(2 * r), 0))
    P["hand"][s] = dict(pos=c, axis=nrm(V3(-SX[s] * 0.6, -0.8, 0)), pole=(SX[s], 0.6, 0.2), clav=0, prot=4)
    at = look(P)
    wait_ = at["knee" + o] + V3(SX[o] * 0.03, 0.02 - 0.05, 0.14)
    meet = c + V3(SX[o] * 0.03, 0.04, 0.01)
    P["hand"][o] = dict(pos=mix(wait_, meet, near), axis=nrm(V3(-SX[o] * 0.6, -0.8, 0)), pole=(SX[o], 0.6, 0.2), clav=0, curl=(24, 30, 18))
    in_reach(P, 0.585)
    P["gear"] = lambda g, at: g.kettlebell(at["grip" + s], at["axis" + s], DOWN)
    return P


@move("kettlebell-figure-8", 26, 9, cycle=28)
def _(u):
    return kb_path(low_hinge(), 360 * u)


@move("kettlebell-pass-between-the-legs", 26, 9, cycle=24)
def _(u):
    return kb_path(low_hinge(), -90 * math.cos(2 * math.pi * u))


def windmill(t, low="floor", x=0.26):
    """Peso no alto com o braço esquerdo; o quadril vai para a esquerda e o tronco desce para a direita."""
    P = body((0.03 + 0.10 * t, 0.905 - 0.045 * t), 0, 0, 0, x=0.14 * t, feet=dict(L=foot("L", x, 0.04, -26), R=foot("R", x, -0.04, 40)))
    z = nrm(V3(-0.80, -0.42, -0.12))
    lx = nrm(V3(0, 0, 1) - z * z[2])
    M = np.stack([lx, np.cross(z, lx), z], 1)
    P["Rp"], P["Rc"] = lerp_r(np.eye(3), M, 0.50 * t), lerp_r(np.eye(3), M, t)
    P["Rh"] = lerp_r(np.eye(3), M @ rz(52), t)
    h = V3(0.14 * t, 0.03 + 0.10 * t, 0.905 - 0.045 * t)
    P["p"] = h - P["Rp"] @ (V3(0, HIP[1], HIP[2]) - ROOT)
    for s, y in (("L", 0.0), ("R", 0.0)):
        P["foot"][s]["pole"] = V3(-0.35, -1, 0)
    at = look(P)
    P["hand"]["L"] = dict(pos=at["shoL"] + V3(0, 0, 0.585), axis=OVER("L"), pole=(1, 0.2, -0.2), clav=16)
    sr = at["shoR"]
    if low == "back":
        P["hand"]["R"] = dict(pos=at["hip"] + P["Rc"] @ V3(-0.02, 0.135, 0.12), axis=P["Rc"] @ nrm(V3(0.1, 0.1, 1)), fingers=P["Rc"] @ V3(1, 0, 0.1), pole=P["Rc"] @ V3(-1, 0.6, -0.2), clav=0, curl=(30, 36, 20))
    else:
        tgt = V3(-0.27, -0.30, 0.22 if low == "kb" else 0.085)
        p = mix(sr + V3(-0.05, -0.05, -0.57), tgt, float(smooth(t, 0.35, 1)))
        P["hand"]["R"] = dict(pos=p, axis=nrm(V3(0.4, -0.9, 0)), pole=(-0.6, 0.7, 0), clav=0, curl=(26, 34, 20) if low == "floor" else (62, 78, 50))
        in_reach(P, 0.585, "R")

    def gear(g, at):
        kb_in(g, at, "L", 1.0)
        if low == "kb":
            c = at["gripR"] if t > 0.97 else V3(-0.27, -0.30, 0.223)
            g.kettlebell(c, nrm(V3(0.4, -0.9, 0)), DOWN)
    P["gear"] = gear
    return P


@move("kettlebell-windmill", 6, 8, frames=12)
def _(t):
    return windmill(t)


@move("double-kettlebell-windmill", 6, 8, frames=12)
def _(t):
    return windmill(t, "kb")


@move("advanced-kettlebell-windmill", 6, 8, frames=12)
def _(t):
    return windmill(t, "back")


@move("bent-press", 6, 8, cycle=30)
def _(u):
    """Do ombro, inclina-se enquanto o braço se estende; depois volta a ficar de pé."""
    k, press = keyed(u, [(0, 0, 0), (0.10, 0, 0), (0.42, 0.88, 1), (0.54, 0.88, 1), (0.76, 0, 1), (0.86, 0, 1), (1, 0, 0)])
    k, press = float(k), float(press)
    P = windmill(k)
    at = look(P)
    C = P["Rc"]
    r0 = V3(0.02, -0.12, 0.05)
    p = at["shoL"] + mix(r0, V3(0, 0, 0.585), press) + V3(0.10, 0.02, 0) * math.sin(math.pi * press)
    P["hand"]["L"] = dict(pos=p, axis=nrm(mix(RACKED("L"), OVER("L"), press)), pole=(1, 0.0, -0.8), clav=2 + 14 * press)
    P["gear"] = lambda g, at: kb_in(g, at, "L", 1.0)
    return P


# ------------------------------------------------------------------ em dupla
@move("medicine-ball-full-twist", 60, 10, cycle=24)
def _(u):
    """De costas um para o outro: a bola passa de um lado e volta pelo outro."""
    w = math.sin(2 * math.pi * u)
    gap = 0.56

    def twist(sg):
        P = turn(body((0.0, 0.90), 3, 2, 0, feet={s: foot(s, 0.19, -0.02, 14) for s in "LR"}), sg * 74 * w, 0.42)
        return P
    P, Q = twist(1), place(twist(-1), rz(180), (0, gap, 0))
    spots = []
    for B, back_ in ((P, 1), (Q, -1)):
        at = look(B)
        m = (at["shoL"] + at["shoR"]) / 2
        f = B["Rc"] @ FWD
        spots.append(m + f * 0.44 + V3(0, 0, -0.24) + V3(0, back_ * 0.10, 0) * abs(w) ** 3)
    # com a pessoa enquanto sobe para +1; com o parceiro na volta
    mine = float(0.5 + 0.5 * math.cos(2 * math.pi * u))
    share = float(smooth(mine, 0.62, 0.38))
    c = mix(spots[0], spots[1], share)
    for B, k, own in ((P, 1 - share, spots[0]), (Q, share, spots[1])):
        side = B["Rc"] @ V3(1, 0, 0)
        t_ = mix(own, c, float(smooth(k, 0.0, 0.5)))
        for s in "LR":
            touch(B, s, t_ + side * SX[s] * (BALL_R + 0.004 + 0.02 * (1 - k)), side * -SX[s], B["Rc"] @ V3(-SX[s] * 0.2, -1, 0.2), side * SX[s] + V3(0, 0, -0.7), curl=(14, 16, 10))
        in_reach(B, 0.50)
    P["partner"] = Q
    P["gear"] = lambda g, at: g.ball(c, BALL_R, "step")
    return P
