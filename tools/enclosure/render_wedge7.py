"""Rendery klina 7. Wykonywany przez exec() na końcu build_wedge7.py (korzysta z jego zmiennych)."""
GROUPS = {}
for ob in bpy.data.objects:
    if ob.type == "MESH":
        GROUPS.setdefault(ob.get("grupa", ""), []).append(ob)
for o in GROUPS.get("ref", []) + GROUPS.get("tmp", []):
    o.hide_render = True

world = bpy.data.worlds.new("w")
scene.world = world
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 48
for ob in bpy.data.objects:
    if ob.type == "MESH" and all(m is None for m in ob.data.materials):
        ob.data.materials.clear()
        mat = bpy.data.materials.new(ob.name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = ob.color
        bsdf.inputs["Roughness"].default_value = 0.55
        ob.data.materials.append(mat)


def smooth(ob):
    ob.data.shade_smooth()
    ob.data.set_sharp_from_angle(angle=math.radians(35))


for ob in bpy.data.objects:
    if ob.type == "MESH":
        smooth(ob)
scene.render.resolution_x, scene.render.resolution_y = 1500, 1100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.energy = 2.0
sun_data.angle = math.radians(6)
sun = bpy.data.objects.new("sun", sun_data)
scene.collection.objects.link(sun)
sun.parent = cam
sun.rotation_euler = (math.radians(18), math.radians(-22), 0)
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.85, 0.87, 0.90, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55


def aim(loc, tgt, up=(0, 0, 1)):
    f = (Vector(tgt) - Vector(loc)).normalized()
    z = -f
    x = Vector(up).cross(z).normalized()
    y = z.cross(x)
    m = Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))
    cam.matrix_world = Matrix.Translation(loc) @ m.to_4x4()


def render(name, show, loc, tgt, up=(0, 0, 1), ortho=None, lens=75, names=None):
    shown = set(names or [])
    for g in show:
        shown.update(o.name for o in GROUPS.get(g, []))
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            ob.hide_render = ob.name not in shown
            ob.hide_viewport = False
    cam_data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam_data.ortho_scale = ortho
    else:
        cam_data.lens = lens
    cam_data.clip_start, cam_data.clip_end = 1, 3000
    aim(loc, tgt, up)
    scene.render.filepath = str(RENDERS / name)
    bpy.ops.render.render(write_still=True)


ALL = ["Skorupa", "Dno", "Klapka", "Listwa", "Kapsle", "Znaki", "Styki", "Baterie", "Plytka", "Plytka_przyciskow",
       "Wyswietlacz", "Glosnik"]
OUTSIDE = ["Skorupa", "Dno", "Klapka", "Kapsle", "Znaki"]


def make_section(axis, pos, groups=ALL):
    big = 600
    out_ = []
    for g in groups:
        for o in GROUPS.get(g, []):
            dup = o.copy()
            dup.data = o.data.copy()
            coll("Przekroj").objects.link(dup)
            dup["grupa"] = "Przekroj"
            c = box("pl", -big, pos - big, -big, big, pos, big) if axis == "y" else box("pl", pos - big, -big, -big, pos, big, big)
            U.boolean(dup, c)
            smooth(dup)
            out_.append(dup)
    GROUPS["Przekroj"] = out_
    return out_


def drop_section(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    GROUPS["Przekroj"] = []


def section_x(name, xpos, ctr, ortho, groups=ALL):
    """Przekrój płaszczyzną x = xpos (zostaje część o większym x), widok od lewego końca; ctr = (y, z)."""
    sec = make_section("x", xpos, groups)
    render(name, ["Przekroj"], (-400, ctr[0], ctr[1]), (xpos, ctr[0], ctr[1]), ortho=ortho)
    drop_section(sec)


def section_y(name, ypos, ctr, ortho, groups=ALL):
    """Przekrój płaszczyzną y = ypos (zostaje część od tyłu), widok od frontu; ctr = (x, z)."""
    sec = make_section("y", ypos, groups)
    render(name, ["Przekroj"], (ctr[0], ypos - 400, ctr[1]), (ctr[0], ypos, ctr[1]), ortho=ortho)
    drop_section(sec)


def shift(groups, v):
    for g in groups:
        for o in GROUPS.get(g, []):
            o.location += Vector(v)


cx = L / 2
n_front = Vector((0, NF[0], NF[1]))
front_c = Vector((XC, *pt_slope(SM, 0)))
back_c = Vector((XC, *pt_back(SB_FAR - BH / 2, 0)))
n_back = Vector((0, NB[0], NB[1]))

render("01-przod-iso.png", OUTSIDE, (cx + 200, -150, H * 0.8 + 120), (cx, B * 0.5, H * 0.4), lens=70)
render("02-przod-prostopadle.png", OUTSIDE, front_c + n_front * 400, front_c, up=(0, cos_t, sin_t), ortho=100)
render("03-gora.png", OUTSIDE, (cx, YC, 500), (cx, YC, 0), up=(0, 1, 0), ortho=100)
render("04-bok-lewy-glosnik.png", OUTSIDE, (-300, B / 2, H / 2), (0, B / 2, H / 2), ortho=90)
render("05-bok-prawy.png", OUTSIDE, (L + 300, B / 2, H / 2), (L, B / 2, H / 2), ortho=90)
render("06-spod.png", OUTSIDE, (cx, B * 0.5, -300), (cx, B * 0.5, 0), up=(0, 1, 0), ortho=100)
render("07-tyl-iso.png", OUTSIDE, (cx - 150, B + 180, H * 0.8 + 100), (cx, B * 0.5, H * 0.4), lens=70)
render("08-szczelina-cienia.png", OUTSIDE, (cx + 40, -60, -10), (cx + 10, 8.0, 3.0), lens=110)

# rozstrzelenie: dno z koszykiem w dół, listwa z płytką przycisków lekko w dół
LOWER = ["Dno", "Klapka", "Styki", "Baterie"]
shift(LOWER, (0, 0, -45))
render("09-dno-zdjete.png", ALL, (cx + 170, -170, -120), (cx, YC, 0), lens=45)
render("10-wnetrze-od-spodu.png", ["Skorupa", "Listwa", "Kapsle", "Znaki", "Plytka", "Plytka_przyciskow", "Wyswietlacz", "Glosnik"],
       (cx + 30, YC - 25, -160), (cx, YC, 25), up=(0, 1, 0), lens=55)
shift(["Listwa"], (0, 0, -12))
render("11-listwa-odsunieta.png", ["Skorupa", "Listwa", "Kapsle", "Znaki", "Plytka_przyciskow"],
       (cx + 60, YC - 70, -60), (cx, YC, 28), lens=60)
shift(["Listwa"], (0, 0, 12))
shift(LOWER, (0, 0, 45))
render("12-dno-od-gory.png", ["Dno", "Klapka", "Styki", "Baterie"], (cx + 60, -80, 110), (cx, YC, 5), lens=55)
render("13-dno-koszyk-pusty.png", ["Dno", "Klapka", "Styki"], (cx, YC, 400), (cx, YC, 0), up=(0, 1, 0), ortho=80)

section_x("14-przekroj-poprzeczny.png", XC + 3.0, (B / 2, H / 2 - 3), 75)
section_x("15-przekroj-przycisk-plus.png", XC + BTN_X["plus"] - BB_W / 2, (YC, Z_TOP - 10), 30)
section_y("16-kapsel-plus-wzdluz.png", YC, (XC + BTN_X["plus"] - BB_W / 2, Z_TOP - 6), 22)
section_x("17-wkret-listwy.png", FR_SCREW[0][0], (YC, Z_TOP - 12), 40)
section_x("18-zaczep-plytki-glownej.png", X_R - 1.5, (B - 16, 24), 34)
section_x("19-ogranicznik-plytki.png", X_R - 7.0, (B - 12, 9), 20)
section_x("20-szew-zblizenie.png", XC + 14.0, (B - 9.0, 4.5), 14)
section_y("21-klapka-wzdluz.png", SCREW_Y + 0.01, (L / 2, 8.0), 80)
section_y("22-wkret-klapki.png", SCREW_Y + 0.01, (SCREW_X - 3.0, 4.5), 16)
section_y("23-jezyk-klapki.png", SCREW_Y + 0.01, (X0 - 0.5, 3.5), 14)
section_x("24-wkret-dna.png", PLATE_SCREWS[0][0], (PLATE_SCREWS[0][1] + 3, 8), 26)
GROUPS["Klapka"][0].location += Vector((0, 0, -25))
render("25-klapka-zdjeta.png", ["Skorupa", "Dno", "Klapka", "Styki", "Baterie"], (cx + 110, -120, -170), (cx, YC, -8), lens=55)
GROUPS["Klapka"][0].location -= Vector((0, 0, -25))

# pozycje druku
DR = {o.name: o for o in GROUPS.get("Druk", [])}
render("26-druk-skorupa.png", [], (cx + 160, -150, 140), (cx, YC, 18), lens=60, names=["druk_skorupa"])
render("27-druk-dno-klapka.png", [], (cx + 100, -140, 160), (cx, YC, 4), lens=55, names=["druk_dno"])
caps_print = [n for n in DR if n.startswith(("druk_Kapsel", "druk_Znak", "druk_podpora"))]
render("28-druk-kapsle.png", [], (75, -45, 50), (0, 21, 5), lens=58, names=caps_print)
render("29-druk-listwa.png", [], (cx + 80, -60, 90), (cx, YC, 1), lens=60, names=["druk_listwa"])

for ob in bpy.data.objects:
    if ob.type == "MESH":
        ob.hide_render = ob.get("grupa") in ("Druk", "ref", "tmp")
        ob.hide_viewport = ob.get("grupa") in ("Druk", "ref", "tmp")
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
print("GOTOWE")
