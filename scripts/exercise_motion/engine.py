"""Motor das demonstrações em movimento do GrandFit.

Roda dentro do Blender (sem interface). Corpo, esqueleto e pesos: MakeHuman, CC0.
A postura vem de `moves.py`; aqui ficam a cinemática inversa, a deformação do corpo,
os músculos destacados, os aparelhos, a câmera e a luz.

    blender -b --factory-startup -P engine.py -- --out DIR [--preview] slug [slug ...]
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("GRANDFIT_MOTION_CACHE", Path.home() / ".cache/grandfit-anim"))
MH = CACHE / "mh"
CATALOG = HERE.parents[1] / "backend/data/workout_exercises_br.json"

# ---------------------------------------------------------------- matemática
V3 = lambda *a: np.array(a, float)
nrm = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)


def axang(a, t):
    a = nrm(a)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k


rx = lambda d: axang((1, 0, 0), math.radians(d))  # positivo inclina para a frente
ry = lambda d: axang((0, 1, 0), math.radians(d))
rz = lambda d: axang((0, 0, 1), math.radians(d))


def rotvec(r):
    c = max(-1, min(1, (np.trace(r) - 1) / 2))
    t = math.acos(c)
    if t < 1e-6:
        return V3(1, 0, 0), 0.0
    return nrm([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]), t


def lerp_r(a, b, k):
    ax, t = rotvec(a.T @ b)
    return a @ axang(ax, t * k)


def arc(a, b):
    a, b = nrm(a), nrm(b)
    c = np.cross(a, b)
    s = np.linalg.norm(c)
    return np.eye(3) if s < 1e-8 else axang(c, math.atan2(s, a @ b))


def frame(x, n):
    x = nrm(x)
    n = nrm(n - x * (n @ x))
    return np.stack([x, n, np.cross(x, n)], 1)


mix = lambda a, b, t: np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
smooth = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
SX = {"L": 1, "R": -1}

# ---------------------------------------------------------------- corpo
verts, faces, groups, g = [], [], [], ""
for line in open(MH / "base.obj"):
    if line.startswith("v "):
        verts.append([float(a) for a in line.split()[1:4]])
    elif line.startswith("g "):
        g = line.split()[1]
    elif line.startswith("f "):
        faces.append([int(a.split("/")[0]) - 1 for a in line.split()[1:]])
        groups.append(g)
V = np.array(verts)
for name, k in (
    ("caucasian-male-young", 1),
    ("universal-male-young-averagemuscle-averageweight", 0.05),
    ("universal-male-young-maxmuscle-averageweight", 0.95),
):
    for line in open(MH / f"{name}.target"):
        if line[0] != "#" and line.strip():
            i, x, y, z = line.split()
            V[int(i)] += k * V3(float(x), float(y), float(z))
V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) / 10
SKEL = json.load(open(MH / "default.mhskel"))
BODY = [f for f, a in zip(faces, groups) if a == "body"]
TIGHTS = [f for f, a in zip(faces, groups) if a == "helper-tights"]
EYES = [f for f, a in zip(faces, groups) if a in ("helper-l-eye", "helper-r-eye")]
BODY_IDS = np.unique(np.concatenate([np.array(f) for f in BODY]))
V[:, 2] -= V[BODY_IDS][:, 2].min()
JOINTS = {k: V[i].mean(0) for k, i in SKEL["joints"].items()}
# Corpo mais atlético. As juntas já foram lidas acima, então nenhuma postura muda.
for f in sorted((HERE / "corpo").glob("*.target")):
    k = next(v for n, v in (("pectoral", 0.6), ("dorsi", 0.8), ("vshape", 0.45), ("shoulder", 0.8), ("upperarm", 0.8),
                            ("lowerarm", 0.6), ("upperleg", 0.75), ("lowerleg", 0.8), ("tone", 0.6)) if n in f.name)
    for line in open(f):
        if line[0] != "#" and line.strip():
            i, x, y, z = line.split()
            V[int(i)] += k * V3(float(x), -float(z), float(y)) / 10
hd = lambda b: JOINTS[b + "____head"]
tl = lambda b: JOINTS[b + "____tail"]
BONES = list(SKEL["bones"])
PARENT = {b: SKEL["bones"][b]["parent"] for b in BONES}
IX = {b: i for i, b in enumerate(BONES)}
W = np.zeros((len(V), len(BONES)))
for b, l in json.load(open(MH / "default_weights.mhw"))["weights"].items():
    for i, w in l:
        W[i, IX[b]] = w
W /= np.maximum(W.sum(1, keepdims=True), 1e-9)

SHO, HIP, KNEE, ANK = hd("upperarm01.L"), hd("upperleg01.L"), hd("lowerleg01.L"), hd("foot.L")
BALL = np.append((hd("toe1-1.L") * 0.5 + hd("toe3-1.L") * 0.5)[:2], 0.0)
ROOT = hd("root")
L_ARM = np.linalg.norm(hd("lowerarm01.L") - SHO)
L_FORE = np.linalg.norm(hd("wrist.L") - hd("lowerarm01.L"))
L_THIGH = np.linalg.norm(KNEE - HIP)
L_SHIN = np.linalg.norm(ANK - KNEE)


def normals(p, fs):
    n = np.zeros_like(p)
    for f in fs:
        n[f] += np.cross(p[f[2]] - p[f[0]], p[f[-1]] - p[f[1]] if len(f) == 4 else p[f[1]] - p[f[0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


NB = normals(V, BODY)
if (NB[BODY_IDS, 1] * V[BODY_IDS, 1]).sum() < 0:
    NB = -NB


# ---------------------------------------------------------------- músculos (na posição de repouso)
def wsum(*bs):
    return sum(W[:, IX[b + s]] for b in bs for s in (".L", ".R"))


def limb(b1, b2, ref=None):
    out = np.zeros(len(V))
    for s, m in ((".L", V[:, 0] >= 0), (".R", V[:, 0] < 0)):
        a, c = hd(b1 + s), hd(b2 + s)
        if ref is None:
            out[m] = ((V[m] - a) @ (c - a)) / ((c - a) @ (c - a))
            continue
        d = nrm(c - a)
        q = V[m] - a
        q = q - np.outer(q @ d, d)
        q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
        e = V3(ref[0] * (1 if s == ".L" else -1), ref[1], ref[2])
        out[m] = q @ nrm(e - d * (e @ d))
    return out


def spindle(r, a, mid, half, c0, weight):
    """Ventre muscular: largo no meio, afina nas pontas."""
    return smooth(weight, 0.35, 0.65) * smooth(r - (c0 + (1.02 - c0) * np.abs((a - mid) / half) ** 2.2), -0.16, 0.16)


def blob(c, r, e=0.22):
    q = np.stack([np.abs(V[:, 0]), V[:, 1], V[:, 2]], 1)
    return 1 - smooth(np.linalg.norm((q - np.array(c)) / np.array(r), axis=1), 1 - e, 1 + e)


thigh = wsum("upperleg01", "upperleg02", "pelvis")
uarm = wsum("upperarm01", "upperarm02", "shoulder01")
arm = wsum("upperarm01", "upperarm02")
fore = wsum("lowerarm01", "lowerarm02")
shin = wsum("lowerleg01", "lowerleg02")
T_AT, A_AT = limb("upperleg01", "lowerleg01"), limb("upperarm01", "lowerarm01")
F_AT, S_AT = limb("lowerarm01", "wrist"), limb("lowerleg01", "foot")
AX = np.abs(V[:, 0])
front, back = smooth(-NB[:, 1], -0.05, 0.25), smooth(NB[:, 1], 0.0, 0.3)
trunk = (1 - smooth(uarm, 0.45, 0.75)) * (1 - smooth(limb("upperarm01", "lowerarm01") * (AX > 0.17), 0.30, 0.45))
Z = V[:, 2]
lat = back * trunk * smooth(Z, HIP[2] + 0.17, HIP[2] + 0.30) * (1 - smooth(Z, SHO[2] - 0.06, SHO[2] + 0.02))
lat *= smooth(AX - (0.004 + 0.12 * (1 - smooth(Z, HIP[2] + 0.12, HIP[2] + 0.34))), 0.0, 0.012)
lumbar = smooth(NB[:, 1], 0.2, 0.5) * smooth(Z, HIP[2] + 0.10, HIP[2] + 0.14)
lumbar *= (1 - smooth(Z, HIP[2] + 0.26, HIP[2] + 0.34)) * (1 - smooth(AX, 0.05, 0.075)) * smooth(AX, 0.003, 0.012)
MUSCLE = {
    "quads": spindle(limb("upperleg01", "lowerleg01", (0.35, -1, 0)), T_AT, 0.52, 0.47, -0.05, thigh),
    "hamstrings": spindle(limb("upperleg01", "lowerleg01", (0.05, 1, 0)), T_AT, 0.58, 0.42, 0.0, thigh),
    "glutes": blob((HIP[0] * 0.93, HIP[1] + 0.09, HIP[2]), (0.135, 0.15, 0.135)) * smooth(NB[:, 1], -0.55, -0.2),
    "calves": spindle(limb("lowerleg01", "foot", (0.1, 1, 0)), S_AT, 0.33, 0.36, -0.05, shin),
    "chest": blob((0.092, SHO[1] - 0.11, SHO[2] - 0.085), (0.115, 0.17, 0.085))
    * front * smooth(AX, 0.004, 0.014) * (1 - smooth(A_AT, 0.2, 0.34) * smooth(uarm, 0.5, 0.8)),
    "back": np.maximum(lat, lumbar),
    "abductors": np.maximum(spindle(limb("upperleg01", "lowerleg01", (1, -0.35, 0)), T_AT, 0.18, 0.46, 0.0, thigh), 0),
    "adductors": spindle(limb("upperleg01", "lowerleg01", (-1, -0.45, 0)), T_AT, 0.36, 0.40, 0.05, thigh),
    "traps": blob((0.045, SHO[1] + 0.075, SHO[2] - 0.005), (0.115, 0.13, 0.135)) * back * smooth(AX, 0.003, 0.011) * (1 - smooth(uarm, 0.3, 0.6)),
    "shoulders": spindle(limb("upperarm01", "lowerarm01", (1, 0.1, 0.9)), A_AT, 0.12, 0.42, -0.5, uarm),
    "triceps": spindle(limb("upperarm01", "lowerarm01", (0.35, 1, 0)), A_AT, 0.55, 0.42, -0.02, arm),
    "biceps": spindle(limb("upperarm01", "lowerarm01", (0.1, -1, 0)), A_AT, 0.62, 0.36, 0.05, arm),
    "forearms": spindle(limb("lowerarm01", "wrist", (0.6, -1, 0)), F_AT, 0.30, 0.42, -0.2, fore),
    "core": blob((0.0, HIP[1] - 0.10, HIP[2] + 0.19), (0.105, 0.2, 0.175), 0.12) * front * smooth(AX, 0.002, 0.009) * trunk,
}

# ---------------------------------------------------------------- mãos
HAND = {}
for s in "LR":
    w, f2, f5, f3 = (hd(f"{b}.{s}") for b in ("wrist", "finger2-1", "finger5-1", "finger3-1"))
    fing, knu = nrm((f2 + f5) / 2 - w), nrm(f2 - f5)
    pal = nrm(np.cross(fing, knu))
    pal = pal if pal @ (tl("finger3-3." + s) - f3) > 0 else -pal
    knu = nrm(knu - fing * (knu @ fing))
    HAND[s] = dict(F=np.stack([knu, fing, np.cross(knu, fing)], 1), pal=pal,
                   grip=(f2 + f5) / 2 * 0.62 + f3 * 0.30 + w * 0.08 + pal * 0.034,
                   flat=(f2 + f5) / 2 * 0.5 + w * 0.5 + pal * 0.018)


def ik(a, t, l1, l2, pole):
    d = t - a
    dist = min(np.linalg.norm(d), (l1 + l2) * 0.9995)
    d = nrm(d)
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    p = np.asarray(pole, float)
    p = nrm(p - d * (p @ d))
    return a + d * x + p * math.sqrt(max(l1 * l1 - x * x, 0)), a + d * dist


def solve(P):
    """Postura -> rotação e posição de cada osso. Devolve também punhos, pés e pegadas em P['at']."""
    R, Q, at = {}, {}, {}

    def put(b, r, q=None):
        R[b] = r
        pr = PARENT[b]
        Q[b] = q if q is not None else (Q[pr] + R[pr] @ (hd(b) - hd(pr)) if pr else hd(b))

    Rp, Rc, Rh = P["Rp"], P["Rc"], P["Rh"]
    put("root", Rp, np.asarray(P["p"], float))
    for s in "LR":
        put("pelvis." + s, Rp)
    for b, k in zip(("spine05", "spine04", "spine03", "spine02", "spine01"), (0.12, 0.36, 0.62, 0.86, 1)):
        put(b, lerp_r(Rp, Rc, k))
    for b, k in zip(("neck01", "neck02", "neck03", "head"), (0.25, 0.5, 0.8, 1)):
        put(b, lerp_r(Rc, Rh, k))
    at.update(chest=Q["spine01"], head=Q["head"], Rp=Rp, Rc=Rc, Rh=Rh)
    at["hip"] = Q["root"] + Rp @ (V3(0, HIP[1], HIP[2]) - ROOT)
    for s in "LR":
        o, sx, H, m = "." + s, SX[s], HAND[s], P["hand"][s]
        if m.get("flat") and "curl" not in m and "pos" in m and 0.02 < m["pos"][2] < 0.12:
            z = m["pos"][2]  # mão apoiada: a palma assenta no chão e os dedos esticam
            near = min(1.0, (0.12 - z) / 0.072)
            m = {**m, "pos": np.asarray(m["pos"], float) - V3(0, 0, near * min(0.043, z - 0.004)), "curl": tuple(c * (1 - 0.8 * near) for c in (8, 8, 5))}
        a0, e0, w0 = hd("upperarm01" + o), hd("lowerarm01" + o), hd("wrist" + o)
        point = H["flat"] if m.get("flat") else H["grip"]
        k = nrm(m["axis"])
        guess = Q["spine01"] + Rc @ (a0 - hd("spine01"))
        target = np.asarray(m["pos"], float) if "pos" in m else guess + nrm(m["up"]) * 0.3
        elev = math.degrees(math.acos(np.clip(nrm(target - guess) @ (Rc @ V3(0, 0, -1)), -1, 1)))
        lift = m.get("clav", max(0, elev - 70) * 0.27)
        Rcl = Rc @ ry(-sx * lift) @ rz(-sx * m.get("prot", 0))
        put("clavicle" + o, Rcl)
        put("shoulder01" + o, Rcl)
        put("upperarm01" + o, Rcl)
        A = at["sho" + s] = Q["upperarm01" + o]
        f = m.get("fingers")
        auto = f is None
        if "pos" not in m:
            E = A + nrm(m["up"]) * L_ARM
            Wp = E + nrm(m["fore"]) * L_FORE
            f = nrm(m["fore"]) if auto else f
        else:
            f = nrm(target - A) if auto else f
        for _ in range(8 if auto and "pos" in m else 1):
            ff = nrm(np.asarray(f, float) - k * (np.asarray(f, float) @ k))
            Fp = np.stack([k, ff, np.cross(k, ff)], 1)
            Rw = Fp @ H["F"].T
            if "pos" in m:
                E, Wp = ik(A, target - Rw @ (point - w0), L_ARM, L_FORE, m["pole"])
                if auto:
                    f = nrm(np.asarray(f, float) * 0.4 + nrm(Wp - E) * 0.6)
        n0, n1 = np.cross(e0 - a0, w0 - e0), np.cross(E - A, Wp - E)
        if np.linalg.norm(n1) < 0.0035:
            n1 = np.cross(E - A, -np.asarray(m.get("pole", (0, 1, 0)), float))
        Ru = frame(E - A, n1) @ frame(e0 - a0, n0).T
        Rf = frame(Wp - E, n1) @ frame(w0 - e0, n0).T
        put("upperarm01" + o, lerp_r(arc(Rcl @ (e0 - a0), E - A) @ Rcl, Ru, 0.45))
        put("upperarm02" + o, Ru)
        # a rotação da mão se distribui pelo antebraço
        d = nrm(Wp - E)
        r0 = nrm(np.cross(d, V3(1, 0.3, 0.2)))
        q = Rw @ Rf.T @ r0
        q = nrm(q - d * (q @ d))
        tw = math.atan2(np.cross(r0, q) @ d, r0 @ q)
        put("lowerarm01" + o, axang(d, tw * 0.2) @ Rf, E)
        put("lowerarm02" + o, axang(d, tw * 0.62) @ Rf)
        put("wrist" + o, Rw, Wp)
        at["grip" + s], at["axis" + s], at["elbow" + s], at["wrist" + s] = Wp + Rw @ (point - w0), k, E, Wp
        curl = m.get("curl", (8, 8, 5) if m.get("flat") else (62, 78, 50))
        axf = nrm(np.cross(H["F"][:, 1], H["pal"]))
        for n in "2345":
            put(f"metacarpal{int(n) - 1}{o}", Rw)
            t = 0
            for j, cc in zip("123", curl):
                t += cc
                put(f"finger{n}-{j}{o}", Rw @ axang(axf, math.radians(t)))
        th0 = nrm(tl("finger1-3" + o) - hd("finger1-1" + o))
        goal = nrm(H["F"][:, 0] * 0.15 + H["F"][:, 1] * 0.55 + H["pal"] * 0.85)
        ax, t = rotvec(arc(th0, goal))
        for j, kk in zip("123", (0.45, 0.75, 1.1)):
            put(f"finger1-{j}{o}", Rw @ axang(ax, t * kk * (0.1 if m.get("flat") else 0.8)))

        # perna
        l = P["foot"][s]
        put("upperleg01" + o, Rp)
        A = Q["upperleg01" + o]
        a0, e0, w0 = hd("upperleg01" + o), hd("lowerleg01" + o), hd("foot" + o)
        if "up" in l:
            E = A + nrm(l["up"]) * L_THIGH
            Wp = E + nrm(l["fore"]) * L_SHIN
            bend = np.cross(np.cross(E - A, Wp - E), E - A)
            pole = -bend if np.linalg.norm(bend) > 0.004 else np.asarray(l.get("pole", Rp @ V3(0, -1, 0)), float)
        else:
            pole = np.asarray(l["pole"], float)
            E, Wp = ik(A, np.asarray(l["pos"], float), L_THIGH, L_SHIN, pole)
        fwd = V3(0, -1, 0)
        n1 = np.cross(E - A, pole)
        Ru = frame(E - A, n1) @ frame(e0 - a0, np.cross(e0 - a0, fwd)).T
        Rf = frame(Wp - E, np.cross(Wp - E, pole + (E - A) * 0)) @ frame(w0 - e0, np.cross(w0 - e0, fwd)).T
        if abs(nrm(Wp - E) @ nrm(E - A)) < 0.999:
            Rf = frame(Wp - E, n1) @ frame(w0 - e0, np.cross(w0 - e0, fwd)).T
        put("upperleg01" + o, lerp_r(arc(Rp @ (e0 - a0), E - A) @ Rp, Ru, 0.5))
        put("upperleg02" + o, Ru)
        put("lowerleg01" + o, Rf, E)
        put("lowerleg02" + o, Rf)
        Rfoot = l["R"] if l.get("R") is not None else Rf @ rx(l.get("plantar", 0))
        put("foot" + o, Rfoot, Wp)
        if l.get("toes") is not None:  # dedos seguem no chão quando o calcanhar sobe
            for n in "12345":
                put(f"toe{n}-1{o}", l["toes"])
        at["knee" + s], at["ankle" + s], at["Rfoot" + s] = E, Wp, Rfoot
    for b in BONES:
        chain, x = [], b
        while x not in R:
            chain.append(x)
            x = PARENT[x]
        for y in reversed(chain):
            put(y, R[PARENT[y]])
    P["at"] = at
    return R, Q


BELLY = blob((0.0, HIP[1] - 0.10, HIP[2] + 0.17), (0.13, 0.16, 0.17), 0.7) * front


def skin(R, Q, belly=0.0):
    """`belly` puxa a barriga para dentro, em metros."""
    rest = V + BELLY[:, None] * V3(0, belly, 0) if belly else V
    T = np.stack([R[b] for b in BONES])
    q = np.stack([Q[b] - R[b] @ hd(b) for b in BONES])
    return np.einsum("vb,bij,vj->vi", W, T, rest, optimize=True) + W @ q


# ---------------------------------------------------------------- cena
BLUE, SKY = "#0F4DF0", "#6DB4F7"
rgba = lambda c: (*[(int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)], 1)


def material(name, color, rough=0.55, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgba(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = 0.3
    return m


def muscle_material(name, color):
    m = material(name, color, 0.62)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    last = None
    for attr, c in (("sec", SKY), ("pri", BLUE)):
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = attr
        r = nt.nodes.new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.38, 0.62
        nt.links.new(a.outputs["Fac"], r.inputs["Value"])
        x = nt.nodes.new("ShaderNodeMix")
        x.data_type = "RGBA"
        nt.links.new(r.outputs[0], x.inputs[0])
        x.inputs[7].default_value = rgba(c)
        if last:
            nt.links.new(last.outputs[2], x.inputs[6])
        else:
            x.inputs[6].default_value = rgba(color)
        last = x
    nt.links.new(last.outputs[2], b.inputs["Base Color"])
    return m


bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
MAT = dict(
    steel=material("steel", "#AEB5BD", 0.3, 0.9), iron=material("iron", "#4B535D", 0.5),
    pad=material("pad", "#434B55", 0.6), frame=material("frame", "#8E969F", 0.45, 0.35),
    cable=material("cable", "#5A626C", 0.5), band=material("band", "#C08A5A", 0.8), rope=material("rope", "#C9B48F", 0.9),
    step=material("step", "#6B747E", 0.7),
)


class Mesh:
    def __init__(self, name, fs, mat, subd=2, puff=0.0):
        self.ids = sorted({i for f in fs for i in f})
        mp = {i: k for k, i in enumerate(self.ids)}
        self.me = bpy.data.meshes.new(name)
        self.me.from_pydata(V[self.ids].tolist(), [], [[mp[i] for i in f] for f in fs])
        self.me.polygons.foreach_set("use_smooth", [True] * len(fs))
        self.me.materials.append(mat)
        for a in ("pri", "sec"):
            self.me.attributes.new(a, "FLOAT", "POINT")
        o = bpy.data.objects.new(name, self.me)
        self.obj = o
        S.collection.objects.link(o)
        if subd:
            md = o.modifiers.new("s", "SUBSURF")
            md.render_levels = md.levels = subd
        if puff:
            md = o.modifiers.new("p", "DISPLACE")
            md.strength, md.mid_level = puff, 0

    def paint(self, a, names):
        v = np.zeros(len(V))
        for n in names:
            v = np.maximum(v, MUSCLE.get(n, 0))
        self.me.attributes[a].data.foreach_set("value", v[self.ids])

    def move(self, x):
        self.me.vertices.foreach_set("co", x[self.ids].ravel())
        self.me.update()


skin_mat, short_mat = muscle_material("skin", "#A9AFB7"), muscle_material("short", "#3A4048")
SHORTS = [f for f in TIGHTS if V[f][:, 2].max() < HIP[2] + 0.135
          and T_AT[f].max() < 0.62 and AX[f].max() < 0.3]
COVERED = (AX < 0.3) & (T_AT < 0.5) & (Z < HIP[2] + 0.09)  # pele sob a bermuda não é desenhada
VISIBLE = [f for f in BODY if not COVERED[f].all()]
MESHES = [Mesh("body", VISIBLE, skin_mat), Mesh("shorts", SHORTS, short_mat, puff=0.007), Mesh("eyes", EYES, skin_mat, 0)]


PARTNER = []


def partner_meshes():
    """Segunda pessoa, em cinza-claro e sem músculos destacados; criada só quando um exercício pede."""
    if not PARTNER:
        light, cloth = material("partner", "#CDD2D8", 0.62), material("partner_short", "#7C858F", 0.62)
        for m, c in ((light, "#E4E8EC"), (cloth, "#7C858F")):
            m.diffuse_color = [(int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)] + [1]
        PARTNER.extend([Mesh("body2", VISIBLE, light), Mesh("shorts2", SHORTS, cloth, puff=0.007), Mesh("eyes2", EYES, light, 0)])
        if S.render.engine == "BLENDER_WORKBENCH":
            for m in PARTNER[:2]:
                m.obj.modifiers["s"].render_levels = 0
    return PARTNER


class Gear:
    """Aparelhos: redesenhados a cada quadro a partir de peças simples."""

    def __init__(self):
        self.objs, self.fit = [], []

    def clear(self):
        for o in self.objs:
            me = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
        self.objs, self.fit = [], []

    def _add(self, o, mat, bevel, fit):
        o.data.materials.append(MAT[mat])
        if bevel:
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
        self.objs.append(o)
        if fit:
            bpy.context.view_layer.update()
            self.fit += [np.array(o.matrix_world @ Vector(c)) for c in o.bound_box]
        return o

    def rod(self, a, b, r=0.0135, mat="steel", bevel=0.0, fit=True):
        a, b = np.asarray(a, float), np.asarray(b, float)
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=float(np.linalg.norm(b - a)), vertices=40, location=(a + b) / 2)
        o = bpy.context.object
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(nrm(b - a)))
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
        return self._add(o, mat, bevel, fit)

    def disc(self, c, d, r, w, mat="iron", bevel=0.008, fit=True):
        d = nrm(d)
        return self.rod(np.asarray(c) - d * w / 2, np.asarray(c) + d * w / 2, r, mat, bevel, fit)

    def box(self, c, size, R=None, mat="pad", bevel=0.015, fit=True):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        o = bpy.context.object
        for v in o.data.vertices:
            v.co = Vector([v.co[i] * size[i] for i in range(3)])
        if R is not None:
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = Matrix(R.tolist()).to_quaternion()
        return self._add(o, mat, bevel, fit)

    def beam(self, a, b, w=0.05, mat="frame", fit=True):
        a, b = np.asarray(a, float), np.asarray(b, float)
        z = nrm(b - a)
        x = nrm(np.cross(z, (0, 1, 0) if abs(z[1]) < 0.9 else (0, 0, 1)))
        return self.box((a + b) / 2, (w, w, np.linalg.norm(b - a)), np.stack([x, np.cross(z, x), z], 1), mat, 0.006, fit)

    def cable(self, a, b, fit=True):
        return self.rod(a, b, 0.0045, "cable", fit=fit)

    def barbell(self, c, d=(1, 0, 0), length=1.75, plate=0.2, fit=True):
        c, d = np.asarray(c, float), nrm(d)
        self.rod(c - d * length / 2, c + d * length / 2, fit=fit)
        for s in (-1, 1):
            self.disc(c + d * s * (length / 2 - 0.13), d, plate, 0.035, fit=fit)
            self.disc(c + d * s * (length / 2 - 0.09), d, plate * 0.72, 0.03, fit=fit)
            self.disc(c + d * s * (length / 2 - 0.175), d, 0.026, 0.03, "steel", 0.003)

    def dumbbell(self, c, d):
        c, d = np.asarray(c, float), nrm(d)
        self.rod(c - d * 0.075, c + d * 0.075, 0.015)
        for s in (-1, 1):
            self.disc(c + d * s * 0.105, d, 0.058, 0.075, bevel=0.012)

    def ball(self, c, r, mat="iron", fit=True):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=40, ring_count=20, location=c)
        o = bpy.context.object
        for p in o.data.polygons:
            p.use_smooth = True
        return self._add(o, mat, 0.0, fit)

    def kettlebell(self, c, d, hang):
        """Alça centrada em `c` ao longo de `d`; o peso fica no sentido de `hang`."""
        c, d = np.asarray(c, float), nrm(d)
        h = nrm(np.asarray(hang, float) - d * (np.asarray(hang, float) @ d))
        self.rod(c - d * 0.052, c + d * 0.052, 0.016, "iron", 0.004)
        for s in (-1, 1):
            self.rod(c + d * s * 0.05, c + d * s * 0.062 + h * 0.085, 0.015, "iron")
        self.ball(c + h * 0.135, 0.088)

    def bench(self, y0, y1, z=0.44, w=0.29, back=None, x=0.0):
        """Banco de y0 a y1 (topo em z). `back`=(ângulo, comprimento) cria encosto a partir de y1."""
        self.box((x, (y0 + y1) / 2, z - 0.035), (w, y1 - y0, 0.07), bevel=0.025)
        ym = y1
        if back:
            a = math.radians(back[0])
            u, n = V3(0, math.cos(a), math.sin(a)), V3(0, -math.sin(a), math.cos(a))
            self.box(V3(x, y1 + 0.02, z) + u * back[1] / 2 - n * 0.035, (w, back[1], 0.07), rx(back[0]), bevel=0.025)
            self.beam(V3(x, y1 + 0.02, z) + u * back[1] * 0.55 - n * 0.07, (x, y1 + 0.16, 0.05), 0.045)
            ym = y1 + 0.16
        for y in (y0 + 0.08, ym - (0 if back else 0.1)):
            if not (back and y == ym):
                self.beam((x, y, 0.04), (x, y, z - 0.07), 0.045)
            self.box((x, y, 0.02), (0.40, 0.06, 0.04), mat="frame", bevel=0.008)
        self.beam((x, y0 + 0.08, z - 0.1), (x, ym - 0.1, z - 0.1 if not back else 0.12), 0.04)

    def tower(self, x, y, h=2.0, face=1, fit=False):
        """Coluna de polia com pilha de pesos; `face` é o sentido em Y para onde fica o usuário."""
        yb = y - face * 0.12
        for sx in (-0.13, 0.13):
            self.beam((x + sx, yb, 0), (x + sx, yb, h), 0.045, fit=fit)
        self.box((x, yb, h - 0.03), (0.34, 0.09, 0.07), mat="frame", fit=fit)
        self.box((x, yb, 0.03), (0.42, 0.34, 0.06), mat="frame", fit=fit)
        for i in range(9):
            self.box((x, yb, 0.10 + i * 0.05), (0.2, 0.12, 0.044), mat="iron", bevel=0.005, fit=fit)

    def pulley(self, c, fit=True):
        self.disc(c, (1, 0, 0), 0.045, 0.025, "iron", 0.004, fit)


def setup_render(res, samples):
    pf = bpy.context.preferences.addons["cycles"].preferences
    S.render.engine = "CYCLES"
    pf.compute_device_type = "CUDA"
    pf.get_devices()
    gpu = False
    for d in pf.devices:
        d.use = d.type == "CUDA"
        gpu |= d.use
    c = S.cycles
    c.device = "GPU" if gpu else "CPU"
    c.samples, c.max_bounces = samples, 4
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.denoising_use_gpu = gpu
    r = S.render
    r.film_transparent, r.use_persistent_data = True, True
    r.resolution_x, r.resolution_y = res, res * 2 // 3
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    S.view_settings.view_transform, S.view_settings.look = "AgX", "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.9, 0.95, 1, 1), 0.42
    bpy.ops.mesh.primitive_plane_add(size=14)
    bpy.context.object.is_shadow_catcher = True


def sketch():
    """Prévia rápida: motor de visualização, só para conferir postura e aparelhos."""
    S.render.engine = "BLENDER_WORKBENCH"
    sh = S.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "STUDIO", "MATERIAL", True, True
    S.display.render_aa = "8"
    for m, c in ((skin_mat, "#C9CED4"), (short_mat, "#3A4048"), (MAT["steel"], "#AEB5BD"), (MAT["iron"], "#4B535D"), (MAT["pad"], "#434B55"), (MAT["frame"], "#8E969F"),
                 (MAT["cable"], "#5A626C"), (MAT["band"], "#C08A5A"), (MAT["rope"], "#C9B48F"), (MAT["step"], "#6B747E")):
        m.diffuse_color = [(int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)] + [1]
    bpy.data.objects["Plane"].hide_render = True
    for m in MESHES:
        for md in m.obj.modifiers:
            if md.type == "SUBSURF":
                md.render_levels = md.levels = 0


RIG = []


def camera(az, el, pts, zoom=1.0):
    """Enquadra sozinha todos os pontos do movimento em 3:2, com folga."""
    for o in RIG:
        bpy.data.objects.remove(o)
    RIG.clear()
    a, e = math.radians(az), math.radians(el)
    d = V3(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
    right = V3(math.cos(a), math.sin(a), 0)
    up = np.cross(d, right)
    pts = np.asarray(pts)
    u, v, w = pts @ right, pts @ up, pts @ d
    dist = 7.0
    center = right * (u.min() + u.max()) / 2 + up * (v.min() + v.max()) / 2 + d * (w.min() + w.max()) / 2
    for _ in range(6):
        q = pts - center
        k = dist / (dist - q @ d)
        px, py = q @ right * k, q @ up * k
        center = center + right * (px.min() + px.max()) / 2 + up * (py.min() + py.max()) / 2
    width = max(px.max() - px.min(), (py.max() - py.min()) * 1.5) * 1.10 / zoom
    cam = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", cam)
    S.collection.objects.link(o)
    S.camera = o
    RIG.append(o)
    o.location = Vector(center + d * dist)
    o.rotation_euler = Vector(-d).to_track_quat("-Z", "Y").to_euler()
    cam.sensor_width, cam.lens = 36, 36 * dist / width
    flat = nrm([d[0], d[1], 0])
    for p, energy, size in (
        (flat * 2.6 - right * 2 + V3(0, 0, 2.6), 190, 1.6),
        (flat * 2.5 + right * 2.6 + V3(0, 0, 1.0), 60, 2.5),
        (-flat * 2.4 + right * 1.2 + V3(0, 0, 2.4), 190, 1.2),
    ):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size = energy, size
        lo = bpy.data.objects.new("l", l)
        S.collection.objects.link(lo)
        RIG.append(lo)
        lo.location = Vector(center + p)
        lo.rotation_euler = Vector(-p).to_track_quat("-Z", "Y").to_euler()


def run(slug, move, info, out, preview):
    pose, az, el = move["pose"], move["az"], move["el"]
    cyc = move.get("cycle")
    n = cyc or move.get("frames", 10)
    ts = [i / n for i in range(n)] if cyc else [(lambda t: t * t * (3 - 2 * t) * 0.6 + t * 0.4)(i / (n - 1)) for i in range(n)]
    if preview:
        ts = [i / 8 for i in range(8)] if cyc else ([i / 7 for i in range(8)] if "frames" in move else [0, 0.5, 1])
    for m in MESHES:
        m.paint("pri", move.get("pri") or info["primary_muscles"])
        m.paint("sec", info["secondary_muscles"])
    gear, pts, shapes, warn = Gear(), [], [], []
    for t in ts:
        P = pose(t)
        x = skin(*solve(P), P.get("belly", 0.0))
        x2 = skin(*solve(P["partner"])) if "partner" in P else None
        shapes.append((P, x, x2))
        focus = move.get("focus")  # (ponto do corpo, raio): aproxima a câmera de uma parte do corpo
        if focus:
            q = P["at"][focus[0]] + np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) * focus[1] / 1.5
            q[:, 2] = np.maximum(q[:, 2], 0)
            pts.append(q)
        else:
            pts += [x[BODY_IDS][::7]] + ([x2[BODY_IDS][::7]] if x2 is not None else [])
        if preview != "numeros":  # só confere alcances, sem desenhar
            P["gear"](gear, P["at"])
        if gear.fit and not focus:
            pts.append(np.array(gear.fit))
        gear.clear()
        low = x[BODY_IDS][:, 2].min()
        if low < -0.015:
            warn.append(f"abaixo do chão {low:.3f} em t={t:.2f}")
        for s in "LR":
            m = P["hand"][s]
            if "pos" in m and np.linalg.norm(P["at"]["grip" + s] - m["pos"]) > 0.012:
                warn.append(f"mão {s} não alcança ({np.linalg.norm(P['at']['grip' + s] - m['pos']):.3f}) em t={t:.2f}")
            l = P["foot"][s]
            if "partner" in P:
                Q = P["partner"]
                gap = np.linalg.norm(Q["at"]["grip" + s] - Q["hand"][s]["pos"]) if "pos" in Q["hand"][s] else 0
                if gap > 0.02:
                    warn.append(f"parceiro: mão {s} não alcança ({gap:.3f}) em t={t:.2f}")
            if "pos" in l and np.linalg.norm(P["at"]["ankle" + s] - l["pos"]) > 0.012:
                warn.append(f"pé {s} não alcança ({np.linalg.norm(P['at']['ankle' + s] - l['pos']):.3f}) em t={t:.2f}")
    if preview == "numeros":
        return print("OK", slug, "|", "; ".join(warn) or "sem avisos", flush=True)
    camera(az, el, np.concatenate(pts), move.get("zoom", 1.0))
    d = Path(out) / slug
    d.mkdir(parents=True, exist_ok=True)
    for old in (*d.glob("*.png"), d / "loop.txt"):
        old.unlink(missing_ok=True)
    for i, (P, x, x2) in enumerate(shapes):
        for m in MESHES:
            m.move(x)
        for m in PARTNER if x2 is None else partner_meshes():
            m.obj.hide_render = x2 is None
            if x2 is not None:
                m.move(x2)
        P["gear"](gear, P["at"])
        S.render.filepath = str(d / f"{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        gear.clear()
    (d / "loop.txt").write_text("cycle" if cyc else "pingpong")
    print("OK", slug, "|", "; ".join(warn) or "sem avisos", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", nargs="?", const="fiel", choices=("fiel", "rapida", "numeros"))
    ap.add_argument("slugs", nargs="+")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for f in sorted(HERE.glob("moves*.py")):  # moves.py traz os blocos usados pelos demais
        exec(compile(f.read_text(), f.name, "exec"))
    catalog = {e["slug"]: e for e in json.load(open(CATALOG))}
    setup_render(330 if a.preview else 540, 12 if a.preview else 32)
    if a.preview == "rapida":
        sketch()
    for slug in a.slugs:
        try:
            run(slug, MOVES[slug], catalog[slug], a.out, a.preview)
        except Exception as e:  # um movimento com erro não derruba o lote
            import traceback
            print("ERRO", slug, repr(e), traceback.format_exc()[-400:], flush=True)
