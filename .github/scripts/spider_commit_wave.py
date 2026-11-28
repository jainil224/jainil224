#!/usr/bin/env python3
"""Spider-Man pixel art that is lit up by your REAL GitHub contributions.

Every square of the artwork belongs to one day of your contribution calendar.
A day with NO commits leaves its patch LIGHT (washed-out); a day with 1+ commits
makes its patch DARK (full, deep colour).

Usage:  python scripts/spider_commit_wave.py <github-username> [output.gif]
Needs:  pip install pillow      (no token - reads the public contribution calendar)
"""
import os, re, sys, urllib.request
from PIL import Image, ImageDraw, ImageFont

USER = sys.argv[1] if len(sys.argv) > 1 else "jainil224"
OUT = sys.argv[2] if len(sys.argv) > 2 else "spider-commit-wave.gif"

# ---- the artwork: 100 x 20 cells, one palette index per cell ----
PALETTE = ['#1e2359', '#35424b', '#9e9e9e', '#ff1717', '#441c1d', '#dedede', '#870f10', '#4244ef', '#ffa617', '#00cdfe']
ART = [
    '2320323203203203203203200000000000000777366666644466666663770000000000000000000000000000000223000223',
    '3323203232032032032032000088000007777773666644400044666666377770000000880000000000000000002323222300',
    '3233232032320320320320000008800000000736664400011100446666637700000008800000000000000230223002300000',
    '2320332320320320320320000000880000077366640011111111004466663777770088000000000000000022300022300022',
    '3203203323203203203200000000080007777366401111111111110046663770000080000000000000000023002230222230',
    '3233232033203203203200000000000000773664011111111111111104666377000000000000000000000232223000230000',
    '0320320032323203203200000000000000773664033331111111133330466377770000000000000000000230230002323002',
    '3323232320033323203200880000000007736640399993111111399923066637000000000088000000002300022223023223',
    '2032033200320033200320088800007777736647395559311113955523046637770000008880000230223000232300232300',
    '0332320323200332332320000888000077736647395555311113555523146663777700888000000022300002300222302302',
    '3203203332003200003320000000000007366447395555231139555523144663770000000000000023220223002323023223',
    '0003232003232000332032000000000777366447395555231139555523144666377000000000000023002230023002230230',
    '0332320333320003200000000000000077366447135555231139555531144466377770000000000002302322230023232322',
    '3200323200032032000000000000000073664449113222311113222311344466377000000000000002302302323230023023',
    '0000032000333232000000000088007773664449711333111111333111344466377700880000000002302302302230232232',
    '0033332033200320000000008880000073664449711111111111111111344446637000088800000002302302302322302302',
    '3320003320003332000000088000000073644444971111111111111113444446637770000880000023023023023023223023',
    '2000003200332000000000000000000776644444971111111111111113444446637700000000000023023023023230232232',
    '0003332323200000000000000000077776644444497111111111111134444446637777700000000230230230230232302322',
    '0332000332000000000000000000000077664444449711111111111344444466377700000000002302302302302302323023'
]
ROWS, COLS = len(ART), len(ART[0])

# ---- two states only ----
# a day with NO commits  -> its patch of the artwork is LIGHT (washed-out)
# a day with 1+ commits  -> its patch is DARK (full, deep colour), however many commits it was
PALE = (205, 213, 224)
LIGHT_WASH = 0.62          # how far toward pale the "no commit" patches go (0..1)
DARK_BOOST = -0.25         # how much the "committed" patches are darkened (negative = darker)
WASH = [LIGHT_WASH] + [DARK_BOOST] * 4          # level 0 = light, levels 1-4 = dark

# ---- look & motion ----
BG = (13, 17, 23)                               # GitHub dark background
CAPTION_COLOR = (139, 148, 158)
PITCH, S, REST, RAD = 16.0, 14.4, 0.955, 0.25
CX0 = CY0 = 16.0
W, H = 1632, 352                                # logical canvas; output = W*K wide
K = 0.5
HOLD_END, CLEAR = 24, 25
D0, DC, DR = 30.3, 0.45, 0.6                    # wave start = D0 + DC*col + DR*row
TIMELINE = 150
GROW = [0.5, 0.64, 0.73, 0.83, 0.91, 0.98, 1.02, 1.05, 1.06, 1.07, 1.06, 1.05, 1.04, 1.03]
STEP, GIF_MS, SS = 0.9, 30, 3


def fetch(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "Mozilla/5.0 (spider-commit-wave)"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")


def parse(html):
    grid = {}
    for tag in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
        i = re.search(r'id="contribution-day-component-(\d+)-(\d+)"', tag)
        lv = re.search(r'data-level="(\d)"', tag)
        if i and lv:
            grid[(int(i.group(1)), int(i.group(2)))] = int(lv.group(1))
    if not grid:
        raise SystemExit("Could not read the contribution calendar (page layout changed?)")
    m = re.search(r"([\d,]+)\s*contributions\s*in the last year", re.sub(r"\s+", " ", html))
    return grid, (m.group(1) if m else None)


def hexrgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def build_cells(grid):
    weeks = max(c for _, c in grid) + 1
    cells = []
    for r in range(ROWS):
        for c in range(COLS):
            day = (min(6, r * 7 // ROWS), min(weeks - 1, c * weeks // COLS))   # which calendar day owns this square
            lv = grid.get(day, 0)
            art = hexrgb(PALETTE[int(ART[r][c])])
            m = WASH[lv]
            if m >= 0: col = tuple(int(art[i] + (PALE[i] - art[i]) * m) for i in range(3))
            else:      col = tuple(int(art[i] * (1 + m)) for i in range(3))
            cells.append(dict(r=r, c=c, col=col, st=D0 + DC * c + DR * r,
                              x=CX0 + c * PITCH, y=CY0 + r * PITCH))
    return cells


def scale_at(st, f):
    if f <= HOLD_END: return REST
    if f < st: return 0.0
    k = f - st
    last = len(GROW) - 1
    if k >= last:
        return REST * GROW[-1] + (REST - REST * GROW[-1]) * min(1.0, k - last)
    i = int(k); u = k - i
    return REST * (GROW[i] + (GROW[i + 1] - GROW[i]) * u)


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
              "DejaVuSans.ttf", "Arial.ttf"):
        try: return ImageFont.truetype(p, size)
        except OSError: pass
    return None


def render(cells, caption, f):
    img = Image.new("RGB", (W * SS, H * SS), BG)
    d = ImageDraw.Draw(img)
    for c in cells:
        s = scale_at(c["st"], f)
        if s <= 0.004: continue
        h = S * s / 2
        al = 1.0 if f < c["st"] else min(1.0, 0.2 + 0.2 * (f - c["st"]))
        col = tuple(int(BG[i] + (c["col"][i] - BG[i]) * al) for i in range(3))
        d.rounded_rectangle([(c["x"] - h) * SS, (c["y"] - h) * SS, (c["x"] + h) * SS, (c["y"] + h) * SS],
                            radius=S * s * RAD * SS, fill=col)
    if caption:
        fnt = font(22 * SS)
        if fnt: d.text(((CX0 - 8) * SS, (CY0 + ROWS * PITCH + 4) * SS), caption, font=fnt, fill=CAPTION_COLOR)
    return img.resize((int(W * K), int(H * K)), Image.LANCZOS)


def main():
    grid, total = parse(fetch(USER))
    cells = build_cells(grid)
    caption = None
    last_st = max(c["st"] for c in cells) + len(GROW) + 1
    n = int(TIMELINE / STEP)
    frames, hold_a, hold_b = [], None, None
    for i in range(n):
        f = i * STEP
        if f <= HOLD_END:                       # identical frames: render once
            hold_a = hold_a or render(cells, caption, 0); frames.append(hold_a)
        elif f >= last_st:
            hold_b = hold_b or render(cells, caption, TIMELINE); frames.append(hold_b)
        else:
            frames.append(render(cells, caption, f))
    sample = Image.new("RGB", (frames[0].width, frames[0].height * 4))
    for j, i in enumerate((45, 60, 75, 140)):
        sample.paste(frames[min(i, n - 1)], (0, j * frames[0].height))
    pal = sample.quantize(colors=160, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in frames]
    os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=GIF_MS, loop=0, optimize=False)
    lv = [grid.get((r, c), 0) for r in range(7) for c in range(max(c for _, c in grid) + 1)]
    print(f"{USER}: levels 0-4 = {[lv.count(i) for i in range(5)]}, total={total}, wrote {OUT}")


if __name__ == "__main__":
    main()
