#!/usr/bin/env python3
import math
import os
import random
import shutil
import signal
import sys
import time

FPS = 20
MAX_SIZE = 44.0
TILT = 0.75
COS_T, SIN_T = math.cos(TILT), math.sin(TILT)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def smooth(t):
    t = clamp(t)
    return t * t * t * (t * (t * 6 - 15) + 10)


def mix(c1, c2, t):
    t = clamp(t)
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def shade(c, k):
    return tuple(min(255, max(0, int(v * k))) for v in c)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.cells = [[None] * w for _ in range(h)]
        self.depth = {}

    def put(self, x, y, ch, color):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.cells[y][x] = (ch, color)

    def put_z(self, x, y, z, ch, color):
        key = (int(round(x)), int(round(y)))
        if z < self.depth.get(key, 1e9):
            self.depth[key] = z
            self.put(key[0], key[1], ch, color)

    def render(self):
        lines = []
        for row in self.cells:
            out, last = [], None
            for cell in row:
                if cell is None:
                    out.append(" ")
                    continue
                ch, color = cell
                if color != last:
                    out.append("\033[38;2;%d;%d;%dm" % color)
                    last = color
                out.append(ch)
            lines.append("".join(out) + "\033[0m")
        return "\n".join(lines)


def draw_petals(cv, cx, cy, s, count, phase, length, width, a0, a1,
                base_col, tip_col, lift=0.0, ramp=":;=+*#%@",
                opened=1.0, lean=0.0, size=1.0):
    nu = int(s * max(length, 1.3) * 1.25) + 6
    nv = int(s * max(width, 0.3) * 2.2) + 4
    cl, sl = math.cos(lean), math.sin(lean)
    for i in range(count):
        phi = phase + math.tau * i / count
        cp, sp = math.cos(phi), math.sin(phi)
        r, h = 0.04, lift
        for j in range(nu + 1):
            u = j / nu
            a = lerp(a0, a1, u)
            r += math.sin(a) * length / nu
            h += math.cos(a) * length / nu
            half = width * max(0.0, math.sin(math.pi * (0.08 + 0.92 * u))) ** 0.7
            light = 0.82 + 0.16 * math.cos(phi - 2.4) + 0.14 * u
            for k in range(nv + 1):
                v = 2.0 * k / nv - 1.0
                off = v * half
                x = r * cp - off * sp
                y = r * sp + off * cp
                z = h + 0.22 * v * v * half
                lon = phi + v * 1.35 * math.pi / count + 0.9 * u
                ring = 0.27 * size * math.sin(math.pi * (0.03 + 0.95 * u))
                x = lerp(ring * math.cos(lon), x, opened)
                y = lerp(ring * math.sin(lon), y, opened)
                z = lerp(0.56 * size * (1 - math.cos(math.pi * u)), z, opened)
                up = z * COS_T + y * SIN_T
                depth = y * COS_T - z * SIN_T
                color = mix(base_col, tip_col, u ** 0.9)
                tone = light - 0.12 * abs(v)
                if abs(v) > 0.88 or u > 0.97:
                    color, ch = mix(color, (255, 225, 240), 0.35), ramp[-4]
                elif abs(v) < 0.07 and u < 0.7:
                    color, ch = shade(color, 0.72), ramp[1]
                else:
                    color = shade(color, tone)
                    ch = ramp[int(clamp((tone - 0.55) / 0.55) * (len(ramp) - 1))]
                color = tuple(c & 0xF8 for c in color)
                sx, up = x * cl + up * sl, up * cl - x * sl
                cv.put_z(cx + sx * s, cy - up * s * 0.5, depth, ch, color)


def draw_center(cv, cx, cy, s, openness, t, spin):
    radius = 0.08 + 0.2 * openness
    n = int((radius * s) ** 2 * 2.5) + 12
    for i in range(n):
        d = math.sqrt((i + 0.5) / n)
        ang = i * 2.39996 + spin
        x, y = radius * d * math.cos(ang), radius * d * math.sin(ang)
        z = 0.14 + 0.12 * (1 - d * d)
        glow = 0.5 + 0.5 * math.sin(t * 2.5 + i * 0.7)
        color = mix((255, 236, 110), (214, 112, 20), d)
        color = shade(color, 0.88 + 0.2 * glow)
        ch = "@" if i % 4 == 0 else ("o" if i % 2 else "*")
        cv.put_z(cx + x * s, cy - (z * COS_T + y * SIN_T) * s * 0.5,
                 y * COS_T - z * SIN_T - 0.02, ch, tuple(c & 0xF8 for c in color))


def draw_head(cv, cx, cy, s, openness, t, spin):
    cv.depth.clear()
    outer = smooth(openness * 1.25)
    middle = smooth((openness - 0.1) * 1.2)
    inner = smooth((openness - 0.25) * 1.34)
    lean = 0.45 * (1 - outer)
    rings = (
        (8, 0.2, 1.05, 0.29, 1.6, 1.25, (190, 20, 110), (255, 135, 200), 0.0, outer, 1.0),
        (7, 0.65, 0.78, 0.22, 1.3, 0.85, (225, 40, 130), (255, 170, 215), 0.03, middle, 0.95),
        (6, 1.2, 0.56, 0.17, 1.1, 0.55, (245, 70, 150), (255, 205, 230), 0.05, middle, 0.9),
        (5, 0.1, 0.4, 0.13, 1.2, 0.5, (255, 100, 170), (255, 230, 240), 0.07, inner, 0.85),
    )
    for count, phase, length, width, a0, a1, base, tip, lift, o, size in rings:
        draw_petals(cv, cx, cy, s, count, phase + spin, length, width,
                    lerp(0.7, a0, o), lerp(-0.5, a1, o), base, tip, lift,
                    opened=o, lean=lean, size=size)
    if inner > 0.05:
        draw_center(cv, cx, cy, s, inner, t, spin)


def draw_fireflies(cv, t):
    rng = random.Random(21)
    for _ in range(max(4, cv.w * cv.h // 220)):
        bx, by = rng.random(), rng.random()
        speed, phase = rng.randint(1, 2) * math.tau / LOOP, rng.uniform(0, math.tau)
        x = int(bx * cv.w + math.sin(t * speed + phase) * 4)
        y = int(by * cv.h + math.cos(t * speed * 2 + phase) * 1.5)
        glow = math.sin(t * speed * 6 + phase)
        if glow > -0.2 and 0 <= x < cv.w and 0 <= y < cv.h and cv.cells[y][x] is None:
            ch = "." if glow < 0.4 else "+" if glow < 0.85 else "*"
            cv.cells[y][x] = (ch, mix((70, 80, 50), (255, 245, 150), glow))


BUD, OPENING, SHOW, CLOSING = 1.5, 4.5, 6.0, 4.0
LOOP = BUD + OPENING + SHOW + CLOSING


def bloom_amount(t):
    t %= LOOP
    if t < BUD:
        return 0.0
    t -= BUD
    if t < OPENING:
        return smooth(t / OPENING)
    t -= OPENING
    if t < SHOW:
        return 1.0
    return 1.0 - smooth((t - SHOW) / CLOSING)


def draw_sparkles(cv, cx, cy, s, t, strength):
    for i in range(36):
        ring = i % 2
        ang = math.tau * i / 36 + (1 - 2 * ring) * t * math.tau * 2 / LOOP
        radius = (1.08 + 0.12 * ring) * s * strength
        x = int(round(cx + radius * math.cos(ang)))
        y = int(round(cy + radius * math.sin(ang) * 0.4))
        twinkle = 0.5 + 0.5 * math.sin(t * math.tau * 12 / LOOP + i * 2.1)
        if (strength > 0.3 and twinkle > 0.25 and 0 <= x < cv.w and 0 <= y < cv.h
                and cv.cells[y][x] is None):
            ch = "*" if twinkle > 0.85 else "+" if twinkle > 0.55 else "."
            cv.cells[y][x] = (ch, mix((150, 60, 130), (255, 225, 245), twinkle))


def make_frame(width, height, t):
    global COS_T, SIN_T
    cv = Canvas(width, height)
    if width < 30 or height < 16:
        msg = "Enlarge window"[:width]
        for i, ch in enumerate(msg):
            cv.put((width - len(msg)) // 2 + i, height // 2, ch, (255, 180, 200))
        return cv.render()

    t %= LOOP
    openness = bloom_amount(t)
    show = smooth((openness - 0.6) / 0.4)
    spin = 2 * math.tau * smooth((t - BUD - 1.0) / (LOOP - BUD - 1.0))
    pulse = math.sin(math.tau * 8 * t / LOOP)
    tilt = TILT + show * (0.22 + 0.16 * math.sin(math.tau * 4 * t / LOOP))
    COS_T, SIN_T = math.cos(tilt), math.sin(tilt)
    s = min(width / 2.6, height * 0.82, MAX_SIZE) * (1 + (0.015 + 0.025 * show) * pulse)
    cx = width / 2.0
    cy = height / 2.0 + s * 0.06
    draw_head(cv, cx, cy, s, openness, t, spin)
    draw_sparkles(cv, cx, cy - s * 0.1, s, t, show)
    draw_fireflies(cv, t)
    return cv.render()


def enable_ansi():
    if os.name != "nt":
        return lambda: None
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.windll.kernel32
    kernel32.GetStdHandle.restype = wintypes.HANDLE
    handle = wintypes.HANDLE(kernel32.GetStdHandle(-11))
    mode = wintypes.DWORD()
    if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        os.system("")
        return lambda: None
    if not kernel32.SetConsoleMode(handle, mode.value | 0x0001 | 0x0004):
        sys.exit("This console lacks ANSI support. Please use Windows Terminal.")
    return lambda: kernel32.SetConsoleMode(handle, mode.value)


def stop(*_):
    raise KeyboardInterrupt


def main():
    if not sys.stdout.isatty():
        sys.exit("Run this script in an interactive terminal.")
    restore = enable_ansi()
    for name in ("SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop)
    out = sys.stdout
    try:
        out.write("\033[?1049h\033[?25l\033[?7l\033[2J")
        start, last_size = time.monotonic(), None
        while True:
            tick = time.monotonic()
            size = shutil.get_terminal_size((80, 24))
            clear = "\033[2J" if size != last_size else ""
            last_size = size
            frame = make_frame(max(1, size.columns - 1), max(1, size.lines), tick - start)
            out.write(clear + "\033[H" + frame)
            out.flush()
            time.sleep(max(0.0, 1.0 / FPS - (time.monotonic() - tick)))
    except KeyboardInterrupt:
        pass
    finally:
        try:
            out.write("\033[0m\033[?7h\033[?25h\033[?1049l")
            out.flush()
        except OSError:
            pass
        restore()


if __name__ == "__main__":
    main()
