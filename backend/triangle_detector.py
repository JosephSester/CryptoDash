"""
Triangle pattern detector — Python port of the TriDetect JS engine
from triangle_explorer_dataset.html.

Detects: SYMMETRIC, ASCENDING, DESCENDING, EXPANDING triangles
using zigzag pivot detection and 4-point convergence checks.
"""

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


@dataclass
class Bar:
    time: int
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


@dataclass
class Pivot:
    idx: int
    price: float
    dir: int  # 1 = high, -1 = low


@dataclass
class Triangle:
    id: int = 0
    h1_bar: int = 0
    h1_price: float = 0.0
    h2_bar: int = 0
    h2_price: float = 0.0
    l1_bar: int = 0
    l1_price: float = 0.0
    l2_bar: int = 0
    l2_price: float = 0.0
    apex_angle: float = 0.0
    apex_bar: float = 0.0
    apex_price: float = 0.0
    span: int = 0
    pattern: str = ""
    angle_h1: float = 0.0
    angle_h2: float = 0.0
    angle_l1: float = 0.0
    angle_l2: float = 0.0
    gap_h1l1_pct: float = 0.0
    gap_h2l2_pct: float = 0.0


@dataclass
class DetectOptions:
    zig_min: int = 0
    zig_max: int = 10
    apex_min: float = 2.0
    apex_max: float = 179.0
    mode: str = "fast"  # "fast" or "exhaustive"


MIN_PIVOTS = 4
MAX_PIVOTS = 100
MIN_BAR_SPAN = 0
MAX_BAR_SPAN = 10000
MAX_PATTERNS = 999


def is_local_high(bars: List[Bar], i: int, length: int) -> bool:
    s, e = i - length, i + length
    if s < 0 or e >= len(bars):
        return False
    cv = bars[i].close
    return all(bars[k].close <= cv for k in range(s, e + 1))


def is_local_low(bars: List[Bar], i: int, length: int) -> bool:
    s, e = i - length, i + length
    if s < 0 or e >= len(bars):
        return False
    cv = bars[i].close
    return all(bars[k].close >= cv for k in range(s, e + 1))


def find_pivots(bars: List[Bar], zig_min: int, zig_max: int) -> List[Pivot]:
    pivots = []
    used = set()
    last = 0
    for z in range(zig_min, zig_max + 1):
        for i in range(z, len(bars) - z):
            if i in used:
                continue
            if is_local_high(bars, i, z):
                if last != 1:
                    pivots.append(Pivot(idx=i, price=bars[i].close, dir=1))
                    used.add(i)
                    last = 1
            elif is_local_low(bars, i, z):
                if last != -1:
                    pivots.append(Pivot(idx=i, price=bars[i].close, dir=-1))
                    used.add(i)
                    last = -1
    pivots.sort(key=lambda p: p.idx)
    return pivots


def slope_norm(x1: int, y1: float, x2: int, y2: float) -> float:
    return ((y2 / y1 * 100) - 100) / (x2 - x1) if (x2 - x1) != 0 else 0


def raw_slope(x1: int, y1: float, x2: int, y2: float) -> float:
    return (y2 - y1) / (x2 - x1) if (x2 - x1) != 0 else 0


def price_at_x(x1: int, y1: float, x2: int, y2: float, x: int) -> float:
    return y1 + raw_slope(x1, y1, x2, y2) * (x - x1)


def calc_apex(h1x, h1y, h2x, h2y, l1x, l1y, l2x, l2y) -> Optional[Tuple[float, float]]:
    m1 = (h2y - h1y) / (h2x - h1x) if (h2x - h1x) != 0 else 0
    m2 = (l2y - l1y) / (l2x - l1x) if (l2x - l1x) != 0 else 0
    if abs(m1 - m2) < 1e-10:
        return None
    b1 = h1y - m1 * h1x
    b2 = l1y - m2 * l1x
    ax = (b2 - b1) / (m1 - m2)
    return (ax, m1 * ax + b1)


def interior_angle(ax, ay, vx, vy, cx, cy) -> float:
    ref = vy
    if ref == 0:
        return 0
    nay = (ay / ref - 1) * 100
    ncy = (cy / ref - 1) * 100
    vax, vay_ = ax - vx, nay
    vcx, vcy_ = cx - vx, ncy
    dot = vax * vcx + vay_ * vcy_
    ma = math.hypot(vax, vay_)
    mc = math.hypot(vcx, vcy_)
    if ma == 0 or mc == 0:
        return 0
    cs = max(-1, min(1, dot / (ma * mc)))
    return math.acos(cs) * 180 / math.pi


def check_triangle_4pt(bars: List[Bar], H1: Pivot, H2: Pivot, L1: Pivot, L2: Pivot,
                        opts: DetectOptions) -> Optional[Triangle]:
    h1, h2, l1, l2 = H1, H2, L1, L2

    if h2.idx == h1.idx or l2.idx == l1.idx:
        return None

    start_gap = h1.price - l1.price
    end_gap = h2.price - l2.price

    if not (end_gap < start_gap and end_gap > 0):
        return None

    us = slope_norm(h1.idx, h1.price, h2.idx, h2.price)
    ls = slope_norm(l1.idx, l1.price, l2.idx, l2.price)
    if abs(us - ls) <= 1e-7:
        return None

    a_h1 = interior_angle(l1.idx, l1.price, h1.idx, h1.price, h2.idx, h2.price)
    a_h2 = interior_angle(h1.idx, h1.price, h2.idx, h2.price, l2.idx, l2.price)
    a_l2 = interior_angle(h2.idx, h2.price, l2.idx, l2.price, l1.idx, l1.price)
    a_l1 = interior_angle(l2.idx, l2.price, l1.idx, l1.price, h1.idx, h1.price)

    g_h1l1 = (start_gap / h1.price) * 100 if h1.price > 0 else 0
    g_h2l2 = (end_gap / h2.price) * 100 if h2.price > 0 else 0

    min_x = min(h1.idx, h2.idx, l1.idx, l2.idx)
    max_x = max(h1.idx, h2.idx, l1.idx, l2.idx)
    min_y = min(h1.price, h2.price, l1.price, l2.price)
    max_y = max(h1.price, h2.price, l1.price, l2.price)
    r_x = max_x - min_x
    r_y = max_y - min_y

    if r_x == 0 or r_y == 0:
        return None

    nh1x = (h1.idx - min_x) / r_x
    nh1y = (h1.price - min_y) / r_y
    nh2x = (h2.idx - min_x) / r_x
    nh2y = (h2.price - min_y) / r_y
    nl1x = (l1.idx - min_x) / r_x
    nl1y = (l1.price - min_y) / r_y
    nl2x = (l2.idx - min_x) / r_x
    nl2y = (l2.price - min_y) / r_y

    n_u = (nh2y - nh1y) / (nh2x - nh1x + 1e-7)
    n_l = (nl2y - nl1y) / (nl2x - nl1x + 1e-7)
    tan_a = abs((n_u - n_l) / (1 + n_u * n_l + 1e-7))
    apex_angle = math.atan(tan_a) * 180 / math.pi

    first_bar = min(h1.idx, l1.idx)
    last_bar = max(h2.idx, l2.idx)
    bar_span = last_bar - first_bar

    # Check for violations inside the triangle
    violation = None
    for bar in range(first_bar, last_bar + 1):
        if bar < 0 or bar >= len(bars):
            continue
        bc = bars[bar].close
        up = price_at_x(h1.idx, h1.price, h2.idx, h2.price, bar)
        lo = price_at_x(l1.idx, l1.price, l2.idx, l2.price, bar)
        if bc > up:
            if violation is not None:
                return None
            if abs(bar - h1.idx) <= 1:
                violation = (bar, "upper")
            else:
                return None
        elif bc < lo:
            if violation is not None:
                return None
            if abs(bar - l1.idx) <= 1:
                violation = (bar, "lower")
            else:
                return None

    # Re-anchor if violation found
    if violation is not None:
        vbar, vside = violation
        vc = bars[vbar].close
        if vside == "upper":
            h1 = Pivot(idx=vbar, price=vc, dir=h1.dir)
        else:
            l1 = Pivot(idx=vbar, price=vc, dir=l1.dir)

        rs = h1.price - l1.price
        re = h2.price - l2.price
        if not (re < rs and re > 0):
            return None

        for bar in range(vbar + 1, last_bar + 1):
            if bar < 0 or bar >= len(bars):
                continue
            bc = bars[bar].close
            up = price_at_x(h1.idx, h1.price, h2.idx, h2.price, bar)
            lo = price_at_x(l1.idx, l1.price, l2.idx, l2.price, bar)
            if bc > up or bc < lo:
                return None

    apex = calc_apex(h1.idx, h1.price, h2.idx, h2.price, l1.idx, l1.price, l2.idx, l2.price)
    if apex is None or apex[0] <= max(h2.idx, l2.idx):
        return None

    if apex_angle < opts.apex_min or apex_angle > opts.apex_max:
        return None
    if bar_span < MIN_BAR_SPAN or bar_span > MAX_BAR_SPAN:
        return None

    last_pivot_bar = max(h2.idx, l2.idx)
    confirm_bar = last_pivot_bar + 1
    if confirm_bar >= apex[0]:
        return None

    if confirm_bar < len(bars):
        cc = bars[confirm_bar].close
        cu = price_at_x(h1.idx, h1.price, h2.idx, h2.price, confirm_bar)
        cl = price_at_x(l1.idx, l1.price, l2.idx, l2.price, confirm_bar)
        if cc > cu or cc < cl:
            return None
    else:
        return None

    h_slope = "down" if h2.price < h1.price else "up"
    l_slope = "up" if l2.price > l1.price else "down"

    if h_slope == "down" and l_slope == "up":
        pattern = "SYMMETRIC"
    elif h_slope == "down" and l_slope == "down":
        pattern = "DESCENDING"
    elif h_slope == "up" and l_slope == "up":
        pattern = "ASCENDING"
    else:
        pattern = "EXPANDING"

    return Triangle(
        h1_bar=h1.idx, h1_price=h1.price,
        h2_bar=h2.idx, h2_price=h2.price,
        l1_bar=l1.idx, l1_price=l1.price,
        l2_bar=l2.idx, l2_price=l2.price,
        angle_h1=round(a_h1, 2), angle_h2=round(a_h2, 2),
        angle_l1=round(a_l1, 2), angle_l2=round(a_l2, 2),
        gap_h1l1_pct=round(g_h1l1, 4), gap_h2l2_pct=round(g_h2l2, 4),
        apex_angle=round(apex_angle, 2), span=bar_span,
        apex_bar=round(apex[0], 1), apex_price=round(apex[1], 2),
        pattern=pattern,
    )


def scan_fast(bars: List[Bar], pivots: List[Pivot], opts: DetectOptions) -> List[Triangle]:
    found = []
    for end_i in range(len(pivots), MIN_PIVOTS - 1, -1):
        if len(found) >= MAX_PATTERNS:
            break
        for num in range(MIN_PIVOTS, min(MAX_PIVOTS, end_i) + 1):
            if len(found) >= MAX_PATTERNS:
                break
            start_i = end_i - num
            if start_i < 0:
                continue
            window = pivots[start_i:end_i]
            highs = [p for p in window if p.dir == 1]
            lows = [p for p in window if p.dir == -1]
            if len(highs) < 2 or len(lows) < 2:
                continue
            tri = check_triangle_4pt(bars, highs[0], highs[-1], lows[0], lows[-1], opts)
            if tri:
                dup = False
                for e in found:
                    if (e.h1_bar == tri.h1_bar and e.l1_bar == tri.l1_bar) or \
                       (e.h2_bar == tri.h2_bar and e.l2_bar == tri.l2_bar):
                        dup = True
                        break
                if not dup:
                    found.append(tri)
                    break
    return found


def scan_exhaustive(bars: List[Bar], pivots: List[Pivot], opts: DetectOptions) -> List[Triangle]:
    found = []
    seen = set()
    total = len(pivots)
    if total < MIN_PIVOTS:
        return found

    def add(tri):
        if tri is None:
            return
        k = (tri.h1_bar, tri.h2_bar, tri.l1_bar, tri.l2_bar)
        if k not in seen:
            seen.add(k)
            found.append(tri)

    for end_i in range(MIN_PIVOTS, total + 1):
        for start_i in range(0, end_i - MIN_PIVOTS + 1):
            window = pivots[start_i:end_i]
            highs = [p for p in window if p.dir == 1]
            lows = [p for p in window if p.dir == -1]
            if len(highs) < 2 or len(lows) < 2:
                continue
            h1, l1 = highs[0], lows[0]
            h2_last, l2_last = highs[-1], lows[-1]
            add(check_triangle_4pt(bars, h1, h2_last, l1, l2_last, opts))
            for i in range(1, len(highs) - 1):
                add(check_triangle_4pt(bars, h1, highs[i], l1, l2_last, opts))
            for i in range(1, len(lows) - 1):
                add(check_triangle_4pt(bars, h1, h2_last, l1, lows[i], opts))

    found.sort(key=lambda t: min(t.h1_bar, t.l1_bar))
    return found


def detect_triangles(bars: List[Bar], opts: Optional[DetectOptions] = None) -> dict:
    if opts is None:
        opts = DetectOptions()

    pivots = find_pivots(bars, opts.zig_min, opts.zig_max)
    if len(pivots) < MIN_PIVOTS:
        return {"triangles": [], "pivots": len(pivots)}

    if opts.mode == "exhaustive":
        raw = scan_exhaustive(bars, pivots, opts)
    else:
        raw = scan_fast(bars, pivots, opts)

    raw.sort(key=lambda t: t.h1_bar)
    for i, t in enumerate(raw):
        t.id = i + 1

    return {"triangles": raw, "pivots": len(pivots)}
