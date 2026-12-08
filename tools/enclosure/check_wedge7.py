"""Kontrola klina 7: kolizje, składanie, dostęp wkrętaka, grubość materiału nad otworami, nawisy w pozycji druku.

    Blender --background docs/obudowa-klin-7/obudowa-klin-7.blend --python tools/enclosure/check_wedge7.py

Objętość wspólna liczona booleanem Manifold w obu kolejnościach (EXACT dawał fałszywe wyniki przy stykających się ścianach); próg 0,5 mm3 (kolizje) albo 0,05 mm3 (ruchy).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

sc = bpy.context.scene


def volume(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    v = abs(bm.calc_volume())
    bm.free()
    return v


def bbox(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def disjoint(a, b):
    (a0, a1), (b0, b1) = bbox(a), bbox(b)
    return any(a1[i] < b0[i] or b1[i] < a0[i] for i in range(3))


def boolean_volume(a, b, op="INTERSECT"):
    tmp = bpy.data.objects.new("t", a.data.copy())
    tmp.matrix_world = a.matrix_world
    sc.collection.objects.link(tmp)
    m = tmp.modifiers.new("i", "BOOLEAN")
    m.operation, m.object, m.solver = op, b, "MANIFOLD"
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    t2 = bpy.data.objects.new("t2", me)
    t2.matrix_world = a.matrix_world
    v = volume(t2) if len(me.polygons) else 0.0
    for o in (tmp, t2):
        bpy.data.objects.remove(o, do_unlink=True)
    return v


def overlap(a, b):
    if disjoint(a, b):
        return 0.0
    return max(boolean_volume(a, b), boolean_volume(b, a))


def of(*groups):
    return [o for o in bpy.data.objects if o.type == "MESH" and o.get("grupa") in groups]


def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


def cyl(name, x, y, z0, z1, r, seg=24):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=z1 - z0)
    bmesh.ops.translate(bm, vec=(x, y, (z0 + z1) / 2), verts=bm.verts)
    return mesh_obj(name, bm)


def total_overlap(moving, fixed):
    return sum(overlap(a, b) for a in moving for b in fixed)


def move(objs, M):
    base = {o.name: o.matrix_world.copy() for o in objs}

    def place(T):
        for o in objs:
            o.matrix_world = T @ base[o.name]
        bpy.context.view_layer.update()
    place(M)
    return lambda: place(Matrix.Identity(4))


shell, plate, hatch, frame = (bpy.data.objects[n] for n in ("Skorupa", "Dno", "Klapka", "Listwa"))
lines = []


def out(s):
    print(s)
    lines.append(s)


# ---------------------------------------------------------------- 1. kolizje w położeniu złożonym
SOLID = ("Skorupa", "Dno", "Klapka", "Listwa")
OTHERS = SOLID + ("Kapsle", "Znaki", "Styki", "Baterie", "Plytka", "Plytka_przyciskow", "Glosnik", "Wyswietlacz")
solid, others = of(*SOLID), of(*OTHERS)
ctl = cyl("ctl", 1.0, sc["ctl_y"], sc["ctl_z"] - 0.5, sc["ctl_z"] + 0.5, 0.5642, seg=64)
out(f"Kontrola testu: {overlap(shell, ctl):.2f} mm3 (oczekiwane ok. 1,00)")
bpy.data.objects.remove(ctl, do_unlink=True)
bad = 0
for a in solid:
    for b in others:
        if a is b or (b in solid and a.name >= b.name):
            continue
        v = overlap(a, b)
        if v > 0.5:
            bad += 1
            out(f"KOLIZJA {a.name:12s} x {b.name:22s} {v:8.2f} mm3")
out(f"1. Kolizje: sprawdzono pary, kolizji {bad}")

# ---------------------------------------------------------------- 2. zdejmowanie dna (w dół) z klapką, stykami i ogniwami
lower = [plate, hatch] + of("Styki", "Baterie")
upper = [shell, frame] + of("Plytka", "Plytka_przyciskow", "Kapsle", "Wyswietlacz", "Glosnik")
res = []
for d in (0.3, 1.0, 3.0, 8.0, 15.0, 25.0):
    back = move(lower, Matrix.Translation((0, 0, -d)))
    res.append((d, total_overlap([plate, hatch], upper)))
    back()
out("2. Dno w dół o d mm, objętość wspólna z górą: " + ", ".join(f"{d:g}: {v:.2f}" for d, v in res))

# ---------------------------------------------------------------- 3. płytka główna: ogranicznik, wysuwanie z zaczepów
pcb = of("Plytka")
th = math.radians(60.0)
down = Vector((0.0, math.cos(th), -math.sin(th)))   # w dół tylnego skosu (do tyłu i w dół)
inward = Vector((0.0, -math.sin(th), -math.cos(th)))  # od ścianki do wnętrza (normalna tylnej ścianki do środka)
back = move(pcb, Matrix.Translation(down * 0.5))
v_stop = total_overlap(pcb, [plate])
back()
out(f"3a. Płytka główna zsunięta o 0,5 mm w dół skosu przy założonym dnie: wspólna z dnem {v_stop:.2f} mm3 (ma być > 0: ogranicznik)")
res = []
for s_ in (0.5, 1.0, 1.5, 2.0, 2.5):
    back = move(pcb, Matrix.Translation(down * s_))
    res.append((s_, total_overlap(pcb, [shell])))
    back()
out("3b. Bez dna, zsuwanie w dół skosu o s: wspólna ze skorupą " + ", ".join(f"{s:g}: {v:.2f}" for s, v in res))
res = []
for t in (0.5, 1.0, 2.0, 3.0, 5.0):
    back = move(pcb, Matrix.Translation(down * float(sc["pcb_slide"]) + inward * t))
    res.append((t, total_overlap(pcb, [shell])))
    back()
out("3c. Po zsunięciu o 2,5: odsuwanie od ścianki o t: " + ", ".join(f"{t:g}: {v:.2f}" for t, v in res))
res = []
for t in (0.5, 1.0, 2.0, 3.0):
    back = move(pcb, Matrix.Translation(inward * t))
    res.append((t, total_overlap(pcb, [shell])))
    back()
out("3d. Bez zsunięcia, odsuwanie od ścianki o t (ma kolidować: zaczepy trzymają): " +
    ", ".join(f"{t:g}: {v:.2f}" for t, v in res))

# ---------------------------------------------------------------- 4. klapka: obrót wokół lewej krawędzi (język), prawy koniec w dół, potem w prawo
pivot_x = float(sc["hatch_pivot_x"])


def hinge(ang, dx=0.0):
    """Obrót klapki wokół lewej dolnej krawędzi kołnierza (prawy koniec w dół o kąt ang) i przesunięcie w prawo o dx."""
    return (Matrix.Translation((dx, 0, 0)) @ Matrix.Translation((pivot_x, 0, 0)) @ Matrix.Rotation(math.radians(ang), 4, "Y")
            @ Matrix.Translation((-pivot_x, 0, 0)))


res = []
for ang in (3, 6, 10, 15):
    back = move([hatch], hinge(ang))
    res.append((ang, overlap(hatch, plate)))
    back()
out("4a. Klapka obrócona wokół lewej dolnej krawędzi (prawy koniec w dół) o kąt: wspólna z dnem " +
    ", ".join(f"{a}°: {v:.2f}" for a, v in res))
res = []
for ang in (6, 10, 15):
    for dx in (1.0, 2.5, 4.0):
        back = move([hatch], hinge(ang, dx))
        res.append((ang, dx, overlap(hatch, plate)))
        back()
out("4b. Obrót i wysunięcie w prawo (kąt, dx): " + ", ".join(f"{a}°/{d:g}: {v:.2f}" for a, d, v in res))
res = []
for d in (0.5, 2.0, 5.0):
    back = move([hatch], Matrix.Translation((0, 0, -d)))
    res.append((d, overlap(hatch, plate)))
    back()
out("4c. Klapka prosto w dół (język trzyma, ma kolidować): " + ", ".join(f"{d:g}: {v:.2f}" for d, v in res))
res = []
for dx in (0.5, 2.0):
    back = move([hatch], Matrix.Translation((dx, 0, 0)))
    res.append((dx, overlap(hatch, plate)))
    back()
out("4d. Klapka w prawo bez obrotu (przylga trzyma, ma kolidować): " + ", ".join(f"{d:g}: {v:.2f}" for d, v in res))

# ---------------------------------------------------------------- 5. przyciski: listwa, płytka i kapsle w dół (demontaż)
grp = [frame] + of("Plytka_przyciskow", "Kapsle", "Znaki")
res = []
for d in (0.3, 1.0, 3.0, 8.0, 12.0):
    back = move(grp, Matrix.Translation((0, 0, -d)))
    res.append((d, total_overlap(grp, [shell])))
    back()
out("5a. Listwa z płytką przycisków i kapslami w dół: wspólna ze skorupą " + ", ".join(f"{d:g}: {v:.2f}" for d, v in res))
res = []
for d in (0.3, 1.0, 3.0):
    back = move([frame], Matrix.Translation((0, 0, -d)))
    res.append((d, total_overlap([frame], [shell] + of("Plytka_przyciskow"))))
    back()
out("5b. Sama listwa w dół: " + ", ".join(f"{d:g}: {v:.2f}" for d, v in res))
caps = of("Kapsle")
for ang in (3.0, 8.0):
    res = []
    for c in caps:
        if "run" in c.name:
            continue
        (x0, y0, _), (x1, y1, _) = bbox(c)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2   # oś przycisku (kołnierz Ø11,8 wyznacza obrys)
        R = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Translation((-cx, -cy, 0))
        back = move([c], R)
        res.append((c.name, overlap(c, shell)))
        back()
    out(f"5c. Kapsel obrócony wokół osi o {ang:g}° (blokada, ma kolidować): " + ", ".join(f"{n}: {v:.2f}" for n, v in res))

# ---------------------------------------------------------------- 6. dostęp wkrętaka (pionowo od spodu, dno zdjęte)
fs = list(sc["fr_screws"])
blockers = [shell] + of("Plytka", "Wyswietlacz", "Glosnik")
res = []
for i in range(0, len(fs), 2):
    x, y = fs[i], fs[i + 1]
    tool = cyl("wkretak", x, y, -5.0, float(sc["fr_lug_bot"]) - 0.2, 1.6)
    res.append(((x, y), sum(overlap(tool, b) for b in blockers)))
    bpy.data.objects.remove(tool, do_unlink=True)
out("6. Wkrętak Ø3,2 do wkrętów listwy (od z -5 do spodu ucha): " + ", ".join(f"{p}: {v:.2f}" for p, v in res))

# ---------------------------------------------------------------- 7. materiał nad otworami pilotowymi (>= 1,2 mm do zewnętrznej powierzchni)
# Otwór pilotowy Ø1,8 musi leżeć w całości wewnątrz powierzchni odsuniętej o 1,2 mm do środka (Skora12_ref).
ref = bpy.data.objects["Skora12_ref"]
res = []
pilots = [(fs[i], fs[i + 1], float(sc["fr_lug_bot"]) + 3.0, float(sc["fr_pilot_top"])) for i in range(0, len(fs), 2)]
ps = list(sc["plate_screws"])
pilots += [(ps[i], ps[i + 1], 3.0, 13.0) for i in range(0, len(ps), 2)]
for x, y, z0, z1 in pilots:
    probe = cyl("sonda", x, y, z0, z1, 0.9, seg=32)
    res.append(((x, y), volume(probe) - overlap(probe, ref)))
    bpy.data.objects.remove(probe, do_unlink=True)
out("7. Część otworu pilotowego bliżej niż 1,2 mm od zewnętrznej powierzchni, mm3 (ma być 0): " +
    ", ".join(f"{p}: {v:.3f}" for p, v in res))

# ---------------------------------------------------------------- 8. nawisy w pozycji druku (ściany skierowane w dół bardziej niż 45°)
for o in of("Druk"):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    zmin = min(v.co.z for v in bm.verts)
    a_bad = a_bed = 0.0
    for f in bm.faces:
        nz = f.normal.z
        if nz < -math.cos(math.radians(45)) + 1e-6:
            if f.calc_center_median().z < zmin + 0.05:
                a_bed += f.calc_area()
            else:
                a_bad += f.calc_area()
    bm.free()
    out(f"8. {o.name:22s} na stole {a_bed:7.1f} mm2, nawisy > 45° nad stołem {a_bad:7.1f} mm2")

(bpy.data.texts.get("raport") or bpy.data.texts.new("raport")).from_string("\n".join(lines))
