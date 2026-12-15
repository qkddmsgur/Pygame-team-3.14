# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import random
import pygame
from pygame.math import Vector2
import elements
from settings import PIXEL_SIZE, PLAYER_H

_GLOW_CACHE = {}


class PlayerFxMixin:
    def _add_fx(self, x, y, vx, vy, life, size, color, gravity, kind):
        self.fx.append([x, y, vx, vy, life, life, size, color, gravity, kind])

    def _edge_point(self, upper=False):
        pts = self.slime.pos
        cy = self.rect.centery
        for _ in range(6):
            p = random.choice(pts)
            if not upper or p.y < cy:
                return p
        return random.choice(pts)

    def _burst(self):
        c = self.center
        for i in range(18):
            ang = 2 * math.pi * i / 18 + random.random() * 0.3
            sp = random.uniform(110, 230)
            self._add_fx(c.x, c.y, math.cos(ang) * sp, math.sin(ang) * sp, 0.45, 3,
                         "light" if i % 2 else "shine", 0.0, "spark")

    def _spawn_fx(self, kind, cfg):
        c = self.center
        if kind == "embers":
            p = self._edge_point(upper=True)
            self._add_fx(p.x, p.y, random.uniform(-28, 28), -random.uniform(60, 130), random.uniform(0.5, 0.9), 3,
                         "shine", 0.0, "ember")
        elif kind == "drops":
            p = self._edge_point(upper=True)
            self._add_fx(p.x, p.y, random.uniform(-50, 50), -random.uniform(90, 160), 0.7, 3, "light", 700.0, "drop")
        elif kind == "snow":
            self._add_fx(self.rect.x + random.random() * self.rect.w, self.rect.y - 8, random.uniform(-20, 20),
                         random.uniform(20, 45), 0.9, 3, "white", 0.0, "snow")
        elif kind == "bubbles":
            p = self._edge_point(upper=True)
            self._add_fx(p.x, p.y, random.uniform(-14, 14), -random.uniform(28, 55), random.uniform(0.9, 1.3),
                         random.choice((4, 5, 6)), "light", 0.0, "bubble")
        elif kind == "stars":
            p = self._edge_point()
            out = Vector2(p.x - c.x, p.y - c.y)
            if out.length_squared() > 0:
                out = out.normalize() * random.uniform(-2, 6)
            style = cfg["stars"][1]
            self._add_fx(p.x - c.x + out.x, p.y - c.y + out.y, 0.0, 0.0, random.uniform(0.55, 1.0),
                         random.choice((2, 3, 4)), "white" if random.random() < 0.5 else "shine", 0.0,
                         "star_x" if style == "x" else "star")

    def _update_fx(self, dt):
        self.time += dt
        cfg = elements.ELEMENTS.get(self.element, {}).get("fx")
        if cfg:
            for kind in ("embers", "drops", "snow", "bubbles", "stars"):
                rate = cfg.get(kind, 0)
                if isinstance(rate, tuple):
                    rate = rate[0]
                if not rate:
                    continue
                acc = self._fx_acc.get(kind, 0.0) + rate * dt
                while acc >= 1.0:
                    acc -= 1.0
                    self._spawn_fx(kind, cfg)
                self._fx_acc[kind] = acc
        alive = []
        for p in self.fx:
            p[4] -= dt
            if p[4] <= 0:
                continue
            if p[9] not in ("star", "star_x"):
                p[3] += p[8] * dt
                p[0] += p[2] * dt
                p[1] += p[3] * dt
            if p[9] == "snow":
                p[2] += math.sin(p[4] * 9.0) * 40.0 * dt
            elif p[9] == "spark":
                p[2] *= 0.94
                p[3] *= 0.94
            elif p[9] == "ember":
                p[2] += math.sin(p[4] * 14.0 + p[0]) * 90.0 * dt
            alive.append(p)
        self.fx = alive

    @staticmethod
    def _snap(v):
        return int(v // PIXEL_SIZE) * PIXEL_SIZE

    def _cell(self, screen, color, x, y, w=1, h=1):
        q = PIXEL_SIZE
        pygame.draw.rect(screen, color, (self._snap(x), self._snap(y), w * q, h * q))

    def _draw_glow(self, screen, offset_x, pal):
        cfg = elements.ELEMENTS.get(self.element, {}).get("fx") or {}
        glow = cfg.get("glow")
        if not glow:
            return
        color, strength = glow
        key = (color, strength)
        surf = _GLOW_CACHE.get(key)
        if surf is None:
            r, steps = 46, 6
            surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            for i in range(steps):
                pygame.draw.circle(surf, tuple(color) + (int(strength * (i + 1) / steps),), (r, r),
                                   int(r * (1 - i / steps)))
            _GLOW_CACHE[key] = surf
        pulse = 0.72 + 0.28 * math.sin(self.time * (6.0 if self.element == "F" else 3.2))
        surf.set_alpha(int(255 * pulse))
        cx, cy = self.rect.center
        screen.blit(surf, (cx - surf.get_width() // 2 + offset_x, cy - surf.get_height() // 2))

    @staticmethod
    def _poly_top_y(poly, x):
        best = None
        j = len(poly) - 1
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[j], poly[i]
            j = i
            if (x1 <= x < x2 or x2 <= x < x1) and x1 != x2:
                y = y1 + (y2 - y1) * (x - x1) / (x2 - x1)
                if best is None or y < best:
                    best = y
        return best

    def _draw_crown(self, screen, offset_x, pal):
        poly = self.slime.outline(offset_x)
        xs = [p[0] for p in poly]
        left, right = min(xs), max(xs)
        width = right - left
        n = 6
        wind = -max(-1.0, min(1.0, self.vel.x / 380.0)) * 5.5
        rise = max(-1.0, min(1.0, -self.vel.y / 500.0)) * 3.0
        scale = self.h / PLAYER_H
        tongues = []
        for i in range(n):
            f = i / (n - 1)
            bx = left + width * (0.22 + 0.56 * f)
            top = self._poly_top_y(poly, bx)
            if top is None:
                continue
            by = top + 5
            mid = 1.0 - abs(f - 0.5) * 2.0
            flick = 0.78 + 0.22 * math.sin(self.time * 9.0 + i * 1.9) + 0.08 * math.sin(self.time * 23.0 + i * 0.7)
            h = (15.0 + 15.0 * mid + rise) * flick * scale
            tongues.append((bx, by, max(2, int(h / PIXEL_SIZE)), i))

        def tongue_cells(bx, by, cells, i):
            for k in range(cells):
                t = k / max(1, cells - 1)
                w = 4 if t < 0.3 else (3 if t < 0.55 else (2 if t < 0.8 else 1))
                x = bx + wind * t * t + math.sin(self.time * 6.0 + i + t * 3.0) * 1.6 * t
                yield k, t, w, x, by - k * PIXEL_SIZE

        for bx, by, cells, i in tongues:
            for k, t, w, x, y in tongue_cells(bx, by, cells, i):
                self._cell(screen, pal["edge"], x - (w + 1) * PIXEL_SIZE / 2, y, w + 1)
            last = list(tongue_cells(bx, by, cells, i))[-1]
            self._cell(screen, pal["edge"], last[3] - PIXEL_SIZE / 2, last[4] - PIXEL_SIZE, 1)
        for bx, by, cells, i in tongues:
            for k, t, w, x, y in tongue_cells(bx, by, cells, i):
                color = pal["shine"] if t < 0.25 else pal["light"] if t < 0.55 else pal["body"] if t < 0.8 else pal["dark"]
                self._cell(screen, color, x - w * PIXEL_SIZE / 2, y, w)

    _ICICLES = (
        (146, 124, 12.8, 5.5),
        (94,   96, 13.8, 9.9),
        (40,   62, 10.2, 4.4),
    )

    @staticmethod
    def _ray_poly(poly, ox, oy, dx, dy):
        best = None
        j = len(poly) - 1
        for i in range(len(poly)):
            x1, y1 = poly[j]
            x2, y2 = poly[i]
            j = i
            ex, ey = x2 - x1, y2 - y1
            den = dx * ey - dy * ex
            if abs(den) < 1e-9:
                continue
            t = ((x1 - ox) * ey - (y1 - oy) * ex) / den
            u = ((x1 - ox) * dy - (y1 - oy) * dx) / den
            if t > 0 and 0.0 <= u <= 1.0 and (best is None or t > best):
                best = t
        return best

    def _draw_icicle_crown(self, screen, offset_x, pal):
        poly = self.slime.outline(offset_x)
        cx = sum(pt[0] for pt in poly) / len(poly)
        cy = sum(pt[1] for pt in poly) / len(poly)
        q = PIXEL_SIZE
        scale = self.h / PLAYER_H
        light = (-0.6, -0.8)
        parts = []
        for i, (place, ang, length, wcells) in enumerate(self._ICICLES):
            pa, a = math.radians(place), math.radians(ang)
            pd = (math.cos(pa), -math.sin(pa))
            d = (math.cos(a), -math.sin(a))
            t = self._ray_poly(poly, cx, cy, pd[0], pd[1])
            if t is None:
                continue
            hx, hy = cx + pd[0] * t, cy + pd[1] * t
            base = (hx - d[0] * 6.0, hy - d[1] * 6.0)
            n = (-d[1], d[0])
            sgn = 1.0 if n[0] * light[0] + n[1] * light[1] >= 0 else -1.0
            parts.append((base, d, n, sgn, length * scale + 6.0, wcells * q * scale, i))

        def cells(base, d, n, length, width, grow):
            step = q * 0.5
            s = 0.0
            while s <= length + grow:
                tt = s / length
                half = max(0.0, width * 0.5 * (1.0 - min(1.0, tt)) ** 0.9) + grow
                u = -half
                while u <= half + 1e-6:
                    yield (base[0] + d[0] * s + n[0] * u, base[1] + d[1] * s + n[1] * u), tt, (u / half if half else 0.0)
                    u += step
                s += step

        for base, d, n, sgn, length, width, i in parts:
            for (x, y), tt, uu in cells(base, d, n, length, width, q):
                self._cell(screen, pal["edge"], x, y)
        for base, d, n, sgn, length, width, i in parts:
            glint = (self.time * 0.9 + i * 0.37) % 1.8
            for (x, y), tt, uu in cells(base, d, n, length, width, 0.0):
                v = uu * sgn
                if tt > 0.8 or v > 0.35:
                    color = pal["shine"]
                elif v < -0.45:
                    color = pal["dark"] if tt < 0.6 else pal["body"]
                else:
                    color = pal["light"]
                if abs(tt - glint) < 0.05 and abs(uu) < 0.5:
                    color = pal["white"]
                self._cell(screen, color, x, y)

    def _draw_star(self, screen, x, y, phase, color, white, size, snowflake):
        inten = math.sin(math.pi * min(1.0, max(0.0, phase)))
        arm = max(1, int(round(inten * size)))
        q = PIXEL_SIZE
        self._cell(screen, white, x, y)
        for k in range(1, arm + 1):
            c = white if (k == arm and arm >= 3) else color
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self._cell(screen, c, x + dx * k * q, y + dy * k * q)
            if snowflake and k <= (arm + 1) // 2:
                for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                    self._cell(screen, color, x + dx * k * q, y + dy * k * q)

    def _draw_fx(self, screen, offset_x, pal):
        cx, cy = self.rect.center
        for x, y, _, _, life, max_life, size, key, _, kind in self.fx:
            color = pal.get(key, pal["light"])
            phase = 1.0 - life / max_life
            if kind in ("star", "star_x"):
                self._draw_star(screen, cx + x + offset_x, cy + y, phase, color, pal["white"], size, kind == "star_x")
            elif kind == "bubble":
                r = max(2, int(size * (0.45 + 0.55 * min(1.0, phase * 1.4))))
                px, py = int(x + offset_x), int(y)
                if phase > 0.9:
                    for dx, dy in ((r + 2, 0), (-r - 2, 0), (0, r + 2), (0, -r - 2)):
                        self._cell(screen, color, px + dx, py + dy)
                else:
                    pygame.draw.circle(screen, color, (px, py), r, 1)
                    self._cell(screen, pal["white"], px - r // 2, py - r // 2)
            elif kind == "ember":
                c = pal["shine"] if int(life * 24) % 2 else pal["light"]
                s = 1 if life / max_life < 0.45 else 2
                self._cell(screen, c, x + offset_x, y, s, s)
            elif kind == "spark":
                self._cell(screen, color, x + offset_x, y, 1, 1)
            elif kind == "snow":
                self._cell(screen, color, x + offset_x, y)
            else:
                s = 1 if life / max_life < 0.5 else 2
                self._cell(screen, color, x + offset_x, y, s, s)
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
