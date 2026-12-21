"""Film „ewolucja obudowy”: wersja prostokątna i kliny 1-7, 1080 x 1920 px.

Modele pochodzą z historii gita (wersje 0-3 usunięto z drzewa w 81e6463), więc skrypt
potrzebuje pełnej historii repozytorium. Uruchomienie z katalogu głównego:

    BL=/Applications/Blender.app/Contents/MacOS/Blender
    $BL -b --factory-startup --python tools/enclosure/film_evolution.py -- scena
    $BL -b --factory-startup --python tools/enclosure/film_evolution.py -- render KATALOG_KLATEK [k/n]
    $BL -b --factory-startup --python tools/enclosure/film_evolution.py -- film KATALOG_KLATEK

„scena” zapisuje plik .blend, „render” liczy klatki PNG (przerwany można wznowić),
k/n to k-ta z n części klatek, do liczenia równolegle w osobnych procesach.
„film” skleja klatki w MP4 (opcjonalnie pod inną ścieżkę), „szkic KATALOG [procent]” liczy wszystkie klatki w zmniejszonej skali (domyślnie 50 %). „podglad KATALOG N,N,...” liczy pojedyncze klatki w połowie skali.
"""
import math
import pathlib
import shutil
import subprocess
import sys
import tempfile

import bpy
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "ewolucja-obudowy"
BLEND = OUT / "ewolucja-obudowy.blend"
MP4 = OUT / "ewolucja-obudowy.mp4"

OLD = "81e6463~1"  # ostatni commit przed usunięciem starszych iteracji
VERSIONS = [  # (nazwa, rewizja, ścieżka, czas na ekranie w s)
    ("0 prostokątna", OLD, "docs/obudowa/obudowa.blend", 1.0),
    ("klin 1 trapez", "97d3377", "docs/obudowa-klin/obudowa-klin.blend", 0.9),
    ("klin 1", OLD, "docs/obudowa-klin/obudowa-klin.blend", 0.9),
    ("klin 2", OLD, "docs/obudowa-klin-2/obudowa-klin.blend", 0.9),
    ("klin 3", OLD, "docs/obudowa-klin-3/obudowa-klin-3.blend", 0.9),
    ("klin 4", "HEAD", "docs/obudowa-klin-4/obudowa-klin-4.blend", 0.9),
    ("klin 5", "HEAD", "docs/obudowa-klin-5/obudowa-klin-5.blend", 0.9),
    ("klin 6", "HEAD", "docs/obudowa-klin-6/obudowa-klin-6.blend", 0.9),
    ("klin 7", "HEAD", "docs/obudowa-klin-7/obudowa-klin-7.blend", 2.6),
]
FPS = 60
HOLD = 0.5           # bezruch kamery na ostatnim ujęciu [s]
ELEV_START = 20.0    # wysokość kamery nad horyzontem na początku [st.]
ELEV_END = 32.0      # i na końcu: od ok. 30 st. czytelne są znaki na przyciskach klina 7
ELEV_TOP = 50.0      # wysokość w szczycie łuku [st.]
AZ_EAST, AZ_WEST = 58.0, -50.0  # azymut względem frontu: wschód = prawy bok, zachód = lewy
# Wysokość punktu, na który patrzy kamera [mm]: przy widoku z boku (7 st.) połowa wysokości klinów,
# im wyżej kamera, tym niżej, bo środek sylwetki przesuwa się w stronę pochyłego frontu.
TARGET_Z, TARGET_DROP = 23.0, 0.372  # mm, mm na stopień
CAM_DIST, LENS = 290.0, 85.0
BG = (0.62, 0.41, 0.25)  # kolor tła (liniowo)
SAMPLES = 64
# Kolekcje z zewnętrzną powłoką obudowy; tylko one biorą udział w morfingu
SHELL = {"Przod", "Tyl", "Korpus", "Pokrywa", "Skorupa", "Dno", "Klapka", "Kapsle", "Znaki"}
# Przejście między wersjami [klatki]: kurczenie, morfing w połowie drogi, wzrost z przestrzeleniem
SHRINK, MORPH, GROW = 15, 10, 20
BUDDING = 2         # pączkowanie tylko w pierwszych przejściach; dalej kliny są podobne i kurczenie
                    # utrudniałoby zauważenie różnic, więc tam jest zwykły przeskok
S_MIN = 0.70        # najmniejsza skala, przy której następuje podmiana
MORPH_MID = 0.5     # jaką część drogi ku drugiej wersji pokonują punkty w chwili podmiany
BACK = 2.0          # siła przestrzelenia przy wzroście (ok. 5 % ponad docelowy rozmiar)
PANEL_GRAY = (0.28, 0.30, 0.33)  # przedni panel i klapki baterii w wersjach 0-6...
BODY_WHITE = (0.90, 0.89, 0.84)  # ...w filmie dostają kolor korpusu


def make_material(name, color, rough, coat=0.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    mat.diffuse_color = color
    return mat


def material_for(ob):
    """Kolory z modeli źródłowych; jeden materiał na kolor zamiast jednego na obiekt."""
    if ob.name.startswith("OLED"):
        return make_material("OLED", (0.006, 0.007, 0.010, 1), 0.12)
    c = tuple(round(x, 3) for x in ob.color)
    if all(abs(a - b) < 0.005 for a, b in zip(c, PANEL_GRAY)):
        c = (*BODY_WHITE, 1.0)
    return make_material("kolor_%02x%02x%02x" % tuple(int(x * 255) for x in c[:3]), c, 0.45)


def load_version(name, rev, path, tmp):
    """Wczytuje złożony model i łączy go w jeden obiekt: środek w osi Z, spód na z = 0."""
    src = pathlib.Path(tmp) / (name.replace(" ", "_") + ".blend")
    src.write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", f"{rev}:{path}"],
                                   check=True, capture_output=True).stdout)
    with bpy.data.libraries.load(str(src)) as (a, b):
        b.objects = a.objects
        b.collections = a.collections
    groups = {ob.name: {c.name for c in ob.users_collection} for ob in b.objects if ob}
    for c in b.collections:
        bpy.data.collections.remove(c)
    obs = []
    for ob in b.objects:
        # pomijamy kopie w pozycji druku i bryły pomocnicze
        if ob.type != "MESH" or ob.hide_render:
            bpy.data.objects.remove(ob)
            continue
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)
    bpy.context.view_layer.update()
    print(name, "powłoka:", sorted(o.name for o in obs if groups[o.name] & SHELL), flush=True)
    for ob in obs:
        shell = bool(groups[ob.name] & SHELL)
        attr = ob.data.attributes.new("powloka", "BOOLEAN", "POINT")
        attr.data.foreach_set("value", [shell] * len(ob.data.vertices))
        mat = material_for(ob)
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        ob.data.transform(ob.matrix_world)
        ob.matrix_world.identity()
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs,
                                   selected_editable_objects=obs):
        bpy.ops.object.join()
    ob = obs[0]
    ob.name = ob.data.name = name
    co = [v.co for v in ob.data.vertices]
    lo = Vector([min(c[i] for c in co) for i in range(3)])
    hi = Vector([max(c[i] for c in co) for i in range(3)])
    for v in ob.data.vertices:
        v.co -= Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    ob.data.update()
    print(f"{name}: {hi.x - lo.x:.1f} x {hi.y - lo.y:.1f} x {hi.z - lo.z:.1f} mm, "
          f"{len(ob.data.polygons)} ścian", flush=True)
    return ob


def fcurves(ob):
    for layer in ob.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves


def key(ob, path, frame, interp, easing="AUTO"):
    """Klucz bieżącej wartości; interp i easing dotyczą odcinka od tego klucza do następnego."""
    ob.keyframe_insert(path, frame=frame)
    for fc in fcurves(ob):
        if fc.data_path == path:
            for k in fc.keyframe_points:
                if k.co.x == frame:
                    k.interpolation, k.easing, k.back = interp, easing, BACK


def morph_group():
    """Lekki morfing bez wspólnej topologii: każdy punkt przesuwa się w stronę najbliższego punktu
    powierzchni poprzedniej lub następnej wersji, o podany ułamek drogi."""
    g = bpy.data.node_groups.new("morfing", "GeometryNodeTree")
    g.is_modifier = True
    io = g.interface
    io.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    io.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    for name in ("poprzednia", "nastepna"):
        io.new_socket(name, in_out="INPUT", socket_type="NodeSocketObject")
    for name in ("ku_poprzedniej", "ku_nastepnej"):
        sock = io.new_socket(name, in_out="INPUT", socket_type="NodeSocketFloat")
        sock.min_value, sock.max_value = 0.0, 1.0
    n, link = g.nodes.new, g.links.new
    gi, go, pos, setp = (n("NodeGroupInput"), n("NodeGroupOutput"), n("GeometryNodeInputPosition"),
                         n("GeometryNodeSetPosition"))

    def shell_attr():
        a = n("GeometryNodeInputNamedAttribute")
        a.data_type = "BOOLEAN"
        a.inputs["Name"].default_value = "powloka"
        return a

    def inverted(a):
        no = n("FunctionNodeBooleanMath")
        no.operation = "NOT"
        link(a.outputs["Attribute"], no.inputs[0])
        return no

    offsets = []
    for obj_in, fac_in in (("poprzednia", "ku_poprzedniej"), ("nastepna", "ku_nastepnej")):
        info, prox = n("GeometryNodeObjectInfo"), n("GeometryNodeProximity")
        info.transform_space = "ORIGINAL"  # wszystkie wersje mają ten sam początek układu
        prox.target_element = "FACES"
        sub, scale = n("ShaderNodeVectorMath"), n("ShaderNodeVectorMath")
        sub.operation, scale.operation = "SUBTRACT", "SCALE"
        link(gi.outputs[obj_in], info.inputs["Object"])
        inner = n("GeometryNodeDeleteGeometry")  # rzut tylko na zewnętrzną powłokę drugiej wersji
        link(info.outputs["Geometry"], inner.inputs["Geometry"])
        link(inverted(shell_attr()).outputs[0], inner.inputs["Selection"])
        link(inner.outputs[0], prox.inputs["Geometry"])
        link(prox.outputs["Position"], sub.inputs[0])
        link(pos.outputs["Position"], sub.inputs[1])
        link(sub.outputs[0], scale.inputs[0])
        link(gi.outputs[fac_in], scale.inputs["Scale"])
        offsets.append(scale)
    add = n("ShaderNodeVectorMath")
    add.operation = "ADD"
    link(offsets[0].outputs[0], add.inputs[0])
    link(offsets[1].outputs[0], add.inputs[1])
    # Przesunięcie liczy się dla powłoki; każdy punkt wnętrza (wyświetlacz, płytki) bierze przesunięcie
    # najbliższego punktu powłoki, więc jedzie razem z nią i nie przebija na zewnątrz.
    store = n("GeometryNodeStoreNamedAttribute")
    store.data_type, store.domain = "FLOAT_VECTOR", "POINT"
    store.inputs["Name"].default_value = "przesuniecie"
    link(gi.outputs["Geometry"], store.inputs["Geometry"])
    link(add.outputs[0], store.inputs["Value"])
    shell_only = n("GeometryNodeDeleteGeometry")
    link(store.outputs[0], shell_only.inputs["Geometry"])
    link(inverted(shell_attr()).outputs[0], shell_only.inputs["Selection"])
    nearest = n("GeometryNodeSampleNearest")
    link(shell_only.outputs[0], nearest.inputs["Geometry"])
    link(pos.outputs["Position"], nearest.inputs["Sample Position"])
    offset_attr = n("GeometryNodeInputNamedAttribute")
    offset_attr.data_type = "FLOAT_VECTOR"
    offset_attr.inputs["Name"].default_value = "przesuniecie"
    sample = n("GeometryNodeSampleIndex")
    sample.data_type, sample.domain = "FLOAT_VECTOR", "POINT"
    link(shell_only.outputs[0], sample.inputs["Geometry"])
    link(offset_attr.outputs["Attribute"], sample.inputs["Value"])
    link(nearest.outputs["Index"], sample.inputs["Index"])
    link(gi.outputs["Geometry"], setp.inputs["Geometry"])
    link(sample.outputs["Value"], setp.inputs["Offset"])
    link(setp.outputs[0], go.inputs["Geometry"])
    return g, {s.name: s.identifier for s in io.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}


def animate_versions(objs):
    """Pierwsze BUDDING przejść to pączkowanie: wersja kurczy się i upodabnia do następnej,
    w najmniejszym punkcie zostaje podmieniona, a następna rośnie z lekkim przestrzeleniem
    i wraca do własnego kształtu. Pozostałe przejścia to twardy przeskok."""
    group, sock = morph_group()
    # morfing patrzy na kopie bez modyfikatora, inaczej sąsiednie wersje zależałyby od siebie w kółko
    bases = bpy.data.collections.new("bazy morfingu")
    bpy.context.scene.collection.children.link(bases)
    base = []
    for ob in objs[:BUDDING + 1]:
        b = bpy.data.objects.new("baza " + ob.name, ob.data)
        bases.objects.link(b)
        b.hide_render = b.hide_viewport = True
        base.append(b)

    starts, f = [], 1
    for _, _, _, sec in VERSIONS:
        starts.append(f)
        f += round(sec * FPS)
    total = f - 1
    for i, (ob, (name, *_)) in enumerate(zip(objs, VERSIONS)):
        f, end = starts[i], (starts[i + 1] if i + 1 < len(objs) else None)
        for prop in ("hide_render", "hide_viewport"):
            if f > 1:
                setattr(ob, prop, True)
                key(ob, prop, 1, "CONSTANT")
            setattr(ob, prop, False)
            key(ob, prop, f, "CONSTANT")
            if end:
                setattr(ob, prop, True)
                key(ob, prop, end, "CONSTANT")
        bud_in, bud_out = 0 < i <= BUDDING, bool(end) and i < BUDDING
        if not (bud_in or bud_out):
            bpy.context.scene.timeline_markers.new(name, frame=f)
            continue
        mod = ob.modifiers.new("morfing", "NODES")
        mod.node_group = group
        inp = mod.properties.inputs  # Blender 5.2: wejścia modyfikatora jako mod.properties.inputs.<id>.value

        def put(name, value):
            getattr(inp, sock[name]).value = value

        if bud_in:
            put("poprzednia", base[i - 1])
        if bud_out:
            put("nastepna", base[i + 1])
        to_prev = f'modifiers["morfing"].properties.inputs.{sock["ku_poprzedniej"]}.value'
        to_next = f'modifiers["morfing"].properties.inputs.{sock["ku_nastepnej"]}.value'
        if bud_in:  # wejście: rośnie z S_MIN, zaczyna w połowie drogi od poprzedniej wersji
            ob.scale = (S_MIN,) * 3
            key(ob, "scale", f, "BACK", "EASE_OUT")
            ob.scale = (1,) * 3
            key(ob, "scale", f + GROW, "LINEAR")
            put("ku_poprzedniej", MORPH_MID)
            key(ob, to_prev, f, "SINE", "EASE_OUT")
            put("ku_poprzedniej", 0.0)
            key(ob, to_prev, f + MORPH, "LINEAR")
        if bud_out:  # wyjście: kurczy się do S_MIN i dochodzi do połowy drogi ku następnej wersji
            ob.scale = (1,) * 3
            key(ob, "scale", end - SHRINK, "CUBIC", "EASE_IN")
            ob.scale = (S_MIN,) * 3
            key(ob, "scale", end - 1, "LINEAR")
            put("ku_nastepnej", 0.0)
            key(ob, to_next, end - MORPH, "QUAD", "EASE_IN")
            put("ku_nastepnej", MORPH_MID)
            key(ob, to_next, end - 1, "LINEAR")
        ob.scale = (1,) * 3
        bpy.context.scene.timeline_markers.new(name, frame=f)
    return total


def build_camera(total):
    """Kamera na ramieniu: empty w środku kadru, obracany azymutem i wysokością jak słońce."""
    scene = bpy.context.scene
    rig = bpy.data.objects.new("slonce", None)
    rig.empty_display_size = 20
    rig.location = (0, 0, TARGET_Z)
    scene.collection.objects.link(rig)
    cam_data = bpy.data.cameras.new("kamera")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.lens = LENS
    cam_data.clip_start, cam_data.clip_end = 10, 10000
    cam = bpy.data.objects.new("kamera", cam_data)
    scene.collection.objects.link(cam)
    cam.parent = rig
    cam.location = (0, -CAM_DIST, 0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    scene.camera = cam

    # „dzien” 0 → 1 to jedyny animowany parametr; azymut i wysokość wynikają z niego
    rig["dzien"] = 0.0
    rig.keyframe_insert('["dzien"]', frame=1)
    rig["dzien"] = 1.0
    rig.keyframe_insert('["dzien"]', frame=total - round(HOLD * FPS))
    fc = rig.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0]
    a, b = fc.keyframe_points
    span = b.co.x - a.co.x
    for k in (a, b):
        k.interpolation = "BEZIER"
        k.handle_left_type = k.handle_right_type = "FREE"
    a.handle_right = (a.co.x + span * 0.42, 0.0)  # ease-in-out: start i koniec z zerową prędkością
    b.handle_left = (b.co.x - span * 0.42, 1.0)
    base = f"({ELEV_START}+{ELEV_END - ELEV_START}*t)"
    elev = f"({base}+({ELEV_TOP}-{base})*sin(pi*t))"  # dokładnie ELEV_TOP w połowie ruchu
    for prop, idx, expr in (
            ("rotation_euler", 0, f"radians(-{elev})"),
            ("rotation_euler", 2, f"radians({AZ_EAST}+{AZ_WEST - AZ_EAST}*t)"),
            ("location", 2, f"{TARGET_Z}-{TARGET_DROP}*({elev}-7)")):
        d = rig.driver_add(prop, idx).driver
        d.type = "SCRIPTED"
        v = d.variables.new()
        v.name = "t"
        v.targets[0].id = rig
        v.targets[0].data_path = '["dzien"]'
        d.expression = expr


def build_stage():
    """Podłoga przechodząca płynnie w tło, bez widocznej linii horyzontu, i trzy miękkie lampy."""
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=6000, fill_type="NGON")
    floor = bpy.context.object
    floor.name = "podloga"
    mat = bpy.data.materials.new("podloga")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    geo, length, ramp = n("ShaderNodeNewGeometry"), n("ShaderNodeVectorMath"), n("ShaderNodeMapRange")
    diff, emi, mix, out = (n("ShaderNodeBsdfDiffuse"), n("ShaderNodeEmission"), n("ShaderNodeMixShader"),
                           n("ShaderNodeOutputMaterial"))
    length.operation = "LENGTH"
    ramp.interpolation_type = "SMOOTHERSTEP"
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 60, 420
    diff.inputs["Color"].default_value = (*BG, 1)
    emi.inputs["Color"].default_value = (*BG, 1)
    nt.links.new(geo.outputs["Position"], length.inputs[0])
    nt.links.new(length.outputs["Value"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], mix.inputs[0])
    nt.links.new(diff.outputs[0], mix.inputs[1])
    nt.links.new(emi.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    floor.data.materials.append(mat)

    world = bpy.data.worlds.new("tlo")
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Color"].default_value = (0.80, 0.82, 0.86, 1)
    bg.inputs["Strength"].default_value = 0.46
    cam_bg = nt.nodes.new("ShaderNodeBackground")
    cam_bg.inputs["Color"].default_value = (*BG, 1)
    lp, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(bg.outputs[0], mx.inputs[1])
    nt.links.new(cam_bg.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs["Surface"])
    scene.world = world

    def area(name, loc, size, power, color):
        data = bpy.data.lights.new(name, "AREA")
        data.shape, data.size, data.energy, data.color = "DISK", size, power, color
        ob = bpy.data.objects.new(name, data)
        ob.location = loc
        ob.rotation_euler = (Vector((0, 0, 20)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        ob.visible_camera = False
        scene.collection.objects.link(ob)

    area("glowne", (-260, -330, 420), 260, 2.25e6, (1.0, 0.95, 0.88))
    area("wypelnienie", (420, -260, 200), 320, 0.66e6, (0.88, 0.94, 1.0))
    area("kontra", (120, 420, 300), 240, 0.95e6, (1.0, 0.97, 0.93))


def setup_render(scene):
    # EEVEE, bo Cycles na GPU (Metal) zawiesza się na maszynie wirtualnej, a na CPU liczy godzinami
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = SAMPLES
    scene.eevee.use_raytracing = True
    scene.eevee.use_shadows = True
    scene.eevee.shadow_ray_count = 2
    scene.eevee.shadow_step_count = 8
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.image_settings.file_format = "PNG"


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    setup_render(scene)
    with tempfile.TemporaryDirectory() as tmp:
        objs = [load_version(n, r, p, tmp) for n, r, p, _ in VERSIONS]
    total = animate_versions(objs)
    scene.frame_start, scene.frame_end = 1, total
    build_camera(total)
    build_stage()
    scene.frame_set(1)
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True, relative_remap=False)
    print(f"Scena: {BLEND}, {total} klatek, {total / FPS:.2f} s")


def open_scene():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    return bpy.context.scene


def render(frames_dir, frames=None, percent=100, part=(1, 1)):
    scene = open_scene()
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_percentage = percent
    k, n = part
    total = scene.frame_end
    for f in frames or range(1 + total * (k - 1) // n, 1 + total * k // n):
        path = frames_dir / f"{f:04d}.png"
        if path.exists() and not frames:
            continue
        # końcowy bezruch: kamera stoi, więc klatki są kopią pierwszej z nich
        still = frames_dir / f"{total - round(HOLD * FPS):04d}.png"
        if not frames and f > total - round(HOLD * FPS) and still.exists():
            shutil.copyfile(still, path)
            continue
        scene.frame_set(f)
        # zapis pod nazwą tymczasową: przerwany render nie zostawia uciętej klatki
        unfinished = frames_dir / f"part_{f:04d}.png"
        scene.render.filepath = str(unfinished)
        bpy.ops.render.render(write_still=True)
        unfinished.rename(path)
        print("KLATKA", f, flush=True)


def encode(frames_dir, mp4=MP4):
    files = sorted(p.name for p in frames_dir.glob("[0-9]*.png"))
    expected = sum(round(v[3] * FPS) for v in VERSIONS)
    if len(files) != expected:
        sys.exit(f"Jest {len(files)} klatek, potrzeba {expected}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    ed = scene.sequence_editor_create()
    strip = ed.strips.new_image("klatki", str(frames_dir / files[0]), channel=1, frame_start=1)
    for name in files[1:]:
        strip.elements.append(name)
    scene.frame_start, scene.frame_end = 1, len(files)
    r = scene.render
    size = bpy.data.images.load(str(frames_dir / files[0])).size  # szkic ma połowę rozdzielczości
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = size[0], size[1], 100, FPS
    scene.view_settings.view_transform = "Standard"
    r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "PERC_LOSSLESS"
    r.ffmpeg.ffmpeg_preset = "BEST"
    r.ffmpeg.gopsize = FPS // 2
    r.ffmpeg.audio_codec = "NONE"
    r.filepath = str(mp4)
    r.use_file_extension = False
    bpy.ops.render.render(animation=True)
    print(f"Film: {mp4}")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if args[0] == "scena":
        build()
    elif args[0] == "render":
        part = tuple(int(x) for x in args[2].split("/")) if len(args) > 2 else (1, 1)
        render(pathlib.Path(args[1]).resolve(), part=part)
    elif args[0] == "podglad":
        render(pathlib.Path(args[1]).resolve(), [int(x) for x in args[2].split(",")], 50)
    elif args[0] == "szkic":
        render(pathlib.Path(args[1]).resolve(), percent=int(args[2]) if len(args) > 2 else 50)
    elif args[0] == "film":
        encode(pathlib.Path(args[1]).resolve(), pathlib.Path(args[2]).resolve() if len(args) > 2 else MP4)
    else:
        sys.exit(__doc__)
