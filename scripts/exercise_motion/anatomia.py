"""Desenha na pele do boneco onde fica cada músculo, a partir de músculos medidos em uma pessoa.

Músculos: BodyParts3D, © The Database Center for Life Science, CC BY 4.0.
Corpo: MakeHuman, CC0. Roda dentro do Blender (usa a busca espacial dele):

    blender -b --factory-startup -P anatomia.py -- --size 2048 --out DIR

Cada músculo é levado do corpo medido para o nosso, seção por seção, e a pele procura para dentro
qual músculo aparece primeiro. Sai `mapa.npz`: `label` (qual músculo), `relief` (altura, em metros)
e `fiber` (sentido das fibras), na mesma planta (UV) da pele.
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E  # noqa: E402

BP = E.CACHE / "bp3d/obj"
# nome no app, partes (o arquivo do lado direito; o esquerdo leva "M")
PARTS = [
    ("quads", "rectus_femoris", ["FJ1433"]), ("quads", "vastus_lateralis", ["FJ1442"]),
    ("quads", "vastus_medialis", ["FJ1443"]), ("quads", "vastus_intermedius", ["FJ1441"]),
    ("sartorius", "sartorius", ["FJ1434"]),
    ("hamstrings", "biceps_femoris", ["FJ1395", "FJ1444"]), ("hamstrings", "semitendinosus", ["FJ1436"]),
    ("hamstrings", "semimembranosus", ["FJ1435"]),
    ("glutes", "gluteus_maximus", ["FJ1418"]),
    ("abductors", "gluteus_medius", ["FJ1419"]), ("abductors", "tensor_fasciae_latae", ["FJ1438"]),
    ("adductors", "adductor_longus", ["FJ1402"]), ("adductors", "adductor_magnus", ["FJ1403", "FJ1401", "FJ1404"]),
    ("adductors", "gracilis", ["FJ1421"]),
    ("calves", "gastrocnemius_lateral", ["FJ1394"]), ("calves", "gastrocnemius_medial", ["FJ1397"]),
    ("calves", "soleus", ["FJ1437"]), ("tendon", "calcaneal_tendon", ["FJ1405"]),
    ("shin", "tibialis_anterior", ["FJ1439"]), ("shin", "extensor_digitorum_longus", ["FJ1406", "FJ1408"]),
    ("shin", "fibularis", ["FJ1410", "FJ1409", "FJ1411"]), ("shin", "flexor_digitorum_longus", ["FJ1414", "FJ1415"]),
    ("chest", "pectoralis_clavicular", ["FJ1447"]), ("chest", "pectoralis_sternal", ["FJ1464"]),
    ("chest", "pectoralis_abdominal", ["FJ1446"]),
    ("traps", "trapezius_upper", ["FJ1521"]), ("traps", "trapezius_middle", ["FJ1554"]), ("traps", "trapezius_lower", ["FJ1520"]),
    ("shoulders", "deltoid_front", ["FJ1468"]), ("shoulders", "deltoid_side", ["FJ1467"]), ("shoulders", "deltoid_rear", ["FJ1513"]),
    ("back", "infraspinatus", ["FJ1500", "FJ1508"]), ("back", "teres_major", ["FJ1507"]),
    ("triceps", "triceps_long", ["FJ1479"]), ("triceps", "triceps_lateral", ["FJ1477"]), ("triceps", "triceps_medial", ["FJ1480"]),
    ("biceps", "biceps_long", ["FJ1478"]), ("biceps", "biceps_short", ["FJ1512"]), ("biceps", "brachialis", ["FJ1486"]),
    ("forearms", "brachioradialis", ["FJ1487"]), ("forearms", "extensor_carpi_radialis", ["FJ1490", "FJ1489"]),
    ("forearms", "extensor_digitorum", ["FJ1492", "FJ1491"]), ("forearms", "extensor_carpi_ulnaris", ["FJ1472"]),
    ("forearms", "flexor_carpi_radialis", ["FJ1496"]), ("forearms", "flexor_carpi_ulnaris", ["FJ1473", "FJ1518"]),
    ("forearms", "flexor_digitorum", ["FJ1475", "FJ1499", "FJ1497"]), ("forearms", "pronator_teres", ["FJ1474", "FJ1516"]),
    ("forearms", "thumb_extensors", ["FJ1494", "FJ1495"]),
    ("core", "external_oblique", ["FJ1452"]), ("serratus", "serratus_anterior", ["FJ1459"]),
    ("neck", "sternocleidomastoid", ["FJ1595"]), ("neck", "splenius", ["FJ1545", "FJ1532"]),
]
DRAWN = [("back", "latissimus_dorsi"), ("back", "erector_spinae"), ("core", "rectus_abdominis")]  # ausentes na medição
NAMES = [n for _, n, _ in PARTS] + [n for _, n in DRAWN]
GROUPS = [g for g, _, _ in PARTS] + [g for g, _ in DRAWN]
ARM = {"shoulders", "triceps", "biceps", "forearms"}
LEG = {"quads", "sartorius", "hamstrings", "adductors", "calves", "tendon", "shin"}
CROSS = {"chest", "back", "serratus"}  # nascem no tronco e terminam no braço

nrm = E.nrm
sm = E.smooth


def obj(name):
    v, f = [], []
    for l in open(BP / f"{name}.obj"):
        if l.startswith("v "):
            v.append([float(a) for a in l.split()[1:4]])
        elif l.startswith("f "):
            f.append([int(a.split("/")[0]) - 1 for a in l.split()[1:4]])
    v = np.array(v) / 1000
    v[:, 2] += 0.0781
    return v, np.array(f, int)


# juntas do corpo medido (lado esquerdo, em metros, chão em zero)
B = {k: np.array(v) / 1000 + [0, 0, 0.0781] for k, v in dict(
    sho=(150, -79, 1311), elb=(209, -70, 1043), wri=(252, -114, 812), hip=(72, -77, 810), kne=(74.5, -75, 385), ank=(67, -75, 3)).items()}
M = dict(sho=E.SHO, elb=E.hd("lowerarm01.L"), wri=E.hd("wrist.L"), hip=E.HIP, kne=E.KNEE, ank=E.ANK)


class Section:
    """Leva um trecho do corpo medido para o nosso, casando comprimento e contorno a cada altura."""
    N = 24

    def __init__(self, a, b, ref, skin_b, skin_m, t0, t1):
        self.fb, self.fm, self.t0, self.t1 = self.frame(B[a], B[b], ref), self.frame(M[a], M[b], ref), t0, t1
        self.kb, self.km = self.table(self.fb, skin_b), self.table(self.fm, skin_m)

    @staticmethod
    def frame(a, b, ref):
        z = nrm(b - a)
        u = nrm(np.cross(np.asarray(ref, float), z))
        return a, np.stack([u, np.cross(z, u), z], 1), np.linalg.norm(b - a)

    @staticmethod
    def local(f, x):
        q = (x - f[0]) @ f[1]
        return q[:, 0], q[:, 1], q[:, 2] / f[2]

    def table(self, f, pts):
        u, v, t = self.local(f, pts)
        ts = np.linspace(self.t0, self.t1, self.N)
        h = (self.t1 - self.t0) / self.N
        out = []
        for c in ts:
            k, r = np.abs(t - c) < h, h
            while k.sum() < 14 and r < 1:  # a malha do nosso corpo tem poucos anéis em alguns trechos
                r *= 1.3
                k = np.abs(t - c) < r
            out.append([*np.percentile(u[k], (1, 99)), *np.percentile(v[k], (1, 99))])
        out = np.array(out)
        for _ in range(2):
            out = (np.vstack([out[:1], out[:-1]]) + 2 * out + np.vstack([out[1:], out[-1:]])) / 4
        return out

    def __call__(self, x):
        u, v, t = self.local(self.fb, x)
        s = np.clip((t - self.t0) / (self.t1 - self.t0), 0, 1) * (self.N - 1)
        g = lambda k, j: np.interp(s, np.arange(self.N), k[:, j])
        r = []
        for q, j in ((u, 0), (v, 2)):
            a0, a1, b0, b1 = g(self.kb, j), g(self.kb, j + 1), g(self.km, j), g(self.km, j + 1)
            r.append((q - a0) / (a1 - a0) * (b1 - b0) + b0)
        return self.fm[0] + np.stack([r[0], r[1], t * self.fm[2]], 1) @ self.fm[1].T


class Trunk(Section):
    """Tronco: a altura segue quadril e ombro; largura e profundidade seguem o contorno do corpo."""

    def __init__(self, skin_b, skin_m):
        one = lambda j: (np.array([0, 0, j["hip"][2]]), np.eye(3), j["sho"][2] - j["hip"][2])
        self.fb, self.fm, self.t0, self.t1 = one(B), one(M), -0.12, 1.24
        self.kb, self.km = self.table(self.fb, skin_b), self.table(self.fm, skin_m)


def left(x):
    return x[x[:, 0] > 0.004]


def maps():
    sb, _ = obj("FJ2810")
    side_m, w = E.V[E.BODY_IDS], E.W[E.BODY_IDS]
    own = lambda *bs: sum(w[:, E.IX[b]] for b in bs) > 0.55
    sbl = left(sb)
    seg = lambda x, a, b: np.linalg.norm(np.cross(x - B[a], nrm(B[b] - B[a])), axis=1)
    arm_b = sbl[:, 0] > np.interp(sbl[:, 2], (B["wri"][2], B["elb"][2], B["sho"][2]), (0.19, 0.158, 0.15))
    ref = (0, 1, 0)
    arm = sbl[arm_b & (seg(sbl, "sho", "elb") < 0.09)]
    fore = sbl[(sbl[:, 0] > 0.18) & (seg(sbl, "elb", "wri") < 0.09)]
    leg = sbl[(seg(sbl, "hip", "kne") < 0.14) & (sbl[:, 0] < 0.2)]
    trunk_b = sb[np.abs(sb[:, 0]) < np.where(sb[:, 2] > B["sho"][2] - 0.13, 0.155, 0.166)]
    trunk_m = side_m[~(own("upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L") | own("upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R"))]
    trunk_m = trunk_m[np.abs(trunk_m[:, 0]) < 0.2]
    return dict(
        uarm=Section("sho", "elb", ref, arm, side_m[own("upperarm01.L", "upperarm02.L", "shoulder01.L", "lowerarm01.L")], 0.35, 1.0),
        fore=Section("elb", "wri", ref, fore, side_m[own("upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L")], 0.0, 1.0),
        thigh=Section("hip", "kne", ref, leg, side_m[own("upperleg01.L", "upperleg02.L", "lowerleg01.L")], 0.22, 1.0),
        shin=Section("kne", "ank", ref, leg, side_m[own("upperleg02.L", "lowerleg01.L", "lowerleg02.L", "foot.L")], 0.0, 0.97),
        trunk=Trunk(trunk_b, trunk_m))


def carry(F, group, x):
    """Leva pontos do lado esquerdo do corpo medido para o nosso corpo em repouso."""
    trunk = F["trunk"](x)
    if group in ARM or group in CROSS:
        axis = nrm(B["elb"] - B["sho"])
        t = (x - B["elb"]) @ nrm(B["wri"] - B["elb"])
        k = sm(t, -0.045, 0.045)[:, None]
        arm = F["uarm"](x) * (1 - k) + F["fore"](x) * k
        if group in ("triceps", "biceps", "forearms"):
            return arm
        out = (x - B["sho"]) @ axis
        k = (sm(x[:, 0], 0.118, 0.172) * sm(out, -0.09, 0.05))[:, None]
        return trunk * (1 - k) + arm * k
    if group in LEG or group in ("glutes", "abductors"):
        k = sm(-(x[:, 2] - B["kne"][2]), -0.045, 0.045)[:, None]
        leg = F["thigh"](x) * (1 - k) + F["shin"](x) * k
        k = sm(-(x[:, 2] - B["hip"][2]), -0.07, 0.08)[:, None]
        return trunk * (1 - k) + leg * k
    return trunk


def raster(size, verts, faces, uvs, attrs):
    """Espalha atributos dos vértices pela planta da pele."""
    out = np.zeros((size, size, attrs.shape[1]), np.float32)
    bary = [np.full((size, size), -1, np.int32), np.zeros((size, size, 3), np.float32)]
    tris, tuv = [], []
    for f, t in zip(faces, uvs):
        for a, b, c in ((0, 1, 2), (0, 2, 3))[: len(f) - 2]:
            tris.append((f[a], f[b], f[c]))
            tuv.append((t[a], t[b], t[c]))
    tris, tuv = np.array(tris), np.array(tuv)
    for i, q in enumerate(tuv * size):
        lo, hi = np.floor(q.min(0) - 1).astype(int), np.ceil(q.max(0) + 1).astype(int)
        lo, hi = np.maximum(lo, 0), np.minimum(hi, size - 1)
        X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
        if abs(d) < 1e-9:
            continue
        px, py = X + 0.5, Y + 0.5
        a = ((q[1, 1] - q[2, 1]) * (px - q[2, 0]) + (q[2, 0] - q[1, 0]) * (py - q[2, 1])) / d
        b = ((q[2, 1] - q[0, 1]) * (px - q[2, 0]) + (q[0, 0] - q[2, 0]) * (py - q[2, 1])) / d
        c = 1 - a - b
        m = (a > -1e-4) & (b > -1e-4) & (c > -1e-4)
        bary[0][Y[m], X[m]] = i
        bary[1][Y[m], X[m]] = np.stack([a[m], b[m], c[m]], 1)
    ok = bary[0] >= 0
    t, k = tris[bary[0][ok]], bary[1][ok]
    out[ok] = np.einsum("nk,nka->na", k, attrs[t])
    # superfície arredondada entre os vértices, para o relevo não sair facetado
    p, n = verts[t], attrs[t][:, :, 3:6]
    flat = np.einsum("nk,nka->na", k, p)
    proj = flat[:, None] - np.einsum("nka,nka->nk", flat[:, None] - p, n)[..., None] * n
    out[ok, :3] = flat * 0.25 + np.einsum("nk,nka->na", k, proj) * 0.75
    return ok, out


def blur(x, s):
    """Desfoque gaussiano por três médias móveis."""
    r = max(1, int(round(s)))
    for axis in (0, 1):
        for _ in range(3):
            p = np.concatenate([np.repeat(np.take(x, [0], axis), r + 1, axis), x, np.repeat(np.take(x, [-1], axis), r, axis)], axis)
            c = np.cumsum(p, axis, dtype=np.float64)
            n = x.shape[axis]
            x = ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis) - np.take(c, np.arange(n), axis)) / (2 * r + 1)).astype(np.float32)
    return x


def mblur(x, ok, s):
    """Desfoque que não mistura o lado de fora das ilhas da planta."""
    return blur(x * ok, s) / np.maximum(blur(ok.astype(np.float32), s), 1e-4)


def noise(a, b, seed):
    """Ruído suave em duas direções."""
    h = lambda i, j: (np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453) % 1
    i, j = np.floor(a), np.floor(b)
    u, v = a - i, b - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


def below(*tops):
    """Peso de um osso e de todos os que saem dele (cabeça inteira, mão com dedos, pé com dedos)."""
    out = np.zeros(len(E.V))
    for b in E.BONES:
        x = b
        while x and x not in tops:
            x = E.PARENT[x]
        if x:
            out += E.W[:, E.IX[b]]
    return out


def specks(who, ok, step=4, small=70):
    """Pedaços pequenos e soltos de um grupo, no meio da pele. Pedaço cortado pela borda da planta não conta."""
    g = np.array([*GROUPS, ""], object)[who[::step, ::step]]
    inside = ok[::step, ::step].tolist()
    g, h, seen, found = g.tolist(), len(g), set(), []
    for r in range(h):
        for c in range(h):
            if not g[r][c] or (r, c) in seen:
                continue
            seen.add((r, c))
            part, todo, border = [], [(r, c)], False
            while todo:
                y, x = todo.pop()
                part.append((y, x))
                for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if not (0 <= v < h and 0 <= u < h and inside[v][u]):
                        border = True
                    elif g[v][u] == g[r][c] and (v, u) not in seen:
                        seen.add((v, u))
                        todo.append((v, u))
            if len(part) < small and not border:
                ys, xs = [p[0] for p in part], [p[1] for p in part]
                found.append((g[r][c], (max(0, min(ys) - 1) * step, (max(ys) + 2) * step, max(0, min(xs) - 1) * step, (max(xs) + 2) * step)))
    return found


def main(size, out):
    uv, fuv, g = [], [], ""
    for line in open(E.MH / "base.obj"):
        if line.startswith("vt "):
            uv.append([float(a) for a in line.split()[1:3]])
        elif line.startswith("g "):
            g = line.split()[1]
        elif line.startswith("f ") and g == "body":
            fuv.append([int(a.split("/")[1]) - 1 for a in line.split()[1:]])
    uv = np.array(uv)
    lat, lum = E.lat, E.lumbar
    attrs = np.column_stack([E.V, E.NB, lat, lum, below("head"), below("wrist.L", "wrist.R"), below("foot.L", "foot.R"), E.T_AT, E.AX, E.trunk])
    ok, tex = raster(size, E.V, E.BODY, [uv[t] for t in fuv], attrs)
    P, N = tex[ok][:, :3].astype(float), tex[ok][:, 3:6].astype(float)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    print("pontos da pele", len(P), flush=True)

    F = maps()
    verts, faces, ids, axes, n = [], [], [], [], 0
    for i, (group, name, files) in enumerate(PARTS):
        for f in files:
            path = f + "M" if (BP / f"{f}M.obj").is_file() else f
            v, t = obj(path)
            if v[:, 0].mean() < 0:
                v[:, 0] *= -1
            v = carry(F, group, v)
            c = v - v.mean(0)
            ax = np.linalg.svd(c[:: max(1, len(c) // 4000)], full_matrices=False)[2][0]
            for s in (1, -1):
                verts.append(v * [s, 1, 1])
                faces.append(t + n)
                ids += [i] * len(t)
                axes += [ax * [s, 1, 1]] * len(t)
                n += len(v)
    verts, faces, ids, axes = np.vstack(verts), np.vstack(faces), np.array(ids), np.array(axes)
    print("músculos", len(faces), "faces", flush=True)
    tree = BVHTree.FromPolygons(verts.tolist(), faces.tolist())
    OUT, REACH = 0.035, 0.085
    label, depth, axis = np.full(len(P), -1, int), np.full(len(P), 0.03), np.tile([0.0, 0, 1], (len(P), 1))
    limb = tex[ok][:, 8] + tex[ok][:, 9] + tex[ok][:, 10] > 0.6  # cabeça, mãos e pés ficam lisos
    for k in np.flatnonzero(~limb):
        hit, _, face, dist = tree.ray_cast(Vector(P[k] + N[k] * OUT), Vector(-N[k]), REACH)
        if hit is not None:
            label[k], depth[k], axis[k] = ids[face], dist - OUT, axes[face]
    ix = {n: i for i, n in enumerate(NAMES)}

    # os três que faltam na medição são desenhados
    names = np.array(NAMES + [""])[label]
    A, z, hip, sho = np.abs(P[:, 0]), P[:, 2], E.HIP[2], E.SHO[2]
    t = (z - hip) / (sho - hip)
    half = np.interp(t, (0.02, 0.2, 0.55, 0.72), (0.030, 0.052, 0.066, 0.058)) * (E.HIP[0] / 0.09)
    front = N[:, 1] < -0.25
    line = 0.0045
    top = 0.74
    abs_ = front & ~np.char.startswith(names, "pectoralis") & (A < half) & (A > line) & (t > 0.02) & (t < top)
    cut = np.zeros(len(P), bool)
    for c in (0.27, 0.40, 0.53):
        cut |= np.abs(t - c - 0.012 * (A / 0.06)) < 0.0065
    label[abs_ & ~cut], label[abs_ & cut] = ix["rectus_abdominis"], -1
    label[front & (A <= line) & (t > 0.02) & (t < 0.97)] = -1
    depth[abs_] = np.clip(depth[abs_], 0.002, 0.006)
    depth[front & (A < half) & (t > 0.02) & (t < top) & (cut | (A <= line))] = 0.014
    axis[abs_] = (0, 0, 1)
    free = ~np.isin(names, ("trapezius_upper", "trapezius_middle", "trapezius_lower", "deltoid_rear", "teres_major", "infraspinatus", "triceps_long", "gluteus_maximus", "gluteus_medius"))
    ny = N[:, 1]
    inner = np.interp(t, (0.05, 0.2, 0.35, 0.5), (0.105, 0.078, 0.045, 0.008))  # borda da faixa branca da lombar
    s = free & (tex[ok][:, 13] > 0.5) & (A > inner) & (t > 0.05) & (t < 0.84) & (ny > np.interp(t, (0.05, 0.35, 0.6), (0.45, 0.15, -0.25)))
    label[s], depth[s] = ix["latissimus_dorsi"], 0.004
    axis[s] = np.stack([np.sign(P[s, 0]) * 0.62, np.zeros(s.sum()), np.full(s.sum(), 0.78)], 1)
    s = free & (ny > 0.4) & (A > 0.007) & (A < np.minimum(inner - 0.010, 0.052)) & (t > 0.0) & (t < 0.44)
    label[s], depth[s], axis[s] = ix["erector_spinae"], 0.004, (0, 0, 1)

    # limpa ilhas pequenas e arredonda os contornos
    img = np.full((size, size), -1, int)
    img[ok] = label
    empty = np.zeros((size, size), bool)  # o que deve continuar sem músculo: cabeça, mãos, pés e as linhas do abdome
    empty[ok] = limb | (front & (A < half + 0.004) & (t > 0.0) & (t < 0.99))
    for _ in range(size // 128):  # frestas entre músculos vizinhos se fecham
        for axis_, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            near_ = np.roll(img, step, axis_)
            m = (img < 0) & (near_ >= 0) & ok & ~empty
            img[m] = near_[m]
    best, who = np.zeros((size, size), np.float32), np.full((size, size), -1, int)
    dome = np.zeros((size // 2, size // 2), np.float32)
    ok2 = ok[::2, ::2]
    near, far = blur(ok.astype(np.float32), size / 2048 * 6), blur(ok2.astype(np.float32), size / 2048 * 6)
    for i in range(-1, len(NAMES)):
        m = (img == i) & ok
        if not m.any():
            continue
        q = blur(m.astype(np.float32), size / 2048 * 6) / np.maximum(near, 1e-3)
        k = q > best
        best[k], who[k] = q[k], i
        if i >= 0:  # cada músculo é um volume próprio, mais alto no meio
            dome = np.maximum(dome, blur(m[::2, ::2].astype(np.float32), size / 2048 * 6) / np.maximum(far, 1e-3))
    who[~ok] = -1
    for g, (r0, r1, c0, c1) in specks(who, ok):  # pontinho solto de um músculo longe do resto dele
        cut_ = who[r0:r1, c0:c1]
        k = np.isin(cut_, [i for i, name in enumerate(GROUPS) if name == g])
        cut_[k], best[r0:r1, c0:c1][k] = -1, 1
        print(f"pontinho apagado: {g} em {c0},{r0} ({k.sum()} pontos)", flush=True)
    dome = np.clip((blur(np.repeat(np.repeat(dome, 2, 0), 2, 1), 1) - 0.45) / 0.55, 0, 1)
    edge = np.clip((1 - best) * 2, 0, 1) * ok

    dep = np.zeros((size, size), np.float32)
    dep[ok] = np.clip(depth, -0.012, 0.022)
    dep = mblur(dep, ok, size / 2048 * 1.6)
    base = mblur(dep, ok, size / 2048 * 34)
    relief = np.clip(base - dep, -0.007, 0.005) * 0.6 + (dome - 0.6) * 0.0042 - edge * 0.0018
    plain = np.zeros((size, size), np.float32)
    plain[ok] = 1 - sm(tex[ok][:, 8] + tex[ok][:, 9] + tex[ok][:, 10], 0.12, 0.6)  # some aos poucos na cabeça, mãos e pés
    relief *= mblur(plain, ok, size / 2048 * 8)
    ax = np.zeros((size, size, 3), np.float32)
    ax[ok] = axis
    flip = np.sign((ax * [0.3, 0.2, 1]).sum(-1, keepdims=True))
    ax *= np.where(flip == 0, 1, flip)
    nn, pp = np.zeros_like(ax), np.zeros_like(ax)
    center = np.zeros((len(P), 3))
    lab, left_side = who[ok], P[:, 0] > 0
    for i in np.unique(lab):  # fibras contadas a partir do meio de cada músculo, para correrem retas
        for s in (left_side, ~left_side):
            k = (lab == i) & s
            if k.any():
                center[k] = P[k].mean(0)
    nn[ok], pp[ok] = N, P - center
    along = ax - nn * (ax * nn).sum(-1, keepdims=True)
    along /= np.linalg.norm(along, axis=-1, keepdims=True) + 1e-6
    across = np.cross(nn, along)
    a, c = (pp * along).sum(-1), (pp * across).sum(-1)
    fiber = 0.6 * noise(c * 230, a * 7, 1) + 0.4 * noise(c * 520, a * 16, 2)
    fiber[who < 0] = 0.5
    np.savez_compressed(Path(out) / "mapa.npz", label=(who + 1).astype(np.uint8), relief=(relief * 1e5).astype(np.int16),
                        fiber=(fiber * 255).astype(np.uint8), edge=(edge * 255).astype(np.uint8), ok=ok, names=np.array(NAMES), groups=np.array(GROUPS))
    q = tex[ok]
    leg = sm(-q[:, 11], -0.300, -0.294) * sm(-P[:, 2], -(hip + 0.088), -(hip + 0.083)) * (q[:, 12] < 0.32) * (q[:, 9] < 0.3)
    short = np.zeros((size, size), np.float32)
    short[ok] = leg
    np.savez_compressed(Path(out) / "pele.npz", short=(short * 255).astype(np.uint8))
    for i, nme in enumerate(NAMES):
        print(f"{(who == i).sum():8d} {nme}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=2048)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    os.makedirs(a.out, exist_ok=True)
    main(a.size, a.out)
