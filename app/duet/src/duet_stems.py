"""The score of the mixing film as four pieces, so that the wait can be as long as the picture takes without the music going back.

  python app/duet/src/duet_stems.py        (needs numpy and ffmpeg; writes app/duet/audio/*.flac)

duet_score.py is the one take it comes from (18.5 s, the film without a wait). Here the same notes are laid out as
  intro   0 s .. 6.88 s (five bars) and then the waiting waltz once through; every sound effect before the stir
  loop    the waiting waltz, eight bars, written round: its last notes ring into its first bar, so it repeats without a seam
  stir    one lap of the ladle (2.18 s): two strokes through the water, the bubble that pops, small bubbling
  finale  from the moment the ladle is lifted (9.24 s of the film) to the end: the held breath, the bottle, the drop, the new look
The film plays intro, then loop for as long as it waits, a stir on every lap, and the finale when the ladle comes out.
Times are whole samples (a bar is 64512 samples at 48 kHz) and the files are lossless, so the pieces meet on the sample."""
import subprocess
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "audio"
RATE = 48000
BEAT = .448
BAR = 3 * BEAT                      # 1.344 s = 64512 samples
START = .16
LOOP_AT = START + 5 * BAR           # 6.88 s: the waiting waltz begins on a bar line, a little before the ladle is in
LOOP_BARS = 8
LIFT = 9.24                         # the ladle comes out: the finale is laid from here
LAP = 2.18
END = 18.5
n_of = lambda sec: int(round(sec * RATE))


class Take:
    def __init__(self, seconds, round_=False):
        self.a = np.zeros((n_of(seconds), 2)); self.round = round_

    def put(self, t, v, pan=0.0):
        start = n_of(t); st = np.array([1 - pan * .7, 1 + pan * .7]); n = len(self.a)
        if self.round:
            idx = (start + np.arange(len(v))) % n
            np.add.at(self.a, idx, v[:, None] * st)
            return
        if start < 0:
            v = v[-start:]; start = 0
        m = min(len(v), n - start)
        if m > 0:
            self.a[start:start + m] += v[:m, None] * st

    def tone(self, start, note, vol=.07, dec=.27, pan=0.0, mode=0):
        pitch = 440 * 2 ** ((note - 69) / 12)
        t = np.arange(int(RATE * dec * 5)) / RATE
        attack = [.004, .006, .032, .005][mode]
        p = np.pi * 2 * pitch * t
        if mode == 0: v = np.sin(p + .04 * np.sin(12 * t)) + .32 * np.sin(p * 2.002) * np.exp(-t * 12) + .13 * np.sin(p * 3.01) * np.exp(-t * 26)
        if mode == 1: v = np.sin(p) + .22 * np.sin(p * 2.01) * np.exp(-t * 4) + .18 * np.sin(p * 3.994) * np.exp(-t * 3)
        if mode == 2: v = np.sin(p + .07 * np.sin(t * 25)) + .09 * np.sin(p * 3 + .3)
        if mode == 3: v = np.sin(p) + .42 * np.sin(2 * p) * np.exp(-t * 14) + .16 * np.sin(p * 3) * np.exp(-t * 25)
        self.put(start, v * (1 - np.exp(-t / attack)) * np.exp(-t / dec) * vol, pan)

    def bloop(self, at, freq=380, vol=.14, d=.13, pan=.02, ratio=2.9):
        t = np.arange(int(RATE * d)) / RATE
        w = np.cumsum(np.pi * 2 * (freq * (1 + (ratio - 1) * (t / d) ** 1.7)) / RATE)
        self.put(at, (np.sin(w) + .13 * np.sin(2 * w)) * vol * np.exp(-t * 2.3 / d) * np.minimum(1, t / .004) * np.minimum(1, (d - t) / .014), pan)

    def brush(self, rng, t, d, vol, pan=0.0, div=20):
        v = np.convolve(rng.normal(size=int(d * RATE)), np.hanning(div) / div, 'same')
        self.put(t, v * np.sin(np.linspace(0, np.pi, len(v))) ** 2 * vol, pan)

    def finish(self, fade=0):
        raw = self.a.copy()
        for d, g in [(.063, .125), (.127, .102), (.174, .091), (.257, .076), (.342, .058)]:      # the room: five short answers from the other side
            m = int(RATE * d)
            if self.round: self.a += np.roll(raw[:, ::-1], m, axis=0) * g
            else: self.a[m:] += raw[:-m, ::-1] * g
        if fade: self.a[-fade:] *= np.linspace(1, 0, fade)[:, None]
        return np.tanh(self.a * 2.35)


def bar(take, rng, start, bass, tri, pad=False, last=False):
    take.tone(start, bass, .106, .266, -.19, 3)
    take.tone(start + .018, bass + 12, .034, .16, -.15)
    for b in (1, 2):
        if last and b == 2: continue
        for k, n in enumerate(tri):
            take.tone(start + b * BEAT + k * .018 + rng.uniform(-.01, .01), n, .044 - (b - 1) * .009, .116, .29 - .12 * k)
    if pad:
        for k, n in enumerate(tri[:2]): take.tone(start + .03, n, .023, .54, .25 * k - .24, 2)


def tune(take, at, notes, first=0):
    for i, (u, n) in enumerate(notes, first):
        t = at + BEAT * u
        take.tone(t, n, .084 if i % 4 == 0 else .065, .19 if n < 80 else .32, .12 * np.sin(i), 1 if i % 4 == 0 else 0)
        take.tone(t + .018, n - 12, .037, .206, -.15, 2)


CHORDS = [(48, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69]),
          (50, [62, 65, 69]), (43, [59, 62, 67]), (48, [60, 64, 67]), (47, [59, 62, 67]),
          (45, [60, 64, 69]), (43, [59, 62, 67]), (41, [60, 65, 69]), (43, [59, 62, 67]), (48, [60, 64, 67])]
MEL = [(0, 76), (1, 79), (1.5, 76), (2, 72), (3.15, 74), (4, 71), (6, 72), (7, 76), (7.5, 79), (8, 81), (9, 77), (10.5, 76), (12, 74), (13, 77), (13.5, 81), (14.5, 79),
       (15, 74), (16, 71), (17.5, 74), (18, 76), (19, 79), (19.5, 76), (20, 72),
       (24, 81), (25, 76), (26, 72), (27, 71), (30.5, 72), (31, 76), (31.5, 79), (32, 81), (33, 79), (34, 74), (35, 71), (36, 72), (36.5, 76), (37, 79), (38, 84)]
# The waiting waltz. Its first two bars are bars 6 and 7 of the take, so a mix that is quick hears what it always heard.
WAIT_CHORDS = [CHORDS[5], CHORDS[6], (45, [60, 64, 69]), (41, [60, 65, 69]), (50, [62, 65, 69]), (43, [59, 62, 67]), (48, [60, 64, 67]), (41, [60, 65, 69])]
WAIT_PADS = (0, 3, 5)
WAIT_MEL = [(0, 74), (1, 71), (2.5, 74), (3, 76), (4, 79), (4.5, 76), (5, 72),              # as in the take
            (6, 76), (7.5, 72), (8, 69), (9, 72), (10, 77), (11, 76),
            (12, 74), (13.5, 77), (14, 81), (15, 79), (16, 74), (17.5, 71),
            (18, 72), (19, 76), (20, 79), (21, 81), (22.5, 77), (23, 72)]


def waltz(take, at):
    rng = np.random.default_rng(31)
    for j, (bass, tri) in enumerate(WAIT_CHORDS):
        bar(take, rng, at + j * BAR, bass, tri, pad=j in WAIT_PADS)
    tune(take, at, WAIT_MEL, first=16)


def intro():
    t = Take(LOOP_AT + LOOP_BARS * BAR); rng = np.random.default_rng(83)
    for j in range(5):
        bar(t, rng, START + j * BAR, *CHORDS[j], pad=j in (0, 3))
    tune(t, START, [m for m in MEL if m[0] < 15])
    waltz(t, LOOP_AT)
    t.brush(rng, 1.93, .46, .082, -.33)
    for at, p in [(2.49, 310), (5.36, 340), (5.46, 680), (5.57, 510)]: t.bloop(at, p, .18, .15)
    for _ in range(5): t.bloop(rng.uniform(6.41, 7.0), rng.uniform(316, 970), rng.uniform(.014, .054), rng.uniform(.046, .135), rng.uniform(-.35, .35))
    t.brush(rng, 6.67, .63, .074, 0, 82)
    t.tone(3.58, 88, .095, .24, .39, 1); t.tone(3.68, 91, .06, .23, .38, 1)
    for at in [4.52, 4.79]: t.brush(rng, at, .14, .09, .42, 36)
    t.bloop(4.53, 553, .086, .17, .45, .53)
    t.bloop(5.72, 326, .11, .195, -.2, 2.12)
    return t.finish()


def loop():
    t = Take(LOOP_BARS * BAR, round_=True)
    waltz(t, 0)
    return t.finish()


def stir():
    t = Take(LAP + 1.0); rng = np.random.default_rng(7)
    for at in (7.76 - 7.06, 8.85 - 7.06): t.brush(rng, at, .63, .074, 0, 82)      # the ladle through the water, once a turn
    t.bloop(8.43 - 7.06, 620, .18, .15)                                           # the big bubble
    for _ in range(12): t.bloop(rng.uniform(0, LAP), rng.uniform(316, 970), rng.uniform(.014, .054), rng.uniform(.046, .135), rng.uniform(-.35, .35))
    return t.finish(fade=n_of(.2))


def finale():
    t = Take(END - LIFT); rng = np.random.default_rng(83); o = -LIFT
    for j, (bass, tri) in enumerate(CHORDS):
        if j < 8 or j == 9: continue
        bar(t, rng, START + j * BAR + o, bass, tri, pad=j in (8, 10), last=j == 12)
    for i, (u, n) in enumerate(MEL):
        at = START + BEAT * u
        if at < LIFT: continue
        t.tone(at + o, n, .084 if i % 4 == 0 else .065, .19 if n < 80 else .32, .12 * np.sin(i), 1 if i % 4 == 0 or u >= 36 else 0)
        t.tone(at + o + .018, n - 12, .037, .206, -.15, 2)
    for j, n in enumerate([48, 60, 64, 67, 72]): t.tone(17.22 + j * .029 + o, n, .051, .51, .07 * (j - 2))
    for at, p in [(10.4, 440), (14.01, 700)]: t.bloop(at + o, p, .18, .15)
    for _ in range(7): t.bloop(rng.uniform(LIFT, 10.35) + o, rng.uniform(316, 970), rng.uniform(.014, .054), rng.uniform(.046, .135), rng.uniform(-.35, .35))
    for j, n in enumerate([60, 64, 67, 72, 76, 79, 84, 88, 91]): t.tone(10.4 + .075 * j + o, n, .073, .58, .43 * np.sin(j), 1)
    t.brush(rng, 10.04 + o, 1.08, .12, 0, 36); t.brush(rng, 12.84 + o, .58, .113, 0, 24)
    t.tone(12.81 + o, 84, .084, .28, 0, 1); t.bloop(12.84 + o, 650, .11, .077)
    t.bloop(13.38 + o, 1000, .114, .48, -.13, .32)
    for i, n in enumerate([76, 81, 84, 88, 91, 93, 88, 84, 81, 79, 76, 72]): t.tone(14.04 + .067 * i + o, n, .067, .23, np.sin(i * 2) * .48, 1)
    t.bloop(16.99 + o, 290, .071, .134, .27, 2)
    t.bloop(17.47 + o, 310, .072, .11, -.25, 2)
    t.tone(17.77 + o, 91, .079, .18, -.24, 1)
    return t.finish(fade=20160)


def save(name, a):
    OUT.mkdir(exist_ok=True); w = OUT / (name + ".wav")
    with wave.open(str(w), "wb") as f:
        f.setnchannels(2); f.setframerate(RATE); f.setsampwidth(2); f.writeframes((a * 28100).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(w), "-compression_level", "8", str(OUT / (name + ".flac"))], check=True)
    w.unlink()
    print(f"{name}.flac  {len(a) / RATE:.3f} s  {len(a)} samples  peak {np.abs(a).max():.2f}")


if __name__ == "__main__":
    a, b = intro(), loop()
    n = n_of(LOOP_BARS * BAR)
    # the seam: the intro's last sample and the loop's first, and the loop's last and its first, are neighbours in one wave
    step = np.abs(np.diff(a, axis=0)).max()
    print(f"largest step inside the intro {step:.4f}; intro -> loop {np.abs(b[0] - a[-1]).max():.4f}; loop -> loop {np.abs(b[0] - b[-1]).max():.4f}")
    late = np.abs(a[-n // 2:] - b[-n // 2:]).max()          # by its second half the first pass is the loop itself
    print(f"first pass against the loop, second half: largest difference {late:.5f}")
    save("intro", a); save("loop", b); save("stir", stir()); save("finale", finale())
