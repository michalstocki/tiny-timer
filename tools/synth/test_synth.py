#!/usr/bin/env python3
"""Checks that the page and the chip make the same sound.

For every preset (and some extreme settings) of tools/synth/index.html, and
for the synth_patch.h used by the timer:
the exported synth_patch.h is compiled with avr-gcc, the machine code of
test_synth.c is executed by the small AVR interpreter below, and the values
written to OCR1A are compared with the samples computed by the page. The
cycles spent in the interrupt give the CPU load.

    python3 tools/synth/test_synth.py            check
    python3 tools/synth/test_synth.py --default  also write the default
                                                 synth_patch.h ("Dzwonek")
Needs avr-gcc and macOS (jsc runs the script of the page)."""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = ROOT + '/firmware/attiny85/src'
PAGE = ROOT + '/tools/synth/index.html'
JSC = '/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc'
CFLAGS = ('-mmcu=attiny85 -DF_CPU=8000000UL -Os -std=gnu99 -Wall -Wextra -ffunction-sections '
          '-fdata-sections -fno-jump-tables -flto -Wl,--gc-sections').split()
OCR1A, OCR1C, TCCR1, TIMSK = 0x2E, 0x2D, 0x30, 0x39  # I/O addresses
VECTOR = 4                                            # TIMER1_OVF

EXTRA = """
const X = Object.assign({}, PRESETS);
X['x: wolna FM'] = mk({mode: 2, shape: 'saw', ratio: 8, mod: 255, modDecay: 1000, attack: 200, decay: 1000, sus: 0, release: 1000, tempo: 300, trans: 24, tail: 300, notes: [[96, 1], [null, 1], [48, 2]]});
X['x: granice'] = mk({mode: 1, shape: 'pulse', duty: 5, ratio: 0.5, detune: -50, attack: 1, decay: 5, sus: 100, release: 4, gate: 10, tempo: 400, trans: -24, notes: [[48, 1], [96, 1], [null, 1], [72, 1]]});
X['w minutniku'] = parseSettings(INSTALLED);
if (header(X['w minutniku']).trim() !== INSTALLED.trim()) throw Error('synth_patch.h was changed by hand');
const r = [];
for (const k in X) {
  const c = compile(X[k]), h = header(X[k]);
  if (JSON.stringify(parseSettings(h)) !== JSON.stringify(X[k])) throw Error('settings do not survive the export: ' + k);
  r.push({name: k, mode: c.mode, header: h, bytes: dataBytes(c), pcm: render(c)});
}
print(JSON.stringify({cpu: CPU, list: r}));
"""


def from_page():
    core = re.search(r'<script id="core">(.*?)</script>', open(PAGE, encoding='utf-8').read(), re.S).group(1)
    with tempfile.TemporaryDirectory() as d:
        open(d + '/t.js', 'w', encoding='utf-8').write(core + '\nconst INSTALLED = ' + json.dumps(open(SRC + '/synth_patch.h', encoding='utf-8').read()) + ';' + EXTRA)
        return json.loads(subprocess.run([JSC, d + '/t.js'], check=True, capture_output=True, text=True).stdout)


class Avr:
    """The instructions avr-gcc uses here, with ATtiny85 timing."""

    def __init__(self, code):
        self.w = [code[i] | code[i + 1] << 8 for i in range(0, len(code) - 1, 2)]
        self.code = code
        self.m = bytearray(0x260)   # registers, I/O (at 0x20), RAM
        self.pc = self.cy = 0
        self.c = self.z = self.n = self.v = self.i = 0
        self.t = self.h = 0

    def push(self, v):
        sp = self.m[0x5D] | self.m[0x5E] << 8
        self.m[sp] = v
        sp -= 1
        self.m[0x5D], self.m[0x5E] = sp & 255, sp >> 8

    def pop(self):
        sp = (self.m[0x5D] | self.m[0x5E] << 8) + 1
        self.m[0x5D], self.m[0x5E] = sp & 255, sp >> 8
        return self.m[sp]

    def read(self, a):
        if a == 0x5F:
            return (self.i << 7 | self.t << 6 | self.h << 5 | (self.n ^ self.v) << 4 | self.v << 3
                    | self.n << 2 | self.z << 1 | self.c)
        return self.m[a]

    def write(self, a, v):
        if a == 0x5F:
            self.i, self.t, self.h, self.v, self.n, self.z, self.c = (
                v >> 7, v >> 6 & 1, v >> 5 & 1, v >> 3 & 1, v >> 2 & 1, v >> 1 & 1, v & 1)
        else:
            self.m[a] = v

    def call(self, target):
        self.push(self.pc & 255)
        self.push(self.pc >> 8)
        self.pc = target

    def ret(self):
        h = self.pop()
        self.pc = h << 8 | self.pop()

    def sub(self, a, b, carry, keep_z):
        r = (a - b - carry) & 255
        self.c = int(b + carry > a)
        self.h = int((b & 15) + carry > (a & 15))
        self.v = ((a ^ b) & (a ^ r)) >> 7
        self.n = r >> 7
        self.z = int(r == 0 and (self.z or not keep_z))
        return r

    def logic(self, r):
        self.v, self.n, self.z = 0, r >> 7, int(r == 0)
        return r

    def step(self):
        m, op = self.m, self.w[self.pc]
        self.pc += 1
        self.cy += 1
        d, r = op >> 4 & 31, (op >> 5 & 16) | (op & 15)
        top, k = op >> 12, (op >> 4 & 0xF0) | (op & 15)
        hi = 16 + (op >> 4 & 15)
        if top == 0:
            g = op >> 10
            if op == 0:
                pass
            elif op >> 8 == 1:                                   # movw
                a, b = (op >> 4 & 15) * 2, (op & 15) * 2
                m[a:a + 2] = m[b:b + 2]
            elif g == 1:
                self.sub(m[d], m[r], self.c, True)               # cpc
            elif g == 2:
                m[d] = self.sub(m[d], m[r], self.c, True)        # sbc
            elif g == 3:
                self.add(d, m[r], 0)
            else:
                self.bad(op)
        elif top == 1:
            g = op >> 10 & 3
            if g == 0:                                           # cpse
                if m[d] == m[r]:
                    self.skip()
            elif g == 1:
                self.sub(m[d], m[r], 0, False)
            elif g == 2:
                m[d] = self.sub(m[d], m[r], 0, False)
            else:
                self.add(d, m[r], self.c)
        elif top == 2:
            g = op >> 10 & 3
            if g == 3:
                m[d] = m[r]
            else:
                m[d] = self.logic((m[d] & m[r], m[d] ^ m[r], m[d] | m[r])[g])
        elif top == 3:
            self.sub(m[hi], k, 0, False)
        elif top == 4:
            m[hi] = self.sub(m[hi], k, self.c, True)
        elif top == 5:
            m[hi] = self.sub(m[hi], k, 0, False)
        elif top == 6:
            m[hi] = self.logic(m[hi] | k)
        elif top == 7:
            m[hi] = self.logic(m[hi] & k)
        elif top in (8, 10):                                     # ldd / std
            q = (op >> 8 & 32) | (op >> 7 & 24) | (op & 7)
            p = 28 if op & 8 else 30
            a = (m[p] | m[p + 1] << 8) + q
            self.cy += 1
            if op & 0x200:
                self.write(a, m[d])
            else:
                m[d] = self.read(a)
        elif top == 9:
            self.group9(op, d)
        elif top == 11:                                          # in / out
            a = 0x20 + ((op >> 5 & 48) | (op & 15))
            if op & 0x800:
                self.write(a, m[d])
            else:
                m[d] = self.read(a)
        elif top in (12, 13):                                    # rjmp / rcall
            o = (op & 0xFFF) - (op << 1 & 0x1000)
            t = (self.pc + o) & 0xFFF
            if top == 13:
                self.call(t)
                self.cy += 2
            else:
                self.pc = t
                self.cy += 1
        elif top == 14:
            m[hi] = k
        else:
            b = op & 7
            if op & 0x800 == 0:                                  # brbs / brbc
                f = (self.c, self.z, self.n, self.v, self.n ^ self.v, self.h, self.t, self.i)[b]
                if f != (op >> 10 & 1):
                    self.pc += (op >> 3 & 63) - (op >> 3 & 64)
                    self.cy += 1
            elif op & 0x400 == 0:                                # bld / bst
                if op & 0x200:
                    self.t = m[d] >> b & 1
                else:
                    m[d] = m[d] & ~(1 << b) | self.t << b
            elif (m[d] >> b & 1) == (op >> 9 & 1):               # sbrc / sbrs
                self.skip()

    def add(self, d, b, c):
        a = self.m[d]
        s = a + b + c
        r = s & 255
        self.c, self.h = s >> 8, int((a & 15) + (b & 15) + c > 15)
        self.v = (~(a ^ b) & (a ^ r) & 128) >> 7
        self.n, self.z = r >> 7, int(r == 0)
        self.m[d] = r

    def skip(self):
        op = self.w[self.pc]
        two = op & 0xFC0F == 0x9000
        self.pc += 1 + two
        self.cy += 1 + two

    def group9(self, op, d):
        m, lo = self.m, op & 15
        g = op >> 9 & 7
        if g in (0, 1):
            if lo == 0:                                          # lds / sts
                a = self.w[self.pc]
                self.pc += 1
                self.cy += 1
                if g:
                    self.write(a, m[d])
                else:
                    m[d] = self.read(a)
            elif g == 0 and lo in (4, 5):                        # lpm Z / Z+
                z = m[30] | m[31] << 8
                m[d] = self.code[z] if z < len(self.code) else 255
                self.cy += 2
                if lo == 5:
                    z += 1
                    m[30], m[31] = z & 255, z >> 8 & 255
            elif lo == 15:
                self.cy += 1
                if g:
                    self.push(m[d])
                else:
                    m[d] = self.pop()
            else:
                p = {1: 30, 2: 30, 9: 28, 10: 28, 12: 26, 13: 26, 14: 26}.get(lo) or self.bad(op)
                a = m[p] | m[p + 1] << 8
                self.cy += 1
                if lo in (2, 10, 14):
                    a -= 1
                if g:
                    self.write(a, m[d])
                else:
                    m[d] = self.read(a)
                if lo in (1, 9, 13):
                    a += 1
                m[p], m[p + 1] = a & 255, a >> 8 & 255
        elif g == 2:
            x = m[d]
            if op & 0xFF0F == 0x9408:                            # bset / bclr
                f = 'cznv?hti'[op >> 4 & 7]
                f == '?' and self.bad(op)
                setattr(self, f, int(not op & 0x80))
            elif op in (0x9508, 0x9518):
                self.ret()
                self.cy += 3
                if op == 0x9518:
                    self.i = 1
            elif lo == 0:
                r = ~x & 255
                m[d] = self.logic(r)
                self.c = 1
            elif lo == 1:
                m[d] = self.sub(0, x, 0, False)
            elif lo == 2:
                m[d] = x >> 4 | (x << 4 & 240)
            elif lo == 3:
                r = m[d] = x + 1 & 255
                self.v, self.n, self.z = int(x == 127), r >> 7, int(r == 0)
            elif lo in (5, 6, 7):
                r = m[d] = x >> 1 | (x & 128 if lo == 5 else 0 if lo == 6 else self.c << 7)
                self.c, self.n, self.z = x & 1, r >> 7, int(r == 0)
                self.v = self.n ^ self.c
            elif lo == 10:
                r = m[d] = x - 1 & 255
                self.v, self.n, self.z = int(x == 128), r >> 7, int(r == 0)
            else:
                self.bad(op)
        elif g == 3:                                             # adiw / sbiw
            p, k = 24 + (op >> 3 & 6), (op >> 2 & 48) | lo
            a = m[p] | m[p + 1] << 8
            s = a - k if op & 0x100 else a + k
            r = s & 0xFFFF
            self.c, self.z, self.n = int(s != r), int(r == 0), r >> 15
            self.v = (a & ~r if op & 0x100 else ~a & r) >> 15 & 1
            m[p], m[p + 1] = r & 255, r >> 8
            self.cy += 1
        else:                                                    # cbi sbic sbi sbis
            a, b = 0x20 + (op >> 3 & 31), op & 7
            kind = op >> 8 & 3
            if kind == 0:
                m[a] &= ~(1 << b) & 255
                self.cy += 1
            elif kind == 2:
                m[a] |= 1 << b
                self.cy += 1
            elif (m[a] >> b & 1) == kind >> 1:
                self.skip()

    def bad(self, op):
        raise SystemExit('unknown instruction %04x at %x' % (op, 2 * self.pc - 2))


def check(item):
    with tempfile.TemporaryDirectory() as d:
        for f in ('synth.h', 'test_synth.c'):
            open(d + '/' + f, 'w').write(open(SRC + '/' + f).read())
        open(d + '/synth_patch.h', 'w', encoding='utf-8').write(item['header'])
        cc = subprocess.run(['avr-gcc', *CFLAGS, '-o', d + '/a.elf', d + '/test_synth.c'], capture_output=True, text=True)
        if cc.returncode or cc.stderr:
            return item, 'compiler: ' + cc.stderr, 0, 0, 0
        subprocess.run(['avr-objcopy', '-O', 'binary', d + '/a.elf', d + '/a.bin'], check=True)
        code = open(d + '/a.bin', 'rb').read()
    cpu = Avr(code)
    io = lambda a: cpu.m[0x20 + a]
    for _ in range(20000):                 # start-up, until the timer runs
        cpu.step()
        if io(TIMSK) & 4 and cpu.i:
            break
    else:
        return item, 'the timer never starts', 0, 0, 0
    if io(TCCR1) != 0x61 or io(OCR1C) != 255:
        return item, 'wrong timer setting', 0, 0, 0
    got, total, worst, n = [], 0, 0, 0
    while io(TIMSK) & 4 and len(got) <= len(item['pcm']):
        c0 = cpu.cy
        cpu.call(VECTOR)
        cpu.i = 0
        cpu.cy += 4                        # interrupt response
        while True:
            op = cpu.w[cpu.pc]
            cpu.step()
            if op == 0x9518:
                break
        n += 1
        total += cpu.cy - c0
        worst = max(worst, cpu.cy - c0)
        if n % 2 == 0:
            got.append(io(OCR1A))
    if got != item['pcm']:
        i = next((i for i, (a, b) in enumerate(zip(got, item['pcm'])) if a != b), -1)
        return item, 'samples differ: %d and %d of them, first at %d' % (len(got), len(item['pcm']), i), 0, 0, 0
    if io(TCCR1):
        return item, 'the pin is not released at the end', 0, 0, 0
    return item, '', round(total / len(got)), worst, len(code)


def main():
    page = from_page()
    bad, load = 0, {}
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        for item, err, avg, worst, size in pool.map(check, page['list']):
            print('%-20s mode %d  %s' % (item['name'], item['mode'], err or
                  '%d samples identical, %d cycles of 512 on average, longest interrupt %d' % (len(item['pcm']), avg, worst)))
            bad += bool(err)
            a, w = load.get(item['mode'], (0, 0))
            load[item['mode']] = (max(a, avg), max(w, worst))
    for mode, (avg, worst) in sorted(load.items()):
        if worst >= 512:
            print('FAIL: mode %d does not fit between two samples' % mode)
            bad += 1
        if page['cpu'][mode] != [avg, worst]:
            print('FAIL: CPU[%d] in the page is %s, measured [%d, %d]' % (mode, page['cpu'][mode], avg, worst))
            bad += 1
    if '--default' in sys.argv:
        text = next(i['header'] for i in page['list'] if i['name'] == 'Dzwonek')
        open(SRC + '/synth_patch.h', 'w', encoding='utf-8').write(text)
    print('FAILED' if bad else 'OK')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
