"""Exercícios de peso do corpo criados para o gerador de treinos. Usa os blocos dos demais arquivos."""


def on_waist(P):
    """Mãos na cintura, acompanhando a inclinação do quadril."""
    h, R = look(P)["hip"], P["Rp"]
    for s in "LR":
        P["hand"][s] = dict(pos=h + R @ V3(SX[s] * 0.175, -0.04, 0.10), axis=R @ nrm(V3(-SX[s] * 0.2, -0.75, 0.5)), fingers=R @ V3(-SX[s] * 0.35, -0.7, -0.6),
                            pole=R @ V3(SX[s], 0.5, 0), curl=(14, 20, 12))
    return P


def chair_side(P):
    """Mão direita no encosto da cadeira ao lado e braço esquerdo solto."""
    return in_reach(beside(relax(P, "L"), -0.35, 0.92, -0.06), 0.515, "R")


# ------------------------------------------------------------------ panturrilhas
@move("bodyweight-calf-raise", 112, 8)
def _(t):
    return chair_side(toes_up(t))


@move("single-leg-bodyweight-calf-raise", 112, 8)
def _(t):
    P = toes_up(t, x=0.06)
    P["foot"]["L"] = dict(up=nrm(V3(0.03, -0.06, -1)), fore=nrm(V3(0, 0.95, -0.45)), plantar=24)
    return chair_side(P)


@move("bent-knee-bodyweight-calf-raise", 112, 8)
def _(t):
    P = toes_up(t, lean=8)
    P["p"] = P["p"] + V3(0, 0.03, -0.075)
    return chair_side(P)


# ------------------------------------------------------------------ flexões
def knee_push(t, x, top, low, y, out):
    """Flexão apoiada nos joelhos: o corpo gira reto a partir deles."""
    P = tall_kneel(mix(top, low, t), 0, -22, 0.48)
    P["p"] = P["p"] + V3(0, 0, 0.045 * t)
    for s in "LR":
        palms(P, s, SX[s] * x, y, out=out)
    return on_mat(P, -0.75, 1.05)


@move("kneeling-push-up", 66, 10)
def _(t):
    return knee_push(t, 0.27, 56, 78, -0.36, 0.9)


@move("kneeling-close-grip-push-up", 60, 12)
def _(t):
    return knee_push(t, 0.12, 55, 77, -0.36, 0.3)


@move("pike-push-up", 78, 8)
def _(t):
    P = body((mix(0.06, -0.10, t), mix(0.81, 0.71, t)), mix(114, 124, t), mix(134, 143, t), mix(130, 128, t))
    for s in "LR":
        P["foot"][s] = foot(s, 0.12, 0.46, 6, 44)
        palms(P, s, SX[s] * 0.24, -0.60, out=0.8)
    return P


# ------------------------------------------------------------------ de bruços
def face_down(lift=0.0):
    P = body((0.0, 0.180), 90, 91 - 3 * lift, 82 - 4 * lift)
    for s in "LR":
        d = V3(SX[s] * 0.05, 1, -0.03)
        P["foot"][s] = dict(up=nrm(d), fore=nrm(d), plantar=52, pole=DOWN)
    return P


def prone_arms(t, side, ahead, low, high):
    """Braços esticados com o polegar para cima, saindo do chão."""
    P = face_down(t)
    for s in "LR":
        d = nrm(V3(SX[s] * side, -ahead, mix(low, high, t)))
        P["hand"][s] = dict(up=d, fore=d, axis=nrm(UP - d * (UP @ d)), curl=(8, 8, 5), clav=mix(4, 0, t), prot=mix(4, -14, t))
    return on_mat(P, -1.05, 1.0)


@move("prone-t-raise", 128, 22)
def _(t):
    return prone_arms(t, 1.0, 0.06, -0.10, 0.30)


@move("prone-y-raise", 126, 20)
def _(t):
    return prone_arms(t, 0.62, 0.85, -0.14, 0.30)


@move("reverse-snow-angel", 128, 30, frames=14)
def _(t):
    P = face_down(0.6)
    a = math.radians(mix(14, 160, t))
    for s in "LR":
        d = nrm(V3(SX[s] * math.sin(a), math.cos(a), 0.12))
        n = nrm(DOWN - d * (DOWN @ d))
        P["hand"][s] = dict(up=d, fore=d, axis=np.cross(n, d) * SX[s], fingers=d, curl=(6, 6, 4), clav=24 * float(smooth(t, 0.45, 1.0)), prot=-8)
    return on_mat(P, -1.05, 1.0)


# ------------------------------------------------------------------ pernas e quadril
@move("bodyweight-good-morning", 112, 8)
def _(t):
    return on_waist(hinge(t, 0.2, OVER, pit=74, knee=0.05))


@move("long-lever-glute-bridge", 74, 10)
def _(t):
    th = 17 * t
    P = body((0, 0.3), -90 - th, -90 - th * 0.75, -88)
    shift(P, "chest", (None, 0.30, 0.100 + 0.01 * t))
    y = look(P)["shoL"][1] - 0.44
    for s in "LR":
        P["foot"][s] = dict(pos=(SX[s] * 0.13, -0.86, 0.075), R=rx(-24), pole=V3(SX[s] * 0.1, -0.4, 1))
        touch(P, s, (SX[s] * 0.36, y, 0.042), DOWN, FWD, (SX[s], 0, 0.3))
    return on_mat(P)


@move("bodyweight-reverse-lunge", 62)
def _(t):
    return on_waist(back_step(t))


@move("side-lying-hip-abduction", 146, 14)
def _(t):
    P, R = on_side(0)
    P["p"] = P["p"] + V3(0, 0, 0.03)
    P["foot"]["R"] = dict(up=R @ V3(0, 0, -1), fore=R @ nrm(V3(0, 0.05, -1)), plantar=12, pole=R @ FWD)
    a = math.radians(mix(-5, 38, t))
    d = R @ nrm(V3(math.sin(a), 0.03, -math.cos(a)))
    P["foot"]["L"] = dict(up=d, fore=d, plantar=6, pole=R @ FWD)
    rest_on_hip(P, P["Rp"])
    return on_mat(in_reach(P, sides="L"), -1.0, 0.95)


# ------------------------------------------------------------------ antebraços
@move("hand-open-and-close", 34, 8, focus=("wristL", 0.42))
def _(t):
    P = body(chest=0, head=0)
    for s in "LR":
        d = nrm(V3(SX[s] * 0.10, -1, -0.12))
        P["hand"][s] = dict(up=d, fore=d, axis=(-SX[s], 0, 0), fingers=d, curl=(mix(4, 66, t), mix(4, 84, t), mix(2, 54, t)), clav=8)
    return P
