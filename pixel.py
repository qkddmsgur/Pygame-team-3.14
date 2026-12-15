# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import pygame
from elements import BASE_PALETTE
from settings import PIXEL_SIZE, ROPE_W_SLACK, ROPE_W_TAUT, ROPE_FLARE, ROPE_FLARE_LEN, COLOR_EYE, COLOR_EYE_SHINE


class PixelCanvas:
    def __init__(self, x_min, y_min, x_max, y_max, scale=PIXEL_SIZE, pad=2):
        s = max(1, int(scale))
        self.s = s
        self.ox = (int(math.floor(x_min)) // s) * s - pad * s
        self.oy = (int(math.floor(y_min)) // s) * s - pad * s
        w = int(math.ceil((x_max - self.ox) / s)) + pad + 1
        h = int(math.ceil((y_max - self.oy) / s)) + pad + 1
        self.surf = pygame.Surface((max(1, min(w, 4000)), max(1, min(h, 4000))), pygame.SRCALPHA)

    def pt(self, p):
        return ((p[0] - self.ox) / self.s, (p[1] - self.oy) / self.s)

    def pts(self, seq):
        return [self.pt(p) for p in seq]

    def blit_to(self, screen):
        if self.s > 1:
            w, h = self.surf.get_size()
            big = pygame.transform.scale(self.surf, (w * self.s, h * self.s))
            screen.blit(big, (self.ox, self.oy))
        else:
            screen.blit(self.surf, (self.ox, self.oy))


def _inside(poly, x, y):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def draw_slime_body(screen, poly, look=(0.0, 0.0), blink=False, palette=None):
    pal = palette or BASE_PALETTE
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    cv = PixelCanvas(min(xs), min(ys), max(xs), max(ys))
    surf = cv.surf
    q = cv.pts(poly)
    qx = [p[0] for p in q]
    qy = [p[1] for p in q]
    x0, x1, y0, y1 = min(qx), max(qx), min(qy), max(qy)
    bw, bh = x1 - x0, y1 - y0

    pygame.draw.polygon(surf, pal["body"], q)

    shade_y = int(y0 + bh * 0.70)
    surf.set_clip(pygame.Rect(int(x0) - 1, shade_y, int(bw) + 3, int(y1 - shade_y) + 3))
    pygame.draw.polygon(surf, pal["dark"], q)
    surf.set_clip(None)

    pygame.draw.polygon(surf, pal["edge"], q, 1)

    hw, hh = max(3, int(bw * 0.26)), max(2, int(bh * 0.17))
    base_x, base_y = x0 + bw * 0.16, y0 + bh * 0.14
    mx, my = sum(qx) / len(qx), sum(qy) / len(qy)
    for t in (0.0, 0.2, 0.4, 0.6):
        hx = base_x + (mx - (base_x + hw / 2)) * t
        hy = base_y + (my - (base_y + hh / 2)) * t
        corners = [(hx, hy), (hx + hw, hy), (hx, hy + hh + 3), (hx + hw, hy + hh)]
        if all(_inside(q, cx_, cy_) for cx_, cy_ in corners):
            hl = pygame.Rect(int(hx), int(hy), hw, hh)
            pygame.draw.ellipse(surf, pal["light"], hl)
            pygame.draw.rect(surf, pal["shine"], (hl.x + 1, hl.y + max(0, hl.h // 3), max(1, hl.w // 3), 1))
            pygame.draw.rect(surf, pal["light"], (hl.x, hl.y + hl.h + 1, 1, 2))
            break

    cx = (x0 + x1) / 2
    eye_y = y0 + bh * 0.60 + look[1] / cv.s
    eye_dx = bw * 0.21
    ew = max(2, int(round(bw * 0.075)))
    eh = max(3, int(round(bh * 0.20)))
    for sgn in (-1, 1):
        ex = cx + sgn * eye_dx + look[0] / cv.s
        if blink:
            pygame.draw.rect(surf, COLOR_EYE, (int(ex - ew / 2), int(eye_y), ew, 1))
        else:
            r = pygame.Rect(int(ex - ew / 2), int(eye_y - eh / 2), ew, eh)
            pygame.draw.ellipse(surf, COLOR_EYE, r)
            pygame.draw.rect(surf, COLOR_EYE_SHINE, (r.x, r.y, 1, 1))
    cv.blit_to(screen)


def _ease_out_back(t):
    t = max(0.0, min(1.0, t))
    return 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2


def draw_goo_rope(screen, curve, tension_t, normal, attach_t, palette=None, launching=False, foot=(17.0, 17.0)):
    pal = palette or BASE_PALETTE
    n = len(curve)
    if n < 2:
        return
    cum = [0.0]
    for i in range(1, n):
        cum.append(cum[-1] + math.hypot(curve[i][0] - curve[i - 1][0], curve[i][1] - curve[i - 1][1]))
    total = cum[-1]
    mid_w = ROPE_W_SLACK + (ROPE_W_TAUT - ROPE_W_SLACK) * tension_t
    a_t = 0.0 if launching else attach_t
    flare_k = 1 - (1 - a_t) ** 3
    splat_k = _ease_out_back(a_t)

    left, right, from_anchor = [], [], []
    tgx, tgy = -normal.y, normal.x
    ext_pos, ext_neg = foot
    for i in range(n):
        a = curve[max(i - 1, 0)]
        b = curve[min(i + 1, n - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / ln, tx / ln
        d_anchor = total - cum[i]
        tip = 1.0 - (1.0 - flare_k) * 0.45 * math.exp(-d_anchor / 8.0)
        w = (mid_w + 8.0 * math.exp(-cum[i] / 10.0)) * tip
        dp = nx * tgx + ny * tgy
        s = flare_k * math.exp(-d_anchor / ROPE_FLARE_LEN) * min(1.0, abs(dp) / 0.35)
        if s > 1e-3:
            sg = 1.0 if dp >= 0 else -1.0
            vx = nx * (1 - s) + tgx * sg * s
            vy = ny * (1 - s) + tgy * sg * s
            vl = math.hypot(vx, vy) or 1.0
            vx, vy = vx / vl, vy / vl
            e_l = ext_pos if sg > 0 else ext_neg
            e_r = ext_neg if sg > 0 else ext_pos
            hl = w / 2 + (e_l - w / 2) * s
            hr = w / 2 + (e_r - w / 2) * s
        else:
            vx, vy, hl, hr = nx, ny, w / 2, w / 2
        left.append((curve[i][0] + vx * hl, curve[i][1] + vy * hl))
        right.append((curve[i][0] - vx * hr, curve[i][1] - vy * hr))
        from_anchor.append(d_anchor)

    e = splat_k
    ax, ay = curve[-1]
    splat = []
    for k in range(20):
        ang = 2 * math.pi * k / 20
        c_ = math.cos(ang)
        lx = c_ * (ext_pos if c_ >= 0 else ext_neg) * e
        ly = math.sin(ang) * 4 * e
        splat.append((ax + tgx * lx + normal.x * ly - normal.x * 1.5,
                      ay + tgy * lx + normal.y * ly - normal.y * 1.5))

    r0 = mid_w / 2 + 3
    allp = left + right + splat + [(ax - r0, ay - r0), (ax + r0, ay + r0)]
    cv = PixelCanvas(min(p[0] for p in allp), min(p[1] for p in allp),
                     max(p[0] for p in allp), max(p[1] for p in allp))
    surf = cv.surf

    sp = cv.pts(splat)
    pygame.draw.polygon(surf, pal["body"], sp)
    pygame.draw.polygon(surf, pal["edge"], sp, 1)

    ribbon = cv.pts(left + right[::-1])
    pygame.draw.polygon(surf, pal["body"], ribbon)

    if flare_k < 1.0:
        r = max(0.0, (mid_w * 0.5 + 1.0) * (1.0 - flare_k)) / cv.s
        if r >= 1.0:
            hx, hy = cv.pt(curve[-1])
            pygame.draw.circle(surf, pal["body"], (hx, hy), r)
            pygame.draw.circle(surf, pal["edge"], (hx, hy), r, 1)
    cut = 5.0 * flare_k
    keep = [i for i in range(n) if from_anchor[i] > cut]
    if len(keep) >= 2:
        pygame.draw.lines(surf, pal["edge"], False, cv.pts([left[i] for i in keep]), 1)
        pygame.draw.lines(surf, pal["edge"], False, cv.pts([right[i] for i in keep]), 1)
    hi = [cv.pt((curve[i][0] + (left[i][0] - curve[i][0]) * 0.45,
                 curve[i][1] + (left[i][1] - curve[i][1]) * 0.45))
          for i in range(n) if from_anchor[i] > 9 and cum[i] > 12]
    if len(hi) >= 2:
        pygame.draw.lines(surf, pal["light"], False, hi, 1)
    cv.blit_to(screen)
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲