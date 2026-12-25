"""Cardio: esteiras, bicicletas, escadas, natação, remo na água e boxe. Usa os blocos dos demais arquivos."""


def flow(k, keys):
    """Curva fechada e contínua por (instante, vetor, vetor...): o último ponto emenda no primeiro."""
    T = [q[0] for q in keys]
    V = np.array([np.concatenate([np.atleast_1d(np.asarray(v, float)) for v in q[1:]]) for q in keys])
    n, k = len(T), k % 1.0
    i = max(j for j in range(n) if T[j] <= k)
    t = lambda j: T[j % n] + j // n
    m = lambda j: (V[(j + 1) % n] - V[(j - 1) % n]) / (t(j + 1) - t(j - 1))
    h = t(i + 1) - t(i)
    q = (k - T[i]) / h
    return (2 * q ** 3 - 3 * q ** 2 + 1) * V[i] + (q ** 3 - 2 * q ** 2 + q) * h * m(i) + (3 * q ** 2 - 2 * q ** 3) * V[(i + 1) % n] + (q ** 3 - q ** 2) * h * m(i + 1)


def ring(g, c, r, w=0.014, mat="iron", n=28):
    """Aro no plano vertical da bicicleta."""
    p = [c + V3(0, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    for a, b in zip(p, p[1:]):
        g.rod(a, b, w, mat)


def spokes(g, c, r, a, n=8, w=0.004, mat="steel"):
    for i in range(n):
        q = a + 2 * math.pi * i / n
        g.rod(c, c + V3(0, -r * math.sin(q), r * math.cos(q)), w, mat)


# ------------------------------------------------------------------ esteiras, trilha e trenó
def on_belt(P, u, travel_):
    """Leva o corpo para cima da esteira, com faixas da lona correndo junto com os pés."""
    base = MOVES["running-treadmill"]["pose"](0.0)["gear"]
    place(P, np.eye(3), (0, 0.10, 0.172))

    def part(g, at):
        base(g, at)
        gap = travel_ / 2
        for i in range(-5, 6):
            q = i * gap + (u * travel_) % gap
            if abs(q) < 0.66:
                g.box((0, q + 0.02, 0.1735), (0.40, 0.025, 0.003), mat="frame", bevel=0.0, fit=False)
    P["gear"] = part
    return P


@move("walking-treadmill", 74, 8, cycle=20)
def _(u):
    P = walk(u, (0.03, 0.877, 4, 3, 0), -0.21, 0.31, 0.09, lift=0.07, heel=42, duty=0.60, land=-14, yaw=6)
    c = math.cos(2 * math.pi * u)
    goes(P, (4 - 22 * c, 4 + 22 * c), 22, 0.10)
    return on_belt(P, u, 0.52 / 0.60)


@move("jogging-treadmill", 74, 8, cycle=14)
def _(u):
    P = run_legs(u, (0.0, 0.895, 7, 6, 1), stride_=0.32, arm=28, base=0.09, lift=0.20, heel=48)
    return on_belt(P, u, 0.32 * 1.30 / 0.40)


@move("trail-running-walking", 66, 8, cycle=14)
def _(u):
    """Subida de trilha: o chão inclinado passa por baixo dos pés."""
    a = 11.0
    k = math.tan(math.radians(a))
    P = run_legs(u, (-0.03, 0.885, 15, 16, 6), stride_=0.30, arm=38, base=0.10, lift=0.27, heel=58)
    up_ = V3(0, 0, 0.20)
    P["p"] = P["p"] + up_
    for s in "LR":
        f = P["foot"][s]
        f["pos"] = f["pos"] + up_ + V3(0, 0, -k * f["pos"][1])
        f["R"] = rx(-a) @ f["R"]
        if f.get("toes") is not None:
            f["toes"] = rx(-a) @ f["toes"]
    R = rx(-a)
    v = 0.30 * 1.30 / 0.40

    def part(g, at):
        g.box(V3(0, 0, 0.20) + R @ V3(0, 0, -0.032), (0.80, 1.70, 0.055), R, "step", 0.02)
        for i in range(-3, 4):
            for x, dy, r in ((0.30, 0.05, 0.050), (-0.31, 0.21, 0.042), (0.35, 0.33, 0.030), (-0.27, 0.42, 0.028)):
                q = i * v / 2 + dy + (u * v) % (v / 2)
                w = float(smooth(0.80 - abs(q), 0.0, 0.16))
                if w > 0.1:
                    g.ball(V3(0, 0, 0.20) + R @ V3(x, q, 0.0), r * w, "frame", fit=False)
    return gear_(P, part)


@move("prowler-sprint", 70, 8, cycle=12)
def _(u):
    P = walk(u, (0.22, 0.735, 57, 60, 16), 0.04, 0.64, 0.10, lift=0.20, heel=60, land=30)
    base = MOVES["sled-push"]["pose"](u)["gear"]
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.23, -0.50, 0.66), axis=UP, pole=(SX[s] * 0.6, 0.5, -0.8), clav=0, prot=8)
    return gear_(P, base)


# ------------------------------------------------------------------ bicicletas
@move("fan-bike", 62, 8, cycle=12)
def _(u):
    P = body((0.10, 1.00), 8, 12, 4)
    src = MOVES["bicycling-stationary"]["pose"](u)
    P["foot"] = src["foot"]
    crank = V3(0, -0.10, 0.36)
    piv, w = V3(0, -0.36, 0.42), 2 * math.pi * u
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.25, -0.40 + 0.095 * SX[s] * math.sin(w), 1.26), axis=nrm(V3(0, -0.12, 1)), pole=(SX[s] * 0.5, 0.6, -1), clav=0)

    def part(g, at):
        g.box((0, 0.12, 0.885), (0.20, 0.27, 0.06), bevel=0.028)
        g.beam((0, 0.12, 0.87), (0, 0.04, 0.30), 0.05)
        g.box((0, -0.08, 0.28), (0.10, 0.80, 0.12), mat="frame", bevel=0.03)
        c = V3(0, -0.68, 0.46)
        for x in (-0.05, 0.05):
            ring(g, c + V3(x, 0, 0), 0.335, 0.012, "frame")
            spokes(g, c + V3(x, 0, 0), 0.335, 0.2, 10, 0.004, "frame")
        for i in range(8):
            q = -w * 0.5 + math.pi * i / 4
            d = V3(0, math.cos(q), math.sin(q))
            g.box(c + d * 0.19, (0.075, 0.24, 0.008), rx(math.degrees(q)), "steel", 0.002)
        g.disc(c, (1, 0, 0), 0.055, 0.12, "iron", 0.006)
        g.beam(c + V3(0, 0.30, -0.08), (0, -0.42, 0.29), 0.06)
        for s in "LR":
            h, ax = at["grip" + s], at["axis" + s]
            x = SX[s] * 0.17
            g.rod(h - ax * 0.07, h + ax * 0.09, 0.018, "iron")
            g.rod(h - ax * 0.07, V3(x, piv[1], piv[2]), 0.015)
            cc = crank + V3(SX[s] * 0.075, 0, 0)
            f = 2 * math.pi * (u + (s == "R") * 0.5)
            ped = crank + V3(SX[s] * 0.12, -0.165 * math.sin(f), 0.165 * math.cos(f))
            g.beam(cc, ped - V3(SX[s] * 0.045, 0, 0), 0.028)
            g.box(ped + V3(0, 0, 0.005), (0.10, 0.09, 0.022), mat="iron", bevel=0.005)
        g.rod(piv - V3(0.18, 0, 0), piv + V3(0.18, 0, 0), 0.018)
        g.disc(crank, (1, 0, 0), 0.10, 0.13, "frame", 0.01)
        g.beam((0, -0.42, 0.32), (0, -0.52, 1.12), 0.045)
        g.box((0, -0.53, 1.18), (0.20, 0.04, 0.13), rx(-20), "iron")
        for y in (-0.72, 0.32):
            g.box((0, y, 0.025), (0.52, 0.08, 0.05), mat="frame")
            g.beam((0, y, 0.04), (0, y * (0.62 if y < 0 else 0.9), 0.26), 0.05)
    return gear_(P, part)


@move("recumbent-bike", 64, 10, cycle=12)
def _(u):
    hip, crank, r = V3(0, 0.36, 0.56), V3(0, -0.45, 0.46), 0.145
    P = body(hip[1:], -22, -20, -4)
    ped = {}
    for s, ph in (("L", 0.0), ("R", 0.5)):
        f = 2 * math.pi * (u + ph)
        ped[s] = crank + V3(SX[s] * 0.12, -r * math.cos(f), -r * math.sin(f))
        R = rx(-62 + 10 * math.sin(f))
        P["foot"][s] = dict(pos=ped[s] + R @ ((ANK - BALL) * V3(0, 1, 1) + V3(0, 0, 0.022)), R=R, pole=V3(SX[s] * 0.05, -0.2, 1))
        P["hand"][s] = dict(pos=(SX[s] * 0.27, hip[1] - 0.02, hip[2] - 0.02), axis=FWD, pole=(SX[s], 1, 0), clav=0)

    def part(g, at):
        seat_machine(g, (hip[1], hip[2]), -21, 0.62)
        g.box((0, -0.10, 0.12), (0.13, 1.20, 0.10), mat="frame", bevel=0.03)
        g.box(crank + V3(0, -0.02, -0.02), (0.11, 0.52, 0.46), mat="step", bevel=0.09)
        g.disc(crank, (1, 0, 0), 0.09, 0.14, "frame", 0.01)
        for s in "LR":
            c = crank + V3(SX[s] * 0.075, 0, 0)
            g.beam(c, ped[s] - V3(SX[s] * 0.045, 0, 0), 0.028)
            g.box(ped[s], (0.10, 0.09, 0.022), P["foot"][s]["R"], "iron", 0.005)
            h = at["grip" + s]
            g.rod(h - V3(0, 0.10, 0), h + V3(0, 0.12, 0), 0.016, "iron")
            g.rod(h + V3(0, 0.12, 0), (0, h[1] + 0.12, hip[2] - 0.16), 0.014)
        g.beam((0, -0.62, 0.55), (0, -0.52, 1.02), 0.05)
        g.box((0, -0.50, 1.08), (0.24, 0.05, 0.17), rx(-18), "iron")
        for y in (-0.62, 0.46):
            g.box((0, y, 0.025), (0.52, 0.09, 0.05), mat="frame")
        g.beam((0, -0.62, 0.05), (0, -0.60, 0.25), 0.07)
    return gear_(P, part)


@move("bicycling", 66, 6, cycle=12)
def _(u):
    """Bicicleta de estrada: rodas girando e o chão correndo."""
    roll, wr = math.radians(225), 0.335
    P = body((0.10, 1.00), 40, 50, 8)
    src = MOVES["bicycling-stationary"]["pose"](u)
    P["foot"] = src["foot"]
    crank, rear, front = V3(0, -0.10, 0.36), V3(0, 0.36, wr + 0.012), V3(0, -0.78, wr + 0.012)
    head, seat = V3(0, -0.56, 0.86), V3(0, 0.07, 0.80)
    for s in "LR":
        P["hand"][s] = dict(pos=(SX[s] * 0.20, -0.66, 1.00), axis=nrm(V3(0, -0.90, 0.30)), pole=(SX[s] * 0.5, 0.6, -1), clav=0, prot=6)
    m = marks(u, roll * wr, 2)

    def part(g, at):
        m(g)
        for c in (rear, front):
            ring(g, c, wr, 0.014)
            spokes(g, c, wr, -roll * u, 8)
            g.disc(c, (1, 0, 0), 0.026, 0.09, "steel", 0.003)
        g.box((0, 0.12, 0.885), (0.14, 0.27, 0.055), bevel=0.026)
        g.rod(seat, (0, 0.11, 0.87), 0.014)
        g.beam(seat, crank, 0.032)
        g.beam(seat, head, 0.032)
        g.beam(crank, head - V3(0, 0.03, 0.10), 0.038)
        g.beam(head + V3(0, -0.01 + 0.03, 0.10), head - V3(0, 0.04, 0.13), 0.036)
        for x in (-0.05, 0.05):
            g.rod(seat, rear + V3(x, 0, 0), 0.010, "frame")
            g.rod(crank, rear + V3(x, 0, 0), 0.011, "frame")
            g.rod(head - V3(0, 0.04, 0.13), front + V3(x, 0, 0), 0.012, "frame")
        stem = V3(0, -0.60, 0.985)
        g.rod(head + V3(0, 0.02, 0.10), stem, 0.015)
        g.rod(stem - V3(0.20, 0, 0), stem + V3(0.20, 0, 0), 0.014, "iron")
        for s in "LR":
            h, ax = at["grip" + s], at["axis" + s]
            g.rod(stem + X(s, 0.20), h - ax * 0.06, 0.014, "iron")
            g.rod(h - ax * 0.06, h + ax * 0.08, 0.016, "iron")
            f = 2 * math.pi * (u + (s == "R") * 0.5)
            ped = crank + V3(SX[s] * 0.12, -0.165 * math.sin(f), 0.165 * math.cos(f))
            g.beam(crank + X(s, 0.06), ped - X(s, 0.045), 0.024)
            g.box(ped + V3(0, 0, 0.005), (0.10, 0.08, 0.020), mat="iron", bevel=0.005)
        ring(g, crank + V3(-0.05, 0, 0), 0.095, 0.006, "steel", 20)
        g.disc(crank, (1, 0, 0), 0.028, 0.12, "frame", 0.004)
    return gear_(P, part)


# ------------------------------------------------------------------ elíptico e escadas
@move("elliptical-trainer", 66, 8, cycle=16)
def _(u):
    P = body((0.03, 1.095), 6, 5, 1)
    ped, joint, back = {}, {}, {}
    for s, ph in (("L", 0.0), ("R", 0.5)):
        f = 2 * math.pi * (u + ph)
        c, n = math.cos(f), math.sin(f)
        x = SX[s] * 0.14
        joint[s], back[s] = V3(x, -0.50 + 0.20 * c, 0.27), V3(x, 0.62 + 0.20 * c, 0.29 + 0.17 * n)
        ped[s] = (joint[s] + back[s]) / 2
        heel = 14 + 14 * c
        P["foot"][s] = foot(s, 0.14, ped[s][1] + 0.02, 6, heel, ped[s][2] + 0.035)
        P["foot"][s]["toes"] = None
        P["hand"][s] = dict(pos=(SX[s] * 0.25, -0.37 - 0.13 * c, 1.36), axis=nrm(V3(0, -0.15, 1)), pole=(SX[s] * 0.5, 0.6, -1), clav=0)

    def part(g, at):
        for s in "LR":
            h, ax = at["grip" + s], at["axis" + s]
            x = SX[s] * 0.21
            piv = V3(x, -0.50, 0.86)
            g.rod(h - ax * 0.08, h + ax * 0.10, 0.018, "iron")
            g.rod(h - ax * 0.08, piv, 0.017)
            g.rod(piv, V3(x, joint[s][1], joint[s][2]), 0.017)
            g.rod(V3(x, joint[s][1], joint[s][2]), joint[s], 0.014)
            g.beam(joint[s], back[s], 0.040)
            g.box(ped[s] + V3(0, 0, 0.024), (0.13, 0.36, 0.022), mat="step", bevel=0.008)
            hub = V3(SX[s] * 0.09, 0.62, 0.29)
            g.beam(hub, back[s] * V3(0, 1, 1) + V3(SX[s] * 0.09, 0, 0), 0.03)
            g.rod(back[s], back[s] * V3(0, 1, 1) + V3(SX[s] * 0.08, 0, 0), 0.014)
        g.disc((0, 0.62, 0.29), (1, 0, 0), 0.24, 0.10, "iron", 0.02)
        g.beam((0, -0.52, 0.04), (0, -0.52, 1.30), 0.07)
        g.rod((-0.23, -0.50, 0.86), (0.23, -0.50, 0.86), 0.02)
        g.box((0, -0.53, 1.38), (0.26, 0.05, 0.18), rx(-20), "iron")
        g.box((0, 0.05, 0.035), (0.09, 1.25, 0.06), mat="frame", bevel=0.01)
        for y in (-0.56, 0.66):
            g.box((0, y, 0.025), (0.56, 0.09, 0.05), mat="frame")
    return gear_(P, part)


@move("stairmaster", 62, 8, cycle=16)
def _(u):
    P = body((0.03, 1.075), 9, 8, 2, x=0.012 * math.sin(2 * math.pi * u))
    z = {}
    for s, ph in (("L", 0.0), ("R", 0.5)):
        z[s] = 0.30 + 0.115 * math.cos(2 * math.pi * (u + ph))
        P["foot"][s] = foot(s, 0.13, -0.02, 6, 0, z[s])
        P["hand"][s] = dict(pos=(SX[s] * 0.29, -0.34, 1.20), axis=nrm(V3(0, -1, 0.12)), pole=(SX[s] * 0.6, 0.8, -0.6), clav=0)
    in_reach(P, 0.575)

    def part(g, at):
        for s in "LR":
            x = SX[s] * 0.13
            g.box((x, -0.07, z[s] - 0.02), (0.16, 0.34, 0.035), mat="step", bevel=0.01)
            g.beam((x, -0.12, z[s] - 0.045), (x, -0.62, 0.32), 0.045)
            g.rod((x, -0.30, 0.06), (x, -0.32, mix(z[s] - 0.045, 0.32, 0.4)), 0.022, "iron")
            h, ax = at["grip" + s], at["axis" + s]
            xs = h[0]
            g.rod(h + ax * 0.32, h - ax * 0.26, 0.018, "iron")
            g.rod(h + ax * 0.32, (0, -0.66, 1.16), 0.018)
            g.beam((xs, h[1] + 0.24, h[2] - 0.05), (xs, h[1] + 0.24, 0.04), 0.035)
        g.box((0, -0.64, 0.36), (0.36, 0.20, 0.34), mat="frame", bevel=0.04)
        g.beam((0, -0.66, 0.40), (0, -0.66, 1.26), 0.07)
        g.box((0, -0.66, 1.34), (0.30, 0.05, 0.20), rx(-20), "iron")
        g.box((0, -0.20, 0.03), (0.66, 1.02, 0.05), mat="frame", bevel=0.015)
    return gear_(P, part)


@move("step-mill", 66, 8, cycle=20)
def _(u):
    """Degraus que descem sem parar; cada pé sobe dois degraus por ciclo."""
    rise, deep, yf, zf, duty = 0.20, 0.25, -0.24, 0.62, 0.58
    w = math.sin(2 * math.pi * u)
    P = body((0.0, 1.285 + 0.012 * math.cos(4 * math.pi * u)), 12, 10, 3, x=0.010 * w)
    for s, ph in (("L", 0.0), ("R", 0.5)):
        k = (u + ph) % 1.0
        if k < duty:
            y, z, heel = yf + 2 * deep * k, zf - 2 * rise * k, 34 * float(smooth(k / duty, 0.55, 1))
        else:
            q = (k - duty) / (1 - duty)
            e = q * q * (3 - 2 * q)
            y0, z0 = yf + 2 * deep * duty, zf - 2 * rise * duty
            y = mix(y0, yf, e) + 0.05 * math.sin(math.pi * q)
            z = mix(z0, zf, float(smooth(q, 0, 0.72))) + 0.09 * math.sin(math.pi * q)
            heel = mix(34, 0, float(smooth(q, 0, 0.8)))
        P["foot"][s] = foot(s, 0.11, y + 0.05, 6, heel, z)
        P["hand"][s] = dict(pos=(SX[s] * 0.31, -0.33, 1.37), axis=nrm(V3(0, -deep, rise)), pole=(SX[s] * 0.6, 0.8, -0.6), clav=0)
    in_reach(P, 0.575)
    d = nrm(V3(0, -deep, rise))

    def part(g, at):
        for i in range(-4, 4):
            y, z = yf - deep * i + 2 * deep * (u % 0.5), zf + rise * i - 2 * rise * (u % 0.5)
            f = float(smooth(z, 0.06, 0.20) * smooth(y + 0.70, 0.0, 0.14))
            if f > 0.08:
                g.box((0, y, z - 0.02), (0.52, deep * 0.98, 0.04 * f), mat="step", bevel=0.006)
                g.box((0, y + deep / 2 - 0.012, z - rise / 2 - 0.02), (0.52, 0.02, rise * f), mat="iron", bevel=0.003)
        for sx in (-1, 1):
            a = V3(sx * 0.245, 0.50, 0.03)
            g.beam(a, a + d * 1.46, 0.06)
            h = at["gripL" if sx > 0 else "gripR"]
            p, q = h + d * 0.36, h - d * 0.42
            g.rod(p, q, 0.019, "iron")
            g.rod(p, (sx * 0.30, -0.68, p[2] - 0.02), 0.018)
            g.rod(q, (sx * 0.30, q[1], 0.05), 0.018)
            g.beam((sx * 0.30, -0.68, 0.03), (sx * 0.30, -0.68, 1.62), 0.055)
            g.box((sx * 0.30, -0.06, 0.03), (0.08, 1.34, 0.06), mat="frame", bevel=0.01)
        g.box((0, -0.68, 1.64), (0.66, 0.06, 0.22), rx(-22), "iron")
        g.box((0, -0.66, 0.50), (0.54, 0.06, 0.90), mat="frame", bevel=0.02)
    return gear_(P, part)


# ------------------------------------------------------------------ na água
def lanes(g, u, z, travel_, x=0.86, n=3):
    """Raias da piscina: boias que correm para trás enquanto o corpo avança. `travel_` = metros por ciclo."""
    gap = abs(travel_) / n / 3
    for sx in (-x, x):
        g.rod((sx, -1.30, z), (sx, 1.30, z), 0.007, "rope", fit=False)
        for i in range(-24, 25):
            q = i * gap + u * travel_
            w = float(smooth(1.32 - abs(q), 0.0, 0.12))
            if w > 0.05:
                g.disc((sx, q, z), (0, 1, 0), 0.042 * w, gap * 0.72, "band" if i % 3 == 0 else "steel", 0.008, fit=False)


def stroke(P, s, k, keys, palm):
    """Braçada: direções do braço e do antebraço ao longo do ciclo, com a palma voltada para `palm`."""
    v = flow(k, keys)
    side = V3(SX[s], 1, 1)
    up, fo, p = nrm(v[:3] * side), nrm(v[3:6] * side), np.asarray(palm, float) * side
    P["hand"][s] = dict(up=up, fore=fo, axis=nrm(np.cross(p, fo) * SX[s]), curl=(8, 10, 8))


def flutter(P, u, beats=3, sup=1.0, amp=9.0):
    """Pernada alternada a partir do quadril. `sup` -1 = de costas."""
    for s, ph in (("L", 0.0), ("R", math.pi)):
        w = 2 * math.pi * beats * u + ph
        a = amp * math.sin(w)
        b = a + amp * 1.15 * (1 - math.cos(w))
        d = lambda q: V3(SX[s] * 0.03, sup * math.cos(math.radians(q)), sup * math.sin(math.radians(q)))
        P["foot"][s] = dict(up=nrm(d(a - 2)), fore=nrm(d(b - 2)), plantar=48, pole=V3(0, 0, -sup))
    return P


SEA = 0.86  # nível da água

CRAWL = [(0.0, (0.04, -1, 0.02), (0.0, -1, -0.06)), (0.16, (0.12, -1, -0.08), (0.05, -1, -0.30)), (0.33, (0.45, -0.75, -0.45), (-0.05, -0.35, -1)), (0.47, (0.45, 0.25, -0.62), (-0.30, 0.15, -1)),
         (0.60, (0.18, 1, -0.16), (0.02, 1, -0.30)), (0.72, (0.50, 0.75, 0.50), (0.30, 0.55, -0.65)), (0.84, (0.62, -0.10, 0.62), (0.25, -0.65, -0.60)), (0.93, (0.35, -0.85, 0.30), (0.02, -1, -0.32))]


@move("swimming-freestyle", 58, 16, cycle=24)
def _(u):
    roll = 24 * math.cos(2 * math.pi * (u - 0.30))
    P = body((0.12, SEA), 88, 88, 80)
    P["Rp"], P["Rc"] = ry(roll * 0.45) @ P["Rp"], ry(roll) @ P["Rc"]
    air = float(smooth(u, 0.56, 0.70) * (1 - smooth(u, 0.84, 0.98)))
    P["Rh"] = ry(-62 * air + 4) @ P["Rh"]
    for s, ph in (("L", 0.0), ("R", 0.5)):
        stroke(P, s, u + ph, CRAWL, (0, 0.6, -1))
    flutter(P, u)
    return gear_(P, lambda g, at: lanes(g, u, SEA + 0.02, 1.35))


BACKSTROKE = [(0.0, (0.12, 1, 0.02), (0.05, 1, -0.02)), (0.14, (0.55, 0.85, -0.25), (0.45, 0.95, -0.15)), (0.30, (0.88, 0.05, -0.42), (0.55, 0.55, 0.12)), (0.43, (0.62, -0.62, -0.42), (0.35, -0.75, -0.05)),
        (0.54, (0.22, -1, -0.12), (0.03, -1, -0.16)), (0.66, (0.14, -0.72, 0.70), (0.06, -0.72, 0.70)), (0.78, (0.08, 0.05, 1), (0.04, 0.05, 1)), (0.90, (0.08, 0.80, 0.60), (0.05, 0.80, 0.60))]


@move("swimming-backstroke", 118, 18, cycle=24)
def _(u):
    roll = 22 * math.cos(2 * math.pi * (u - 0.25))
    P = body((-0.12, SEA), -86, -84, -72)
    P["Rp"], P["Rc"] = ry(roll * 0.4) @ P["Rp"], ry(roll) @ P["Rc"]
    for s, ph in (("L", 0.0), ("R", 0.5)):
        stroke(P, s, u + ph, BACKSTROKE, (0.8, -1, -0.2))
    flutter(P, u, sup=-1.0)
    return gear_(P, lambda g, at: lanes(g, u, SEA + 0.02, -1.35))


FLY = [(0.0, (0.16, -1, 0.02), (0.06, -1, -0.04)), (0.18, (0.50, -0.88, -0.16), (0.28, -0.90, -0.42)), (0.33, (0.62, -0.20, -0.60), (-0.32, 0.05, -1)), (0.46, (0.28, 0.85, -0.30), (0.02, 1, -0.35)),
       (0.57, (0.55, 0.85, 0.10), (0.60, 0.80, 0.08)), (0.70, (0.98, 0.15, 0.28), (1, 0.12, 0.12)), (0.84, (0.80, -0.65, 0.22), (0.62, -0.85, 0.04))]


@move("swimming-butterfly", 52, 16, cycle=24)
def _(u):
    w = 4 * math.pi * u
    rise = float(smooth(u, 0.28, 0.52) * (1 - smooth(u, 0.66, 0.92)))
    P = body((0.12, SEA + 0.035 * math.sin(w - 0.3)), 88 + 9 * math.cos(w - 0.2), 92 - 24 * rise, 84 - 58 * rise)
    for s in "LR":
        stroke(P, s, u, FLY, (0, 0.6, -1))
        a = 9 * math.sin(w + 0.9) - 2
        b = a + 15 * (1 - math.cos(w + 0.9))
        d = lambda q: V3(SX[s] * 0.015, math.cos(math.radians(q)), math.sin(math.radians(q)))
        P["foot"][s] = dict(up=nrm(d(a) + X(s, -0.03)), fore=nrm(d(b)), plantar=48, pole=DOWN)
    return gear_(P, lambda g, at: lanes(g, u, SEA + 0.02, 1.35, 1.0))


FROG = [(0.0, (0.06, -1, 0.0), (0.0, -1, 0.0)), (0.14, (0.10, -1, -0.02), (0.05, -1, -0.02)), (0.30, (0.62, -0.80, -0.12), (0.50, -0.85, -0.22)), (0.44, (0.72, -0.35, -0.50), (-0.25, -0.62, -0.72)),
        (0.55, (0.24, -0.35, -0.85), (-0.35, -0.95, 0.02)), (0.68, (0.10, -0.92, -0.36), (-0.12, -1, 0.10)), (0.82, (0.06, -1, -0.02), (0.0, -1, 0.02))]
FROG_LEGS = [(0.0, (0.03, 1, 0.0), (0.02, 1, 0.02), 46), (0.30, (0.03, 1, -0.02), (0.02, 1, 0.04), 46), (0.44, (0.22, 0.86, -0.42), (0.10, 0.72, 0.62), 24), (0.58, (0.46, 0.60, -0.62), (0.18, 0.42, 0.82), -8),
        (0.68, (0.52, 0.78, -0.36), (0.66, 0.74, 0.18), -4), (0.80, (0.20, 1, -0.06), (0.10, 1, 0.02), 34)]


@move("swimming-breaststroke", 50, 18, cycle=26)
def _(u):
    rise = float(smooth(u, 0.26, 0.50) * (1 - smooth(u, 0.60, 0.80)))
    P = body((0.12, SEA + 0.01 * rise), 88 - 10 * rise, 90 - 30 * rise, 84 - 62 * rise)
    for s in "LR":
        stroke(P, s, u, FROG, (0, 0.35, -1))
        v = flow(u, FROG_LEGS)
        side = V3(SX[s], 1, 1)
        P["foot"][s] = dict(up=nrm(v[:3] * side), fore=nrm(v[3:6] * side), plantar=float(v[6]), pole=nrm(V3(SX[s] * 0.5, 0, -1)))
    return gear_(P, lambda g, at: lanes(g, u, SEA + 0.02, 1.35, 0.90))


@move("kickboard-swimming", 60, 16, cycle=16)
def _(u):
    P = body((0.12, SEA), 87, 82, 58)
    at = look(P)
    y = (at["shoL"][1] + at["shoR"][1]) / 2 - 0.50
    for s in "LR":
        touch(P, s, (SX[s] * 0.12, y, SEA + 0.065), DOWN, FWD, (SX[s], 0, -0.4), clav=24)
    y = float(min(look(P)["sho" + s][1] for s in "LR")) - 0.565
    for s in "LR":
        P["hand"][s]["pos"] = V3(SX[s] * 0.12, y, SEA + 0.065)
    in_reach(P, 0.575)
    flutter(P, u, 2)

    def part(g, at):
        g.box((0, y - 0.06, SEA + 0.035), (0.36, 0.46, 0.038), mat="band", bevel=0.018)
        lanes(g, u, SEA + 0.02, 0.60, n=2)
    return gear_(P, part)


@move("aqua-jogging", 62, 10, cycle=16)
def _(u):
    P = run_legs(u, (0.0, 0.90, 7, 5, 0), stride_=0.40, arm=34, base=0.10, lift=0.36, heel=50)
    place(P, np.eye(3), (0, 0, 0.22))
    z = 0.22 + 1.36

    def part(g, at):
        c = at["hip"] + P["Rp"] @ V3(0, 0.0, 0.13)
        g.box(c, (0.335, 0.255, 0.10), P["Rp"], "band", 0.045)
        gap = 0.13
        for sx in (-0.62, 0.62):
            g.rod((sx, -0.85, z), (sx, 0.85, z), 0.007, "rope")
            for i in range(-9, 10):
                q = i * gap + 3 * gap * u
                w = float(smooth(0.88 - abs(q), 0.0, 0.10))
                if w > 0.05:
                    g.disc((sx, q, z), (0, 1, 0), 0.042 * w, gap * 0.72, "band" if i % 3 == 0 else "steel", 0.008, fit=False)
    return gear_(P, part)


@move("rowing-on-water", 48, 18, cycle=24)
def _(u):
    """Remada no barco: a pá entra na água na puxada e volta erguida."""
    pull = u < 0.45
    t = float(smooth(u, 0.0, 0.45)) if pull else 1 - float(smooth(u, 0.48, 1.0))
    wet = float(smooth(u, 0.0, 0.05) * (1 - smooth(u, 0.42, 0.50)))
    P = MOVES["rowing-stationary"]["pose"](t)
    seat = look(P)["hip"].copy()
    lock = {s: V3(SX[s] * 0.62, 0.10, 0.60) for s in "LR"}
    for s in "LR":
        h = P["hand"][s]
        y = float(np.asarray(h["pos"], float)[1])
        pos = V3(SX[s] * mix(0.17, 0.13, 4 * t * (1 - t)), y, 0.70 + 0.07 * wet)
        h.update(pos=pos, axis=nrm(pos - lock[s]))
    in_reach(P, 0.585)
    sea = 0.27

    def part(g, at):
        for sx in (-1, 1):
            g.beam((sx * 0.20, -0.62, 0.30), (sx * 0.20, 0.75, 0.30), 0.05, "step")
            g.beam((sx * 0.20, -0.62, 0.30), (0, -1.15, 0.33), 0.05, "step")
            g.beam((sx * 0.20, 0.75, 0.30), (0, 1.25, 0.33), 0.05, "step")
        g.box((0, 0.07, 0.17), (0.36, 1.45, 0.05), mat="step", bevel=0.02)
        for sx in (-1, 1):
            g.box((sx * 0.185, 0.07, 0.235), (0.03, 1.40, 0.13), mat="step", bevel=0.01)
        for y0, y1 in ((-0.62, -1.15), (0.75, 1.25)):
            g.beam((0, y0, 0.21), (0, y1, 0.31), 0.12, "step")
        g.box((0, 0.22, 0.205), (0.12, 0.80, 0.03), mat="frame", bevel=0.005)
        g.box((0, seat[1], seat[2] - 0.115), (0.30, 0.26, 0.05), bevel=0.02)
        g.beam((0, seat[1], 0.21), (0, seat[1], seat[2] - 0.13), 0.07)
        for s in "LR":
            R = P["foot"][s]["R"]
            g.box(at["ankle" + s] + R @ V3(0, -0.07, -0.092), (0.12, 0.30, 0.03), R, "frame", 0.008)
            h, L = at["grip" + s], lock[s]
            d = nrm(L - h)
            tip = L + d * 0.95
            g.rod(h - d * 0.06, h + d * 0.10, 0.018, "iron")
            g.rod(h + d * 0.10, tip, 0.015)
            turn_ = mix(8, 82, wet)
            f = nrm(np.cross(d, UP))
            n = nrm(np.cross(f, d))
            c = math.cos(math.radians(turn_)), math.sin(math.radians(turn_))
            v, w = f * c[0] + n * c[1], n * c[0] - f * c[1]
            g.box(tip + d * 0.15, (0.34, 0.15, 0.016), np.stack([d, v, np.cross(d, v)], 1), "band", 0.006)
            g.rod(L - V3(0, 0, 0.05), (SX[s] * 0.20, -0.06, 0.31), 0.012, "frame")
            g.rod(L - V3(0, 0, 0.05), (SX[s] * 0.20, 0.26, 0.31), 0.012, "frame")
            g.rod(L - V3(0, 0, 0.06), L + V3(0, 0, 0.03), 0.018, "iron")
        for i in range(-4, 5):
            for x, dy, l in ((0.42, 0.0, 0.20), (-0.44, 0.17, 0.16), (0.95, 0.25, 0.16), (-0.98, 0.05, 0.20), (1.38, 0.1, 0.12), (-1.40, 0.30, 0.12)):
                q = i * 0.50 + dy - u * 1.0
                f_ = float(smooth(1.25 - abs(q), 0.0, 0.2))
                if f_ > 0.05:
                    g.box((x, q, sea - 0.05), (0.018 * f_, l * f_, 0.006), mat="steel", bevel=0.0, fit=False)
    P["gear"] = part
    return P


# ------------------------------------------------------------------ patins e boxe
@move("skating", 34, 10, cycle=28)
def _(u):
    h, base = 0.105, 0.09
    w = math.sin(2 * math.pi * u)
    x = 0.12 * w
    P = body((0.02, 0.80 + h), 30, 38, 6, x=x)
    P["Rc"] = rz(-10 * w) @ P["Rc"]
    keys = [(0.0, 0.10, -0.06, 0.0, 2, 4), (0.25, 0.16, -0.02, 0.0, 0, 4), (0.50, 0.12, 0.02, 0.0, 0, 14), (0.66, 0.30, 0.18, 0.0, 6, 32), (0.76, 0.44, 0.34, 0.035, 16, 34), (0.88, 0.26, 0.24, 0.10, 20, 14)]
    for s, ph in (("L", 0.0), ("R", 0.5)):
        fx, fy, fz, heel, yaw = flow(u + ph, keys)
        f = foot(s, max(fx, 0.06), fy, yaw, max(float(heel), 0), h + max(float(fz), 0), pole=V3(SX[s] * 0.12, -1, 0.1))
        f["toes"] = None
        P["foot"][s] = f
        P["foot"][s] = in_leg(P, s)
    goes(P, (12 + 38 * w, 12 - 38 * w), 40, 0.34)
    m = marks(u, 1.1, 2)

    def part(g, at):
        m(g)
        for s in "LR":
            R, a = P["foot"][s]["R"], at["ankle" + s]
            q = lambda y, z: a + R @ V3(0, y, z)
            g.box(q(-0.075, -ANK[2] - 0.006), (0.085, 0.27, 0.018), R, "iron", 0.006)
            g.box(q(-0.075, -ANK[2] - 0.035), (0.022, 0.25, 0.05), R, "frame", 0.004)
            for i in range(4):
                g.disc(q(-0.075 + 0.075 * (i - 1.5), -ANK[2] - 0.068), R @ V3(1, 0, 0), 0.036, 0.024, "band", 0.006)
            g.disc(a + R @ V3(0, 0.004, 0.035), nrm(at["knee" + s] - a), 0.056, 0.10, "pad", 0.012)
    return gear_(P, part)


@move("shadow-boxing", 58, 8, cycle=30)
def _(u):
    """Jab, direto, gancho e esquiva, voltando sempre à guarda."""
    gl, gr = V3(0.11, -0.36, 1.40), V3(-0.09, -0.24, 1.40)
    up, flat_ = V3(0, 0.1, 1), V3(1, 0, 0)
    #      instante, giro do peito, quadril (x, z), mão esquerda, eixo, cotovelo, mão direita, eixo, cotovelo
    guard = (-22, V3(0, 0, 0.862), gl, V3(-0.35, 0.1, 1), V3(0.5, 0, -1), gr, V3(0.35, 0.1, 1), V3(-0.5, 0, -1))
    jab = (-44, V3(0.02, -0.03, 0.855), V3(0.02, -0.80, 1.42), -flat_, V3(0.6, 0, -1), *guard[5:])
    cross = (34, V3(0.05, -0.05, 0.845), *guard[2:5], V3(0.0, -0.82, 1.42), flat_, V3(-0.6, 0, -1))
    hook = (-52, V3(0.0, -0.01, 0.850), V3(-0.10, -0.52, 1.40), V3(-0.9, 0.3, 0.3), V3(1, -0.1, 0.12), *guard[5:])
    load = (6, V3(0.05, 0, 0.840), V3(0.20, -0.30, 1.30), V3(-0.6, 0.1, 0.8), V3(1, 0.1, -0.5), *guard[5:])
    slip = (-6, V3(-0.12, -0.02, 0.760), gl + V3(-0.10, 0.02, -0.13), *guard[3:5], gr + V3(-0.12, 0.0, -0.13), *guard[6:])
    keys = [(0, *guard), (0.10, *jab), (0.22, *guard), (0.33, *cross), (0.46, *load), (0.57, *hook), (0.70, *guard), (0.84, *slip), (1.0, *guard)]
    yaw, hp, L, La, Lp, R, Ra, Rp_ = keyed(u, keys)
    yaw = float(yaw)
    low = (0.862 - hp[2]) / 0.1
    P = body((hp[1] + 0.02, hp[2]), 6 + 6 * low, 7 + 12 * low, 4, x=hp[0])
    P["Rc"] = rz(yaw) @ ry(-8 * low * (hp[0] < -0.03)) @ P["Rc"]
    P["Rp"] = rz(yaw * 0.5 - 6) @ P["Rp"]
    P["Rh"] = rz(-6) @ P["Rh"]
    turn_ = float(smooth(yaw, -10, 34))
    P["foot"] = dict(L=foot("L", 0.13, -0.24, 4), R=foot("R", 0.15, 0.26, 46 - 26 * turn_, 16 + 22 * turn_))
    P["hand"]["L"] = dict(pos=V3(*L), axis=nrm(La), pole=Lp, clav=6, prot=6)
    P["hand"]["R"] = dict(pos=V3(*R), axis=nrm(Ra), pole=Rp_, clav=6, prot=6)
    return in_reach(P, 0.575)
