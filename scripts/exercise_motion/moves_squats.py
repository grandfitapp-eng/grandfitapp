"""Quadríceps: agachamentos, afundos, saltos, trenós e levantamentos. Usa os blocos dos demais arquivos."""


# ------------------------------------------------------------------ blocos
def loaded(P, extra=None, plate=0.2, grip=0.38, y=None):
    """Barra apoiada nas costas; `y` prende a barra nessa linha (Smith)."""
    b = bar_on_back(P, grip)
    if y is not None:
        d = V3(0, y - b[1], 0)
        P["p"] = P["p"] + d
        b = b + d
        for s in "LR":
            P["hand"][s]["pos"] = P["hand"][s]["pos"] + d
    P["gear"] = lambda g, at: (g.barbell(b, plate=plate), extra and extra(g, at))
    return P


def back_squat(t, extra=None, depth=0.43, lean=38, stance_=0.20, yaw=24, y0=0.075, y1=-0.09, plate=0.215):
    P = squat(t, depth, lean, stance_, yaw)
    return loaded(P, extra, plate, y=mix(y0, y1, min(1, t * 1.6)))


def seat_box(top, y, wide=0.48, mat="step"):
    return lambda g, at: g.box((0, y, top / 2), (wide, 0.40, top), mat=mat, bevel=0.012)


def box_squat(t, extra=None, bench=False):
    """Senta para trás até o apoio, com as canelas quase verticais."""
    kw = dict(depth=0.41, lean=46, stance_=0.26, yaw=28, y1=-0.07)
    h = look(back_squat(1.0, **kw))["hip"]
    top = h[2] - 0.108

    def gear(g, at):
        if bench:
            cross_bench(g, h[1] + 0.05, top)
        else:
            seat_box(top, h[1] + 0.07)(g, at)
        extra and extra(g, at)
    return back_squat(t, gear, **kw)


def goes(P, a, bend=20, out=0.12, sides="LR", clav=None):
    """Braços soltos que balançam: `a` graus a partir de baixo, para a frente."""
    a = (a, a) if np.isscalar(a) else a
    for s, q in zip("LR", a):
        if s in sides:
            P["hand"][s] = dict(up=nrm(down_fwd(q, SX[s], out)), fore=nrm(down_fwd(q + bend, SX[s], -out * 0.5)), axis=nrm(neutral(down_fwd(q + bend)) + V3(0.0001, 0, 0)), curl=(26, 34, 20),
                                clav=float(clav if clav is not None else 20 * float(smooth(q, 90, 170))))
    return P


def mover(tr, x, L, R, base=0.12, yaw=8):
    """Corpo que se desloca: tronco (y, z, quadril, peito, cabeça), x e pés (dx, y, altura, calcanhar)."""
    ft = {}
    for s, f in (("L", L), ("R", R)):
        ft[s] = foot(s, base, float(f[1]), yaw, float(f[3]), float(f[2]))
        ft[s]["pos"] = ft[s]["pos"] + V3(float(f[0]), 0, 0)
    return body((tr[0], tr[1]), tr[2], tr[3], tr[4], x=float(x), feet=ft)


def run_keys(u, keys, base=0.12, yaw=8, gear=None, arms=True):
    tr, x, a, L, R = keyed(u, keys)
    P = mover(tr, x, L, R, base, yaw)
    if arms:
        goes(P, (float(a[0]), float(a[1])), float(a[2]))
    if gear:
        P["gear"] = gear
    return P


S_ = lambda y=0.0, z=0.0: (y, 0.921 + z, 0, 0, 0)  # em pé
Q_ = lambda y=0.0, z=0.0, d=0.0: (y + 0.10 + d * 0.4, 0.76 + z - d, 28 + 60 * d, 32 + 60 * d, 8)  # pronto para saltar ou amortecendo
T_ = lambda y=0.0, z=0.0: (y - 0.03, 0.952 + z, 3, 0, -4)  # corpo estendido na impulsão
G = lambda y=0.0, z=0.0, h=0, x=0.0: (x, y - 0.02, z, h)  # pé
DOWN_, BACK_, FRONT_, HIGH = (4, 4, 14), (-48, -48, 14), (62, 62, 24), (166, 166, 8)


def marks(u, travel_, n=2, axis=1, along=1):
    """Faixas no chão que correm junto com a passada."""
    def gear(g):
        gap = abs(travel_) / n
        for i in range(-6, 7):
            q = i * gap + ((u * travel_) % gap)
            w = float(smooth(1.35 - abs(q), 0.0, 0.25))
            if w > 0.05:
                if axis == 1:
                    g.box((0, q, 0.002), (0.62 * w, 0.035, 0.004), mat="frame", bevel=0.0, fit=False)
                else:
                    g.box((q, 0, 0.002), (0.035, 0.62 * w, 0.004), mat="frame", bevel=0.0, fit=False)
    return gear


def gait(u, front, rear, lift=0.09, heel=40, duty=0.56, land=0):
    """Passada alternada parada no lugar: apoio vai de `front` a `rear`, balanço volta por cima."""
    out = {}
    for s, ph in (("L", 0.0), ("R", 0.5)):
        k = (u + ph) % 1.0
        if k < duty:
            q = k / duty
            out[s] = (0, mix(front, rear, q), 0, heel * float(smooth(q, 0.55, 1.0)) + land * (1 - float(smooth(q, 0, 0.25))))
        else:
            q = (k - duty) / (1 - duty)
            e = q * q * (3 - 2 * q)
            out[s] = (0, mix(rear, front, e), lift * math.sin(math.pi * q), mix(heel, land, float(smooth(q, 0.1, 0.9))))
    return out


def walk(u, tr, front, rear, base=0.12, sway=0.012, yaw=8, **kw):
    f = gait(u, front, rear, **kw)
    w = math.sin(2 * math.pi * u)
    return mover((tr[0], tr[1] + 0.012 * abs(w), *tr[2:]), -sway * w, f["L"], f["R"], base, yaw)


speed = lambda front, rear, duty=0.56: (rear - front) / duty


# ------------------------------------------------------------------ agachamento com barra
@move("barbell-full-squat", 50)
def _(t):
    return back_squat(t, depth=0.50, lean=36)


@move("wide-stance-barbell-squat", 40)
def _(t):
    return back_squat(t, depth=0.42, lean=34, stance_=0.32, yaw=36, y1=-0.05)


@move("narrow-stance-squats", 50)
def _(t):
    return back_squat(t, depth=0.41, lean=42, stance_=0.09, yaw=8, y1=-0.10)


@move("olympic-squat", 62)
def _(t):
    return back_squat(t, depth=0.53, lean=24, stance_=0.17, yaw=24, y1=-0.06)


def fast_up(u):
    """Descida controlada e subida rápida."""
    return keyed(u, [(0, 0.0), (0.12, 0.0), (0.66, 1.0), (0.84, 0.0), (1, 0.0)])[0]


@move("speed-squats", 50, cycle=20)
def _(u):
    return back_squat(fast_up(u), depth=0.45)


@move("squat-with-chains", 42)
def _(t):
    return back_squat(t, lambda g, at: [chain(g, grips(at) + V3(sx * 0.84, 0, -0.01)) for sx in (-1, 1)], stance_=0.27, yaw=30, y1=-0.06, depth=0.44)


def floor_bands(x=0.62):
    def gear(g, at):
        band_loops(x=x)(g, at)
        for sx in (-1, 1):
            c = V3(sx * x, grips(at)[1], 0.075)
            g.rod(c - V3(0, 0.12, 0), c + V3(0, 0.12, 0), 0.016)
            for q in (-0.14, 0.14):
                g.disc(c + V3(0, q, 0), FWD, 0.075, 0.09, bevel=0.012)
    return gear


@move("squat-with-bands", 42)
def _(t):
    return back_squat(t, floor_bands(0.56), stance_=0.27, yaw=30, y1=-0.06, depth=0.44)


def top_bands(g, at):
    band_loops(2.12, 0.52)(g, at)
    rack(g, 0.0)


@move("reverse-band-power-squat", 22)
def _(t):
    return back_squat(t, top_bands, stance_=0.28, yaw=30, lean=44, y1=-0.05, depth=0.44)


@move("barbell-squat-to-a-bench", 62)
def _(t):
    return box_squat(t, bench=True)


@move("box-squat", 62)
def _(t):
    return box_squat(t)


@move("box-squat-with-chains", 48)
def _(t):
    return box_squat(t, lambda g, at: [chain(g, grips(at) + V3(sx * 0.84, 0, -0.01)) for sx in (-1, 1)])


@move("box-squat-with-bands", 48)
def _(t):
    return box_squat(t, floor_bands(0.56))


@move("reverse-band-box-squat", 22)
def _(t):
    return box_squat(t, top_bands)


@move("speed-box-squat", 48, cycle=20)
def _(u):
    return box_squat(keyed(u, [(0, 0.0), (0.08, 0.0), (0.54, 1.0), (0.66, 1.0), (0.84, 0.0), (1, 0.0)])[0], floor_bands(0.56))


@move("squat-with-plate-movers", 26, 10, cycle=28)
def _(u):
    d, x, xl, zl, xr, zr = keyed(u, [(0, 0, 0, 0, 0, 0, 0), (0.17, 1, 0, 0, 0, 0, 0), (0.33, 0, 0, 0, 0, 0, 0), (0.38, 0, 0.10, 0, 0, 0.18, 0.06), (0.42, 0, 0.18, 0, 0, 0.36, 0), (0.46, 0, 0.34, 0.27, 0.07, 0.42, 0),
                                     (0.5, 0, 0.52, 0.52, 0, 0.52, 0), (0.67, 1, 0.52, 0.52, 0, 0.52, 0), (0.83, 0, 0.52, 0.52, 0, 0.52, 0), (0.88, 0, 0.42, 0.34, 0.06, 0.52, 0), (0.92, 0, 0.34, 0.16, 0, 0.52, 0),
                                     (0.96, 0, 0.18, 0.10, 0, 0.25, 0.07), (1, 0, 0, 0, 0, 0, 0)])
    on_l, on_r = 0.035 * (u < 0.42 or u > 0.92), 0.035 * (0.5 <= u < 0.84)
    P = mover((0.02 + 0.24 * d, 0.905 - 0.40 * d, 34 * d, 32 * d, 10 * d), x - 0.26, (xl - 0.26, 0, zl + on_l, 0), (xr - 0.26, 0, zr + on_r, 0), 0.26, 24)
    b = loaded(P, plate=0.2)
    base = P["gear"]
    P["gear"] = lambda g, at: (base(g, at), g.disc((0.0, 0.0, 0.0175), UP, 0.155, 0.035, bevel=0.005))
    return P


def smith_squat(t, fy=0.0, **kw):
    P = squat(t, kw.get("depth", 0.42), kw.get("lean", 26), kw.get("stance_", 0.20), kw.get("yaw", 22))
    for s in "LR":
        P["foot"][s] = foot(s, kw.get("stance_", 0.20), fy, kw.get("yaw", 22))
    return loaded(P, smith, 0.18, y=0.09)


@move("smith-machine-squat", 48)
def _(t):
    return smith_squat(t, -0.03, lean=22)


@move("chair-squat", 58)
def _(t):
    P = body((0.0, 0.855 - 0.36 * t), 2, 2, 0, feet={s: foot(s, 0.18, -0.38, 18) for s in "LR"})
    return loaded(P, smith, 0.18, y=0.09)


@move("weighted-jump-squat", 50, cycle=20)
def _(u):
    tr, z, h = keyed(u, [(0, S_(), 0, 0), (0.30, Q_(0, 0, 0.10), 0, 0), (0.46, T_(), 0, 24), (0.58, S_(0, 0.17), 0.16, 34), (0.70, (0.0, 0.93, 2, 0, 0), 0, 10), (0.82, Q_(), 0, 0), (1, S_(), 0, 0)])
    return loaded(mover(tr, 0, G(0, z, h), G(0, z, h), 0.20, 18), plate=0.14)


# ------------------------------------------------------------------ barra na frente, atrás ou no alto
def front_rack(P, x=0.25):
    b = look(P)["chest"] + P["Rc"] @ (V3(0, SHO[1] - 0.115, SHO[2] + 0.025) - hd("spine01"))
    for s in "LR":
        P["hand"][s] = dict(pos=b + V3(SX[s] * x, -0.005, 0.0), axis=(-SX[s], 0, 0), fingers=P["Rc"] @ V3(0, 0.75, 0.6), pole=P["Rc"] @ V3(SX[s] * 0.15, -1, -0.35), curl=(40, 45, 25), clav=8, prot=8)
    P["gear"] = lambda g, at: g.barbell(b, plate=0.2)
    return b


@move("front-squat-clean-grip", 58)
def _(t):
    P = squat(t, 0.51, 15, 0.20, 24, 0.0)
    front_rack(P)
    return P


@move("front-barbell-squat-to-a-bench", 56)
def _(t):
    h = look(squat(1.0, 0.40, 20, 0.21, 24, 0.02))["hip"]
    P = squat(t, 0.40, 20, 0.21, 24, 0.02)
    b = front_rack(P)
    for s in "LR":  # braços cruzados sobre a barra
        P["hand"][s] = dict(pos=b + P["Rc"] @ V3(-SX[s] * 0.12, -0.020, 0.030), axis=P["Rc"] @ nrm(V3(-SX[s], 0.25, 0)), fingers=P["Rc"] @ V3(-SX[s] * 0.35, 1, -0.25), pole=P["Rc"] @ V3(SX[s] * 0.5, -1, 0.1), clav=8, prot=16,
                            curl=(36, 44, 26))
    base = P["gear"]
    P["gear"] = lambda g, at: (base(g, at), cross_bench(g, h[1] + 0.05, h[2] - 0.108))
    return P


@move("frankenstein-squat", 56)
def _(t):
    P = squat(t, 0.50, 14, 0.20, 24, 0.0)
    b = front_rack(P)
    for s in "LR":
        P["hand"][s] = dict(up=nrm(V3(SX[s] * 0.03, -1, 0.10)), fore=nrm(V3(SX[s] * 0.02, -1, 0.10)), axis=OVER(s), curl=(8, 8, 5), clav=10, prot=8)
    return P


@move("front-squats-with-two-kettlebells", 38)
def _(t):
    return kb_presses(squat(t, 0.49, 18, 0.23, 28, -0.03), {"L": 0.0, "R": 0.0})


def over_squat(t, x=0.42, depth=0.47):
    """Agachamento com a barra no alto: pega larga, barra sobre o meio dos pés."""
    P = squat(t, depth, 26, 0.23, 28, 0.02)
    at = look(P)
    m = V3(0, 0.03, (at["shoL"][2] + math.sqrt(0.60 ** 2 - (x - 0.17) ** 2)))
    for s in "LR":
        P["hand"][s] = dict(pos=m + V3(SX[s] * x, 0, 0), axis=OVER(s), pole=(SX[s], 0.3, -0.4), clav=18, prot=-6)
    return with_bar(P, plate=0.17, length=1.9)


@move("overhead-squat", 48)
def _(t):
    return over_squat(t)


@move("one-arm-overhead-kettlebell-squats", 36)
def _(t):
    P = squat(t, 0.46, 24, 0.24, 28, 0.0)
    goes(P, 20 + 60 * t, 6, 0.35, "R")
    return kb_presses(P, {"L": 1.0}, high=(0.02, 0.05, 0.575))


@move("barbell-hack-squat", 66)
def _(t):
    P = squat(t, 0.41, 22, 0.19, 20, 0.04)
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=at["hip"][1] + 0.165 - 0.02 * t, x=0.24, reach=0.585), axis=OVER(s), pole=(SX[s] * 0.6, 1, 0), clav=0, prot=-12)
    return with_bar(P, plate=0.165)


@move("jefferson-squats", 40, 10)
def _(t):
    P = body((0.0, 0.915 - 0.40 * t), 6 + 18 * t, 6 + 20 * t, 4, feet={s: foot(s, 0.28, 0.0, 34) for s in "LR"})
    P["Rc"] = P["Rc"] @ rz(-24)
    at = look(P)
    sh = (at["shoL"] + at["shoR"]) / 2
    z = sh[2] - 0.515
    P["hand"]["L"] = dict(pos=(0.0, -0.20, z), axis=FWD, pole=(1, 0.2, 0.2), clav=0)
    P["hand"]["R"] = dict(pos=(0.0, 0.12, z), axis=FWD, pole=(-1, 0.6, 0.2), clav=0, prot=-14)
    P["gear"] = lambda g, at: g.barbell(V3(0, -0.02, z), (0, 1, 0), plate=0.17)
    return P


@move("barbell-side-split-squat", 16)
def _(t):
    P = body((0.02 + 0.17 * t, 0.835 - 0.27 * t), 26 * t, 24 * t, 6 * t, x=0.24 * t, feet=dict(L=foot("L", 0.42, 0.0, 34), R=foot("R", 0.42, 0.0, 10)))
    return loaded(P, y=0.075 - 0.10 * t)


@move("zercher-squats", 56)
def _(t):
    P = squat(t, 0.44, 24, 0.25, 26, -0.02)
    at = look(P)
    b = at["chest"] + P["Rc"] @ V3(0, -0.225, -0.115)
    for s in "LR":
        e = b + V3(SX[s] * 0.155, 0.035, -0.020)
        h = b + P["Rc"] @ V3(SX[s] * 0.035, -0.055, 0.265)
        P["hand"][s] = dict(up=nrm(e - at["sho" + s]), fore=nrm(h - e), axis=P["Rc"] @ nrm(V3(SX[s] * 0.6, 0.75, 0.2)), curl=(70, 80, 50), clav=-2)
    P["gear"] = lambda g, at: (g.barbell(b, plate=0.2), g.disc(b, (1, 0, 0), 0.03, 0.42, "pad", 0.006))
    return P


# ------------------------------------------------------------------ halteres, elástico e cinto
@move("dumbbell-squat", 52)
def _(t):
    P = squat(t, 0.41, 32, 0.19, 20, -0.03)
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=at["sho" + s][1] + 0.05 * t, x=0.31), axis=FWD, pole=(SX[s] * 0.5, 1, 0), clav=0)
    P["gear"] = dumbbells
    return P


@move("dumbbell-squat-to-a-bench", 62)
def _(t):
    h = look(squat(1.0, 0.40, 40, 0.20, 22, -0.05))["hip"]
    P = squat(t, 0.40, 40, 0.20, 22, -0.05)
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=at["sho" + s][1] + 0.08 * t, x=0.32), axis=FWD, pole=(SX[s] * 0.5, 1, 0), clav=0)
    return with_dumbbells(P, lambda g, at: cross_bench(g, h[1] + 0.05, h[2] - 0.108, 0.62))


@move("plie-dumbbell-squat", 26)
def _(t):
    P = body((0.0 + 0.06 * t, 0.86 - 0.31 * t), 8 * t, 6 * t, 2, feet={s: foot(s, 0.33, 0.0, 46) for s in "LR"})
    at = look(P)
    c = V3(0, -0.13 + 0.02 * t, at["shoL"][2] - 0.545)
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.045, 0, 0.0), axis=nrm(V3(-SX[s] * 0.35, -1, 0)), fingers=nrm(V3(-SX[s] * 0.45, 0, -1)), pole=(SX[s], 0.4, 0), clav=0, curl=(35, 45, 30))
    P["gear"] = lambda g, at: g.dumbbell(c - V3(0, 0, 0.07), UP)
    return P


@move("squats-with-bands", 40)
def _(t):
    P = squat(t, 0.41, 28, 0.20, 20, -0.04)
    raise_press(P, 0.0, (0.05, -0.10, 0.12))
    P["gear"] = lambda g, at: foot_band(g, at, 0.20, y=-0.03)
    return P


@move("weighted-squat", 36, 10)
def _(t):
    top = 0.44
    P = body((0.02 + 0.22 * t, 0.905 + top - 0.40 * t), 30 * t, 30 * t, 8 * t, feet={s: foot(s, 0.23, 0.0, 20, z=top) for s in "LR"})
    goes(P, 6 + 62 * t, 8, 0.10)

    def gear(g, at):
        for sx in (-1, 1):
            g.box((sx * 0.25, 0.05, top - 0.035), (0.22, 0.95, 0.07), bevel=0.025)
            for y in (-0.30, 0.40):
                g.beam((sx * 0.25, y, 0.03), (sx * 0.25, y, top - 0.07), 0.05)
                g.box((sx * 0.25, y, 0.02), (0.20, 0.07, 0.04), mat="frame")
        h, R = at["hip"], P["Rp"]
        g.disc(h + R @ V3(0, 0.0, 0.10), R @ UP, 0.158, 0.05, "pad", 0.008)
        c = V3(0, h[1] - 0.10, h[2] - 0.40)
        for q in (-1, 1):
            g.rod(h + R @ V3(q * 0.13, -0.10, 0.09), c + V3(0, 0, 0.10), 0.007, "iron")
        g.disc(c, (1, 0, 0), 0.125, 0.045)
        g.disc(c, (1, 0, 0), 0.03, 0.05, "steel", 0.003)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ uma perna
def pistol(t, fy=0.0):
    """Agacha na perna esquerda com a direita estendida à frente."""
    P = body((0.02 + 0.22 * t, 0.915 - 0.44 * t), 38 * t, 36 * t, 10 * t, x=0.05, feet={"L": foot("L", 0.07, fy, 6), "R": foot("R", 0.12, 0, 6)})
    a = 32 + 50 * t
    P["foot"]["R"] = dict(up=nrm(down_fwd(a)), fore=nrm(down_fwd(a - 2 + 4 * t)), plantar=6, pole=(0, -0.3, 1))
    return P


@move("kettlebell-pistol-squat", 56)
def _(t):
    P = pistol(t)
    at = look(P)
    c = at["chest"] + P["Rc"] @ V3(0, -0.27 - 0.10 * t, 0.0)
    two_on_kb(P, c, V3(1, 0, 0), P["Rc"] @ DOWN, (0.8, 0.3, -1), gap=0.05)
    return P


@move("smith-machine-pistol-squat", 54)
def _(t):
    P = pistol(t, -0.20)
    P["Rp"], P["Rc"], P["Rh"] = rx(24 * t), rx(20 * t), rx(6 * t)
    P["p"] = P["p"] + V3(0, 0, 0)
    h = V3(0.05, 0.02 + 0.12 * t, 0.89 - 0.38 * t)
    P["p"] = h - P["Rp"] @ (V3(0, HIP[1], HIP[2]) - ROOT)
    return loaded(P, smith, 0.18, y=0.09)


@move("weighted-sissy-squat", 66)
def _(t):
    ang = 48 * t  # joelhos à frente, tronco inclinado para trás na mesma linha da coxa
    ft = {s: foot(s, 0.12, 0.0, 6, 30 + 24 * t) for s in "LR"}
    a = (ft["L"]["pos"] + ft["R"]["pos"]) / 2
    kn = a + V3(0, -math.sin(math.radians(8 + 48 * t)), math.cos(math.radians(8 + 48 * t))) * 0.436
    th = math.radians(4 - 42 * t)
    hip = kn + V3(0, -math.sin(th), math.cos(th)) * 0.429
    P = body((hip[1], hip[2]), 4 - 42 * t, 4 - 42 * t, 2 - 28 * t, feet=ft)
    c = look(P)["chest"] + P["Rc"] @ V3(0.04, -0.185, -0.03)
    P["hand"]["L"] = dict(pos=c + P["Rc"] @ V3(0.02, -0.035, 0), axis=P["Rc"] @ UP, fingers=P["Rc"] @ V3(-1, 0, 0.2), pole=P["Rc"] @ V3(1, -0.2, -0.5), flat=True, clav=0, curl=(16, 20, 12))
    P["hand"]["R"] = dict(pos=(-0.42, -0.12, 1.02), axis=UP, pole=(-0.5, 1, -0.3), clav=0)
    P["gear"] = lambda g, at: (g.disc(c, P["Rc"] @ FWD, 0.13, 0.03), post(-0.42, -0.12, 1.45)(g, at))
    return P


def bulgarian(t, z=0.44, y=0.62, lean=10):
    P = body((0.10 + 0.05 * t, 0.86 - 0.33 * t), 6 + lean * t, 5 + lean * t, 4, feet=dict(L=foot("L", 0.10, -0.12, 6), R=foot("R", 0.10, y, 4, 52, z, pole=V3(0, -0.6, -1))))
    return P


@move("one-leg-barbell-squat", 62)
def _(t):
    return loaded(bulgarian(t), lambda g, at: cross_bench(g, 0.68, 0.43), 0.17)


@move("smith-single-leg-split-squat", 62)
def _(t):
    return loaded(bulgarian(t, lean=5), lambda g, at: (cross_bench(g, 0.68, 0.43, 0.8), smith(g, at)), 0.16, y=0.12)


@move("suspended-split-squat", 66)
def _(t):
    P = goes(bulgarian(t, 0.40, 0.60), 20 + 40 * t, 40, 0.10)

    def gear(g, at):
        c = at["ankleR"] + V3(0, 0.03, -0.075)
        top = V3(-0.12, 0.62, 2.25)
        k = c + nrm(top - c) * 0.30
        for q in (-0.055, 0.055):
            g.rod(c + V3(q, 0, 0), k, 0.009, "band")
        g.rod(c - V3(0.06, 0, 0), c + V3(0.06, 0, 0), 0.014, "band")
        g.rod(k, top, 0.011, "band", fit=False)
        g.beam((-0.62, 0.62, 2.28), (0.50, 0.62, 2.28), 0.06, fit=False)
        for sx in (-0.62, 0.50):
            g.beam((sx, 0.62, 0.03), (sx, 0.62, 2.28), 0.06, fit=False)
            g.box((sx, 0.62, 0.025), (0.08, 0.6, 0.05), mat="frame", fit=False)
    P["gear"] = gear
    return P


@move("single-leg-high-box-squat", 28)
def _(t):
    top, k = 0.42, 1 - t
    P = body((0.02 + 0.20 * k, top + 0.915 - 0.42 * k), 34 * k, 26 * k, 2, x=0.05, feet={"L": foot("L", 0.07, 0.0, 6, z=top), "R": foot("R", 0.12, 0, 6)})
    P["foot"]["R"] = dict(up=nrm(down_fwd(6 + 26 * k, -1, 0.10)), fore=nrm(down_fwd(-12 - 10 * k)), plantar=16)
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.03, -0.42, at["shoL"][2] + 0.10 - 0.06 * k + 0.04 * SX[s]), axis=nrm(V3(SX[s] * 0.15, 0, 1)), pole=(SX[s] * 0.6, 0.3, -1), clav=6)

    def gear(g, at):
        g.box((0.03, 0.02, top / 2), (0.40, 0.50, top), mat="step", bevel=0.012)
        for q in (-0.018, 0.018):
            g.rod((q, -0.42, 0.95), (q, -0.42, 2.25), 0.012, "band", fit=False)
        rack(g, -0.05, 0.60, 2.28)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ afundos
@move("barbell-lunge", 62)
def _(t):
    return loaded(lunge_step(t), plate=0.17)


def back_step(t, top=0.0):
    lift, go, low = 0.10 * math.sin(math.pi * min(t / 0.55, 1)), float(smooth(t, 0.0, 0.62)), float(smooth(t, 0.25, 1.0))
    return body((0.30 * go, HIP[2] - 0.012 + top - (0.385 + top * 0.65) * low), 7 * low, 6 * low, 2, feet=dict(L=foot("L", 0.11, -0.02, 8, z=top), R=foot("R", 0.11, -0.02 + 0.68 * go, 6, 62 * go, z=mix(top, 0, go) + lift)))


@move("dumbbell-rear-lunge", 62)
def _(t):
    return carry(back_step(t))


@move("elevated-back-lunge", 66)
def _(t):
    return loaded(back_step(t, 0.13), lambda g, at: g.box((0, -0.03, 0.065), (0.62, 0.42, 0.13), mat="step", bevel=0.012), 0.17)


@move("barbell-walking-lunge", 62, cycle=16)
def _(u):
    return loaded(MOVES["bodyweight-walking-lunge"]["pose"](u), plate=0.17)


LUNGE = lambda y=0.0: (y, 0.555, 5, 4, 0)


def lunge_jump(u, swap=True, arms=True, height=0.14, low=LUNGE()):
    """Salta do afundo; `swap` troca as pernas no ar, senão os pés se juntam e voltam."""
    v = (u * 2) % 1.0 if swap else u
    f, b = ((0, -0.38, 0, 0), (0, 0.36, 0, 58))
    m = (0, 0.02, height, 34)
    keys = [(0, low, 0, (-30, 34, 60), f, b), (0.16, low, 0, (-46, 40, 60), f, b), (0.34, (0, 0.80, 2, 0, 0), 0, (60, 20, 60), (0, -0.36, 0, 20), (0, 0.32, 0, 66)),
            (0.50, S_(0, height), 0, (96, 96, 50) if not swap else (62, 60, 60), m, (0, -0.02, height, 34)), (0.68, (0, 0.78, 2, 0, 0), 0, (24, 50, 60) if swap else (-10, 60, 60), b if swap else f, (0, f[1], 0.02, 6) if swap else b)]
    keys.append((1.0, low, 0, (34, -30, 60) if swap else (-30, 34, 60), b if swap else f, f if swap else b))
    if swap and u >= 0.5:  # segunda metade espelhada
        keys = [(k[0], k[1], k[2], (k[3][1], k[3][0], k[3][2]), k[5], k[4]) for k in keys]
    return run_keys(v, keys, 0.10, 6, arms=arms)


@move("split-squats", 66, 6, cycle=26)
def _(u):
    P = lunge_jump(u, arms=False, height=0.10)
    for s in "LR":
        on_hip(P, s)
    return P


@move("scissors-jump", 66, 6, cycle=26)
def _(u):
    return lunge_jump(u, height=0.17)


@move("split-jump", 66, 6, cycle=20)
def _(u):
    return lunge_jump(u, False, height=0.18)


@move("lunge-sprint", 62, 6, cycle=26)
def _(u):
    return loaded(lunge_jump(u, arms=False, height=0.09), smith, 0.15, y=0.09)


# ------------------------------------------------------------------ subidas
@move("barbell-step-ups", 62)
def _(t):
    P = MOVES["dumbbell-step-ups"]["pose"](t)
    top = 0.42

    def gear(g, at):
        g.box((0, -0.45, top - 0.03), (0.62, 0.42, 0.06), mat="pad", bevel=0.02)
        for sx in (-0.26, 0.26):
            for y in (-0.62, -0.28):
                g.beam((sx, y, 0), (sx, y, top - 0.06), 0.045)
    return loaded(P, gear, 0.16)


def box_hop(u, keys, box, **kw):
    y, x, w, d, h = box
    return run_keys(u, keys, gear=lambda g, at: g.box((x, y, h / 2), (w, d, h), mat="step", bevel=0.012), **kw)


@move("single-leg-push-off", 62, 6, cycle=20)
def _(u):
    h, f = 0.32, (0, -0.30, 0.32, 0)
    return box_hop(u, [(0, (-0.06, 0.85, 16, 16, 4), 0, (-40, -40, 20), f, (0, 0.06, 0, 16)), (0.16, (-0.02, 0.80, 24, 24, 6), 0, (-52, -52, 20), f, (0, 0.06, 0, 8)), (0.40, (-0.26, 1.24, 2, 0, -4), 0, (120, 120, 20), (0, -0.30, h, 22), (0, -0.10, 0.36, 36)),
                       (0.52, (-0.26, 1.42, 0, -2, -6), 0, HIGH, (0, -0.28, h + 0.17, 34), (0, -0.12, 0.52, 40)), (0.68, (-0.22, 1.18, 6, 5, 0), 0, (80, 80, 20), (0, -0.30, h, 8), (0, 0.0, 0.26, 34)),
                       (0.84, (-0.08, 0.90, 14, 14, 4), 0, (10, 10, 20), f, (0, 0.06, 0, 20)), (1, (-0.06, 0.85, 16, 16, 4), 0, (-40, -40, 20), f, (0, 0.06, 0, 16))], (-0.36, 0.0, 0.62, 0.42, h))


@move("bench-sprint", 62, 6, cycle=24)
def _(u):
    h, v = 0.32, (u * 2) % 1.0
    up_, dn = (0, -0.30, h, 0), (0, 0.06, 0, 16)
    keys = [(0, (-0.08, 0.86, 14, 14, 4), 0, (-34, 40, 50), up_, dn), (0.18, (-0.05, 0.82, 20, 20, 6), 0, (-44, 48, 50), up_, dn), (0.42, (-0.20, 1.14, 3, 2, 0), 0, (30, 30, 50), (0, -0.28, h + 0.08, 30), (0, -0.05, 0.24, 34)),
            (0.60, (-0.18, 1.16, 3, 2, 0), 0, (44, 0, 50), (0, -0.05, 0.24, 30), (0, -0.28, h + 0.08, 20)), (0.80, (-0.10, 0.92, 12, 12, 2), 0, (44, -30, 50), (0, 0.06, 0, 24), up_), (1, (-0.08, 0.86, 14, 14, 4), 0, (40, -34, 50), dn, up_)]
    if u >= 0.5:
        keys = [(k[0], k[1], k[2], (k[3][1], k[3][0], k[3][2]), k[5], k[4]) for k in keys]
    return box_hop(v, keys, (-0.36, 0.0, 0.62, 0.42, h))


def side_box(u, cross):
    """Um pé na caixa ao lado do corpo; salta e volta para o mesmo lado ou troca de lado."""
    h = 0.30
    f_on, f_off = (0.13, 0, h, 0), (0.0, 0, 0, 0)
    a, up_, mid = (0.02, 0.85, 12, 12, 4), (0, 1.22, 0, 0, -2), (0, 1.40, 0, -2, -6)
    if not cross:
        return box_hop(u, [(0, a, 0.02, (-34, -34, 20), (0.19, 0, h, 0), (-0.05, 0, 0, 0)), (0.18, (0.05, 0.79, 22, 22, 6), 0.02, BACK_, (0.19, 0, h, 0), (-0.05, 0, 0, 0)), (0.42, up_, 0.17, (120, 120, 20), (0.19, 0, h, 24), (0.02, -0.20, 0.62, 24)),
                           (0.54, mid, 0.19, HIGH, (0.17, 0, h + 0.16, 34), (0.02, -0.26, 0.86, 20)), (0.70, (0, 1.16, 6, 5, 0), 0.12, (80, 80, 20), (0.19, 0, h, 6), (0.0, 0.0, 0.30, 24)), (0.86, (0.02, 0.90, 10, 10, 3), 0.03, (6, 6, 20), (0.19, 0, h, 0), (-0.05, 0, 0, 0)),
                           (1, a, 0.02, (-34, -34, 20), (0.19, 0, h, 0), (-0.05, 0, 0, 0))], (0.0, 0.31, 0.40, 0.55, h))
    v = (u * 2) % 1.0
    # caixa no centro: começa à direita dela (pé esquerdo em cima) e termina à esquerda (pé direito em cima)
    keys = [(0, a, -0.29, (-34, -34, 20), (-0.12, 0, h, 0), (-0.36, 0, 0, 0)), (0.18, (0.05, 0.79, 22, 22, 6), -0.29, BACK_, (-0.12, 0, h, 0), (-0.36, 0, 0, 0)), (0.42, up_, -0.06, (110, 110, 20), (-0.12, 0, h, 24), (-0.06, -0.20, 0.62, 24)),
            (0.54, mid, 0.04, HIGH, (0.06, 0, h + 0.18, 34), (0.04, -0.20, 0.72, 20)), (0.72, (0, 1.14, 6, 5, 0), 0.18, (70, 70, 20), (0.30, 0, 0.24, 24), (0.12, 0, h, 6)), (0.86, (0.02, 0.90, 10, 10, 3), 0.27, (6, 6, 20), (0.36, 0, 0, 0), (0.12, 0, h, 0)),
            (1, a, 0.29, (-34, -34, 20), (0.36, 0, 0, 0), (0.12, 0, h, 0))]
    if u >= 0.5:
        keys = [(k[0], k[1], -k[2], k[3], (-k[5][0], *k[5][1:]), (-k[4][0], *k[4][1:])) for k in keys]
    return box_hop(v, keys, (0.0, 0.0, 0.42, 0.55, h))


@move("single-leg-stride-jump", 20, 6, cycle=20)
def _(u):
    return side_box(u, False)


@move("stride-jump-crossover", 20, 6, cycle=28)
def _(u):
    return side_box(u, True)


@move("side-to-side-box-shuffle", 20, 8, cycle=22)
def _(u):
    h, v = 0.20, (u * 2) % 1.0
    lo = (0.04, 0.80, 16, 16, 4)
    keys = [(0, lo, -0.27, (30, -20, 60), (-0.12, 0, h, 0), (-0.38, 0, 0, 0)), (0.12, (0.05, 0.77, 18, 18, 4), -0.27, (34, -26, 60), (-0.12, 0, h, 0), (-0.38, 0, 0, 0)), (0.50, (0, 1.04, 6, 6, 0), 0.0, (10, 10, 60), (0.10, 0, h + 0.10, 20), (-0.10, 0, h + 0.10, 20)),
            (0.86, lo, 0.26, (-20, 30, 60), (0.38, 0, 0, 0), (0.12, 0, h, 0)), (1, lo, 0.27, (-20, 30, 60), (0.38, 0, 0, 0), (0.12, 0, h, 0))]
    if u >= 0.5:
        keys = [(k[0], k[1], -k[2], (k[3][1], k[3][0], k[3][2]), (-k[5][0], *k[5][1:]), (-k[4][0], *k[4][1:])) for k in keys]
    return box_hop(v, keys, (0.0, 0.0, 0.46, 0.55, h))


# ------------------------------------------------------------------ saltos no lugar
def vertical(u, air, arms, low=0.0, start=S_(), arms0=DOWN_, base=0.13, wide=0.0, heel=34, wind=BACK_, tail=None, h=0.24):
    """Agacha, salta e amortece no mesmo lugar."""
    return run_keys(u, [(0, start, 0, arms0, G(), G()), (0.28, Q_(0, 0, low), 0, wind, G(), G()), (0.43, T_(), 0, tuple(mix(wind, arms, 0.7)), G(0, 0, 24), G(0, 0, 24)), (0.56, air, 0, arms, G(0, h, heel, wide), G(0, h, heel, -wide)),
                        (0.69, (0, 0.925, 2, 0, 0), 0, tuple(mix(arms, arms0, 0.6)), G(0, 0, 12), G(0, 0, 12)), (0.80, Q_(), 0, arms0, G(), G()), (1, start, 0, arms0, G(), G())], base)


def with_arms(P, s, dirs):
    P["hand"][s] = dict(up=nrm(V3(*dirs[0])), fore=nrm(V3(*dirs[1])), axis=nrm(V3(*dirs[2])), curl=(14, 18, 10), clav=dirs[3])


@move("freehand-jump-squat", 50, 6, cycle=20)
def _(u):
    P = vertical(u, S_(0, 0.22), DOWN_, 0.20, h=0.20)
    at = look(P)
    for s in "LR":  # braços cruzados no peito
        P["hand"][s] = dict(pos=at["chest"] + P["Rc"] @ V3(-SX[s] * 0.13, -0.175 - (0.045 if s == "L" else 0.0), 0.03 - 0.02 * SX[s]), axis=P["Rc"] @ nrm(V3(-SX[s] * 0.2, 0, 1)), fingers=P["Rc"] @ V3(-SX[s], 0.1, 0.3), pole=P["Rc"] @ V3(SX[s] * 0.5, -0.4, -1),
                            flat=True, clav=0, prot=10, curl=(12, 14, 10))
    return P


@move("star-jump", 14, 6, cycle=20)
def _(u):
    k = float(smooth(u, 0.44, 0.56) * (1 - smooth(u, 0.60, 0.70)))
    P = vertical(u, S_(0, 0.20), DOWN_, wide=0.34, h=0.26, base=0.15)
    for s in "LR":
        a = math.radians(mix(10, 128, k))
        with_arms(P, s, ((SX[s] * math.sin(a), -0.05, -math.cos(a)), (SX[s] * math.sin(a), -0.10, -math.cos(a)), (0, -1, 0.001), 18 * k))
    return P


@move("rocket-jump", 40, 6, cycle=20)
def _(u):
    return vertical(u, (0, 1.17, 0, -4, -10), HIGH, h=0.25, heel=44)


KICK = (0.43, 0.97, 130)


@move("double-leg-butt-kick", 72, 6, cycle=20)
def _(u):
    tuck = (0, 0.43, 0.94, 126)
    return run_keys(u, [(0, S_(), 0, DOWN_, G(), G()), (0.26, Q_(), 0, BACK_, G(), G()), (0.40, T_(), 0, (70, 70, 30), G(0, 0, 24), G(0, 0, 24)), (0.56, (0, 1.15, 0, 2, 0), 0, (96, 96, 30), tuck, tuck), (0.72, (0, 0.95, 2, 0, 0), 0, (30, 30, 20), G(0, 0.02, 14), G(0, 0.02, 14)),
                        (0.82, Q_(), 0, DOWN_, G(), G()), (1, S_(), 0, DOWN_, G(), G())])


@move("single-leg-butt-kick", 72, 6, cycle=20)
def _(u):
    up_ = (0, -0.30, 0.42, 16)
    return run_keys(u, [(0, (0.0, 0.915, 2, 1, 0), 0.05, (10, 30, 50), G(0, 0, 0, -0.04), up_), (0.26, (0.05, 0.82, 16, 16, 4), 0.05, (-40, -20, 40), G(0, 0, 0, -0.04), up_), (0.40, T_(), 0.05, (60, 60, 40), G(0, 0, 24, -0.04), up_),
                        (0.56, (0, 1.13, 0, 2, 0), 0.05, (92, 92, 40), (-0.04, 0.43, 0.92, 126), (0, -0.28, 0.60, 20)), (0.72, (0, 0.945, 2, 0, 0), 0.05, (40, 40, 40), G(0, 0.02, 14, -0.04), up_), (0.84, (0.05, 0.83, 16, 16, 4), 0.05, (0, 10, 40), G(0, 0, 0, -0.04), up_),
                        (1, (0.0, 0.915, 2, 1, 0), 0.05, (10, 30, 50), G(0, 0, 0, -0.04), up_)])


# ------------------------------------------------------------------ saltos à frente e de lado
def leap(u, y0, y1, h=0.26, z0=0.0, z1=0.0, arms=(130, 130, 14), back_to=True, rebound=None):
    """Salta de y0 para y1 e, se `back_to`, volta andando para o começo."""
    m = (y0 + y1) / 2
    top = max(z0, z1) + h
    keys = [(0, S_(y0, z0), 0, DOWN_, G(y0, z0), G(y0, z0)), (0.18, Q_(y0, z0, 0.06), 0, BACK_, G(y0, z0), G(y0, z0)), (0.30, (y0 - 0.20, 0.90 + z0, 18, 14, 0), 0, (96, 96, 14), G(y0, z0, 30), G(y0, z0, 30)),
            (0.42, (m, 0.80 + top, 24, 22, 4), 0, arms, G(m - 0.06, top + 0.02, 16), G(m - 0.06, top + 0.02, 16)), (0.54, (y1 + 0.16, 0.78 + z1, 32, 32, 8), 0, (60, 60, 14), G(y1, z1), G(y1, z1)), (0.62, Q_(y1, z1, 0.05), 0, (30, 30, 14), G(y1, z1), G(y1, z1)),
            (0.72, S_(y1, z1), 0, DOWN_, G(y1, z1), G(y1, z1))]
    if back_to:
        lift = max(z0, z1) + 0.08
        keys += [(0.82, (m, 0.90 + (z0 + z1) / 2, 6, 6, 4), 0, (16, -10, 20), G(y1, z1), G(m, lift, 10)), (0.91, (y0 - 0.06, 0.90 + z0, 4, 4, 2), 0, (-8, 14, 20), G(m, lift, 10), G(y0, z0)), (1, S_(y0, z0), 0, DOWN_, G(y0, z0), G(y0, z0))]
    else:
        keys += [(1, S_(y1, z1), 0, DOWN_, G(y1, z1), G(y1, z1))]
    return keys


@move("standing-long-jump", 78, 6, cycle=26)
def _(u):
    return run_keys(u, leap(u, 0.60, -0.70, back_to=False), 0.13, gear=lambda g, at: g.box((0, 0.36, 0.003), (0.62, 0.03, 0.006), mat="frame", bevel=0))


@move("bench-jump", 74, 8, cycle=26)
def _(u):
    return run_keys(u, leap(u, 0.62, -0.62, 0.36, back_to=False), 0.13, gear=lambda g, at: cross_bench(g, 0.0, 0.32, 0.8))


@move("dumbbell-seated-box-jump", 72, 8, cycle=28)
def _(u):
    sit = (0.66, 0.56, 10, 8, 2)
    y0, y1, z1 = 0.24, -0.52, 0.40
    P = run_keys(u, [(0, sit, 0, DOWN_, G(y0), G(y0)), (0.10, sit, 0, DOWN_, G(y0), G(y0)), (0.24, (0.58, 0.575, 46, 46, 10), 0, DOWN_, G(y0), G(y0)), (0.36, (y0 - 0.14, 0.90, 14, 12, 0), 0, DOWN_, G(y0, 0, 28), G(y0, 0, 28)),
                     (0.47, (-0.14, 1.30, 24, 20, 4), 0, DOWN_, G(-0.24, 0.56, 14), G(-0.24, 0.56, 14)), (0.57, Q_(y1, z1, 0.05), 0, DOWN_, G(y1, z1), G(y1, z1)), (0.68, S_(y1, z1), 0, DOWN_, G(y1, z1), G(y1, z1)),
                     (0.79, (-0.14, 1.02, 8, 8, 6), 0, DOWN_, G(y1, z1), G(0.10, 0.10, 14)), (0.88, (0.22, 0.88, 14, 14, 6), 0, DOWN_, G(-0.1, 0.42, 12), G(y0)), (0.95, (0.48, 0.70, 34, 32, 8), 0, DOWN_, G(y0), G(y0)), (1, sit, 0, DOWN_, G(y0), G(y0))], 0.13, arms=False)
    at = look(P)
    c = at["chest"] + P["Rc"] @ V3(0, -0.27, 0.0)
    for s in "LR":
        P["hand"][s] = dict(pos=c + P["Rc"] @ V3(SX[s] * 0.055, 0, 0.045), axis=P["Rc"] @ BACK, fingers=P["Rc"] @ V3(0, -0.15, 1), pole=P["Rc"] @ V3(SX[s] * 0.45, 0, -1), curl=(18, 24, 14))
    P["gear"] = lambda g, at: (g.dumbbell(c, P["Rc"] @ UP), cross_bench(g, 0.70, 0.45, 0.8), g.box((0, -0.50, 0.20), (0.62, 0.50, 0.40), mat="step", bevel=0.012))
    return P


def two_boxes(u, a, b):
    """Desce de uma caixa, toca o chão e salta para a outra."""
    ya, yb = 0.86, -0.66
    P = run_keys(u, [(0, S_(ya, a), 0, DOWN_, G(ya, a), G(ya, a)), (0.10, S_(ya, a), 0, DOWN_, G(ya, a), G(ya, a)), (0.20, (ya - 0.22, 0.90 + a, 4, 4, 6), 0, (20, 20, 20), G(ya, a), G(ya - 0.36, a + 0.03, 6)), (0.30, (0.30, 0.90 + a * 0.35, 4, 4, 6), 0, (-20, -20, 20), G(0.26, a * 0.35, 14), G(0.22, a * 0.35, 14)),
                     (0.40, Q_(0.20, 0, 0.06), 0, BACK_, G(0.20), G(0.20)), (0.50, (0.02, 0.91, 14, 10, 0), 0, (100, 100, 14), G(0.20, 0, 30), G(0.20, 0, 30)), (0.62, (-0.32, 0.84 + b + 0.16, 24, 20, 4), 0, (136, 136, 14), G(-0.36, b + 0.16, 14), G(-0.36, b + 0.16, 14)),
                     (0.74, Q_(yb, b), 0, (46, 46, 14), G(yb, b), G(yb, b)), (0.86, S_(yb, b), 0, DOWN_, G(yb, b), G(yb, b)), (1, S_(yb, b), 0, DOWN_, G(yb, b), G(yb, b))], 0.13)
    P["gear"] = lambda g, at: (g.box((0, ya + 0.02, a / 2), (0.62, 0.46, a), mat="step", bevel=0.012), g.box((0, yb + 0.0, b / 2), (0.62, 0.50, b), mat="step", bevel=0.012))
    return P


@move("linear-depth-jump", 76, 8, cycle=26)
def _(u):
    return two_boxes(u, 0.32, 0.32)


@move("depth-jump-leap", 76, 8, cycle=26)
def _(u):
    return two_boxes(u, 0.32, 0.56)


@move("quick-leap", 74, 8, cycle=26)
def _(u):
    y0, y1, b = 0.42, -0.42, 0.34
    ye = -1.10
    P = run_keys(u, [(0, S_(y0), 0, DOWN_, G(y0), G(y0)), (0.14, Q_(y0, 0, 0.06), 0, BACK_, G(y0), G(y0)), (0.25, (y0 - 0.20, 0.90, 16, 12, 0), 0, (96, 96, 14), G(y0, 0, 30), G(y0, 0, 30)), (0.35, (0.0, 0.84 + b + 0.14, 24, 20, 4), 0, (90, 90, 14), G(-0.08, b + 0.14, 14), G(-0.08, b + 0.14, 14)),
                     (0.45, Q_(y1, b, 0.04), 0, BACK_, G(y1, b), G(y1, b)), (0.54, (y1 - 0.12, 0.93 + b, 6, 2, -4), 0, (130, 130, 10), G(y1, b, 28), G(y1, b, 28)), (0.65, (-0.88, 0.94 + b + 0.10, 2, -2, -8), 0, HIGH, G(-0.88, b + 0.10, 34), G(-0.88, b + 0.10, 34)),
                     (0.77, (ye, 0.94, 6, 4, 0), 0, (90, 90, 14), G(ye, 0, 14), G(ye, 0, 14)), (0.85, Q_(ye), 0, (20, 20, 14), G(ye), G(ye)), (0.94, S_(ye), 0, DOWN_, G(ye), G(ye)), (1, S_(ye), 0, DOWN_, G(ye), G(ye))], 0.13)
    P["gear"] = lambda g, at: g.box((0, y1 + 0.0, b / 2), (0.62, 0.50, b), mat="step", bevel=0.012)
    return P


def cone(g, x, y, h=0.22):
    bpy.ops.mesh.primitive_cone_add(radius1=0.085, radius2=0.018, depth=h, vertices=40, location=(x, y, h / 2 + 0.012))
    o = bpy.context.object
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    g._add(o, "band", 0.0, False)
    g.box((x, y, 0.008), (0.20, 0.20, 0.016), mat="band", bevel=0.004, fit=False)


def cones(u, gap, axis=1, sign=1, off=0.5, h=0.22):
    """Fila de cones que passa pelo corpo, como se a câmera acompanhasse os saltos."""
    def gear(g, at):
        for i in range(-3, 4):
            q = (i + off) * gap + sign * u * gap
            if abs(q) < 1.45:
                cone(g, *((0, q) if axis == 1 else (q, 0)), h)
    return gear


def travel_phase(u, a=0.36, b=0.66):
    """Quanto do salto já foi percorrido (0 a 1), só enquanto os pés estão no ar."""
    return float(np.clip((u - a) / (b - a), 0, 1))


def hop_line(u, h=0.24, single=False, arms=(96, 96, 40), wind=(-46, -46, 30), hands=None, low=0.0):
    if single:
        up_ = (0, -0.24, 0.34, 18)
        lo, air = (0.04, 0.83, 18, 16, 4), (-0.02, 0.90 + h, 8, 6, 0)
        return run_keys(u, [(0, lo, 0.05, (0, 20, 50), G(0, 0, 0, -0.04), up_), (0.16, (0.05, 0.80, 20, 18, 4), 0.05, (-44, -30, 40), G(0, 0, 0, -0.04), up_), (0.36, (-0.05, 0.945, 8, 6, 0), 0.05, (60, 60, 40), G(0.02, 0, 28, -0.04), up_),
                            (0.51, air, 0.05, (84, 84, 40), G(-0.02, h + 0.05, 16, -0.04), (0, -0.28, 0.42 + h, 18)), (0.66, (0.0, 0.915, 8, 8, 0), 0.05, (50, 50, 40), G(0, 0, 4, -0.04), up_), (0.82, (0.05, 0.80, 20, 18, 4), 0.05, (10, 20, 40), G(0, 0, 0, -0.04), up_), (1, lo, 0.05, (0, 20, 50), G(0, 0, 0, -0.04), up_)])
    lo = Q_(0, 0, low - 0.02)
    return run_keys(u, [(0, lo, 0, (-10, -10, 30), G(), G()), (0.16, Q_(0, 0, low + 0.02), 0, wind, G(), G()), (0.36, (-0.06, 0.94, 10, 6, 0), 0, tuple(mix(wind, arms, 0.7)), G(0.02, 0, 28), G(0.02, 0, 28)), (0.51, (0, 0.80 + h, 18, 14, 4), 0, arms, G(-0.04, h + 0.02, 18), G(-0.04, h + 0.02, 18)),
                        (0.66, (0.04, 0.90, 14, 12, 4), 0, (40, 40, 30), G(-0.02, 0, 0), G(-0.02, 0, 0)), (0.82, Q_(0, 0, low + 0.03), 0, (10, 10, 30), G(), G()), (1, lo, 0, (-10, -10, 30), G(), G())], 0.13)


@move("front-cone-hops-or-hurdle-hops", 62, 8, cycle=16)
def _(u):
    P = hop_line(u, 0.32)
    P["gear"] = cones(travel_phase(u), 0.80)
    return P


@move("single-leg-hop-progression", 62, 8, cycle=18)
def _(u):
    P = hop_line(u, 0.30, True)
    P["gear"] = cones(travel_phase(u), 0.72, h=0.18)
    return P


@move("frog-hops", 66, 8, cycle=16)
def _(u):
    P = hop_line(u, 0.16, low=0.16)
    at = look(P)
    for s in "LR":  # mãos atrás da cabeça
        P["hand"][s] = dict(pos=at["head"] + P["Rh"] @ V3(SX[s] * 0.075, 0.075, 0.045), axis=P["Rh"] @ nrm(V3(0, 0.25, 1)), fingers=P["Rh"] @ V3(-SX[s] * 0.9, 0.35, 0.2), pole=P["Rc"] @ V3(SX[s], -0.1, 0.3), flat=True, curl=(20, 20, 10), clav=12)
    m = marks(travel_phase(u), 0.80, 1)
    P["gear"] = lambda g, at: m(g)
    return P


def side_hop(u, w=0.34, h=0.26, single=False, keep=True):
    """Vai e volta de lado por cima do obstáculo."""
    v, m = (u * 2) % 1.0, 1 if u < 0.5 else -1
    if single:
        k = -0.12  # o pé de apoio fica na linha do corpo
        up_ = lambda x: (x, 0.10, 0.36, 40)
        lo = (0.04, 0.83, 16, 14, 4)
        keys = [(0, lo, -w, (10, 10, 60), (k - w, -0.02, 0, 0), up_(-w)), (0.18, (0.05, 0.80, 18, 16, 4), -w, (-20, -20, 60), (k - w, -0.02, 0, 0), up_(-w)), (0.38, (0, 0.945, 4, 3, 0), -w * 0.6, (40, 40, 60), (k - w, -0.02, 0, 28), up_(-w * 0.6)),
                (0.54, (0, 0.92 + h, 6, 5, 0), 0, (50, 50, 60), (k, -0.02, h + 0.04, 26), (0, 0.10, 0.42 + h, 40)), (0.70, (0, 0.91, 6, 5, 0), w * 0.8, (30, 30, 60), (k + w, -0.02, 0, 8), up_(w * 0.8)), (0.86, (0.05, 0.80, 18, 16, 4), w, (10, 10, 60), (k + w, -0.02, 0, 0), up_(w)),
                (1, lo, w, (10, 10, 60), (k + w, -0.02, 0, 0), up_(w))]
    else:
        f = lambda x, z=0, q=0: (x, -0.02, z, q)
        lo = Q_()
        keys = [(0, lo, -w, (0, 0, 40), f(-w), f(-w)), (0.18, Q_(0, 0, 0.03), -w, (-40, -40, 30), f(-w), f(-w)), (0.38, (0, 0.92, 8, 5, 0), -w * 0.5, (50, 50, 40), f(-w, 0, 26), f(-w, 0, 26)), (0.54, (0.02, 0.80 + h, 18, 14, 4), 0, (80, 80, 40), f(0, h + 0.04, 18), f(0, h + 0.04, 18)),
                (0.70, (0.03, 0.88, 12, 10, 4), w * 0.8, (40, 40, 40), f(w, 0, 4), f(w, 0, 4)), (0.86, Q_(0, 0, 0.03), w, (10, 10, 40), f(w), f(w)), (1, lo, w, (0, 0, 40), f(w), f(w))]
    if m < 0:
        if single:
            keys = [(a, tr, -x, ar, (-L[0] - 0.24, *L[1:]), (-R[0], *R[1:])) for a, tr, x, ar, L, R in keys]
        else:
            keys = [(a, tr, -x, ar, (-L[0], *L[1:]), (-R[0], *R[1:])) for a, tr, x, ar, L, R in keys]
    return run_keys(v, keys, 0.12)


@move("single-leg-lateral-hop", 18, 8, cycle=24)
def _(u):
    P = side_hop(u, 0.27, 0.28, True)
    P["gear"] = lambda g, at: cone(g, 0, -0.02)
    return P


@move("side-standing-long-jump", 14, 8, cycle=24)
def _(u):
    P = side_hop(u, 0.55, 0.16)
    P["Rc"] = ry(12 * math.sin(4 * math.pi * u) * (1 if u < 0.5 else -1) * (0.5 if (u * 2) % 1 > 0.5 else 1)) @ P["Rc"]
    P["gear"] = lambda g, at: [g.box((sx * 0.55, 0, 0.002), (0.03, 0.55, 0.004), mat="frame", bevel=0) for sx in (-1, 1)]
    return P


@move("lateral-cone-hops", 18, 8, cycle=16)
def _(u):
    k = travel_phase(u, 0.34, 0.66)
    P = hop_line(u, 0.30, arms=(60, 60, 50))
    P["gear"] = cones(k, 0.70, 0, -1)
    return P


@move("side-hop-sprint", 40, 8, cycle=34)
def _(u):
    if u < 0.66:
        P = side_hop(u / 0.66, 0.30, 0.26)
        shift_ = 0.30
        for s in "LR":
            P["foot"][s]["pos"] = P["foot"][s]["pos"] + V3(-shift_ * 0, 0, 0)
    else:
        q = (u - 0.66) / 0.34
        x = -0.30
        P = run_keys(q, [(0, Q_(), x, (0, 0, 40), G(0, 0, 0, x), G(0, 0, 0, x)), (0.22, (-0.12, 0.84, 30, 28, 6), x, (50, -50, 80), G(0.02, 0, 40, x), G(-0.30, 0.26, 10, x)), (0.42, (-0.52, 0.88, 22, 18, 2), x, (0, 0, 84), G(0.10, 0.20, 80, x), G(-0.62, 0, 0, x)),
                         (0.62, (-1.02, 0.90, 16, 13, 2), x, (-50, 50, 84), G(-1.12, 0.32, 10, x), G(-0.64, 0, 50, x)), (0.82, (-1.62, 0.90, 14, 11, 2), x, (0, 0, 84), G(-1.70, 0, 0, x), G(-1.10, 0.24, 84, x)), (1, (-2.2, 0.91, 14, 11, 2), x, (50, -50, 84), G(-1.86, 0.02, 60, x), G(-2.3, 0.34, 10, x))])
    P["gear"] = lambda g, at: cone(g, 0, -0.02)
    return P


@move("lateral-box-jump", 18, 8, cycle=30)
def _(u):
    v, m = (u * 2) % 1.0, 1 if u < 0.5 else -1
    w, b = 0.62, 0.30
    f = lambda x, z=0, h=0: (x, -0.02, z, h)
    keys = [(0, S_(), -w, DOWN_, f(-w), f(-w)), (0.14, Q_(), -w, BACK_, f(-w), f(-w)), (0.26, (0, 0.92, 8, 5, 0), -w * 0.75, (70, 70, 30), f(-w, 0, 26), f(-w, 0, 26)), (0.38, (0.02, 0.84 + b + 0.12, 18, 14, 4), -0.25, (80, 80, 30), f(-0.25, b + 0.14, 16), f(-0.25, b + 0.14, 16)),
            (0.48, Q_(0, b), 0, (30, 30, 30), f(0, b), f(0, b)), (0.60, S_(0, b), 0, DOWN_, f(0, b), f(0, b)), (0.74, (0.04, 0.98, 12, 12, 6), 0.26, (20, -10, 30), f(0.50, 0.06, 6), f(0, b)), (0.86, (0.02, 0.89, 6, 6, 3), 0.52, (0, 14, 30), f(w), f(0.30, b + 0.06, 10)), (1, S_(), w, DOWN_, f(w), f(w))]
    if m < 0:
        keys = [(a, tr, -x, (ar[1], ar[0], ar[2]), (-R[0], *R[1:]), (-L[0], *L[1:])) for a, tr, x, ar, L, R in keys]
    return box_hop(v, keys, (0.0, 0.0, 0.62, 0.50, b))


@move("lateral-bound", 14, 8, cycle=26)
def _(u):
    v, w = (u * 2) % 1.0, 0.50
    # parte apoiado na perna direita, cai na esquerda
    keys = [(0, (0.08, 0.76, 26, 24, 6), -w + 0.06, (30, -30, 60), (-w + 0.02, 0.10, 0.10, 34), (-w + 0.12, -0.02, 0, 0)), (0.16, (0.10, 0.73, 30, 28, 6), -w + 0.05, (44, -44, 60), (-w - 0.02, 0.12, 0.10, 34), (-w + 0.12, -0.02, 0, 0)),
            (0.36, (0.02, 0.88, 12, 10, 2), -w + 0.32, (0, 10, 60), (-0.02, -0.02, 0.16, 12), (-w + 0.12, -0.02, 0, 34)), (0.52, (0.0, 1.02, 8, 6, 2), 0.04, (-20, 30, 60), (0.24, -0.02, 0.18, 10), (-0.20, 0.04, 0.22, 30)),
            (0.68, (0.04, 0.88, 14, 12, 4), w - 0.16, (-30, 40, 60), (w - 0.12, -0.02, 0, 4), (w - 0.40, 0.10, 0.16, 34)), (0.84, (0.10, 0.74, 30, 28, 6), w - 0.06, (-34, 34, 60), (w - 0.12, -0.02, 0, 0), (w - 0.04, 0.12, 0.10, 34)), (1, (0.08, 0.76, 26, 24, 6), w - 0.06, (-30, 30, 60), (w - 0.12, -0.02, 0, 0), (w - 0.02, 0.10, 0.10, 34))]
    if u >= 0.5:
        keys = [(a, tr, -x, (ar[1], ar[0], ar[2]), (-R[0], *R[1:]), (-L[0], *L[1:])) for a, tr, x, ar, L, R in keys]
    return run_keys(v, keys, 0.12)


@move("alternate-leg-diagonal-bound", 30, 8, cycle=24)
def _(u):
    v = (u * 2) % 1.0
    w = 0.26
    keys = [(0, (0.02, 0.84, 18, 14, 2), -w, (44, -44, 80), (-w, 0.24, 0.20, 60), (-w + 0.12, -0.05, 0, 0)), (0.22, (-0.04, 0.86, 16, 12, 2), -w + 0.08, (10, -10, 80), (-w + 0.12, -0.20, 0.30, 24), (-w + 0.12, 0.06, 0, 26)),
            (0.40, (-0.06, 0.98, 12, 8, 0), -0.08, (-44, 44, 80), (0.0, -0.38, 0.46, 14), (-0.14, 0.34, 0.14, 62)), (0.60, (-0.04, 1.03, 12, 8, 0), 0.12, (-48, 48, 80), (0.10, -0.40, 0.40, 8), (0.05, 0.42, 0.28, 74)),
            (0.80, (0.02, 0.88, 16, 12, 2), w - 0.05, (-46, 46, 80), (w - 0.12, -0.12, 0, 0), (w - 0.05, 0.34, 0.26, 72)), (1, (0.02, 0.84, 18, 14, 2), w, (-44, 44, 80), (w - 0.12, -0.05, 0, 0), (w, 0.24, 0.20, 60))]
    if u >= 0.5:
        keys = [(a, tr, -x, (ar[1], ar[0], ar[2]), (-R[0], *R[1:]), (-L[0], *L[1:])) for a, tr, x, ar, L, R in keys]
    P = run_keys(v, keys, 0.12)
    m = marks(((u * 2) // 1 + float(smooth(v, 0.05, 0.85))) / 2, 1.5, 2)
    P["gear"] = lambda g, at: (m(g), g.box((0, 0, 0.003), (0.03, 2.4, 0.006), mat="iron", bevel=0, fit=False))
    return P


# ------------------------------------------------------------------ corrida e coordenação
def run_legs(u, hip=(0.0, 0.90, 8, 7, 1), knee=62, stride_=0.34, arm=40, base=0.10, lift=0.30, heel=62):
    """Corrida no lugar: joelho sobe à frente e o pé passa por trás."""
    f = {}
    for s, ph in (("L", 0.0), ("R", 0.5)):
        k = (u + ph) % 1.0
        if k < 0.40:
            q = k / 0.40
            f[s] = (0, mix(-stride_ * 0.55, stride_ * 0.75, q), 0, 46 * float(smooth(q, 0.4, 1)))
        else:
            q = (k - 0.40) / 0.60
            y, z, h = keyed(q, [(0, stride_ * 0.75, 0.0, 46), (0.34, stride_ * 0.62, lift, heel + 20), (0.66, -stride_ * 0.55, lift * 0.95, 20), (1.0, -stride_ * 0.55, 0.0, 0)])
            f[s] = (0, y, z, h)
    w = math.cos(2 * math.pi * (u - 0.02))
    P = mover((hip[0], hip[1] + 0.03 * abs(math.sin(2 * math.pi * u)), *hip[2:]), 0, f["L"], f["R"], base, 6)
    return goes(P, (-arm * w, arm * w), 86, 0.10)


@move("fast-skipping", 62, 8, cycle=24)
def _(u):
    """Passo e saltito, trocando de perna."""
    v, m = (u * 2) % 1.0, u < 0.5
    st, sw = (0, 0, 0), None
    keys = [(0, (0, 0.905, 5, 4, 0), 0, (-30, 34, 70), (0, -0.16, 0, 0), (0, 0.22, 0.04, 52)), (0.30, (0, 0.915, 5, 4, 0), 0, (0, 4, 70), (0, 0.02, 0, 18), (0, -0.06, 0.18, 40)), (0.50, (-0.01, 0.985, 4, 2, 0), 0, (34, -36, 70), (0, 0.05, 0.055, 30), (0, -0.26, 0.42, 18)),
            (0.70, (0, 0.91, 5, 4, 0), 0, (30, -34, 70), (0, 0.05, 0, 8), (0, -0.28, 0.34, 14)), (1, (0, 0.905, 5, 4, 0), 0, (34, -30, 70), (0, 0.22, 0.04, 52), (0, -0.16, 0, 0))]
    if not m:
        keys = [(k[0], k[1], k[2], (k[3][1], k[3][0], k[3][2]), k[5], k[4]) for k in keys]
    P = run_keys(v, keys, 0.10)
    mk = marks(u, 0.8, 2)
    P["gear"] = lambda g, at: mk(g)
    return P


@move("carioca-quick-step", 12, 8, cycle=20)
def _(u):
    """Desloca-se para a direita da pessoa: a perna esquerda cruza à frente, com o joelho alto, e depois por trás."""
    k = 2 * math.pi * u
    xr, zr, xl, yl, zl, w = keyed(u, [(0, -0.18, 0, 0.16, 0.0, 0, 0), (0.14, -0.06, 0, 0.0, -0.22, 0.30, 24), (0.28, 0.08, 0, -0.34, -0.16, 0, 34), (0.38, -0.05, 0.12, -0.24, -0.10, 0, 16), (0.5, -0.18, 0, -0.10, -0.02, 0, 0),
                                      (0.64, -0.06, 0, 0.0, 0.24, 0.16, -16), (0.78, 0.08, 0, -0.32, 0.20, 0, -24), (0.88, -0.05, 0.12, -0.10, 0.12, 0, -10), (1, -0.18, 0, 0.16, 0.0, 0, 0)])
    P = mover((0.0, 0.875, 4, 3, 0), 0, (xl, yl - 0.02, zl, 12 + 40 * zl), (xr, -0.02, zr, 10), 0.10, 6)
    P["Rp"] = rx(4) @ rz(-w)
    for s in "LR":
        a = math.radians(74 + 6 * math.sin(k))
        with_arms(P, s, ((SX[s] * math.sin(a), -0.18 - 0.006 * SX[s] * w * 1.4, -math.cos(a)), (SX[s] * math.sin(a), -0.55, -math.cos(a) + 0.18), (0, -0.4, 1), 8))
    m = marks(u, 1.04, 2, 0)
    P["gear"] = lambda g, at: m(g)
    return P


@move("single-cone-sprint-drill", 40, 12, cycle=36)
def _(u):
    """Passos curtos e rápidos em volta do cone."""
    P = run_legs((u * 6) % 1.0, (0.02, 0.86, 14, 12, 2), stride_=0.18, lift=0.24, arm=30, heel=30)
    a = 360 * u
    r = rz(a)
    c = V3(0.52, 0, 0)  # o cone fica à esquerda; o corpo gira em volta dele
    for n in ("Rp", "Rc", "Rh"):
        P[n] = r @ P[n]
    P["p"] = r @ (P["p"] - c)
    for s in "LR":
        f = P["foot"][s]
        f["pos"], f["R"], f["pole"] = r @ (f["pos"] - c), r @ f["R"], r @ np.asarray(f["pole"], float)
        if f.get("toes") is not None:
            f["toes"] = r @ f["toes"]
        for n in ("up", "fore", "axis"):
            P["hand"][s][n] = r @ np.asarray(P["hand"][s][n], float)
    P["gear"] = lambda g, at: cone(g, 0, 0, 0.26)
    return P


# ------------------------------------------------------------------ trenó, canga e carregamentos
def pull_line(g, a, b, mat="band", r=0.009):
    g.rod(a, b, r, mat)


@move("sled-push", 66, 8, cycle=16)
def _(u):
    P = walk(u, (0.16, 0.74, 48, 50, 16), 0.02, 0.62, 0.12, lift=0.10, heel=52, land=22)
    at = look(P)
    y = -0.50
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.23, y, 0.80), axis=UP, pole=(SX[s] * 0.6, 0.5, -0.8), clav=0, prot=8)
    m = marks(u, speed(0.02, 0.62), 2)

    def gear(g, at):
        for sx in (-0.23, 0.23):
            g.beam((sx, y - 0.72, 0.04), (sx, y + 0.12, 0.04), 0.055)
            g.beam((sx, y - 0.72, 0.04), (sx, y - 0.84, 0.13), 0.05)
            g.rod((sx, y, 0.05), (sx, y, 1.05), 0.021)
        g.box((0, y - 0.36, 0.085), (0.54, 0.44, 0.04), mat="frame", bevel=0.008)
        g.beam((-0.23, y, 0.30), (0.23, y, 0.30), 0.035)
        g.rod((0, y - 0.36, 0.10), (0, y - 0.36, 0.55), 0.022)
        for i in range(4):
            g.disc((0, y - 0.36, 0.13 + 0.047 * i), UP, 0.19, 0.04)
        m(g)
    P["gear"] = gear
    return P


@move("backward-drag", 104, 8, cycle=16)
def _(u):
    f0, f1 = -0.30, 0.02  # andando de costas, o apoio desliza para a frente
    P = walk(u, (0.20, 0.72, -4, -14, 6), f1, f0, 0.12, lift=0.07, heel=6, land=30)
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + V3(-SX[s] * 0.03, -0.50, -0.27), axis=nrm(V3(0, -0.45, 1)), pole=(SX[s] * 0.5, 0.6, -1), clav=0, prot=12)
    m = marks(u, speed(f1, f0), 1)
    P["gear"] = lambda g, at: (to_sled(g, at, -1.72), m(g))
    return P


@move("sled-drag-harness", 72, 8, cycle=16)
def _(u):
    P = walk(u, (0.02, 0.83, 24, 24, 4), -0.30, 0.30, 0.12, lift=0.10, heel=46)
    goes(P, (-34 * math.cos(2 * math.pi * u), 34 * math.cos(2 * math.pi * u)), 60, 0.10)
    m = marks(u, speed(-0.30, 0.30), 2)

    def gear(g, at):
        y = 1.55
        sled(g, y, -1)
        c, R = at["chest"], at["Rc"]
        for sx in (-1, 1):  # colete
            pts = [c + R @ V3(sx * 0.10, 0.10, -0.12), c + R @ V3(sx * 0.115, 0.055, 0.135), c + R @ V3(sx * 0.115, -0.09, 0.115), c + R @ V3(sx * 0.10, -0.165, -0.10)]
            for a, b in zip(pts, pts[1:]):
                g.rod(a, b, 0.014, "band")
            back_ = c + R @ V3(sx * 0.06, 0.125, -0.10)
            pull_line(g, back_, (sx * 0.22, y - 0.47, 0.13))
        g.rod(c + R @ V3(-0.10, 0.12, -0.11), c + R @ V3(0.10, 0.12, -0.11), 0.014, "band")
        g.rod(c + R @ V3(-0.10, -0.165, -0.10), c + R @ V3(0.10, -0.165, -0.10), 0.014, "band")
        m(g)
    P["gear"] = gear
    return P


@move("bear-crawl-sled-drags", 70, 12, cycle=16)
def _(u):
    f = gait(u, 0.22, 0.60, lift=0.07, heel=36, land=46, duty=0.6)
    for s in "LR":
        f[s] = (*f[s][:3], min(62, max(44, f[s][3] + 30)))
    w = math.sin(2 * math.pi * u)
    P = mover((0.14, 0.575 + 0.008 * abs(w), 88, 92, 62), 0.012 * w, f["L"], f["R"], 0.13, 6)
    at = look(P)
    h = gait(u + 0.5, -0.54, -0.24, lift=0.09, duty=0.6)
    for s in "LR":
        palms(P, s, SX[s] * 0.21, h[s][1], 0.048 + h[s][2])
    m = marks(u, speed(0.22, 0.60, 0.6), 2)

    def gear(g, at):
        y = 1.72
        sled(g, y, -1)
        k = at["hip"] + V3(0, 0.05, 0.10)
        g.disc(at["hip"] + at["Rp"] @ V3(0, 0.0, 0.10), at["Rp"] @ UP, 0.158, 0.05, "pad", 0.008)
        for sx in (-1, 1):
            pull_line(g, k, (sx * 0.22, y - 0.47, 0.13), "iron", 0.007)
        m(g)
    P["gear"] = gear
    return P


@move("yoke-walk", 44, 8, cycle=16)
def _(u):
    P = walk(u, (0.02, 0.868, 6, 7, 0), -0.20, 0.20, 0.13, lift=0.06, heel=26)
    at = look(P)
    b = at["chest"] + P["Rc"] @ (V3(0, hd("spine01")[1] + 0.135, SHO[2] + 0.0) - hd("spine01"))
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.62, b[1] - 0.02, b[2] - 0.06), axis=UP, pole=(SX[s] * 0.4, 0.5, -1), clav=6)
    m = marks(u, speed(-0.20, 0.20), 2)

    def gear(g, at):
        g.rod((-0.70, b[1], b[2]), (0.70, b[1], b[2]), 0.038, "iron")
        for sx in (-0.65, 0.65):
            g.beam((sx, b[1], 0.10), (sx, b[1], 2.0), 0.06)
            g.beam((sx, b[1] - 0.48, 0.12), (sx, b[1] + 0.48, 0.12), 0.065)
            for q in (-0.30, 0.30):
                g.rod((sx * 1.0, b[1] + q, 0.12), (sx * 1.38, b[1] + q, 0.12), 0.02)
                for k in range(2):
                    g.disc((sx * (1.16 + 0.07 * k), b[1] + q, 0.22), (1, 0, 0), 0.17, 0.04)
        g.beam((-0.65, b[1], 2.0), (0.65, b[1], 2.0), 0.06)
        m(g)
    P["gear"] = gear
    return P


@move("sandbag-load", 78, 8, cycle=26)
def _(u):
    P = MOVES["keg-load"]["pose"](u)
    at = look(P)
    ground, plat = V3(0, 0.80, 0.135), V3(0, -0.77, 0.975)
    up, put = float(smooth(u, 0.06, 0.24)), float(smooth(u, 0.70, 0.88))
    held = at["chest"] + P["Rc"] @ V3(0, -0.30, -0.16)
    c = mix(mix(ground, held, up), plat, put)
    grip = lambda s: c + V3(SX[s] * 0.13, -0.115, -0.05 + 0.03 * SX[s])
    if 0.02 < u < 0.90:  # o saco sobe junto com o corpo, sem passar do alcance dos braços
        for _ in range(4):
            for s in "LR":
                d = at["sho" + s] - grip(s)
                c = c + nrm(d) * max(0.0, float(np.linalg.norm(d)) - 0.575)
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.13, -0.115, -0.05 + 0.03 * SX[s]), axis=nrm(V3(0, -0.3, 1)), fingers=nrm(V3(-SX[s] * 0.8, -0.4, -0.3)), pole=(SX[s], 0.5, -0.1), flat=True, clav=0, prot=14, curl=(20, 24, 14))
    tilt = 78 * up * (1 - put)

    def gear(g, at):
        R = rx(0)
        d = nrm(V3(math.cos(math.radians(12 * up * (1 - put))), 0, math.sin(math.radians(12 * up * (1 - put)))))
        g.rod(c - d * 0.27, c + d * 0.27, 0.128, "rope", 0.05)
        for q in (-0.29, 0.29):
            g.rod(c + d * q * 0.92, c + d * q * 1.16, 0.045, "rope", 0.015)
        g.box((0, -0.98, 0.42), (0.75, 0.62, 0.84), mat="step", bevel=0.012)
    P["gear"] = gear
    return P


@move("conans-wheel", 40, 14, cycle=20)
def _(u):
    P = walk(u, (0.02, 0.86, -2, -4, -4), -0.17, 0.17, 0.12, lift=0.06, heel=22)
    at = look(P)
    b = at["chest"] + P["Rc"] @ V3(0, -0.245, -0.12)
    for s in "LR":
        e = b + V3(SX[s] * 0.165, 0.03, -0.035)
        h = b + V3(-SX[s] * 0.02, -0.075 - 0.02 * (s == "L"), 0.13)
        P["hand"][s] = dict(up=nrm(e - at["sho" + s]), fore=nrm(h - e), axis=nrm(V3(-SX[s] * 0.2, -0.1, 1)), curl=(66, 76, 48), clav=-2)
    m = marks(u, speed(-0.17, 0.17), 1)

    def gear(g, at):
        piv = V3(1.65, b[1], b[2])
        g.rod(b - V3(0.62, 0, 0), piv, 0.03, "iron")
        g.disc(b, (1, 0, 0), 0.045, 0.44, "pad", 0.008)
        g.beam((1.65, b[1], 0.03), piv + V3(0, 0, 0.10), 0.09)
        g.disc((1.65, b[1], 0.03), UP, 0.24, 0.06, "frame", 0.01)
        c = V3(-0.52, b[1], b[2])
        for k in range(2):
            g.disc(c - V3(0.045 * k, 0, 0), (1, 0, 0), 0.17, 0.04)
        m(g)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ levantamento olímpico
RK, OV = (-0.195, 0.01), (0.0, 0.585)
SNX = 0.42
OVW = (0.02, 0.545)
FRONT_LOW = (0.17, 0.47, 14, 8, 0)
SNATCH_LOW = (0.17, 0.48, 28, 22, 0)
SQ = 0.0


def front_catch(deep):
    return (0.15, 0.50, 16, 10, 0) if deep else (0.08, 0.77, 10, 4, 0)


def clean_keys(start, bar0, catch, feet_catch=FLAT, plus=0.0):
    """Do ponto de partida até a barra nos ombros e de volta."""
    return [(0, start, bar0, PULL_P, 0, FLAT), (0.08, start, bar0, PULL_P, 0, FLAT), (0.24, (0.05, 0.86, 24, 22, 8), (-0.09, -0.565), PULL_P, 0, FLAT), (0.34, DRIVE, (-0.17, -0.50), PULL_P, 12, TOES), (0.42, (0, 0.93, 0, 0, 0), (-0.21, -0.18), HIGH_P, 14, TOES),
            (0.52, catch, RK, RACK_P, 4, feet_catch), (0.60, catch, RK, RACK_P, 4, feet_catch), (0.74, STAND, RK, RACK_P, 3, FLAT), (0.82, STAND, RK, RACK_P, 3, FLAT), (0.90, (0.02, 0.90, 6, 4, 0), (-0.20, -0.30), HIGH_P, 4, FLAT), (1, start, bar0, PULL_P, 0, FLAT)]


def blocks(z):
    def gear(g, at):
        for sx in (-1, 1):
            g.box((sx * 0.72, -0.18, z / 2), (0.34, 0.44, z), mat="step", bevel=0.012)
    return gear


def lift_cycle(u, keys, extra=None, x=0.27, plate=0.2):
    P = bar_cycle(u, keys, x, plate)
    if extra:
        base = P["gear"]
        P["gear"] = lambda g, at: (base(g, at), extra(g, at))
    return P


ON_BLOCK = (0.22, 0.73, 50, 48, 18)


@move("clean-from-blocks", 62, 6, cycle=28)
def _(u):
    return lift_cycle(u, clean_keys(ON_BLOCK, (-0.04, -0.585), front_catch(True)), blocks(0.27))


@move("split-clean", 66, 6, cycle=30)
def _(u):
    k = clean_keys(FLOOR_, (-0.02, -0.585), (0.0, 0.70, 4, 2, 0), SPLIT_FEET)
    k.insert(8, (0.68, (0, 0.86, 0, 0, 0), RK, RACK_P, 3, STEP_IN))
    return lift_cycle(u, k)


@move("hang-clean", 62, 6, cycle=26)
def _(u):
    return lift_cycle(u, clean_keys((0.07, 0.86, 26, 24, 8), (-0.09, -0.57), front_catch(False)))


@move("hang-clean-below-the-knees", 62, 6, cycle=28)
def _(u):
    return lift_cycle(u, clean_keys((0.22, 0.75, 54, 52, 20), (-0.03, -0.585), front_catch(True)))


@move("clean-pull", 62, 6, cycle=24)
def _(u):
    return lift_cycle(u, [(0, FLOOR_, (-0.02, -0.585), PULL_P, 0, FLAT), (0.08, FLOOR_, (-0.02, -0.585), PULL_P, 0, FLAT), (0.32, KNEE_, (-0.03, -0.585), PULL_P, 0, FLAT), (0.46, (0.05, 0.87, 20, 18, 6), (-0.10, -0.57), PULL_P, 0, FLAT), (0.56, DRIVE, (-0.17, -0.54), PULL_P, 18, TOES),
                          (0.64, DRIVE, (-0.17, -0.53), PULL_P, 22, TOES), (0.76, (0.05, 0.87, 20, 18, 6), (-0.10, -0.57), PULL_P, 0, FLAT), (1, FLOOR_, (-0.02, -0.585), PULL_P, 0, FLAT)])


def snatch_keys(start, bar0, deep):
    c = SNATCH_LOW if deep else (0.10, 0.76, 14, 8, 0)
    o = (0.05, 0.535)
    return [(0, start, bar0, PULL_P, 0, FLAT), (0.07, start, bar0, PULL_P, 0, FLAT), (0.22, (0.06, 0.85, 26, 24, 8), (-0.09, -0.525), PULL_P, 0, FLAT), (0.31, DRIVE, (-0.17, -0.44), PULL_P, 14, TOES), (0.39, (0, 0.94, 0, 0, 0), (-0.22, -0.06), HIGH_P, 14, TOES),
            (0.45, (0.05, 0.80, 8, 5, 0), (-0.12, 0.34), OVER_P, 18, FLAT), (0.52, c, o, OVER_P, 20, FLAT), (0.60, c, o, OVER_P, 20, FLAT), (0.72, STAND, (0.0, 0.545), OVER_P, 20, FLAT), (0.80, STAND, (0.0, 0.545), OVER_P, 20, FLAT),
            (0.86, (0, 0.91, 0, 0, 0), (-0.22, 0.05), HIGH_P, 12, FLAT), (0.92, (0.04, 0.89, 12, 10, 4), (-0.16, -0.46), PULL_P, 0, FLAT), (1, start, bar0, PULL_P, 0, FLAT)]


SN_FLOOR = (0.27, 0.565, 70, 68, 28)


@move("snatch", 62, 6, cycle=30)
def _(u):
    return lift_cycle(u, snatch_keys(SN_FLOOR, (-0.02, -0.535), True), x=SNX)


@move("snatch-from-blocks", 62, 6, cycle=28)
def _(u):
    return lift_cycle(u, snatch_keys((0.22, 0.70, 54, 52, 20), (-0.03, -0.54), True), blocks(0.27), SNX)


@move("power-snatch-from-blocks", 62, 6, cycle=28)
def _(u):
    return lift_cycle(u, snatch_keys((0.22, 0.70, 54, 52, 20), (-0.03, -0.54), False), blocks(0.27), SNX)


def jerk_cycle(u, catch, feet_catch, step=None):
    k = [(0, STAND, RK, RACK_P, 3, FLAT), (0.16, DIP_, RK, RACK_P, 3, FLAT), (0.26, DRIVE, (-0.19, 0.30), OVER_P, 12, TOES), (0.37, catch, (0.0, 0.59), OVER_P, 22, feet_catch), (0.50, catch, (0.0, 0.59), OVER_P, 22, feet_catch)]
    if step:
        k.append((0.57, (0, 0.86, 0, 0, 0), (0.0, 0.59), OVER_P, 22, step))
    return lift_cycle(u, k + [(0.66, STAND, (0.0, 0.59), OVER_P, 22, FLAT), (0.76, STAND, (0.0, 0.59), OVER_P, 22, FLAT), (0.93, STAND, RK, RACK_P, 3, FLAT), (1, STAND, RK, RACK_P, 3, FLAT)])


@move("power-jerk", 46, 6, cycle=22)
def _(u):
    return jerk_cycle(u, (0.05, 0.80, 7, 2, 0), FLAT)


@move("squat-jerk", 54, 6, cycle=26)
def _(u):
    return jerk_cycle(u, (0.16, 0.48, 24, 16, 0), FLAT)


@move("split-jerk", 62, 6, cycle=24)
def _(u):
    return jerk_cycle(u, SPLIT, SPLIT_FEET, STEP_IN)


@move("jerk-dip-squat", 60, 6)
def _(t):
    P = stance(tuple(mix(STAND, (0.0, 0.775, 4, 0, 0), t)), FLAT, 0.13, 10)
    front_rack(P, 0.27)
    return P


def balance(u, dip):
    """Da barra nas costas para o agachamento com ela no alto."""
    y0, z0 = 0.095, 0.045
    back_p = (0.8, 0.2, -1)
    o = (0.05, 0.535)
    k = [(0, STAND, (y0, z0), back_p, 4, FLAT), (0.14, dip, (y0, z0), back_p, 4, FLAT), (0.23, (0, 0.945, 0, 0, 0), (0.05, 0.20), OVER_P, 12, TOES), (0.36, SNATCH_LOW, o, OVER_P, 20, FLAT), (0.50, SNATCH_LOW, o, OVER_P, 20, FLAT), (0.68, STAND, (0.0, 0.545), OVER_P, 20, FLAT),
         (0.78, STAND, (0.0, 0.545), OVER_P, 20, FLAT), (0.94, STAND, (y0, z0), back_p, 4, FLAT), (1, STAND, (y0, z0), back_p, 4, FLAT)]
    P = lift_cycle(u, k, x=SNX, plate=0.17)
    P["Rh"] = P["Rc"] @ rx(6)
    return P


@move("snatch-balance", 58, 6, cycle=24)
def _(u):
    return balance(u, (0.0, 0.80, 4, 2, 0))


@move("heaving-snatch-balance", 58, 6, cycle=24)
def _(u):
    P = balance(u, (0.0, 0.86, 3, 1, 0))
    for s in "LR":
        P["foot"][s] = foot(s, 0.22, -0.02, 26, P["foot"][s] is None and 0 or (18 if 0.18 < u < 0.27 else 0))
    return P


# ------------------------------------------------------------------ levantamento terra em armações
def frame_dead(t, x=0.32, low=0.82, y=-0.03, gear=None, pit=46, axis=lambda s: FWD):
    k = (1 - t)
    P = body((0.20 * k + 0.01, 0.8), pit * k + 1, (pit - 2) * k + 1, 14 * k, feet={s: foot(s, 0.13, 0.0, 12) for s in "LR"})
    at = shift(P, "shoL", (None, None, mix(1.397, low, k)))
    for s in "LR":
        P["hand"][s] = dict(pos=hang(at, s, y=y, x=x), axis=axis(s), pole=(SX[s] * 0.4, 1, 0), clav=0)
    P["gear"] = gear
    return P


@move("trap-bar-deadlift", 52, 10)
def _(t):
    def gear(g, at):
        m = grips(at)
        z = m[2] - 0.045
        pts = [V3(x, m[1] + y, z) for x, y in ((0.32, -0.13), (0.32, 0.13), (0.16, 0.40), (-0.16, 0.40), (-0.32, 0.13), (-0.32, -0.13), (-0.16, -0.40), (0.16, -0.40))]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            g.rod(a, b, 0.017)
        for s in "LR":
            sx, h = SX[s], at["grip" + s]
            g.rod(h - V3(0, 0.07, 0), h + V3(0, 0.07, 0), 0.016, "iron")
            for q in (-0.07, 0.07):
                g.rod(h + V3(0, q, 0), h + V3(0, q, -0.045), 0.010)
            g.rod((sx * 0.32, m[1], z), (sx * 0.80, m[1], z), 0.022)
            for q in (0.52, 0.565):
                g.disc((sx * q, m[1], z), (1, 0, 0), 0.20, 0.038)
    return frame_dead(t, 0.32, 0.825, gear=gear)


@move("rickshaw-deadlift", 48, 10)
def _(t):
    def gear(g, at):
        m = grips(at)
        z = m[2]
        for sx in (-1, 1):
            g.beam((sx * 0.34, m[1] - 0.62, z), (sx * 0.34, m[1] + 0.62, z), 0.045)
            g.rod((sx * 0.34, m[1] - 0.07, z), (sx * 0.34, m[1] + 0.07, z), 0.03, "iron")
            for y in (-0.58, 0.58):
                g.beam((sx * 0.34, m[1] + y, z), (sx * 0.34, m[1] + y, z - 0.18), 0.045)
                g.rod((sx * 0.34, m[1] + y, z - 0.06), (sx * 0.62, m[1] + y, z - 0.06), 0.02)
                for k in range(2):
                    g.disc((sx * (0.43 + 0.05 * k), m[1] + y, z - 0.06), (1, 0, 0), 0.16, 0.04)
        g.beam((-0.34, m[1] + 0.60, z), (0.34, m[1] + 0.60, z), 0.045)
        g.beam((-0.34, m[1] - 0.60, z), (0.34, m[1] - 0.60, z), 0.045)
    return frame_dead(t, 0.34, 0.86, gear=gear)


@move("car-deadlift", 56, 10)
def _(t):
    def gear(g, at):
        m = grips(at)
        piv = V3(0, -1.75, 0.16)
        for sx in (-1, 1):
            h = V3(sx * 0.35, m[1], m[2])
            a = V3(sx * 0.35, piv[1], piv[2])
            g.beam(a, h + (h - a) * 0.10, 0.05)
            g.rod(h - V3(0, 0.07, 0), h + V3(0, 0.07, 0), 0.032, "iron")
            g.beam(a + V3(0, 0, -0.13), a, 0.06)
        g.beam((-0.42, piv[1], piv[2]), (0.42, piv[1], piv[2]), 0.05)
        e = nrm(V3(0, m[1], m[2]) - piv)
        n = V3(0, -e[2], e[1])
        c = piv + e * 0.62 + n * 0.05
        R = np.stack([V3(1, 0, 0), e, np.cross(V3(1, 0, 0), e)], 1)
        g.box(c, (0.72, 0.95, 0.045), R, "step", 0.01)
        g.box(c + n * 0.18, (0.62, 0.86, 0.26), R, "iron", 0.09)  # carroceria simplificada
        g.box(c + n * 0.36 + e * -0.04, (0.52, 0.42, 0.17), R, "frame", 0.07)
        for sx in (-1, 1):
            for q in (-0.27, 0.27):
                g.disc(c + e * q + n * 0.09 + V3(sx * 0.32, 0, 0), (1, 0, 0), 0.105, 0.07, "pad", 0.015)
    return frame_dead(t, 0.35, 0.90, gear=gear)


@move("leverage-deadlift", 52, 10)
def _(t):
    def gear(g, at):
        m = grips(at)
        for sx in (-1, 1):
            piv, h = V3(sx * 0.42, 1.15, 0.30), V3(sx * 0.42, m[1] - 0.05, m[2])
            g.beam(piv, h, 0.05)
            g.rod((sx * 0.33, m[1] - 0.07, m[2]), (sx * 0.33, m[1] + 0.07, m[2]), 0.018, "iron")
            for q in (-0.07, 0.07):
                g.rod((sx * 0.33, m[1] + q, m[2]), (sx * 0.42, m[1] + q * 0.4, m[2]), 0.012, "iron")
            g.disc(mix(piv, h, 0.72) + V3(sx * 0.065, 0, 0), (1, 0, 0), 0.17, 0.05)
            g.beam(piv, (sx * 0.42, 1.15, 0.03), 0.07)
            g.box((sx * 0.42, 0.55, 0.025), (0.07, 1.4, 0.05), mat="frame")
        g.beam((-0.42, 1.15, 0.30), (0.42, 1.15, 0.30), 0.055)
    return frame_dead(t, 0.33, 0.84, gear=gear)


@move("cable-deadlifts", 34, 10)
def _(t):
    def gear(g, at):
        side_posts(g, 0.0, 0.14, 0.95, 1.7)
        for s in "LR":
            handle(g, at, s, V3(SX[s] * 0.95, 0.0, 0.14))
    return frame_dead(t, 0.31, 0.86, gear=gear)


@move("one-arm-side-deadlift", 34, 10)
def _(t):
    P = frame_dead(t, 0.33, 0.815, 0.0)
    P["hand"]["R"] = dict(up=nrm(V3(-0.30, 0.0, -1)), fore=nrm(V3(-0.12, -0.25, -1)), axis=FWD, curl=(26, 34, 20))
    P["gear"] = lambda g, at: g.barbell(at["gripL"], (0, 1, 0), plate=0.2, length=1.6)
    return P


# ------------------------------------------------------------------ máquinas
def narrow_feet(P, x=0.078):
    for s in "LR":
        P["foot"][s]["pos"] = V3(SX[s] * x, *P["foot"][s]["pos"][1:])
    return P


@move("narrow-stance-hack-squats", 62, 10)
def _(t):
    return narrow_feet(MOVES["hack-squat"]["pose"](t))


@move("narrow-stance-leg-press", 66, 12)
def _(t):
    return narrow_feet(MOVES["leg-press"]["pose"](t))


@move("single-leg-leg-extension", 58, 10)
def _(t):
    P = MOVES["leg-extensions"]["pose"](t)
    f = down_fwd(-6)
    P["foot"]["R"] = dict(up=nrm(V3(-0.03, -1, 0.02)), fore=nrm(f), plantar=-4)
    base = P["gear"]

    def gear(g, at):
        k = dict(at)
        d = at["kneeL"] - at["kneeR"] - V3(0.22, 0, 0)
        k["kneeR"], k["ankleR"] = V3(-at["kneeL"][0], *at["kneeL"][1:]), V3(-at["ankleL"][0], *at["ankleL"][1:])
        base(g, k)
    P["gear"] = gear
    return P


@move("lying-machine-squat", 66, 14)
def _(t):
    R = rx(-84)
    u = R @ UP
    e = 1 - t  # t=0 estendido? não: começa dobrado e empurra
    ank = V3(0, -0.98, 0.52)
    hip = V3(0, ank[1] + 0.50 + 0.34 * t, 0.555)
    P = free_body(hip, R, R, rx(-74))
    for s in "LR":
        P["foot"][s] = dict(pos=ank + V3(SX[s] * 0.16, 0, 0.0), R=rz(SX[s] * 6) @ rx(-90), pole=V3(SX[s] * 0.3, -0.1, 1))
    at = look(P)
    for s in "LR":
        P["hand"][s] = dict(pos=at["sho" + s] + V3(SX[s] * 0.10, 0.03, 0.20), axis=nrm(V3(0, 1, 0.1)), pole=(SX[s], -0.7, -0.4), clav=2)

    def gear(g, at):
        c = at["hip"] + R @ V3(0, 0.145, 0.20)
        g.box(c, (0.36, 0.07, 0.95), R, bevel=0.025)
        for s in "LR":
            q = at["sho" + s] + V3(-SX[s] * 0.03, 0.115, 0.02)
            g.box(q, (0.11, 0.07, 0.20), R @ rx(90), bevel=0.025)
            h = at["grip" + s]
            g.rod(h - at["axis" + s] * 0.07, h + at["axis" + s] * 0.07, 0.015, "iron")
            g.rod(h + at["axis" + s] * 0.07, q, 0.012, "iron")
            sx = SX[s]
            g.beam((sx * 0.24, -1.0, 0.33), (sx * 0.24, 1.02, 0.33), 0.05)
            for y in (-1.0, 0.95):
                g.beam((sx * 0.24, y, 0.03), (sx * 0.24, y, 0.33), 0.05)
            for k in (-0.26, 0.30):
                g.disc((sx * 0.20, c[1] + k, 0.375), (1, 0, 0), 0.03, 0.05, "iron", 0.004)
        g.box((0, -1.105, 0.52), (0.62, 0.04, 0.56), mat="step", bevel=0.01)
        g.beam((-0.24, -1.13, 0.30), (0.24, -1.13, 0.30), 0.05)
        for y in (-1.0, 0.95):
            g.beam((-0.24, y, 0.06), (0.24, y, 0.06), 0.05)
        g.tower(0, 1.13, 1.25, -1)
    P["gear"] = gear
    return P


@move("smith-machine-leg-press", 58, 14)
def _(t):
    """Começa com os joelhos no peito e empurra a barra para cima."""
    P = body((0, 0.115), -98 + 6 * t, -90, -84)
    z = 0.115 + 0.44 + 0.39 * t
    y = 0.06
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.13, y + 0.03, z), R=rz(SX[s] * 4) @ rx(-178), pole=V3(SX[s] * 0.45, 1, 0.1))
        at = look(P)
        P["hand"][s] = dict(pos=(SX[s] * 0.44, at["shoL"][1] - 0.44, 0.030), axis=(-SX[s], 0, 0), fingers=FWD, pole=(SX[s], 0, 0.3), flat=True, clav=0)

    def gear(g, at):
        b = V3(0, at["ankleL"][1] - 0.06, at["ankleL"][2] + 0.105)
        g.barbell(b, plate=0.16)
        smith(g, dict(at, gripL=b, gripR=b))
        mat_(-0.35, 0.95)(g)
    P["p"] = P["p"] + V3(0, 0, 0.034)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ quadril em pé
def ankle_cuff(g, at, s, tgt, band):
    a = at["ankle" + s] + V3(0, 0, 0.055)
    g.disc(a, nrm(at["knee" + s] - at["ankle" + s]), 0.056, 0.05, "pad" if not band else "band", 0.008)
    if band:
        for q in (-0.015, 0.015):
            g.rod(a + V3(0, q, 0), np.asarray(tgt, float) + V3(0, q, 0), 0.007, "band")
    else:
        g.cable(a, tgt)


def adduction(t, band):
    P = body((0.0, 0.905), 0, 0, 0, x=-0.05)
    P["foot"]["R"] = foot("R", 0.12, 0.0, 8, z=0.0)
    P["p"] = P["p"] + V3(0, 0, 0.012)
    a = math.radians(30 - 48 * t)
    P["foot"]["L"] = dict(up=nrm(V3(math.sin(a), -0.10 - 0.18 * t, -math.cos(a))), fore=nrm(V3(math.sin(a), -0.02 - 0.18 * t, -math.cos(a))), pole=(0, -1, 0), plantar=4)
    P["hand"]["R"] = dict(pos=(-0.52, -0.08, 1.05), axis=UP, pole=(-0.4, 1, -0.5), clav=0)
    P["hand"]["L"] = on_hip(P, "L")["hand"]["L"]
    tgt = V3(1.0, 0.02, 0.15)

    def gear(g, at):
        post(-0.52, -0.08, 1.35)(g, at)
        if band:
            g.beam((1.04, 0.02, 0.03), (1.04, 0.02, 1.2), 0.07)
            g.box((1.04, 0.02, 0.025), (0.40, 0.42, 0.05), mat="frame")
            g.disc(tgt + V3(0.04, 0, 0), UP, 0.055, 0.03, "band", 0.006)
        else:
            one_pulley(g, 1.0, 0.02, 0.15, 1.7)
        ankle_cuff(g, at, "L", tgt, band)
    P["gear"] = gear
    return P


@move("band-hip-adductions", 14, 8)
def _(t):
    return adduction(t, True)


@move("cable-hip-adduction", 14, 8)
def _(t):
    return adduction(t, False)


@move("hip-flexion-with-band", 64, 8)
def _(t):
    P = body((0.0, 0.915), 0, 0, 0, x=-0.03)
    P["foot"]["R"] = foot("R", 0.11, 0.0, 8)
    a = 3 + 85 * t
    P["foot"]["L"] = dict(up=nrm(down_fwd(a, 1, 0.03)), fore=nrm(down_fwd(-26 + 24 * t)), pole=(0, -1, 0.2), plantar=-6)
    for s in "LR":
        on_hip(P, s)

    def gear(g, at):
        tgt = V3(0.12, 0.92, 0.16)
        g.beam((0.12, 0.96, 0.03), (0.12, 0.96, 1.25), 0.07)
        g.box((0.12, 0.96, 0.025), (0.42, 0.42, 0.05), mat="frame")
        g.disc(tgt + V3(0, 0.04, 0), UP, 0.055, 0.03, "band", 0.006)
        ankle_cuff(g, at, "L", tgt, True)
    P["gear"] = gear
    return P


# ------------------------------------------------------------------ pneu
@move("tire-flip", 74, 8, cycle=28)
def _(u):
    """Levanta, apoia o joelho, troca as mãos e empurra até o pneu tombar."""
    r, w = 0.56, 0.24
    ang, tr, L, R, hy = keyed(u, [(0, 0, (0.30, 0.50, 66, 74, 30), G(0.20), G(0.20), 0), (0.08, 0, (0.30, 0.50, 66, 74, 30), G(0.20), G(0.20), 0), (0.30, 38, (0.02, 0.79, 36, 38, 10), G(0.10, 0, 20), G(0.10, 0, 20), 0),
                                  (0.42, 52, (-0.24, 0.80, 18, 20, 4), G(-0.04, 0, 26), (0, -0.52, 0.34, 16), 0.3), (0.56, 72, (-0.52, 0.83, 22, 22, 2), G(-0.28, 0, 34), G(-0.68, 0, 0), 1), (0.72, 90, (-0.72, 0.84, 26, 24, 2), G(-0.96), G(-0.48, 0, 38), 1),
                                  (0.82, 128, (-0.80, 0.87, 16, 14, 4), G(-0.96), G(-0.52, 0, 40), 1), (0.90, 180, (-0.80, 0.89, 10, 8, 6), G(-0.96), G(-0.60, 0, 34), 1), (1, 180, (-0.80, 0.90, 8, 6, 6), G(-0.96), G(-0.60, 0, 34), 1)])
    P = mover(tr, 0, L, R, 0.17, 12)
    a = math.radians(ang)
    piv = V3(0, -0.36 - 2 * r, 0) if ang <= 90 else V3(0, -0.36 - 2 * r - w, 0)
    b = math.radians(min(ang, 90)) if ang <= 90 else math.radians(ang - 90)
    if ang <= 90:  # gira na borda de longe
        e, n = V3(0, math.cos(b), math.sin(b)), V3(0, -math.sin(b), math.cos(b))
        c = piv + e * r + n * w / 2
    else:
        e, n = V3(0, -math.sin(b), math.cos(b)), V3(0, -math.cos(b), -math.sin(b))
        c = piv + e * r - n * w / 2
    at = look(P)
    low = c + e * (r + 0.012) - n * w * 0.36
    push = c + e * r * 0.62 - n * (w / 2 + 0.02)
    for s in "LR":
        p = mix(low, push, hy) + V3(SX[s] * 0.24, 0, 0)
        go = float(smooth(ang, 96, 130))
        p = mix(p, at["sho" + s] + P["Rc"] @ V3(SX[s] * 0.05, -0.22, -0.42), go)
        d = p - at["sho" + s]
        if np.linalg.norm(d) > 0.55:
            p = at["sho" + s] + nrm(d) * 0.55
        P["hand"][s] = dict(pos=p, axis=nrm(mix(UNDER(s), OVER(s), hy) + V3(0, 0, 0.05)), fingers=nrm(mix(mix(-n * 0.3 - e * 0.9, UP * 0.9 + FWD * 0.3, hy), DOWN, go)), pole=(SX[s] * 0.7, 0.8, -0.2), clav=0, curl=(24, 30, 18), flat=hy > 0.5)

    def gear(g, at):
        # pneu: anéis de banda e um miolo vazado
        N = 36
        for i in range(N):
            k = 2 * math.pi * (i + 0.5) / N
            d = V3(1, 0, 0) * math.cos(k) + e * math.sin(k)
            tn = -V3(1, 0, 0) * math.sin(k) + e * math.cos(k)
            Rm = np.stack([d, tn, np.cross(d, tn)], 1)
            g.box(c + d * (r - 0.085), (0.15, 2 * math.pi * r / N * 1.06, w * 0.96), Rm, "pad", 0.02, fit=i % 6 == 0)
            g.box(c + d * (r - 0.012), (0.035, 2 * math.pi * r / N * 0.62, w * 0.86), Rm, "iron", 0.006, fit=False)
    P["gear"] = gear
    return P
