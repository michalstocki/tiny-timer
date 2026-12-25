#!/usr/bin/env python3
"""Compares the picture produced by firmware/attiny85/src/render.c with the
drawing in preview_ui85.py, pixel by pixel.      python3 tools/test_ui85.py"""
import os, subprocess, sys, tempfile
import gen_ui85, preview_ui85 as ui

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "firmware/attiny85/src")
SDK = "/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk"


def build(out, *flags):
    env = dict(os.environ)
    cmd = ["cc", "-Wall", "-Wextra", *flags, "-I" + SRC, "-o", out, ROOT + "/tools/host_render.c", SRC + "/render.c"]
    if subprocess.run(cmd, env=env, capture_output=True).returncode and os.path.isdir(SDK):
        env["SDKROOT"] = SDK             # see tools/sim/run.sh
    subprocess.run(cmd, env=env, check=True)


def picture(exe, digits, erased, hidden):
    out = subprocess.run([exe, *map(str, digits), str(erased), str(hidden)], env=dict(os.environ, PGM="1"),
                         capture_output=True, text=True, check=True).stdout.splitlines()[2:]
    return {(x, y) for y, row in enumerate(out) for x, v in enumerate(row) if v == "1"}


def main():
    assert open(SRC + "/tables.h").read() == gen_ui85.generate(), "tables.h is out of date: run tools/gen_ui85.py"
    n = 0
    with tempfile.TemporaryDirectory() as d:
        for shift in (0, 3, -5):
            exe = "%s/r%d" % (d, shift)
            build(exe, "-DX_SHIFT=%d" % shift)

            def check(text, erased=ui.BAR_STEPS, hidden=0):
                nonlocal n
                digits = [int(c) for c in text.rjust(5, "0") if c != ":"]
                skip = len(text) == 4
                want = ui.text_pixels(text, not hidden & 4, [i - skip for i in range(5) if hidden >> i & 1])
                want = {(x + shift, y) for x, y in want | ui.lit_frame(erased)}
                got = picture(exe, digits, erased, hidden)
                assert got == want, "%s erased=%d hidden=%d shift=%d: %d pixels differ" % (
                    text, erased, hidden, shift, len(got ^ want))
                n += 1
            for t in ("12:34", "20:56", "17:89", "0:00", "9:05", "60:00"):
                for h in (0, 0x03, 0x04, 0x18):
                    check(t, hidden=h)
            for e in range(0, 801, 1 if shift == 0 else 50):
                check("2:00", e)
    full = ui.lit_frame(0)
    assert full == set(ui.frame_pixels()), "quarters do not add up to the frame"
    assert full == {(127 - x, y) for x, y in full} == {(x, 31 - y) for x, y in full}, "frame is not symmetrical"
    print("OK: %d pictures identical, frame symmetrical, tables up to date" % n)


main()
