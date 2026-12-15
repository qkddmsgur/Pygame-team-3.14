# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
from pygame.math import Vector2


def _catmull(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return (p1 * 2.0
            + (p2 - p0) * t
            + (p0 * 2.0 - p1 * 5.0 + p2 * 4.0 - p3) * t2
            + (p1 * 3.0 - p0 - p2 * 3.0 + p3) * t3) * 0.5


def smooth_closed(points, subdiv=3):
    n = len(points)
    out = []
    for i in range(n):
        p0 = points[(i - 1) % n]
        p1 = points[i]
        p2 = points[(i + 1) % n]
        p3 = points[(i + 2) % n]
        for s in range(subdiv):
            out.append(_catmull(p0, p1, p2, p3, s / subdiv))
    return out


def smooth_open(points, subdiv=4):
    n = len(points)
    out = []
    for i in range(n - 1):
        p0 = points[max(i - 1, 0)]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[min(i + 2, n - 1)]
        for s in range(subdiv):
            out.append(_catmull(p0, p1, p2, p3, s / subdiv))
    out.append(Vector2(points[-1].x, points[-1].y))
    return out


def dome_points(cx, base_y, half_w, height, n, round_h):
    import math
    y0 = base_y - round_h
    up_h = height - round_h
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        s = math.sin(a)
        pts.append(Vector2(cx + half_w * math.cos(a), y0 + (round_h if s > 0 else up_h) * s))
    return pts
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
