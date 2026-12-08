"""Projekty Bambu Studio (3MF) do druku wielokolorowego na X2D, składane z plików STL przez wiersz poleceń Bambu Studio.

Uruchomienie (po build_wedge7.py):
    python3 tools/enclosure/make_3mf.py            # buduje 3MF w docs/obudowa-klin-7/
    python3 tools/enclosure/make_3mf.py --check    # dodatkowo tnie każdy projekt i podaje czas, zmiany filamentu itd.

Każdy projekt to jeden obiekt złożony z części (pliki STL w tym samym układzie współrzędnych); każda część dostaje swój
filament. Profile drukarki, procesu i filamentów pochodzą z instalacji Bambu Studio. Profile systemowe dziedziczą po
profilach nadrzędnych („inherits”, „include”), czego wiersz poleceń sam nie rozwija, więc skrypt rozwija je do pełnych plików
w katalogu tymczasowym i wpisuje tam kolory filamentów.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/obudowa-klin-7"
APP = Path("/Applications/BambuStudio.app")
CLI = APP / "Contents/MacOS/BambuStudio"
PROFILES = APP / "Contents/Resources/profiles/BBL"

MACHINE = "Bambu Lab X2D 0.4 nozzle"
PROCESS = "0.20mm Standard @BBL X2D"
FILAMENT = "Bambu PLA Basic @BBL X2D 0.4 nozzle"
WHITE, BLACK, ORANGE = "#FFFFFF", "#000000", "#FF6A13"   # kolory Bambu PLA Basic: Jade White, Black, Orange

# projekt: (plik 3MF, [(plik STL, kolor filamentu)]); kolejne kolory to filamenty 1, 2, ...
JOBS = [
    ("kapsle-plus-minus.3mf", [("kapsle-plus-minus.stl", WHITE), ("kapsle-plus-minus-znaki.stl", BLACK)]),
    ("kapsel-run.3mf", [("kapsel-run.stl", ORANGE), ("kapsel-run-znak.stl", BLACK)]),
]


def index_profiles():
    idx = {}
    for sub in ("machine", "process", "filament"):
        for f in (PROFILES / sub).glob("*.json"):
            try:
                idx[json.loads(f.read_text())["name"]] = f
            except (KeyError, ValueError):
                pass
    return idx


def flatten(name, idx):
    """Pełny profil: rodzice („inherits”) i szablony („include”) scalone, wartości dziecka wygrywają."""
    d = json.loads(idx[name].read_text())
    out = flatten(d["inherits"], idx) if d.get("inherits") else {}
    for inc in d.get("include", []):
        out.update({k: v for k, v in flatten(inc, idx).items() if k not in ("name", "type", "from", "instantiation")})
    out.update({k: v for k, v in d.items() if k not in ("inherits", "include")})
    return out


def write_profile(d, path):
    path.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    return str(path)


def run(args, log):
    # cwd: wiersz poleceń zapisuje result.json w bieżącym katalogu
    r = subprocess.run([str(CLI)] + args, capture_output=True, text=True, cwd=log.parent)
    log.write_text(r.stdout + r.stderr)
    return r.returncode


def build(job, tmp, idx, check):
    name, parts = job
    work = tmp / Path(name).stem
    work.mkdir()
    machine = write_profile(flatten(MACHINE, idx), work / "machine.json")
    process = write_profile(flatten(PROCESS, idx), work / "process.json")
    fils = []
    for i, (_, colour) in enumerate(parts):
        f = flatten(FILAMENT, idx)
        f["filament_colour"] = [colour]
        fils.append(write_profile(f, work / f"filament{i + 1}.json"))
    objects = [{"path": str(OUT / stl), "count": 1, "filaments": [i + 1], "assemble_index": [1],
                "pos_x": [0.0], "pos_y": [0.0], "pos_z": [0.0]} for i, (stl, _) in enumerate(parts)]
    alist = work / "assemble_list.json"
    alist.write_text(json.dumps({"plates": [{"plate_name": Path(name).stem, "need_arrange": True, "objects": objects}]}))
    common = ["--datadir", str(work / "dd"), "--load-assemble-list", str(alist), "--load-settings", f"{machine};{process}",
              "--load-filaments", ";".join(fils)]
    target = OUT / name
    code = run(common + ["--export-3mf", str(target)], work / "export.log")
    if code != 0 or not target.exists():
        raise SystemExit(f"{name}: eksport nieudany (kod {code}), log: {work / 'export.log'}")
    with zipfile.ZipFile(target) as z:
        ps = json.loads(z.read("Metadata/project_settings.config"))
        ms = z.read("Metadata/model_settings.config").decode()
    extruders = re.findall(r'<part id="\d+".*?key="name" value="([^"]+)".*?key="extruder" value="(\d+)"', ms, re.S)
    print(f"{name}: części {extruders}, kolory {ps['filament_colour']}, drukarka {ps['printer_settings_id']}, "
          f"proces {ps['print_settings_id']}")
    if check:
        gdir = work / "gcode"
        code = run(common + ["--slice", "0", "--outputdir", str(gdir)], work / "slice.log")
        g = next(gdir.glob("*.gcode"), None)
        if code != 0 or g is None:
            raise SystemExit(f"{name}: cięcie nieudane (kod {code}), log: {work / 'slice.log'}")
        txt = g.read_text(errors="replace")
        head = {k: v for k, v in re.findall(r"^; ([a-z_ \[\]^0-9]+?)\s*[:=] (.*)$", txt[:20000], re.M)}
        changes = len(re.findall(r"^M620 S\d+A", txt, re.M))     # blok zmiany filamentu (na X2D: przełączenie dyszy)
        print(f"   cięcie: {head.get('model printing time', '?')}, warstw {head.get('total layer number', '?')}, "
              f"filament {head.get('total filament weight [g]', '?')} g, zmian filamentu (przełączeń dysz) {changes}, "
              f"przydział do dysz {head.get('filament_map', '?')}")


def main():
    if not CLI.exists():
        raise SystemExit(f"brak Bambu Studio: {CLI}")
    idx = index_profiles()
    keep = "--keep" in sys.argv                # zostawia katalog roboczy (profile, listy, logi, G-code) i podaje ścieżkę
    t = tempfile.mkdtemp(prefix="tt3mf-") if keep else None
    with (tempfile.TemporaryDirectory(prefix="tt3mf-") if not keep else open(os.devnull)) as tt:
        for job in JOBS:
            build(job, Path(t or tt), idx, "--check" in sys.argv or keep)
    if keep:
        print("katalog roboczy:", t)


if __name__ == "__main__":
    main()
