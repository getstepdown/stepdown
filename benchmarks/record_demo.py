#!/usr/bin/env python3
"""Record docs/assets/demo.gif: real commands in a real terminal, with long waits cut.

Setup: ``pip install pyte pillow`` and a folder holding ``banking77.jsonl``, with
{"input": ..., "output": ...} rows from the Banking77 training split (CC-BY-4.0).
Run: ``python benchmarks/record_demo.py FOLDER docs/assets/demo.gif``.
Commands run in FOLDER in a new virtual environment. To record a version that is not
on PyPI yet, set PIP_FIND_LINKS to a folder with its wheel. Output is never edited:
only the time between two screen updates is capped, at MAX_WAIT seconds.
"""

import os
import pty
import select
import subprocess
import sys
import time
from pathlib import Path

import pyte
from PIL import Image, ImageColor, ImageDraw, ImageFont

COLUMNS, ROWS = 104, 31
SIZE, PAD, LINE = (1100, 640), 24, 18.6
MAX_WAIT, KEY_TIME = 1.2, 0.045
BACKGROUND, TEXT = "#101216", "#8b949e"
DOTS = ("#ff5f57", "#febc2e", "#28c840")
COMMANDS = [
    ('pip install -q "stepdown[embed]"', 0.8),
    ("stepdown download-model", 1.6),
    (
        "stepdown audit banking77.jsonl --embedding-model bge-small --encoding-cache \\\n"
        "    --teacher-cost-per-call 0.002 --monthly-calls 1000000 --out audit",
        0.8,
    ),
    ("grep -A2 '^### Error budget' audit/report.md", 3.0),
    (
        "stepdown compile --logs banking77.jsonl --name banking-intent --target-error 0.01 \\\n"
        "    --embedding-model bge-small --encoding-cache --out build",
        0.8,
    ),
    ("stepdown report build/banking-intent | head -16", 6.0),
]


def record(folder):
    """Return [(seconds, screen lines, cursor)] for the whole session."""
    subprocess.run([sys.executable, "-m", "venv", folder / ".venv-demo"], check=True)
    env = dict(
        os.environ,
        PATH=f"{folder / '.venv-demo' / 'bin'}:{os.environ['PATH']}",
        PS1="$ ",
        PS2="> ",
        TERM="xterm",
        COLUMNS=str(COLUMNS),
        LINES=str(ROWS),
        PIP_DISABLE_PIP_VERSION_CHECK="1",
        STEPDOWN_HOME=str(folder / "home"),
    )
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(folder)
        os.execvpe("bash", ["bash", "--norc", "--noprofile", "--noediting"], env)
    import fcntl
    import struct
    import termios

    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLUMNS, 0, 0))
    screen = pyte.Screen(COLUMNS, ROWS)
    stream = pyte.ByteStream(screen)
    frames, clock = [], 0.0

    def snapshot(seconds):
        nonlocal clock
        clock += seconds
        frames.append((clock, list(screen.display), (screen.cursor.x, screen.cursor.y)))

    def pump(until_prompt, limit=7200):
        started = last = time.monotonic()
        while time.monotonic() - started < limit:
            ready, _, _ = select.select([fd], [], [], 0.05)
            if ready:
                stream.feed(os.read(fd, 65536))
                now = time.monotonic()
                snapshot(min(now - last, MAX_WAIT))
                last = now
            elif not until_prompt or screen.display[screen.cursor.y].rstrip() == "$":
                snapshot(min(time.monotonic() - last, MAX_WAIT))
                return
        raise TimeoutError("The command did not finish.")

    pump(True)
    for command, pause in COMMANDS:
        for character in command + "\n":
            os.write(fd, character.encode())
            if character != "\n":
                pump(False)
                clock = frames[-2][0] + KEY_TIME if len(frames) > 1 else clock
                frames[-1] = (clock, *frames[-1][1:])
        pump(True)
        snapshot(pause)
    os.close(fd)
    os.waitpid(pid, 0)
    return frames


def palette():
    """A fixed palette: shades from background to text, plus the three window dots."""
    low, high = ImageColor.getrgb(BACKGROUND), ImageColor.getrgb(TEXT)
    shades = [
        tuple(a + (b - a) * i // 12 for a, b in zip(low, high, strict=True)) for i in range(13)
    ]
    image = Image.new("P", (1, 1))
    image.putpalette([v for c in shades + [ImageColor.getrgb(d) for d in DOTS] for v in c])
    return image


def draw(lines, cursor, font):
    image = Image.new("RGB", SIZE, BACKGROUND)
    canvas = ImageDraw.Draw(image)
    for i, colour in enumerate(DOTS):
        canvas.ellipse((10 + 15 * i, 10, 20 + 15 * i, 20), fill=colour)
    for row, line in enumerate(lines):
        canvas.text((PAD, 2 * PAD + row * LINE), line.rstrip(), font=font, fill=TEXT)
    x = PAD + font.getlength(" ") * cursor[0]
    y = 2 * PAD + cursor[1] * LINE
    canvas.rectangle((x, y, x + 8, y + 16), fill=TEXT)
    return image


def main():
    folder, output = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    frames = record(folder)
    font = ImageFont.truetype("DejaVuSansMono.ttf", 15)
    colours = palette()
    images, durations, start = [], [], 0.0
    for i, (moment, lines, cursor) in enumerate(frames):
        following = frames[i + 1][0] if i + 1 < len(frames) else moment
        if following - start < 0.08 and i + 1 < len(frames):
            continue
        images.append(draw(lines, cursor, font).quantize(palette=colours, dither=0))
        durations.append(max(20, round(1000 * (following - start))))
        start = following
    durations[-1] = 6000
    images[0].save(
        output, save_all=True, append_images=images[1:], duration=durations, loop=0, optimize=True
    )
    print(f"{output}: {len(images)} frames, {sum(durations) / 1000:.0f} s")
    print("\n".join(frames[-1][1]))


if __name__ == "__main__":
    main()
