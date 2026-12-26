"""Estúdio das demonstrações: boneco novo, músculos com contorno de verdade, luz e estilos.

As posturas continuam em `moves*.py` e a cinemática em `engine.py`; aqui fica só o que se vê.

    blender -b --factory-startup -P estudio.py -- --out DIR --style atleta [--width 1920] [--t 0,1] slug ...
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E  # noqa: E402
from engine import S, V3, nrm, rgba, smooth  # noqa: E402

SYS = E.CACHE / "packs/sys"
MAP = np.load(E.CACHE / "mapa.npz")
SKINMAP = np.load(E.CACHE / "pele.npz")
NAMES, GROUPS = [str(n) for n in MAP["names"]], [str(g) for g in MAP["groups"]]
SIZE = MAP["label"].shape[0]


# ---------------------------------------------------------------- peças vestidas sobre o corpo
def read_obj(path):
    v, vt, f, ft = [], [], [], []
    for l in open(path):
        if l.startswith("v "):
            v.append([float(a) for a in l.split()[1:4]])
        elif l.startswith("vt "):
            vt.append([float(a) for a in l.split()[1:3]])
        elif l.startswith("f "):
            q = [a.split("/") for a in l.split()[1:]]
            f.append([int(a[0]) - 1 for a in q])
            ft.append([int(a[1]) - 1 for a in q])
    return np.array(v), np.array(vt), f, ft


class Piece:
    """Malha com posição de repouso, pesos do esqueleto e planta própria."""

    def __init__(self, name, rest, w, faces, uv, fuv, mat, subd=2):
        used = np.unique(np.concatenate([np.array(f) for f in faces]))
        mp = np.full(len(rest), -1)
        mp[used] = np.arange(len(used))
        self.rest, self.w = rest[used], w[used]
        self.bones = np.flatnonzero(self.w.max(0) > 1e-4)
        self.w = self.w[:, self.bones]
        self.w /= np.maximum(self.w.sum(1, keepdims=True), 1e-9)
        me = self.me = bpy.data.meshes.new(name)
        me.from_pydata(self.rest.tolist(), [], [[int(mp[i]) for i in f] for f in faces])
        me.polygons.foreach_set("use_smooth", [True] * len(faces))
        me.materials.append(mat)
        if uv is not None:
            lay = me.uv_layers.new(name="uv")
            lay.data.foreach_set("uv", np.concatenate([uv[t] for t in fuv]).ravel())
        self.obj = bpy.data.objects.new(name, me)
        S.collection.objects.link(self.obj)
        if subd:
            m = self.obj.modifiers.new("s", "SUBSURF")
            m.levels = m.render_levels = subd
            m.uv_smooth = "NONE"

    def move(self, R, Q, belly=0.0):
        T = np.stack([R[E.BONES[b]] for b in self.bones])
        q = np.stack([Q[E.BONES[b]] - R[E.BONES[b]] @ E.hd(E.BONES[b]) for b in self.bones])
        x = np.einsum("vb,bij,vj->vi", self.w, T, self.rest, optimize=True) + self.w @ q
        self.me.vertices.foreach_set("co", x.ravel())
        self.me.update()
        return x


def fitted(folder, stem=None):
    """Lê uma peça do MakeHuman e a ajusta ao nosso corpo: posição, pesos e o que ela cobre."""
    folder = SYS / folder
    link = next(iter([*folder.glob("*.mhclo"), *folder.glob("*.proxy")]))
    scale, refs, hide, mode = {}, [], np.zeros(len(E.V), bool), ""
    for l in open(link):
        p = l.split()
        if not p or l.startswith("#"):
            continue
        if p[0] in ("x_scale", "y_scale", "z_scale"):
            scale[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
        elif p[0] in ("verts", "delete_verts", "weights"):
            mode = p[0]
        elif not p[0].lstrip("-").isdigit():
            continue
        elif mode == "verts":
            refs.append([float(a) for a in p] if len(p) >= 9 else [float(p[0])] * 3 + [1, 0, 0, 0, 0, 0])
        elif mode == "delete_verts":
            i = 0
            while i < len(p):
                if i + 2 < len(p) and p[i + 1] == "-":
                    hide[int(p[i]): int(p[i + 2]) + 1] = True
                    i += 3
                else:
                    hide[int(p[i])] = True
                    i += 1
    r = np.array(refs)
    idx, k, off = r[:, :3].astype(int), r[:, 3:6], r[:, 6:9]
    ax = {"x": 0, "y": 2, "z": 1}
    s = [abs(E.V[scale[a][0], ax[a]] - E.V[scale[a][1], ax[a]]) / scale[a][2] if a in scale else 0.1 for a in "xyz"]
    off = off * s
    rest = np.einsum("nk,nka->na", k, E.V[idx]) + np.stack([off[:, 0], -off[:, 2], off[:, 1]], 1)
    kk = np.clip(k, 0, None)
    kk /= np.maximum(kk.sum(1, keepdims=True), 1e-9)
    w = np.einsum("nk,nkb->nb", kk, E.W[idx])
    _, uv, f, ft = read_obj(next(folder.glob("*.obj")))
    return dict(rest=rest, w=w, faces=f, uv=uv, fuv=ft, hide=hide, idx=idx)


# ---------------------------------------------------------------- mapas
def image(name, arr, color=False):
    """Matriz (altura, largura, canais) -> imagem do Blender, sem passar por arquivo."""
    h, w = arr.shape[:2]
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True, is_data=not color)
    px = np.ones((h, w, 4), np.float32)
    px[..., : arr.shape[2]] = arr
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(px.ravel())
    im.update()
    return im


def box(x, r):
    for axis in (0, 1):
        for _ in range(2):
            p = np.concatenate([np.repeat(np.take(x, [0], axis), r + 1, axis), x, np.repeat(np.take(x, [-1], axis), r, axis)], axis)
            c = np.cumsum(p, axis, dtype=np.float64)
            n = x.shape[axis]
            x = ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis) - np.take(c, np.arange(n), axis)) / (2 * r + 1)).astype(np.float32)
    return x


def spread(x, ok, n=6):
    """Estende o desenho para fora das ilhas da planta, para não aparecer emenda."""
    x, ok = x.copy(), ok.copy()
    for _ in range(n):
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
            y, k = np.roll(x, s, ax), np.roll(ok, s, ax)
            m = k & ~ok
            x[m] = y[m]
            ok = ok | m
    return x


OK = MAP["ok"]
LABEL = MAP["label"].astype(int) - 1
RELIEF = MAP["relief"].astype(np.float32) / 1e5
FIBER = MAP["fiber"].astype(np.float32) / 255
EDGE = MAP["edge"].astype(np.float32) / 255  # contorno entre os músculos
SHORT = SKINMAP["short"].astype(np.float32) / 255  # onde a pele é bermuda
CLOTH = {"glutes", "abductors", "adductors", "quads", "hamstrings"}


def mask(groups):
    ids = [i for i, g in enumerate(GROUPS) if g in groups]
    skin = [i for i in ids if GROUPS[i] not in CLOTH]  # tronco acaba na cintura: não pinta por cima da bermuda
    lab = np.where(np.isin(LABEL, skin) & (SHORT > 0.5), -1, LABEL)
    return box(np.isin(lab, ids).astype(np.float32), 1)


def static_map(strength, short_flat=0.35):
    """R: músculo sob a pele. G: relevo de 0 a 1 (0,5 = nada). B: bermuda."""
    rel = RELIEF * strength * (1 - SHORT * (1 - short_flat)) + SHORT * 0.0022
    m = np.stack([box((LABEL >= 0).astype(np.float32), 1), np.clip(rel / 0.03 + 0.5, 0, 1), SHORT, EDGE * (1 - SHORT)], -1)
    return spread(m, OK)


# ---------------------------------------------------------------- materiais
class Nodes:
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.b = self.t.nodes["Principled BSDF"]

    def new(self, kind, **kw):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def put(self, sock, v):
        if hasattr(v, "node"):
            self.link(v, sock)
        else:
            sock.default_value = v

    def tex(self, im, color=False):
        n = self.new("TexImage", image=im, interpolation="Cubic" if not color else "Linear")
        return n

    def split(self, sock):
        n = self.new("SeparateColor")
        self.link(sock, n.inputs[0])
        return n.outputs

    def mix(self, k, a, b, blend="MIX"):
        n = self.new("Mix", data_type="RGBA", blend_type=blend)
        self.put(n.inputs[0], k)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def math(self, op, a, b=0.0, c=0.0):
        n = self.new("Math", operation=op)
        for s, v in zip(n.inputs, (a, b, c)):
            self.put(s, v)
        return n.outputs[0]

    def range(self, v, a, b, c=0.0, d=1.0):
        n = self.new("MapRange", interpolation_type="SMOOTHSTEP")
        for s, x in zip(n.inputs, (v, a, b, c, d)):
            self.put(s, x)
        return n.outputs[0]


def plain(name, color, rough=0.5, metal=0.0, coat=0.0, bump=0.0):
    n = Nodes(name)
    n.b.inputs["Base Color"].default_value = rgba(color)
    n.b.inputs["Roughness"].default_value = rough
    n.b.inputs["Metallic"].default_value = metal
    n.b.inputs["Coat Weight"].default_value = coat
    if bump:
        t = n.new("TexNoise")
        t.inputs["Scale"].default_value = 420
        b = n.new("Bump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.001
        n.link(t.outputs[0], b.inputs["Height"])
        n.link(b.outputs[0], n.b.inputs["Normal"])
    return n.mat


def textured(name, path, tint=None, rough=0.6, alpha=False, gain=1.0):
    n = Nodes(name)
    t = n.tex(bpy.data.images.load(str(path)), True)
    c = t.outputs[0]
    if tint:
        bw = n.new("RGBToBW")
        n.link(c, bw.inputs[0])
        k = n.math("MULTIPLY", bw.outputs[0], gain)
        g = n.new("CombineColor")
        for i in range(3):
            n.link(k, g.inputs[i])
        c = n.mix(1.0, g.outputs[0], rgba(tint), "MULTIPLY")
    n.put(n.b.inputs["Base Color"], c)
    n.b.inputs["Roughness"].default_value = rough
    if alpha:
        n.link(t.outputs[1], n.b.inputs["Alpha"])
    return n.mat


STYLES = {
    # pele de verdade, tênis e cabelo; o músculo acende sobre a pele
    "atleta": dict(skin="photo", relief=0.62, line=0.10, pri="#19D45B", sec="#A6E3B4", glow=0.35, fiber=0.55, short="#15191D", hair="#2A1D16",
                   shoes="#F2F5F3", world=("#EAF2FF", 0.55), key=1.0, rim=1.0),
    # o mesmo atleta, com o músculo trabalhado à mostra, em fibras
    "fibra": dict(skin="photo", relief=0.75, line=0.10, pri="#D3281F", sec="#E08A76", glow=0.05, fiber=1.3, short="#15191D", hair="#2A1D16",
                  shoes="#F2F5F3", world=("#EAF2FF", 0.55), key=1.0, rim=1.0),
    # corpo de anatomia: músculos separados, neutros, e o trabalhado em cor forte
    "anatomico": dict(skin="muscle", line=0.55, body="#D9D3CB", tendon="#F4F0E8", relief=1.35, pri="#E4322B", sec="#F2A08F", glow=0.12, fiber=1.0,
                      short="#2B3036", hair=None, shoes=None, world=("#F2F4F7", 0.55), key=1.0, rim=0.9),
    # boneco liso de brinquedo premium
    "vinil": dict(skin="clay", body="#E9EDEB", relief=0.55, line=0.05, pri="#12C957", sec="#B9EDC9", glow=0.10, fiber=0.0, short="#1B2420", hair="#1B2420",
                  shoes="#FFFFFF", world=("#F3FBF6", 0.7), key=0.9, rim=0.8),
    # corpo escuro com o músculo aceso
    "neon": dict(skin="clay", body="#4A545D", relief=1.1, line=0.30, pri="#35F24E", sec="#157A3F", glow=0.85, fiber=0.8, short="#20262B", hair="#20262B",
                 shoes="#59636C", world=("#7FA8C9", 0.16), key=0.55, rim=2.6, dark=True),
    # corpo transparente, músculo por dentro
    "raiox": dict(skin="glass", line=0.2, body="#BFE9FF", relief=1.0, pri="#A8F000", sec="#1FA58D", glow=0.9, fiber=1.0, short=None, hair=None,
                  shoes=None, world=("#6FB6E8", 0.25), key=0.5, rim=1.6, dark=True),
    # conferência: cada músculo de uma cor
    "mapa": dict(skin="map", line=0.3, relief=1.2, pri="#000000", sec="#000000", glow=0, fiber=0.0, short="#404040", hair=None, shoes=None,
                 world=("#FFFFFF", 0.6), key=1.0, rim=0.5),
}


def body_material(st):
    n = Nodes("corpo")
    b = n.b
    still = n.tex(bpy.data.images["fixo"])
    fixed = n.split(still.outputs[0])
    live = n.split(n.tex(bpy.data.images["vivo"]).outputs[0])
    muscle, relief, short = fixed[0], fixed[1], fixed[2]
    pri, sec, fiber = live[0], live[1], live[2]
    groove = n.range(still.outputs[1], 0.25, 1.0)  # sulco entre os músculos
    if st["skin"] == "photo":
        skin = n.tex(bpy.data.images.load(str(next((SYS / "skins/young_caucasian_male2").glob("*.png")))), True).outputs[0]
        skin = n.mix(0.42, skin, rgba("#DDAF90"))  # tom mais parelho entre tronco e pernas
        base = n.mix(n.math("MULTIPLY", groove, st["line"]), skin, rgba("#8A4E38"))
        b.inputs["Subsurface Weight"].default_value = 0.18
        b.inputs["Subsurface Radius"].default_value = (0.012, 0.005, 0.003)
        rough = 0.46
    elif st["skin"] == "muscle":
        streak = n.mix(n.math("MULTIPLY", n.range(fiber, 0.3, 0.8), 0.55), rgba(st["body"]), rgba("#A89E95"))
        base = n.mix(muscle, rgba(st["tendon"]), streak)
        base = n.mix(n.math("MULTIPLY", groove, st["line"]), base, rgba("#6E625A"))
        rough = 0.5
    elif st["skin"] == "map":
        base = n.tex(bpy.data.images["cores"]).outputs[0]
        rough = 0.6
    else:
        base = n.mix(n.math("MULTIPLY", groove, st["line"]), rgba(st["body"]), (0.02, 0.03, 0.03, 1))
        rough = 0.42 if st["skin"] == "clay" else 0.2
    if st["short"]:
        base = n.mix(n.range(short, 0.45, 0.55), base, rgba(st["short"]))
    col = base
    dark = n.math("MULTIPLY", n.range(fiber, 0.62, 0.28), st["fiber"] * 0.6)
    deep = n.math("MAXIMUM", dark, n.math("MULTIPLY", groove, 0.55))
    for k, c in ((sec, st["sec"]), (pri, st["pri"])):
        shade = tuple(v * 0.30 for v in rgba(c)[:3]) + (1,)
        paint = n.mix(deep, rgba(c), shade)
        col = n.mix(n.range(k, 0.42, 0.58), col, paint)
    n.put(b.inputs["Base Color"], col)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.4
    if st["skin"] in ("clay",):
        b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 0.25, 0.25
    if st["glow"]:
        n.put(b.inputs["Emission Color"], col)
        lit = n.math("MULTIPLY", n.range(pri, 0.42, 0.58), n.math("SUBTRACT", 1.0, deep))
        lit2 = n.math("MULTIPLY", n.range(sec, 0.42, 0.58), 0.25)
        n.put(b.inputs["Emission Strength"], n.math("MULTIPLY", n.math("MAXIMUM", lit, lit2), st["glow"]))
    # fibras e trama do tecido em relevo fino
    bump = n.new("Bump")
    bump.inputs["Distance"].default_value = 0.0012
    bump.inputs["Strength"].default_value = 0.75 * (st["fiber"] if st["skin"] in ("muscle", "glass") else 0.0) + 0.001
    n.link(n.math("MULTIPLY", fiber, muscle), bump.inputs["Height"])
    bump2 = n.new("Bump")
    bump2.inputs["Distance"].default_value = 0.0012
    bump2.inputs["Strength"].default_value = 0.6 * st["fiber"]
    n.link(n.math("MULTIPLY", fiber, pri), bump2.inputs["Height"])
    n.link(bump.outputs[0], bump2.inputs["Normal"])
    n.link(bump2.outputs[0], b.inputs["Normal"])
    if st["skin"] == "glass":
        lw = n.new("LayerWeight")
        lw.inputs[0].default_value = 0.35
        edge = n.math("POWER", lw.outputs[1], 1.6)
        on = n.math("MAXIMUM", n.range(pri, 0.42, 0.58), n.math("MULTIPLY", n.range(sec, 0.42, 0.58), 0.8))
        geo = n.new("NewGeometry")
        seen = n.math("SUBTRACT", 1.0, geo.outputs["Backfacing"])  # só a face da frente, para não aparecer a boca por dentro
        n.put(b.inputs["Alpha"], n.math("MAXIMUM", on, n.math("MULTIPLY", seen, n.math("MAXIMUM", n.math("MULTIPLY", edge, 1.0), 0.20))))
    return n.mat


# ---------------------------------------------------------------- figura
class Figure:
    def __init__(self, st, twin=False):
        self.st = st
        if twin:  # a segunda pessoa de um exercício em dupla: cinza-claro e sem músculo aceso
            st = self.st = {**st, "hair": "#8D969C", "shoes": "#C9CFD3", "skin": "twin"}
        else:
            image("fixo", static_map(st["relief"]))
            image("vivo", np.zeros((SIZE, SIZE, 3), np.float32))
        if st["skin"] == "map":
            rng = np.random.default_rng(4)
            pal = np.vstack([[0.75, 0.75, 0.75], rng.uniform(0.05, 0.95, (len(NAMES), 3))])
            image("cores", spread(pal[LABEL + 1].astype(np.float32), OK), True)
        body = fitted("proxymeshes/male_muscle_13290")
        cover = np.zeros(len(E.V), bool)
        self.pieces = []
        if st["shoes"]:
            sh = fitted("clothes/shoes05")
            cover |= sh["hide"]
            z, low = sh["rest"][:, 2], sh["rest"][:, 2].min()
            sh["rest"][:, 2] = np.where(z < 0.035, 0.035 * (z - low) / (0.035 - low), z)  # a sola pisa no chão, não abaixo dele
            mat = textured("tenis", SYS / "clothes/shoes05/shoes05_diffuse.png", st["shoes"], 0.5, gain=1.25)
            self.pieces.append(Piece("tenis", sh["rest"], sh["w"], sh["faces"], sh["uv"], sh["fuv"], mat, 1))
        gone = cover[body["idx"]].all(1)
        keep = [i for i, f in enumerate(body["faces"]) if not gone[f].all()]
        mat = plain("parceiro", "#C3CACE", 0.55) if twin else body_material(st)
        p = self.body = Piece("corpo", body["rest"], body["w"], [body["faces"][i] for i in keep], body["uv"], [body["fuv"][i] for i in keep], mat, 3)
        t = bpy.data.textures.new("relevo", "IMAGE")
        t.image = bpy.data.images["relevo"] if "relevo" in bpy.data.images else image("relevo", np.repeat(static_map(st["relief"])[..., 1:2], 3, -1))
        t.extension = "EXTEND"
        d = p.obj.modifiers.new("d", "DISPLACE")
        d.texture, d.texture_coords, d.uv_layer, d.mid_level, d.strength = t, "UV", "uv", 0.5, 0.03
        self.pieces.append(p)
        ey = fitted("eyes/high-poly")
        if st["skin"] in ("photo",):
            em = textured("olho", SYS / "eyes/materials/brown_eye.png", None, 0.12, True)
            br = fitted("eyebrows/eyebrow001")
            self.pieces.append(Piece("sobrancelha", br["rest"], br["w"], br["faces"], br["uv"], br["fuv"],
                                     textured("sobrancelha", SYS / "eyebrows/eyebrow001/eyebrow001.png", None, 0.7, True), 1))
        else:
            em = plain("olho", st.get("body", "#D0D0D0") if st["skin"] not in ("map", "twin") else "#C0C0C0", 0.35)
        if st["skin"] != "glass":
            self.pieces.append(Piece("olho", ey["rest"], ey["w"], ey["faces"], ey["uv"], ey["fuv"], em, 1))
        if st["hair"]:
            ha = fitted("hair/short04")
            hm = textured("cabelo", SYS / "hair/short04/short04_diffuse.png", st["hair"], 0.62, True, 3.2)
            self.pieces.append(Piece("cabelo", ha["rest"], ha["w"], ha["faces"], ha["uv"], ha["fuv"], hm, 1))

    def paint(self, pri, sec):
        """Pinta os músculos do exercício. A imagem nasce de novo, senão o desenho repete a anterior."""
        p, s = mask(pri), mask([g for g in sec if g not in pri])
        old = bpy.data.images["vivo"]
        old.name = "velho"
        new = image("vivo", spread(np.stack([p, s, FIBER], -1), OK))
        for n in self.body.me.materials[0].node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image == old:
                n.image = new
        bpy.data.images.remove(old)

    def move(self, R, Q, belly=0.0):
        for p in self.pieces:
            x = p.move(R, Q, belly)
            if p is self.body:
                out = x
        return out


# ---------------------------------------------------------------- aparelhos mais bem-acabados
class Gear(E.Gear):
    def barbell(self, c, d=(1, 0, 0), length=1.75, plate=0.2, fit=True):
        c, d = np.asarray(c, float), nrm(d)
        self.rod(c - d * length / 2, c + d * length / 2, fit=fit)
        for s in (-1, 1):
            hub = c + d * s * (length / 2 - 0.12)
            self.rod(c + d * s * (length / 2 - 0.19), c + d * s * (length / 2), 0.024, "steel", 0.002, fit)
            self.disc(hub, d, plate, 0.05, "rubber", 0.012, fit)
            for k in (-1, 1):
                self.disc(hub + d * k * 0.0235, d, plate * 0.80, 0.006, "ring", 0.002, fit)
                self.disc(hub + d * k * 0.0250, d, plate * 0.70, 0.006, "rubber", 0.002, fit)
                self.disc(hub + d * k * 0.0270, d, plate * 0.26, 0.006, "steel", 0.002, fit)
            self.disc(c + d * s * (length / 2 - 0.185), d, 0.034, 0.018, "steel", 0.003, fit)

    def dumbbell(self, c, d):
        c, d = np.asarray(c, float), nrm(d)
        self.rod(c - d * 0.075, c + d * 0.075, 0.015)
        for s in (-1, 1):
            self.disc(c + d * s * 0.108, d, 0.060, 0.075, "rubber", 0.014)
            self.disc(c + d * s * 0.146, d, 0.040, 0.006, "ring", 0.002)
            self.disc(c + d * s * 0.148, d, 0.030, 0.006, "steel", 0.002)


def gear_materials(st):
    dark = st.get("dark")
    E.MAT.update(
        steel=plain("aco", "#C9CED3", 0.22, 1.0), iron=plain("ferro", "#30363C" if not dark else "#3A4148", 0.45, 0.4, bump=0.2),
        rubber=plain("borracha", "#1C2023" if not dark else "#23292E", 0.55, bump=0.15), ring=plain("friso", "#7ED321" if not dark else "#5CFF5A", 0.35),
        pad=plain("estofado", "#23282D", 0.48, bump=0.25), frame=plain("estrutura", "#EEF1F0" if not dark else "#4A525A", 0.35, 0.1, 0.4),
        cable=plain("cabo", "#33393F", 0.4, 0.6), band=plain("faixa", "#F5A524", 0.6), rope=plain("corda", "#C9B48F", 0.9), step=plain("degrau", "#39424A", 0.6))


# ---------------------------------------------------------------- luz e câmera
RIG = []


def setup(width, samples, st):
    E.setup_render(width, samples)
    S.view_settings.view_transform, S.view_settings.look = "Khronos PBR Neutral", "None"
    S.cycles.use_adaptive_sampling, S.cycles.adaptive_threshold = True, 0.03
    S.cycles.max_bounces, S.cycles.transparent_max_bounces = 5, 24
    bg = S.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = rgba(st["world"][0]), st["world"][1] * 0.6


def view(az, el, pts, st, margin=1.06, layout=None):
    """Enquadra os pontos em 3:2 e monta a luz do estúdio em volta. `layout` deixa espaço para a janela de perto."""
    for o in RIG:
        bpy.data.objects.remove(o)
    RIG.clear()
    a, e = math.radians(az), math.radians(el)
    d = V3(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
    right, dist = V3(math.cos(a), math.sin(a), 0), 5.2
    up = np.cross(d, right)
    center = right * np.ptp(pts @ right) / 2 + right * (pts @ right).min() + up * ((pts @ up).min() + (pts @ up).max()) / 2 + d * ((pts @ d).min() + (pts @ d).max()) / 2
    for _ in range(6):
        q = pts - center
        k = dist / (dist - q @ d)
        px, py = q @ right * k, q @ up * k
        center = center + right * (px.min() + px.max()) / 2 + up * (py.min() + py.max()) / 2
    w = max(np.ptp(px), np.ptp(py) * 1.5) * margin
    if layout:
        w = max(np.ptp(px) * margin * 1.5 / layout[0], np.ptp(py) * margin * 1.5)
    cam = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", cam)
    S.collection.objects.link(o)
    S.camera = o
    RIG.append(o)
    o.location = Vector(center + d * dist)
    o.rotation_euler = Vector(-d).to_track_quat("-Z", "Y").to_euler()
    cam.sensor_width, cam.lens = 36, 36 * dist / w
    if layout:
        cam.shift_x = -layout[1] / 1.5
    flat = nrm([d[0], d[1], 0])
    for p, energy, size, color in (
        (flat * 2.3 - right * 2.2 + V3(0, 0, 2.6), 78 * st["key"], 1.1, "#FFF6EC"),
        (flat * 2.6 + right * 2.8 + V3(0, 0, 0.9), 20 * st["key"], 2.6, "#EAF3FF"),
        (-flat * 2.2 + right * 2.0 + V3(0, 0, 2.2), 75 * st["rim"], 0.9, "#FFFFFF"),
        (-flat * 2.2 - right * 2.2 + V3(0, 0, 1.6), 45 * st["rim"], 0.9, "#EAFBF0"),
    ):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size, l.color = energy, size, rgba(color)[:3]
        lo = bpy.data.objects.new("l", l)
        S.collection.objects.link(lo)
        RIG.append(lo)
        lo.location = Vector(center + p)
        lo.rotation_euler = Vector(-p).to_track_quat("-Z", "Y").to_euler()


def clip_near(gear, body, room=0.22):
    """O aparelho entra no quadro só até perto do corpo, para o boneco ficar grande."""
    return np.clip(gear, body.min(0) - room, body.max(0) + room)


WINDOW, GAP = 0.47, 0.035  # lado da janela de perto e folga até a borda, com a altura do quadro valendo 1


def project(pts, az, el):
    """Pontos vistos pela câmera, em metros, centrados no quadro."""
    a, e = math.radians(az), math.radians(el)
    d = V3(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
    right = V3(math.cos(a), math.sin(a), 0)
    return np.stack([pts @ right, pts @ np.cross(d, right)], 1)


PAD = 1.10  # respiro em volta: o tênis e o cabelo passam um pouco do corpo medido


def arrange(body, things, az, el):
    """Escolhe onde fica a janela de perto e quanto o boneco se afasta dela, com ele o maior possível."""
    allp = np.concatenate([body, *things]) if things else body
    q, b = project(allp, az, el), project(body, az, el)
    mid, size = (q.min(0) + q.max(0)) / 2, np.ptp(q, 0) * PAD
    best = None
    for rw in (1.5, 1.4, 1.3, 1.2, 1.1, 1.0, 0.92):
        k = min(rw / size[0], 1 / size[1])
        for side in (-1, 1):
            cx = -side * (1.5 - rw) / 2
            for top in (1, -1):
                if side > 0 > top:
                    continue  # nesse canto fica o botão Pausar
                x0 = side * (0.75 - GAP - WINDOW / 2)
                y0 = top * (0.5 - GAP - WINDOW / 2)
                hit = lambda p: (np.abs((p - mid) * k + [cx, 0] - [x0, y0]) < WINDOW / 2 + 0.012).all(1).mean()
                score = k * (1 - 6 * hit(b) - 1.5 * hit(q)) * (1 + 0.004 * top - 0.002 * side)
                if best is None or score > best[0]:
                    best = (score, rw, cx, side, top)
    return best[1:]


# Giros permitidos da janela de perto quando o melhor ângulo para o músculo fica ruim de ver.
NEAR = {
    "isometric-neck-exercise-front-and-back": (0, -25, 25, -50, 50), "dumbbell-scaption": (-120, -80, -50, 50, 80, 120), "inchworm": (0, -25, 25),
    "ankle-on-the-knee": (-80, -50, 50, 80), "knee-across-the-body": (-80, -50, 50, 80), "lying-crossover": (-80, -50, 50, 80),
    "seated-leg-tucks": (0, -25, 25), "seated-flat-bench-leg-pull-in": (0, -25, 25), "split-squats": (0, -25, 25, -50, 50),
    "torso-rotation": (-80, -50, 50, 80), "windmills": (50, 80), "spider-curl": (25, 40), "drop-push": (-50, -30),
    "it-band-and-glute-stretch": (-80, -50, 50, 80), "lying-glute": (0, 150, -150, 180), "seated-glute": (-80, -50, 0, 50, 80, 180),
}


def aim(slug, pri, shapes, az, el, gears, pose):
    """Melhor ponto de vista do músculo: o que mostra mais dele sem nada na frente."""
    hot = np.zeros(len(E.V), bool)
    for g in pri:
        hot |= E.MUSCLE.get(g, np.zeros(len(E.V))) > 0.6
    hot = np.flatnonzero(hot & np.isin(np.arange(len(E.V)), E.BODY_IDS))
    left_side = E.V[hot, 0] >= 0
    sets = [hot[left_side], hot[~left_side], hot]
    hips = bool({"core", "adductors"} & set(pri))  # quadril: vista de lado ou de cima, perto do ângulo principal
    turn = 0.005 if hips or {"glutes", "neck"} & set(pri) else 0.0016
    turns = NEAR.get(slug, (0, -25, 25, -50, 50, -80, 80, -120, 120, 150, -150, 180))
    stir = lambda s: np.std([x[s] for x in shapes], 0).sum(-1).mean() if len(s) else 0  # quanto uma parte se mexe
    hands = [stir(np.flatnonzero(np.linalg.norm(E.V - E.hd(f"wrist.{s}"), axis=1) < 0.06)) for s in ("L", "R")]
    # na rosca o músculo quase não sai do lugar: quem diz qual braço trabalha é a mão
    upper = {"biceps", "triceps", "forearms", "shoulders", "chest", "back"} & set(pri)
    by_hand = upper and max(hands) > 0.03
    move = hands if by_hand else [stir(s) for s in sets[:2]]
    work = [1 if m >= 0.75 * max(move) else 0.15 if by_hand else 0.55 for m in move]  # exercício de um lado só: a janela mostra o lado que trabalha
    work.append(1 if min(work) == 1 else 0.8)
    low = min(x[hot, 2].min() for x in shapes) < 0.2  # deitado: de baixo, o colchonete taparia tudo
    views = [(da, e2) for da in turns for e2 in ((min(el, 18), 34) if hips else (min(el, 18), 34, 52) if low else (min(el, 18), 34, 52, -14))]
    best = None
    deps = bpy.context.evaluated_depsgraph_get
    seen = {}
    for j, (x, gear_on) in enumerate(zip(shapes, gears)):
        gear_on()
        bpy.context.view_layer.update()
        dg = deps()
        n = E.normals(x, E.BODY)
        if (n[E.BODY_IDS] * (x[E.BODY_IDS] - x[E.BODY_IDS].mean(0))).sum() < 0:
            n = -n
        for da, e2 in views:
            a, e = math.radians(az + da), math.radians(e2)
            d = V3(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
            for si, ids in enumerate(sets):
                ids = ids[:: max(1, len(ids) // 70)]
                f = n[ids] @ d
                ok = f > 0.15
                for k in np.flatnonzero(ok):
                    ok[k] = not S.ray_cast(dg, Vector(x[ids[k]] + n[ids[k]] * 0.028), Vector(d), distance=3.0)[0]
                seen.setdefault((da, e2, si), []).append((f * ok).mean())
    for (da, e2, si), v in seen.items():
        pts = [x[sets[si]] for x in shapes]
        r = max(np.percentile(np.linalg.norm(p - p.mean(0), axis=1), 90) for p in pts)
        r = float(np.clip(r * 1.25, 0.20, 0.42))
        score = (0.4 * np.mean(v) + 0.6 * np.min(v)) * (0.3 / r) ** 0.45 * (1 - turn * abs(da)) * work[si]
        if best is None or score > best[0]:
            best = (score, az + da, e2, sets[si], r)
    return best[1:]


def surface(objs):
    """Pontos espalhados pela superfície dos aparelhos, com a área que cada um representa."""
    pts, area = [np.zeros((0, 3))], [np.zeros(0)]
    for o in objs:
        M = np.array(o.matrix_world)
        v = np.array([w.co for w in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]
        for f in o.data.polygons:
            q = v[list(f.vertices)]
            c = q.mean(0)
            size = np.linalg.norm(np.cross(q[1:-1] - q[0], q[2:] - q[0]), axis=1).sum() / 2
            k = max(1, min(12, int(math.sqrt(size) / 0.025)))
            if len(q) == 4 and k > 1:
                s = (np.arange(k) + 0.5) / k
                a, b = np.meshgrid(s, s)
                a, b = a.ravel()[:, None], b.ravel()[:, None]
                p = (q[0] * (1 - a) + q[1] * a) * (1 - b) + (q[3] * (1 - a) + q[2] * a) * b
            else:
                p = c[None]
            pts.append(p)
            area.append(np.full(len(p), size / len(p)))
    return np.concatenate(pts), np.concatenate(area)


def ground_shadow(bodies, objs, cam, path, w=540, h=360):
    """Sombra macia no chão: mais escura onde algo encosta, some conforme a altura."""
    pts, area = surface(objs)
    for x in bodies:
        body = x[E.BODY_IDS]
        pts, area = np.concatenate([body, pts]), np.concatenate([np.full(len(body), 1.9 / len(body)), area])
    cell, lo = 0.012, pts[:, :2].min(0) - 0.5
    n = np.ceil((pts[:, :2].max(0) + 0.5 - lo) / cell).astype(int)
    ij = ((pts[:, :2] - lo) / cell).astype(int)
    out = np.zeros((n[1], n[0]), np.float32)
    for fall, spread_, gain in ((0.035, 2, 1.3), (0.16, 6, 0.9), (0.45, 13, 0.55)):
        g = np.zeros((n[1], n[0]), np.float32)
        np.add.at(g, (ij[:, 1], ij[:, 0]), area * np.exp(-np.maximum(pts[:, 2], 0) / fall))
        out += box(g, spread_) / cell**2 * gain
    dark = 0.50 * (1 - np.exp(-out))
    R, C = np.array(cam.matrix_world)[:3, :3], np.array(cam.matrix_world)[:3, 3]
    k = 36 / cam.data.lens
    u, v = np.meshgrid((np.arange(w) + 0.5) / w - 0.5 + cam.data.shift_x, (0.5 - (np.arange(h) + 0.5) / h) * h / w)
    ray = np.stack([u * k, v * k, -np.ones_like(u)], -1) @ R.T
    t = np.where(ray[..., 2] < -1e-4, -C[2] / np.minimum(ray[..., 2], -1e-4), 0)
    g = (C[:2] + ray[..., :2] * t[..., None] - lo) / cell - 0.5
    i, j = np.clip(g[..., 0], 0, n[0] - 2), np.clip(g[..., 1], 0, n[1] - 2)
    a, b = i.astype(int), j.astype(int)
    fa, fb = i - a, j - b
    val = (dark[b, a] * (1 - fa) + dark[b, a + 1] * fa) * (1 - fb) + (dark[b + 1, a] * (1 - fa) + dark[b + 1, a + 1] * fa) * fb
    val *= (t > 0) & (g[..., 0] > 0) & (g[..., 1] > 0) & (g[..., 0] < n[0] - 1) & (g[..., 1] < n[1] - 1)
    np.save(path, (val * 255).astype(np.float32))


def near_camera(az, el, c, r):
    """Câmera quadrada que segue o músculo."""
    a, e = math.radians(az), math.radians(el)
    d = V3(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
    o = bpy.data.objects.get("perto")
    if o is None:
        o = bpy.data.objects.new("perto", bpy.data.cameras.new("perto"))
        S.collection.objects.link(o)
    o.location = Vector(c + d * 3.2)
    o.rotation_euler = Vector(-d).to_track_quat("-Z", "Y").to_euler()
    o.data.sensor_width, o.data.lens = 36, 36 * 3.2 / (2 * r)
    return o


TWIN = []


def produce(slug, move, info, a, fig):
    """Quadros da demonstração: corpo inteiro (NN.png) e janela de perto (NN-perto.png)."""
    pose, cyc, az, el = move["pose"], move.get("cycle"), move["az"], move["el"]
    n = cyc or move.get("frames", a.frames or 12)
    ts = [i / n for i in range(n)] if cyc else [(lambda t: t * t * (3 - 2 * t) * 0.6 + t * 0.4)(i / (n - 1)) for i in range(n)]
    pri = move.get("pri") or info["primary_muscles"]
    fig.paint(pri, info["secondary_muscles"])
    gear, body, things, focus = Gear(), [], [], move.get("focus")
    for t in ts:
        P = pose(t)
        x = E.skin(*E.solve(P), P.get("belly", 0.0))
        if focus:
            q = P["at"][focus[0]] + np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) * focus[1] / 1.5
            q[:, 2] = np.maximum(q[:, 2], 0)
            body.append(q)
            continue
        body.append(x[E.BODY_IDS][::6])
        if "partner" in P:
            body.append(E.skin(*E.solve(P["partner"]))[E.BODY_IDS][::6])
        P["gear"](gear, P["at"])
        if gear.fit:
            things.append(np.array(gear.fit))
        gear.clear()
    body = np.concatenate(body)
    things = [clip_near(t, body) for t in things]

    def show(t):
        P = pose(t)
        R, Q = E.solve(P)
        fig.move(R, Q, P.get("belly", 0.0))
        if "partner" in P and not TWIN:
            TWIN.append(Figure(a.st, True))
        for f in TWIN:
            for p in f.pieces:
                p.obj.hide_render = p.obj.hide_viewport = "partner" not in P
            if "partner" in P:
                f.move(*E.solve(P["partner"]))
        gear.clear()
        P["gear"](gear, P["at"])
        return E.skin(R, Q, P.get("belly", 0.0))

    keys = [0.0, 0.5, 1.0] if not cyc else [0.0, 0.33, 0.66]
    shapes = [E.skin(*E.solve(pose(t))) for t in keys]
    naz, nel, ids, r = aim(slug, pri, shapes, az, el, [lambda t=t: show(t) for t in keys], pose)
    rw, cx, side, top = arrange(body, things, az, el)
    view(az, el, np.concatenate([body, *things]), a.st, PAD / move.get("zoom", 1.0), (rw, cx))
    wide = S.camera
    d = Path(a.out) / slug
    d.mkdir(parents=True, exist_ok=True)
    for i, t in enumerate(ts):
        x = show(t)
        bpy.context.view_layer.update()
        P = pose(t)
        pair = [E.skin(*E.solve(P["partner"]))] if "partner" in P else []
        ground_shadow([x, *pair], gear.objs, wide, d / f"{i:02d}-sombra.npy")
        for cam, res, tail in ((wide, (a.width, a.width * 2 // 3), ""), (near_camera(naz, nel, x[ids].mean(0), r), (a.near, a.near), "-perto")):
            S.camera = cam
            S.render.resolution_x, S.render.resolution_y = res
            S.render.filepath = str(d / f"{i:02d}{tail}.png")
            bpy.ops.render.render(write_still=True)
    gear.clear()
    S.camera = wide
    # só no fim: exercício interrompido no meio não vira arquivo de entrega
    (d / "quadro.json").write_text(json.dumps(dict(loop="cycle" if cyc else "pingpong", side=side, top=top, window=WINDOW, gap=GAP)))
    print("OK", slug, f"janela az={naz:.0f} el={nel} raio={r:.2f} região={rw}", flush=True)


def run(slug, move, info, a, fig):
    pose, cyc = move["pose"], move.get("cycle")
    n = a.frames or cyc or move.get("frames", 10)
    if a.t:
        ts = [float(x) for x in a.t.split(",")]
    elif cyc:
        ts = [i / n for i in range(n)]
    else:
        ts = [(lambda t: t * t * (3 - 2 * t) * 0.6 + t * 0.4)(i / (n - 1)) for i in range(n)]
    pri = move.get("pri") or info["primary_muscles"]
    fig.paint(pri, info["secondary_muscles"])
    gear, body, things, aim = Gear(), [], [], []
    ends = sorted({0.0, 0.5, 1.0, *ts})
    hot = np.zeros(len(E.V), bool)
    for g in pri:
        hot |= (E.MUSCLE[g] > 0.6) if g in E.MUSCLE else False
    hot &= np.isin(np.arange(len(E.V)), E.BODY_IDS)
    for t in ends:
        P = pose(t)
        x = E.skin(*E.solve(P), P.get("belly", 0.0))
        body.append(x[E.BODY_IDS][::5])
        aim.append(x[hot])
        P["gear"](gear, P["at"])
        if gear.fit:
            things.append(np.array(gear.fit))
        gear.clear()
    body = np.concatenate(body)
    if a.close:
        c = np.concatenate(aim)
        side = c if a.close == "all" else c
        mid = (side.min(0) + side.max(0)) / 2
        r = a.radius
        pts = mid + np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) * r
    else:
        pts = np.concatenate([body] + [clip_near(t, body) for t in things])
    view(a.az if a.az is not None else move["az"], a.el if a.el is not None else move["el"], pts, a.st, 1.04)
    d = Path(a.out) / slug
    d.mkdir(parents=True, exist_ok=True)
    for i, t in enumerate(ts):
        P = pose(t)
        R, Q = E.solve(P)
        fig.move(R, Q, P.get("belly", 0.0))
        P["gear"](gear, P["at"])
        S.render.filepath = str(d / f"{a.style}{'-perto' if a.close else ''}-{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        gear.clear()
    print("OK", slug, a.style, flush=True)


def rest_view(a, fig):
    """Corpo em repouso, de frente e de costas, para conferir o desenho dos músculos."""
    d = Path(a.out)
    d.mkdir(parents=True, exist_ok=True)
    for az in (0, 180, 35):
        pts = E.V[E.BODY_IDS]
        view(az, 5, pts, a.st)
        S.render.resolution_x, S.render.resolution_y = a.width * 2 // 3, a.width
        S.camera.data.sensor_fit = "VERTICAL"
        S.camera.data.sensor_height = 36
        S.camera.data.lens = 36 * 5.2 / (np.ptp(pts[:, 2]) * 1.06)
        S.render.filepath = str(d / f"repouso-{a.style}-{az:03d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--style", default="atleta", choices=STYLES)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--t", default="")
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--close", nargs="?", const="all", default="")
    ap.add_argument("--radius", type=float, default=0.3)
    ap.add_argument("--az", type=float)
    ap.add_argument("--el", type=float)
    ap.add_argument("--produce", action="store_true")
    ap.add_argument("--near", type=int, default=340)
    ap.add_argument("slugs", nargs="*")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    a.st = STYLES[a.style]
    MOVES = {}
    scope = {**{k: getattr(E, k) for k in dir(E) if not k.startswith("__")}, "__name__": "moves"}
    for f in sorted(E.HERE.glob("moves*.py")):
        exec(compile(f.read_text(), f.name, "exec"), scope)
    MOVES = scope["MOVES"]
    catalog = {e["slug"]: e for e in json.load(open(E.CATALOG))}
    for m in E.MESHES:
        bpy.data.objects.remove(m.obj)
    setup(a.width, a.samples, a.st)
    if a.produce:  # a sombra do chão é calculada à parte: mais macia e bem mais rápida
        bpy.data.objects["Plane"].hide_render = bpy.data.objects["Plane"].hide_viewport = True
        S.cycles.adaptive_threshold = 0.05
    gear_materials(a.st)
    fig = Figure(a.st)
    if not a.slugs:
        rest_view(a, fig)
    failed = 0
    for slug in a.slugs:
        try:
            (produce if a.produce else run)(slug, MOVES[slug], catalog[slug], a, fig)
        except Exception as e:  # um exercício com erro não derruba o lote
            import traceback
            failed += 1
            print("ERRO", slug, repr(e), traceback.format_exc()[-700:], flush=True)
    if failed:
        raise SystemExit(f"{failed} exercícios com erro")
