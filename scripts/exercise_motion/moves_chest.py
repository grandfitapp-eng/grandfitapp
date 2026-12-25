"""Peito: variações que completam o grupo. Usa os blocos de `moves.py` e `moves_featured.py`."""

TO_FEET = lambda s: V3(-SX[s], 0, 0)  # palmas para os pés (pegada de barra)
FACING = lambda s: V3(0, 1, 0)  # palmas uma para a outra, deitado
flat_bench = lambda g: g.bench(-0.12, 1.02)
incline_bench = lambda g: g.bench(-0.25, 0.08, 0.46, back=(35, 0.80))


# ------------------------------------------------------------------ supino com barra
def bar_press(P, low, high, t, bench, pole=None, gear=None):
    press_hands(P, look(P), low, high, t, pole=pole or (lambda s: V3(SX[s], -0.6, -0.7)))
    P["gear"] = lambda g, at: (bench(g, at), g.barbell(grips(at)), gear and gear(g, at))
    return P


on_flat = lambda g, at: flat_bench(g)
on_incline = lambda g, at: incline_bench(g)


def smith(g, at):
    """Guias verticais da barra."""
    y = grips(at)[1]
    for sx in (-1, 1):
        g.rod((sx * 0.60, y, 0.05), (sx * 0.60, y, 1.95), 0.016, fit=False)
        g.disc((sx * 0.60, y, grips(at)[2]), UP, 0.032, 0.09, "iron", 0.006)
        g.beam((sx * 0.60, y + 0.10, 0.03), (sx * 0.60, y + 0.10, 1.98), 0.05, fit=False)
        g.box((sx * 0.60, y, 0.025), (0.08, 1.0, 0.05), mat="frame")
        g.beam((sx * 0.60, y - 0.03, 1.95), (sx * 0.60, y + 0.12, 1.95), 0.045, fit=False)
    g.beam((-0.60, y + 0.10, 1.95), (0.60, y + 0.10, 1.95), 0.05, fit=False)


@move("wide-grip-barbell-bench-press", 60, 20)
def _(t):
    return bar_press(supine(), (0.29, -0.13, 0.17), (0.29, -0.01, 0.485), t, on_flat)


@move("neck-press", 60, 20)
def _(t):
    return bar_press(supine(), (0.23, 0.04, 0.215), (0.21, 0.04, 0.545), t, on_flat, lambda s: V3(SX[s], -0.05, -0.8))


@move("barbell-guillotine-bench-press", 48, 22)
def _(t):
    return bar_press(supine(), (0.25, 0.0, 0.205), (0.23, 0.0, 0.535), t, on_flat, lambda s: V3(SX[s], -0.2, -0.8))


@move("smith-machine-bench-press", 40, 18)
def _(t):
    return bar_press(supine(), (0.25, -0.10, 0.17), (0.25, -0.10, 0.515), t, on_flat, gear=smith)


@move("smith-machine-incline-bench-press", 40, 14)
def _(t):
    return bar_press(incline_body(), (0.23, -0.16, 0.10), (0.23, -0.16, 0.515), t, on_incline, lambda s: V3(SX[s], -0.2, -0.9), smith)


def decline_bar(t, x, y0, y1, gear=None):
    P = decline_body()
    high = math.sqrt(0.566 ** 2 - x * x - y1 * y1)
    return bar_press(P, (x, y0, 0.14), (x, y1, high), t, lambda g, at: decline_bench(g, P, at), gear=gear)


@move("wide-grip-decline-barbell-bench-press", 62, 16)
def _(t):
    return decline_bar(t, 0.29, -0.15, -0.02)


@move("decline-smith-press", 40, 18)
def _(t):
    return decline_bar(t, 0.29, -0.12, -0.12, smith)


@move("smith-machine-decline-press", 40, 18)
def _(t):
    return decline_bar(t, 0.20, -0.12, -0.12, smith)


# ------------------------------------------------------------------ barra e halter por cima da cabeça
def overhead_arc(P, s, b, r, x, axis, **kw):
    """Braço no plano do corpo: 0° aponta para os pés, 90° para o teto e 180° para trás da cabeça."""
    b = math.radians(b)
    sh = look(P)["sho" + s]
    y = math.sqrt(r * r - x * x)
    P["hand"][s] = dict(pos=sh + V3(SX[s] * x, -y * math.cos(b), y * math.sin(b)), axis=axis, **kw)


@move("front-raise-and-pullover", 74, 16)
def _(t):
    P = supine()
    for s in "LR":
        overhead_arc(P, s, 24 + 148 * t, 0.55, 0.05, TO_FEET(s), pole=(SX[s], 0.0, -0.3))
    P["gear"] = lambda g, at: (flat_bench(g), g.barbell(grips(at), length=1.3, plate=0.10))
    return P


@move("wide-grip-decline-barbell-pullover", 74, 16)
def _(t):
    P = decline_body()
    for s in "LR":
        overhead_arc(P, s, 88 + 84 * t, 0.555, 0.26, TO_FEET(s), pole=(SX[s], 0.0, -0.3))
    P["gear"] = lambda g, at: (decline_bench(g, P, at), g.barbell(grips(at), length=1.5, plate=0.12))
    return P


def cross_bench_pullover(t, r, end):
    """Só os ombros no banco, atravessado; o halter fica preso pela anilha de cima."""
    P = body((0, 0.3), -72, -85, -84)
    P["foot"] = {s: foot(s, 0.17, -0.62, 12, pole=V3(SX[s] * 0.25, -0.2, 1)) for s in "LR"}
    at = shift(P, "chest", (None, 0.17, 0.555))
    b = math.radians(84 + end * t)
    m = (at["shoL"] + at["shoR"]) / 2 + V3(0, -math.cos(b), math.sin(b)) * r
    hang_ = nrm(mix((0, math.cos(b), -math.sin(b)), DOWN, 0.55))
    for s in "LR":
        P["hand"][s] = dict(pos=m + V3(SX[s] * 0.035, 0, 0), axis=nrm(np.cross(hang_, V3(1, 0, 0)) * -1 + V3(-SX[s] * 0.5, 0, 0)),
                            pole=(SX[s], 0.0, 0.35), curl=(24, 30, 18))

    def gear(g, at):
        g.box((0, 0.23, 0.42), (1.05, 0.29, 0.08), bevel=0.025)
        for sx in (-0.38, 0.38):
            g.beam((sx, 0.23, 0.03), (sx, 0.23, 0.38), 0.05)
            g.box((sx, 0.23, 0.02), (0.06, 0.42, 0.04), mat="frame")
        g.dumbbell(grips(at) + hang_ * 0.075, hang_)
    P["gear"] = gear
    return P


@move("straight-arm-dumbbell-pullover", 66, 14)
def _(t):
    return cross_bench_pullover(t, 0.545, 92)


@move("bent-arm-dumbbell-pullover", 66, 14)
def _(t):
    return cross_bench_pullover(t, 0.43, 100)


# ------------------------------------------------------------------ halteres
def pair_press(P, low, high, t, bench, axis=TO_FEET, pole=lambda s: V3(SX[s], -0.6, -0.7)):
    press_hands(P, look(P), low, high, t, axis, pole)
    P["gear"] = lambda g, at: (bench(g, at), dumbbells(g, at))
    return P


@move("dumbbell-bench-press-with-neutral-grip", 52, 20)
def _(t):
    return pair_press(supine(), (0.09, -0.17, 0.14), (0.02, -0.02, 0.575), t, on_flat, FACING, lambda s: V3(SX[s] * 0.35, -1, -0.8))


@move("hammer-grip-incline-db-bench-press", 52, 12)
def _(t):
    return pair_press(incline_body(), (0.10, -0.25, 0.01), (0.02, -0.06, 0.53), t, on_incline, lambda s: V3(0, 0.45, 0.9),
                      lambda s: V3(SX[s] * 0.35, -0.3, -1))


@move("incline-dumbbell-bench-with-palms-facing-in", 44, 14)
def _(t):
    return pair_press(incline_body(), (0.27, -0.16, 0.10), (0.0, -0.07, 0.53), t, on_incline, lambda s: V3(0, 0.45, 0.9),
                      lambda s: V3(SX[s], 0.25, -0.75))


@move("decline-dumbbell-bench-press", 60, 16)
def _(t):
    P = decline_body()
    return pair_press(P, (0.24, -0.15, 0.14), (0.02, -0.03, 0.57), t, lambda g, at: decline_bench(g, P, at))


@move("decline-dumbbell-flyes", 42, 22)
def _(t):
    P = decline_body()
    P = fly(t, P, None)
    P["gear"] = lambda g, at: (decline_bench(g, P, at), dumbbells(g, at))
    return P


def free_hand(P, at, s="R"):
    """Mão livre descansando sobre o abdômen."""
    P["hand"][s] = dict(pos=at["hip"] + P["Rc"] @ V3(SX[s] * 0.075, -0.150, 0.20), axis=P["Rc"] @ UP, fingers=(-SX[s], 0, -0.1),
                        pole=(SX[s], -0.2, -0.3), flat=True, clav=0)


@move("one-arm-dumbbell-bench-press", 56, 20)
def _(t):
    P = supine()
    at = look(P)
    press_hands(P, at, (0.24, -0.13, 0.17), (0.03, -0.02, 0.57), t)
    free_hand(P, at)
    P["gear"] = lambda g, at: (flat_bench(g), g.dumbbell(at["gripL"], at["axisL"]))
    return P


@move("one-arm-flat-bench-dumbbell-flye", 40, 24)
def _(t):
    P = fly(t, supine(), flat_bench)
    at = look(P)
    P["hand"]["R"] = dict(pos=(-0.165, at["shoR"][1] - 0.40, 0.405), axis=FWD, fingers=V3(0.25, 0, -1), pole=(-1, 0, 0.1), clav=0)
    P["gear"] = lambda g, at: (flat_bench(g), g.dumbbell(at["gripL"], at["axisL"]))
    return P


@move("around-the-worlds", 40, 30)
def _(t):
    P = supine()
    at = look(P)
    a = math.radians(13 + 154 * t)
    for s in "LR":
        sx = SX[s]
        P["hand"][s] = dict(pos=at["sho" + s] + V3(sx * math.sin(a), -math.cos(a), 0.10) * 0.55, axis=(sx * math.cos(a), math.sin(a), 0),
                            pole=(sx * math.cos(a), math.sin(a), -0.5) if a < 1.9 else (sx, 0, -0.4))
    P["gear"] = lambda g, at: (flat_bench(g), dumbbells(g, at))
    return P


@move("incline-dumbbell-flyes-with-a-twist", 36, 16)
def _(t):
    P = fly(t, incline_body(), incline_bench)
    k = smooth(t, 0.0, 0.75) * math.pi / 2
    for s in "LR":
        P["hand"][s]["axis"] = nrm(V3(SX[s], 0, 0) * math.cos(k) + P["Rc"] @ UP * math.sin(k))
    return P


# ------------------------------------------------------------------ polias
def handle(g, at, s, target, fit=False):
    """Alça de polia presa ao cabo."""
    h, a = at["grip" + s], at["axis" + s]
    tip = h + nrm(np.asarray(target, float) - h) * 0.12
    g.rod(h - a * 0.06, h + a * 0.06, 0.016, "iron")
    for k in (-1, 1):
        g.rod(h + a * 0.06 * k, tip, 0.006, "iron")
    g.cable(tip, target, fit=fit)


def side_posts(g, y, z, x=1.05, top=2.0):
    """Duas colunas de polia, uma de cada lado."""
    for sx in (-1, 1):
        for k in (-0.13, 0.13):
            g.beam((sx * (x + 0.13), y + k, 0), (sx * (x + 0.13), y + k, top), 0.05, fit=False)
        g.disc((sx * x, y, z), (0, 1, 0), 0.05, 0.03, "iron", 0.004)
        g.beam((sx * x, y, z), (sx * (x + 0.13), y, z), 0.04, fit=False)
        for i in range(9):
            g.box((sx * (x + 0.13), y, 0.10 + i * 0.05), (0.12, 0.2, 0.044), mat="iron", bevel=0.005, fit=False)
        g.box((sx * (x + 0.13), y, 0.02), (0.2, 0.5, 0.04), mat="frame", fit=False)


def cable_fly(t, P, bench, z=0.28):
    P = fly(t, P, bench)
    y = look(P)["shoL"][1]

    def gear(g, at):
        bench(g)
        side_posts(g, y, z)
        for s in "LR":
            handle(g, at, s, V3(SX[s] * 1.05, y, z))
    P["gear"] = gear
    return P


@move("flat-bench-cable-flyes", 30, 22)
def _(t):
    return cable_fly(t, supine(), flat_bench)


@move("incline-cable-flye", 28, 14)
def _(t):
    return cable_fly(t, incline_body(), incline_bench)


@move("incline-cable-chest-press", 46, 12)
def _(t):
    P = body((0, 0.56), -44, -42, -36)
    P["foot"] = {s: foot(s, 0.22, -0.46, 16, pole=V3(SX[s] * 0.35, -0.7, 1)) for s in "LR"}
    press_hands(P, look(P), (0.20, -0.22, 0.02), (-0.04, -0.36, 0.44), t, pole=lambda s: V3(SX[s], 0.2, -0.8))

    def gear(g, at):
        g.bench(-0.25, 0.08, 0.46, back=(48, 0.78))
        g.beam((-0.62, 0.92, 1.75), (0.62, 0.92, 1.75), 0.05)
        for s in "LR":
            sx = SX[s]
            pul = V3(sx * 0.55, 0.80, 0.55)
            g.beam((sx * 0.62, 0.92, 0.0), (sx * 0.62, 0.92, 1.75), 0.05)
            g.beam(pul, (sx * 0.62, 0.92, 0.55), 0.04)
            g.disc(pul, (1, 0, 0), 0.045, 0.03, "iron", 0.004)
            handle(g, at, s, pul)
        for i in range(9):
            g.box((0, 0.94, 0.10 + i * 0.05), (0.24, 0.12, 0.044), mat="iron", bevel=0.005)
        g.box((0, 0.92, 0.02), (1.3, 0.3, 0.04), mat="frame")
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ máquinas sentadas
def lever_press(t, hip, low, high, piv, lean=-12, pole=(1, 0.4, -0.45), plates=True):
    P = body(hip, lean, lean + 2, lean + 8)
    P["foot"] = {s: foot(s, 0.17, hip[0] - 0.43, 14) for s in "LR"}
    at = look(P)
    for s in "LR":
        r = mix(low, high, t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=(-SX[s], 0, 0), pole=(SX[s] * pole[0], pole[1], pole[2]), clav=-3,
                            prot=-8 + 10 * t)

    def gear(g, at):
        seat_machine(g, hip, lean + 1, 0.80)
        for s in "LR":
            sx = SX[s]
            h = at["grip" + s]
            out = h + V3(sx * 0.12, 0, 0)
            p = V3(sx * 0.42, piv[0], piv[1])
            g.rod(h - V3(sx * 0.06, 0, 0), out, 0.017, "iron")
            elbow = V3(sx * 0.42, *(mix(p, out, 0.62) + nrm(V3(0, 0.35, 1)) * 0.12)[1:])
            g.beam(p, elbow, 0.05)
            g.beam(elbow, out, 0.045)
            g.beam(p, (sx * 0.42, max(piv[0], 0.50), 0.03), 0.06)
            g.disc(p, (1, 0, 0), 0.05, 0.08, "frame", 0.006)
            if plates:
                g.disc(mix(p, elbow, 0.55) + V3(sx * 0.06, 0, 0), (1, 0, 0), 0.14, 0.04)
            g.box((sx * 0.42, max(piv[0], 0.50) - 0.12, 0.025), (0.07, 0.6, 0.05), mat="frame")
        g.beam((-0.42, *piv), (0.42, *piv), 0.055)
        g.beam((-0.42, max(piv[0], 0.50), 0.05), (0.42, max(piv[0], 0.50), 0.05), 0.05)
    P["gear"] = gear
    return P


@move("leverage-decline-chest-press", 48, 12)
def _(t):
    return lever_press(t, (0.25, 0.62), (0.12, -0.16, -0.20), (0.03, -0.47, -0.32), (0.42, 1.68), pole=(0.7, 0.8, 0.1))


@move("leverage-incline-chest-press", 48, 12)
def _(t):
    return lever_press(t, (0.25, 0.62), (0.13, -0.16, 0.03), (0.02, -0.38, 0.42), (0.66, 1.42), lean=-28, pole=(0.8, 0.1, -0.8))


@move("machine-bench-press", 46, 12)
def _(t):
    hip = (0.25, 0.62)
    P = lever_press(t, hip, (0.20, -0.19, -0.03), (0.06, -0.565, -0.03), (0.30, 1.78), lean=-9, pole=(1, 0.3, 0.05), plates=False)
    base = P["gear"]

    def gear(g, at):
        base(g, at)
        g.tower(0, 0.62, 1.75, -1)
        g.disc((0, -0.40, 0.13), (1, 0, 0), 0.022, 0.40, "pad", 0.006)
        g.beam((0, -0.40, 0.12), (0, 0.10, 0.06), 0.04)
    P["gear"] = gear
    return P


@move("cable-chest-press", 46, 12)
def _(t):
    hip = (0.25, 0.62)
    P = body(hip, -9, -7, -2)
    P["foot"] = {s: foot(s, 0.17, -0.18, 14) for s in "LR"}
    at = look(P)
    for s in "LR":
        r = mix((0.19, -0.18, -0.12), (-0.05, -0.565, -0.05), t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=(-SX[s], 0, 0), pole=(SX[s], 0.4, -0.4), clav=-3, prot=-8 + 12 * t)

    def gear(g, at):
        seat_machine(g, hip, -8, 0.80)
        g.tower(0, 0.70, 1.75, -1)
        g.beam((-0.55, 0.62, 1.10), (0.55, 0.62, 1.10), 0.05)
        for s in "LR":
            pul = V3(SX[s] * 0.52, 0.56, 1.10)
            g.disc(pul, UP, 0.045, 0.03, "iron", 0.004)
            handle(g, at, s, pul, True)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ elástico e correntes
@move("bench-press-with-bands", 60, 18)
def _(t):
    P = supine()
    press_hands(P, look(P), (0.20, -0.12, 0.17), (0.07, 0.0, 0.565), t)

    def gear(g, at):
        flat_bench(g)
        foot_ = V3(0, 0.90, 0.055)
        for s in "LR":
            h = at["grip" + s]
            g.rod(h - at["axis" + s] * 0.065, h + at["axis" + s] * 0.065, 0.017, "iron")
            for k in (-1, 1):
                g.rod(h + at["axis" + s] * 0.06 * k, foot_ + V3(SX[s] * 0.12, 0, 0), 0.007, "band")
        g.rod(foot_ - V3(0.12, 0, 0), foot_ + V3(0.12, 0, 0), 0.008, "band")
    P["gear"] = gear
    return P


def chain(g, top, r=0.013):
    """Corrente que desce até o chão e se acumula nele."""
    n = int((top[2] - 0.02) / 0.042)
    for i in range(n):
        g.box(top - V3(0, 0, 0.021 + 0.042 * i), (0.034, 0.012, 0.056) if i % 2 else (0.012, 0.034, 0.056), mat="steel", bevel=0.005)
    for k in range(4):
        g.box((top[0] + 0.045 * math.cos(k * 1.9), top[1] + 0.045 * math.sin(k * 1.9), 0.012), (0.056, 0.03, 0.022), rz(k * 70), "steel", 0.005)


@move("chain-press", 58, 18)
def _(t):
    P = supine()
    press_hands(P, look(P), (0.24, -0.13, 0.17), (0.05, -0.02, 0.565), t)

    def gear(g, at):
        flat_bench(g)
        for s in "LR":
            h, a = at["grip" + s], at["axis" + s]
            g.rod(h - a * 0.06, h + a * 0.06, 0.016, "iron")
            tip = h - a * 0.0 + V3(SX[s] * 0.085, 0, -0.03)
            for k in (-1, 1):
                g.rod(h + a * 0.06 * k, tip, 0.006, "iron")
            chain(g, tip)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ supino no chão com kettlebell
def floor_supine(legs="bent"):
    P = body((0, 0.105), -89, -90, -87)
    P["foot"] = {s: foot(s, 0.17, -0.52, 12, pole=V3(SX[s] * 0.25, -0.3, 1)) for s in "LR"}
    return P


def on_forearm(g, at, s):
    g.kettlebell(at["grip" + s], at["axis" + s], nrm(at["wrist" + s] - at["grip" + s]) * 0.2 + nrm(at["elbow" + s] - at["wrist" + s]) * 0.35
                 + nrm(np.cross(at["axis" + s], at["elbow" + s] - at["wrist" + s])) * -SX[s] * 0.9)


FLOOR_LOW, FLOOR_HIGH = (0.23, -0.13, 0.245), (0.02, -0.02, 0.57)


def arm_out(P, at, s="R"):
    """Braço livre aberto no chão, para dar apoio."""
    sh = at["sho" + s]
    P["hand"][s] = dict(pos=(SX[s] * (abs(sh[0]) + 0.50), sh[1] - 0.20, 0.028), axis=(0, 1, 0), fingers=(SX[s], -0.3, 0), pole=(0, 1, 0.3), flat=True, clav=0)


def kb_press(t, P, high=FLOOR_HIGH, turn=1.0, low=FLOOR_LOW):
    at = look(P)
    a = nrm(mix(V3(0, 1, 0), V3(-1, 0, 0), (1 - t) * turn))
    press_hands(P, at, low, high, t, axis=lambda s: a, pole=lambda s: V3(SX[s] * 0.8, -0.6, -0.9))
    arm_out(P, at)
    P["gear"] = lambda g, at: on_forearm(g, at, "L")
    return P


@move("one-arm-kettlebell-floor-press", 58, 20)
def _(t):
    return kb_press(t, floor_supine())


@move("leg-over-floor-press", 58, 24)
def _(t):
    P = floor_supine()
    P["foot"]["R"] = dict(up=nrm(V3(-0.06, -1, -0.03)), fore=nrm(V3(-0.02, -1, -0.02)), plantar=22, pole=UP)
    P["foot"]["L"] = dict(up=nrm(V3(-0.42, -1, 0.42)), fore=nrm(V3(-0.42, -1, -0.50)), plantar=14)
    return kb_press(t, P, turn=0.0)


@move("extended-range-one-arm-kettlebell-floor-press", 34, 30)
def _(t):
    P = floor_supine()
    P["Rp"] = P["Rp"] @ rz(-42)
    P["Rc"] = P["Rc"] @ rz(-8 - 10 * (1 - t))
    P["p"] = P["p"] + V3(0, 0, 0.055)
    P["foot"]["R"] = dict(up=nrm(V3(-0.02, -1, -0.03)), fore=nrm(V3(-0.02, -1, -0.02)), plantar=22, pole=UP)
    P["foot"]["L"] = dict(up=nrm(V3(-0.80, -0.48, 0.10)), fore=nrm(V3(0.35, -1, -0.30)), plantar=16)
    return kb_press(t, P, high=(-0.14, -0.02, 0.555), low=(0.23, -0.13, 0.20))


@move("alternating-floor-press", 52, 22, cycle=16)
def _(u):
    P = floor_supine()
    at = look(P)
    for s, k in (("L", bump(u * 2)), ("R", bump(u * 2 - 1))):
        r = mix(FLOOR_HIGH, FLOOR_LOW, k)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=nrm(mix(V3(-SX[s], 0, 0), V3(0, 1, 0), k * 0.9)),
                            pole=(SX[s] * 0.8, -0.6, -0.9), clav=-4, prot=-8)
    P["gear"] = lambda g, at: [on_forearm(g, at, s) for s in "LR"]
    return P


# ------------------------------------------------------------------ flexões
def bisect(f, a, b):
    """Raiz de `f` entre a e b, com f crescente."""
    for _ in range(26):
        m = (a + b) / 2
        a, b = (m, b) if f(m) < 0 else (a, m)
    return (a + b) / 2


class Plank:
    """Prancha apoiada nas mãos e na ponta dos pés; pés e mãos podem estar em alturas diferentes."""

    def __init__(self, hand_z=0.048, foot_z=0.0, x=0.27, lean=0.5, ball=0.90, feet=0.09, reach=0.538):
        foot_z += 0.018  # a ponta do pé apoia sem afundar
        self.foot_z, self.ball, self.feet, heel = foot_z, ball, feet, 76.0
        self.top = math.sqrt(reach ** 2 - (x - SHO[0]) ** 2)
        for _ in range(4):
            self.heel = heel
            f = foot("L", feet, ball, 8, heel, foot_z)
            self.ank = V3(0, f["pos"][1], f["pos"][2])
            self.phi0 = bisect(lambda p: self.sho(p)[2] - hand_z - self.top * math.cos(math.radians(max(0, p) * lean)), -45, 70)
            heel = 76 - max(0, self.phi0 - 17) * 0.8
        a = math.radians(max(0, self.phi0) * lean)
        self.hand = V3(0, self.sho(self.phi0)[1] - self.top * math.sin(a), hand_z)

    def sho(self, phi):
        return self.ank + rx(90 - phi) @ V3(0, SHO[1] - ANK[1], SHO[2] - ANK[2])

    def near(self, d):
        """Inclinação que deixa os ombros a `d` das mãos."""
        return bisect(lambda p: np.linalg.norm(self.sho(p) - self.hand) - d, self.phi0 - 40, self.phi0 + 6)

    def height(self, h):
        return bisect(lambda p: self.sho(p)[2] - h, -45, 70)

    def pose(self, phi, x=0.0, chest=0.0):
        P = plank_line(phi, self.ank[1], chest, -14 + 0.7 * min(0, phi), self.ank[2])
        P["p"] = P["p"] + V3(x, 0, 0)
        for s in "LR":
            f = foot(s, self.feet, self.ball, 8, self.heel, self.foot_z)
            P["foot"][s] = dict(pos=f["pos"], R=f["R"], toes=rx(4), pole=P["Rp"] @ FWD)
        return P

    def at(self, t, low=0.17, **kw):
        return self.pose(self.near(mix(self.top, low, t)), **kw)


def palms(P, s, x, y, z=0.048, yaw=0.0, out=0.9, **kw):
    """Mão espalmada em (x, y, z); `out` abre os cotovelos."""
    r = rz(-SX[s] * yaw)
    P["hand"][s] = dict(pos=V3(x, y, z), axis=r @ V3(-SX[s], 0, 0), fingers=r @ FWD, pole=(SX[s] * out, 1, 0.3), flat=True, clav=0, **kw)


def floor_push(t, x, low=0.17, foot_z=0.0, out=0.9, **kw):
    k = Plank(x=x, foot_z=foot_z, **kw)
    P = k.at(t, low)
    for s in "LR":
        palms(P, s, SX[s] * x, k.hand[1], out=out)
    return P, k


def step_box(g, c, size, mat="step"):
    g.box((c[0], c[1], size[2] / 2), size, mat=mat, bevel=0.012)


def cross_bench(g, y, z=0.44, w=1.05):
    """Banco atravessado."""
    g.box((0, y, z - 0.04), (w, 0.29, 0.08), bevel=0.025)
    for sx in (-w * 0.37, w * 0.37):
        g.beam((sx, y, 0.03), (sx, y, z - 0.07), 0.05)
        g.box((sx, y, 0.02), (0.06, 0.42, 0.04), mat="frame")


@move("push-up-wide", 58, 12)
def _(t):
    return floor_push(t, 0.40, 0.15, out=1.6)[0]


@move("push-ups-with-feet-elevated", 66, 10)
def _(t):
    P, k = floor_push(t, 0.40, 0.21, 0.44, out=1.6)
    P["gear"] = lambda g, at: cross_bench(g, k.ball + 0.05)
    return P


@move("decline-push-up", 66, 10)
def _(t):
    P, k = floor_push(t, 0.40, 0.21, 0.40, out=1.6)
    P["gear"] = lambda g, at: step_box(g, (0, k.ball + 0.13), (0.55, 0.42, 0.40))
    return P


@move("push-ups-with-feet-on-an-exercise-ball", 66, 10)
def _(t):
    P, k = floor_push(t, 0.36, 0.22, 0.555, out=1.4)
    P["gear"] = lambda g, at: g.ball((0, k.ball + 0.06, 0.29), 0.29, "step")
    return P


@move("incline-push-up", 70, 8)
def _(t):
    k = Plank(0.488, x=0.25, lean=0.9)
    P = k.at(t, 0.19)
    for s in "LR":
        palms(P, s, SX[s] * 0.25, k.hand[1], k.hand[2])
    P["gear"] = lambda g, at: cross_bench(g, k.hand[1] - 0.02)
    return P


def bar_push(t, x, low=0.20, reverse=False):
    """Mãos na barra travada do Smith."""
    k = Plank(0.86, x=x, lean=0.95)
    P = k.at(t, low)
    for s in "LR":
        P["hand"][s] = dict(pos=k.hand + V3(SX[s] * x, 0, 0), axis=(SX[s] * (1 if reverse else -1), 0, 0), pole=(SX[s] * (0.25 if reverse else 1.0), 0.8, -0.4), clav=0)
    P["gear"] = lambda g, at: (g.barbell(k.hand, plate=0.13), smith(g, at))
    return P


@move("incline-push-up-wide", 34, 8)
def _(t):
    return bar_push(t, 0.38)


@move("incline-push-up-medium", 34, 8)
def _(t):
    return bar_push(t, 0.22)


@move("incline-push-up-reverse-grip", 34, 8)
def _(t):
    return bar_push(t, 0.20, reverse=True)


@move("suspended-push-up", 34, 8)
def _(t):
    k = Plank(0.40, x=0.22, lean=0.7)
    P = k.at(t, 0.20)
    x = 0.22 + 0.10 * t
    for s in "LR":
        P["hand"][s] = dict(pos=k.hand + V3(SX[s] * x, 0, 0), axis=(-SX[s], 0, 0), pole=(SX[s] * 1.1, 0.8, 0.0), clav=0)

    def gear(g, at):
        top = V3(0, k.hand[1] + 0.02, 1.95)
        for s in "LR":
            h = at["grip" + s]
            g.rod(h - V3(0.065, 0, 0), h + V3(0.065, 0, 0), 0.017, "iron")
            knot = h + nrm(top + V3(SX[s] * 0.22, 0, 0) - h) * 0.22
            for q in (-0.06, 0.06):
                g.rod(h + V3(q, 0, 0), knot, 0.008, "band")
            g.rod(knot, top + V3(SX[s] * 0.22, 0, 0), 0.010, "band", fit=False)
        g.beam((-0.80, top[1], 1.97), (0.80, top[1], 1.97), 0.06, fit=False)
        for sx in (-0.80, 0.80):
            g.beam((sx, top[1], 0.03), (sx, top[1], 1.97), 0.06, fit=False)
            g.box((sx, top[1], 0.025), (0.08, 0.8, 0.05), mat="frame", fit=False)
    P["gear"] = gear
    return P


@move("single-arm-push-up", 54, 12)
def _(t):
    k = Plank(x=0.12, feet=0.27, reach=0.53)
    P = k.at(t, 0.25)
    palms(P, "L", 0.12, k.hand[1], out=0.5)
    at = look(P)
    P["hand"]["R"] = dict(pos=at["hip"] + P["Rp"] @ V3(0.02, 0.112, 0.13), axis=P["Rp"] @ UP, fingers=(1, 0, 0), pole=(-1, 0.2, 0.55), flat=True, clav=0,
                          prot=-14)
    return P


@move("bodyweight-flyes", 40, 16)
def _(t):
    k = Plank(0.13, x=0.17, reach=0.55)
    x = 0.15 + 0.32 * t
    P = k.pose(k.height(0.13 + math.sqrt(0.55 ** 2 - (x - SHO[0]) ** 2)))
    for s in "LR":
        P["hand"][s] = dict(pos=k.hand + V3(SX[s] * x, 0, 0), axis=FWD, pole=(SX[s], 0.6, 0.3), clav=0)

    def gear(g, at):
        for s in "LR":
            c = k.hand + V3(SX[s] * x, 0, 0)
            g.rod(c - V3(0, 0.36, 0), c + V3(0, 0.36, 0), 0.014)
            for q in (-0.28, 0.28):
                g.disc(c + V3(0, q, 0), FWD, 0.13, 0.035)
    P["gear"] = gear
    return P


def keyed(u, keys):
    """Interpola uma lista (instante, valores...) com começo e fim suaves em cada trecho."""
    i = max(k for k in range(len(keys) - 1) if keys[k][0] <= u)
    a, b = keys[i], keys[i + 1]
    k = (u - a[0]) / (b[0] - a[0])
    k = k * k * (3 - 2 * k)
    return [mix(p, q, k) if not np.isscalar(p) else p * (1 - k) + q * k for p, q in zip(a[1:], b[1:])]


@move("pushups-close-and-wide-hand-positions", 52, 14, cycle=24)
def _(u):
    x, d, up = keyed(u, [(0, 0.40, 0.0, 0), (0.18, 0.40, 1.0, 0), (0.38, 0.40, 0.0, 0), (0.44, 0.27, 0.0, 0.05), (0.50, 0.13, 0.0, 0),
                         (0.68, 0.13, 1.0, 0), (0.88, 0.13, 0.0, 0), (0.94, 0.27, 0.0, 0.05), (1.0, 0.40, 0.0, 0)])
    k = Plank(x=0.27)
    top = math.sqrt(0.545 ** 2 - (x - SHO[0]) ** 2)
    P = k.pose(k.height(mix(top + 0.045, 0.225, d)))
    for s in "LR":
        palms(P, s, SX[s] * x, k.hand[1], 0.048 + up, out=0.4 + 3 * x)
    return P


@move("isometric-wipers", 30, 14, cycle=16)
def _(u):
    w = math.sin(2 * math.pi * u)
    k = Plank(x=0.27)
    P = k.pose(k.height(0.53 - 0.21 * abs(w) ** 1.3), x=0.17 * w)
    for s in "LR":
        palms(P, s, SX[s] * 0.36, k.hand[1], out=1.6)
    return P


@move("plyo-push-up", 58, 10, cycle=18)
def _(u):
    h, x, z = keyed(u, [(0, 0.55, 0.25, 0.048), (0.30, 0.235, 0.25, 0.048), (0.50, 0.57, 0.25, 0.048), (0.62, 0.68, 0.035, 0.29), (0.74, 0.55, 0.25, 0.048),
                        (0.86, 0.43, 0.25, 0.048), (1.0, 0.55, 0.25, 0.048)])
    k = Plank(x=0.25)
    P = k.pose(k.height(h))
    c = smooth(z, 0.10, 0.26)
    for s in "LR":
        palms(P, s, SX[s] * x, k.hand[1], z)
        P["hand"][s]["axis"] = nrm(V3(-SX[s] * (1 - c), 0.35 * c, 0.9 * c))
    return P


def hop_push(u, keys, foot_z, boxes, foot_box=None):
    """Flexão que salta entre o chão e apoios baixos."""
    h, x, z = keyed(u, keys)
    k = Plank(x=0.25, foot_z=foot_z)
    P = k.pose(k.height(h))
    for s in "LR":
        palms(P, s, SX[s] * x, k.hand[1], z, out=0.6 + 2 * x)

    def gear(g, at):
        for sx in (-1, 1):
            step_box(g, (sx * boxes[0], k.hand[1]), boxes[1:])
        if foot_box:
            step_box(g, (0, k.ball + 0.13), foot_box)
    P["gear"] = gear
    return P


@move("drop-push", 50, 12, cycle=22)
def _(u):
    b = 0.198
    return hop_push(u, [(0, 0.66, 0.42, b), (0.12, 0.66, 0.42, b), (0.22, 0.67, 0.30, b + 0.05), (0.32, 0.55, 0.19, 0.048), (0.50, 0.25, 0.19, 0.048),
                        (0.68, 0.59, 0.19, 0.048), (0.79, 0.71, 0.30, b + 0.06), (0.90, 0.64, 0.42, b), (1.0, 0.66, 0.42, b)], 0.0, (0.44, 0.28, 0.34, 0.15))


@move("incline-push-up-depth-jump", 50, 12, cycle=22)
def _(u):
    b = 0.148
    return hop_push(u, [(0, 0.56, 0.20, 0.048), (0.24, 0.27, 0.20, 0.048), (0.42, 0.59, 0.20, 0.048), (0.52, 0.70, 0.31, b + 0.07), (0.63, 0.52, 0.41, b),
                        (0.72, 0.43, 0.41, b), (0.84, 0.60, 0.41, b), (0.92, 0.61, 0.31, b + 0.05), (1.0, 0.56, 0.20, 0.048)], 0.30, (0.44, 0.28, 0.34, 0.10), (0.55, 0.42, 0.30))


def swing_plank(P, k, yaw):
    """Gira o corpo inteiro no chão em torno dos pés."""
    r = rz(yaw)
    c = V3(0, k.ball, 0)
    P["p"] = c + r @ (P["p"] - c)
    for n in ("Rp", "Rc", "Rh"):
        P[n] = r @ P[n]
    for s in "LR":
        f = P["foot"][s]
        f["pos"], f["R"], f["toes"], f["pole"] = c + r @ (f["pos"] - c), r @ f["R"], r @ f["toes"], r @ f["pole"]
        m = P["hand"][s]
        for n in ("axis", "fingers", "pole"):
            m[n] = r @ np.asarray(m[n], float)
        m["pos"] = c + r @ (m["pos"] - c)
    return P


@move("clock-push-up", 58, 18, cycle=24)
def _(u):
    v = (u * 2) % 1.0
    h, z, go = keyed(v, [(0, 0.55, 0.048, 0), (0.34, 0.235, 0.048, 0), (0.55, 0.57, 0.048, 0), (0.68, 0.66, 0.13, 0.5), (0.82, 0.50, 0.048, 1), (1.0, 0.55, 0.048, 1)])
    k = Plank(x=0.25)
    P = k.pose(k.height(h))
    for s in "LR":
        palms(P, s, SX[s] * 0.25, k.hand[1], z)
    return swing_plank(P, k, (-13 + 26 * go) * (1 if u < 0.5 else -1))


@move("plyo-kettlebell-pushups", 34, 16, cycle=24)
def _(u):
    v = (u * 2) % 1.0
    sd = 1 if u < 0.5 else -1
    h, go, up = keyed(v, [(0, 0.60, 0, 0), (0.34, 0.33, 0, 0), (0.56, 0.63, 0, 0), (0.70, 0.76, 0.5, 1.0), (0.84, 0.57, 1, 0), (1.0, 0.60, 1, 0)])
    k = Plank(x=0.27)
    c = sd * (1 - 2 * go)
    P = k.pose(k.height(h), x=0.19 * c)
    kb = 0.275
    # do lado esquerdo do peso, a mão direita fica nele; ao trocar de lado, invertem
    a, b = ("R", "L") if sd > 0 else ("L", "R")
    palms(P, a, mix(0.0, -sd * 0.40, go), k.hand[1], mix(kb, 0.048, go) + 0.09 * up, out=1.0)
    palms(P, b, mix(sd * 0.40, 0.0, go), k.hand[1], mix(0.048, kb, go) + 0.12 * up, out=1.0)
    P["gear"] = lambda g, at: g.kettlebell((0, k.hand[1], 0.223), (1, 0, 0), DOWN)
    return P


@move("push-up-to-side-plank", 30, 12, cycle=32)
def _(u):
    v, m = (u * 2) % 1.0, 1 if u < 0.5 else -1
    d, w = keyed(v, [(0, 0.0, 0), (0.20, 1.0, 0), (0.42, 0.0, 0), (0.62, 0.0, 1), (0.80, 0.0, 1), (1.0, 0.0, 0)])
    k = Plank(x=0.22)
    base, other = ("L", "R") if m > 0 else ("R", "L")
    phi = mix(k.height(mix(0.575, 0.235, d)), 27.5, w)
    R = rz(m * 9 * w) @ rx(90 - phi) @ rz(-m * 88 * w)
    P = k.pose(k.phi0)
    P["Rp"] = P["Rc"] = R
    P["Rh"] = R @ rx(-14 * (1 - w))
    ank = mix(k.ank, (0, k.ank[1] + 0.02, 0.135), w) + V3(0, 0, 0.09 * math.sin(math.pi * w))
    P["p"] = P["p"] + ank - (look(P)["hip"] + R @ (V3(0, ANK[1], ANK[2]) - V3(0, HIP[1], HIP[2])))
    for s in "LR":
        close = R @ V3(-SX[s] * (ANK[0] - 0.045) / 2 * w, 0, 0)  # na prancha lateral, um pé fica sobre o outro
        leg = along_body(P, s)
        P["foot"][s] = dict(up=leg["up"] + close, fore=leg["fore"] + close, pole=leg["pole"], R=lerp_r(rx(k.heel), R @ rx(-8), float(w)), toes=rx(4) if w < 0.02 else None)
    at = look(P)
    palms(P, base, m * 0.22, k.hand[1], out=0.7)
    th = math.pi * w
    sh = at["sho" + other]
    reach = sh + V3(-m * math.sin(th), -0.05, -math.cos(th)) * 0.555
    go = float(smooth(w, 0.0, 0.25))
    palms(P, other, -m * 0.22, k.hand[1], out=0.7)
    q = P["hand"][other]
    q["pos"] = mix(q["pos"], reach, go)
    q["axis"] = nrm(mix(q["axis"], FWD, go))
    q["fingers"] = nrm(mix(q["fingers"], nrm(reach - sh), go))
    return P


# ------------------------------------------------------------------ em pé
@move("svend-press", 42, 8)
def _(t):
    P = body(chest=0, head=4)
    at = look(P)
    y = at["shoL"][1] - 0.20 - 0.345 * t
    c = V3(0, y, at["shoL"][2] - 0.12 + 0.03 * t)
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.036, 0, 0), axis=UP, fingers=FWD, pole=(SX[s], 0.5, -0.45), flat=True, clav=0, prot=-4 + 12 * t)
    P["gear"] = lambda g, at: [g.disc(c + V3(sx * 0.010, -0.03, 0), (1, 0, 0), 0.10, 0.018, bevel=0.004) for sx in (-1, 1)]
    return P


@move("isometric-chest-squeezes", 34, 8)
def _(t):
    P = body(chest=0, head=4)
    at = look(P)
    c = V3(0, at["shoL"][1] - 0.30, at["shoL"][2] - 0.13)
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * (0.085 - 0.068 * t), 0, 0), axis=UP, fingers=V3(-SX[s] * 0.12 * (1 - t), -1, 0.1), pole=(SX[s], 0.2, -0.12), flat=True, clav=2,
                            prot=4 * t)
    return P


@move("single-arm-cable-crossover", 22, 6, cycle=20)
def _(u):
    P = MOVES["cable-crossover"]["pose"](1.0)
    for s, k in (("L", bump(u * 2)), ("R", bump(u * 2 - 1))):
        P["hand"][s] = MOVES["cable-crossover"]["pose"](1.0 - k)["hand"][s]
    return P


@move("low-cable-crossover", 24, 8)
def _(t):
    P = body((0.0, 0.90), 6, 6, 2, feet=dict(L=foot("L", 0.11, -0.22, 8), R=foot("R", 0.12, 0.18, 16, 22)))
    for s in "LR":
        sx = SX[s]
        a = mix((sx * 0.52, -0.02, 0.93), (sx * 0.05, -0.47, 1.30), t)
        a[1] -= 0.10 * math.sin(math.pi * t)
        P["hand"][s] = dict(pos=a, axis=nrm(V3(sx, -0.25 + 0.3 * t, 0)), pole=(sx * 0.6, 0.9, -0.5), clav=0, prot=-6 + 12 * t)

    def gear(g, at):
        side_posts(g, 0.12, 0.18)
        for s in "LR":
            handle(g, at, s, V3(SX[s] * 1.05, 0.12, 0.18))
    P["gear"] = gear
    return P


@move("cable-iron-cross", 18, 8)
def _(t):
    P = body(chest=0, head=2)
    at = look(P)
    a = math.radians(92 - 76 * t)
    for s in "LR":
        sh = at["sho" + s]
        P["hand"][s] = dict(pos=sh + V3(SX[s] * math.sin(a), -0.04, -math.cos(a)) * 0.56, axis=FWD, pole=(SX[s] * 0.3, 1, -0.2))

    def gear(g, at):
        side_posts(g, 0.0, 1.88)
        for s in "LR":
            handle(g, at, s, V3(SX[s] * 1.05, 0.0, 1.88))
        g.beam((-1.18, 0.0, 2.0), (1.18, 0.0, 2.0), 0.06, fit=False)
    P["gear"] = gear
    return P


def standing_fly(t, P, drop=0.03):
    at = look(P)
    a = math.radians(84 - 88 * t)
    for s in "LR":
        sh = at["sho" + s]
        P["hand"][s] = dict(pos=V3(sh[0] + SX[s] * 0.54 * math.sin(a), sh[1] - 0.54 * math.cos(a), sh[2] - drop), axis=UP, pole=(SX[s], 0.8, -0.3), clav=0,
                            prot=-8 + 14 * t)
    return P


@move("cross-over-with-bands", 30, 8)
def _(t):
    P = standing_fly(t, body((0.0, 0.905), 5, 5, 0, feet=dict(L=foot("L", 0.11, -0.20, 8), R=foot("R", 0.12, 0.17, 16, 18))))

    def gear(g, at):
        post = V3(0, 0.95, 1.36)
        g.beam((0, 0.95, 0.03), (0, 0.95, 1.85), 0.08)
        g.box((0, 0.95, 0.025), (0.5, 0.5, 0.05), mat="frame")
        g.disc(post, UP, 0.062, 0.03, "band", 0.006)
        for s in "LR":
            h = at["grip" + s]
            g.rod(h - V3(0, 0, 0.055), h + V3(0, 0, 0.055), 0.016, "iron")
            for q in (-1, 1):
                g.rod(h + V3(0, 0, 0.05 * q), post + V3(SX[s] * 0.05, 0, 0), 0.007, "band")
    P["gear"] = gear
    return P


@move("standing-cable-chest-press", 40, 8)
def _(t):
    P = body((0.0, 0.895), 9, 9, 3, feet=dict(L=foot("L", 0.11, -0.24, 8), R=foot("R", 0.12, 0.20, 16, 24)))
    at = look(P)
    for s in "LR":
        r = mix((0.20, -0.14, -0.10), (-0.06, -0.545, -0.06), t)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=(-SX[s], 0, 0), pole=(SX[s], 0.5, -0.25), clav=0, prot=-8 + 14 * t)

    def gear(g, at):
        side_posts(g, 0.62, 1.30, 0.62, 1.9)
        g.beam((-0.75, 0.62, 1.9), (0.75, 0.62, 1.9), 0.06, fit=False)
        for s in "LR":
            handle(g, at, s, V3(SX[s] * 0.62, 0.62, 1.30))
    P["gear"] = gear
    return P


@move("heavy-bag-thrust", 72, 6)
def _(t):
    P = body((-0.06 - 0.05 * t, 0.86), 6, 8, 2, feet=dict(L=foot("L", 0.13, -0.34, 10), R=foot("R", 0.13, 0.30, 34, 14 + 16 * t)))
    tw = mix(-26, 30, t)
    P["Rc"] = rz(tw) @ rx(7 + 3 * t)
    P["Rp"] = rz(tw * 0.5) @ rx(5)
    P["Rh"] = rx(2)
    at = look(P)
    top = V3(-0.10, -0.66, 2.25)
    ang = math.radians(2 + 17 * t)
    d = V3(0, -math.sin(ang), -math.cos(ang))
    n = V3(0, math.cos(ang), -math.sin(ang))
    c = top + d * 0.93 + n * 0.175  # ponto de contato na face do saco
    P["hand"]["R"] = dict(pos=c, axis=UP, fingers=UP * 0.9 + V3(0.25, 0, 0), pole=(-0.6, 0.9, -0.5), flat=True, clav=0, prot=-8 + 22 * t)
    P["hand"]["R"]["axis"] = nrm(V3(1, 0, -0.25))
    P["hand"]["L"] = dict(pos=at["shoL"] + rz(tw) @ V3(0.02, -0.27, -0.10), axis=UP, fingers=nrm(V3(-0.3, -1, 0.3)), pole=(0.8, 0.3, -1), clav=0, curl=(40, 50, 30))

    def gear(g, at):
        g.rod(top + d * 0.45, top + d * 1.55, 0.175, "pad", 0.03)
        g.cable(top, top + d * 0.45, fit=False)
        for q in (0.60, 1.38):
            g.disc(top + d * q, d, 0.178, 0.03, "iron", 0.004)
        g.beam(top + V3(0, 0, 0.03), top + V3(0, -0.75, 0.03), 0.06, fit=False)
        g.beam(top + V3(0, -0.75, 0.05), (top[0], top[1] - 0.75, 0.03), 0.07, fit=False)
        g.box((top[0], top[1] - 0.70, 0.025), (0.7, 0.5, 0.05), mat="frame")
    P["gear"] = gear
    return P


@move("forward-drag-with-press", 66, 10, cycle=20)
def _(u):
    first = u < 0.5
    k = (u * 2) % 1.0
    e = float(smooth(k, 0.0, 0.62))
    push = float(smooth(k, 0.30, 0.62) * (1 - smooth(k, 0.72, 1.0)))
    stance, swing = ("L", "R") if first else ("R", "L")
    feet = {stance: foot(stance, 0.12, -0.26 + 0.52 * e, 8, 42 * smooth(e, 0.4, 1.0)),
            swing: foot(swing, 0.12, 0.26 - 0.52 * e, 8, 42 * (1 - smooth(e, 0.3, 0.8)), 0.09 * math.sin(math.pi * e))}
    P = body((-0.10, 0.80 + 0.02 * math.sin(math.pi * e)), 24, 27, 8, feet=feet)
    at = look(P)
    for s in "LR":
        r = mix((0.03, -0.16, -0.16), (-0.02, -0.52, -0.12), push)
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * r[0], r[1], r[2]), axis=UP, pole=(SX[s] * 0.7, 0.8, -0.8), clav=0)

    def gear(g, at):
        y = 1.12
        for sx in (-0.22, 0.22):
            g.beam((sx, y - 0.32, 0.04), (sx, y + 0.42, 0.04), 0.055)
            g.beam((sx, y - 0.32, 0.04), (sx, y - 0.42, 0.13), 0.05)
        g.box((0, y + 0.05, 0.085), (0.52, 0.40, 0.04), mat="frame", bevel=0.008)
        g.rod((0, y + 0.05, 0.10), (0, y + 0.05, 0.52), 0.022)
        for i in range(3):
            g.disc((0, y + 0.05, 0.13 + 0.047 * i), UP, 0.19, 0.04)
        for s in "LR":
            h = at["grip" + s]
            g.rod(h - V3(0, 0, 0.055), h + V3(0, 0, 0.055), 0.016, "iron")
            for q in (-1, 1):
                g.rod(h + V3(0, 0, 0.05 * q), (SX[s] * 0.22, y - 0.42, 0.13), 0.007, "band")
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ bola medicinal
BALL_R = 0.115


def hold_ball(P, c, wide=0.0):
    """Uma mão de cada lado da bola, dedos para a frente."""
    for s in "LR":
        P["hand"][s] = dict(pos=np.asarray(c, float) + V3(SX[s] * (BALL_R + 0.004 + wide), 0.025, 0), axis=nrm(V3(0, 0.35, 1)), fingers=nrm(V3(-SX[s] * 0.25, -1, 0.35)),
                            pole=(SX[s] * 0.8, 0.5, -0.8), flat=True, curl=(14, 16, 10), clav=0)
    return P


def with_ball(P, c, extra=None):
    P["gear"] = lambda g, at: (g.ball(c, BALL_R, "pad"), extra and extra(g))
    return P


def wall(y):
    return lambda g: g.box((0, y - 0.03, 0.90), (0.6, 0.06, 1.80), mat="step", bevel=0.01)


@move("medicine-ball-chest-pass", 80, 6, cycle=20)
def _(u):
    P = body((0.0, 0.90), 4, 5, 0, feet=dict(L=foot("L", 0.12, -0.20, 8), R=foot("R", 0.13, 0.16, 16, 14)))
    at = look(P)
    sh = (at["shoL"] + at["shoR"]) / 2
    near, far = sh + V3(0, -0.24, -0.12), sh + V3(0, -0.52, -0.03)
    hit = V3(0, -1.55 + BALL_R, sh[2] - 0.02)
    arms, = keyed(u, [(0, 0.0), (0.10, 0.0), (0.28, 1.0), (0.42, 0.9), (0.66, 0.9), (0.84, 0.0), (1.0, 0.0)])
    hands = mix(near, far, arms)
    if 0.28 < u < 0.66:
        q = (u - 0.28) / 0.38
        c = mix(far, hit, q * 2) if q < 0.5 else mix(hit, mix(near, far, 0.9), q * 2 - 1)
    else:
        c = hands
    hold_ball(P, hands, 0.02 if 0.30 < u < 0.64 else 0.0)
    return with_ball(P, c, wall(-1.55))


def tall_kneel(th, chest=0.0, head=0.0, knee_y=0.48):
    """De joelhos; `th` inclina o corpo inteiro para a frente a partir dos joelhos."""
    a = math.radians(th)
    kz = 0.062
    P = body((knee_y - L_THIGH * math.sin(a), kz + L_THIGH * math.cos(a)), th, th + chest, th * 0.75 + head)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.11, knee_y + 0.415, 0.090), R=rx(164), pole=V3(0, -1, -0.45))
    return P


mat_ = lambda y0, y1: lambda g: g.box((0, (y0 + y1) / 2, 0.012), (0.75, y1 - y0, 0.024), mat="pad", bevel=0.008)


def kneeling_throw(u, single):
    """Quadril à frente, empurra a bola, cai amparado pelas mãos e volta."""
    th, ch, arms, fall = keyed(u, [(0, 0, 0, 0, 0), (0.08, -4, -4, 0, 0), (0.22, 14, 0, 1, 0), (0.34, 40, 0, 1, 0.55), (0.45, 60, 0, 1, 1), (0.52, 64, 0, 1, 1),
                                   (0.72, 30, 0, 1, 0.35), (0.86, 2, 0, 0.9, 0), (1.0, 0, 0, 0, 0)])
    P = tall_kneel(th, ch, -6)
    P["p"] = P["p"] + V3(0, 0, 0.012)
    at = look(P)
    sh = (at["shoL"] + at["shoR"]) / 2
    near, far = sh + P["Rc"] @ V3(0, -0.24, -0.12), sh + V3(0, -0.52, 0.02)
    hands = mix(near, far, arms)
    hold_ball(P, hands, 0.0 if u < 0.24 or u > 0.84 else 0.03)
    if fall > 0:
        for s in "LR":
            q = P["hand"][s]
            floor_ = V3(SX[s] * 0.25, -0.54, 0.072)
            q["pos"] = mix(q["pos"], floor_, fall)
            q["axis"] = nrm(mix(q["axis"], (-SX[s], 0, 0), fall))
            q["fingers"] = nrm(mix(q["fingers"], FWD, fall))
            q["pole"] = (SX[s] * 0.9, 0.9, 0.2)
    y_end = -2.05 if single else -1.72
    if u <= 0.22:
        c = hands
    elif u < 0.86:
        q = (u - 0.22) / 0.64
        out = smooth(q, 0, 0.40) if single else min(1.0, q / 0.24)
        start = V3(0, -0.36, 0.98)
        if single:  # cai longe e volta rolando
            c = V3(0, mix(start[1], y_end, out), max(BALL_R, start[2] + 0.84 * out * (1 - out) - (start[2] - BALL_R) * out ** 1.6))
            back = float(smooth(q, 0.48, 1.0))
            if back > 0:
                c = V3(0, mix(y_end, -0.20, back), BALL_R + (0.80 - BALL_R) * float(smooth(back, 0.80, 1.0)))
        else:  # bate na parede, pinga no chão e chega às mãos
            c = mix(start, (0, y_end + BALL_R, 0.95), out)
            q2 = np.clip((q - 0.24) / 0.76, 0, 1)
            if q2 > 0:
                up = (0.95 - BALL_R) * (1 - q2 / 0.5) ** 2 if q2 < 0.5 else (0.87 - BALL_R) * math.sin((q2 - 0.5) * math.pi)
                c = V3(0, mix(y_end + BALL_R, -0.14, q2), BALL_R + up)
        if u > 0.80:
            c = mix(c, hands, float(smooth(u, 0.80, 0.86)))
    else:
        c = hands
    floor_mat = mat_(-0.85, 1.0)
    return with_ball(P, c, floor_mat if single else (lambda g: (floor_mat(g), wall(y_end)(g))))


@move("chest-push-multiple-response", 80, 8, cycle=26)
def _(u):
    return kneeling_throw(u, False)


@move("chest-push-single-response", 62, 10, cycle=26)
def _(u):
    return kneeling_throw(u, True)


def travel(u, trunk, left, right):
    """Corpo que se desloca: tronco (y, z, quadril, peito, cabeça) e pés (y, altura, calcanhar) por instante."""
    y, z, pel, ch, he = keyed(u, trunk)
    feet = {}
    for s, k in (("L", left), ("R", right)):
        fy, fz, heel = keyed(u, k)
        feet[s] = foot(s, 0.12, fy, 8, heel, fz)
    return body((y, z), pel, ch, he, feet=feet)


def throw_run(u, P, carry, release):
    """Leva a bola nas mãos por `carry`, solta em `release` e segue com os braços livres."""
    at = look(P)
    sh = (at["shoL"] + at["shoR"]) / 2
    if u < release:
        c = carry(sh, P["Rc"])
        hold_ball(P, c)
        return with_ball(P, c)
    q = (u - release) / (1 - release)
    free = float(smooth(q, 0.10, 0.45))
    sw = math.cos(2 * math.pi * q * 1.0)
    hold_ball(P, sh + V3(0, -0.52, -0.02), 0.03)
    for s in "LR":
        m = P["hand"][s]
        a = SX[s] * sw
        m["pos"] = mix(m["pos"], at["sho" + s] + P["Rc"] @ V3(SX[s] * 0.05, -0.12 - 0.22 * a, -0.30 + 0.10 * abs(a)), free)
        m["axis"] = nrm(mix(m["axis"], P["Rc"] @ nrm(V3(0, -0.5, 0.85)), free))
        m["fingers"] = nrm(mix(m["fingers"], P["Rc"] @ nrm(V3(0, -0.85, -0.4)), free))
        m["pole"] = (SX[s] * 0.5, 1, -0.4)
        m["curl"] = (14 + 34 * free, 16 + 40 * free, 10 + 24 * free)
    c = V3(0, sh[1] - 0.52 - 4.2 * q, sh[2] + 0.02 + 0.5 * q - 1.6 * q * q)
    P["gear"] = lambda g, at: g.ball(c, BALL_R, "pad", fit=q < 0.10)
    return P


@move("chest-push-with-run-release", 74, 8, cycle=22)
def _(u):
    P = travel(u, [(0, 0.62, 0.68, 40, 50, 0), (0.10, 0.60, 0.67, 40, 50, 0), (0.28, 0.24, 0.80, 22, 24, 4), (0.44, -0.16, 0.83, 14, 14, 4), (0.62, -0.55, 0.85, 14, 14, 4),
                       (0.80, -0.98, 0.85, 14, 14, 4), (1.0, -1.44, 0.85, 14, 14, 4)],
               [(0, 0.50, 0, 0), (0.08, 0.50, 0, 0), (0.17, 0.22, 0.10, 20), (0.27, -0.02, 0, 0), (0.40, -0.02, 0, 25), (0.48, -0.02, 0.02, 60), (0.57, -0.45, 0.20, 30), (0.68, -0.95, 0, 0),
                (0.84, -0.95, 0, 40), (0.92, -0.95, 0.12, 70), (1.0, -1.35, 0.24, 40)],
               [(0, 0.50, 0, 0), (0.18, 0.50, 0, 35), (0.27, 0.45, 0.03, 60), (0.36, 0.0, 0.12, 25), (0.45, -0.50, 0, 0), (0.60, -0.50, 0, 30), (0.70, -0.50, 0.05, 65), (0.80, -0.95, 0.22, 35), (0.92, -1.50, 0, 0), (1.0, -1.50, 0, 8)])
    k, arms = float(smooth(u, 0.10, 0.27)), float(smooth(u, 0.33, 0.44))
    return throw_run(u, P, lambda sh, Rc: mix(mix(sh + V3(0, -0.12, -0.49), sh + Rc @ V3(0, -0.24, -0.12), k), sh + V3(0, -0.52, -0.02), arms), 0.44)


@move("chest-push-from-3-point-stance", 74, 8, cycle=22)
def _(u):
    P = travel(u, [(0, 0.40, 0.60, 80, 96, 52), (0.10, 0.40, 0.60, 80, 96, 52), (0.20, 0.32, 0.61, 76, 92, 50), (0.36, 0.05, 0.80, 28, 30, 8), (0.52, -0.38, 0.84, 14, 14, 4), (0.70, -0.72, 0.85, 12, 12, 2),
                       (0.86, -0.95, 0.88, 5, 5, 0), (1.0, -0.98, 0.89, 3, 3, 0)],
               [(0, 0.22, 0, 0), (0.30, 0.22, 0, 25), (0.38, 0.18, 0.04, 60), (0.45, -0.30, 0.13, 25), (0.54, -0.72, 0, 0), (0.76, -0.72, 0, 30), (0.82, -0.75, 0.07, 30), (0.90, -0.92, 0, 0), (1.0, -0.92, 0, 0)],
               [(0, 0.62, 0, 42), (0.16, 0.62, 0, 48), (0.26, 0.25, 0.10, 25), (0.36, -0.18, 0, 0), (0.50, -0.18, 0, 30), (0.60, -0.22, 0.06, 60), (0.70, -0.70, 0.12, 20), (0.79, -1.02, 0, 0), (1.0, -1.02, 0, 0)])
    k, arms = float(smooth(u, 0.18, 0.36)), float(smooth(u, 0.42, 0.52))
    on_floor = V3(0, -0.40, BALL_R)
    P = throw_run(u, P, lambda sh, Rc: mix(mix(on_floor, sh + Rc @ V3(0, -0.24, -0.12), k), sh + V3(0, -0.52, -0.02), arms), 0.52)
    grab = float(smooth(u, 0.08, 0.19))
    if grab < 1:
        at = look(P)
        rest = {"R": dict(pos=V3(-0.17, at["shoR"][1] - 0.02, 0.060), axis=V3(1, 0, 0), fingers=FWD, pole=V3(-0.6, 1, 0)),
                "L": dict(pos=at["hip"] + V3(0.20, -0.10, -0.03), axis=V3(0, -0.6, -0.8), fingers=V3(0, 0.8, -0.6), pole=V3(0.5, 0.2, 1))}
        for s in "LR":
            m = P["hand"][s]
            for n in ("pos", "axis", "fingers", "pole"):
                m[n] = mix(rest[s][n], m[n], grab) if n in ("pos", "pole") else nrm(mix(rest[s][n], m[n], grab))
    return P
