"""Mobilidade: alongamentos, círculos, parceiro e rolo. Usa os blocos dos demais arquivos."""


# ------------------------------------------------------------------ blocos
def place(P, R, at=(0, 0, 0)):
    """Gira a postura inteira em torno da origem e a leva até `at`."""
    P["p"] = R @ np.asarray(P["p"], float) + np.asarray(at, float)
    for n in ("Rp", "Rc", "Rh"):
        P[n] = R @ P[n]
    for part, turn, spin in (("foot", ("up", "fore", "pole"), ("R", "toes")), ("hand", ("up", "fore", "pole", "axis", "fingers"), ())):
        for s in "LR":
            m = P[part][s]
            for n in turn + spin:
                if m.get(n) is not None:
                    m[n] = R @ np.asarray(m[n], float)
            if m.get("pos") is not None:
                m["pos"] = R @ np.asarray(m["pos"], float) + np.asarray(at, float)
    return P


def touch(P, s, pos, n, f, pole, clav=0, curl=(10, 12, 8), flat=True, **kw):
    """Mão em `pos` com a palma voltada para `n` e os dedos para `f`."""
    P["hand"][s] = dict(pos=np.asarray(pos, float), axis=np.cross(nrm(n), nrm(f)) * SX[s], fingers=nrm(f), pole=np.asarray(pole, float), flat=flat, clav=clav, curl=curl, **kw)
    return P


def in_reach(P, limit=0.507, sides="LR"):
    """Aproxima do ombro as mãos cujo ponto ainda está fora do alcance."""
    at = look(P)
    for s in sides:
        m = P["hand"][s]
        d = m["pos"] - at["sho" + s]
        m["pos"] = at["sho" + s] + nrm(d) * min(limit, float(np.linalg.norm(d)))
    return P


HOLD = (34, 40, 24)
X = lambda s, x=1.0: V3(SX[s] * x, 0, 0)
IN = lambda s: V3(-SX[s], 0, 0)


def assist(P, xy, yaw, hands, kneel=True, reach=0.52):
    """Parceiro ajoelhado ou em pé que se inclina só o necessário para alcançar os pontos. `hands`: lado -> (ponto, palma, dedos)."""
    def make(c):
        if kneel:
            Q = tall_kneel(c * 0.30, c * 0.70, c * 0.15, 0.0)
            Q["p"] = Q["p"] + V3(0, 0, 0.012)
        else:
            Q = body((0.16 * c / 60, 0.915), c * 0.75, c, c * 0.45)
        return place(Q, rz(yaw), (*xy, 0))

    def over(c):
        at = look(make(c))
        return max(float(np.linalg.norm(np.asarray(h[0], float) - at["sho" + s])) for s, h in hands.items()) - reach
    grid = [0, 12, 24, 36, 48, 60, 72, 84]
    v = [over(c) for c in grid]
    i = next((k for k in range(len(grid)) if v[k] <= 0), None)
    if i is None:
        c = grid[int(np.argmin(v))]
    elif i == 0:
        c = 0
    else:
        c = bisect(lambda q: -over(q), grid[i - 1], grid[i])
    Q = make(c)
    side = Q["Rp"] @ V3(1, 0, 0)
    for s, h in hands.items():
        touch(Q, s, h[0], h[1], h[2], side * SX[s] * 0.8 + V3(0, 0, -0.6), curl=HOLD)
    P["partner"] = Q
    return P


def on_back(pel=-90, chest=None, head=-87, y=0.0, z=0.105, arms=True):
    """Deitado de costas, cabeça em +Y."""
    P = body((y, z), pel, chest, head)
    for s in "LR":
        flat_leg(P, s, y)
        if arms:
            touch(P, s, (SX[s] * 0.36, y + 0.0, 0.042), DOWN, FWD, (SX[s], 0, 0.3))
    return P


def flat_leg(P, s, y=0.0, x=0.10, z=0.078, toe=-78):
    P["foot"][s] = dict(pos=(SX[s] * x, y - 0.858, z), R=rz(SX[s] * 8) @ rx(toe), pole=V3(SX[s] * 0.2, 0, 1))
    return P


def bent_leg(P, s, y=0.0, x=0.13):
    P["foot"][s] = foot(s, x, y - 0.46, 8, pole=V3(SX[s] * 0.15, -0.3, 1))
    return P


air = lambda a, x=0.0: V3(x, -math.cos(math.radians(a)), math.sin(math.radians(a)))


def air_leg(P, s, a, phi=0.0, x=0.0, xs=None, plantar=0):
    """Deitado de costas: coxa a `a` graus do chão e joelho dobrado em `phi`."""
    P["foot"][s] = dict(up=nrm(air(a, x)), fore=nrm(air(a - phi, x if xs is None else xs)), plantar=plantar, pole=air(a + 90))
    return P


def wide_arms(P, y=None, z=0.042, out=0.55):
    at = look(P)
    for s in "LR":
        sh = at["sho" + s]
        touch(P, s, (sh[0] + SX[s] * out, sh[1] if y is None else y, z), DOWN, X(s), (0, 1, 0.3))
    return P


def floor_sit(pel=-4, chest=None, head=0.0, y=0.0, legs="long"):
    P = body((y, 0.112), pel, chest, head)
    for s in "LR":
        if legs == "long":
            flat_leg(P, s, y)
        elif legs == "bent":
            bent_leg(P, s, y, 0.14)
        else:  # plantas dos pés unidas
            P["foot"][s] = dict(pos=(SX[s] * 0.045, y - 0.36, 0.075), pole=V3(SX[s], -0.15, 0.35), R=rz(SX[s] * 50) @ ry(SX[s] * 62) @ rx(0))
    return P


def on_belly(chest=90, head=70, y=0.0, z=0.138):
    """De bruços, cabeça em -Y."""
    P = body((y, z), 90, chest, head)
    for s in "LR":
        P["foot"][s] = dict(up=nrm(V3(SX[s] * 0.05, 1, -0.05)), fore=nrm(V3(0, 1, -0.02)), plantar=62, pole=DOWN)
    return P


def pillow_arms(P):
    at = look(P)
    for s in "LR":
        touch(P, s, (SX[s] * 0.12, at["head"][1] - 0.12, 0.045), DOWN, IN(s) + FWD * 0.4, (SX[s], -0.3, 0.1))
    return P


def on_fours(th=0.0, pel=86, chest=None, head=None, knee_y=0.24, x=0.11):
    """Quatro apoios; `th` leva o quadril em direção aos calcanhares."""
    a = math.radians(th)
    chest = pel if chest is None else chest
    P = body((knee_y + L_THIGH * math.sin(a), 0.068 + L_THIGH * math.cos(a)), pel, chest, chest - 22 if head is None else head)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * x, knee_y + 0.415, 0.090), R=rx(164), pole=V3(0, -1, -0.45))
    return P


def plant(P, y=None, x=0.19, sides="LR"):
    at = look(P)
    for s in sides:
        palms(P, s, SX[s] * x, at["sho" + s][1] - 0.02 if y is None else y, 0.045)
    return P


def nape(P, k=0.0, low=0.0):
    """Mãos atrás da cabeça; k=0 cotovelos à frente e k=1 bem abertos."""
    at = look(P)
    R = P["Rh"]
    for s in "LR":
        touch(P, s, at["head"] + R @ V3(SX[s] * 0.045, 0.105, 0.055 - low), R @ FWD, R @ V3(-SX[s], 0.15, 0.45), P["Rc"] @ mix((SX[s] * 0.7, -1, 0.25), (SX[s], 0.45, 0.15), k), clav=12, curl=(18, 20, 10))
    return P


def swiss(g, c, r=0.29):
    g.ball(c, r, "step")


def chair(g, y=0.0, top=0.46, x=0.0, back=0.20, R=None):
    R = np.eye(3) if R is None else R
    o = V3(x, y, 0)
    q = lambda *v: o + R @ V3(*v)
    g.box(q(0, back - 0.23, top - 0.022), (0.42, 0.44, 0.044), R, "step", 0.012)
    for sx in (-0.18, 0.18):
        g.rod(q(sx, back - 0.42, 0), q(sx, back - 0.42, top - 0.04), 0.014)
        g.rod(q(sx, back, 0), q(sx, back + 0.03, top + 0.44), 0.014)
    g.box(q(0, back + 0.022, top + 0.33), (0.40, 0.03, 0.22), R, "step", 0.012)


def chair_sit(pel=0, chest=None, head=0.0, x=0.15):
    P = body((0.0, 0.565), pel, chest, head)
    P["foot"] = {s: foot(s, x, -0.42, 10) for s in "LR"}
    P["gear"] = lambda g, at: chair(g)
    return P


def strap(g, at, s, ends, mat="band"):
    """Faixa passada pela planta do pé até as mãos."""
    R = at["Rfoot" + s]
    c = at["ankle" + s] + R @ V3(0, -0.105, -0.062)
    side = R @ V3(0.052, 0, 0.01)
    g.rod(c - side, c + side, 0.012, mat)
    for k, e in zip((-1, 1) if len(ends) == 2 else (0,), ends):
        if len(ends) == 2:
            k = 1 if (np.asarray(e) - c) @ side > (np.asarray(ends[0] if e is ends[1] else ends[1]) - c) @ side else -1
        for q in ((k,) if k else (-1, 1)):
            g.rod(c + side * q, e, 0.008, mat)


def pull(P, c, foot_, gap=0.05, pole=(0.8, 0.5, -0.6), sides="LR"):
    """Mãos fechadas segurando as pontas da faixa que vem do pé `foot_`."""
    tgt = look(P)["ankle" + foot_]
    d = nrm(tgt - np.asarray(c, float))
    for s in sides:
        P["hand"][s] = dict(pos=np.asarray(c, float) + X(s, gap), axis=d, pole=(SX[s] * pole[0], pole[1], pole[2]), clav=0)
    base = P["gear"]
    P["gear"] = lambda g, at: (base(g, at), strap(g, at, foot_, [at["grip" + s] for s in sides]))
    return P


def with_mat(P, y0=-0.98, y1=0.85):
    base = P["gear"]
    P["gear"] = lambda g, at: (base(g, at), mat_(y0, y1)(g))
    P["p"] = P["p"] + V3(0, 0, 0.0)
    return P


def roll(g, c, d=(1, 0, 0), w=0.50, r=0.072):
    g.disc(c, d, r, w, "band", 0.012)


def lean_line(th, y=0.20, x=0.11, yaw=6, head=0.6):
    """Corpo reto inclinado para a frente a partir dos tornozelos."""
    a = math.radians(th)
    return body((y - 0.86 * math.sin(a), 0.072 + 0.86 * math.cos(a)), th, th, th * head, feet={s: foot(s, x, y, yaw) for s in "LR"})


def relax(P, sides="LR", out=0.12):
    for s in sides:
        P["hand"][s] = dict(up=nrm(V3(SX[s] * out, 0.02, -1)), fore=nrm(V3(SX[s] * 0.03, -0.16, -1)), axis=FWD, curl=(18, 24, 14))
    return P


# ------------------------------------------------------------------ em pé: braços, peito e costas
@move("dynamic-chest-stretch", 26, frames=12)
def _(t):
    P = body(chest=2 - 5 * t, head=0)
    at = look(P)
    a = math.radians(2 + 98 * t)
    for s in "LR":
        d = V3(SX[s] * math.sin(a), -math.cos(a), -0.02)
        touch(P, s, at["sho" + s] * (V3(1 - 0.75 * (1 - t), 1, 1)) + d * 0.555, V3(-SX[s] * math.cos(a), -math.sin(a), 0), d, (SX[s], 0.6, -0.4), clav=3, prot=12 - 30 * t)
    return P


@move("upward-stretch", 34)
def _(t):
    P = body(chest=-3 * t, head=-6 * t)
    at = look(P)
    sh = at["shoL"]
    for s in "LR":
        touch(P, s, (SX[s] * 0.016, sh[1] + 0.05 * t - 0.02, sh[2] + 0.40 + 0.165 * t), IN(s), UP, (SX[s], -0.25, -0.3), clav=14 + 10 * t, curl=(3, 3, 3))
    return P


@move("upper-back-stretch", 78)
def _(t):
    P = body(chest=4 + 20 * t, pelvis=-2 - 4 * t, head=8 + 24 * t)
    sh = look(P)["shoL"]
    for s in "LR":
        touch(P, s, (SX[s] * 0.035, sh[1] - 0.44 - 0.12 * t, sh[2] - 0.06), FWD, IN(s) + V3(0, 0, -0.25), (SX[s], 0, -0.25), clav=2, prot=6 + 22 * t, curl=(24, 30, 16))
    return P


@move("standing-biceps-stretch", 118)
def _(t):
    P = body(chest=3 + 5 * t, head=0)
    at = look(P)
    d = down_fwd(-20 - 34 * t)
    m = (at["shoL"] + at["shoR"]) / 2 + d * 0.545
    for s in "LR":
        touch(P, s, m + X(s, 0.022), IN(s) + DOWN * 0.8, d, (SX[s], -0.2, 0.3), clav=0, prot=-14, curl=(20, 26, 14))
    return P


@move("one-arm-against-wall", 74)
def _(t):
    P = body((0.12 + 0.06 * t, 0.90), 10 + 18 * t, 16 + 24 * t, 14 + 12 * t, feet=dict(L=foot("L", 0.12, 0.12, 8), R=foot("R", 0.12, 0.02, 8)))
    relax(P, "R")
    touch(P, "L", (0.21, -0.485, 1.62 - 0.03 * t), FWD, UP, (0.25, -0.2, -1), clav=16)
    P["gear"] = lambda g, at: wall(-0.505)(g)
    return P


@move("side-wrist-pull", 18)
def _(t):
    P = body(chest=2, head=0)
    P["Rc"] = rz(-12 * t) @ P["Rc"]
    touch(P, "L", mix((-0.10, -0.26, 0.98), (-0.33, -0.33, 1.31), t), BACK + DOWN * 0.3, mix((-0.6, -0.15, -0.6), (-1, -0.2, 0.05), t), (0.7, -0.6, -0.5), clav=2, prot=16 * t, curl=(16, 20, 12))
    at = look(P)
    w = mix(at["wristL"], at["elbowL"], 0.10)
    touch(P, "R", w + V3(-0.01, -0.045, 0.0), BACK, UP + V3(0.5, 0, 0), (-1, 0.2, -0.5), curl=HOLD)
    return P


@move("shoulder-stretch", 14)
def _(t):
    P = body(chest=1, head=0)
    P["Rh"] = rz(10 * t)
    sh = look(P)["shoL"]
    touch(P, "L", sh + V3(-0.40 - 0.09 * t, -0.33 + 0.12 * t, -0.03), BACK + DOWN * 0.3, V3(-1, 0.25 * t, 0), (0.4, -1, -0.3), clav=0, prot=12 + 14 * t, curl=(12, 16, 10))
    at = look(P)
    e = mix(at["elbowL"], at["wristL"], 0.18)
    touch(P, "R", e + V3(0, -0.055, 0.0), BACK, UP + V3(0.45, 0, 0), (-0.7, -0.4, -1), curl=(22, 28, 16))
    return P


@move("chest-and-front-of-shoulder-stretch", 62, frames=14)
def _(t):
    P = body(chest=-2 * t, head=0, feet={s: foot(s, 0.07, -0.02, 8) for s in "LR"})
    at = look(P)
    a = math.radians(18 + 188 * t)
    for s in "LR":
        r = 0.515
        P["hand"][s] = dict(pos=(SX[s] * 0.43, at["shoL"][1] - r * math.sin(a), at["shoL"][2] - r * math.cos(a)), axis=OVER(s), pole=nrm(mix((SX[s], 0.8, 0), (SX[s], -0.4, -0.3), float(smooth(t, 0.2, 0.7)))),
                            clav=20 * float(smooth(t, 0.35, 0.8)))
    P["gear"] = lambda g, at: g.rod(grips(at) - V3(0.62, 0, 0), grips(at) + V3(0.62, 0, 0), 0.014, "rope")
    return P


@move("round-the-world-shoulder-stretch", 122, frames=12)
def _(t):
    P = body(chest=2 + 8 * t, head=0, feet={s: foot(s, 0.07, -0.02, 8) for s in "LR"})
    at = look(P)
    a = math.radians(-16 - 58 * t)
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.40, at["shoL"][1] - 0.52 * math.sin(a), at["shoL"][2] - 0.52 * math.cos(a)), axis=UNDER(s), pole=(SX[s], -0.3, 0.4), clav=0, prot=-14)
    P["gear"] = lambda g, at: g.rod(grips(at) - V3(0.60, 0, 0), grips(at) + V3(0.60, 0, 0), 0.014, "rope")
    return P


@move("elbows-back", 128)
def _(t):
    P = body(chest=-4 * t, head=-4 * t)
    h = look(P)["hip"]
    for s in "LR":
        touch(P, s, h + V3(SX[s] * 0.075, 0.125, 0.13), FWD, DOWN + IN(s) * 0.35, mix((SX[s], 0.25, 0), (SX[s] * 0.42, 1, 0.05), t), clav=0, prot=-2 - 20 * t)
    return P


def elbow_up(P, s, k, side=0.0):
    """Braço erguido e dobrado, mão atrás da cabeça; `k` puxa o cotovelo para o centro."""
    R = P["Rc"]
    P["hand"][s] = dict(up=nrm(R @ V3(SX[s] * (0.34 - 0.36 * k), 0.02 + 0.10 * k, 1)), fore=nrm(R @ V3(-SX[s] * (0.30 - 0.05 * k), 0.62, -0.75)), axis=nrm(R @ V3(SX[s] * 0.7, 0.25, 0.1)), curl=(14, 18, 10), clav=24)
    return P


@move("triceps-stretch", 150)
def _(t):
    P = body(chest=0, head=10)
    P["Rc"] = ry(-6 * t)
    elbow_up(P, "L", t)
    at = look(P)
    touch(P, "R", at["elbowL"] + V3(0.02, 0.035, 0.045), V3(-0.6, 0, -0.8), V3(0.8, 0.1, -0.5), (-1, 0.1, 0.2), clav=24, curl=(26, 30, 18))
    return P


@move("tricep-side-stretch", 24)
def _(t):
    P = body(chest=0, head=0)
    P["Rh"] = rz(14 * t)
    sh = look(P)["shoL"]
    touch(P, "R", sh + V3(-0.03 + 0.03 * t, 0.03 + 0.03 * t, 0.075), DOWN, V3(0.5, 1, -0.3), (-0.4, -1, -0.5 + 0.7 * t), clav=4, prot=20 + 6 * t, curl=(26, 30, 18))
    at = look(P)
    touch(P, "L", at["elbowR"] + V3(0.0, -0.05, -0.01), BACK, UP + V3(-0.4, 0, 0), (0.8, -0.3, -1), curl=(22, 28, 16))
    return P


@move("overhead-stretch", 40)
def _(t):
    P = body(pelvis=-3 * t, chest=-3 * t, head=-4 * t)
    sh = look(P)["shoL"]
    for s in "LR":
        touch(P, s, (SX[s] * 0.035, sh[1] + 0.02 * t - 0.03, sh[2] + 0.36 + 0.205 * t), UP, IN(s), (SX[s], -0.3, -0.1), clav=12 + 12 * t, curl=(24, 30, 16))
    return P


@move("side-neck-stretch", 14)
def _(t):
    P = body(chest=0, head=0)
    P["Rh"] = ry(2 + 30 * t)
    relax(P, "R")
    at = look(P)
    touch(P, "L", at["head"] + P["Rh"] @ V3(-0.070, 0.02, 0.125), P["Rh"] @ V3(1, 0, -0.35), P["Rh"] @ V3(-0.5, 0.1, -1), (1, -0.1, 0.35), clav=18, curl=(18, 22, 12))
    return P


@move("standing-lateral-stretch", 12)
def _(t):
    P = body((0.0, 0.905), 0, 0, 0, x=0.05 * t, feet={s: foot(s, 0.21, -0.02, 14) for s in "LR"})
    P["Rp"], P["Rc"], P["Rh"] = ry(-5 * t), ry(-32 * t), ry(-34 * t)
    P["p"] = V3(0.05 * t, 0, 0) + V3(0, 0, 0.905) - P["Rp"] @ (V3(0, HIP[1], HIP[2]) - ROOT)
    on_hip(P, "R")
    at = look(P)
    touch(P, "L", at["head"] + P["Rh"] @ V3(0.03, 0.105, 0.06), P["Rh"] @ FWD, P["Rh"] @ V3(-1, 0, 0.1), P["Rc"] @ V3(0.6, 0, 1), clav=20, curl=(16, 18, 10))
    return P


@move("middle-back-stretch", -16, frames=12)
def _(t):
    P = body(feet={s: foot(s, 0.17, -0.02, 14) for s in "LR"})
    P["Rp"], P["Rc"], P["Rh"] = rz(12 * t), rz(48 * t), rz(58 * t)
    h = look(P)["hip"]
    for s in "LR":
        r = rz(26 * t)
        P["hand"][s] = dict(pos=h + r @ V3(SX[s] * 0.175, -0.05, 0.10), axis=r @ nrm(V3(-SX[s] * 0.2, -0.75, 0.5)), fingers=r @ V3(-SX[s] * 0.35, -0.7, -0.6), pole=P["Rc"] @ V3(SX[s], 0.5, 0), curl=(14, 20, 12))
    return P


@move("torso-rotation", 20, cycle=20)
def _(u):
    w = math.sin(2 * math.pi * u)
    P = body(feet={s: foot(s, 0.19, -0.02, 14) for s in "LR"})
    P["Rp"], P["Rc"], P["Rh"] = rz(12 * w), rz(50 * w), rz(50 * w)
    at = look(P)
    c = (at["shoL"] + at["shoR"]) / 2 + P["Rc"] @ V3(0, -0.50, -0.14)
    for s in "LR":
        touch(P, s, c + P["Rc"] @ V3(SX[s] * 0.232, 0.06, 0), P["Rc"] @ IN(s), P["Rc"] @ V3(-SX[s] * 0.2, -1, 0.1), P["Rc"] @ V3(SX[s], 0.3, -0.6), clav=0, prot=6)
    P["gear"] = lambda g, at: g.ball(c, 0.232, "step")
    return P


@move("crossover-reverse-lunge", 40, frames=12)
def _(t):
    P = back_step(t)
    r = float(smooth(t, 0.35, 1.0))
    P["Rc"], P["Rh"] = rz(46 * r) @ P["Rc"], rz(46 * r) @ P["Rh"]
    at = look(P)
    c = at["chest"] + P["Rc"] @ V3(0, -0.30, 0.02)
    for s in "LR":
        touch(P, s, c + P["Rc"] @ X(s, 0.016), P["Rc"] @ IN(s), P["Rc"] @ V3(0, -0.6, 0.9), P["Rc"] @ V3(SX[s], 0.1, -0.4), curl=(4, 4, 4))
    return P


# ------------------------------------------------------------------ em pé: círculos e balanços
@move("arm-circles", 16, cycle=16)
def _(u):
    P = body(chest=0, head=0)
    a = 2 * math.pi * u
    for s in "LR":
        d = nrm(V3(SX[s], -0.27 * math.sin(a), 0.27 * math.cos(a)))
        P["hand"][s] = dict(up=d, fore=nrm(d + V3(0, -0.04, 0)), axis=FWD, curl=(6, 8, 5), clav=10 + 4 * math.cos(a))
    return P


@move("elbow-circles", 20, cycle=16)
def _(u):
    P = body(chest=0, head=0)
    at = look(P)
    a = 2 * math.pi * u
    for s in "LR":
        sh = at["sho" + s]
        c, q = 9 + 7 * math.cos(a), 8 * math.sin(a)
        touch(P, s, sh + V3(SX[s] * -0.005, -0.075, 0.085), V3(SX[s] * 0.1, 0.5, -1), V3(-SX[s] * 0.6, 0.6, 0.1), V3(SX[s], -0.62 * math.sin(a) - 0.1, 0.62 * math.cos(a)), clav=c, prot=q, curl=(24, 26, 14))
    return P


@move("wrist-circles", 24, cycle=14, focus=("chest", 1.05))
def _(u):
    P = body(chest=0, head=0)
    a = 2 * math.pi * u
    for s in "LR":
        d = X(s) + V3(0, 0, -0.02)
        f = nrm(V3(SX[s], -0.75 * math.sin(a), 0.85 * math.cos(a)))
        n = nrm(DOWN - f * (DOWN @ f))
        P["hand"][s] = dict(up=nrm(d), fore=nrm(d), axis=np.cross(n, f) * SX[s], fingers=f, curl=(6, 8, 5), clav=10)
    return P


@move("shoulder-circles", 38, cycle=16)
def _(u):
    a = 2 * math.pi * u
    P = relax(body(chest=0, head=0))
    for s in "LR":
        P["hand"][s].update(clav=7 - 15 * math.cos(a), prot=20 * math.sin(a))
    return P


@move("shoulder-raise", 24)
def _(t):
    P = relax(body(chest=0, head=0))
    for s in "LR":
        P["hand"][s]["clav"] = -5 + 31 * t
    return P


@move("dynamic-back-stretch", 66, frames=14)
def _(t):
    P = body(chest=2 - 6 * t, head=0, feet={s: foot(s, 0.17, -0.02, 12) for s in "LR"})
    a = -14 + 188 * t
    for s in "LR":
        d = down_fwd(a, SX[s], 0.10)
        P["hand"][s] = dict(up=nrm(d), fore=nrm(down_fwd(a + 5, SX[s], 0.04)), axis=nrm(neutral(d) + V3(0.0001, 0, 0)), curl=(10, 12, 8), clav=22 * float(smooth(a, 80, 170)))
    return P


def beside(P, g_x=-0.46, z=0.92, y=0.0):
    """Mão direita no encosto de uma cadeira ao lado."""
    touch(P, "R", (g_x, y, z), DOWN, FWD, (-0.6, 1, 0.2), curl=HOLD)
    base = P["gear"]
    P["gear"] = lambda g, at: (base(g, at), chair(g, y + 0.40, 0.46, g_x, -0.42, np.eye(3)))
    return P


def on_one(x=-0.045, z=0.921, pel=0):
    P = body((0.0, z), pel, 0, 0, x=x)
    P["foot"]["R"] = foot("R", 0.10, 0.0, 8)
    return P


@move("front-leg-raises", 62, frames=14)
def _(t):
    a = -26 + 92 * t
    P = on_one(pel=6 - 14 * t)
    P["foot"]["L"] = dict(up=nrm(down_fwd(a)), fore=nrm(down_fwd(a - 4 - 12 * (1 - t) - 52 * math.exp(-(a / 26) ** 2))), plantar=4, pole=down_fwd(a + 90))  # o joelho solta ao passar pelo chão
    relax(P, "L", 0.22)
    return beside(P)


@move("side-leg-raises", 8, frames=14)
def _(t):
    P = on_one(-0.05 - 0.02 * t)
    a = math.radians(-22 + 70 * t)
    P["Rp"] = ry(-7 * t)
    d = V3(math.sin(a), -0.30 * (1 - t) - 0.04, -math.cos(a))
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(d), plantar=10, pole=(0, -1, 0))
    relax(P, "L", 0.30)
    return beside(P)


def held_post(P, x=-0.50, y=-0.10, z=1.08):
    P["hand"]["R"] = dict(pos=(x, y, z), axis=UP, pole=(-0.5, 1, -0.5), clav=0)
    P["gear"] = post(x, y, 1.45)
    return P


@move("standing-hip-circles", 34, cycle=20)
def _(u):
    a = 2 * math.pi * u
    P = held_post(on_one(-0.05))
    f, o = 62 + 26 * math.cos(a), 34 + 34 * math.sin(a)  # flexão e abertura
    fr, ar = math.radians(f), math.radians(o)
    d = V3(math.sin(ar) * math.sin(fr) + 0.05, -math.cos(ar) * math.sin(fr), -math.cos(fr))
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(V3(0.05, 0.16, -1)), plantar=10)
    return on_hip(P, "L")


@move("ankle-circles", 38, cycle=16, focus=("kneeL", 0.62))
def _(u):
    a = 2 * math.pi * u
    P = held_post(on_one(-0.05), -0.36, -0.10)
    P["foot"]["L"] = dict(pos=(0.13, -0.16, 0.235), R=rz(20 * math.sin(a)) @ rx(12 + 30 * math.cos(a)), pole=(0.1, -1, 0))
    return on_hip(P, "L")


@move("knee-circles", 26, cycle=18)
def _(u):
    a = 2 * math.pi * u
    x, y = 0.075 * math.sin(a), 0.055 * math.cos(a)
    P = body((0.03 + y * 0.6, 0.825 + 0.02 * math.cos(a)), 16, 10, 0, x=x * 0.6, feet={s: foot(s, 0.055, 0.0, 4) for s in "LR"})
    for s in "LR":
        P["foot"][s]["pole"] = V3(1.1 * math.sin(a), -1, 0)
        on_hip(P, s)
    return P


@move("standing-pelvic-tilt", 84)
def _(t):
    P = body((0.02 - 0.05 * t, 0.900), 16 - 32 * t, 2, 0, feet={s: foot(s, 0.13, -0.02, 10) for s in "LR"})
    for s in "LR":
        on_hip(P, s)
    return P


@move("sit-squats", 54)
def _(t):
    P = squat(t, 0.31, 38, 0.18, 18, -0.08)
    for s in "LR":
        a = 12 + 66 * t
        P["hand"][s] = dict(up=down_fwd(a, SX[s], 0.12 * (1 - t)), fore=down_fwd(a + 6, SX[s], -0.05), axis=(-SX[s], 0, 0), curl=(10, 10, 6))
    return P


# ------------------------------------------------------------------ em pé: pernas
@move("standing-hip-flexors", 70)
def _(t):
    P = body((0.07 - 0.09 * t, 0.865 - 0.03 * t), 6 - 16 * t, 0, 0, feet=dict(L=foot("L", 0.11, -0.20, 8), R=foot("R", 0.11, 0.30, 4, 26 + 12 * t)))
    for s in "LR":
        on_hip(P, s)
    return P


@move("standing-elevated-quad-stretch", 68)
def _(t):
    P = body((0.04 - 0.02 * t, 0.885 - 0.075 * t), 8 - 18 * t, 0, 0, feet=dict(L=foot("L", 0.10, -0.06, 6), R=foot("R", 0.10, 0.52, 4, 58, 0.44, pole=V3(0, -0.6, -1))))
    for s in "LR":
        on_hip(P, s)
    P["gear"] = lambda g, at: cross_bench(g, 0.60, 0.43)
    return P


@move("standing-soleus-and-achilles-stretch", 72)
def _(t):
    P = body((0.12 + 0.02 * t, 0.885 - 0.12 * t), 6 + 6 * t, 4 + 4 * t, 0, feet=dict(L=foot("L", 0.10, -0.16, 6), R=foot("R", 0.10, 0.18, 4)))
    for s in "LR":
        on_hip(P, s)
    return P


@move("calf-stretch-elbows-against-wall", 74)
def _(t):
    P = lean_line(9 + 13 * t, 0.26)
    sh = look(P)["shoL"]
    for s in "LR":
        z = 1.22
        E = V3(SX[s] * 0.17, -0.44, z)
        w = V3(SX[s] * 0.10, -0.495, z + 0.30)
        touch(P, s, w, FWD, UP, (SX[s] * 0.35, -0.1, -1), clav=2)
    P["gear"] = lambda g, at: wall(-0.52)(g)
    return P


@move("calf-stretch-hands-against-wall", 74)
def _(t):
    P = body((0.02 - 0.14 * t, 0.885 - 0.035 * t), 10 + 10 * t, 10 + 10 * t, 6, feet=dict(L=foot("L", 0.10, -0.14, 6), R=foot("R", 0.10, 0.29, 4)))
    for s in "LR":
        touch(P, s, (SX[s] * 0.18, -0.575, 1.24), FWD, UP, (SX[s] * 0.5, 0.2, -1))
    P["gear"] = lambda g, at: wall(-0.60)(g)
    return P


@move("standing-gastrocnemius-calf-stretch", 104)
def _(t):
    P = body((0.22, 0.665), 78 + 6 * t, 86 + 10 * t, 54, feet={"L": foot("L", 0.11, 0.05, 8), "R": None})
    P["foot"]["R"] = dict(pos=(-0.10, -0.43, 0.185), R=rx(-14 - 24 * t), pole=(0, -0.5, 1))
    toe = V3(-0.10, -0.43, 0.185) + P["foot"]["R"]["R"] @ V3(0, -0.150, -0.02)
    touch(P, "R", toe + V3(0, -0.02, 0.03), DOWN + BACK * 0.7, DOWN * 0.6 + FWD, (-0.6, 0.6, 0.6), curl=HOLD)
    k = look(P)["kneeL"]
    touch(P, "L", k + V3(0.02, 0.03, 0.075), DOWN, FWD, (1, 0.4, 0.3), curl=(20, 24, 14))
    P["gear"] = lambda g, at: g.box((0, -0.55, 0.05), (0.62, 0.40, 0.10), mat="step", bevel=0.012)
    return in_reach(P, sides="R")


@move("standing-hamstring-and-calf-stretch", 72)
def _(t):
    P = body((0.20 + 0.03 * t, 0.755), 34 + 16 * t, 36 + 18 * t, 22, feet={"R": foot("R", 0.10, 0.10, 6), "L": dict(pos=(0.10, -0.335, 0.085), R=rx(-16 - 22 * t), pole=V3(0, -1, 0.4))})
    at = look(P)
    return pull(P, at["chest"] + P["Rc"] @ V3(0, -0.36 + 0.06 * t, -0.24), "L", pole=(0.7, 1, 0))


@move("standing-toe-touches", 92, frames=12)
def _(t):
    P = body((0.02 + 0.15 * t, 0.921 - 0.015 * t), 92 * t, 126 * t, 142 * t, feet={s: foot(s, 0.09, 0.0, 6) for s in "LR"})
    at = look(P)
    k = float(smooth(t, 0.55, 1.0))
    for s in "LR":
        sh = at["sho" + s]
        p = mix(sh + V3(SX[s] * 0.02, -0.04, -0.555), (SX[s] * 0.10, -0.17, 0.10), k)
        d = p - sh
        p = sh + nrm(d) * min(0.56, np.linalg.norm(d))
        touch(P, s, p, mix(IN(s), BACK + DOWN * 0.3, k), DOWN + FWD * 0.05, (SX[s], 0.3, 0.2))
    return P


# ------------------------------------------------------------------ ajoelhado e quatro apoios
def half_kneel(a, front_y=-0.42, knee_y=0.20, pel=0, chest=0, head=0, front="R"):
    """Um joelho no chão; `a` leva o quadril à frente."""
    b = "L" if front == "R" else "R"
    r = math.radians(a)
    P = body((knee_y - L_THIGH * math.sin(r), 0.068 + L_THIGH * math.cos(r)), pel, chest, head)
    P["foot"][front] = foot(front, 0.11, front_y, 6)
    P["foot"][b] = dict(pos=(SX[b] * 0.11, knee_y + 0.415, 0.090), R=rx(164), pole=V3(0, -1, -0.45))
    return P


@move("kneeling-hip-flexor", 76)
def _(t):
    P = half_kneel(4 + 38 * t, -0.46, pel=2 - 8 * t, chest=0)
    for s in "LR":
        on_hip(P, s)
    return with_mat(P, -0.75, 0.85)


@move("kneeling-forearm-stretch", 82)
def _(t):
    P = on_fours(0 + 26 * t, 80 - 2 * t, 78 - 4 * t)
    y = look(on_fours(0, 80, 78))["shoL"][1] + 0.02
    for s in "LR":
        touch(P, s, (SX[s] * 0.18, y, 0.045), DOWN, BACK, (SX[s], -0.2, 0.2))
    return with_mat(P, -0.75, 0.85)


@move("cat-stretch", 84)
def _(t):
    P = on_fours(0, 86 - 34 * t, 85 + 32 * t, 62 + 84 * t)
    return with_mat(plant(P, look(on_fours(0, 86, 85))["shoL"][1] - 0.02), -0.75, 0.85)


@move("childs-pose", 78, frames=12)
def _(t):
    P = on_fours(4 + 57 * t, 84 + 4 * t, 84 + 13 * t, 66 + 32 * t, knee_y=0.10, x=0.13)
    at = look(P)
    for s in "LR":
        sh = at["sho" + s]
        y = mix(-0.44, -0.47, t)
        palms(P, s, SX[s] * 0.20, y, 0.045, out=0.5)
    return with_mat(P, -0.95, 0.70)


@move("all-fours-quad-stretch", 74)
def _(t):
    th = -4 - 22 * t
    P = on_fours(th, 82 + 4 * t, 82 + 6 * t, 52, knee_y=0.14)
    a = math.radians(th)
    # canela sobe e volta em direção ao glúteo
    P["foot"]["L"] = dict(up=nrm(V3(0.0, -math.sin(a), -math.cos(a))), fore=nrm(V3(0.03, -0.10 - 0.30 * t, 1)), plantar=26)
    at = look(P)
    plant(P, sides="R")
    ft = at["ankleL"] + at["RfootL"] @ V3(0, -0.07, 0.035)
    touch(P, "L", ft, at["RfootL"] @ V3(0, 0.3, -1), at["RfootL"] @ V3(-1, 0, 0), (0.7, 0.3, 1), curl=HOLD)
    return with_mat(in_reach(P), -0.75, 0.75)


@move("rear-leg-raises", 86)
def _(t):
    P = on_fours(0, 84 + 4 * t, 84, 58)
    a = 96 * t
    b = 97 * (1 - t)
    d = V3(0.0, math.sin(math.radians(a)), -math.cos(math.radians(a)))
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(V3(0, math.sin(math.radians(a + b)), -math.cos(math.radians(a + b)))), plantar=50, pole=DOWN)
    return with_mat(plant(P), -0.75, 1.1)


@move("hip-circles-prone", 122, 14, cycle=20)
def _(u):
    a = 2 * math.pi * u
    P = on_fours(0, 84, 84, 60)
    f, o = -6 - 34 * math.cos(a), 34 - 30 * math.sin(a)
    fr, ar = math.radians(f), math.radians(o)
    d = V3(math.sin(ar), math.cos(ar) * math.sin(-fr) * -1, -math.cos(ar) * math.cos(fr) + 0.12)
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(V3(0.10, 1, 0.12)), plantar=50)
    return with_mat(plant(P), -0.75, 0.85)


@move("looking-at-ceiling", 78, frames=12)
def _(t):
    # de sentado nos calcanhares até a postura do camelo
    th = -62 * (1 - t) - 8 * t
    a = math.radians(th)
    P = body((0.30 - L_THIGH * math.sin(a), 0.072 + L_THIGH * math.cos(a)), -6 - 14 * t, -8 - 52 * t, 4 - 98 * t)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.12, 0.695, 0.165), R=rx(80), toes=rx(4), pole=V3(0, -1, -0.45))
    at = look(P)
    for s in "LR":
        p = V3(SX[s] * 0.15, 0.745, 0.235)
        d = p - at["sho" + s]
        p = at["sho" + s] + nrm(d) * min(0.555, np.linalg.norm(d))
        touch(P, s, p, DOWN + FWD * 0.2, BACK + DOWN * 0.3, (SX[s] * 0.5, 0.8, 0.3), prot=-14 * t, curl=(20, 24, 14))
    return with_mat(P, -0.45, 0.98)


@move("chest-stretch-on-stability-ball", 14, 14)
def _(t):
    r = 0.255
    P = on_fours(4, 80 + 8 * t, 79 + 13 * t, 60 + 16 * t)
    P["Rc"] = P["Rc"] @ ry(0)
    base = look(on_fours(4, 80, 79))
    y = base["shoL"][1]
    E = V3(base["shoL"][0] + 0.255, y - 0.01, 2 * r + 0.045)
    sh = look(P)["shoL"]
    P["hand"]["L"] = dict(up=nrm(E - sh), fore=nrm(V3(0.35, -1, 0.02)), axis=nrm(V3(-1, -0.3, 0)), clav=2 + 6 * t, prot=-10 * t, curl=(10, 12, 8))
    palms(P, "R", -0.20, y - 0.02, 0.045, out=1.0)
    P["gear"] = lambda g, at: swiss(g, (E[0] + 0.02, y - 0.10, r), r)
    return with_mat(P, -0.70, 0.85)


@move("runners-stretch", 78, frames=14)
def _(t):
    P = body((mix(0.06, 0.20, t), mix(0.48, 0.70, t)), mix(72, 96, t), mix(84, 116, t), mix(48, 100, t))
    P["foot"] = dict(L=foot("L", 0.11, -0.34, 4), R=foot("R", 0.11, 0.66, 4, 58 - 16 * t))
    at = look(P)
    for s in "LR":
        palms(P, s, SX[s] * 0.25, -0.42, 0.045, out=0.5)
    return P


def worlds(u):
    tr, arms, ft = keyed(u, [
        (0, (0.02, 0.60, 8, 4, 0, 0), (0, 0), (0, 0, 60)), (0.10, (0.02, 0.56, 8, 4, 0, 0), (0, 0), (0, 0, 60)), (0.26, (0.02, 0.50, 78, 82, 56, 0), (1, 0), (0, 0, 64)), (0.36, (0.03, 0.44, 86, 98, 74, 0), (1, 1), (0, 0, 64)),
        (0.52, (0.03, 0.44, 86, 98, 74, 0), (1, 1), (0, 0, 64)), (0.62, (0.06, 0.52, 80, 88, 60, 0), (1, 0), (0, 0, 60)), (0.74, (0.24, 0.69, 96, 116, 94, 0), (1, 0), (-26, 0.0, 44)), (0.88, (0.24, 0.69, 96, 116, 94, 0), (1, 0), (-26, 0.0, 44)),
        (1, (0.02, 0.60, 8, 4, 0, 0), (0, 0), (0, 0, 60))])
    P = body((tr[0], tr[1]), tr[2], tr[3], tr[4])
    P["foot"]["R"] = foot("R", 0.11, 0.62, 4, float(ft[2]))
    P["foot"]["L"] = foot("L", 0.12, -0.36, 4)
    if ft[0] < -0.5:
        P["foot"]["L"]["R"] = rx(float(ft[0]))
    at = look(P)
    down, el = float(arms[0]), float(arms[1])
    for s in "LR":
        x = 0.27 if s == "R" else mix(0.27, 0.235, el)
        fl = V3(SX[s] * x, -0.42 + 0.02 * el, 0.045)
        sh = at["sho" + s]
        p = mix(sh + V3(SX[s] * 0.05, -0.02, -0.55), fl, down)
        d = p - sh
        p = sh + nrm(d) * min(np.linalg.norm(d), 0.565) if down < 1 else p
        if s == "L" and el > 0:  # antebraço no chão, por dentro do pé
            p = mix(fl, V3(-0.02, -0.52, 0.045), el)
            touch(P, s, p, DOWN, mix(FWD, V3(-0.7, -0.6, 0), el), mix((0.5, 1, 0.3), (1, 0.6, -0.1), el))
        else:
            touch(P, s, p, mix(IN(s), DOWN, down), mix(DOWN, FWD, down), (SX[s] * 0.6, 1, 0.3))
    return P


@move("worlds-greatest-stretch", 68, cycle=32)
def _(u):
    return worlds(u)


@move("groiners", 74, cycle=18)
def _(u):
    k = keyed(u, [(0, 0.0, 0.0), (0.12, 0.0, 0.0), (0.27, 0.55, 0.13), (0.40, 1.0, 0.0), (0.56, 1.0, 0.0), (0.72, 0.5, 0.13), (0.86, 0.0, 0.0), (1, 0.0, 0.0)])
    q, lift = float(k[0]), float(k[1])
    P = body((mix(-0.16, -0.24, q), mix(0.445, 0.50, q) + 0.45 * lift), mix(74, 72, q), mix(74, 88, q), mix(56, 44, q))
    for s in "LR":
        P["foot"][s] = foot(s, mix(0.10, 0.30, q), mix(0.77, -0.36, q), mix(4, 14, q), mix(66, 12, q), lift)
        P["foot"][s]["pole"] = V3(SX[s] * 0.5 * q, -1, 0.6 * q)
    for s in "LR":
        palms(P, s, SX[s] * 0.19, -0.60, 0.045, out=0.5)
    return P


@move("inchworm", 84, 9, cycle=40)
def _(u):
    """Desce, caminha com as mãos até a prancha e traz os pés até elas."""
    hy, hz, pel, ch, he, hand, ft, heel, dn = keyed(u, [
        (0, 0.52, 0.921, 0, 0, 0, 0.16, 0.50, 0, 0), (0.05, 0.52, 0.921, 0, 0, 0, 0.16, 0.50, 0, 0), (0.18, 0.60, 0.895, 100, 134, 126, 0.16, 0.50, 0, 1), (0.34, 0.28, 0.78, 104, 120, 104, -0.30, 0.50, 26, 1),
        (0.50, -0.41, 0.455, 74, 74, 56, -0.86, 0.50, 66, 1), (0.56, -0.41, 0.455, 74, 74, 56, -0.86, 0.50, 66, 1), (0.72, -0.38, 0.78, 104, 120, 104, -0.86, -0.08, 30, 1), (0.86, -0.42, 0.895, 100, 134, 126, -0.86, -0.52, 0, 1),
        (0.96, -0.50, 0.921, 0, 0, 0, -0.86, -0.52, 0, 0), (1, -0.50, 0.921, 0, 0, 0, -0.86, -0.52, 0, 0)])
    P = body((hy, hz), pel, ch, he)
    hw, fw = 0.18 < u < 0.50, 0.56 < u < 0.86
    for s in "LR":
        w = SX[s] * math.sin(2 * math.pi * 4 * (u - 0.56) / 0.30) if fw else 0
        P["foot"][s] = foot(s, 0.09, ft + 0.05 * w, 4, heel, max(0, 0.05 * w))
    at = look(P)
    for s in "LR":
        w = SX[s] * math.sin(2 * math.pi * 3 * (u - 0.18) / 0.32) if hw else 0
        fl = V3(SX[s] * 0.18, hand + 0.06 * w, 0.045 + max(0, 0.06 * w))
        sh = at["sho" + s]
        p = mix(sh + V3(SX[s] * 0.02, -0.03, -0.555), fl, dn)
        d = p - sh
        p = sh + nrm(d) * min(0.507, np.linalg.norm(d))
        touch(P, s, p, mix(IN(s), DOWN, dn), mix(DOWN, FWD, dn), (SX[s] * 0.5, 1, 0.3))
    return P


# ------------------------------------------------------------------ deitado de costas
@move("hug-knees-to-chest", 74, 12)
def _(t):
    P = on_back(-90 - 8 * t, -90 + 2 * t, -84 + 6 * t, z=0.108 + 0.02 * t)
    for s in "LR":
        air_leg(P, s, 98 + 34 * t, 118 + 18 * t, 0.02 * SX[s])
    at = look(P)
    for s in "LR":
        k, a = at["knee" + s], at["ankle" + s]
        f = nrm(a - k)
        n = nrm(np.cross(f, V3(1, 0, 0)))
        n = n if n[2] > 0 else -n
        touch(P, s, (k + f * 0.09 + n * 0.055) * V3(0, 1, 1) + X(s, 0.05), -n, IN(s), (SX[s], 0.2, 0.1), curl=HOLD)
    return with_mat(in_reach(P), -0.75, 0.90)


@move("one-knee-to-chest", 74, 12)
def _(t):
    P = on_back(-90 - 3 * t)
    a = 100 + 32 * t
    air_leg(P, "L", a, 116 + 16 * t)
    at = look(P)
    c = mix(at["kneeL"], at["hip"] + V3(0.10, 0, 0), 0.22) - air(a + 90) * 0.085
    for s in "LR":
        touch(P, s, c + X(s, 0.035), air(a + 90), IN(s), (SX[s], 0.3, 0.2), curl=HOLD)
    return with_mat(in_reach(P))


@move("ankle-on-the-knee", 60, 14)
def _(t):
    P = on_back(-90 - 3 * t)
    a = 74 + 34 * t
    air_leg(P, "R", a, 96)
    k = look(P)["kneeR"]
    P["foot"]["L"] = dict(pos=mix(k, look(P)["hip"], 0.14) + air(a + 90) * 0.105 + V3(-0.02, 0, 0), pole=(1, -0.35, 0.35), plantar=-10)
    c = mix(k, look(P)["hip"] + V3(-0.10, 0, 0), 0.52) - air(a + 90) * 0.090
    for s in "LR":
        touch(P, s, c + X(s, 0.035), air(a + 90), IN(s), (SX[s], 0.3, 0.2), curl=HOLD)
    return with_mat(in_reach(P), -0.75, 0.90)


@move("leg-up-hamstring-stretch", 74, 12)
def _(t):
    P = bent_leg(on_back(), "R")
    a = 66 + 32 * t
    air_leg(P, "L", a, 22 - 18 * t, plantar=-6)
    at = look(P)
    c = mix(at["hip"] + V3(0.10, 0, 0), at["kneeL"], 0.44) - air(a + 90) * 0.090
    for s in "LR":
        touch(P, s, c + X(s, 0.04), air(a + 90), IN(s), (SX[s], 0.3, 0.1), curl=HOLD)
    return with_mat(in_reach(P), -0.75, 0.90)


@move("90-90-hamstring", 74, 12)
def _(t):
    P = on_back()
    air_leg(P, "L", 90, 90 - 84 * t, plantar=-4)
    at = look(P)
    c = mix(at["hip"] + V3(0.10, 0, 0), at["kneeL"], 0.42) - air(180) * 0.090
    for s in "LR":
        touch(P, s, c + X(s, 0.04), air(180), IN(s), (SX[s], 0.3, 0.1), curl=HOLD)
    return with_mat(in_reach(P))


@move("hamstring-stretch", 74, 12)
def _(t):
    P = on_back()
    air_leg(P, "L", 58 + 36 * t, 0, plantar=-8)
    return with_mat(pull(P, (0.05, 0.16 + 0.05 * t, 0.42), "L", pole=(1, 0.2, -0.5)))


@move("it-band-and-glute-stretch", 26, 28)
def _(t):
    w = -34 * t
    P = free_body((0, 0, 0.108 + 0.03 * t), ry(w) @ rx(-90), rx(-90), rx(-87))
    flat_leg(P, "R")
    touch(P, "L", (0.62, 0.36, 0.042), DOWN, X("L"), (0, 1, 0.3))
    d = mix((-0.10, -0.42, 0.90), (-0.86, -0.42, 0.30), t)
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(d), plantar=-10, pole=P["Rp"] @ FWD)
    return with_mat(pull(P, mix((-0.02, 0.18, 0.46), (-0.26, 0.20, 0.36), t), "L", 0.0, pole=(1, 0.2, -0.4), sides="R"))


@move("intermediate-groin-stretch", 24, 34)
def _(t):
    P = on_back()
    a = math.radians(10 + 50 * t)
    d = V3(math.sin(a), -math.cos(a), 0.02 + 0.06 * t)
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(d), plantar=-6, pole=UP)
    pull(P, mix((0.28, 0.02, 0.12), (0.44, 0.14, 0.14), t), "L", 0.0, pole=(1, 0.4, 0.2), sides="L")
    return with_mat(P)


@move("windmills", 40, 24, cycle=28)
def _(u):
    s = "L" if u < 0.5 else "R"
    k = math.sin(math.pi * ((u * 2) % 1.0)) ** 2
    m = SX[s]
    P = free_body((0, 0, 0.108 + 0.03 * k), ry(-m * 38 * k) @ rx(-90), ry(-m * 6 * k) @ rx(-90), rx(-87))
    for q in "LR":
        flat_leg(P, q)
    wide_arms(P)
    k1 = float(smooth(k, 0.0, 0.55))
    k2 = float(smooth(k, 0.35, 1.0))
    d = mix(mix((0, -1, -0.03), (-m * 0.05, -0.35, 0.9), k1), (-m * 0.90, 0.12, 0.17), k2)
    if k > 0.02:
        P["foot"][s] = dict(up=nrm(d), fore=nrm(d), plantar=20, pole=P["Rp"] @ FWD)
    return with_mat(P)


@move("knee-across-the-body", -36, 22)
def _(t):
    P = free_body((0, 0, 0.108 + 0.035 * t), ry(-52 * t) @ rx(-90), ry(-6 * t) @ rx(-90), rz(0) @ ry(38 * t) @ rx(-87))
    flat_leg(P, "R")
    d = mix((0.0, -0.45, 0.9), (-0.92, -0.42, 0.10), t)
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(mix((0.02, -0.75, -0.62), (0.10, -0.95, -0.12), t)), plantar=22)
    sh = look(P)["shoL"]
    touch(P, "L", (sh[0] + 0.53, sh[1] + 0.02, 0.042), DOWN, X("L"), (0, 1, 0.3))
    k = look(P)["kneeL"]
    sr = look(P)["shoR"]
    p = k + mix((-0.0, 0.02, 0.07), (0.05, 0.08, 0.075), t)
    v = p - sr
    touch(P, "R", sr + nrm(v) * min(0.55, np.linalg.norm(v)), DOWN + FWD * 0.2, FWD + V3(0.3, 0, 0), (-1, 0.1, 0.2), curl=(20, 24, 14))
    return with_mat(P)


@move("pelvic-tilt-into-bridge", 78, 12, frames=12)
def _(t):
    tilt = float(smooth(t, 0, 0.35))
    up_ = float(smooth(t, 0.3, 1.0))
    P = on_back(-90 - 9 * tilt - 22 * up_, -90 - 17 * up_, -88)
    at = shift(P, "chest", (None, 0.30, 0.100 + 0.012 * up_))
    for s in "LR":
        P["foot"][s] = foot(s, 0.13, -0.60, 6, pole=V3(0, -0.4, 1))
        touch(P, s, (SX[s] * 0.36, at["shoL"][1] - 0.46, 0.042), DOWN, FWD, (SX[s], 0, 0.3))
    return with_mat(P, -0.85, 0.80)


# ------------------------------------------------------------------ sentado no chão
@move("upper-back-leg-grab", 82)
def _(t):
    P = floor_sit(24 + 8 * t, 66 + 8 * t, 82)
    y = -0.44 - 0.16 * t
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.06, y, 0.078), R=rx(-34 * t), pole=V3(0, -0.2, 1))
    at = look(P)
    for s in "LR":
        c = mix(at["knee" + s], at["hip"], 0.20)
        touch(P, s, (SX[s] * 0.02, c[1] + 0.055, c[2] - 0.075), UP + FWD, IN(s), (SX[s], 0.4, 0.0), prot=16, curl=HOLD)
    return P


@move("chin-to-chest-stretch", 74)
def _(t):
    return nape(floor_sit(-2, 4 + 6 * t, 8 + 46 * t, legs="bent"), 0.12)


@move("seated-calf-stretch", 74)
def _(t):
    P = bent_leg(floor_sit(6 + 6 * t, 12 + 12 * t, 10), "R")
    P["foot"]["L"]["R"] = rz(4) @ rx(-66 - 36 * t)
    at = look(P)
    return with_mat(pull(P, at["chest"] + V3(0.06, -0.42 + 0.05 * t, -0.26), "L", pole=(0.8, 0.8, -0.3), gap=0.04), -1.0, 0.45)


@move("seated-hamstring-and-calf-stretch", 74)
def _(t):
    P = floor_sit(8 + 14 * t, 14 + 20 * t, 14)
    P["foot"]["L"]["R"] = rz(4) @ rx(-68 - 32 * t)
    at = look(P)
    return pull(P, at["chest"] + V3(0.06, -0.42 + 0.05 * t, -0.24), "L", pole=(0.8, 0.8, -0.3), gap=0.04)


@move("seated-floor-hamstring-stretch", 60, 12)
def _(t):
    P = floor_sit(8 + 24 * t, 16 + 42 * t, 20 + 30 * t)
    P["Rc"] = rz(-6) @ P["Rc"]
    P["foot"]["L"] = dict(pos=(-0.01, -0.36, 0.070), pole=V3(1, -0.1, 0.22), R=rz(60) @ ry(62))
    at = look(P)
    for s in "LR":
        p = mix((-0.10 + SX[s] * 0.075, -0.40, 0.20), (-0.10 + SX[s] * 0.075, -0.80, 0.155), t)
        d = p - at["sho" + s]
        touch(P, s, at["sho" + s] + nrm(d) * min(0.56, np.linalg.norm(d)), DOWN + IN(s) * 0.5, FWD, (SX[s], 0.4, 0.3), curl=(20, 24, 14))
    return with_mat(P, -1.0, 0.45)


def foot_strap(t, turn):
    P = floor_sit(6, 12, 14)
    bent_leg(P, "R")
    P["foot"]["L"] = dict(pos=(0.10, -0.850, 0.150), R=rz(turn * t) @ rx(-72), pole=V3(0, 0, 1))
    at = look(P)
    c = at["chest"] + V3(0.08 + (0.10 if turn > 0 else -0.10) * t, -0.40, -0.26)
    return pull(P, c, "L", pole=(0.8, 0.8, -0.3), gap=0.04)


@move("posterior-tibialis-stretch", 40, 14, focus=("ankleL", 0.52))
def _(t):
    return foot_strap(t, 42)


@move("peroneals-stretch", 40, 14, focus=("ankleL", 0.52))
def _(t):
    return foot_strap(t, -42)


@move("the-straddle", 46, 14)
def _(t):
    P = floor_sit(2 + 26 * t, 8 + 42 * t, 10 + 22 * t)
    for s in "LR":
        a = math.radians(46)
        d = V3(SX[s] * math.sin(a), -math.cos(a), -0.03)
        P["foot"][s] = dict(up=nrm(d), fore=nrm(d), plantar=4, pole=UP)
        touch(P, s, mix((SX[s] * 0.14, -0.24, 0.042), (SX[s] * 0.12, -0.70, 0.042), t), DOWN, FWD, (SX[s], 0.4, 0.3))
    return P


@move("groin-and-back-stretch", 62, 10)
def _(t):
    return nape(floor_sit(2 + 16 * t, 4 + 58 * t, 8 + 74 * t, legs="wings"), 0.25)


@move("seated-overhead-stretch", 12)
def _(t):
    P = floor_sit(0, 0, 0, legs="wings")
    P["Rc"], P["Rh"] = ry(-34 * t), ry(-38 * t)
    touch(P, "R", mix((-0.30, 0.02, 0.10), (-0.52, 0.0, 0.042), float(smooth(t, 0, 0.5))), DOWN, V3(-1, -0.2, 0), (-1, 0.4, 0.4))
    at = look(P)
    touch(P, "L", at["head"] + P["Rh"] @ V3(0.03, 0.105, 0.06), P["Rh"] @ FWD, P["Rh"] @ V3(-1, 0, 0.1), P["Rc"] @ V3(0.6, 0, 1), clav=20, curl=(16, 18, 10))
    return with_mat(P, -0.75, 0.40)


@move("dancers-stretch", -12, 12)
def _(t):
    P = floor_sit(-2, 0, 0)
    P["Rc"], P["Rh"] = rz(-8 - 46 * t), rz(-10 - 62 * t)
    P["foot"]["R"] = foot("R", -0.20, -0.42, 0, pole=V3(0.1, -0.2, 1))
    at = look(P)
    touch(P, "R", (-0.24, 0.23, 0.045), DOWN, V3(-0.5, 1, 0), (-0.5, 1, 0.3))
    k = at["kneeR"]
    P["hand"]["L"] = dict(pos=k + V3(-0.13, 0.05, -0.10), axis=nrm(V3(0.2, -0.6, 0.6)), fingers=nrm(V3(-0.6, -0.5, -0.5)), pole=(0.3, -1, 0.2), flat=True, clav=0, curl=(14, 18, 10), prot=12)
    return in_reach(P, sides="R")


@move("hug-a-ball", 58, 10)
def _(t):
    r = 0.29
    P = body((0.14 + 0.02 * t, 0.40 - 0.13 * t), 26 + 6 * t, 40 + 6 * t, 24, feet={s: foot(s, 0.36, -0.10, 34) for s in "LR"})
    c = V3(0, -0.36, r)
    for s in "LR":
        touch(P, s, c + V3(SX[s] * 0.215, -0.175, 0.10), V3(-SX[s] * 0.8, 0.6, -0.3), V3(-SX[s] * 0.6, -0.75, -0.1), (SX[s], 0.4, 0.4), prot=10)
    P["gear"] = lambda g, at: swiss(g, c, r)
    return P


@move("pyramid", 80, 10)
def _(t):
    r = 0.29
    c = V3(0, 0.02, r)
    P = body((0.20, 0.655 - 0.02 * t), 96 + 8 * t, 118 + 12 * t, 118 + 22 * t)
    P["foot"] = {s: foot(s, 0.20, 0.72, 8, 22) for s in "LR"}
    at = look(P)
    for s in "LR":
        palms(P, s, SX[s] * 0.24, -0.50 + 0.04 * t, 0.045, out=0.6)
    P["gear"] = lambda g, at: swiss(g, c, r)
    return P


# ------------------------------------------------------------------ de bruços
@move("lower-back-curl", 78, 12)
def _(t):
    P = on_belly(91 - 27 * t, 78 - 34 * t)
    for s in "LR":
        d = V3(SX[s], -0.04, -0.03 + 0.10 * t)
        P["hand"][s] = dict(up=nrm(d), fore=nrm(d), axis=FWD, curl=(6, 8, 5), clav=0, prot=-14 * t)
    return P


@move("one-half-locust", 100, 12)
def _(t):
    P = on_belly(90 - 26 * t, 72 - 26 * t)
    P["foot"]["R"] = dict(up=nrm(V3(-0.04, 1, -0.06 + 0.24 * t)), fore=nrm(V3(-0.03, -1.0 - 0.1 * t, 0.62)), plantar=34)
    at = look(P)
    R = at["RfootR"]
    touch(P, "R", at["ankleR"] + R @ V3(0, -0.04, 0.045), R @ V3(0, 0.3, -1), R @ V3(1, 0, 0), (-0.6, 0.2, 1), curl=HOLD, prot=-16)
    touch(P, "L", (0.13, -0.02, 0.042), UP, BACK, (1, 0, 0.3))
    return in_reach(P, sides="R")


@move("iron-crosses-stretch", 128, 26, cycle=28)
def _(u):
    s = "L" if u < 0.5 else "R"
    m = SX[s]
    k = math.sin(math.pi * ((u * 2) % 1.0)) ** 2
    P = free_body((0, 0, 0.138 + 0.05 * k), ry(-m * 44 * k) @ rx(90), ry(-m * 8 * k) @ rx(90), rx(72))
    base = on_belly()
    P["foot"] = base["foot"]
    if k > 0.02:
        d = mix((m * 0.05, 1, -0.05), (-m * 0.42, 0.72, 0.42), k)
        f = mix((0, 1, -0.02), (-m * 0.86, -0.42, -0.02), k)
        f = nrm(f) + V3(0, 0, 0.9) * math.sin(math.pi * k)
        P["foot"][s] = dict(up=nrm(d), fore=nrm(f), plantar=30, pole=DOWN)
    return wide_arms(P)


@move("intermediate-hip-flexor-and-quad-stretch", 78, 12)
def _(t):
    P = on_belly(84, 60)
    P["foot"]["L"] = dict(up=nrm(V3(0.03, 1, -0.05 + 0.26 * t)), fore=nrm(V3(0.0, -0.10 - 0.62 * t, 1)), plantar=10)
    at = look(P)
    c = at["head"] + V3(0.10, 0.04, 0.16)
    for s in "LR":
        P["hand"][s] = dict(pos=c + V3(SX[s] * 0.05, -0.03, 0.02), axis=nrm(at["ankleL"] - c), pole=(SX[s], -0.8, 0.2), clav=16)
    P["gear"] = lambda g, at: strap(g, at, "L", [at["gripL"], at["gripR"]])
    return P


# ------------------------------------------------------------------ deitado de lado
def on_side(bottom=90):
    """Deitado sobre o lado direito, joelho de baixo dobrado à frente e cabeça na mão."""
    R = rx(-90) @ rz(-90)
    C = rx(-77) @ rz(-90)
    P = free_body((0, 0, 0.180), R, C, rx(-66) @ rz(-90))
    b = math.radians(bottom * 0.62)
    P["foot"]["R"] = dict(up=R @ nrm(V3(0, -math.sin(b), -math.cos(b))), fore=R @ nrm(V3(0, 0.62, -0.78)), plantar=20)
    P["foot"]["L"] = dict(up=R @ V3(0, 0, -1), fore=R @ V3(0, 0.1, -1), plantar=20, pole=R @ FWD)
    at = look(P)
    touch(P, "R", at["head"] + P["Rh"] @ V3(-0.075, -0.01, 0.05), P["Rh"] @ V3(1, 0, 0.1), P["Rh"] @ V3(0, 0.5, 1), V3(-0.55, 0.6, -0.12), clav=6)
    return P, R


def rest_on_hip(P, R):
    """Mão de cima descansando no quadril."""
    return touch(P, "L", look(P)["hip"] + R @ V3(0.180, -0.03, 0.06), R @ V3(-1, 0, 0), R @ V3(0, -0.5, -1), R @ V3(0.5, 1, 0.1), curl=(18, 22, 12))


@move("on-your-side-quad-stretch", -20, 16)
def _(t):
    P, R = on_side(84)
    a = math.radians(-8 + 26 * t)
    P["foot"]["L"] = dict(up=R @ V3(0, math.sin(a), -math.cos(a)), fore=R @ nrm(V3(0, 0.66, 0.75 + 0.1 * t)), plantar=30)
    at = look(P)
    F = at["RfootL"]
    touch(P, "L", at["ankleL"] + F @ V3(0, -0.04, 0.045), F @ V3(0, 0.3, -1), F @ V3(-1, 0, 0), R @ V3(1, 0.6, 0), curl=HOLD, prot=-12)
    return in_reach(P, sides="L")


@move("quad-stretch", -20, 16)
def _(t):
    P, R = on_side(60)
    a = math.radians(-2 + 30 * t)
    P["foot"]["L"] = dict(up=R @ V3(0, math.sin(a), -math.cos(a)), fore=R @ nrm(V3(0, 1, 0.12 + 0.62 * t)), plantar=14)
    at = look(P)
    P["hand"]["L"] = dict(pos=at["shoL"] + R @ V3(0.02, -0.04, 0.24 + 0.05 * t), axis=nrm(at["ankleL"] - at["shoL"]), pole=R @ V3(0.8, -1, 0.3), clav=16)
    P["gear"] = lambda g, at: strap(g, at, "L", [at["gripL"]])
    return P


@move("side-lying-groin-stretch", -30, 28)
def _(t):
    P, R = on_side(84)
    d = mix((0.62, -0.62, -0.45), (0.86, -0.50, 0.30), t)
    P["foot"]["L"] = dict(up=R @ nrm(d), fore=R @ nrm(mix((0.05, 0.10, -1), (0.45, 0.0, -0.9), t)), plantar=10)
    at = look(P)
    k = mix(at["kneeL"], at["hip"], 0.16)
    touch(P, "L", k + R @ V3(0.02, 0.075, 0.0), R @ V3(0, -1, 0.2), R @ V3(-1, 0, 0.1), R @ V3(0.4, 1, 0.2), curl=HOLD)
    return in_reach(P, sides="L")


@move("side-lying-floor-stretch", -24, 18)
def _(t):
    P, R = on_side(84)
    P["Rc"] = R @ ry(6 * t)
    a = 26 * t
    P["foot"]["L"] = dict(up=R @ nrm(V3(-0.22 * t, 0.12 + 0.20 * t, -1)), fore=R @ nrm(V3(-0.30 * t, 0.10 + 0.12 * t, -1)), plantar=26, pole=R @ FWD)
    sh = look(P)["shoL"]
    q = math.radians(80 + 90 * t)
    touch(P, "L", sh + R @ V3(0.08 * math.sin(q), -0.55 * math.sin(q) * (1 - t) - 0.10, -0.55 * math.cos(q)), R @ V3(-1, 0, 0.1), R @ nrm(V3(0, -math.sin(q), -math.cos(q))), R @ V3(1, -0.5, 0), clav=22 * t)
    at = look(P)
    if t > 0.55:
        touch(P, "R", at["wristL"] + R @ V3(-0.045, 0, -0.02), R @ V3(1, 0, 0), R @ V3(0, 1, 0.3), R @ V3(-0.2, -1, 0.3), curl=HOLD, clav=20)
    return in_reach(P, sides="L")


# ------------------------------------------------------------------ banco, cadeira e barra
@move("on-your-back-quad-stretch", 58, 14)
def _(t):
    top = 0.44
    P = on_back(y=0.0, z=top + 0.105, arms=False)
    P["foot"]["R"] = dict(foot("R", 0.05, -0.42, 4, z=top, pole=V3(0, -0.3, 1)))
    P["foot"]["L"] = dict(up=nrm(V3(0.52, -0.84, -0.06 - 0.24 * t)), fore=nrm(V3(-0.04, 0.95 + 0.05 * t, -0.55 + 0.28 * t)), plantar=36)
    at = look(P)
    F = at["RfootL"]
    touch(P, "L", at["ankleL"] + F @ V3(0, -0.04, 0.045), F @ V3(0, 0.3, -1), F @ V3(-1, 0, 0), (1, 0.4, -0.3), curl=HOLD)
    touch(P, "R", at["hip"] + V3(-0.05, 0.22, 0.135), DOWN, V3(1, 0, 0), (-1, 0, 0.2))
    P["gear"] = lambda g, at: g.bench(-0.55, 0.95, top)
    return in_reach(P, sides="L")


@move("chair-leg-extended-stretch", 36, 12)
def _(t):
    P = chair_sit(-2, -2, 0)
    a = math.radians(2 + 52 * t)
    d = V3(math.sin(a), -math.cos(a), 0.02)
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(d + V3(0, 0, -0.04)), plantar=-12, pole=UP)
    for s in "LR":
        touch(P, s, (SX[s] * 0.225, 0.02, 0.475), IN(s) + DOWN * 0.3, DOWN + FWD * 0.3, (SX[s], 0.7, 0), curl=HOLD)
    return P


@move("chair-upper-body-stretch", 74)
def _(t):
    P = chair_sit(2 + 10 * t, 2 + 20 * t, 4)
    P["p"] = P["p"] + V3(0, -0.06, 0)
    for s in "LR":
        P["foot"][s] = foot(s, 0.15, -0.48, 10)
        touch(P, s, (SX[s] * 0.16, 0.235, 0.875), DOWN, V3(0, 1, -0.5), (SX[s], 0.5, 0.1), prot=-14, curl=(50, 60, 40), flat=False)
    return P


@move("chair-lower-back-stretch", 12)
def _(t):
    P = chair_sit(0, 0, 0)
    P["Rc"], P["Rh"] = ry(-32 * t), ry(-34 * t)
    touch(P, "R", (-0.235, 0.0, 0.47), V3(1, 0, 0), DOWN + FWD * 0.3, (-1, 0.5, 0.1), curl=HOLD)
    a = math.radians(150 + 24 * t)
    R = P["Rc"]
    d = R @ V3(math.sin(a) * 0.5 - 0.10 * t, -0.04, -math.cos(a))
    P["hand"]["L"] = dict(up=nrm(d), fore=nrm(d + R @ V3(-0.28, 0, 0)), axis=FWD, curl=(8, 10, 6), clav=24)
    return P


@move("spinal-stretch", 30, cycle=28)
def _(u):
    tw, lean = keyed(u, [(0, 0, 0), (0.14, 44, 0), (0.28, 0, 0), (0.42, 44, 0), (0.54, 8, 0), (0.72, 48, 1), (0.82, 48, 1), (1, 0, 0)])
    P = chair_sit(4 + 26 * lean, 0, 0, 0.22)
    P["Rc"] = rz(tw) @ rx(4 + 46 * lean)
    P["Rh"] = rz(tw) @ rx(14 + 46 * lean)
    return nape(P, 0.75)


@move("one-handed-hang", 26)
def _(t):
    bar = 2.02
    P = body((0.03, 0.885 - 0.028 * t), 2, 0, 0, x=-0.13 - 0.03 * t, feet={s: foot(s, 0.13, -0.04, 10) for s in "LR"})
    for s in "LR":
        P["foot"][s]["pos"] = P["foot"][s]["pos"] + V3(-0.13, 0, 0)
    P["Rc"] = ry(-6 * t)
    P["hand"]["L"] = dict(pos=(0.10, 0, bar), axis=(-1, 0, 0), pole=(0.8, -0.2, -0.5), clav=20 + 5 * t)
    relax(P, "R")
    P["gear"] = lambda g, at: pull_bar(g, bar)
    return P


# ------------------------------------------------------------------ com parceiro
@move("lying-crossover", -42, 18)
def _(t):
    P = free_body((0, 0, 0.108 + 0.035 * t), ry(-48 * t) @ rx(-90), ry(-5 * t) @ rx(-90), rx(-87))
    flat_leg(P, "R")
    wide_arms(P, out=0.52)
    d = mix((-0.25, -0.40, 0.9), (-0.90, -0.40, 0.20), t)
    P["foot"]["L"] = dict(up=nrm(d), fore=nrm(mix((-0.1, -0.85, -0.5), (0.05, -0.95, -0.15), t)), plantar=22)
    at = look(P)
    k = at["kneeL"]
    return assist(P, (0.44, 0.20), -90, {"L": (k + V3(0.055, 0.03, 0.055), V3(-0.8, 0, -0.6), V3(-0.4, -0.6, 0.2)), "R": (at["shoL"] + V3(0.02, -0.02, 0.075), DOWN, V3(-1, 0.2, 0))})


@move("adductor-groin", 128, 14)
def _(t):
    P = on_back()
    a = math.radians(12 + 32 * t)
    for s in "LR":
        d = V3(SX[s] * math.sin(a), -0.06, math.cos(a))
        P["foot"][s] = dict(up=nrm(d), fore=nrm(d), plantar=16, pole=BACK)
    at = look(P)
    return assist(P, (0, -0.46), 180, {o: (at["ankle" + s] + V3(SX[s] * -0.045, -0.03, -0.05), V3(SX[s], 0.3, 0), V3(0, 1, 0.3)) for s, o in (("L", "R"), ("R", "L"))})


def arms_back(P, a, out):
    for s in "LR":
        d = down_fwd(-a, SX[s], out)
        P["hand"][s] = dict(up=nrm(d), fore=nrm(d + V3(0, 0.05, 0)), axis=nrm(V3(0, -d[2], d[1]) * -1 + V3(0, 0, 0.001)), curl=(10, 12, 8), clav=0, prot=-14)
    return P


@move("seated-biceps", 66)
def _(t):
    P = arms_back(floor_sit(4, 8, 4, legs="bent"), 40 + 36 * t, 0.22)
    at = look(P)
    return assist(P, (0, 0.98), 0, {s: (at["wrist" + s] + X(s, 0.045), IN(s), FWD + DOWN * 0.3) for s in "LR"})


@move("seated-front-deltoid", 40)
def _(t):
    P = floor_sit(2, 4, 2, legs="bent")
    a = math.radians(24 + 40 * t)
    for s in "LR":
        d = V3(SX[s] * math.cos(a), math.sin(a), -0.10)
        P["hand"][s] = dict(up=nrm(d), fore=nrm(d), axis=nrm(V3(SX[s] * math.sin(a), -math.cos(a), 0)), curl=(10, 12, 8), clav=0, prot=-16)
    at = look(P)
    return assist(P, (0, 0.72), 0, {s: (at["wrist" + s] + V3(SX[s] * 0.0, -0.045, 0.0), BACK, X(s) + DOWN * 0.3) for s in "LR"})


def overhead_pair(t, wrist_more):
    P = floor_sit(0, 0, 8, legs="bent")
    P["Rc"] = ry(-8 * t * (1 - wrist_more))
    elbow_up(P, "L", 0.15 + 0.75 * t)
    touch(P, "R", look(P)["kneeR"] + V3(0, 0.04, 0.075), DOWN, FWD, (-1, 0.4, 0.3), curl=(20, 24, 14))
    at = look(P)
    return assist(P, (0.04, 0.60), 0, {"L": (at["elbowL"] + V3(0.04, -0.015, 0.02), V3(-1, 0.3, -0.2), UP + FWD * 0.4), "R": (at["wristL"] + V3(-0.03, 0.035, 0.0), FWD + V3(0.5, 0, 0), V3(0.7, 0, 0.7))}, kneel=True)


@move("overhead-lat", 52)
def _(t):
    return overhead_pair(t, 0.0)


@move("overhead-triceps", 52)
def _(t):
    return overhead_pair(t, 1.0)


@move("lying-glute", -42, 16)
def _(t):
    P = on_back()
    P["foot"]["L"] = dict(up=nrm(V3(0.22 - 0.10 * t, -0.25 + 0.62 * t, 1)), fore=nrm(V3(-0.95, -0.16 + 0.10 * t, 0.10)), plantar=0)
    touch(P, "R", (-0.42, 0.10, 0.042), DOWN, FWD, (-1, 0, 0.3))
    at = look(P)
    return assist(P, (0.62, -0.02), -90, {"R": (at["kneeL"] + V3(0.05, -0.03, 0.04), V3(-0.8, 0.5, -0.4), V3(-0.3, 0.2, 1)), "L": (mix(at["ankleL"], at["kneeL"], 0.18) + V3(0.0, -0.055, 0.02), BACK, V3(-0.8, 0, 0.5))})


def shoulders_push(P, y=0.62):
    at = look(P)
    n = P["Rc"] @ FWD
    return assist(P, (0, y), 0, {s: (at["sho" + s] + P["Rc"] @ V3(-SX[s] * 0.04, 0.085, 0.0), n, P["Rc"] @ UP) for s in "LR"})


@move("seated-glute", 66)
def _(t):
    P = bent_leg(floor_sit(2 + 10 * t, 6 + 30 * t, 8 + 16 * t), "R")
    k = look(P)["kneeR"]
    P["foot"]["L"] = dict(pos=k + V3(-0.03, 0.09, 0.085), pole=(1, -0.6, 0.25), plantar=0)
    at = look(P)
    for s in "LR":
        c = mix(at["ankleL"], at["kneeL"], 0.12 if s == "R" else 0.80)
        touch(P, s, c + V3(0, -0.01, 0.065), DOWN, FWD, (SX[s], 0.5, 0.2), curl=(20, 24, 14))
    return shoulders_push(P)


@move("seated-hamstring", 74)
def _(t):
    P = floor_sit(6 + 22 * t, 12 + 40 * t, 14 + 26 * t)
    at = look(P)
    for s in "LR":
        touch(P, s, at["sho" + s] + nrm(mix((SX[s] * -0.02, -0.40, -0.40), (0, -0.52, -0.28), t)) * 0.545, DOWN, FWD, (SX[s], 0.4, 0.3), curl=(12, 14, 8))
    return shoulders_push(P)


@move("behind-head-chest-stretch", 46)
def _(t):
    P = nape(floor_sit(-2, -2 * t, 2, legs="bent"), 0.45 + 0.75 * t)
    for s in "LR":
        P["hand"][s]["prot"] = -4 - 16 * t
    at = look(P)
    return assist(P, (0, 0.64), 0, {s: (at["elbow" + s] + V3(SX[s] * -0.01, -0.045, 0.0), BACK, X(s) * 0.4 + UP) for s in "LR"})


@move("lying-hamstring", 76, 12)
def _(t):
    P = on_back()
    a = 60 + 38 * t
    air_leg(P, "L", a, 0, plantar=8)
    at = look(P)
    n = air(a + 90)
    return assist(P, (-0.36, -0.44 + 0.22 * t), 135, {"R": (at["ankleL"] - n * 0.045 - air(a) * 0.03, n, UP + V3(0.4, 0, 0)), "L": (mix(at["kneeL"], at["ankleL"], 0.12) + n * 0.065, -n, UP + V3(-0.4, 0, 0))})


@move("lying-prone-quadriceps", 100, 14)
def _(t):
    P = pillow_arms(on_belly(88, 74))
    P["foot"]["R"] = dict(up=nrm(V3(-0.04, 1, -0.03)), fore=nrm(V3(0, -0.20 - 0.95 * t, 1)), plantar=30)
    at = look(P)
    return assist(P, (-0.62, 0.36), 90, {"L": (at["kneeR"] + V3(-0.03, -0.05, 0.075), DOWN, V3(1, 0, 0)), "R": (at["ankleR"] + V3(0, 0.05, 0.0), FWD + DOWN * 0.2, V3(1, 0, 0.3))})


@move("lying-bent-leg-groin", 118, 20)
def _(t):
    P = on_back()
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.045, -0.42, 0.075), pole=V3(SX[s], -0.05, 0.95 - 0.80 * t), R=rz(SX[s] * 40) @ ry(SX[s] * (40 + 22 * t)))
    at = look(P)
    return assist(P, (0, -0.72), 180, {o: (at["knee" + s] + V3(SX[s] * -0.03, -0.02, 0.07), DOWN + X(s) * 0.4, BACK + X(s) * 0.4) for s, o in (("L", "R"), ("R", "L"))})


# ------------------------------------------------------------------ rolo
def props(P, y, x=0.21):
    """Mãos apoiadas no chão atrás do corpo."""
    for s in "LR":
        touch(P, s, (SX[s] * x, y, 0.045), DOWN, V3(SX[s] * 0.5, 0.8, 0), (SX[s] * 0.5, 1, 0.2))
    return P


def forearms(P, y, x=0.17):
    """Antebraços no chão, de bruços."""
    at = look(P)
    for s in "LR":
        E = V3(SX[s] * x, y, 0.045)
        P["hand"][s] = dict(up=nrm(E - at["sho" + s]), fore=nrm(V3(-SX[s] * 0.25, -1, 0.0)), axis=OVER(s), fingers=nrm(V3(-SX[s] * 0.2, -1, 0)), curl=(20, 26, 14), clav=0)
    return P


def crossed_arms(P):
    at = look(P)
    for s in "LR":
        touch(P, s, at["chest"] + P["Rc"] @ V3(-SX[s] * 0.14, -0.175 - (0.045 if s == "L" else 0), 0.05 - 0.02 * SX[s]), P["Rc"] @ BACK, P["Rc"] @ V3(-SX[s], 0.1, 0.35), P["Rc"] @ V3(SX[s] * 0.6, -0.5, -1), prot=16, curl=(12, 14, 10))
    return P


@move("lower-back-smr", 78, 12)
def _(t):
    d = 0.14 * (t - 0.5)
    P = crossed_arms(on_back(-80, -72, -58, y=-0.10 + d, z=0.215, arms=False))
    for s in "LR":
        P["foot"][s] = foot(s, 0.14, -0.60, 8, pole=V3(0, -0.4, 1))
    P["gear"] = lambda g, at: roll(g, (0, 0.045 + d / 2, 0.072))
    return P


@move("rhomboids-smr", 78, 12)
def _(t):
    d = 0.20 * (t - 0.5)
    P = crossed_arms(on_back(-94, -90, -72, y=-0.28 + d, z=0.262, arms=False))
    for s in "LR":
        P["foot"][s] = foot(s, 0.14, -0.72, 8, pole=V3(0, -0.4, 1))
    P["gear"] = lambda g, at: roll(g, (0, 0.03 + d / 2, 0.072))
    return P


@move("hamstring-smr", 74, 12)
def _(t):
    d = 0.22 * (t - 0.5)
    P = props(body((0.10 + d, 0.215), -28, -48, -18), 0.45)
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.09, 0.10 + d - 0.855, 0.150 if s == "L" else 0.17), R=rx(-72), pole=V3(0, 0, 1))
    P["gear"] = lambda g, at: roll(g, (0, -0.14 + d / 2, 0.072))
    return P


@move("calves-smr", 74, 12)
def _(t):
    d = 0.18 * (t - 0.5)
    P = props(body((0.14 + d, 0.20), -26, -46, -16), 0.48)
    P["foot"]["L"] = dict(pos=(0.07, 0.14 + d - 0.862, 0.185), R=rx(-74), pole=V3(0, 0, 1))
    P["foot"]["R"] = dict(pos=(0.03, 0.14 + d - 0.80, 0.285), R=rx(-74) @ rz(8), pole=V3(-0.5, 0, 1))
    P["gear"] = lambda g, at: roll(g, (0.03, -0.50 + d / 2, 0.072))
    return P


@move("piriformis-smr", 58, 12)
def _(t):
    d = 0.12 * (t - 0.5)
    P = body((0.0 + d, 0.250), -28, -54, -20)
    P["Rp"] = ry(10) @ P["Rp"]
    P["foot"]["R"] = foot("R", 0.13, -0.50, 6, pole=V3(-0.1, -0.3, 1))
    k = look(P)["kneeR"]
    P["foot"]["L"] = dict(pos=mix(k, look(P)["hip"], 0.12) + V3(0.0, 0.02, 0.09), pole=(1, -0.6, 0.3), plantar=0)
    touch(P, "L", (0.26, 0.37, 0.045), DOWN, V3(0.5, 0.8, 0), (0.6, 1, 0.2))
    touch(P, "R", (-0.24, 0.37, 0.045), DOWN, V3(-0.5, 0.8, 0), (-0.6, 1, 0.2))
    P["gear"] = lambda g, at: roll(g, (0.03, 0.02 + d / 2, 0.072))
    return P


def prone_roll(t, span=0.20, z=0.232):
    d = span * (t - 0.5)
    P = body((0.0 + d, z), 86, 70, 44)
    return forearms(P, look(body((0, z), 86, 70, 44))["shoL"][1]), d


@move("quadriceps-smr", 80, 12)
def _(t):
    P, d = prone_roll(t)
    P["foot"]["L"] = dict(up=nrm(V3(0.03, 1, 0.0)), fore=nrm(V3(0, 1, 0.14)), plantar=46, pole=DOWN)
    P["foot"]["R"] = dict(up=nrm(V3(-0.03, 1, 0.0)), fore=nrm(V3(0.02, 1, 0.30)), plantar=46, pole=DOWN)
    P["gear"] = lambda g, at: roll(g, (0, 0.22 + d / 2, 0.072))
    return P


@move("adductor", 152, 22)
def _(t):
    P, d = prone_roll(t, 0.0, 0.215)
    dx = 0.14 * (t - 0.5)
    P["p"] = P["p"] + V3(-dx, 0, 0)
    P["foot"]["L"] = dict(up=nrm(V3(0.90, 0.34, 0.0)), fore=nrm(V3(0.30, 1, -0.10)), plantar=40)
    P["foot"]["R"] = dict(up=nrm(V3(-0.05, 1, -0.10)), fore=nrm(V3(0, 1, -0.06)), plantar=64, pole=DOWN)
    P["gear"] = lambda g, at: roll(g, (0.32 - dx / 2, 0.10, 0.072), (-0.34, 0.90, 0))
    return P


def side_prop(hip_y, hip_z, phi, E):
    """De lado sobre o antebraço direito; `phi` levanta o tronco."""
    R = rx(-90 + phi) @ rz(-90)
    P = free_body((0, hip_y, hip_z), R, rx(-90 + phi) @ rz(-90), rx(-90 + phi * 1.8) @ rz(-90))
    for s in "LR":
        P["foot"][s] = dict(up=R @ nrm(V3(0, 0, -1)), fore=R @ nrm(V3(0, 0.02, -1)), pole=R @ FWD, plantar=10)
    sh = look(P)["shoR"]
    P["hand"]["R"] = dict(up=nrm(V3(sh[0] - 0.02, E, 0.045) - sh), fore=nrm(V3(-1, 0.15, 0)), axis=nrm(V3(0.1, 1, 0)), fingers=nrm(V3(-1, 0.1, 0)), curl=(16, 20, 12), clav=0)
    return P, R


def cross_front(P, y, x=-0.30):
    """Perna de cima cruzada à frente, com o pé no chão."""
    P["foot"]["L"] = dict(pos=(x, y, 0.078), R=rz(-90), pole=V3(-0.7, -0.35, 1))
    return P


@move("iliotibial-tract-smr", -34, 14)
def _(t):
    d = 0.18 * (t - 0.5)
    P, R = side_prop(0.0 + d, 0.390, 14, 0.45)
    rest_on_hip(cross_front(P, -0.16), R)
    P["gear"] = lambda g, at: roll(g, (0.0, -0.24 + d / 2, 0.072))
    return P


@move("peroneals-smr", -34, 14)
def _(t):
    d = 0.16 * (t - 0.5)
    P, R = side_prop(0.04 + d, 0.405, 10, 0.50)
    rest_on_hip(cross_front(P, -0.22), R)
    P["gear"] = lambda g, at: roll(g, (0.0, -0.62 + d / 2, 0.072))
    return P


def side_roller(t, arm_up):
    """De lado, com o rolo sob o braço ou logo atrás da axila."""
    d = 0.12 * (t - 0.5)
    R = rx(-90 + 5) @ rz(-90 + (14 if arm_up else 0))
    P = free_body((0, d, 0.300 if arm_up else 0.345), R, R, R @ ry(4))
    P["foot"]["R"] = dict(pos=(-0.02, d - 0.72, 0.075), R=R @ rx(14), pole=R @ V3(0, -1, 0))
    cross_front(P, -0.38, -0.34)
    sh = look(P)["shoR"]
    if arm_up:
        P["hand"]["R"] = dict(up=nrm(V3(0.10, 0.95, -0.10)), fore=nrm(V3(0.05, 1, -0.10)), axis=nrm(V3(-1, 0, 0)), curl=(12, 16, 10), clav=16)
        P["Rh"] = R @ ry(-8)
    else:
        P["hand"]["R"] = dict(up=nrm(V3(-0.06, -1, -0.05)), fore=nrm(V3(-0.5, -0.8, -0.12)), axis=nrm(V3(-0.2, 0, 1)), curl=(20, 26, 14), clav=0)
    rest_on_hip(P, R)
    y = sh[1] - (0.10 if arm_up else 0.13) - d / 2
    P["gear"] = lambda g, at: roll(g, (0.02, y, 0.072))
    return P


@move("brachialis-smr", -34, 14)
def _(t):
    return side_roller(t, False)


@move("latissimus-dorsi-smr", -34, 14)
def _(t):
    return side_roller(t, True)


def stick(g, c, d):
    d = nrm(d)
    g.rod(c - d * 0.24, c + d * 0.24, 0.011, "iron")
    g.rod(c - d * 0.125, c + d * 0.125, 0.024, "band", 0.006)


@move("foot-smr", 62, 10, focus=("ankleL", 0.60))
def _(t):
    P = chair_sit(0, 2, 6)
    d = 0.13 * (t - 0.5)
    r = 0.038
    P["foot"]["L"] = dict(pos=(0.14, -0.40 - d, 0.072 + 2 * r), R=rx(4 - 10 * (t - 0.5)), pole=V3(0, -1, 0.1))
    at = look(P)
    for s in "LR":
        touch(P, s, at["hip"] + V3(SX[s] * 0.12, -0.26, 0.085), DOWN, FWD, (SX[s], 0.5, 0.1), curl=(20, 24, 14))
    P["gear"] = lambda g, at: (chair(g), g.disc((0.14, -0.455 - d / 2, r), (1, 0, 0), r, 0.22, "band", 0.006))
    return P


@move("anterior-tibialis-smr", 62, 10)
def _(t):
    P = bent_leg(bent_leg(floor_sit(12 + 6 * t, 26 + 14 * t, 34, legs="bent"), "L"), "R")
    at = look(P)
    k, a = at["kneeL"], at["ankleL"]
    f = nrm(a - k)
    n = nrm(V3(0.45, 0, 0) + nrm(np.cross(f, V3(1, 0, 0))) * (1 if np.cross(f, V3(1, 0, 0))[1] < 0 else -1))
    c = mix(k, a, 0.18 + 0.58 * t) + n * 0.078
    ax = nrm(np.cross(f, n))
    ax = ax if ax[0] > 0 else -ax
    for s in "LR":
        P["hand"][s] = dict(pos=c + ax * SX[s] * 0.185, axis=-ax * SX[s], pole=(SX[s], 0.6, 0.3), clav=0, prot=8)
    P["gear"] = lambda g, at: stick(g, c, ax)
    return P


@move("neck-smr", 142)
def _(t):
    P = body(chest=2, head=12)
    at = look(P)
    c = at["chest"] + V3(0, 0.055, 0.235 - 0.13 * t) + V3(0, 0.02 * t, 0)
    for s in "LR":
        P["hand"][s] = dict(pos=c + X(s, 0.185), axis=OVER(s), pole=(SX[s], -0.3, -0.2), clav=12)
    P["gear"] = lambda g, at: stick(g, c, (1, 0, 0))
    return P
