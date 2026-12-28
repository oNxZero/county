#!/usr/bin/env python3
"""County: a countdown with big digits in the terminal."""
import argparse
import json
import math
import os
import re
import select
import signal
import subprocess
import sys
import threading
import time

WINDOWS = os.name == "nt"
if WINDOWS:
    import msvcrt
else:
    import termios
    import tty

FLASH_AT_MOST = 5 * 60      # The end flashes: the last fifth of the time, but not more than this many seconds
RED_INTERVAL = 30 * 60      # Flash red once every so many seconds
ADJUST_STEP = 5 * 60        # What the arrow keys add or take away

LOGO = [
    " ██████╗ ██████╗ ██╗   ██╗███╗   ██╗████████╗██╗   ██╗",
    "██╔════╝██╔═══██╗██║   ██║████╗  ██║╚══██╔══╝╚██╗ ██╔╝",
    "██║     ██║   ██║██║   ██║██╔██╗ ██║   ██║    ╚████╔╝ ",
    "██║     ██║   ██║██║   ██║██║╚██╗██║   ██║     ╚██╔╝  ",
    "╚██████╗╚██████╔╝╚██████╔╝██║ ╚████║   ██║      ██║   ",
    " ╚═════╝ ╚═════╝  ╚═════╝ ╚═╝  ╚═══╝   ╚═╝      ╚═╝   ",
]

PAUSED = [
    "██████╗  █████╗ ██╗   ██╗███████╗███████╗██████╗ ",
    "██╔══██╗██╔══██╗██║   ██║██╔════╝██╔════╝██╔══██╗",
    "██████╔╝███████║██║   ██║███████╗█████╗  ██║  ██║",
    "██╔═══╝ ██╔══██║██║   ██║╚════██║██╔══╝  ██║  ██║",
    "██║     ██║  ██║╚██████╔╝███████║███████╗██████╔╝",
    "╚═╝     ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚══════╝╚═════╝ ",
]

EXPIRED = [
    "███████╗██╗  ██╗██████╗ ██╗██████╗ ███████╗██████╗ ",
    "██╔════╝╚██╗██╔╝██╔══██╗██║██╔══██╗██╔════╝██╔══██╗",
    "█████╗   ╚███╔╝ ██████╔╝██║██████╔╝█████╗  ██║  ██║",
    "██╔══╝   ██╔██╗ ██╔═══╝ ██║██╔══██╗██╔══╝  ██║  ██║",
    "███████╗██╔╝ ██╗██║     ██║██║  ██║███████╗██████╔╝",
    "╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝╚═╝  ╚═╝╚══════╝╚═════╝ ",
]

DIGITS = {
    "0": [" ██████╗ ", "██╔═████╗", "██║██╔██║", "████╔╝██║", "╚██████╔╝", " ╚═════╝ "],
    "1": ["   ██╗   ", "  ███║   ", "  ╚██║   ", "   ██║   ", "   ██║   ", "   ╚═╝   "],
    "2": ["██████╗  ", "╚════██╗ ", " █████╔╝ ", "██╔═══╝  ", "███████╗ ", "╚══════╝ "],
    "3": ["██████╗  ", "╚════██╗ ", " █████╔╝ ", " ╚═══██╗ ", "██████╔╝ ", "╚═════╝  "],
    "4": ["██╗  ██╗ ", "██║  ██║ ", "███████║ ", "╚════██║ ", "     ██║ ", "     ╚═╝ "],
    "5": ["███████╗ ", "██╔════╝ ", "███████╗ ", "╚════██║ ", "███████║ ", "╚══════╝ "],
    "6": [" ██████╗ ", "██╔════╝ ", "███████╗ ", "██╔═══██╗", "╚██████╔╝", " ╚═════╝ "],
    "7": ["███████╗ ", "╚════██║ ", "    ██╔╝ ", "   ██╔╝  ", "   ██║   ", "   ╚═╝   "],
    "8": [" █████╗  ", "██╔══██╗ ", "╚█████╔╝ ", "██╔══██╗ ", "╚█████╔╝ ", " ╚════╝  "],
    "9": [" █████╗  ", "██╔══██╗ ", "╚██████║ ", " ╚═══██║ ", " █████╔╝ ", " ╚════╝  "],
    ":": ["    ", " ██ ", "    ", "    ", " ██ ", "    "],
}

HELP = """Usage:
  county [TIME]
  county -h | --help

Flags:
  TIME                  How long: 10:00, 1:30:00, 25m or 1h30m. A number alone means seconds
  -d,  --duration TIME  The same
  -h,  --help           Show this help and exit

Controls:
  [UP] / [DOWN]         Add or take away 5 minutes, up to the time you started with
  [SPACE]               Pause or resume
  [R]                   Start over
  [Q]                   Quit

Examples:
  county
  county 25m
  county -d 01:30:00
"""


def seconds(text):
    """10:00, 1:30:00, 25m, 1h30m or 90. None when it is something else"""
    text = text.strip().lower().replace(" ", "")
    if re.fullmatch(r"[0-9]{1,6}(:[0-9]{1,6}){0,2}", text):
        total = 0
        for part in text.split(":"):
            total = total * 60 + int(part)
        return total
    found = re.fullmatch(r"(?:([0-9]{1,6})h)?(?:([0-9]{1,6})m(?:in)?)?(?:([0-9]{1,6})s)?", text)
    if not text or not found:
        return None
    h, m, s = (int(v or 0) for v in found.groups())
    return h * 3600 + m * 60 + s


def problem_with(total):
    if not total:
        return "Try 10:00, 1:30:00 or 25m"
    return "99:59:59 is the most" if total >= 360000 else ""


def clock(left, hours=False):
    left = math.ceil(left)
    text = f"{left // 60 % 60:02}:{left % 60:02}"
    return f"{left // 3600:02}:{text}" if hours or left >= 3600 else text


# Colours

def rgb(text):
    return int(text.lstrip("#"), 16)


def mix(a, b, t):
    """a, with t of b in it"""
    out = 0
    for shift in (16, 8, 0):
        x, y = a >> shift & 255, b >> shift & 255
        out |= round(x + (y - x) * t) << shift
    return out


def apart(a, b):
    return sum(abs((a >> s & 255) - (b >> s & 255)) for s in (16, 8, 0))


class Colours:
    """The colours of the wallpaper in Caelestia, else the ones of the terminal, else some that always work"""

    def __init__(self, asked):
        state = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
        self.file = os.path.join(state, "caelestia", "scheme.json") if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") else None
        self.asked = asked
        self.seen = None
        self.seen_before = False
        self.checked = 0
        self.use(self.find())

    def find(self):
        if self.file:
            try:
                self.seen = os.stat(self.file).st_mtime_ns
                with open(self.file, encoding="utf-8") as f:
                    c = json.load(f)["colours"]
                found = [rgb(c[k]) for k in ("surface", "onSurface", "primary", "error", "term3", "term2")]
                if self.seen_before or apart(self.asked.get("back", found[0]), found[0]) < 90:
                    self.seen_before = True
                    return found
                self.file = None  # This terminal does not follow the wallpaper
            except (OSError, ValueError, KeyError, TypeError):
                pass
        a = self.asked
        back, text = a.get("back", 0x11131A), a.get("text", 0xE6E9EF)
        return [back, text, a.get(4, 0x82B0EE), a.get(1, 0xF0737C), a.get(3, 0xE8CD80), a.get(2, 0x8BD17C)]

    def changed(self):
        """True when there is a new wallpaper"""
        now = time.monotonic()
        if not self.file or now - self.checked < 0.4:
            return False
        self.checked = now
        try:
            if os.stat(self.file).st_mtime_ns == self.seen:
                return False
        except OSError:
            return False
        self.use(self.find())
        return True

    def use(self, colours):
        self.back, self.text, self.main, self.bad, self.fair, self.good = colours
        self.dim = mix(self.text, self.back, 0.3 if self.back & 255 > 128 else 0.45)  # On white it needs to be stronger
        self.line = mix(self.text, self.back, 0.78)


# The screen: only what changed is sent to the terminal

class Screen:
    def __init__(self, width, height, back):
        self.width, self.height = width, height
        self.back = back
        self.layers = {"text": {}}  # The later ones cover the others
        self.shown = [None] * (width * height)
        self.dirty = set(range(width * height))
        term = os.environ.get("TERM", "")
        self.full = WINDOWS or os.environ.get("COLORTERM") in ("truecolor", "24bit") or "kitty" in term or "direct" in term
        self.codes = {}

    def layer(self, name, lines):
        """lines: (x, y, [(text, colour, bold)])"""
        new = {}
        for x, y, parts in lines:
            if not 0 <= y < self.height:
                continue
            for text, colour, bold in parts:
                for ch in text:
                    if 0 <= x < self.width:
                        new[y * self.width + x] = (ch, colour, -1, bold)
                    x += 1
        self.show(name, new)

    def show(self, name, new):
        old = self.layers.get(name, {})
        if new != old:
            self.dirty.update(i for i in {*old, *new} if old.get(i) != new.get(i))
            self.layers[name] = new

    def code(self, colour, ground):
        key = (colour, ground)
        if key not in self.codes:
            kind = 48 if ground else 38
            if colour < 0:
                text = f"{kind + 1}"
            elif self.full:
                text = f"{kind};2;{colour >> 16 & 255};{colour >> 8 & 255};{colour & 255}"
            else:
                r, g, b = (colour >> s & 255 for s in (16, 8, 0))
                if max(r, g, b) - min(r, g, b) < 12:
                    grey = round(((r + g + b) / 3 - 8) / 10)
                    text = f"{kind};5;{232 + min(23, max(0, grey))}"
                else:
                    r, g, b = (0 if v < 48 else 1 if v < 115 else (v - 35) // 40 for v in (r, g, b))
                    text = f"{kind};5;{16 + 36 * r + 6 * g + b}"
            self.codes[key] = text
        return self.codes[key]

    def draw(self):
        out = []
        width, last, style = self.width, -2, None
        layers = [l for l in self.layers.values() if l]
        for i in sorted(self.dirty):
            for layer in reversed(layers):
                if i in layer:
                    cell = layer[i]
                    break
            else:
                cell = (" ", -1, -1, False)
            if cell == self.shown[i]:
                continue
            self.shown[i] = cell
            if i != last + 1 or i % width == 0:
                out.append(f"\x1b[{i // width + 1};{i % width + 1}H")
            if cell[1:] != style:
                style = cell[1:]
                out.append(f"\x1b[{1 if cell[3] else 22};{self.code(cell[1], False)};{self.code(cell[2], True)}m")
            out.append(cell[0])
            last = i
        self.dirty.clear()
        if out:
            sys.stdout.write("\x1b[?2026h" + "".join(out) + "\x1b[?2026l")  # All at once, so nothing flickers
            sys.stdout.flush()


class Terminal:
    """Keys in, and the terminal as it was afterwards"""

    def __enter__(self):
        self.asked = {}
        if WINDOWS:
            os.system("")  # Switches the colour codes on
            sys.stdout.reconfigure(encoding="utf-8")
        else:
            self.fd = sys.stdin.fileno()
            self.before = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
            self.ask()
        sys.stdout.write("\x1b[?25l")
        sys.stdout.flush()
        return self

    def page(self, on):
        """An empty page of its own. Afterwards everything that was there before is back"""
        sys.stdout.write("\x1b[?1049h\x1b[?7l\x1b[2J" if on else "\x1b[0m\x1b[?7h\x1b[?1049l")
        sys.stdout.flush()

    def __exit__(self, *_):
        sys.stdout.write("\x1b[0m\x1b[?7h\x1b[?25h")
        sys.stdout.flush()
        if not WINDOWS:
            termios.tcsetattr(self.fd, termios.TCSAFLUSH, self.before)

    def ask(self):
        """Which colours does the terminal have? The last question is one that every terminal answers"""
        sys.stdout.write("\x1b]10;?\x07\x1b]11;?\x07" + "".join(f"\x1b]4;{n};?\x07" for n in range(1, 5)) + "\x1b[c")
        sys.stdout.flush()
        answer, end = b"", time.monotonic() + 0.4
        while time.monotonic() < end and not re.search(rb"\x1b\[\?[\d;]*c", answer):
            if select.select([self.fd], [], [], 0.05)[0]:
                answer += os.read(self.fd, 4096)
        for what, r, g, b in re.findall(rb"\x1b\](10|11|4;\d+);rgb:([0-9a-fA-F]+)/([0-9a-fA-F]+)/([0-9a-fA-F]+)", answer):
            colour = int(b"".join((v * 2)[:2] for v in (r, g, b)), 16)
            self.asked[{b"10": "text", b"11": "back"}.get(what) or int(what[2:])] = colour

    def keys(self):
        found = []
        if WINDOWS:
            while msvcrt.kbhit():
                k = msvcrt.getwch()
                if k in "\x00\xe0":
                    k = {"H": "up", "P": "down"}.get(msvcrt.getwch(), "")
                found.append({"\r": "enter", "\t": "tab", "\b": "back", "\x1b": "esc", "\x03": "esc"}.get(k, k))
            return found
        data = b""
        while select.select([self.fd], [], [], 0)[0]:
            more = os.read(self.fd, 1024)
            if not more:
                return ["esc"]  # The terminal is gone
            data += more
        for k in re.findall(r"\x1b[\[O][\d;]*[A-Za-z~]|.", data.decode("utf-8", "ignore"), re.S):
            if len(k) > 1:
                found.append({"A": "up", "B": "down", "Z": "up"}.get(k[-1], ""))
            else:
                found.append({"\n": "enter", "\r": "enter", "\t": "tab", "\x7f": "back", "\b": "back", "\x1b": "esc"}.get(k, k))
        return found


# The screen

class App:
    def __init__(self, terminal, args):
        self.terminal, self.args = terminal, args
        self.colours = Colours(terminal.asked)
        self.problem = ""

    def size_now(self):
        try:
            return tuple(os.get_terminal_size(sys.stdout.fileno()))
        except OSError:
            return 80, 24

    def fit(self):
        """A new screen for the size the window has now. Waits while that is too small. False to quit"""
        while True:
            self.size = self.size_now()
            sys.stdout.write("\x1b[0m\x1b[2J")
            self.screen = Screen(*self.size, self.colours.back)
            if self.size[0] >= 34 and self.size[1] >= 12:
                return True
            text = "Make this window bigger"[:self.size[0]]
            self.screen.layer("text", [((self.size[0] - len(text)) // 2, self.size[1] // 2, [(text, self.colours.text, True)])])
            self.screen.draw()
            while self.size_now() == self.size:
                if {"q", "Q", "esc"} & set(self.terminal.keys()):
                    return False
                time.sleep(0.05)

    def middle(self, y, parts):
        return max(0, (self.size[0] - sum(len(p[0]) for p in parts)) // 2), y, parts

    def centre(self, groups, y):
        """As many of them as fit, with the same space between"""
        def long(g):
            return sum(len(p[0]) for p in g)
        while len(groups) > 1 and sum(map(long, groups)) + 3 * (len(groups) - 1) > self.size[0] - 2:
            groups = groups[:-1]
        parts = []
        for g in groups:
            parts += ([("   ", 0, False)] if parts else []) + g
        return self.middle(y, parts)

    def frame(self, x, y, wide, high, colour):
        """Lines of a box, with room for wide x high in it"""
        out = [(x, y, [("╭" + "─" * wide + "╮", colour, False)]), (x, y + high + 1, [("╰" + "─" * wide + "╯", colour, False)])]
        for i in range(high):
            out += [(x, y + 1 + i, [("│", colour, False)]), (x + wide + 1, y + 1 + i, [("│", colour, False)])]
        return out

    def form(self, rows, take, work=None):
        """rows: [name, text, shown while empty, only digits]. take(texts) says what is wrong with them, work() what went
        wrong while it looked something up. False to quit"""
        at, busy, answer = 0, None, []
        while self.fit():
            begin = time.monotonic()
            while self.size_now() == self.size:
                now = time.monotonic()
                for key in self.terminal.keys():
                    if key == "esc":
                        return False
                    if busy:
                        continue
                    if key in ("down", "tab"):
                        at = (at + 1) % len(rows)
                    elif key == "up":
                        at = (at - 1) % len(rows)
                    elif key == "back":
                        rows[at][1] = rows[at][1][:-1]
                    elif key == "enter":
                        self.problem = take([r[1].strip() for r in rows])
                        if not self.problem and not work:
                            return True
                        if not self.problem:
                            answer = []
                            busy = threading.Thread(target=lambda: answer.append(work()), daemon=True)
                            busy.start()
                    elif len(key) == 1 and key.isprintable() and len(rows[at][1]) < (6 if rows[at][3] else 200) and (key.isdecimal() or not rows[at][3]):
                        rows[at][1] += key
                        self.problem = ""
                if busy and answer:
                    busy, self.problem = None, answer[0]
                    if not self.problem:
                        return True
                if self.colours.changed():
                    self.screen.codes.clear()
                self.draw_form(rows, at, busy, now - begin)
                self.screen.draw()
                time.sleep(max(0.001, 1 / 40 - (time.monotonic() - now)))
        return False

    def draw_form(self, rows, at, busy, t):
        c, (width, height) = self.colours, self.size
        big = width >= len(LOGO[0]) + 4 and height >= len(rows) + 14
        logo = LOGO if big else ["c o u n t y"] if height >= len(rows) + 9 else []
        wide = min(46, width - 4)
        x, y = (width - wide - 2) // 2, max(0, (height - len(logo) - len(rows) - 5) // 2)
        out = []
        for i, line in enumerate(logo):
            parts = []
            for j, ch in enumerate(line):
                wave = 0.5 + 0.5 * math.sin((j + i * 2) * 0.13 - t * 2)
                parts.append((ch, mix(c.main, c.back, round(wave * 12) * 0.035 + (0.35 if big and ch != "█" else 0)), True))
            out.append(self.middle(y + i, parts))
        y += len(logo) + 1 if logo else 0
        out += self.frame(x, y, wide, len(rows), c.line)
        for i, (name, text, empty, _) in enumerate(rows):
            here = i == at
            room = wide - 17
            mark = [("▏", c.main, True)] if here and t * 1.6 % 1 < 0.6 else [(" ", 0, False)]
            value = [(text[-room:], c.text, True)] + mark if text else (mark if here else []) + [(empty[:room], c.dim if here else c.line, False)]
            out.append((x + 1, y + 1 + i, [(" ❯ " if here else "   ", c.main, True), (f"{name:<12}", c.text if here else c.dim, here)] + value))
        y += len(rows) + 2
        if busy:
            out.append(self.middle(y, [("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"[int(t * 12) % 10], c.main, True), (" looking it up", c.dim, False)]))
        elif self.problem:
            out.append(self.middle(y, [(self.problem[:width - 2], c.bad, True)]))
        keys = [[("Enter", c.main, True), (" start", c.dim, False)], [("Esc", c.main, True), (" quit", c.dim, False)]]
        if len(rows) > 1:
            keys.insert(1, [("↑↓", c.main, True), (" change", c.dim, False)])
        out.append(self.centre(keys, min(height - 1, y + 1)))
        self.screen.layer("text", out)

    # The countdown

    def run(self, total):
        self.total = self.left = float(total)
        self.paused = False
        self.over = None  # Since when it has been over
        self.flash = (0, None)  # Until when, in which colour
        last = time.monotonic()
        while self.fit():
            while self.size_now() == self.size:
                now = time.monotonic()
                gone, last = now - last, now
                for key in self.terminal.keys():
                    key = key.lower()
                    if key in ("q", "esc"):
                        return
                    if key in ("up", "down"):
                        self.left = max(0.0, min(self.total, self.left + (ADJUST_STEP if key == "up" else -ADJUST_STEP)))
                        self.flash = (now + 0.7, "good" if key == "up" else "red")
                        if self.left:
                            self.over = None
                    elif key == " " and self.over is None:
                        self.paused = not self.paused
                    elif key == "r":
                        self.left, self.paused, self.over, self.flash = self.total, False, None, (0, None)
                if not self.paused and self.over is None:
                    before = self.left
                    self.left = max(0.0, before - gone)
                    if math.ceil(before / RED_INTERVAL) != math.ceil(self.left / RED_INTERVAL) and self.left and before < self.total:
                        self.flash = (now + 1, "red")
                    if not self.left:
                        self.over = now
                        self.tell()
                if self.colours.changed():
                    self.screen.codes.clear()
                self.draw(now)
                self.screen.draw()
                time.sleep(max(0.001, 1 / 40 - (time.monotonic() - now)))

    def tell(self):
        """A message on the desktop, for when this window is not in sight"""
        if not WINDOWS:
            try:
                subprocess.Popen(["notify-send", "-a", "County", "-i", "alarm-symbolic", "Time is up", f"{clock(self.total)} are over"],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                pass

    def draw(self, now):
        c, (width, height) = self.colours, self.size
        reds = (c.bad, 0xE01B24, 0x8E0F18)
        red = next((r for r in reds if apart(r, c.main) > 130), max(reds, key=lambda r: apart(r, c.main)))
        good = c.good if apart(c.good, c.main) > 130 else c.text
        hours = self.total >= 3600
        if self.over is not None:
            t = now - self.over
            rows, small, colour = EXPIRED, "Expired", red if t > 1.5 or int(t / 0.15) % 2 == 0 else c.main
            below = [[(clock(self.total), c.text, True), (" ended ", c.dim, False), (clock(int(t)), c.text, True), (" ago", c.dim, False)]]
            keys = [("R", "restart"), ("Q", "quit")]
        elif self.paused:
            rows, small, colour = PAUSED, "Paused", c.main
            below = [[(clock(self.left, hours), c.text, True), (" left", c.dim, False)]]
            keys = [("Space", "resume"), ("R", "restart"), ("Q", "quit")]
        else:
            small = clock(self.left, hours)
            rows = [" ".join(DIGITS[ch][i] for ch in small) for i in range(6)]
            colour = c.main
            if now < self.flash[0]:
                colour = good if self.flash[1] == "good" else red
            elif self.left <= min(FLASH_AT_MOST, self.total / 5) and math.ceil(self.left) % 2 == 0:
                colour = red
            wide = min(len(rows[0]), width - 4)
            full = self.left / self.total * wide
            whole = int(full)
            half = "╸" if full - whole >= 0.5 else ""
            ends = time.strftime("%H:%M", time.localtime(time.time() + self.left))
            below = [[("━" * whole + half, colour, False), ("━" * (wide - whole - len(half)), c.line, False)], [],
                     [("Ends at ", c.dim, False), (ends, c.text, True), ("   of ", c.dim, False), (clock(self.total), c.text, True)]]
            keys = [("↑↓", "5 minutes"), ("Space", "pause"), ("R", "restart"), ("Q", "quit")]
        big = width >= len(rows[0]) + 4 and height >= len(below) + 11
        if not big:
            rows = [small]
        y = (height - len(rows) - len(below) - 1) // 2
        out = []
        for i, row in enumerate(rows):
            out.append(self.middle(y + i, [(ch, colour if ch == "█" or not big else mix(colour, c.back, 0.5), True) for ch in row]))
        for i, parts in enumerate(below):
            out.append(self.middle(y + len(rows) + 1 + i, parts))
        out.append(self.centre([[(k, c.main, True), (f" {what}", c.dim, False)] for k, what in keys], height - 2))
        self.screen.layer("text", out)


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        print(HELP)
        return
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("time", nargs="?")
    p.add_argument("-d", "--duration")
    args = p.parse_args()
    asked = args.duration or args.time
    total = seconds(asked) if asked is not None else None
    if asked is not None and problem_with(total):
        sys.exit(f"county: {problem_with(total)}")
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        sys.exit("county: this needs a terminal")

    def stop(*_):
        sys.exit(0)
    signal.signal(signal.SIGTERM, stop)
    if not WINDOWS:
        signal.signal(signal.SIGHUP, stop)
    with Terminal() as terminal:
        terminal.page(True)
        try:
            app = App(terminal, args)
            rows = [["Time", "", "10:00, 1:30:00 or 25m", False]]
            if total or app.form(rows, lambda texts: problem_with(seconds(texts[0]))):
                app.run(total or seconds(rows[0][1]))
        except KeyboardInterrupt:
            pass
        finally:
            terminal.page(False)


if __name__ == "__main__":
    main()
