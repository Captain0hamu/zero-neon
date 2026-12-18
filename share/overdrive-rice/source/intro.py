"""One terminal's worth of boot noise. Never read or discard typed input."""
import math
import random
import shutil
import sys
import time

if not sys.stdout.isatty():
    sys.exit()

esc = "\033["
palette = [51, 45, 99, 135, 201, 198, 208, 226]
title = [
    " ▄▀▀▄ █  █ █▀▀▀ █▀▀▄ █▀▀▄ █▀▀▄ ▀█▀ █  █ █▀▀▀",
    " █  █ ▀▄▄▀ █▀▀  █▄▄▀ █  █ █▄▄▀  █  ▀▄▄▀ █▀▀ ",
    " ▀▄▄▀  ▀▀  ▀▄▄▄ █  █ █▄▄▀ █  █ ▄█▄  ▀▀  ▀▄▄▄",
]


def color(i):
    return f"{esc}1;38;5;{palette[i % len(palette)]}m"


def draw(t):
    cols, rows = shutil.get_terminal_size()
    w = min(cols - 2, 74)
    h = min(rows - 8, 15)
    if w < 46 or h < 5:
        return False
    x = (cols - w) // 2 + 1
    y = max(1, (rows - h - 7) // 2)
    out = [esc + "H"]
    # Project a slowly uncoiling pair of interlocked neon rings onto a cell grid.
    grid = [[" "] * w for _ in range(h)]
    a = t * 2.9
    for ring in range(2):
        for j in range(220):
            u = math.tau * j / 220
            px = math.cos(u) + (ring - .5) * 1.15
            py, pz = (math.sin(u), 0) if ring else (0, math.sin(u))
            v = px * math.cos(a) + pz * math.sin(a)
            z = pz * math.cos(a) - px * math.sin(a)
            b = a * .65
            r = py * math.cos(b) - z * math.sin(b)
            depth = py * math.sin(b) + z * math.cos(b)
            cx = int(w / 2 + v * h * .81)
            cy = int(h / 2 + r * h * .29)
            if 0 <= cy < h and 0 <= cx < w:
                grid[cy][cx] = color(ring * 4 + int((depth + 2) * .9)) + ".:+*#@"[int((depth + 2) * 1.45)]
    for i, row in enumerate(grid):
        out += [f"{esc}{y+i};{x}H", "".join(row)]
    for i, line in enumerate(title):
        noise = max(0, 1 - t * 1.6)
        offset = int(noise * random.randint(-4, 4))
        out += [f"{esc}{y+h+i+1};1H{esc}2K{esc}{max(1,(cols-len(line))//2+offset)}G"]
        for j, ch in enumerate(line):
            out += [color(int(j / 7 + t * 3)), random.choice("01#/░▒╳") if random.random() < noise else ch]
    label = ["DECODING  //  SIGNAL LOST", "RENDERING  //  EXTRA RAM", "ARCH LIVE  //  READY"][min(2, int(t * 1.2))]
    out += [f"{esc}{y+h+5};{x}H", color(7), label.center(w), esc + "0m"]
    sys.stdout.write("".join(out))
    sys.stdout.flush()
    return True


try:
    print("\033[?1049h\033[?25l\033[2J", end="", flush=True)
    start = time.monotonic()
    while (t := time.monotonic() - start) < 2.65 and draw(t):
        time.sleep(1 / 28)
except KeyboardInterrupt:
    pass
finally:
    print("\033[0m\033[?25h\033[?1049l", end="", flush=True)
