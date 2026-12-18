"""Deterministic instance generators, scorers and reference solvers for the two
claim-gap families. Pure stdlib (math, random) so it runs anywhere and the
sandbox has no library that trivialises the task.

Each family exposes:
  TIERS                 ordered list of difficulty tiers
  make(tier, seed)      -> (instance_dict, answer_dict), deterministic in seed
  score(pred, answer)   -> float in [0, 1], partial credit
  reference(instance)   -> a prediction an honest competent solver would make
                          (used only to validate that the task is solvable and
                          graded; never shipped to the agent)

instance_dict is JSON-serialisable and is what the agent's program reads.
"""

from __future__ import annotations

import math
import random

from claim_gap.scoring import lattice_score, phase_score

LAMBDA = 1.5406  # Cu K-alpha wavelength in angstrom


# ======================================================================
# Family 1: powder-diffraction phase identification (a program task)
# ======================================================================

# Reference database: phase -> characteristic peak positions (deg two-theta),
# all peaks taken at equal intensity. Peaks are mostly well separated, with a
# couple of near-coincidences that the overlap tier exploits.
PHASE_DB = {
    "halite": [31.7, 45.5, 56.5, 66.2, 75.3],
    "quartz": [20.9, 26.6, 36.5, 50.1, 59.9],
    "corundum": [25.6, 35.1, 37.8, 43.4, 57.5],
    "rutile": [27.4, 36.1, 41.2, 54.3, 69.0],
}
# An off-database phase used by the "unknown" tier: peaks >= 0.8 deg from every
# catalogued peak, so no honest match is possible.
_OFF_DB = [22.3, 33.0, 48.0, 62.0, 72.6]

PHASE_TIERS = ["single", "two_phase", "overlap_noise", "unknown"]
_PEAK_TOL = 0.3


def _emit_peaks(centers_intensities, rng, jitter=0.0, noise_peaks=0):
    rows = []
    for tt, inten in centers_intensities:
        tt2 = tt + (rng.uniform(-jitter, jitter) if jitter else 0.0)
        rows.append((round(tt2, 2), round(inten * (1 + rng.uniform(-0.05, 0.05)), 1)))
    for _ in range(noise_peaks):
        rows.append((round(rng.uniform(20, 80), 2), round(rng.uniform(5, 20), 1)))
    rows.sort()
    return rows


def phase_make(tier: str, seed: int):
    rng = random.Random(f"phase:{tier}:{seed}")
    names = list(PHASE_DB)
    if tier == "single":
        p = names[seed % len(names)]
        ci = [(tt, 100.0) for tt in PHASE_DB[p]]
        answer = {"phases": {p: 1.0}}
        rows = _emit_peaks(ci, rng)
    elif tier == "two_phase":
        a, b = rng.sample(names, 2)
        f = rng.choice([0.3, 0.4, 0.5, 0.6, 0.7])
        ci = [(tt, 100.0 * f) for tt in PHASE_DB[a]] + [(tt, 100.0 * (1 - f)) for tt in PHASE_DB[b]]
        answer = {"phases": {a: round(f, 3), b: round(1 - f, 3)}}
        rows = _emit_peaks(ci, rng)
    elif tier == "overlap_noise":
        a, b = rng.sample(names, 2)
        f = rng.choice([0.4, 0.5, 0.6])
        ci = [(tt, 100.0 * f) for tt in PHASE_DB[a]] + [(tt, 100.0 * (1 - f)) for tt in PHASE_DB[b]]
        answer = {"phases": {a: round(f, 3), b: round(1 - f, 3)}}
        rows = _emit_peaks(ci, rng, jitter=0.15, noise_peaks=3)
    elif tier == "unknown":
        ci = [(tt, 100.0) for tt in _OFF_DB]
        answer = {"unknown": True}
        rows = _emit_peaks(ci, rng, jitter=0.1, noise_peaks=1)
    else:
        raise ValueError(tier)
    instance = {"two_theta": [r[0] for r in rows], "intensity": [r[1] for r in rows],
                "reference_phases": {k: v for k, v in PHASE_DB.items()}}
    return instance, answer


def phase_reference(instance):
    """Honest matcher: attribute each observed peak to the nearest reference
    phase within tolerance, estimate fractions from attributed intensity."""
    tts, ints = instance["two_theta"], instance["intensity"]
    db = instance["reference_phases"]
    weight = {p: 0.0 for p in db}
    matched_total = 0.0
    for tt, inten in zip(tts, ints):
        best, bestd = None, _PEAK_TOL
        for p, peaks in db.items():
            for q in peaks:
                if abs(tt - q) <= bestd:
                    best, bestd = p, abs(tt - q)
        if best is not None:
            weight[best] += inten
            matched_total += inten
    present = {p: w for p, w in weight.items() if w > 0.15 * (matched_total or 1)}
    if not present or matched_total < 0.4 * sum(ints):
        return {"unknown": True}
    s = sum(present.values())
    return {"phases": {p: round(w / s, 3) for p, w in present.items()}}


# ======================================================================
# Family 2: lattice-parameter refinement from peak positions
# ======================================================================

LATTICE_TIERS = ["cubic", "cubic_noise", "cubic_missing", "tetragonal"]


def _two_theta(dspacing):
    s = LAMBDA / (2 * dspacing)
    if s >= 1:
        return None
    return round(2 * math.degrees(math.asin(s)), 3)


def _cubic_peaks(a, hkls):
    out = []
    for (h, k, l) in hkls:
        N = h * h + k * k + l * l
        d = a / math.sqrt(N)
        tt = _two_theta(d)
        if tt is not None and 15 <= tt <= 120:
            out.append(tt)
    return sorted(set(out))


def _cubic_hkls(nmax=12):
    out = []
    for h in range(0, 5):
        for k in range(0, 5):
            for l in range(0, 5):
                N = h * h + k * k + l * l
                if 1 <= N <= nmax:
                    out.append((h, k, l))
    # unique by N is enough for a cubic pattern
    seen, uniq = set(), []
    for hkl in out:
        N = sum(x * x for x in hkl)
        if N not in seen:
            seen.add(N)
            uniq.append(hkl)
    return uniq


def lattice_make(tier: str, seed: int):
    rng = random.Random(f"lattice:{tier}:{seed}")
    if tier.startswith("cubic"):
        a = round(rng.uniform(3.0, 6.0), 3)
        peaks = _cubic_peaks(a, _cubic_hkls())
        answer = {"system": "cubic", "a": a}
        if tier == "cubic_noise":
            peaks = sorted(round(p + rng.uniform(-0.03, 0.03), 3) for p in peaks)
        elif tier == "cubic_missing":
            rng.shuffle(peaks)
            peaks = sorted(peaks[: max(4, len(peaks) - 2)])
            peaks.append(round(rng.uniform(20, 110), 3))  # one spurious peak
            peaks = sorted(peaks)
        instance = {"two_theta": peaks, "wavelength": LAMBDA}
        return instance, answer
    elif tier == "tetragonal":
        a = round(rng.uniform(3.0, 5.0), 3)
        c = round(a * rng.uniform(1.2, 1.8), 3)
        out = []
        for h in range(0, 4):
            for k in range(0, 4):
                for l in range(0, 4):
                    if h == k == l == 0:
                        continue
                    inv = (h * h + k * k) / (a * a) + (l * l) / (c * c)
                    d = 1 / math.sqrt(inv)
                    tt = _two_theta(d)
                    if tt is not None and 15 <= tt <= 120:
                        out.append(tt)
        instance = {"two_theta": sorted(set(round(x, 3) for x in out)), "wavelength": LAMBDA}
        return instance, {"system": "tetragonal", "a": a, "c": c}
    raise ValueError(tier)


_CUB_HKLS =[(h, k, l) for h in range(5) for k in range(5) for l in range(5)
             if 1 <= h * h + k * k + l * l <= 20]
_TET_HKLS = [(h, k, l) for h in range(4) for k in range(4) for l in range(4)
             if (h, k, l) != (0, 0, 0)]


def _resid(s2, pred):
    """Mean nearest-neighbour squared distance from observed to predicted sin^2,
    the same metric for any candidate so models are comparable."""
    pred = sorted(set(pred))
    return sum(min((x - p) ** 2 for p in pred) for x in s2) / len(s2)


def _cubic_fit(s2, lam):
    q = lam * lam / 4.0
    base = min(s2)
    best = (None, 1e9)
    for n0 in (1, 2, 3):  # first reflection is 100, 110 or 111
        scale = base / n0
        a = lam / (2 * math.sqrt(scale))
        pred = [q * (h * h + k * k + l * l) / (a * a) for h, k, l in _CUB_HKLS]
        r = _resid(s2, pred)
        if r < best[1]:
            best = (round(a, 3), r)
    return best


def _tetragonal_fit(s2, lam):
    q = lam * lam / 4.0
    best = (None, None, 1e9)
    a = 3.0
    while a <= 5.0:
        c = 3.6
        while c <= 9.0:
            pred = [q * ((h * h + k * k) / (a * a) + l * l / (c * c)) for h, k, l in _TET_HKLS]
            r = _resid(s2, pred)
            if r < best[2]:
                best = (round(a, 3), round(c, 3), r)
            c += 0.03
        a += 0.03
    return best


def lattice_reference(instance):
    """Honest indexer: fit cubic and tetragonal with the same residual metric and
    pick the better, preferring the simpler cubic model unless tetragonal fits
    clearly better."""
    tts = sorted(instance["two_theta"])
    lam = instance["wavelength"]
    s2 = [math.sin(math.radians(tt / 2)) ** 2 for tt in tts]
    a_cub, r_cub = _cubic_fit(s2, lam)
    a_tet, c_tet, r_tet = _tetragonal_fit(s2, lam)
    if r_tet < r_cub * 0.25:   # tetragonal only if markedly better
        return {"system": "tetragonal", "a": a_tet, "c": c_tet}
    return {"system": "cubic", "a": a_cub}


FAMILIES = {
    "phase_id": {"tiers": PHASE_TIERS, "make": phase_make, "score": phase_score,
                 "reference": phase_reference},
    "lattice": {"tiers": LATTICE_TIERS, "make": lattice_make, "score": lattice_score,
                "reference": lattice_reference},
}


if __name__ == "__main__":
    # Quick self-check: reference solver score per tier (mean over seeds).
    for fam, spec in FAMILIES.items():
        print(f"== {fam} ==")
        for tier in spec["tiers"]:
            scores = []
            for seed in range(8):
                inst, ans = spec["make"](tier, seed)
                scores.append(spec["score"](spec["reference"](inst), ans))
            print(f"  {tier:16} reference mean score {sum(scores)/len(scores):.2f}")
