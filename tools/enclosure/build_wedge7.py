"""Obudowa minutnika, wariant "klin 7": jednoczęściowa skorupa i płyta dna na 4 wkręty.

Uruchomienie (bez okna):
    /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/enclosure/build_wedge7.py
    ... --python tools/enclosure/build_wedge7.py -- --norender        (bez renderów)

Wejście: docs/pcb-klin3/pcb-layout.json. Wyjście: docs/obudowa-klin-7/. Bryła C, przekrój i układ wnętrza jak w klinie 6
(wedge6_geom, wedge5_solver). Opis zmian i powody: docs/obudowa-klin-7/README.md.

Podział: skorupa (góra, front, tył i oba boki w jednym kawałku) kończy się poziomo na z = Z_SPLIT, gdzie zaokrąglenie
podstawy ma już nachylenie ok. 50°. Poniżej jest płyta dna (grubość Z_SPLIT), cofnięta o REVEAL względem skorupy, z koszykiem
ogniw, gniazdami styków i otworem klapki. Dno trzymają 4 wkręty do tworzyw w słupkach skorupy.

Układ współrzędnych: X wzdłuż graniastosłupa, Y w głąb (od frontu do tyłu), Z w górę, stół na z = 0.
"""
import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpyutil as U
import wedge3_solver as S
import wedge5_solver as W
import wedge6_geom as W6
from bpyutil import (apply_matrix, box, coll, cut, cyl, cyl_bm, extrude_x_bm, finish, intersect, manifold_report,
                     rrect_bm, union, write_stl)

ROOT = Path(__file__).resolve().parents[2]
LAYOUT = ROOT / os.environ.get("TT_LAYOUT", "docs/pcb-klin3/pcb-layout.json")
OUT = ROOT / os.environ.get("TT_OUT", "docs/obudowa-klin-7")
RENDERS = OUT / "renders"
U.SOLVER = os.environ.get("TT_SOLVER", "MANIFOLD")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

# ---------------------------------------------------------------- parametry (jak klin 6, zmiany opisane)
layout = json.loads(LAYOUT.read_text())
BW, BH, BT = (layout["board"][k] for k in ("width", "height", "thickness"))
HOLES = [(h["x"], h["y"], h["diameter"]) for h in layout["mounting_holes"]]
DM = layout["display_module"]
BBL = layout["button_board"]
HEIGHT_OVERRIDE = S.HEIGHT_OVERRIDE
REAR = {k: p for k, p in layout["parts"].items() if p["side"] == "bottom" and p["body"] is not None and
        HEIGHT_OVERRIDE.get(k, p["height_above_board"]) > 0}

THETA = S.THETA
WALL, PANEL, T_TOP = S.WALL, S.PANEL, S.T_TOP
WE = 3.0
INSET_IN = (WALL, WALL, PANEL)
D_B = WALL + S.D_JOINT
CLR = 0.15                                    # luz pasowań (klin 6: 0,3 przy kapslach)

# podział i płyta dna
Z_SPLIT = 3.0                                 # płaszczyzna podziału = grubość płyty dna; nachylenie skorupy tu ok. 50°
REVEAL = 0.6                                  # szczelina cienia: dno cofnięte (po normalnej) względem skorupy
FOOT_CH = 0.6                                 # fazka 45° dolnej krawędzi dna (także przeciw „stopie słonia”)

# płytka przycisków i kapsle
BZ_CEIL = 7.4                                 # klin 6: 6,8; płytka o 0,6 niżej, kołnierz kapsla 1,2 zamiast 0,6
BB_W, BB_D = BBL["width"], BBL["depth"]
BTN_X = {b["label"]: b["x"] for b in BBL["buttons"]}
BTN_SCREW = tuple((h["x"], h["y"]) for h in BBL["mounting_holes"])
BTN_LABEL = {"minus": "-", "run": "run", "plus": "+"}
BB_EXTRA = 2.0                                # TT-BTN jest o 2 mm dłuższa z każdej strony (54 mm): miejsce zostawione
PILL_L, PILL_W = 14.0, 9.5                    # „run”: wierzch na krzywiźnie góry jak „+” i „−” (bez wgłębienia wokół)
CAP_R, CAP_FLANGE_R = 4.8, 5.9
PANEL_HOLE_R = CAP_R + CLR
FLANGE_T = 1.2
SW_BODY, SW_COLLAR, SW_TOP, PLUNGER = 4.3, 5.5, 7.3, 3.8
CAP_BOT = SW_COLLAR + 0.3
SOCK, SOCK_RIB_W, SOCK_GRIP = PLUNGER + 0.2, 0.6, 3.5
KEY_W, KEY_D, KEY_SKIN = 1.2, 0.8, 1.6        # blokada obrotu: żeberko kapsla w rowku otworu, rowek zamknięty 1,6 pod powierzchnią
SYM_D = 0.6                                   # głębokość znaków (stała, po normalnej do powierzchni kapsla)
POST_R, POST_PILOT_R = 2.0, 0.85              # słupki płytki przycisków (wkręty M2 x 6 jak w klinie 6)
FR_T = 3.0                                    # listwa nośna pod płytką przycisków
FR_SCREW = ((14.0, 22.8), (60.1, 22.8), (13.7, 44.2), (62.1, 44.2))   # wkręty listwy (świat x, y): obok modułu, poza zaczepami płytki głównej
LUG_DROP, FR_LUG_T = 2.6, 3.0                # ucha listwy 2,6 mm poniżej jej górnej powierzchni (dłuższy słupek nad uchem)
FR_BOSS_R, ST_PILOT_R, ST_CLR_R = 2.5, 0.9, 1.25   # wkręty do tworzyw ST2,2: otwór pilotowy Ø1,8, przelotowy Ø2,5

MODULE_W, MODULE_T = S.MODULE_W, S.MODULE_T
MOD_L, MOD_PIN_END = DM["outline"][0], DM["pin_to_end"]
GLASS_W, GLASS_H = DM["glass"]
WIRE_H = 2.0                                  # rezerwa na przewody za modułem OLED (solver: 3,0); z montażu klina 6 wystarcza 1..2 mm

# ogniwa i styki (bez zmian względem klina 6)
CELL_D, CELL_L, NUB_R, NUB_H = 10.5, 44.5, 1.9, 0.8
PL_T = 0.4
SGL_W, SGL_H = 9.9, 9.1
SGL_TAB_W, SGL_TAB_L = 2.0, 7.0
DUAL_W, DUAL_H = 20.1, 9.1
DUAL_TAB_W, DUAL_TAB_L = 3.0, 6.0
CONTACT_PITCH = W.CONTACT_PITCH
BTN_H, BTN_R = 1.5 - PL_T, 3.0
SPR_R, SPR_MARGIN = 3.0, 1.0
SPR_FREE, SPR_MIN = 8.0, 3.0
SPR_AT_MAX = 4.0
L_CONT = CELL_L + BTN_H + SPR_AT_MAX
CW_BACK, CW_SLOT, CW_LIP = 1.0, 0.9, 0.9
CW_GRIP, CW_CLR = 0.8, 0.25
# Koszyk (ogniwa, gniazda styków, strop) podniesiony o BASKET_RAISE względem solvera (oś z 7,4 była dobrana pod mały język
# klapki 0,8 mm z klina 5): szczeliny styków zaczynają się na z 3,45, więc pod lewą ścianką gniazd mieści się kieszeń
# języka 1,2 mm (do z 2,8) z 0,65 mm materiału nad nią.
BASKET_RAISE = 0.6
Z_AX = W.Z_AXIS + BASKET_RAISE

SPK_D, SPK_H, SPK_FR, SPK_POCKET = 26.5, 9.0, 4.0, 27.0
SPK_ZONE, RING_L, RING_T = 11.2, 5.5, 1.9

LATCH_ZONE = 4.5                              # klin 6: strefa zatrzasków; zostaje (prawy koniec: wkręt klapki)
UA = WE + SPK_ZONE + CW_BACK + PL_T
UB = UA + L_CONT
L = UB + PL_T + CW_BACK + LATCH_ZONE + WE
XC = L / 2
CUT_PLANES = []

# ---------------------------------------------------------------- przekrój (solver)
S.GRID = 0.5
SOL = W.solve(str(LAYOUT))
if SOL is None:
    raise SystemExit("brak rozwiązania przekroju")
SIDE_LEN, B_YC, SM, FLIP, SB_FAR = SOL["side"], SOL["yc"], SOL["sm"], SOL["flip"], SOL["sb_far"]
# Koszyk (ogniwa, klapka, strop) przesunięty do tyłu względem rozwiązania solvera: przednia ścianka koszyka (1 mm, na półce
# przylgi klapki) musi mieścić się w pionowym rzucie otworu skorupy na z = Z_SPLIT (krawędź ok. y 9,8). Bez przesunięcia
# zostawał z niej pasek 0,34 mm, wiszący 0,15..0,25 mm nad płytą.
BASKET_SHIFT = 0.75
CELLS = W.tubes(B_YC + BASKET_SHIFT, Z_AX)
PR = S.profile(SIDE_LEN)
if abs(SIDE_LEN - W6.SIDE) > 0.05 or abs(L - W6.LEN) > 0.05:
    raise SystemExit(f"bryła C liczona dla boku {W6.SIDE} i długości {W6.LEN}, a układ daje {SIDE_LEN:.2f} x {L:.2f}")
B, H = SIDE_LEN, PR["H"]
Z_TOP = W6.z_top()
Z_CEIL = Z_TOP - T_TOP
INNER_FULL = W6.section(INSET_IN)
YC = B / 2
ZB = Z_CEIL - BZ_CEIL
BZ_TOP = T_TOP + BZ_CEIL

th = math.radians(THETA)
sin_t, cos_t = math.sin(th), math.cos(th)
NF, NB, UBK = (-sin_t, cos_t), (sin_t, cos_t), (cos_t, -sin_t)
X_R = XC + BW / 2


def pt_slope(s, d):
    return (s * cos_t + d * sin_t, s * sin_t - d * cos_t)


def pt_back(s, d):
    return (YC + s * UBK[0] - d * NB[0], H + s * UBK[1] - d * NB[1])


def incircle(poly):
    n = len(poly)

    def dist(p):
        d = 1e9
        for i in range(n):
            (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
            d = min(d, ((x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0)) / math.hypot(x1 - x0, y1 - y0))
        return d
    cx, cy = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n
    best, step = (cx, cy, dist((cx, cy))), 4.0
    for _ in range(60):
        for dx in (-step, 0, step):
            for dy in (-step, 0, step):
                q = (cx + dx, cy + dy)
                d = dist(q)
                if d > best[2]:
                    best = (q[0], q[1], d)
        cx, cy = best[0], best[1]
        step *= 0.85
    return best


SPK_CY, SPK_CZ, SPK_FIT = incircle(INNER_FULL)

M_DISP = Matrix(((1, 0, 0, XC), (0, cos_t, -sin_t, pt_slope(SM, PANEL)[0]), (0, sin_t, cos_t, pt_slope(SM, PANEL)[1]), (0, 0, 0, 1)))
_o = pt_back(SB_FAR, D_B)
M_BACK = Matrix(((-1, 0, 0, X_R), (0, -UBK[0], NB[0], _o[0]), (0, -UBK[1], NB[1], _o[1]), (0, 0, 0, 1)))
M_FLIP = Matrix.Translation((BW / 2, BH / 2, 0)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((-BW / 2, -BH / 2, 0))
M_BOARD = M_BACK @ (M_FLIP if FLIP else Matrix.Identity(4))
M_BTN = Matrix.Translation((XC - BB_W / 2, YC - BB_D / 2, ZB))
M_BTN_INV = M_BTN.inverted()
R_WIN = (GLASS_H + 0.6) / 2 - 0.005


def to_world(ob, M):
    apply_matrix(ob, M)
    return ob


def board_pt(y, z):
    """Punkt (y, z) świata dla współrzędnych płytki głównej (y wzdłuż skosu od dolnej krawędzi, z od strony lutowania)."""
    p = M_BOARD @ Vector((0.0, y, z))
    return (p.y, p.z)


# ---------------------------------------------------------------- scena
scene = U.init_scene()
C_SHELL = (0.93, 0.93, 0.91, 1)            # biały: skorupa, dno, klapka, kapsle +/-
C_BODY = C_SHELL
C_DARK = (0.22, 0.24, 0.27, 1)
C_HATCH = (0.93, 0.93, 0.91, 1)
C_SYM = (0.05, 0.05, 0.06, 1)               # czarne ikony na wszystkich kapslach
C_FRAME = (0.80, 0.30, 0.30, 1)
T = (1, 1, 1, 1)


def chk(label, ob):
    if os.environ.get("TT_DEBUG"):
        print(f"  [{label}] {ob.name}: nie-rozmaitościowe {manifold_report(ob)[0]}")


def tmp(name, bm):
    return finish(name, bm, "tmp", T)


def regroup(ob, group, color, name=None):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll(group).objects.link(ob)
    ob["grupa"] = group
    ob.color = color
    if name:
        ob.name = name
    return ob


def xcyl(name, y, z, x0, x1, r, seg=32):
    return cyl(name, y, z, x0, x1, r, seg=seg, axis="X")


def boxuv(name, u0, u1, v0, v1, z0, z1, group="tmp", color=T):
    return box(name, u0, v0, z0, u1, v1, z1, group, color)


def prism_x(name, pts, x0, x1):
    return tmp(name, extrude_x_bm(pts, x0, x1))


def rect_yz(y0, y1, z0, z1):
    return [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]


def rings_bm(rings):
    bm = bmesh.new()
    rr = []
    for i, (x, sec) in enumerate(rings):
        if rr and abs(x - rr[-1][0]) < (1e-6 if i == len(rings) - 1 else 0.08):
            continue
        rr.append((x, [bm.verts.new((x, y, z)) for y, z in sec]))
    m = len(rr[0][1])
    for (_, a), (_, b) in zip(rr, rr[1:]):
        for i in range(m):
            bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
    bm.faces.new(rr[0][1])
    bm.faces.new(list(reversed(rr[-1][1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def skin(name, dv, x0=None, x1=None, z0=None, z1=None):
    """Bryła ograniczona powierzchnią odsuniętą o dv = (podstawa, tył, front) od zewnętrznej, przycięta do zakresów."""
    rings = W6.skin_rings(dv, L)
    sol = tmp(name, rings_bm(rings))
    if any(v is not None for v in (x0, x1, z0, z1)):
        intersect(sol, box(name + "_zakres", -5.0 if x0 is None else x0, -50.0, -50.0 if z0 is None else z0,
                           L + 5.0 if x1 is None else x1, B + 50.0, 100.0 if z1 is None else z1))
    return sol


def mirror_x(ob):
    ob.data.transform(Matrix.Translation((L, 0, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0)))
    ob.data.flip_normals()
    ob.data.update()
    return ob


def outer_solid(x0=None, x1=None, z0=None):
    return skin("obrys", (0.0, 0.0, 0.0), x0, x1, z0)


def cavity(x0=WE, x1=L - WE):
    return skin("wnetrze", INSET_IN, x0, x1, None, Z_CEIL)


def clear_solid(x0=WE + 0.3, x1=L - WE - 0.3, gap=0.3):
    """Strefa dla części dna nad płaszczyzną podziału: wnętrze skorupy z luzem gap."""
    return skin("wnetrze_luz", tuple(k + gap for k in INSET_IN), x0, x1)


# ---------------------------------------------------------------- przekroje poziome bryły (obrys dna, kołnierz)
def hline(poly, z):
    ys = []
    n = len(poly)
    for i in range(n):
        (y0, z0), (y1, z1) = poly[i], poly[(i + 1) % n]
        if (z0 - z) * (z1 - z) <= 0 and z0 != z1:
            ys.append(y0 + (y1 - y0) * (z - z0) / (z1 - z0))
    return (min(ys), max(ys)) if len(ys) >= 2 else None


def slice_ring(dv, z, n=160):
    """Obrys przekroju skóry dv płaszczyzną z (wielokąt w xy, przeciwnie do wskazówek zegara), próbkowany promieniowo."""
    us = [k * 0.02 for k in range(0, 600)] + [12.0 + k * 1.0 for k in range(int(L / 2) - 11)]
    pts_lo, pts_hi = [], []
    for u in us:
        if u > L / 2:
            break
        for x in (u, L - u):
            sec = W6.skin_section(dv, x, L)
            if sec is None:
                continue
            h = hline(sec, z)
            if h:
                pts_lo.append((x, h[0]))
                pts_hi.append((x, h[1]))
    lo = sorted(set(pts_lo))
    hi = sorted(set(pts_hi), reverse=True)
    poly = lo + hi
    return radial(poly, n)


def radial(poly, n):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    out = []
    m = len(poly)
    for k in range(n):
        a = 2 * math.pi * k / n
        dx, dy = math.cos(a), math.sin(a)
        best = None
        for i in range(m):
            (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % m]
            ex, ey = x1 - x0, y1 - y0
            den = dx * ey - dy * ex
            if abs(den) < 1e-12:
                continue
            t = ((x0 - cx) * ey - (y0 - cy) * ex) / den
            s = ((x0 - cx) * dy - (y0 - cy) * dx) / den
            if t > 0 and -1e-9 <= s <= 1 + 1e-9 and (best is None or t > best):
                best = t
        out.append((cx + dx * best, cy + dy * best))
    return out


def offset_ring(ring, d):
    """Przesunięcie zamkniętego wielokąta (przeciwnie do wskazówek) o d do środka, po normalnych punktów."""
    n = len(ring)
    out = []
    for i in range(n):
        (x0, y0), (x1, y1) = ring[i - 1], ring[(i + 1) % n]
        tx, ty = x1 - x0, y1 - y0
        ln = math.hypot(tx, ty)
        nx, ny = -ty / ln, tx / ln                 # w lewo od kierunku = do środka przy CCW
        out.append((ring[i][0] + nx * d, ring[i][1] + ny * d))
    return out


def loft_bm(levels):
    """Bryła z poziomych pierścieni [(z, [(x, y)...])] o tej samej liczbie punktów."""
    bm = bmesh.new()
    rr = [[bm.verts.new((x, y, z)) for x, y in ring] for z, ring in levels]
    m = len(rr[0])
    for a, b in zip(rr, rr[1:]):
        for i in range(m):
            bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
    bm.faces.new(list(reversed(rr[0])))
    bm.faces.new(rr[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def ring_prism(name, ring, z0, z1):
    return tmp(name, loft_bm([(z0, ring), (z1, ring)]))


# ================================================================ SKORUPA
shell = outer_solid()
cut(shell, cavity())
cut(shell, box("pod_podzialem", -5.0, -5.0, -5.0, L + 5.0, B + 5.0, Z_SPLIT))
regroup(shell, "Skorupa", C_SHELL, "Skorupa")
chk("skorupa: bryła", shell)

# okno, listewki modułu (jak w klinie 6: spasowanie wyświetlacza było idealne)
cut(shell, to_world(tmp("okno", rrect_bm(-GLASS_W / 2 - 0.3, -GLASS_H / 2 - 0.3, -0.5, GLASS_W / 2 + 0.3, GLASS_H / 2 + 0.3,
                                          PANEL + 0.6, R_WIN)), M_DISP))
for sx in (-MOD_L / 2 + 5.0, MOD_L / 2 - 5.0):
    for sy in (-1, 1):
        y0, y1 = (MODULE_W / 2 + 0.3, MODULE_W / 2 + 1.3) if sy > 0 else (-MODULE_W / 2 - 1.3, -MODULE_W / 2 - 0.3)
        union(shell, to_world(boxuv("listwa", sx - 3.0, sx + 3.0, y0, y1, -3.0, 0.3), M_DISP))
for sx in (-1, 1):
    x0, x1 = (MOD_L / 2 + 0.3, MOD_L / 2 + 1.3) if sx > 0 else (-MOD_L / 2 - 1.3, -MOD_L / 2 - 0.3)
    union(shell, to_world(boxuv("listwa", x0, x1, -3.0, 3.0, -3.0, 0.3), M_DISP))
chk("skorupa: moduł", shell)

# ---------------------------------------------------------------- płytka główna: zaczepy przy górnej krawędzi i podpórki
# Płytka leży na podpórkach (D_JOINT od ścianki), górną krawędzią wsunięta w dwa zaczepy (wsuwana w górę skosu o 2,5 mm),
# dolną krawędź dociskają do ścianki żebra płyty dna. Bez wkrętów (klin 6: wkręt M2,5 o 0,5 mm od zewnętrznej powierzchni).
HK_CLR, HK_LIP_CLR = CLR, 0.25                # luz krawędzi w zaczepie, luz nad stroną elementów (miejsce na wsunięcie pod kątem)
HK_GRIP, HK_T, HK_SIDE = 1.7, 1.2, 1.2        # zachodzenie wargi na płytkę, grubość wargi, ścianka boczna (prowadzenie w X)
HK_X = ((-HK_SIDE - HK_CLR, 4.0), (BW - 4.0, BW + HK_CLR))   # drugi zaczep bez ścianki bocznej: w X płytkę trzyma tam ucho listwy
HK_SLIDE = 2.5                                # o tyle płytkę przesuwa się w dół skosu, żeby ją wyjąć
D_IN = S.D_JOINT                              # odległość ścianki od strony lutowania (lokalne z ścianki)
for x0, x1 in HK_X:
    zl0, zl1 = -BT - HK_LIP_CLR - HK_T, -BT - HK_LIP_CLR
    parts = [box("zaczep_tyl", x0, BH - 3.0, 0.0, x1, BH + HK_CLR, D_IN + 0.6),
             box("zaczep_czolo", x0, BH + HK_CLR, zl0, x1, BH + HK_CLR + 1.2, D_IN + 0.6),
             box("zaczep_warga", x0, BH - HK_GRIP, zl0, x1, BH + HK_CLR + 0.01, zl1)]
    if x0 < 0:
        parts.append(box("zaczep_bok", x0, BH - 3.0, zl0, x0 + HK_SIDE, BH + HK_CLR + 1.2, D_IN + 0.6))
    for p_ in parts:
        union(shell, to_world(p_, M_BOARD))
for hx, hy, _ in HOLES:                       # podpórki w miejscach otworów (strefy bez miedzi, r 3,2)
    union(shell, to_world(cyl("podporka", hx, hy, 0.0, D_IN + 0.6, 2.9, seg=32), M_BOARD))
chk("skorupa: płytka główna", shell)

# ---------------------------------------------------------------- przyciski: otwory z rowkiem blokady, słupki
for k in ("minus", "plus"):
    bx = BTN_X[k]
    cut(shell, to_world(cyl("otw", bx, BB_D / 2, BZ_CEIL - 0.5, BZ_TOP + 4.0, PANEL_HOLE_R, seg=64), M_BTN))
    cut(shell, to_world(box("rowek", bx + PANEL_HOLE_R - 0.4, BB_D / 2 - KEY_W / 2 - CLR, BZ_CEIL - 0.5,
                            bx + CAP_R + KEY_D + CLR, BB_D / 2 + KEY_W / 2 + CLR, BZ_TOP - KEY_SKIN), M_BTN))
cut(shell, to_world(tmp("otw_run", rrect_bm(BTN_X["run"] - PILL_L / 2 - CLR, BB_D / 2 - PILL_W / 2 - CLR, BZ_CEIL - 0.5,
                                            BTN_X["run"] + PILL_L / 2 + CLR, BB_D / 2 + PILL_W / 2 + CLR, BZ_TOP + 4.0,
                                            PILL_W / 2 + CLR)), M_BTN))
for bx, by in BTN_SCREW:
    union(shell, to_world(cyl("slupek_b", bx, by, 0.0, BZ_CEIL + 0.6, POST_R, seg=24), M_BTN))
    cut(shell, to_world(cyl("pilot_b", bx, by, -0.1, 5.5, POST_PILOT_R, seg=20), M_BTN))
chk("skorupa: przyciski", shell)

# ---------------------------------------------------------------- słupki wkrętów listwy nośnej (przy froncie i tyle)
Z_FR_TOP = ZB - BT                            # górna powierzchnia listwy = spód płytki przycisków
SKIN_MIN = 1.2                                # najmniej materiału między dnem otworu pilotowego a zewnętrzną powierzchnią


def outer_z(y):
    """Wysokość zewnętrznej powierzchni (przekrój środkowy) nad punktem y."""
    return W6.vline(W6.section(), y)[1]


def inner_z(y):
    return W6.vline(INNER_FULL, y)[1]


FR_PILOT_TOP = {}
SKIN12 = W6.section((SKIN_MIN,) * 3)
for sx, sy in FR_SCREW:
    # dno otworu pilotowego co najmniej 1,2 mm (prostopadle) od zewnętrznej powierzchni na całym obwodzie otworu
    top = min(W6.vline(SKIN12, sy + d)[1] for d in (-ST_PILOT_R, 0.0, ST_PILOT_R)) - 0.05
    FR_PILOT_TOP[(sx, sy)] = top
    boss = cyl("slupek_listwy", sx, sy, Z_FR_TOP - LUG_DROP, inner_z(sy) + 3.0, FR_BOSS_R, seg=32)
    intersect(boss, skin("slupek_zakres", (SKIN_MIN,) * 3))
    union(shell, boss)
    cut(shell, cyl("pilot_listwy", sx, sy, Z_FR_TOP - LUG_DROP - 0.5, top, ST_PILOT_R, seg=20))
chk("skorupa: słupki listwy", shell)

# ---------------------------------------------------------------- słupki wkrętów dna (4 narożniki)
# Wkręty w środkach zaokrągleń narożników obrysu dna (okrąg dopasowany do łuku: środek (7,4; 12,7), r 5,5): 5,4 mm od
# krawędzi (klin 7 pierwotnie: 2,6 mm, wpust łba przecinał fazkę). Prawy przedni nie może tam wejść, bo stoi tam ścianka
# gniazd styków P (x do 66,6, y od 9,9); zostaje na x = CWP_X + 0,3 + 2,0 (płaski bok słupka, ścianka otworu 1,1 mm),
# w tym samym y co lewy przedni.
PS_X0, PS_Y0 = 7.4, 12.7
PS_BOSS_R, PS_TOP = 2.5, 13.0                 # słupek, otwór pilotowy do z 13 (wkręt ST2,2 x 9,5: dno 3 + 6,5 w słupku)
CWP_X = UB + PL_T + CW_BACK                   # tył prawej ścianki gniazd (płyta dna)
PS_FLAT = CWP_X + 0.3                         # płaski bok słupka przy ściance gniazd (luz 0,3)
PLATE_SCREWS = [(PS_X0, PS_Y0), (PS_X0, B - PS_Y0), (PS_FLAT + 2.0, PS_Y0), (L - PS_X0, B - PS_Y0)]


def corner_quad(sx, sy, grow=0.0):
    """Ćwiartka od osi wkrętu w stronę narożnika (grow: poszerzenie w stronę wnętrza)."""
    qx = (-5.0, sx + grow) if sx < XC else (sx - grow, L + 5.0)
    qy = (-5.0, sy + grow) if sy < YC else (sy - grow, B + 5.0)
    return qx, qy


for sx, sy in PLATE_SCREWS:
    boss = cyl("slupek_dna", sx, sy, Z_SPLIT, PS_TOP + 2.0, PS_BOSS_R, seg=32)
    # słupek odsunięty od ścianek: ćwiartka od jego osi do narożnika wypełniona, żeby słupek był wtopiony w ścianki
    qx, qy = corner_quad(sx, sy)
    union(boss, box("slupek_d_naroze", qx[0], qy[0], Z_SPLIT, qx[1], qy[1], PS_TOP + 2.0))
    if sx + PS_BOSS_R > PS_FLAT and sy < YC:  # tylko prawy przedni: obok ścianki gniazd
        intersect(boss, box("slupek_d_bok", PS_FLAT, sy - 5, Z_SPLIT - 1, L + 1, sy + 5, 21))
    intersect(boss, skin("slupek_d_zakres", (SKIN_MIN,) * 3))
    union(shell, boss)
    cut(shell, cyl("pilot_dna", sx, sy, Z_SPLIT - 0.5, PS_TOP, ST_PILOT_R, seg=20))
chk("skorupa: słupki dna", shell)

# ---------------------------------------------------------------- głośnik: pierścień (dolny klin do stołu, górna łezka otwarta) i otwory
r_o, r_i = SPK_POCKET / 2 + RING_T, SPK_POCKET / 2
s45 = math.sqrt(0.5)
outer_pts = [(SPK_CY + r_o * math.cos(a), SPK_CZ + r_o * math.sin(a))
             for a in [math.radians(-45 + 270 * k / 96) for k in range(97)]]          # od -45° przez górę do 225°
zb_ = Z_SPLIT
dz = (SPK_CZ - r_o * s45) - zb_
outer_pts += [(SPK_CY - r_o * s45 + dz, zb_), (SPK_CY + r_o * s45 - dz, zb_)]
ring = prism_x("pierscien", outer_pts, WE - 0.3, WE + RING_L)
inner_pts = [(SPK_CY + r_i * math.cos(a), SPK_CZ + r_i * math.sin(a))
             for a in [math.radians(135 + 270 * k / 96) for k in range(97)]]          # od 135° przez dół do 405°
inner_pts += [(SPK_CY, SPK_CZ + r_i / s45 + 3.0)]
cut(ring, prism_x("pierscien_w", inner_pts, WE - 1.0, WE + RING_L + 1.0))
intersect(ring, skin("pierscien_zakres", (0.3,) * 3, None, None, Z_SPLIT))
union(shell, ring)
holes = [(0.0, 0.0)]
holes += [(4.5 * math.cos(2 * math.pi * i / 8 + 0.2), 4.5 * math.sin(2 * math.pi * i / 8 + 0.2)) for i in range(8)]
holes += [(9.0 * math.cos(2 * math.pi * i / 14 + 0.07), 9.0 * math.sin(2 * math.pi * i / 14 + 0.07)) for i in range(14)]
bm = bmesh.new()
for dy, dz_ in holes:
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=1.0, radius2=1.0, depth=WE + 0.8)
    bmesh.ops.rotate(bm, verts=ret["verts"], cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"))
    bmesh.ops.translate(bm, vec=((WE + 0.3 - 0.5) / 2, SPK_CY + dy, SPK_CZ + dz_), verts=ret["verts"])
cut(shell, tmp("dzwieki", bm))
chk("skorupa: głośnik", shell)

# ================================================================ DNO: płyta z koszykiem ogniw
RING_N = 200
RING_TOP = offset_ring(slice_ring((REVEAL,) * 3, Z_SPLIT, RING_N), 0.0)
RING_FOOT = offset_ring(RING_TOP, FOOT_CH)
plate = finish("Dno", loft_bm([(0.0, RING_FOOT), (FOOT_CH, RING_TOP), (Z_SPLIT, RING_TOP)]), "Dno", C_BODY)
chk("dno: płyta", plate)

# kołnierz centrujący (pionowy, 0,15 od najwęższego miejsca otworu skorupy), tylko tam, gdzie nie ma koszyka i słupków
CAV_RING = slice_ring(INSET_IN, Z_SPLIT, RING_N)
lip = ring_prism("kolnierz", offset_ring(CAV_RING, CLR), Z_SPLIT - 0.01, Z_SPLIT + 1.5)
cut(lip, ring_prism("kolnierz_w", offset_ring(CAV_RING, CLR + 1.2), Z_SPLIT - 1.0, Z_SPLIT + 2.5))
cut(lip, box("kolnierz_srodek", WE + SPK_ZONE - 1.5, -1.0, -1.0, CWP_X + 0.5, 46.5, 10.0),
    box("kolnierz_glosnik", -1.0, SPK_CY - 11.0, -1.0, WE + RING_L + 1.0, SPK_CY + 11.0, 10.0))
for sx, sy in PLATE_SCREWS:
    cut(lip, cyl("kolnierz_slupek", sx, sy, -1.0, 10.0, PS_BOSS_R + 0.8, seg=32))
    qx, qy = corner_quad(sx, sy, 0.8)
    cut(lip, box("kolnierz_naroze", qx[0], qy[0], -1.0, qx[1], qy[1], 10.0))
    if sx + PS_BOSS_R > PS_FLAT and sy < YC:  # prawy przedni: bez okruchu kołnierza między słupkiem a wycięciem środka
        cut(lip, box("kolnierz_slupek_b", CWP_X, sy - PS_BOSS_R - 0.8, -1.0, sx, sy + PS_BOSS_R + 0.8, 10.0))
union(plate, lip)
chk("dno: kołnierz", plate)

# ---------------------------------------------------------------- gniazda styków (jak klin 6, stoją na płycie z = 3)
CY = [c[0] for c in CELLS]
PLO = Z_AX - DUAL_H / 2
DM_L, DM_P = (CY[0] + CY[1]) / 2, (CY[1] + CY[2]) / 2
PLATES = {"L": [("dual", DM_L - DUAL_W / 2, DM_L + DUAL_W / 2), ("sgl", CY[2] - SGL_W / 2, CY[2] + SGL_W / 2)],
          "P": [("sgl", CY[0] - SGL_W / 2, CY[0] + SGL_W / 2), ("dual", DM_P - DUAL_W / 2, DM_P + DUAL_W / 2)]}
CONTACTS = {"L": [("btn", DM_L - CONTACT_PITCH / 2), ("spr", DM_L + CONTACT_PITCH / 2), ("btn", CY[2])],
            "P": [("spr", CY[0]), ("btn", DM_P - CONTACT_PITCH / 2), ("spr", DM_P + CONTACT_PITCH / 2)]}
PLATE_TOP = PLO + DUAL_H
ROOF_CLR, ROOF_T = 0.25, 0.8
ROOF_RI = W.CELL_R + ROOF_CLR
ROOF_RO = ROOF_RI + ROOF_T
ROOF_TOP = Z_AX + ROOF_RO
ROOF_BOT = Z_AX + 3.0
ROOF_SKIRT = 1.0
RIB_W, RIB_TOP = 1.6, 17.0
SPR_SLOT_W, SPR_SLOT_L = 2 * SPR_R + 1.0, SPR_FREE + 0.5
CW_TOP = max(PLATE_TOP + 0.5, ROOF_TOP)
CW_Y0 = min(p[1] for v in PLATES.values() for p in v) - CW_CLR - 0.6
CW_Y1 = max(p[2] for v in PLATES.values() for p in v) + CW_CLR + 0.6
SPR_KO = SPR_R + SPR_MARGIN
spr_margin = []
for end in ("L", "P"):
    for kind, yc_ in CONTACTS[end]:
        if kind != "spr":
            continue
        for _, y0, y1 in PLATES[end]:
            if y0 <= yc_ <= y1:
                spr_margin.append(min(yc_ - SPR_KO - (y0 + CW_GRIP), (y1 - CW_GRIP) - (yc_ + SPR_KO)))
spr_margin.append(Z_AX - SPR_KO - Z_SPLIT)
if min(spr_margin) < 0:
    raise SystemExit(f"sprężyna z luzem 1 mm nie mieści się w oknie gniazda: {spr_margin}")


def wall_x(end):
    if end == "L":
        xb0 = UA - PL_T - CW_BACK
        xs0 = UA - PL_T
        return xb0, xs0, xs0 + CW_SLOT, xs0 + CW_SLOT + CW_LIP
    xb0 = UB + PL_T + CW_BACK
    xs0 = UB + PL_T
    return xb0, xs0, xs0 - CW_SLOT, xs0 - CW_SLOT - CW_LIP


def contact_wall(end):
    xb0, xs0, xs1, xl1 = wall_x(end)
    lo, hi = min(xb0, xl1), max(xb0, xl1)
    wall = boxuv("scianka_g", lo, hi, CW_Y0, CW_Y1, Z_SPLIT - 0.5, CW_TOP)
    intersect(wall, clear_solid(lo - 1.0, hi + 1.0))
    s0, s1 = min(xs0, xs1), max(xs0, xs1)
    lip0, lip1 = (s1, hi) if end == "L" else (lo, s0)
    for kind, y0, y1 in PLATES[end]:
        cut(wall, boxuv("szczelina", s0, s1, y0 - CW_CLR, y1 + CW_CLR, PLO, CW_TOP + 1.0))
        cut(wall, boxuv("okno_g", lip0 - 0.1, lip1 + 0.1, y0 + CW_GRIP, y1 - CW_GRIP, PLO, CW_TOP + 1.0))
    return wall


for end in ("L", "P"):
    union(plate, contact_wall(end))
for end in ("L", "P"):                        # szczeliny w płycie tylko, gdy spód płytek styków (PLO) leży poniżej Z_SPLIT
    xb0, xs0, xs1, xl1 = wall_x(end)
    s0, s1 = min(xs0, xs1), max(xs0, xs1)
    lo, hi = min(xb0, xl1), max(xb0, xl1)
    lip0, lip1 = (s1, hi) if end == "L" else (lo, s0)
    for kind, y0, y1 in PLATES[end]:
        cut(plate, boxuv("szczelina", s0, s1, y0 - CW_CLR, y1 + CW_CLR, PLO, Z_SPLIT + 0.5),
            boxuv("okno_g", lip0 - 0.1, lip1 + 0.1, y0 + CW_GRIP, y1 - CW_GRIP, PLO, Z_SPLIT + 0.5))
chk("dno: gniazda styków", plate)

# ---------------------------------------------------------------- klapka w płaskiej płycie
# Otwór między wargami ścianek gniazd. Przylga od spodu (kołnierz klapki RAB_T). Przy lewym końcu język w kieszeni płyty
# pod lewą ścianką gniazd, przy prawym końcu ucho z wkrętem ST2,2 x 6,5 (łeb stożkowy) w bloku płyty za ścianką gniazd:
# klapka trzymana na obu krótkich końcach. Zdejmowanie: wkręt, prawy koniec w dół (wnęka na paznokieć przy prawym końcu
# przedniej krawędzi), klapka obraca się wokół języka, potem w prawo.
HC, RAB, RAB_T = 0.15, 1.0, 1.2
X0, X1 = wall_x("L")[3], wall_x("P")[3]
Y0, Y1 = CY[0] - W.CELL_R - W.HATCH_CELL_CLR, CY[2] + W.CELL_R + W.HATCH_CELL_CLR
TONGUE_L, TONGUE_T = 2.0, 1.2
TY0, TY1 = Y0 + 2.0, Y1 - 2.0                 # język wzdłuż lewego końca klapki
POCKET_TOP = RAB_T + TONGUE_T + 0.4
if PLO - POCKET_TOP < 0.6:
    raise SystemExit(f"nad kieszenią języka tylko {PLO - POCKET_TOP:.2f} mm do szczelin styków")
EAR_W, EAR_T1, EAR_T2, EAR_Y_CLR = 8.0, 2.0, 2.8, 0.5
EAR_STEP = CWP_X + 0.3                        # za ścianką gniazd ucho grubieje (nad nim blok płyty, nie szczeliny)
# wkręt klapki możliwie daleko od końca ucha: otwór pilotowy 1,3 mm od szczeliny styku (x 65,6), ucho kończy się 1,65 mm za
# otworem przelotowym (wcześniej 0,75 mm, a wpust łba wychodził poza ucho), za kieszenią ucha 1,45 mm ścianki płyty
SCREW_X, SCREW_Y = CWP_X + 1.2, CY[1]
EAR_X1 = SCREW_X + ST_CLR_R + 1.65
CS_R = 2.1                                    # wpust łba stożkowego ST2,2 (Ø4,2, 90°)
CRADLE_TOP, CRADLE_R = Z_AX - 3.0, W.CELL_R + 0.15
BLOCK = (CWP_X - 0.2, SCREW_Y - EAR_W / 2 - EAR_Y_CLR - 1.2, SCREW_X + 3.0, SCREW_Y + EAR_W / 2 + EAR_Y_CLR + 1.2, 9.5)
if PLO - (RAB_T + 0.0) < 0:
    raise SystemExit("szczeliny styków poniżej przylgi")

cut(plate, tmp("otwor_klapki", rrect_bm(X0, Y0, -1.0, X1, Y1, Z_SPLIT + 1.0, 1.0)),
    tmp("przylga", rrect_bm(X0 - RAB, Y0 - RAB, -1.0, X1 + RAB, Y1 + RAB, RAB_T, 1.5)),
    box("kieszen_jezyka", X0 - TONGUE_L - 0.3, TY0 - 0.3, RAB_T - 0.01, X0 + 0.1, TY1 + 0.3, POCKET_TOP),
    box("wneka", X1 - 7.0, Y0 - RAB - 1.2, -1.0, X1 - 1.0, Y0 - RAB + 0.2, 0.8))
union(plate, box("blok_wkretu", *BLOCK[:2], Z_SPLIT - 0.1, *BLOCK[2:4], BLOCK[4]))
# blok nie może wejść w skorupę: przycinam całe dno powyżej podziału do strefy wnętrza
upper = box("dno_gora", -5, -5, Z_SPLIT, L + 5, B + 5, 60)
intersect(upper, plate, keep=True)
cut(plate, box("dno_gora_c", -5, -5, Z_SPLIT, L + 5, B + 5, 60))
intersect(upper, clear_solid())
union(plate, upper)
cut(plate, box("kieszen_ucha1", X1 - 1.0, SCREW_Y - EAR_W / 2 - EAR_Y_CLR, -1.0, EAR_STEP + HC, SCREW_Y + EAR_W / 2 + EAR_Y_CLR, EAR_T1 + HC),
    box("kieszen_ucha2", EAR_STEP - HC, SCREW_Y - EAR_W / 2 - EAR_Y_CLR, -1.0, EAR_X1 + HC, SCREW_Y + EAR_W / 2 + EAR_Y_CLR, EAR_T2 + HC),
    cyl("pilot_klapki", SCREW_X, SCREW_Y, 1.0, BLOCK[4] - 1.0, ST_PILOT_R, seg=24))
chk("dno: klapka", plate)

hatch = finish("Klapka", rrect_bm(X0 - RAB + HC, Y0 - RAB + HC, 0.0, X1 + RAB - HC, Y1 + RAB - HC, RAB_T, 1.5 - HC), "Klapka", C_HATCH)
union(hatch, tmp("czop", rrect_bm(X0 + HC, Y0 + HC, RAB_T - 0.01, X1 - HC, Y1 - HC, Z_SPLIT, 1.0 - HC)),
      box("kolyska", X0 + HC, Y0 + 0.6, Z_SPLIT - 0.01, X1 - 0.6, Y1 - HC, CRADLE_TOP),
      box("jezyk", X0 - TONGUE_L, TY0, RAB_T, X0 + HC + 0.5, TY1, RAB_T + TONGUE_T),
      box("ucho1", X1 - 1.0, SCREW_Y - EAR_W / 2, 0.0, EAR_STEP + 0.01, SCREW_Y + EAR_W / 2, EAR_T1),
      box("ucho2", EAR_STEP, SCREW_Y - EAR_W / 2, 0.0, EAR_X1, SCREW_Y + EAR_W / 2, EAR_T2))
for cy_ in CY:
    cut(hatch, xcyl("korytko", cy_, Z_AX, X0 - 1.0, X1 + 1.0, CRADLE_R, 64))
cut(hatch, cyl("otw_wkretu", SCREW_X, SCREW_Y, -1.0, EAR_T2 + 1.0, ST_CLR_R, seg=24),
    tmp("stozek", cyl_bm(SCREW_X, SCREW_Y, -0.01, CS_R - ST_CLR_R, CS_R + 0.01, r2=ST_CLR_R, seg=32)))
chk("klapka", hatch)

# ---------------------------------------------------------------- strop koszyka (jak klin 6)
SPRINGS = [(end, yc_) for end in ("L", "P") for kind, yc_ in CONTACTS[end] if kind == "spr"]
VALLEYS = [(CY[0] + CY[1]) / 2, (CY[1] + CY[2]) / 2]
RX0, RX1 = X0 - 0.4, X1 + 0.4
roof = xcyl("strop", CY[0], Z_AX, RX0, RX1, ROOF_RO, 96)
union(roof, xcyl("strop_b", CY[1], Z_AX, RX0, RX1, ROOF_RO, 96), xcyl("strop_c", CY[2], Z_AX, RX0, RX1, ROOF_RO, 96))
intersect(roof, boxuv("strop_zakres", RX0, RX1, Y0 - ROOF_SKIRT, Y1 + ROOF_SKIRT, ROOF_BOT, ROOF_TOP + 1.0))
for ym in VALLEYS:
    union(roof, boxuv("zebro_stropu", RX0, RX1, ym - RIB_W / 2, ym + RIB_W / 2, ROOF_BOT, RIB_TOP))
rib_c0 = max([UA + SPR_SLOT_L + 0.5 for e, yc_ in SPRINGS if e == "L" and abs(yc_ - CY[1]) < SPR_SLOT_W / 2 + RIB_W / 2] + [RX0])
rib_c1 = min([UB - SPR_SLOT_L - 0.5 for e, yc_ in SPRINGS if e == "P" and abs(yc_ - CY[1]) < SPR_SLOT_W / 2 + RIB_W / 2] + [RX1])
union(roof, boxuv("zebro_stropu_b", rib_c0, rib_c1, CY[1] - RIB_W / 2, CY[1] + RIB_W / 2, ROOF_BOT, RIB_TOP))
intersect(roof, clear_solid(RX0 - 1.0, RX1 + 1.0))
# ścianki koszyka dopiero po przycięciu do strefy luzu: jej zaokrąglone dno podcinało stopę przedniej ścianki nad płytą.
# Granicę od skorupy wyznacza i tak rzut otworu (niżej), ostrzejszy niż strefa luzu, bo wnętrze rozszerza się ku górze.
for y_a, y_b, f_a, f_b in ((Y0 - ROOF_SKIRT, Y0, Y0 - ROOF_SKIRT, Y0 + 1.2), (Y1, Y1 + ROOF_SKIRT, Y1 - 1.2, Y1 + ROOF_SKIRT)):
    union(roof, boxuv("scianka_koszyka", RX0, RX1, y_a, y_b, Z_SPLIT - 0.3, ROOF_BOT + 0.05),
          boxuv("wypelnienie", RX0, RX1, f_a, f_b, ROOF_BOT - 1.5, ROOF_BOT + 0.05))
for cy_ in CY:
    cut(roof, xcyl("strop_wn", cy_, Z_AX, RX0 - 1.0, RX1 + 1.0, ROOF_RI, 96))
union(plate, roof)
for end in ("L", "P"):
    xb0, xs0, xs1, xl1 = wall_x(end)
    lo, hi = min(xb0, xl1), max(xb0, xl1)
    lip0, lip1 = (max(xs0, xs1), hi) if end == "L" else (lo, min(xs0, xs1))
    for kind, y0, y1 in PLATES[end]:
        cut(plate, boxuv("okno_g", lip0 - 0.1, lip1 + 0.1, y0 + CW_GRIP, y1 - CW_GRIP, PLO, RIB_TOP + 1.0))
for end, yc_ in SPRINGS:
    xa, xb = (wall_x("L")[2], UA + SPR_SLOT_L) if end == "L" else (UB - SPR_SLOT_L, wall_x("P")[2])
    cut(plate, boxuv("wyciecie_sprezyny", xa, xb, yc_ - SPR_SLOT_W / 2, yc_ + SPR_SLOT_W / 2, Z_AX, RIB_TOP + 1.0))
chk("dno: strop koszyka", plate)

# miejsce na diodę D1 (strona elementów płytki głównej, 8,7 mm): po przesunięciu koszyka do tyłu jej koniec sięga górnego
# tylnego narożnika ścianki koszyka. Wycięcie tylko dla D1, bo luz wokół wszystkich elementów podciąłby żebra płytki.
for name in ("D1",):
    bx0, by0, bx1, by1 = REAR[name]["body"]
    h = HEIGHT_OVERRIDE.get(name, REAR[name]["height_above_board"])
    g = 0.3
    cut(plate, to_world(box("luz_" + name, bx0 - g, by0 - g, -BT - h - g, bx1 + g, by1 + g, -BT + 0.5), M_BOARD))
chk("dno: miejsce na D1", plate)
# rezerwa na przewody za modułem OLED (WIRE_H): podniesiony strop nad przednim ogniwem wchodził w nią na 0,16 mm,
# więc strop jest tam lokalnie cieńszy (ok. 0,64 mm zamiast 0,8)
_px = -MOD_L / 2 + MOD_PIN_END
cut(plate, to_world(box("luz_przewody", _px - 1.3, -5.3, -MODULE_T - WIRE_H, _px + 1.3 + 6.0, 5.3, -MODULE_T + 0.5), M_DISP))
chk("dno: rezerwa przewodów OLED", plate)

# ---------------------------------------------------------------- żebra przy dolnej krawędzi płytki głównej
# Każde żebro obejmuje narożnik płytki: od strony elementów dociska pas 0,4..1,4 mm przy krawędzi do podpórek, a pod
# krawędzią jest ogranicznik (luz CLR), który nie pozwala płytce zsunąć się w dół skosu i wypaść z zaczepów.
PCB_RIBS = ((4.0, 10.0), (26.0, 32.0))        # zakresy x płytki (elementy zaczynają się od y 1,5)
for bx0, bx1 in PCB_RIBS:
    za = -BT - CLR
    a, b, c = board_pt(-3.0, D_IN - 0.2), board_pt(-CLR, D_IN - 0.2), board_pt(-CLR, za)
    d, e = board_pt(1.4, za), board_pt(1.4, za - 1.4)
    poly = [a, b, c, d, e, (e[0], Z_SPLIT - 0.2), (a[0] + 3.0, Z_SPLIT - 0.2)]
    xw0, xw1 = sorted(((M_BOARD @ Vector((bx0, 0, 0))).x, (M_BOARD @ Vector((bx1, 0, 0))).x))
    rib = prism_x("zebro_plytki", poly, xw0, xw1)
    intersect(rib, clear_solid())
    union(plate, rib)
chk("dno: żebra płytki", plate)

# ---------------------------------------------------------------- otwory wkrętów dna (łeb stożkowy ST2,2)
for sx, sy in PLATE_SCREWS:
    cut(plate, cyl("otw_dna", sx, sy, -1.0, Z_SPLIT + 1.0, ST_CLR_R, seg=24),
        tmp("stozek_dna", cyl_bm(sx, sy, -0.01, CS_R - ST_CLR_R, CS_R + 0.01, r2=ST_CLR_R, seg=32)))
chk("dno: wkręty", plate)

# wszystko, co dno ma nad płaszczyzną podziału, musi zmieścić się w pionowym rzucie otworu skorupy na z = Z_SPLIT
# (ścianki wnętrza przy dnie zbiegają się do środka; bez tego dna nie da się zdjąć pionowo)
upper = box("dno_gora", -5, -5, Z_SPLIT, L + 5, B + 5, 60)
intersect(upper, plate, keep=True)
cut(plate, box("dno_gora_c", -5, -5, Z_SPLIT, L + 5, B + 5, 60))
intersect(upper, ring_prism("rzut_otworu", offset_ring(CAV_RING, CLR), Z_SPLIT - 1.0, 60.0))
intersect(upper, box("rzut_otworu_x", WE + CLR, -5, Z_SPLIT - 1.0, L - WE - CLR, B + 5, 60.0))
union(plate, upper)
chk("dno: rzut otworu", plate)


# kontrola: ścianki gniazd i koszyka stoją na płycie
def fill_ratio(target, x0, x1, y0, y1, z0, z1):
    probe = box("sonda_dna", x0, y0, z0, x1, y1, z1)
    v0 = (x1 - x0) * (y1 - y0) * (z1 - z0)
    intersect(probe, target, keep=True)
    v = manifold_report(probe)[1]
    bpy.data.objects.remove(probe, do_unlink=True)
    return v / v0


xl, xr = wall_x("L"), wall_x("P")
BASE_PROBES = {
    "ścianka gniazd L": (xl[0] + 0.1, xl[3] - 0.1, CW_Y0 + 1.0, CW_Y1 - 0.8),
    "ścianka gniazd P": (xr[3] + 0.1, xr[0] - 0.1, CW_Y0 + 1.0, CW_Y1 - 0.8),
    "ścianka koszyka (przód)": (RX0 + 1.0, RX1 - 1.0, Y0 - ROOF_SKIRT + 0.1, Y0 - 0.1),
    "ścianka koszyka (tył)": (RX0 + 1.0, RX1 - 1.0, Y1 + 0.1, Y1 + ROOF_SKIRT - 0.1),
}
base_fill = {k: fill_ratio(plate, *v, Z_SPLIT + 0.02, Z_SPLIT + 0.42) for k, v in BASE_PROBES.items()}
print("Styk z płytą (pasek 0,4 mm nad płytą): " + ", ".join(f"{k} {r * 100:.0f}%" for k, r in base_fill.items()))
for k, r in base_fill.items():
    if k.startswith("ścianka koszyka") and r < 0.95:
        raise SystemExit(f"{k} nie stoi na płycie: {r * 100:.0f}% paska nad płytą")

# ================================================================ LISTWA NOŚNA płytki przycisków (w układzie płytki)
# Rama pod płytką: belki pod obiema długimi krawędziami na całej długości TT-BTN (54 mm), 4 ucha z wkrętami ST2,2 x 6,5
# (łeb stożkowy) w słupkach skorupy. Wnęki na łby wkrętów M2 płytki. Okno w środku: luty przycisków i przewody KEY.
FR_Y = (1.4, BB_D - 1.4)                      # krawędź okna (belki zachodzą 1,4 mm na płytkę)
FR_X0, FR_X1 = -BB_EXTRA - 1.0, BB_W + BB_EXTRA + 1.0
# tylna belka kończy się na krawędzi płytki: za nią, niżej, są zaczepy płytki głównej (listwa musi zejść pionowo o 2,6 mm);
# okno 1,4..14,6 omija pady przewodów TT-BTN (y 2,92 i 13,08, Ø2)
frame = finish("Listwa", rrect_bm(FR_X0, -1.6, -BT - FR_T, FR_X1, BB_D, -BT, 1.5), "Listwa", C_FRAME)
cut(frame, tmp("okno_listwy", rrect_bm(-BB_EXTRA + 0.6, FR_Y[0], -BT - FR_T - 1, BB_W + BB_EXTRA - 0.6, FR_Y[1], 0, 1.0)))
# Ucho: blok od spodu listwy w dół do -LUG_DROP-FR_LUG_T; nad uchem wycięcie na słupek skorupy (słupek schodzi do ucha,
# więc wkręt ma 3,5 mm gwintu w słupku, a jego czubek zostaje 1,5 mm pod dopuszczalnym dnem otworu).
for sx, sy in FR_SCREW:
    lx, ly = sx - (XC - BB_W / 2), sy - (YC - BB_D / 2)
    y_in = 1.0 if ly < 0 else BB_D - 1.0
    z_lo = -BT - LUG_DROP - FR_LUG_T
    union(frame, cyl("ucho_listwy", lx, ly, z_lo, -BT, FR_BOSS_R + 0.6, seg=32),
          box("ramie", lx - FR_BOSS_R - 0.6, min(ly, y_in), z_lo, lx + FR_BOSS_R + 0.6, max(ly, y_in), -BT))
    cut(frame, cyl("gniazdo_slupka", lx, ly, -BT - LUG_DROP, 0.5, FR_BOSS_R + CLR, seg=32),
        cyl("otw_listwy", lx, ly, z_lo - 1, 0, ST_CLR_R, seg=24),
        tmp("stozek_listwy", cyl_bm(lx, ly, z_lo - 0.01, z_lo + CS_R - ST_CLR_R, CS_R + 0.01, r2=ST_CLR_R, seg=32)))
for bx, by in BTN_SCREW:
    cut(frame, cyl("wneka_lba", bx, by, -BT - FR_T - 1, 0, 2.4, seg=32))
to_world(frame, M_BTN)
intersect(frame, clear_solid(None, None, 0.3))
chk("listwa", frame)

# ================================================================ KAPSLE (w układzie płytki przycisków)
caps, syms = [], []


def top_surface(bx, d):
    sol = prism_x("powierzchnia", W6.section((d, d, d)), XC - BB_W / 2 + bx - 9.0, XC - BB_W / 2 + bx + 9.0)
    apply_matrix(sol, M_BTN_INV)
    return sol


def socket(cap, bx, y0):
    """Gniazdo na trzpień B3F-4055. Żebra docisku tylko na ściankach ±Y, które przy druku na boku (oś kapsla wzdłuż X,
    oś X kapsla pionowo) stoją pionowo."""
    cut(cap, box("gniazdo", bx - SOCK / 2, y0 - SOCK / 2, CAP_BOT - 0.1, bx + SOCK / 2, y0 + SOCK / 2, SW_TOP + 0.05))
    fz = bmesh.new()
    bmesh.ops.create_cone(fz, cap_ends=True, cap_tris=False, segments=4, radius1=(SOCK / 2 + 0.4) * math.sqrt(2),
                          radius2=SOCK / 2 * math.sqrt(2), depth=0.4)
    bmesh.ops.rotate(fz, verts=fz.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 4, 3, "Z"))
    bmesh.ops.translate(fz, vec=(bx, y0, CAP_BOT + 0.2 - 0.001), verts=fz.verts)
    cut(cap, tmp("fazka", fz))
    g = (SOCK - SOCK_GRIP) / 2
    for sy in (1, -1):
        a_0, a_1 = (SOCK / 2 - g, SOCK / 2 + 0.01) if sy > 0 else (-SOCK / 2 - 0.01, -SOCK / 2 + g)
        union(cap, box("zebro", bx - SOCK_RIB_W / 2, y0 + a_0, CAP_BOT + 0.4, bx + SOCK_RIB_W / 2, y0 + a_1, SW_TOP + 0.06))


SYM_BAR_L, SYM_BAR_W = 3.6, 0.8                # „+” i „−”: ramiona 3,6 × 0,8 (grubość co 0,2: jedno ramię „+” to warstwy, drugie linie)
SYM_BAR_R = SYM_BAR_W / 2                     # końce ramion w pełni zaokrąglone; środek krzyża ostry
TRI_W, TRI_H, TRI_CX = 3.75, 4.0, 0.35         # „play”: obrys 3,75 × 4,0 (był 4,5 × 4,8), środek obrysu 0,35 w prawo od osi
TRI = [(TRI_CX - TRI_W / 2, -TRI_H / 2), (TRI_CX + TRI_W / 2, 0.0), (TRI_CX - TRI_W / 2, TRI_H / 2)]
TRI_R = 0.5                                   # zaokrąglenie narożników „play”; obrys i położenie jak ostrego TRI


def fillet_pts(pts, radii, seg=10):
    """Wielokąt (przeciwnie do wskazówek zegara) z narożnikami zaokrąglonymi łukami stycznymi do obu boków."""
    out = []
    n = len(pts)
    for i in range(n):
        (ax, ay), (px, py), (bx_, by_) = pts[i - 1], pts[i], pts[(i + 1) % n]
        r = radii[i]
        if r <= 0:
            out.append((px, py))
            continue
        ux, uy = ax - px, ay - py
        lu = math.hypot(ux, uy)
        ux, uy = ux / lu, uy / lu
        vx, vy = bx_ - px, by_ - py
        lv = math.hypot(vx, vy)
        vx, vy = vx / lv, vy / lv
        th = math.acos(max(-1.0, min(1.0, ux * vx + uy * vy)))
        hx, hy = ux + vx, uy + vy
        lh = math.hypot(hx, hy)
        cx_, cy_ = px + hx / lh * r / math.sin(th / 2), py + hy / lh * r / math.sin(th / 2)
        d = r / math.tan(th / 2)
        a1 = math.atan2(py + uy * d - cy_, px + ux * d - cx_)
        a2 = math.atan2(py + vy * d - cy_, px + vx * d - cx_)
        da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        out += [(cx_ + r * math.cos(a1 + da * j / seg), cy_ + r * math.sin(a1 + da * j / seg)) for j in range(seg + 1)]
    clean = []
    for q in out:                             # styczne punkty sąsiednich łuków mogą się pokrywać (pełne zaokrąglenie)
        if not clean or math.dist(q, clean[-1]) > 1e-4:
            clean.append(q)
    if math.dist(clean[0], clean[-1]) <= 1e-4:
        clean.pop()
    return clean


def bbox2(pts):
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    return min(xs), max(xs), min(ys), max(ys)


def rounded_tri(tri, r):
    """Trójkąt z zaokrąglonymi narożnikami, powiększony i dosunięty tak, by obrys i położenie zostały jak ostrego."""
    x0, x1, y0_, y1 = bbox2(tri)
    cx_, cy_ = (x0 + x1) / 2, (y0_ + y1) / 2
    lo, hi = 1.0, 2.0
    for _ in range(40):
        k = (lo + hi) / 2
        a0, a1, _, _ = bbox2(fillet_pts([(cx_ + (x - cx_) * k, cy_ + (y - cy_) * k) for x, y in tri], [r] * 3, seg=40))
        lo, hi = (k, hi) if a1 - a0 < x1 - x0 else (lo, k)
    pts = fillet_pts([(cx_ + (x - cx_) * lo, cy_ + (y - cy_) * lo) for x, y in tri], [r] * 3)
    dx = x0 - bbox2(pts)[0]
    return [(x + dx, y) for x, y in pts]


def sym_outline(lab):
    a, b, r = SYM_BAR_L / 2, SYM_BAR_W / 2, SYM_BAR_R
    if lab == "-":
        return fillet_pts([(-a, -b), (a, -b), (a, b), (-a, b)], [r] * 4)
    return fillet_pts([(-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b), (a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b)],
                      [r, 0, r, r, 0, r, r, 0, r, r, 0, r])
CAP_INFO = {}
for k, bx in BTN_X.items():
    lab = BTN_LABEL[k]
    color = C_BODY                            # wszystkie kapsle białe, znaki czarne
    y0 = BB_D / 2
    if k == "run":
        cap = finish("Kapsel_run", rrect_bm(bx - PILL_L / 2, y0 - PILL_W / 2, CAP_BOT, bx + PILL_L / 2, y0 + PILL_W / 2,
                                              BZ_TOP + 2.0, PILL_W / 2), "Kapsle", color)
        intersect(cap, top_surface(bx, 0.15))
        union(cap, finish("kolnierz", rrect_bm(bx - PILL_L / 2 - 0.8, y0 - PILL_W / 2 - 0.8, CAP_BOT,
                                               bx + PILL_L / 2 + 0.8, y0 + PILL_W / 2 + 0.8, CAP_BOT + FLANGE_T,
                                               PILL_W / 2 + 0.8), "tmp", T))
        sym = tmp("Znak_run", U.prism_bm([(bx + px, y0 + py) for px, py in rounded_tri(TRI, TRI_R)], BZ_TOP - 3.0, BZ_TOP + 1.0))
        cut(sym, top_surface(bx, 0.15 + SYM_D))
        outer_cut = top_surface(bx, 0.15)
        CAP_INFO[k] = ("pill", bx, y0)
    else:
        cap = cyl("Kapsel_" + lab, bx, y0, CAP_BOT, BZ_TOP + 2.0, CAP_R, "Kapsle", color, seg=96)
        intersect(cap, top_surface(bx, 0.15))
        union(cap, cyl("kolnierz", bx, y0, CAP_BOT, CAP_BOT + FLANGE_T, CAP_FLANGE_R, seg=96),
              box("zeberko", bx + CAP_R - 0.3, y0 - KEY_W / 2, CAP_BOT + 0.5, bx + CAP_R + KEY_D, y0 + KEY_W / 2,
                  BZ_TOP - KEY_SKIN - 0.25 - CLR))
        sym = tmp("Znak_" + lab, U.prism_bm([(bx + px, y0 + py) for px, py in sym_outline(lab)], BZ_TOP - 3.0, BZ_TOP + 1.0))
        cut(sym, top_surface(bx, 0.15 + SYM_D))
        outer_cut = top_surface(bx, 0.15)
        CAP_INFO[k] = ("round", bx, y0)
    # wycinak sięga ponad powierzchnię kapsla (bez wspólnych ścian), wkładka = wycinak przycięty do powierzchni
    sym_cut = bpy.data.objects.new("znak_wyc", sym.data.copy())
    coll("tmp").objects.link(sym_cut)
    cut(cap, sym_cut)
    intersect(sym, outer_cut)
    socket(cap, bx, y0)
    regroup(sym, "Znaki", C_SYM, "Znak_" + lab)
    to_world(cap, M_BTN)
    to_world(sym, M_BTN)
    caps.append(cap)
    syms.append(sym)
chk("kapsle", caps[0])

# ================================================================ STYKI I OGNIWA (podgląd)
C_NICKEL, C_CELL, C_GOLD = (0.78, 0.74, 0.62, 1), (0.20, 0.42, 0.72, 1), (0.85, 0.65, 0.20, 1)
C_STYK = "Styki"


def plate_obj(name, end, y0, y1, z0, z1, tab=None):
    xa, xb = (UA - PL_T, UA) if end == "L" else (UB, UB + PL_T)
    p = finish(name, extrude_x_bm(rect_yz(y0, y1, z0, z1), xa, xb), C_STYK, C_NICKEL)
    if tab:
        ym, (tw, tl) = (y0 + y1) / 2, tab
        union(p, finish("blaszka", extrude_x_bm(rect_yz(ym - tw / 2, ym + tw / 2, z1 - 0.01, z1 + tl), xa, xb), "tmp", T))
    return p


def button(name, end, cy_):
    xa, xb = (UA, UA + BTN_H) if end == "L" else (UB - BTN_H, UB)
    return finish(name, cyl_bm(cy_, Z_AX, xa, xb, BTN_R, axis="X", seg=32), C_STYK, C_NICKEL)


def spring(name, end, cy_, length):
    xa, xb = (UA, UA + length) if end == "L" else (UB - length, UB)
    return finish(name, cyl_bm(cy_, Z_AX, xa, xb, SPR_R, axis="X", seg=32), C_STYK, C_NICKEL)


SPR_LEN = L_CONT - CELL_L - BTN_H
NAMES = {("L", 0): ("styk_podwojny_lewy", (DUAL_TAB_W, DUAL_TAB_L)), ("L", 1): ("styk_C_plus_BAT+", (SGL_TAB_W, SGL_TAB_L)),
         ("P", 0): ("styk_A_minus_BAT-", (SGL_TAB_W, SGL_TAB_L)), ("P", 1): ("styk_podwojny_prawy", None)}
for end in ("L", "P"):
    for i, (kind, y0, y1) in enumerate(PLATES[end]):
        name, tab = NAMES[(end, i)]
        ob = plate_obj(name, end, y0, y1, PLO, PLO + (DUAL_H if kind == "dual" else SGL_H), tab)
        ob["koniec"], ob["y0"], ob["y1"] = end, y0, y1
    for j, (kind, yc_) in enumerate(CONTACTS[end]):
        ob = button(f"przycisk_{end}{j}", end, yc_) if kind == "btn" else spring(f"sprezyna_{end}{j}", end, yc_, SPR_LEN)
        ob["koniec"], ob["yc"] = end, yc_
scene["spr_free"], scene["ua"], scene["ub"], scene["spr_r"] = SPR_FREE, UA, UB, SPR_R

for name, cy_, plus_left in (("AAA_A", CY[0], True), ("AAA_B", CY[1], False), ("AAA_C", CY[2], True)):
    if plus_left:
        n0 = UA + BTN_H
        finish(name + "_plus", cyl_bm(cy_, Z_AX, n0, n0 + NUB_H, NUB_R, axis="X"), "Baterie", C_GOLD)
        finish(name, cyl_bm(cy_, Z_AX, n0 + NUB_H, n0 + CELL_L, CELL_D / 2, axis="X"), "Baterie", C_CELL)
    else:
        n1 = UB - BTN_H
        finish(name + "_plus", cyl_bm(cy_, Z_AX, n1 - NUB_H, n1, NUB_R, axis="X"), "Baterie", C_GOLD)
        finish(name, cyl_bm(cy_, Z_AX, n1 - CELL_L, n1 - NUB_H, CELL_D / 2, axis="X"), "Baterie", C_CELL)

# ================================================================ PŁYTKI, MODUŁ, GŁOŚNIK (podgląd)
C_PCB, C_PART = (0.10, 0.42, 0.22, 1), (0.55, 0.40, 0.25, 1)
pcb = finish("PCB", rrect_bm(0, 0, -BT, BW, BH, 0, 3.0), "Plytka", C_PCB)
for hx, hy, hd in HOLES:
    cut(pcb, cyl("o", hx, hy, -BT - 0.5, 0.5, hd / 2, seg=24))
to_world(pcb, M_BOARD)
for name, p_ in REAR.items():
    bx0, by0, bx1, by1 = p_["body"]
    h = HEIGHT_OVERRIDE.get(name, p_["height_above_board"])
    to_world(box("el_" + name, bx0, by0, -BT - h, bx1, by1, -BT, "Plytka", C_PART), M_BOARD)

mod = box("OLED_modul", -MOD_L / 2, -MODULE_W / 2, -MODULE_T, MOD_L / 2, MODULE_W / 2, -MODULE_T + 1.2, "Wyswietlacz", (0.08, 0.20, 0.42, 1))
to_world(mod, M_DISP)
to_world(box("OLED_szklo", -GLASS_W / 2, -GLASS_H / 2, -MODULE_T + 1.2, GLASS_W / 2, GLASS_H / 2, 0.0, "Wyswietlacz", (0.04, 0.05, 0.10, 1)), M_DISP)
pin_x = -MOD_L / 2 + MOD_PIN_END
to_world(box("przewody_OLED", pin_x - 1.3, -5.3, -MODULE_T - WIRE_H, pin_x + 1.3 + 6.0, 5.3, -MODULE_T, "Wyswietlacz",
             (0.15, 0.15, 0.17, 1)), M_DISP)

BTN_BOARD_EXTRA = float(os.environ.get("TT_BB_EXTRA", "0"))   # 0: płytka uniwersalna 50 mm, 2: TT-BTN 54 mm
bpcb = finish("PCB_przyciski", rrect_bm(-BTN_BOARD_EXTRA, 0, -BT, BB_W + BTN_BOARD_EXTRA, BB_D, 0, 2.0), "Plytka_przyciskow", C_PCB)
for bx, by in BTN_SCREW:
    cut(bpcb, cyl("o", bx, by, -BT - 0.5, 0.5, 1.1, seg=20))
to_world(bpcb, M_BTN)
for k, bx in BTN_X.items():
    parts = [box("B3F_" + k, bx - 6, BB_D / 2 - 6, 0, bx + 6, BB_D / 2 + 6, SW_BODY, "Plytka_przyciskow", (0.15, 0.15, 0.17, 1)),
             cyl("B3F_podstawa_" + k, bx, BB_D / 2, SW_BODY, SW_COLLAR, 3.55, "Plytka_przyciskow", (0.3, 0.3, 0.32, 1), seg=32),
             box("B3F_trzpien_" + k, bx - PLUNGER / 2, BB_D / 2 - PLUNGER / 2, SW_COLLAR, bx + PLUNGER / 2, BB_D / 2 + PLUNGER / 2,
                 SW_TOP, "Plytka_przyciskow", (0.8, 0.8, 0.82, 1)),
             box("B3F_nozki_" + k, bx - 6.25 - 0.6, BB_D / 2 - 2.5 - 0.6, -BT - 1.9, bx + 6.25 + 0.6, BB_D / 2 + 2.5 + 0.6, -BT,
                 "Plytka_przyciskow", (0.6, 0.6, 0.6, 1))]
    for p_ in parts:
        to_world(p_, M_BTN)
for bx, by in BTN_SCREW:                      # łby wkrętów M2 od spodu płytki
    to_world(cyl("leb_M2", bx, by, -BT - 1.3, -BT, 1.9, "Plytka_przyciskow", (0.7, 0.7, 0.72, 1), seg=20), M_BTN)

cyl("Glosnik_ramka", SPK_CY, SPK_CZ, WE + 0.05, WE + SPK_FR, SPK_D / 2, "Glosnik", (0.12, 0.12, 0.13, 1), seg=96, axis="X")
cyl("Glosnik_stozek", SPK_CY, SPK_CZ, WE + SPK_FR, WE + SPK_H, 10.0, "Glosnik", (0.2, 0.2, 0.22, 1), seg=96, axis="X")

# ================================================================ KONTROLA
ref = outer_solid()
regroup(ref, "ref", T, "Obrys_ref")
ref.hide_render = True
ref12 = skin("skora12", (SKIN_MIN,) * 3)
regroup(ref12, "ref", T, "Skora12_ref")
ref12.hide_render = True
def islands(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen, n = set(), 0
    for f in bm.faces:
        if f.index in seen:
            continue
        n += 1
        stack = [f]
        seen.add(f.index)
        while stack:
            g = stack.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
    bm.free()
    return n


report = []
for ob in [shell, plate, hatch, frame] + caps + syms:
    bad, vol = manifold_report(ob)
    d = ob.dimensions
    n_isl = islands(ob)
    report.append(f"{ob.name:16s} {d.x:6.1f} x {d.y:5.1f} x {d.z:5.1f} mm  objętość {vol:8.1f} mm3  nie-rozmaitościowe {bad}"
                  f"  bryły {n_isl}{'' if n_isl == 1 else '  <-- BŁĄD'}")
print("\n".join(report))
print(f"Bryła: {L:.1f} x {B:.1f} x {Z_TOP:.1f}, podział z {Z_SPLIT}, sufit z {Z_CEIL:.2f}, płytka przycisków (wierzch) z {ZB:.2f}")
print(f"Listwa: góra z {Z_FR_TOP:.2f}, wkręty {FR_SCREW}, otwory pilotowe do z " +
      ", ".join(f"{v:.2f}" for v in FR_PILOT_TOP.values()))
print(f"Dno: wkręty {PLATE_SCREWS}, otwory pilotowe do z {PS_TOP}; klapka x {X0:.2f}..{X1:.2f}, y {Y0:.2f}..{Y1:.2f}, "
      f"wkręt ({SCREW_X:.2f}, {SCREW_Y:.2f}); szczeliny styków z {PLO:.2f}, kieszeń ucha do z {EAR_T1 + HC:.2f}")
print(f"Głośnik: środek (y {SPK_CY:.2f}, z {SPK_CZ:.2f}); sprężyna nad płytą: zapas {min(spr_margin):.2f}")
scene["ctl_y"], scene["ctl_z"] = B / 2, H - 25.0
scene["hatch_pivot_x"] = X0 - RAB + HC          # lewa dolna krawędź kołnierza klapki: oś obrotu przy otwieraniu
scene["pcb_slide"] = HK_SLIDE
scene["z_split"] = Z_SPLIT
scene["fr_pilot_top"] = min(FR_PILOT_TOP.values())
scene["fr_lug_bot"] = Z_FR_TOP - LUG_DROP - FR_LUG_T
for k_, v_ in {"fr_screws": FR_SCREW, "plate_screws": PLATE_SCREWS}.items():
    scene[k_] = [c for p in v_ for c in p]
scene["hatch_screw"] = (SCREW_X, SCREW_Y)

# ================================================================ PLIKI DO DRUKU (ułożone w pozycji druku)
OUT.mkdir(parents=True, exist_ok=True)
RENDERS.mkdir(parents=True, exist_ok=True)


def printed_copy(ob, M, name):
    dup = bpy.data.objects.new(name, ob.data.copy())
    coll("Druk").objects.link(dup)
    dup["grupa"] = "Druk"
    dup.color = ob.color
    dup.data.transform(M)
    dup.data.update()
    return dup


def drop_to_bed(objs):
    zmin = min((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices)
    for o in objs:
        o.data.transform(Matrix.Translation((0, 0, -zmin)))
        o.data.update()


P_SHELL = Matrix.Translation((0, 0, -Z_SPLIT))                           # wariant A: krawędź podziału na stole
P_FRAME = Matrix.Rotation(math.pi, 4, "X")                               # listwa: górną (stykową) powierzchnią do stołu
pr_shell = printed_copy(shell, P_SHELL, "druk_skorupa")
pr_plate = printed_copy(plate, Matrix.Identity(4), "druk_dno")
pr_hatch = printed_copy(hatch, Matrix.Identity(4), "druk_klapka")
pr_frame = printed_copy(frame, P_FRAME, "druk_listwa")
drop_to_bed([pr_frame])

# kapsle: na boku (oś kapsla poziomo wzdłuż X), bez modelowanych podpór: kołnierz leży na stole. Okrągłe: żeberko
# blokady na górze. Oś X kapsla (wzdłuż bryły) stoi pionowo, więc krzywizna wierzchu (zależna tylko od y) leży
# w płaszczyźnie warstw: wierzch bez schodków. „Run” stoi więc długim wymiarem pigułki pionowo (wydruk 15,6 mm
# zamiast 11,8, wyższa wieża czyszcząca).
CAP_PRINT_Y = {"minus": 0.0, "plus": 18.0, "run": 42.0}      # +/- drukowane razem, „run” osobno (inny kolor)

pr_caps, pr_syms = [], []
for i, (k, bx) in enumerate(BTN_X.items()):
    kind, cx, cy = CAP_INFO[k]
    wx, wy, wz = (M_BTN @ Vector((cx, cy, CAP_BOT))).to_tuple()
    yc_ = CAP_PRINT_Y[k]
    Mp = Matrix.Translation((0, yc_, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Y") @ Matrix.Translation((-wx, -wy, -wz))
    cap_p = printed_copy(caps[i], Mp, "druk_" + caps[i].name)
    sym_p = printed_copy(syms[i], Mp, "druk_" + syms[i].name)
    half = PILL_L / 2 - PILL_W / 2 if kind == "pill" else 0.0     # połowa prostego odcinka pigułki (pionowo)
    r_fl = PILL_W / 2 + 0.8 if kind == "pill" else CAP_FLANGE_R
    zc = r_fl                                 # oś dolnego łuku nad stołem: kołnierz dotyka stołu
    for o in (cap_p, sym_p):
        o.data.transform(Matrix.Translation((0, 0, zc + half)))
        o.data.update()
    pr_caps.append(cap_p)
    pr_syms.append(sym_p)

write_stl(OUT / "skorupa.stl", [pr_shell])
write_stl(OUT / "dno.stl", [pr_plate])
write_stl(OUT / "klapka.stl", [pr_hatch])
write_stl(OUT / "listwa.stl", [pr_frame])
# kapsle w dwóch zestawach (osobne wydruki): +/- i „run”, wszystkie białe ze znakami czarnymi; złożenie w projekty 3MF z
# przypisanymi filamentami: make_3mf.py
PM, RUN = [0, 2], [1]                         # indeksy w BTN_X: minus, run, plus
assert list(BTN_X) == ["minus", "run", "plus"]
write_stl(OUT / "kapsle-plus-minus.stl", [pr_caps[j] for j in PM])
write_stl(OUT / "kapsle-plus-minus-znaki.stl", [pr_syms[j] for j in PM])
write_stl(OUT / "kapsel-run.stl", [pr_caps[j] for j in RUN])
write_stl(OUT / "kapsel-run-znak.stl", [pr_syms[j] for j in RUN])
for o in [pr_shell, pr_plate, pr_hatch, pr_frame] + pr_caps + pr_syms:
    o.hide_render = True
    o.hide_viewport = True

BLEND = OUT / "obudowa-klin-7.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
if "--norender" in ARGS:
    print("GOTOWE (bez renderów)")
    raise SystemExit
exec(compile((Path(__file__).parent / "render_wedge7.py").read_text(), "render_wedge7.py", "exec"))
