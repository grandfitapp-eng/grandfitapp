"""Ombros e pescoço: desenvolvimentos, elevações, crucifixos inversos, rotações e arremessos. Usa os blocos dos demais arquivos."""

MUSCLE["neck"] = smooth(sum(W[:, IX[b]] for b in ("neck01", "neck02", "neck03")), 0.35, 0.65)
RACKED = lambda s: nrm(V3(-SX[s] * 0.6, 0.8, 0))  # peso no ombro, palma para dentro
FACE_IN = lambda s: V3(0, 1, 0)  # braço para cima, palmas uma para a outra
elbow_low = lambda s: V3(SX[s] * 0.9, -0.25, -1)


def free_body(hip, Rp, Rc=None, Rh=None, feet=None):
    """Corpo com orientação livre, dada por matrizes."""
    P = body((0, 1.0), feet=feet)
    P["Rp"], P["Rc"] = Rp, Rp if Rc is None else Rc
    P["Rh"] = P["Rc"] if Rh is None else Rh
    P["p"] = np.asarray(hip, float) - Rp @ (V3(0, HIP[1], HIP[2]) - ROOT)
    return P


def on_hip(P, s="R"):
    """Mão na cintura."""
    h, sx = look(P)["hip"], SX[s]
    P["hand"][s] = dict(pos=h + V3(sx * 0.175, -0.05, 0.10), axis=nrm(V3(-sx * 0.2, -0.75, 0.5)), fingers=(-sx * 0.35, -0.7, -0.6), pole=(sx, 0.5, 0), curl=(14, 20, 12))
    return P


def raise_press(P, t, low=(0.19, -0.04, 0.17), high=(-0.03, -0.02, 0.60), axis=OVER, pole=elbow_low, clav=(4, 22), sides="LR"):
    """Mãos dos ombros até acima da cabeça; pontos relativos ao ombro."""
    at = look(P)
    for s in sides:
        r = mix(low, high, t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=axis(s), pole=pole(s), clav=mix(*clav, t))
    return P


def with_dumbbells(P, extra=None, sides="LR"):
    P["gear"] = lambda g, at: ([g.dumbbell(at["grip" + s], at["axis" + s]) for s in sides], extra and extra(g, at))
    return P


back_bench = lambda g, at: g.bench(-0.24, 0.09, 0.46, back=(80, 0.72))
plain_bench = lambda g, at: g.bench(-0.16, 0.95, 0.46)
post = lambda x, y, h=1.35: lambda g, at: (g.beam((x, y, 0.03), (x, y, h), 0.06), g.box((x, y, 0.025), (0.4, 0.4, 0.05), mat="frame"))


# ------------------------------------------------------------------ desenvolvimentos com halteres
@move("standing-dumbbell-press", 34, 6)
def _(t):
    return with_dumbbells(raise_press(body(chest=-2, head=0), t))


@move("standing-alternating-dumbbell-press", 34, 6, cycle=18)
def _(u):
    P = body(chest=-2, head=0)
    raise_press(P, bump(u * 2), sides="L")
    return with_dumbbells(raise_press(P, bump(u * 2 - 1), sides="R"))


@move("standing-palms-in-dumbbell-press", 34, 6)
def _(t):
    return with_dumbbells(raise_press(body(chest=-2, head=0), t, (0.14, -0.08, 0.15), (0.0, -0.02, 0.60), FACE_IN))


@move("seated-dumbbell-press", 28, 8)
def _(t):
    return with_dumbbells(raise_press(seated_bench(), t, (0.17, -0.05, 0.12), (-0.08, -0.02, 0.60)), back_bench)


@move("dumbbell-one-arm-shoulder-press", 30, 6)
def _(t):
    P = on_hip(body(chest=-2, head=0))
    return with_dumbbells(raise_press(P, t, sides="L"), sides="L")


@move("standing-palm-in-one-arm-dumbbell-press", 26, 6)
def _(t):
    P = body(chest=-2, head=0)
    P["hand"]["R"] = dict(pos=(-0.46, -0.08, 1.02), axis=FWD, fingers=(-0.2, -0.3, -1), pole=(-0.5, 1, 0), clav=0)
    raise_press(P, t, (0.12, -0.10, 0.15), (0.0, -0.02, 0.60), FACE_IN, sides="L")

    def bench_up(g, at):
        g.box((-0.46, -0.08, 0.72), (0.30, 0.07, 0.62), rx(6), bevel=0.025)
        g.beam((-0.46, -0.03, 0.62), (-0.46, 0.22, 0.03), 0.05)
        g.box((-0.46, 0.06, 0.38), (0.30, 0.34, 0.07), bevel=0.025)
        g.box((-0.46, 0.06, 0.02), (0.42, 0.62, 0.04), mat="frame")
        g.beam((-0.46, 0.06, 0.03), (-0.46, 0.06, 0.36), 0.05)
    return with_dumbbells(P, bench_up, "L")


@move("see-saw-press-alternating-side-press", 24, 6, cycle=18)
def _(u):
    w = math.cos(2 * math.pi * u)
    P = body(head=0)
    P["Rc"], P["Rh"], P["Rp"] = ry(-15 * w), ry(-9 * w), ry(-3 * w)
    at = look(P)
    for s in "LR":
        k = (1 + SX[s] * w) / 2
        r = mix((0.02, -0.17, 0.05), (-0.02, -0.02, 0.585), k) + V3(0.10, 0.02, 0) * math.sin(math.pi * k)
        b = math.pi * float(smooth(k, 0.05, 0.75))
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=(SX[s] * math.cos(b), math.sin(b) + 0.001, 0), pole=(SX[s] * (0.4 + 0.5 * k), -0.4, -1), clav=2 + 20 * k)
    return with_dumbbells(P)


@move("cuban-press", 28, 6)
def _(t):
    P = body(chest=0, head=0)
    at = look(P)
    q, up = float(smooth(t, 0.0, 0.58)) * 180, float(smooth(t, 0.55, 1.0))
    a = math.radians(q)
    for s in "LR":
        sx = SX[s]
        e = at["sho" + s] + V3(sx * 0.245, -0.03, 0.0)
        p = e + V3(0, -math.sin(a), -math.cos(a)) * 0.325
        p = mix(p, at["sho" + s] + V3(-sx * 0.02, -0.02, 0.60), up)
        P["hand"][s] = dict(pos=p, axis=OVER(s), pole=mix((sx, 0.25 * math.sin(a), 0.75 * math.cos(a)), (sx * 0.9, -0.25, -1), up), clav=6 + 16 * up)
    return with_dumbbells(P)


# ------------------------------------------------------------------ desenvolvimentos com barra
front_low = lambda k: V3(SX[k] * 0.5, -0.75, -1)


def bar_hands(P, dy, dz, x, pole, clav, fingers=None):
    """Barra num ponto relativo ao meio dos ombros."""
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2 + V3(0, dy, dz)
    for s in "LR":
        P["hand"][s] = dict(pos=m * V3(0, 1, 1) + V3(SX[s] * x, 0, 0), axis=OVER(s), pole=(SX[s] * pole[0], pole[1], pole[2]), clav=float(clav), fingers=fingers)
    return P


def overhead(P, k, x=0.27, behind=False, dip=0.0):
    """k=0 barra nos ombros, k=1 braços estendidos."""
    if behind:
        return bar_hands(P, mix(0.095, 0.0, k), mix(0.09, 0.575, k), x, (0.7, 0.15 - 0.3 * k, -1), 4 + 18 * k)
    dy = -0.195 - 0.03 * math.sin(math.pi * k) + 0.18 * float(smooth(k, 0.45, 1))
    return bar_hands(P, dy, mix(0.01, 0.595, k), x, (0.5, -0.45 - 0.3 * (1 - k), -1), 3 + 19 * k)


def with_bar(P, extra=None, plate=0.18, length=1.7):
    P["gear"] = lambda g, at: (g.barbell(grips(at), plate=plate, length=length), extra and extra(g, at))
    return P


@move("standing-military-press", 40, 6)
def _(t):
    return with_bar(overhead(body((0.0, None), -3 * (1 - t), -5 * (1 - t), -10 * math.sin(math.pi * t) + 2), t, 0.34))


@move("standing-barbell-press-behind-neck", 150, 6)
def _(t):
    return with_bar(overhead(body(chest=2, head=16 * (1 - t)), t, 0.36, True))


@move("seated-barbell-military-press", 40, 8)
def _(t):
    return with_bar(overhead(seated_bench(lean=-4), t, 0.33), plain_bench)


def bradford(P, u, extra=None):
    dy, dz, e, hd_ = keyed(u, [(0, -0.195, 0.02, 0, 0), (0.18, -0.195, 0.33, 0, -4), (0.29, -0.05, 0.435, 0.5, 2), (0.38, 0.075, 0.34, 1, 16), (0.5, 0.10, 0.12, 1, 20),
                               (0.62, 0.075, 0.34, 1, 16), (0.71, -0.05, 0.435, 0.5, 2), (0.82, -0.195, 0.33, 0, -4), (1, -0.195, 0.02, 0, 0)])
    P["Rh"] = P["Rc"] @ rx(hd_)
    return with_bar(bar_hands(P, dy, dz, 0.34, (0.6, mix(-0.7, 0.15, e), -1), 4 + 14 * float(smooth(dz, 0.1, 0.45))), extra)


@move("standing-bradford-press", 58, 6, cycle=22)
def _(u):
    return bradford(body(chest=0), u)


@move("bradford-rocky-presses", 58, 8, cycle=22)
def _(u):
    return bradford(seated_bench(lean=0), u, plain_bench)


STAND, DIP_, DRIVE = (0.0, 0.921, 0, 0, 0), (0.0, 0.825, 4, 1, 0), (0.0, 0.955, 0, 0, 0)
FLAT, TOES = (-0.02, 0, 0, -0.02, 0, 0), (-0.02, 0, 20, -0.02, 0, 20)


def stance(trunk_, feet, x=0.13, yaw=14):
    """Corpo de pé: tronco (y, z, quadril, peito, cabeça) e, para cada pé, (y, altura, calcanhar)."""
    fl = {"L": foot("L", x, feet[0], yaw, feet[2], feet[1]), "R": foot("R", x, feet[3], yaw, feet[5], feet[4])}
    return body((trunk_[0], trunk_[1]), trunk_[2], trunk_[3], trunk_[4], feet=fl)


PUSH = [(0, STAND, 0, FLAT), (0.16, DIP_, 0, FLAT), (0.30, DRIVE, 0.35, TOES), (0.42, STAND, 1, FLAT), (0.60, STAND, 1, FLAT), (0.86, (0, 0.905, 1, 0, 0), 0, FLAT), (1, STAND, 0, FLAT)]


@move("push-press", 44, 6, cycle=20)
def _(u):
    tr, k, ft = keyed(u, PUSH)
    return with_bar(overhead(stance(tr, ft), k))


@move("push-press-behind-the-neck", 146, 6, cycle=20)
def _(u):
    tr, k, ft = keyed(u, PUSH)
    P = stance(tr, ft)
    P["Rh"] = rx(14 * (1 - k))
    return with_bar(overhead(P, k, 0.34, True))


@move("smith-machine-overhead-shoulder-press", 34, 8)
def _(t):
    P = seated_bench()
    bar_hands(P, -0.165, mix(0.07, 0.565, t), 0.31, (0.8, -0.35, -1), 4 + 16 * t)
    return with_bar(P, lambda g, at: (back_bench(g, at), smith(g, at)), 0.15)


# ------------------------------------------------------------------ máquinas, cabos e elástico
@move("leverage-shoulder-press", 38, 10)
def _(t):
    P = MOVES["machine-shoulder-military-press"]["pose"](t)
    hip = (0.20, 0.62)

    def gear(g, at):
        seat_machine(g, hip, -8, 0.78)
        for s in "LR":
            sx, h = SX[s], at["grip" + s]
            out, piv = V3(sx * 0.46, h[1], h[2]), V3(sx * 0.46, 0.62, 1.05)
            g.rod(h - V3(sx * 0.06, 0, 0), out, 0.017, "iron")
            g.beam(out, piv, 0.05)
            g.disc(piv, (1, 0, 0), 0.06, 0.07, "frame", 0.006)
            g.beam(piv, (sx * 0.46, 0.62, 0.03), 0.06)
            g.disc(mix(piv, out, 0.45) + V3(sx * 0.055, 0, 0), (1, 0, 0), 0.15, 0.045)
            g.box((sx * 0.46, 0.40, 0.025), (0.07, 0.8, 0.05), mat="frame")
        g.beam((-0.46, 0.62, 0.80), (0.46, 0.62, 0.80), 0.055)
    P["gear"] = gear
    return P


@move("seated-cable-shoulder-press", 32, 10)
def _(t):
    hip = (0.20, 0.62)
    P = body(hip, -7, -5, 0)
    P["foot"] = {s: foot(s, 0.18, -0.23, 14) for s in "LR"}
    raise_press(P, t, (0.24, -0.06, 0.14), (-0.06, -0.06, 0.585))

    def gear(g, at):
        seat_machine(g, hip, -6, 0.70)
        g.tower(0, 0.66, 1.55, -1)
        g.beam((-0.62, 0.50, 0.16), (0.62, 0.50, 0.16), 0.05)
        for s in "LR":
            pul = V3(SX[s] * 0.60, 0.36, 0.20)
            g.beam((SX[s] * 0.60, 0.50, 0.16), pul, 0.04)
            g.disc(pul, (1, 0, 0), 0.045, 0.03, "iron", 0.004)
            handle(g, at, s, pul, True)
    P["gear"] = gear
    return P


def low_cables(P, y=0.10, z=0.18):
    def gear(g, at):
        side_posts(g, y, z)
        g.beam((-1.18, y, 2.0), (1.18, y, 2.0), 0.06, fit=False)
        for s in "LR":
            handle(g, at, s, V3(SX[s] * 1.05, y, z))
    P["gear"] = gear
    return P


@move("cable-shoulder-press", 24, 8)
def _(t):
    return low_cables(raise_press(body(chest=-2, head=0), t, (0.17, -0.06, 0.10)))


@move("alternating-cable-shoulder-press", 24, 8, cycle=18)
def _(u):
    P = body(chest=-2, head=0)
    raise_press(P, bump(u * 2), (0.17, -0.06, 0.10), sides="L")
    return low_cables(raise_press(P, bump(u * 2 - 1), (0.17, -0.06, 0.10), sides="R"))


def foot_band(g, at, x=0.13, sides="LR", y=-0.05):
    """Elástico preso sob os pés, com uma alça em cada mão."""
    for s in sides:
        h, a = at["grip" + s], at["axis" + s]
        g.rod(h - a * 0.06, h + a * 0.06, 0.016, "iron")
        for q in (-1, 1):
            g.rod(h + a * 0.055 * q, (SX[s] * (x + 0.035), y, 0.012), 0.007, "band")
    g.rod((-x - 0.04, y, 0.010), (x + 0.04, y, 0.010), 0.009, "band")


@move("shoulder-press-with-bands", 30, 6)
def _(t):
    P = raise_press(body(chest=-1, head=0), t, (0.13, -0.09, 0.08), (-0.01, -0.04, 0.59))
    P["gear"] = foot_band
    return P


@move("lateral-raise-with-bands", 24, 6)
def _(t):
    P = MOVES["side-lateral-raise"]["pose"](t * 1.06)
    P["gear"] = foot_band
    return P


# ------------------------------------------------------------------ kettlebells
def kb_in(g, at, s, k=1.0):
    """Kettlebell na mão: k=0 pende na linha do braço, k=1 repousa no dorso do antebraço."""
    fwd = nrm(at["wrist" + s] - at["elbow" + s])
    dors = nrm(np.cross(at["axis" + s], -fwd)) * -SX[s]
    a = math.radians(122 * k)
    g.kettlebell(at["grip" + s], at["axis" + s], fwd * math.cos(a) + dors * math.sin(a))


def kb_arm(P, at, s, k, low=(-0.03, -0.205, 0.03), high=(-0.01, -0.01, 0.585), out=0.10, axis0=RACKED):
    r = mix(low, high, k) + V3(out, 0.03, 0) * math.sin(math.pi * k)
    P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=nrm(mix(axis0(s), OVER(s), float(smooth(k, 0.0, 0.65)))),
                        pole=(SX[s] * (0.4 + 0.5 * k), -0.35, -1), clav=2 + 20 * k)


def with_kb(P, sides="LR", k=1.0, extra=None):
    P["gear"] = lambda g, at: ([kb_in(g, at, s, k) for s in sides], extra and extra(g, at))
    return P


def kb_presses(P, ks, **kw):
    at = look(P)
    for s, k in ks.items():
        kb_arm(P, at, s, k, **kw)
    return with_kb(P, "".join(ks))


@move("alternating-kettlebell-press", 30, 6, cycle=18)
def _(u):
    return kb_presses(body(chest=-1, head=0), {"L": bump(u * 2), "R": bump(u * 2 - 1)})


@move("kettlebell-seesaw-press", 30, 6, cycle=16)
def _(u):
    w = math.cos(2 * math.pi * u)
    return kb_presses(body(chest=-1, head=0), {"L": (1 + w) / 2, "R": (1 - w) / 2})


@move("two-arm-kettlebell-military-press", 30, 6)
def _(t):
    return kb_presses(body(chest=-1, head=0), {"L": t, "R": t}, high=(0.05, -0.01, 0.58), out=0.14)


@move("kettlebell-arnold-press", 26, 6)
def _(t):
    P = on_hip(body(chest=-1, head=0))
    kb_presses(P, {"L": t}, axis0=UNDER)
    b = math.pi * float(smooth(t, 0.0, 0.8))
    P["hand"]["L"]["axis"] = (math.cos(b), math.sin(b) + 0.001, 0)
    return P


@move("one-arm-kettlebell-para-press", 24, 6)
def _(t):
    return kb_presses(on_hip(body(chest=-1, head=0)), {"L": t}, low=(0.15, -0.10, 0.12), high=(0.06, -0.01, 0.58), axis0=OVER, out=0.06)


@move("one-arm-kettlebell-military-press-to-the-side", 20, 6)
def _(t):
    P = on_hip(body(chest=-1, head=0))
    P["Rh"] = rx(-10 * t) @ rz(24)
    P["Rc"] = ry(-5 * t)
    return kb_presses(P, {"L": t}, high=(0.12, -0.01, 0.57), out=0.20)


@move("kettlebell-seated-press", 34, 12)
def _(t):
    P = body((0.12, 0.105), -6, -2, 0)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.50, -1, -0.02)), fore=nrm(V3(SX[s] * 0.46, -1, -0.04)), plantar=16, pole=UP)
    P["hand"]["R"] = dict(pos=look(P)["shoR"] * V3(1, 1, 0) + V3(-0.16, 0.10, 0.030), axis=(1, 0, 0), fingers=(-0.5, -0.2, 0), pole=(-0.4, 1, 0), flat=True, clav=0)
    P["hand"]["R"]["pos"] = look(P)["shoR"] + V3(-0.20, 0.02, -0.46)
    P["hand"]["R"].update(flat=False, axis=FWD, fingers=(-0.2, 0, -1), curl=(30, 40, 25))
    return kb_presses(P, {"L": t}, high=(0.04, -0.01, 0.58))


@move("kettlebell-thruster", 38, 8, cycle=20)
def _(u):
    d, k = keyed(u, [(0, 0, 0), (0.34, 1, 0), (0.58, 0, 0.45), (0.68, 0, 1), (0.80, 0, 1), (1, 0, 0)])
    P = squat(d, depth=0.42, lean=17, stance=0.22, over=-0.05)
    return kb_presses(P, {"L": k, "R": k})


KB_BOTTOM = (0.24, 0.70, 60, 58, 26)
SPLIT = (0.0, 0.745, 2, 0, 0)
SPLIT_FEET = (-0.36, 0, 0, 0.34, 0, 40)
# braço: (ângulo a partir de baixo, distância ao ombro, X para fora, palma para dentro, kettlebell no antebraço, cotovelo embaixo)
LOW_1, LOW_2 = (-28, 0.565, -0.16, 0, 0, 0), (-28, 0.565, -0.075, 0, 0, 0)
SWING, RACK = (52, 0.55, -0.10, 0, 0, 0), (98, 0.208, -0.03, 1, 1, 1)
TOP = (180, 0.585, -0.01, 0, 1, 1)


def kb_cycle(u, keys, sides="LR", x=0.23, yaw=20):
    tr, arm, ft = keyed(u, keys)
    P = stance(tr, ft, x, yaw)
    at = look(P)
    a, r, out, q, k, e = (float(v) for v in arm)
    a = math.radians(a)
    for s in sides:
        sx = SX[s]
        P["hand"][s] = dict(pos=at["sho" + s] + V3(sx * out, -math.sin(a) * r, -math.cos(a) * r), axis=nrm(mix(OVER(s), RACKED(s), q)),
                            pole=mix((sx * 0.6, 1, 0.25), (sx * 0.7, -0.3, -1), e), clav=20 * float(smooth(math.degrees(a), 110, 175)))
    if len(sides) == 1:
        o = "R" if sides == "L" else "L"
        P["hand"][o] = dict(up=nrm(V3(SX[o] * 0.55, 0.15, -1)), fore=nrm(V3(SX[o] * 0.25, -0.30, -1)), axis=FWD, curl=(26, 34, 20))
    return with_kb(P, sides, k)


SNATCH = [(0, KB_BOTTOM, LOW_1, FLAT), (0.20, STAND, SWING, FLAT), (0.31, DRIVE, (112, 0.36, -0.04, 0, 0.25, 0.3), TOES), (0.42, (0, 0.89, 2, 0, 0), TOP, FLAT), (0.50, STAND, TOP, FLAT),
          (0.62, STAND, TOP, FLAT), (0.74, STAND, (112, 0.36, -0.04, 0, 0.3, 0.5), FLAT), (0.85, (0.06, 0.88, 14, 12, 6), SWING, FLAT), (1, KB_BOTTOM, LOW_1, FLAT)]


def two_hands(keys):
    """Mesmo movimento com dois pesos: as mãos ficam mais afastadas."""
    return [(k[0], k[1], (*k[2][:2], max(k[2][2], -0.075), *k[2][3:]), *k[3:]) for k in keys]


@move("one-arm-kettlebell-snatch", 56, 6, cycle=24)
def _(u):
    return kb_cycle(u, SNATCH, "L")


@move("double-kettlebell-snatch", 56, 6, cycle=24)
def _(u):
    return kb_cycle(u, two_hands(SNATCH), x=0.27)


STEP_IN = (-0.18, 0.03, 0, 0.16, 0.03, 20)


@move("one-arm-kettlebell-split-snatch", 56, 6, cycle=26)
def _(u):
    return kb_cycle(u, [(0, KB_BOTTOM, LOW_1, FLAT), (0.18, STAND, SWING, FLAT), (0.27, DRIVE, (112, 0.36, -0.04, 0, 0.25, 0.3), TOES), (0.38, SPLIT, TOP, SPLIT_FEET), (0.50, SPLIT, TOP, SPLIT_FEET),
                        (0.56, (0, 0.86, 0, 0, 0), TOP, STEP_IN), (0.62, STAND, TOP, FLAT), (0.70, STAND, TOP, FLAT), (0.79, STAND, (112, 0.36, -0.04, 0, 0.3, 0.5), FLAT),
                        (0.88, (0.06, 0.88, 14, 12, 6), SWING, FLAT), (1, KB_BOTTOM, LOW_1, FLAT)], "L", 0.16, 10)


@move("two-arm-kettlebell-clean", 56, 6, cycle=22)
def _(u):
    return kb_cycle(u, [(0, KB_BOTTOM, LOW_2, FLAT), (0.22, STAND, SWING, FLAT), (0.32, DRIVE, (78, 0.30, -0.02, 0.5, 0.4, 0.5), TOES), (0.42, (0, 0.89, 3, 0, 0), RACK, FLAT), (0.50, STAND, RACK, FLAT),
                        (0.66, STAND, RACK, FLAT), (0.78, STAND, (70, 0.34, -0.04, 0.4, 0.3, 0.4), FLAT), (0.87, (0.06, 0.88, 14, 12, 6), SWING, FLAT), (1, KB_BOTTOM, LOW_2, FLAT)], x=0.27)


def jerk_keys(catch, catch_feet, step=None):
    """Do ombro: mergulho, impulso, recepção e subida."""
    keys = [(0, STAND, RACK, FLAT), (0.14, DIP_, RACK, FLAT), (0.24, DRIVE, (150, 0.36, 0.05, 0.4, 1, 1), TOES), (0.36, catch, TOP, catch_feet), (0.46, catch, TOP, catch_feet)]
    if step:
        keys += [(0.53, (0, 0.86, 0, 0, 0), TOP, step)]
    return keys + [(0.60, STAND, TOP, FLAT), (0.74, STAND, TOP, FLAT), (0.92, (0, 0.905, 2, 0, 0), RACK, FLAT), (1, STAND, RACK, FLAT)]


HALF = (0.03, 0.80, 8, 4, 0)


@move("one-arm-kettlebell-jerk", 40, 6, cycle=22)
def _(u):
    return kb_cycle(u, jerk_keys(HALF, FLAT), "L", 0.15, 14)


@move("two-arm-kettlebell-jerk", 40, 6, cycle=22)
def _(u):
    return kb_cycle(u, jerk_keys((0.06, 0.72, 10, 4, 0), FLAT), x=0.17, yaw=16)


@move("double-kettlebell-jerk", 60, 6, cycle=24)
def _(u):
    return kb_cycle(u, jerk_keys(SPLIT, SPLIT_FEET, STEP_IN), x=0.13, yaw=8)


@move("one-arm-kettlebell-split-jerk", 60, 6, cycle=24)
def _(u):
    return kb_cycle(u, jerk_keys(SPLIT, SPLIT_FEET, STEP_IN), "L", 0.13, 8)


def kb_push(u, sides):
    return kb_cycle(u, [(0, STAND, RACK, FLAT), (0.17, DIP_, RACK, FLAT), (0.30, DRIVE, (150, 0.36, 0.05, 0.4, 1, 1), TOES), (0.42, STAND, TOP, FLAT), (0.60, STAND, TOP, FLAT),
                        (0.88, (0, 0.905, 2, 0, 0), RACK, FLAT), (1, STAND, RACK, FLAT)], sides, 0.15, 14)


@move("double-kettlebell-push-press", 34, 6, cycle=20)
def _(u):
    return kb_push(u, "LR")


@move("one-arm-kettlebell-push-press", 34, 6, cycle=20)
def _(u):
    return kb_push(u, "L")


@move("one-arm-kettlebell-clean-and-jerk", 52, 6, cycle=28)
def _(u):
    return kb_cycle(u, [(0, KB_BOTTOM, LOW_1, FLAT), (0.14, STAND, SWING, FLAT), (0.21, DRIVE, (78, 0.30, -0.03, 0.5, 0.4, 0.5), TOES), (0.28, (0, 0.89, 3, 0, 0), RACK, FLAT), (0.36, STAND, RACK, FLAT),
                        (0.44, DIP_, RACK, FLAT), (0.50, DRIVE, (150, 0.36, 0.05, 0.4, 1, 1), TOES), (0.57, HALF, TOP, FLAT), (0.65, STAND, TOP, FLAT), (0.73, STAND, TOP, FLAT),
                        (0.82, STAND, RACK, FLAT), (0.90, (0.05, 0.89, 12, 10, 6), SWING, FLAT), (1, KB_BOTTOM, LOW_1, FLAT)], "L")


def two_on_kb(P, c, d, hang_, pole, clav=0, gap=0.036):
    """As duas mãos na alça do kettlebell."""
    d = nrm(d)
    for s in "LR":
        P["hand"][s] = dict(pos=c + d * SX[s] * gap, axis=-d * SX[s], pole=(SX[s] * pole[0], pole[1], pole[2]), clav=clav)
    P["gear"] = lambda g, at: g.kettlebell(c, d, hang_)
    return P


@move("kettlebell-pirate-ships", 14, 6, cycle=20)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = body((0.03, 0.90), 5, 5, 0, feet={s: foot(s, 0.27, 0, 22) for s in "LR"})
    P["Rc"], P["Rp"], P["Rh"] = rx(5) @ rz(38 * w), rx(3) @ rz(16 * w), rz(30 * w)
    at = look(P)
    m = (at["shoL"] + at["shoR"]) / 2
    f = math.radians(98 * w)
    d = P["Rc"] @ V3(0, -1, 0)
    side = V3(math.sin(f) * 0.86, -0.42 - 0.12 * abs(w), -math.cos(f))
    c = m + nrm(side) * 0.545
    tang = nrm(V3(math.cos(f), 0.0, math.sin(f)) + V3(0, 0.35 * w, 0))
    return two_on_kb(P, c, tang, nrm(side), (0.6, 0.5, -0.6))


def halo_spot(P, th):
    """Ponto do círculo em volta da cabeça: 0 é a frente, 180 a nuca."""
    a = math.radians(th)
    at = look(P)
    back_ = (1 - math.cos(a)) / 2
    c = at["head"] + V3(math.sin(a) * 0.225, -math.cos(a) * mix(0.235, 0.185, back_) + 0.015, 0.03 - 0.02 * back_)
    return c, V3(math.cos(a), math.sin(a), 0), nrm(UP * math.cos(a) + V3(math.sin(a), 0, 0) * 0.6 * abs(math.sin(a))), back_


@move("kettlebell-halo", 34, 8, cycle=20)
def _(u):
    P = body(chest=-1, head=2)
    c, d, h, b = halo_spot(P, 360 * u)
    return two_on_kb(P, c, d, h, (0.75, -0.55, mix(-0.8, 0.9, b)), 4 + 14 * b, 0.05)


@move("kettlebell-halo-with-overhead-extension", 60, 8, cycle=26)
def _(u):
    th, k = keyed(u, [(0, 0, 0), (0.32, 180, 0), (0.38, 180, 0), (0.52, 180, 1), (0.66, 180, 0), (0.70, 180, 0), (1, 360, 0)])
    P = body(chest=-1, head=2)
    c, d, h, b = halo_spot(P, th)
    c = c + mix((0, 0, 0), (0, -0.02, 0.33), k) * 1.0
    return two_on_kb(P, V3(*c), d, nrm(mix(h, V3(0, 0.25, 1), k)) if k > 0.5 else nrm(mix(h, V3(0, 1, 0), k * 2)), (0.55, -0.55, mix(-0.8, 0.9, b)), 4 + 16 * b, 0.05)


# ------------------------------------------------------------------ levantamentos olímpicos e de força bruta
FLOOR_ = (0.26, 0.605, 65, 62, 26)
KNEE_ = (0.20, 0.745, 50, 48, 18)
PULL_P, HIGH_P, RACK_P, OVER_P = (0.4, 1, 0), (1, 0.12, 0.55), (0.45, -0.75, -0.8), (0.5, -0.45, -1)


def bar_cycle(u, keys, x=0.27, plate=0.2, grab_x=None):
    """Barra guiada por instantes: tronco, barra relativa ao ombro (y, z), cotovelo, trapézio e pés."""
    tr, b, pole, clav, ft = keyed(u, keys)
    P = stance(tr, ft, 0.14, 10)
    bar_hands(P, float(b[0]), float(b[1]), x, pole, clav)
    return with_bar(P, plate=plate)


CLEAN = [(0, FLOOR_, (-0.02, -0.585), PULL_P, 0, FLAT), (0.10, KNEE_, (-0.03, -0.585), PULL_P, 0, FLAT), (0.18, DRIVE, (-0.17, -0.52), PULL_P, 8, TOES), (0.24, (0, 0.93, 0, 0, 0), (-0.21, -0.20), HIGH_P, 14, TOES),
         (0.30, (0.08, 0.76, 10, 4, 0), (-0.195, 0.01), RACK_P, 4, FLAT), (0.38, STAND, (-0.195, 0.01), RACK_P, 3, FLAT)]
LOWER = [(0.86, (0.02, 0.90, 4, 2, 0), (-0.21, -0.20), HIGH_P, 8, FLAT), (0.92, (0.05, 0.88, 16, 14, 6), (-0.14, -0.54), PULL_P, 0, FLAT), (1, FLOOR_, (-0.02, -0.585), PULL_P, 0, FLAT)]


@move("clean-and-jerk", 62, 6, cycle=32)
def _(u):
    return bar_cycle(u, CLEAN + [(0.44, DIP_, (-0.195, 0.01), RACK_P, 3, FLAT), (0.49, DRIVE, (-0.19, 0.30), OVER_P, 12, TOES), (0.55, SPLIT, (-0.01, 0.59), OVER_P, 22, SPLIT_FEET),
                                 (0.61, SPLIT, (-0.01, 0.59), OVER_P, 22, SPLIT_FEET), (0.65, (0, 0.86, 0, 0, 0), (-0.01, 0.59), OVER_P, 22, STEP_IN), (0.69, STAND, (-0.01, 0.59), OVER_P, 22, FLAT),
                                 (0.73, STAND, (-0.01, 0.59), OVER_P, 22, FLAT), (0.80, STAND, (-0.195, 0.01), RACK_P, 3, FLAT)] + LOWER)


@move("clean-and-press", 58, 6, cycle=30)
def _(u):
    return bar_cycle(u, CLEAN + [(0.44, STAND, (-0.195, 0.01), RACK_P, 3, FLAT), (0.52, (0, 0.921, -2, -4, -8), (-0.21, 0.30), OVER_P, 12, FLAT), (0.60, STAND, (-0.02, 0.595), OVER_P, 22, FLAT),
                                 (0.68, STAND, (-0.02, 0.595), OVER_P, 22, FLAT), (0.73, (0, 0.921, -2, -4, -8), (-0.21, 0.30), OVER_P, 12, FLAT), (0.80, STAND, (-0.195, 0.01), RACK_P, 3, FLAT)] + LOWER)


@move("jerk-balance", 70, 6, cycle=22)
def _(u):
    near_, wide = (-0.17, 0, 0, 0.15, 0, 26), (-0.40, 0, 0, 0.15, 0, 50)
    base, dip, up_, low = (0.0, 0.875, 0, 0, 0), (0.0, 0.80, 2, 0, 0), (-0.02, 0.905, 0, 0, 0), (-0.12, 0.745, 0, 0, 0)
    r, o = (-0.195, 0.01), (-0.01, 0.59)
    return bar_cycle(u, [(0, base, r, RACK_P, 3, near_), (0.15, dip, r, RACK_P, 3, near_), (0.26, up_, (-0.19, 0.30), OVER_P, 12, (-0.20, 0.04, 0, 0.15, 0, 40)), (0.38, low, o, OVER_P, 22, wide), (0.56, low, o, OVER_P, 22, wide),
                         (0.68, base, o, OVER_P, 22, near_), (0.76, base, o, OVER_P, 22, near_), (0.92, base, r, RACK_P, 3, near_), (1, base, r, RACK_P, 3, near_)])


@move("rack-delivery", 44, 6)
def _(t):
    P = body(chest=0, head=0)
    pole = mix((1, 0.05, 0.45), (0.25, -1, -0.10), t) + V3(0.2, -0.2, -0.75) * math.sin(math.pi * t)
    y, z = mix(-0.235, -0.150, float(smooth(t, 0.4, 1))) - 0.03 * math.sin(math.pi * t), mix(-0.24, 0.035, t)
    bar_hands(P, y, z, 0.25, pole, 6 + 2 * t)
    for s in "LR":
        P["hand"][s]["curl"] = (62 - 20 * t, 78 - 30 * t, 50 - 24 * t)
    return with_bar(P, plate=0.15)


def neutral_axis(a):
    """Eixo da pegada neutra para o antebraço a `a` graus de baixo."""
    r = math.radians(a)
    return V3(0, -math.cos(r), math.sin(r))


@move("log-lift", 48, 8, cycle=28)
def _(u):
    tr, b, a, e, clav, ft = keyed(u, [(0, (0.30, 0.60, 66, 64, 24), (-0.04, -0.525), 0, 0, 0, FLAT), (0.14, (0.22, 0.60, 34, 30, 10), (-0.24, -0.36), 40, 0, 0, FLAT), (0.24, (0.14, 0.66, 10, 0, -4), (-0.27, -0.20), 95, 0.6, 4, FLAT),
                                      (0.36, (-0.03, 0.915, -6, -12, -8), (-0.20, 0.03), 160, 1, 4, FLAT), (0.44, (-0.03, 0.83, -4, -12, -8), (-0.20, 0.03), 160, 1, 4, FLAT),
                                      (0.51, (0, 0.95, -4, -8, -8), (-0.20, 0.30), 178, 1, 12, TOES), (0.58, STAND, (-0.02, 0.58), 180, 1, 22, FLAT), (0.68, STAND, (-0.02, 0.58), 180, 1, 22, FLAT),
                                      (0.78, (-0.03, 0.915, -6, -12, -8), (-0.20, 0.03), 160, 1, 4, FLAT), (0.88, (0.12, 0.76, 22, 14, 4), (-0.27, -0.28), 60, 0.3, 2, FLAT), (1, (0.30, 0.60, 66, 64, 24), (-0.04, -0.525), 0, 0, 0, FLAT)])
    P = stance(tr, ft, 0.17, 14)
    bar_hands(P, float(b[0]), float(b[1]), 0.21, mix((0.5, 1, 0.1), (0.5, -0.6, -1), e), clav)
    for s in "LR":
        P["hand"][s]["axis"] = neutral_axis(a)

    def gear(g, at):
        m, n = grips(at), at["axisL"]
        g.rod(m - V3(0.125, 0, 0), m + V3(0.125, 0, 0), 0.13, "step", 0.012)
        for s in "LR":
            sx = SX[s]
            g.rod(m + V3(sx * 0.295, 0, 0), m + V3(sx * 0.62, 0, 0), 0.13, "step", 0.012)
            g.rod(at["grip" + s] - n * 0.12, at["grip" + s] + n * 0.12, 0.016, "iron")
            for q in (-0.115, 0.115):
                g.rod(m + n * q + V3(sx * 0.11, 0, 0), m + n * q + V3(sx * 0.31, 0, 0), 0.02, "step")
            g.rod(m + V3(sx * 0.62, 0, 0), m + V3(sx * 0.80, 0, 0), 0.024)
            g.disc(m + V3(sx * 0.69, 0, 0), (1, 0, 0), 0.20, 0.04)
    P["gear"] = gear
    return P


@move("circus-bell", 38, 8, cycle=28)
def _(u):
    tr, r, a, e, grip2, lean_, ft = keyed(u, [(0, (0.30, 0.60, 66, 64, 24), (-0.15, 0.03, -0.52), 0, 0, 1, 0, FLAT), (0.14, (0.10, 0.84, 24, 20, 6), (-0.15, -0.16, -0.44), 30, 0, 1, 0, FLAT),
                                              (0.25, (0, 0.93, 0, -4, 0), (-0.09, -0.27, -0.10), 110, 0.6, 1, 0, TOES), (0.34, STAND, (0.03, -0.13, 0.08), 172, 1, 0, 0, FLAT), (0.42, DIP_, (0.03, -0.13, 0.08), 172, 1, 0, 0, FLAT),
                                              (0.49, DRIVE, (0.05, -0.08, 0.34), 178, 1, 0, 0.5, TOES), (0.56, STAND, (0.03, -0.02, 0.575), 180, 1, 0, 1, FLAT), (0.67, STAND, (0.03, -0.02, 0.575), 180, 1, 0, 1, FLAT),
                                              (0.77, STAND, (0.03, -0.13, 0.08), 172, 1, 0, 0, FLAT), (0.86, (0.06, 0.88, 14, 12, 4), (-0.11, -0.26, -0.22), 80, 0.3, 1, 0, FLAT), (1, (0.30, 0.60, 66, 64, 24), (-0.15, 0.03, -0.52), 0, 0, 1, 0, FLAT)])
    P = stance(tr, ft, 0.24, 18)
    P["Rc"] = ry(-11 * lean_) @ P["Rc"]
    at = look(P)
    ax = neutral_axis(a)
    c = at["shoL"] + r
    P["hand"]["L"] = dict(pos=c + ax * 0.035 * grip2, axis=ax, pole=mix((0.6, 1, 0.1), (0.8, -0.4, -1), e), clav=20 * float(smooth(r[2], 0.2, 0.55)))
    rest = at["shoR"] + V3(-0.24, -0.12, -0.46)
    P["hand"]["R"] = dict(pos=mix(rest, c - ax * 0.05, grip2), axis=nrm(mix(FWD, ax, grip2) + V3(0.001, 0, 0)), pole=(-0.6, 1, 0.0), clav=0)

    def gear(g, at):
        g.rod(c - ax * 0.12, c + ax * 0.12, 0.026, "iron")
        for q in (-1, 1):
            g.disc(c + ax * 0.185 * q, ax, 0.125, 0.15, bevel=0.03)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ barra presa ao chão, empurrando para cima
def jammer(g, at, sides, y=-1.75):
    m = grips(at) if len(sides) == 2 else at["grip" + sides]
    piv = V3(m[0] if len(sides) == 1 else 0, y, 0.06)
    d = nrm(m - piv)
    g.rod(piv, m + d * 0.05, 0.0145)
    g.box((piv[0], y, 0.03), (0.16, 0.20, 0.06), mat="frame")
    for k in (0.30, 0.345):
        g.disc(m - d * k, d, 0.15, 0.038)
    if len(sides) == 2:
        g.rod(at["gripL"], at["gripR"], 0.012, "iron")
        for s in sides:
            g.rod(at["grip" + s] - at["axis" + s] * 0.06, at["grip" + s] + at["axis" + s] * 0.06, 0.016, "iron")


@move("landmine-linear-jammer", 62, 8, cycle=20)
def _(u):
    tr, k, ft = keyed(u, [(0, STAND, 0, FLAT), (0.32, (0.24, 0.66, 28, 24, 4), 0, FLAT), (0.52, (-0.04, 0.95, 6, 6, 0), 1, TOES), (0.66, (-0.04, 0.95, 6, 6, 0), 1, TOES), (1, STAND, 0, FLAT)])
    P = stance(tr, ft, 0.19, 16)
    at = look(P)
    for s in "LR":
        r = mix((-0.07, -0.20, -0.02), (-0.07, -0.36, 0.44), k)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=nrm(V3(0, 0.75, 0.6)), pole=(SX[s] * 0.5, 0.2, -1), clav=2 + 12 * k)
    P["gear"] = lambda g, at: jammer(g, at, "LR")
    return P


@move("single-arm-linear-jammer", 58, 8, cycle=20)
def _(u):
    tr, k, ft = keyed(u, [(0, (0.02, 0.86, 8, 6, 0), 0, (-0.22, 0, 0, 0.20, 0, 24)), (0.24, (0.05, 0.80, 12, 8, 0), 0, (-0.22, 0, 0, 0.20, 0, 24)), (0.46, (-0.10, 0.885, 8, 8, 0), 1, (-0.22, 0, 0, 0.20, 0, 44)),
                          (0.64, (-0.10, 0.885, 8, 8, 0), 1, (-0.22, 0, 0, 0.20, 0, 44)), (1, (0.02, 0.86, 8, 6, 0), 0, (-0.22, 0, 0, 0.20, 0, 24))])
    P = stance(tr, (ft[3], ft[4], ft[5], ft[0], ft[1], ft[2]), 0.17, 12)
    P["Rc"] = rz(12 - 26 * k) @ P["Rc"]
    at = look(P)
    r = mix((-0.02, -0.19, -0.01), (-0.10, -0.37, 0.42), k)
    P["hand"]["L"] = dict(pos=at["shoL"] + V3(*r), axis=nrm(V3(-0.5, 0.6, 0.45)), pole=(0.5, 0.2, -1), clav=2 + 12 * k)
    on_hip(P)
    P["gear"] = lambda g, at: jammer(g, at, "L")
    return P


# ------------------------------------------------------------------ elevações
def arm_out_at(s, front_deg, height, bend=0.10):
    """Braço quase reto: `front_deg` 0 é para o lado e 90 à frente; `height` 0 embaixo e 90 na altura do ombro."""
    f, h = math.radians(front_deg), math.radians(height)
    d = V3(SX[s] * math.cos(f) * math.sin(h), -math.sin(f) * math.sin(h) - 0.04, -math.cos(h))
    flat_ = V3(SX[s] * math.cos(f), -math.sin(f), 0)
    side = V3(-SX[s] * math.sin(f), -math.cos(f), 0)  # polegar para a frente ou para dentro, palma para baixo
    fo = d + V3(-SX[s] * bend * math.cos(f), -bend * (0.6 + 0.4 * math.sin(f)), bend * 0.5)
    return nrm(d), nrm(fo), side


def raise_hands(P, front_deg, height, sides="LR", clav=None, thumb=0.0, bend=0.10):
    for s in sides:
        up, fo, side = arm_out_at(s, front_deg, height, bend)
        ax = nrm(mix(side, nrm(np.cross(np.cross(fo, V3(0, 0, 1)), fo) + V3(0, -0.02, 0)), thumb))
        P["hand"][s] = dict(up=up, fore=fo, axis=ax, clav=clav if clav is not None else 12 * height / 87)
    return P


@move("front-two-dumbbell-raise", 48, 6)
def _(t):
    return with_dumbbells(raise_hands(body(chest=-1 - 2 * t, head=1), 88, 10 + 88 * t))


@move("standing-dumbbell-straight-arm-front-delt-raise-above-head", 56, 6)
def _(t):
    return with_dumbbells(raise_hands(body(chest=-1 - 2 * t, head=1), 90, 10 + 160 * t, clav=22 * float(smooth(t, 0.4, 1)), bend=0.06))


@move("standing-front-barbell-raise-over-head", 56, 6)
def _(t):
    P = body(chest=-1 - 2 * t, head=1)
    at = look(P)
    a = math.radians(14 + 160 * t)
    m = (at["shoL"] + at["shoR"]) / 2
    for s in "LR":
        P["hand"][s] = dict(pos=V3(SX[s] * 0.17, *(m + V3(0, -math.sin(a), -math.cos(a)) * 0.565)[1:]), axis=OVER(s), pole=(SX[s], 0.2, -0.3), clav=22 * float(smooth(t, 0.4, 1)))
    return with_bar(P, plate=0.13, length=1.4)


@move("front-plate-raise", 48, 6)
def _(t):
    P = body(chest=-1 - 2 * t, head=1)
    at = look(P)
    a = math.radians(18 + 82 * t)
    d = V3(0, -math.sin(a), -math.cos(a))
    c = (at["shoL"] + at["shoR"]) / 2 + d * 0.53
    n = V3(0, math.cos(a), -math.sin(a))
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.145, 0, 0), axis=-n, fingers=nrm(d + V3(-SX[s] * 0.3, 0, 0)), pole=(SX[s] * 0.8, 0.6, -0.4), clav=8 * t, curl=(40, 55, 35))
    P["gear"] = lambda g, at: (g.disc(c + d * 0.02, n, 0.155, 0.035), g.disc(c + d * 0.02, n, 0.028, 0.04, "steel", 0.003))
    return P


@move("car-drivers", 24, 6, cycle=18)
def _(u):
    P = body(chest=-2, head=2)
    at = look(P)
    c = (at["shoL"] + at["shoR"]) / 2 + V3(0, -0.52, -0.02)
    w = math.radians(82 * math.sin(2 * math.pi * u))
    for s in "LR":
        r = V3(math.cos(w), 0, math.sin(w)) * SX[s]
        P["hand"][s] = dict(pos=c + r * 0.145, axis=nrm(np.cross(V3(0, 1, 0), r) * -SX[s] * SX[s]), fingers=nrm(FWD - r * 0.3), pole=(SX[s] * 0.8, 0.3, -0.9), clav=4 + 3 * SX[s] * math.sin(w), curl=(40, 55, 35))

    def gear(g, at):
        g.disc(c + V3(0, -0.02, 0), FWD, 0.155, 0.035)
        g.disc(c + V3(0, -0.02, 0), FWD, 0.028, 0.04, "steel", 0.003)
        for q in range(3):
            k = w + q * 2 * math.pi / 3 + math.pi / 2
            g.disc(c + V3(math.cos(k) * 0.10, -0.036, math.sin(k) * 0.10), FWD, 0.024, 0.008, "steel", 0.002)
    P["gear"] = gear
    return P


@move("single-dumbbell-raise", 48, 6)
def _(t):
    P = body(chest=-1 - 2 * t, head=1, feet={s: foot(s, 0.18, -0.02, 16) for s in "LR"})
    at = look(P)
    a = math.radians(16 + 86 * t)
    d = V3(0, -math.sin(a), -math.cos(a))
    c = (at["shoL"] + at["shoR"]) / 2 + d * 0.53
    n = V3(0, math.cos(a), -math.sin(a))
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.05, 0, 0), axis=nrm(-n + V3(-SX[s] * 0.3, 0, 0)), fingers=nrm(d + V3(-SX[s] * 0.45, 0, 0)), pole=(SX[s] * 0.8, 0.6, -0.4), clav=8 * t, curl=(35, 45, 30))
    P["gear"] = lambda g, at: g.dumbbell(c + d * 0.07, d)
    return P


@move("power-partials", 22, 6)
def _(t):
    return with_dumbbells(raise_hands(body(chest=2), 6, 8 + 80 * t, bend=0.0))


@move("dumbbell-scaption", 30, 6)
def _(t):
    return with_dumbbells(raise_hands(body(chest=0), 58, 9 + 80 * t, thumb=1.0, bend=0.05))


@move("alternating-deltoid-raise", 34, 6, cycle=22)
def _(u):
    k = bump(u * 2) + bump(u * 2 - 1)
    return with_dumbbells(raise_hands(body(chest=0), 86 if u < 0.5 else 8, 9 + 79 * k))


@move("side-laterals-to-front-raise", 34, 6, cycle=26)
def _(u):
    f, h = keyed(u, [(0, 86, 9), (0.16, 86, 88), (0.33, 8, 88), (0.50, 8, 9), (0.66, 8, 88), (0.83, 86, 88), (1, 86, 9)])
    return with_dumbbells(raise_hands(body(chest=0), f, h))


@move("front-incline-dumbbell-raise", 60, 10)
def _(t):
    P = body((0, 0.56), -48, -46, -40)
    P["foot"] = {s: foot(s, 0.20, -0.46, 16, pole=V3(SX[s] * 0.25, -0.7, 1)) for s in "LR"}
    P = raise_hands(P, 90, 40 + 62 * t, bend=0.04, clav=6 * t)
    return with_dumbbells(P, lambda g, at: g.bench(-0.25, 0.08, 0.46, back=(45, 0.80)))


@move("one-arm-side-laterals", 18, 6)
def _(t):
    lean = 14
    R = ry(lean)
    P = free_body(V3(0.20, 0, 0.895), ry(lean * 0.8), R, ry(lean * 0.5), {"L": foot("L", 0.02, 0.0, 6), "R": foot("R", 0.14, 0.02, 6)})
    P["foot"]["L"] = foot("L", 0.05, 0.0, 6)
    P["foot"]["R"] = foot("R", 0.13, 0.0, 6)
    raise_hands(P, 6, 4 + 84 * t, "L")
    P["hand"]["R"] = dict(pos=(-0.40, -0.06, 1.10), axis=UP, pole=(-0.2, 1, -0.6), clav=0)
    return with_dumbbells(P, post(-0.40, -0.06, 1.5), "L")


@move("crucifix", 14, 6, cycle=16)
def _(u):
    h, = keyed(u, [(0, 9.0), (0.25, 88.0), (0.50, 86.5), (0.78, 88.0), (1, 9.0)])
    return with_dumbbells(raise_hands(body(chest=0), 4, h, bend=0.03))


@move("iron-cross", 30, 8)
def _(t):
    P = squat(t, depth=0.38, lean=32, over=-0.05)
    at = look(P)
    a = math.radians(84 - 82 * t)
    for s in "LR":
        sx = SX[s]
        d = V3(sx * math.sin(a), -math.cos(a), -0.04)
        P["hand"][s] = dict(pos=at["sho" + s] + nrm(d) * 0.565, axis=nrm(V3(-sx * math.cos(a), -math.sin(a), 0)), pole=(sx, 0.7, -0.4), clav=8, prot=-4 + 12 * t)
    return with_dumbbells(P)


def one_pulley(g, x, y, z=0.16, h=1.8):
    """Coluna de polia ao lado do corpo."""
    out = 0.13 * (1 if x > 0 else -1)
    for k in (-0.13, 0.13):
        g.beam((x + out, y + k, 0), (x + out, y + k, h), 0.05, fit=False)
    g.beam((x + out, y - 0.13, h), (x + out, y + 0.13, h), 0.05, fit=False)
    g.disc((x, y, z), (0, 1, 0), 0.05, 0.03, "iron", 0.004)
    g.beam((x, y, z), (x + out, y, z), 0.04, fit=False)
    for i in range(9):
        g.box((x + out, y, 0.10 + i * 0.05), (0.12, 0.2, 0.044), mat="iron", bevel=0.005, fit=False)
    g.box((x + out, y, 0.02), (0.2, 0.5, 0.04), mat="frame", fit=False)
    return V3(x, y, z)


@move("standing-low-pulley-deltoid-raise", 14, 6)
def _(t):
    P = body(chest=0, head=0)
    at = look(P)
    a = math.radians(-20 + 106 * t)
    P["hand"]["L"] = dict(pos=at["shoL"] + nrm(V3(math.sin(a), -0.34 + 0.22 * t, -math.cos(a))) * 0.565, axis=nrm(V3(-0.25 * (1 - t), -1, 0)), pole=(0.5, 0.8, 0.1), clav=10 * t)
    P["hand"]["R"] = dict(pos=(-0.66, -0.13, 1.18), axis=UP, pole=(-0.3, 1, -0.6), clav=0)
    P["gear"] = lambda g, at: handle(g, at, "L", one_pulley(g, -0.53, 0.0))
    return P


@move("bent-over-low-pulley-side-lateral", 24, 14)
def _(t):
    P = body((0.20, 0.85), 70, 72, 46, feet={s: foot(s, 0.17, 0.02, 12) for s in "LR"})
    at = look(P)
    a = math.radians(-12 + 96 * t)
    P["hand"]["L"] = dict(pos=at["shoL"] + nrm(V3(math.sin(a), -0.14, -math.cos(a))) * 0.56, axis=FWD, pole=(0.6, 0.7, 0.6), clav=0, prot=8 - 18 * t)
    brace_knee(P, at)
    P["gear"] = lambda g, at: handle(g, at, "L", one_pulley(g, -0.80, -0.28, 0.14, 1.6), True)
    return P


@move("front-cable-raise", 60, 6)
def _(t):
    P = on_hip(body((0, None), chest=-1, head=1))
    raise_hands(P, 90, 6 + 90 * t, "L", bend=0.05)

    def gear(g, at):
        pul = V3(0.20, 0.72, 0.16)
        g.pulley(pul)
        g.tower(0.20, 0.82, 1.9, -1)
        handle(g, at, "L", pul)
    P["gear"] = gear
    return P


@move("cable-seated-lateral-raise", 18, 14)
def _(t):
    P = body((0.25, 0.565), 46, 72, 40)
    P["foot"] = {s: foot(s, 0.09, -0.20, 6) for s in "LR"}
    at = look(P)
    a = math.radians(-22 + 106 * t)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + nrm(V3(SX[s] * math.sin(a), 0.10 * (1 - t) - 0.06, -math.cos(a))) * (0.53 + 0.03 * t), axis=FWD, pole=(SX[s] * 0.6, 0.5, 0.6), clav=0, prot=8 - 20 * t)

    def gear(g, at):
        g.bench(0.10, 0.95, 0.44)
        side_posts(g, 0.0, 0.14, top=1.5)
        for s in "LR":
            handle(g, at, s, V3(-SX[s] * 1.05, 0.0, 0.14))
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ crucifixo inverso
def rear_fly(P, t, sides="LR", y=-0.06, a0=4, a1=86, turn=0.0, r=0.56):
    at = look(P)
    a = math.radians(a0 + (a1 - a0) * t)
    for s in sides:
        ax = nrm(mix(FWD, V3(-SX[s], 0, 0), turn))
        P["hand"][s] = dict(pos=at["sho" + s] + nrm(V3(SX[s] * math.sin(a), y, -math.cos(a))) * r, axis=ax, pole=(SX[s] * 0.5, 0.6, 0.7), clav=0, prot=8 - 20 * t)
    return P


@move("bent-over-dumbbell-rear-delt-raise-with-head-on-bench", 140, 18)
def _(t):
    P = rear_fly(body((0.24, 0.86), 74, 76, 74, feet={s: foot(s, 0.14, 0.06, 10) for s in "LR"}), t)

    def bench_front(g, at):
        top = at["head"] + V3(0, -0.10, -0.045)
        R = rx(-38)
        u = R @ UP
        c = top - u * 0.36 + R @ V3(0, -0.035, 0)
        g.box(c, (0.28, 0.07, 0.72), R, bevel=0.025)
        g.beam(c, (0, c[1] + 0.02, 0.04), 0.055)
        g.box((0, c[1] - 0.05, 0.025), (0.09, 0.9, 0.05), mat="frame")
        for q in (-0.45, 0.32):
            g.box((0, c[1] - 0.05 + q, 0.02), (0.46, 0.07, 0.04), mat="frame")
    return with_dumbbells(P, bench_front)


@move("reverse-flyes-with-external-rotation", 146, 20)
def _(t):
    P = prone_incline()
    rear_fly(P, t, turn=1 - float(smooth(t, 0.05, 0.9)))
    return with_dumbbells(P, lambda g, at: prone_bench(g, P, at))


def prone_slope(phi, z=0.30, knee=0.0):
    """De bruços num banco comprido, reto ou pouco inclinado, com as pernas acompanhando o banco."""
    P = plank_line(phi, 1.02, 0, -10, z)
    for s in "LR":
        P["foot"][s] = dict(along_body(P, s, knee), plantar=46)
    return P


def slope_bench(g, P, at):
    u, n = P["Rc"] @ UP, P["Rc"] @ FWD
    k = at["hip"] + n * 0.155 - u * 0.10
    g.box(k, (0.27, 0.07, 1.22), P["Rc"], bevel=0.025)
    for q in (-0.46, 0.42):
        b = k + u * q + n * 0.03
        g.beam(b, (0, b[1], 0.03), 0.05)
        g.box((0, b[1], 0.02), (0.46, 0.07, 0.04), mat="frame")
    b0, b1 = k + u * -0.46, k + u * 0.42
    g.beam((0, b0[1], 0.10), (0, b1[1], 0.10), 0.04)


def prone_fly(t, phi, z, single=False):
    P = rear_fly(prone_slope(phi, z), t, "L" if single else "LR")
    if single:
        at = look(P)
        P["hand"]["R"] = dict(pos=at["shoR"] + V3(0.04, -0.06, -0.42), axis=nrm(V3(0.4, -1, 0)), pole=(-1, 0.3, 0.2), clav=0)
    return with_dumbbells(P, lambda g, at: slope_bench(g, P, at), "L" if single else "LR")


@move("lying-rear-delt-raise", 140, 20)
def _(t):
    return prone_fly(t, 0, 0.66)


@move("dumbbell-lying-rear-lateral-raise", 140, 20)
def _(t):
    return prone_fly(t, 14, 0.42)


@move("dumbbell-lying-one-arm-rear-lateral-raise", 136, 20)
def _(t):
    return prone_fly(t, 14, 0.42, True)


@move("lying-one-arm-lateral-raise", 136, 20)
def _(t):
    return prone_fly(t, 0, 0.66, True)


@move("seated-bent-over-rear-delt-raise", 30, 14)
def _(t):
    P = body((0.25, 0.565), 46, 72, 40)
    P["foot"] = {s: foot(s, 0.08, -0.20, 6) for s in "LR"}
    return with_dumbbells(rear_fly(P, t, y=0.03 - 0.09 * t, a0=2), lambda g, at: g.bench(0.10, 0.95, 0.44))


def fly_back(P, t, drop=0.0, r=0.555):
    """Braços à frente que se abrem na altura dos ombros."""
    at = look(P)
    a = math.radians(-3 + 87 * t)
    for s in "LR":
        sh = at["sho" + s]
        P["hand"][s] = dict(pos=V3(sh[0] + SX[s] * r * math.sin(a), sh[1] - r * math.cos(a), sh[2] - drop), axis=UP, pole=(SX[s], 0.6, -0.25), clav=2, prot=12 - 28 * t)
    return P


@move("band-pull-apart", 30, 8)
def _(t):
    P = fly_back(body(chest=0, head=0), t * 0.94, 0.05)
    for s in "LR":
        P["hand"][s]["axis"] = OVER(s) if t < 0.01 else nrm(V3(-SX[s] * math.cos(math.radians(80 * t)), -math.sin(math.radians(80 * t)), 0))

    def gear(g, at):
        l, r = at["gripL"], at["gripR"]
        y = at["chest"][1] - 0.195
        pts = [l, r]
        if l[1] > y:  # o elástico encosta no peito
            pts = [l, V3(0.13, y, l[2] - 0.01), V3(-0.13, y, l[2] - 0.01), r]
        for a, b in zip(pts, pts[1:]):
            g.box((a + b) / 2, (np.linalg.norm(b - a), 0.006, 0.035), np.stack([nrm(b - a), np.cross(UP, nrm(b - a)), UP], 1), "band", 0.002)
    P["gear"] = gear
    return P


@move("back-flyes-with-bands", 150, 10)
def _(t):
    P = fly_back(body(chest=0, head=0, feet=dict(L=foot("L", 0.13, -0.08, 8), R=foot("R", 0.13, 0.08, 14))), t)

    def gear(g, at):
        c = V3(0, -1.10, 1.36)
        g.beam((0, -1.10, 0.03), (0, -1.10, 1.85), 0.08)
        g.box((0, -1.10, 0.025), (0.5, 0.5, 0.05), mat="frame")
        g.disc(c, UP, 0.062, 0.03, "band", 0.006)
        for s in "LR":
            h = at["grip" + s]
            g.rod(h - V3(0, 0, 0.055), h + V3(0, 0, 0.055), 0.016, "iron")
            for q in (-1, 1):
                g.rod(h + V3(0, 0, 0.05 * q), c + V3(SX[s] * 0.05, 0, 0), 0.007, "band")
    P["gear"] = gear
    return P


@move("reverse-machine-flyes", 146, 14)
def _(t):
    hip = (0.12, 0.62)
    P = body(hip, 4, 5, 0)
    P["foot"] = {s: foot(s, 0.20, hip[0] - 0.36, 18) for s in "LR"}
    fly_back(P, t, 0.04)

    def gear(g, at):
        g.box((0, hip[0] - 0.02, hip[1] - 0.14), (0.34, 0.36, 0.07), bevel=0.025)
        g.beam((0, hip[0] - 0.02, hip[1] - 0.17), (0, hip[0] - 0.02, 0.03), 0.07)
        pad = V3(0, at["chest"][1] - 0.235, at["chest"][2] - 0.10)
        g.box(pad, (0.24, 0.07, 0.42), rx(5), bevel=0.025)
        g.beam(pad + V3(0, -0.03, 0), (0, -0.60, pad[2]), 0.05)
        g.beam((0, -0.60, 0.03), (0, -0.60, 1.82), 0.08)
        g.beam((0, -0.60, 1.79), (0, -0.16, 1.79), 0.07)
        g.box((0, -0.24, 0.025), (0.10, 0.95, 0.05), mat="frame")
        g.box((0, -0.64, 0.025), (0.6, 0.09, 0.05), mat="frame")
        for i in range(8):
            g.box((0, -0.60, 0.10 + 0.05 * i), (0.26, 0.13, 0.044), mat="iron", bevel=0.005)
        for s in "LR":
            h = at["grip" + s]
            piv = V3(SX[s] * 0.13, -0.16, 1.79)
            g.rod(h - V3(0, 0, 0.08), h + V3(0, 0, 0.10), 0.017, "iron")
            top = V3(h[0], h[1], 1.74)
            g.beam(h + V3(0, 0, 0.09), top, 0.035)
            g.beam(top, piv, 0.045)
            g.disc(piv, UP, 0.05, 0.10, "frame", 0.006)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ trenó
def to_sled(g, at, y):
    sled(g, y, 1)
    for s in "LR":
        h, a = at["grip" + s], at["axis" + s]
        g.rod(h - a * 0.055, h + a * 0.055, 0.016, "iron")
        for q in (-1, 1):
            g.rod(h + a * 0.05 * q, (SX[s] * 0.22, y + 0.47, 0.13), 0.007, "band")


@move("sled-reverse-flye", 128, 10)
def _(t):
    P = body((0.06, 0.88), 6 - 8 * t, 8 - 12 * t, 0, feet=dict(L=foot("L", 0.14, -0.10, 10), R=foot("R", 0.14, 0.10, 14)))
    at = look(P)
    for s in "LR":
        sx, sh = SX[s], at["sho" + s]
        lo, hi = V3(-0.02, -0.44, -0.35), V3(0.50, -0.14, 0.12)
        r = mix(lo, hi, t) + V3(0.10, -0.14, 0.02) * math.sin(math.pi * t)
        P["hand"][s] = dict(pos=sh + V3(sx * r[0], r[1], r[2]), axis=nrm(mix((0, -0.3, 1), (-sx * 0.35, 0.1, 1), t)), pole=(sx, 0.6, -0.4), clav=8 * t, prot=10 - 24 * t)
    P["gear"] = lambda g, at: to_sled(g, at, -1.62 + 0.10 * t)
    return P


@move("sled-overhead-backward-walk", 112, 8, cycle=16)
def _(u):
    first = u < 0.5
    k = (u * 2) % 1.0
    e = k * k * (3 - 2 * k)
    stand_, swing = ("L", "R") if first else ("R", "L")
    feet = {stand_: foot(stand_, 0.11, 0.17 - 0.34 * e, 8, 10 * (1 - e)), swing: foot(swing, 0.11, -0.17 + 0.34 * e, 8, 34 * math.sin(math.pi * e) + 10 * e, 0.07 * math.sin(math.pi * e))}
    P = body((0.03, 0.875 + 0.012 * math.sin(math.pi * e)), -2, 2, 0, feet=feet)
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + V3(-SX[s] * 0.02, -0.12, 0.555), axis=OVER(s), pole=(SX[s], -0.2, -0.4), clav=22)
    P["gear"] = lambda g, at: to_sled(g, at, -1.75)
    return P


# ------------------------------------------------------------------ remadas para o deltoide
@move("upright-barbell-row", 32, 6)
def _(t):
    return with_bar(upright(t, 0.16, 0.16), plate=0.15, length=1.5)


@move("dumbbell-raise", 24, 6)
def _(t):
    P = body(chest=0, head=2)
    sh = look(P)["shoL"]
    for s in "LR":
        P["hand"][s] = dict(pos=mix((SX[s] * 0.245, -0.07, 0.82), (SX[s] * 0.275, -0.10, sh[2] - 0.20), t), axis=OVER(s), pole=(SX[s], 0.15, 0.1 + 0.55 * t), clav=2 + 10 * t)
    return with_dumbbells(P)


@move("dumbbell-one-arm-upright-row", 28, 6)
def _(t):
    P = upright(t, 0.15, 0.17)
    P["hand"]["R"] = dict(up=nrm(V3(-0.14, 0.02, -1)), fore=nrm(V3(-0.04, -0.12, -1)), axis=FWD, curl=(26, 34, 20))
    return with_dumbbells(P, sides="L")


@move("smith-machine-one-arm-upright-row", 28, 8)
def _(t):
    P = upright(t, 0.24, 0.24)
    on_hip(P)

    def gear(g, at):
        both_ = dict(at, gripL=at["gripL"] * V3(0, 1, 1), gripR=at["gripL"] * V3(0, 1, 1))
        g.barbell(grips(both_), plate=0.15)
        smith(g, both_)
    P["gear"] = gear
    return P


def rope_row(t, low, high):
    P = low_row(t, attach=lambda g, at, pul: rope(g, at, pul, 0.20))
    P["Rc"], P["Rp"], P["Rh"] = rx(6 - 8 * t), rx(3 - 4 * t), rx(2)
    at = look(P)
    for s in "LR":
        r = mix(low, high, t)
        P["hand"][s] = dict(pos=at["sho" + s] * V3(0, 1, 1) + V3(SX[s] * r[0], r[1], r[2]), axis=nrm(mix((0, 0.25, 1), (-SX[s] * 0.55, 0.35, 0.8), t)), pole=(SX[s], 0.15, -0.1 + 0.35 * t), clav=2 + 6 * t,
                            prot=10 - 24 * t)
    return P


@move("low-pulley-row-to-neck", 118, 10)
def _(t):
    return rope_row(t, (0.055, -0.53, -0.16), (0.20, -0.12, 0.17))


@move("cable-rope-rear-delt-rows", 118, 10)
def _(t):
    return rope_row(t, (0.055, -0.54, -0.10), (0.21, -0.16, -0.06))


@move("barbell-rear-delt-row", 128, 14)
def _(t):
    P = body((0.24, 0.85), 74, 74, 44, feet={s: foot(s, 0.15, 0.04, 10) for s in "LR"})
    at = look(P)
    for s in "LR":
        sh = at["sho" + s]
        P["hand"][s] = dict(pos=mix((SX[s] * 0.42, sh[1] - 0.02, sh[2] - 0.525), (SX[s] * 0.42, sh[1] + 0.01, sh[2] - 0.245), t), axis=OVER(s), pole=(SX[s], 0.1, 0.6), clav=0, prot=8 - 20 * t)
    return with_bar(P)


# ------------------------------------------------------------------ banco inclinado
@move("straight-raises-on-incline-bench", 62, 12)
def _(t):
    P = prone_incline()
    at = look(P)
    a = math.radians(14 + 100 * t)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * 0.02, -math.sin(a) * 0.56, -math.cos(a) * 0.56), axis=OVER(s), pole=(SX[s], 0.3, 0.2), clav=16 * t)
    return with_bar(P, lambda g, at: prone_bench(g, P, at), 0.12, 1.3)


@move("anti-gravity-press", 62, 12)
def _(t):
    P = prone_incline()
    at = look(P)
    k = float(smooth(t, 0.35, 1.0))
    c = float(smooth(t, 0.0, 0.45))
    for s in "LR":
        sx = SX[s]
        hang_ = V3(sx * 0.05, -0.16, -0.53)
        near_ = P["Rc"] @ V3(sx * 0.05, -0.20, 0.19)
        far = P["Rc"] @ V3(sx * 0.02, -0.02, 0.57)
        P["hand"][s] = dict(pos=at["sho" + s] + mix(mix(hang_, near_, c), far, k), axis=OVER(s), pole=mix((sx * 0.7, 0.6, 0.0), P["Rc"] @ V3(sx * 0.9, -0.2, -1), c), clav=16 * k)
    return with_bar(P, lambda g, at: prone_bench(g, P, at), 0.12, 1.3)


def protract(t, x, gear):
    """Braços estendidos; só as escápulas saem do banco."""
    P = incline_body()
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * x, -0.05 - 0.015 * t, 0.525 + 0.055 * t), axis=OVER(s), pole=(SX[s], -0.2, -0.9), clav=-2, prot=-14 + 34 * t)
    P["gear"] = gear
    return P


@move("barbell-incline-shoulder-raise", 58, 14)
def _(t):
    return protract(t, 0.06, lambda g, at: (incline_bench(g), g.barbell(grips(at))))


@move("dumbbell-incline-shoulder-raise", 52, 14)
def _(t):
    return protract(t, 0.03, lambda g, at: (incline_bench(g), dumbbells(g, at)))


@move("smith-incline-shoulder-raise", 40, 14)
def _(t):
    return protract(t, 0.05, lambda g, at: (incline_bench(g), g.barbell(grips(at)), smith(g, at)))


# ------------------------------------------------------------------ deitado de lado e rotações
def side_lying(top, y=0.0, bend=0.0):
    """Deitado sobre o lado direito, cabeça em +Y e frente do corpo voltada para -X."""
    R = rx(-90) @ rz(-90)
    P = free_body(V3(0, y, top + 0.165), R)
    for s in "LR":
        P["foot"][s] = dict(up=R @ nrm(V3(-SX[s] * 0.02, -0.25 - bend, -1)), fore=R @ nrm(V3(-SX[s] * 0.02, 0.45 + bend, -1)), pole=R @ FWD, plantar=20)
    at = look(P)
    P["hand"]["R"] = dict(pos=at["head"] + R @ V3(-0.10, -0.03, 0.05), axis=R @ nrm(V3(0, -0.2, 1)), fingers=R @ V3(0.2, 0.5, 1), pole=R @ V3(-0.2, -1, 0.2), flat=True, clav=10)
    P["Rh"] = R @ ry(8)
    return P, R


def side_rotation(t, a0, a1, top=0.44):
    P, R = side_lying(top, 0.42)
    a = math.radians(a0 + (a1 - a0) * t)
    P["hand"]["L"] = dict(up=R @ nrm(V3(0.10, 0.0, -1)), fore=R @ V3(math.sin(a), -math.cos(a), 0), axis=R @ UP, clav=0)
    return with_dumbbells(P, lambda g, at: g.bench(-0.42, 1.18, top, 0.34), "L")


@move("external-rotation", -62, 16)
def _(t):
    return side_rotation(t, -34, 76)


@move("dumbbell-lying-supination", -50, 18)
def _(t):
    return side_rotation(t, -14, 66)


@move("one-arm-incline-lateral-raise", -58, 12)
def _(t):
    tilt = 38
    R = rx(-90 + tilt) @ rz(-90)
    P = free_body(V3(0, 0.02, 0.60), R)
    P["foot"] = {"R": dict(pos=(0.02, -0.69, 0.12), R=rz(-70) @ rx(0), pole=V3(-1, -0.2, 0.3)), "L": dict(pos=(-0.20, -0.64, 0.085), R=rz(-84), pole=V3(-1, -0.2, 0.4))}
    a = math.radians(-24 + 112 * t)
    d = nrm(V3(math.sin(a), -0.36 * (1 - t) - 0.06, -math.cos(a)))
    P["hand"]["L"] = dict(up=R @ d, fore=R @ nrm(d + V3(0, -0.12, 0)), axis=R @ nrm(FWD + V3(-0.2 * (1 - t), 0, 0)), clav=8 * t)
    at = look(P)
    P["hand"]["R"] = dict(pos=at["shoR"] + V3(-0.30, 0.10, 0.02), axis=nrm(V3(0, 0.4, 1)), pole=(-0.3, -0.4, -1), clav=0, curl=(30, 40, 25))
    return with_dumbbells(P, lambda g, at: g.bench(-0.25, 0.08, 0.44, back=(tilt, 0.92)), "L")


@move("dumbbell-lying-pronation", 122, 20)
def _(t):
    P = prone_slope(0, 0.66)
    at = look(P)
    a = math.radians(4 + 82 * t)
    P["hand"]["L"] = dict(up=nrm(V3(1, 0.06, 0.02)), fore=V3(0, -math.sin(a), -math.cos(a)), axis=(-1, 0, 0), clav=0)
    P["hand"]["R"] = dict(pos=at["head"] + V3(-0.02, -0.02, -0.115), axis=nrm(V3(0.3, -1, 0)), fingers=(1, 0.3, 0), pole=(-1, 0.4, -0.2), flat=True, clav=4)
    return with_dumbbells(P, lambda g, at: (slope_bench(g, P, at), g.box(at["head"] + V3(0, -0.05, -0.165), (0.20, 0.24, 0.05), bevel=0.02)), "L")


def rotation(t, side, f0, f1, band, seated=False):
    """Braço direito com o cotovelo colado; a coluna fica em `side` (+1 à esquerda da pessoa)."""
    P = body((0.0, 0.565), 0, 0, 0) if seated else body(chest=0, head=0)
    if seated:
        P["foot"] = {s: foot(s, 0.17, -0.42, 14) for s in "LR"}
    P["Rh"] = rz(-6)
    at = look(P)
    f = math.radians(f0 + (f1 - f0) * t)  # 0 é à frente, positivo cruza a barriga
    P["hand"]["R"] = dict(up=nrm(V3(-0.06, 0.02, -1)), fore=nrm(V3(math.sin(f), -math.cos(f), 0.02)), axis=UP, clav=0)
    if seated:
        one_hand_low(P, at, "L")
    else:
        on_hip(P, "L")
    h = look(P)["gripR"]
    tgt = V3(side * 0.95, -0.24, h[2])

    def gear(g, at):
        if seated:
            g.box((0, 0.02, 0.225), (0.44, 0.40, 0.45), mat="step", bevel=0.012)
        if band:
            p = tgt + V3(side * 0.04, 0, 0)
            g.beam((p[0], p[1], 0.03), (p[0], p[1], 1.45), 0.07)
            g.box((p[0], p[1], 0.025), (0.42, 0.42, 0.05), mat="frame")
            g.disc(p, UP, 0.055, 0.03, "band", 0.006)
            hh = at["gripR"]
            g.rod(hh - V3(0, 0, 0.055), hh + V3(0, 0, 0.055), 0.016, "iron")
            for q in (-1, 1):
                g.rod(hh + V3(0, 0, 0.05 * q), p, 0.007, "band")
        else:
            handle(g, at, "R", one_pulley(g, side * 0.90, -0.24, h[2], 1.7), True)
    P["gear"] = gear
    return P


@move("external-rotation-with-band", 10, 14)
def _(t):
    return rotation(t, 1, 52, -52, True)


@move("external-rotation-with-cable", 10, 14)
def _(t):
    return rotation(t, 1, 52, -52, False)


@move("internal-rotation-with-band", 8, 14)
def _(t):
    return rotation(t, -1, -56, 48, True)


@move("cable-internal-rotation", 8, 14)
def _(t):
    return rotation(t, -1, -60, 48, False, True)


# ------------------------------------------------------------------ pescoço
def plate_at(g, c, n, r=0.115):
    g.disc(c, n, r, 0.028)
    g.disc(c, n, 0.024, 0.032, "steel", 0.003)


@move("lying-face-down-plate-neck-resistance", 76, 12, pri=["neck"])
def _(t):
    P = prone_slope(0, 0.56)
    P["Rh"] = rx(74 + 46 * t)
    at = look(P)
    c = at["head"] + P["Rh"] @ V3(0, 0.125, 0.09)
    for s in "LR":
        P["hand"][s] = dict(pos=c + P["Rh"] @ V3(SX[s] * 0.10, 0.012, 0), axis=P["Rh"] @ UP, fingers=P["Rh"] @ V3(-SX[s], 0, 0.1), pole=P["Rc"] @ V3(SX[s], 0.0, 0.3), flat=True, clav=8, curl=(16, 20, 12))
    P["gear"] = lambda g, at: (slope_bench(g, P, at), plate_at(g, c, P["Rh"] @ BACK))
    return P


@move("lying-face-up-plate-neck-resistance", 76, 12, pri=["neck"])
def _(t):
    P = supine()
    P["Rh"] = rx(-88 - 34 * t + 14 * (1 - t))
    at = look(P)
    c = at["head"] + P["Rh"] @ V3(0, -0.115, 0.115)
    n = P["Rh"] @ nrm(V3(0, -1, 0.35))
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.115, 0, 0) + n * 0.012, axis=nrm(np.cross(V3(1, 0, 0), n) * 1.0), fingers=nrm(V3(-SX[s] * 0.7, 0, 0) + n * 0.2 + V3(0, 0.4, 0)), pole=(SX[s], -0.4, 0.5), clav=4, curl=(34, 44, 28))
    P["gear"] = lambda g, at: (g.bench(-0.12, at["shoL"][1] + 0.05), plate_at(g, c, n))
    return P


@move("seated-head-harness-neck-resistance", 66, 8, pri=["neck"])
def _(t):
    P = body((0.12, 0.565), 14, 22, 0, feet={s: foot(s, 0.27, -0.30, 22) for s in "LR"})
    P["Rh"] = rx(6 + 40 * t)
    at = look(P)
    for s in "LR":
        k = at["knee" + s]
        P["hand"][s] = dict(pos=k + V3(0, 0.05, 0.085), axis=(-SX[s], 0, 0), fingers=nrm(V3(0, -1, -0.2)), pole=(SX[s], 0.4, 0.2), flat=True, clav=0)

    def gear(g, at):
        g.bench(-0.05, 0.95, 0.44)
        H = P["Rh"]
        c = at["head"]
        ring = [c + H @ V3(0.092 * math.cos(q), 0.005 + 0.112 * math.sin(q), 0.075) for q in (i * math.pi / 9 for i in range(18))]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            g.rod(a, b, 0.012, "band")
        w = c + H @ V3(0, -0.16, -0.06)
        for sx in (-1, 1):
            g.rod(c + H @ V3(sx * 0.092, -0.01, 0.07), w, 0.006, "band")
        z = V3(w[0], w[1], w[2] - 0.42)
        g.rod(w, z, 0.006, "iron")
        g.disc(z - V3(0, 0, 0.10), (0, 1, 0), 0.115, 0.035)
        g.disc(z - V3(0, 0, 0.10), (0, 1, 0), 0.025, 0.04, "steel", 0.003)
    P["gear"] = gear
    return P


def neck_push(P, s, c, axis, fingers, pole):
    P["hand"][s] = dict(pos=c, axis=nrm(axis), fingers=nrm(fingers), pole=pole, flat=True, clav=6, curl=(10, 12, 8))


@move("isometric-neck-exercise-front-and-back", 62, 6, pri=["neck"], cycle=22, zoom=1.0)
def _(u):
    go, near_ = keyed(u, [(0, 0, 1), (0.08, 0, 0), (0.36, 0, 0), (0.44, 0, 1), (0.54, 1, 1), (0.62, 1, 0), (0.90, 1, 0), (1, 0, 1)])
    P = body(chest=0, head=0)
    H = look(P)["head"]
    lift = math.sin(math.pi * go)
    for s in "LR":
        sx = SX[s]
        fr, bk = H + V3(sx * 0.045, -0.128 - 0.05 * near_, 0.095), H + V3(sx * 0.040, 0.122 + 0.05 * near_, 0.055)
        c = mix(fr, bk, go) + V3(sx * 0.17, 0, 0.08) * lift
        a = mix((0, 0, 1), (0, 0, 1), go)
        neck_push(P, s, c, V3(-sx * 0.2, 0, 1), V3(-sx, -0.05 + 0.1 * go, 0.35), (sx * 0.9, -0.6 + 0.5 * go, -0.7 + 1.0 * go))
    return P


@move("isometric-neck-exercise-sides", 14, 6, pri=["neck"], cycle=22)
def _(u):
    k = bump(u * 2) + bump(u * 2 - 1)
    s = "L" if u < 0.5 else "R"
    k = float(smooth(math.sqrt(k), 0.0, 0.75))
    P = body(chest=0, head=0)
    at = look(P)
    sx = SX[s]
    down = at["sho" + s] + V3(sx * 0.10, -0.06, -0.55)
    c = mix(down, at["head"] + V3(sx * 0.098, -0.01, 0.075), k) + V3(sx * 0.16, -0.10, 0) * math.sin(math.pi * k)
    neck_push(P, s, c, mix(FWD, V3(0, 0.55, 0.85), k), mix(DOWN, V3(sx * 0.05, -0.55, 0.85) * 1.0, k), (sx, 0.1, -0.35))
    P["hand"][s]["axis"] = nrm(mix(FWD, V3(0, -0.85, -0.55), k) + V3(0, 0, 0.001)) if False else P["hand"][s]["axis"]
    return P


# ------------------------------------------------------------------ peso do corpo e condicionamento
@move("handstand-push-ups", 120, 6)
def _(t):
    P = body((0, 1.0), 184, 180, 186)
    z = 0.048 + mix(0.500, 0.235, t)
    shift(P, "shoL", (None, 0.0, z))
    at = look(P)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.02, -0.10, 1)), fore=nrm(V3(-SX[s] * 0.02, -0.12, 1)), pole=(0, 1, 0), plantar=20)
        palms(P, s, SX[s] * 0.25, -0.06, 0.048, 10)
        P["hand"][s].update(pole=(SX[s] * 0.9, 0.75, 0.1), clav=18 - 4 * t)
    P["gear"] = lambda g, at: g.box((0, -0.27, 1.05), (0.7, 0.05, 2.1), mat="step", bevel=0.01)
    return P


@move("kneeling-arm-drill", 62, 8, cycle=14)
def _(u):
    w = math.cos(2 * math.pi * u)
    P = body((0.0, 0.50), 2, 4, 0)
    P["foot"] = dict(L=foot("L", 0.10, -0.40, 6), R=dict(pos=(-0.11, 0.415, 0.090), R=rx(164), pole=V3(0, -1, -0.45)))
    P["Rc"] = rx(4) @ rz(-5 * w)
    for s in "LR":
        a = 6 + SX[s] * w * 42
        P["hand"][s] = dict(up=nrm(down_fwd(a, SX[s], 0.14)), fore=nrm(down_fwd(a + 86 + 10 * SX[s] * w, SX[s], -0.12)), axis=nrm(neutral(down_fwd(a + 86))), curl=(55, 65, 40))
    P["gear"] = lambda g, at: mat_(-0.10, 0.62)(g)
    return P


@move("battling-ropes", 40, 14, cycle=12)
def _(u):
    P = body((0.12, 0.80), 24, 26, 6, feet={s: foot(s, 0.19, 0.0, 16) for s in "LR"})
    at = look(P)
    hs = {}
    for s in "LR":
        w = math.sin(2 * math.pi * u) * SX[s]
        hs[s] = at["sho" + s] + V3(SX[s] * 0.01, -0.36 - 0.06 * w, -0.27 + 0.20 * w)
        P["hand"][s] = dict(pos=hs[s], axis=nrm(V3(0, -0.45, 1)), pole=(SX[s] * 0.5, 1, -0.6), clav=0)

    def gear(g, at):
        end = V3(0, -3.3, 0.05)
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.10, h + a * 0.09, 0.022, "rope")
            p0 = h + a * 0.09 if False else h - a * 0.10
            pts = [h + a * 0.09, h - a * 0.10] if False else [h - a * 0.10]
            for i in range(1, 27):
                q = i / 26
                base = mix(p0, end + V3(SX[s] * 0.05, 0, 0), q)
                sag = (p0[2] - 0.05) * ((1 - q) ** 2.4 - (1 - q))
                env = math.sin(math.pi * min(1, q * 1.15)) * (1 - q) ** 0.4 if q < 0.87 else 0
                wave = 0.20 * env * SX[s] * math.sin(2 * math.pi * (u - q * 2.1) + 0.6)
                pts.append(V3(base[0], base[1], max(0.022, base[2] + sag * 0.75 + wave)))
            for a_, b_ in zip(pts, pts[1:]):
                g.rod(a_, b_, 0.021, "rope", fit=b_[1] > -2.2)
        g.beam((0, -3.3, 0), (0, -3.3, 0.35), 0.09, fit=False)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ bola medicinal
def behind_throw(u, jump, wall_y=1.55):
    """Do agachamento, lança a bola por cima da cabeça para trás; ela bate na parede e volta rolando."""
    tr, a, r, ft = keyed(u, [(0, (0.26, 0.60, 52, 56, 30), -6, 0.54, FLAT), (0.10, (0.26, 0.60, 52, 56, 30), -6, 0.54, FLAT), (0.24, (-0.02, 0.945, -6, -10, -8), 120, 0.54, (-0.02, 0, 22, -0.02, 0, 22)),
                             (0.31, (0.0, 0.955 + jump, -10, -18, -20), 196, 0.54, (-0.02, jump, 30, -0.02, jump, 30)), (0.42, (0.0, 0.92, -2, -4, -8), 176, 0.54, FLAT), (0.56, STAND, 60, 0.54, FLAT),
                             (0.80, (0.26, 0.60, 52, 56, 30), 0, 0.50, FLAT), (1, (0.26, 0.60, 52, 56, 30), -6, 0.54, FLAT)])
    P = stance(tr, ft, 0.24, 18)
    at = look(P)
    sh = (at["shoL"] + at["shoR"]) / 2
    q = math.radians(a)
    m = sh + V3(0, -math.sin(q), -math.cos(q)) * r
    free = 0.31 < u < 0.90
    if a > 95:
        ball_overhead(P, m, 180 - a if a > 180 else (a - 180) * 0.9)
    else:
        hold_ball(P, m, 0.02 if free else 0.0)
        for s in "LR":
            P["hand"][s]["fingers"] = nrm(V3(-SX[s] * 0.25, -math.sin(q), -math.cos(q)))
            P["hand"][s]["axis"] = nrm(V3(0, -math.cos(q), math.sin(q)))
    go, hit, base = V3(0, 0.14, 1.93 + jump), V3(0, wall_y - BALL_R, 1.75), V3(0, -0.02, BALL_R)
    if not free:
        c = m
    else:
        k = (u - 0.31) / 0.59
        if k < 0.26:
            e = k / 0.26
            c = mix(go, hit, e) + V3(0, 0, 0.9 * e * (1 - e))
        elif k < 0.50:
            e = (k - 0.26) / 0.24
            c = V3(0, hit[1] - 0.28 * e, hit[2] - (hit[2] - BALL_R) * e * e)
        else:
            e = float(smooth((k - 0.50) / 0.50, 0, 1))
            c = mix(V3(0, hit[1] - 0.28, BALL_R), V3(0, m[1], max(BALL_R, m[2])) if k > 0.9 else base, e)
    return with_ball(P, c, wall(wall_y + 0.06))


@move("backward-medicine-ball-throw", 96, 6, cycle=26)
def _(u):
    return behind_throw(u, 0.0)


@move("medicine-ball-scoop-throw", 96, 6, cycle=26)
def _(u):
    return behind_throw(u, 0.10)


@move("standing-two-arm-overhead-throw", 82, 6, cycle=22)
def _(u):
    a, lean, d = keyed(u, [(0, 125, 0, 0), (0.24, 216, -15, 0.05), (0.31, 216, -15, 0.05), (0.44, 112, 24, 0.02), (0.60, 100, 22, 0.02), (0.80, 118, 0, 0), (1.0, 125, 0, 0)])
    P = body((-0.0045 * lean, 0.915 - d), lean * 0.7, lean, lean * 0.3, feet={s: foot(s, 0.17, -0.02, 12, 12 * max(0, lean) / 24) for s in "LR"})
    at = look(P)
    sh = (at["shoL"] + at["shoR"]) / 2
    r = math.radians(a)
    m = sh + V3(0, -math.sin(r) * 0.46, -math.cos(r) * 0.46)
    hit, go = V3(0, -1.75 + BALL_R, 1.45), sh + V3(0, -0.43, 0.17)
    c = m
    if 0.42 < u < 0.76:
        q = (u - 0.42) / 0.34
        c = mix(go, hit, q * 2.2) if q < 1 / 2.2 else mix(hit, m, (q - 1 / 2.2) / (1 - 1 / 2.2)) + V3(0, 0, 0.10 * math.sin(math.pi * (q - 0.45) / 0.55))
    ball_overhead(P, m, a - 180 if a > 180 else (a - 180) * 0.9)
    for s in "LR":
        P["hand"][s]["pole"] = (SX[s] * 0.7, -0.6, 0.5 if a > 170 else -0.3)
    return with_ball(P, c, wall(-1.75))


@move("return-push-from-stance", 74, 8, cycle=22)
def _(u):
    tr, arms, ft = keyed(u, [(0, (0.20, 0.66, 40, 44, 6), 0.1, (-0.20, 0, 0, 0.20, 0, 28)), (0.12, (0.20, 0.66, 40, 44, 6), 0.1, (-0.20, 0, 0, 0.20, 0, 28)), (0.30, (0.06, 0.80, 20, 20, 2), 0.75, (-0.20, 0, 0, 0.20, 0, 28)),
                             (0.40, (0.08, 0.80, 18, 18, 2), 0.0, (-0.20, 0, 0, 0.20, 0, 28)), (0.52, (-0.06, 0.85, 14, 14, 2), 1.0, (-0.20, 0, 0, 0.20, 0, 44)), (0.70, (-0.04, 0.84, 16, 16, 2), 0.7, (-0.20, 0, 0, 0.20, 0, 40)),
                             (1, (0.20, 0.66, 40, 44, 6), 0.1, (-0.20, 0, 0, 0.20, 0, 28))])
    P = stance(tr, ft, 0.17, 14)
    at = look(P)
    sh = (at["shoL"] + at["shoR"]) / 2
    near_, far = sh + V3(0, -0.24, -0.14), sh + V3(0, -0.51, -0.05)
    hands = mix(near_, far, arms)
    hit = V3(0, -1.85 + BALL_R, 1.10)
    if u < 0.30:
        c = mix(hit, hands, u / 0.30)
    elif u < 0.52:
        c = hands
    else:
        q = min(1.0, (u - 0.52) / 0.28)
        c = mix(sh + V3(0, -0.51, -0.05), hit, q)
    hold_ball(P, hands, 0.03 if u < 0.27 or u > 0.54 else 0.0)
    return with_ball(P, c, wall(-1.85))


# ------------------------------------------------------------------ levantamento turco
def blend(poses, u):
    """Interpola posturas completas (tronco por matrizes, pés e mãos por pontos)."""
    i = max(k for k in range(len(poses) - 1) if poses[k][0] <= u)
    a, b = poses[i], poses[i + 1]
    k = (u - a[0]) / (b[0] - a[0])
    k = k * k * (3 - 2 * k)
    A, B = a[1], b[1]
    P = free_body(mix(A["hip"], B["hip"], k), lerp_r(A["Rp"], B["Rp"], k), lerp_r(A["Rc"], B["Rc"], k), lerp_r(A["Rh"], B["Rh"], k))
    for s in "LR":
        fa, fb = A["f" + s], B["f" + s]
        far_ = np.linalg.norm(np.asarray(fa[0], float) - np.asarray(fb[0], float))
        P["foot"][s] = dict(pos=mix(fa[0], fb[0], k) + V3(0, 0, min(0.10, far_ * 0.25)) * math.sin(math.pi * k), R=lerp_r(fa[1], fb[1], k), pole=nrm(mix(fa[2], fb[2], k)))
    ha, hb = A["free"], B["free"]
    P["hand"]["R"] = dict(pos=mix(ha[0], hb[0], k) + V3(0, 0, 0.05 * math.sin(math.pi * k) * (np.linalg.norm(np.asarray(ha[0], float) - np.asarray(hb[0], float)) > 0.08)),
                          axis=nrm(mix(ha[1], hb[1], k)), fingers=nrm(mix(ha[2], hb[2], k)), pole=nrm(mix(ha[3], hb[3], k)), flat=True, clav=2)
    sh = look(P)["shoL"]
    P["hand"]["L"] = dict(pos=sh + V3(0.0, 0.0, 0.585), axis=nrm(mix(A["grip"], B["grip"], k)), pole=(1, 0.2, -0.3), clav=float(mix(A["clav"], B["clav"], k)))
    return with_kb(P, "L", 1.0, lambda g, at: mat_(-0.85, 0.75)(g))


def tgu(u, squat_style):
    flat_foot = lambda x, y, yaw=8: (V3(x, y, 0.090) + V3(0, 0, 0), rz(yaw * (1 if x > 0 else -1)))
    ln = lambda *v: nrm(V3(*v))
    lie = rx(-90)
    fl = (*flat_foot(0.17, -0.42), ln(0.15, -0.3, 1))
    straight = ((-0.22, -0.83, 0.085), rz(-10) @ rx(-70), ln(-0.1, -0.1, 1))
    palm_down = (V3(0.4, -1, 0), V3(-1, -0.4, 0))
    base = dict(hip=(0, 0.0, 0.135), Rp=lie, Rc=lie, Rh=rx(-86), fL=fl, fR=straight, free=((-0.66, 0.36, 0.045), ln(0, 1, 0.01), ln(-1, -0.1, 0), ln(0, 1, 0.3)), grip=ln(-0.5, 0.85, 0), clav=0)
    sit_R = ry(-14) @ rx(-22) @ rz(12)
    sit = dict(hip=(0, 0.02, 0.135), Rp=rx(-34), Rc=sit_R, Rh=rx(-34), fL=fl, fR=straight, free=((-0.40, 0.25, 0.045), ln(0.3, 1, 0), ln(-1, 0.5, 0), ln(-0.3, 1, 0.1)), grip=ln(-0.6, 0.8, 0), clav=18)
    half = dict(sit, hip=(0, 0.03, 0.145), Rp=rx(-62), Rc=rx(-50) @ ry(-26), Rh=rx(-50), free=((-0.50, 0.30, 0.045), ln(0.2, 1, 0), ln(-1, 0.3, 0), ln(-0.3, 1, 0.1)), clav=10)
    out = [(0, base), (0.05, base), (0.17, half), (0.27, sit)]
    if squat_style:
        fr = (*flat_foot(-0.17, -0.40), ln(-0.35, -0.6, 0.6))
        fl2 = (*flat_foot(0.17, -0.40), ln(0.35, -0.6, 0.6))
        tuck = dict(sit, hip=(0, -0.04, 0.17), Rp=rx(10) @ ry(-10), Rc=ry(-26) @ rx(2), Rh=rx(-14), fL=fl2, fR=fr, free=((-0.36, 0.14, 0.045), ln(0.3, 1, 0), ln(-1, 0.5, 0), ln(-0.3, 1, 0.2)))
        deep = dict(tuck, hip=(0, -0.16, 0.36), Rp=rx(26), Rc=rx(16), Rh=rx(-14), free=((-0.42, -0.62, 0.72), ln(0.6, 0, 0.5), ln(-0.2, -1, 0), ln(-0.5, 0.4, -0.6)))
        up_ = dict(deep, hip=(0, -0.38, 0.922), Rp=rx(0), Rc=rx(0), Rh=rx(-6), free=((-0.40, -0.42, 0.92), ln(0, -1, 0), ln(-0.2, -0.1, -1), ln(-0.5, 1, 0)), clav=20)
        out += [(0.42, tuck), (0.55, deep), (0.72, up_), (1.0, up_)]
    else:
        toe = rx(150)
        fr = ((-0.13, 0.36, 0.115), toe, ln(0, -1, -0.4))
        fl2 = (*flat_foot(0.13, -0.42), ln(0.1, -1, 0.3))
        sweep = dict(sit, hip=(-0.04, 0.0, 0.33), Rp=ry(-26) @ rx(12), Rc=ry(-46) @ rx(8), Rh=rx(-10), fL=fl2, fR=((-0.16, 0.42, 0.115), toe, ln(-0.8, -0.7, 0.1)),
                     free=((-0.58, 0.12, 0.045), ln(0.3, 1, 0), ln(-1, 0.4, 0), ln(-0.4, 1, 0.1)))
        bridge = dict(sweep, hip=(-0.02, 0.0, 0.31), Rp=ry(-18) @ rx(-14), Rc=ry(-34) @ rx(-14), fR=((-0.24, -0.12, 0.13), rz(-50) @ rx(40), ln(-1, -0.2, 0.7)), free=((-0.52, 0.16, 0.045), ln(0.3, 1, 0), ln(-1, 0.4, 0), ln(-0.4, 1, 0.1)))
        kneel = dict(sweep, hip=(0, -0.05, 0.50), Rp=rx(2), Rc=rx(0), Rh=rx(-10), fR=fr, free=((-0.40, -0.10, 0.52), ln(0, -1, 0), ln(-0.2, -0.1, -1), ln(-0.5, 1, 0)), clav=20)
        up_ = dict(kneel, hip=(0, -0.38, 0.922), Rh=rx(-6), fL=(*flat_foot(0.13, -0.40), ln(0.1, -1, 0)), fR=(*flat_foot(-0.13, -0.40), ln(-0.1, -1, 0)), free=((-0.40, -0.42, 0.92), ln(0, -1, 0), ln(-0.2, -0.1, -1), ln(-0.5, 1, 0)))
        out += [(0.36, bridge), (0.46, sweep), (0.58, kneel), (0.76, up_), (1.0, up_)]
    return blend(out, u)


@move("kettlebell-turkish-get-up-lunge-style", 34, 12, frames=20)
def _(t):
    return tgu(t, False)


@move("kettlebell-turkish-get-up-squat-style", 34, 12, frames=20)
def _(t):
    return tgu(t, True)
