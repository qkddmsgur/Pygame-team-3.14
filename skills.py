# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import math
import random
import pygame
from pygame.math import Vector2
import elements
from level import GIMMICKS
from pixel import PixelCanvas
from rope import Rope
from settings import (TILE, FIRE_SLASH_RADIUS, FIRE_SLASH_TIME, FIRE_DAMAGE, FIRE_TICK,
                      WATER_JET_RANGE, WATER_JET_TIME, WATER_JET_WIDTH, WATER_JET_HIT_WIDTH, WATER_DAMAGE,
                      ACID_ORB_RANGE, ACID_ORB_GRAVITY, ACID_ORB_RADIUS, ACID_BURST_RADIUS, ACID_DAMAGE,
                      ACID_PUDDLE_TIME, ACID_PUDDLE_WIDTH, ACID_PUDDLE_TICK, ACID_PUDDLE_DAMAGE,
                      ICE_COUNT, ICE_WINDUP, ICE_INTERVAL, ICE_SPEED, ICE_DAMAGE, PIXEL_SIZE)


def _aim(origin, scene):
    d = scene.mouse_world() - origin
    if d.length_squared() < 1e-6:
        return Vector2(scene.player.facing, 0.0)
    return d.normalize()


def _mob_radius(mob):
    hb = mob.hitbox
    return max(hb.w, hb.h) / 2.0


def _is_boss(mob):
    return getattr(mob, "is_boss", False)


def _circle_hits(mob, center, radius):
    if not _is_boss(mob):
        return (Vector2(mob.hitbox.center) - center).length() <= radius + _mob_radius(mob)
    hb = mob.hitbox
    nx = max(hb.left, min(center.x, hb.right))
    ny = max(hb.top, min(center.y, hb.bottom))
    return (center.x - nx) ** 2 + (center.y - ny) ** 2 <= radius ** 2


def _seg_hits(mob, a, b, pad):
    if not _is_boss(mob):
        return _seg_dist(Vector2(mob.hitbox.center), a, b) <= _mob_radius(mob) + pad / 2.0
    box = mob.hitbox.inflate(pad, pad)
    length = (b - a).length()
    n = max(1, int(length // 6))
    for i in range(n + 1):
        p = a + (b - a) * (i / n)
        if box.collidepoint(p.x, p.y):
            return True
    return False


def _seg_dist(p, a, b):
    ab = b - a
    l2 = ab.length_squared()
    if l2 == 0:
        return (p - a).length()
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return (p - (a + ab * t)).length()


def _cells(screen, color, x, y, n=1):
    q = PIXEL_SIZE
    pygame.draw.rect(screen, color, (int(x // q) * q, int(y // q) * q, q * n, q * n))


def react_point(scene, element, point, origin):
    lv = scene.level
    rule = lv.gimmick_at(point.x, point.y)
    if rule is None or rule["element"] != element:
        return False
    cells = lv.convert_cluster(point.x, point.y)
    if not cells:
        return False
    from gimmick_fx import GimmickFx
    scene.skill_fx.append(GimmickFx(origin, point, cells, element, beam=False))
    return True


def react_area(scene, element, center, radius, origin=None):
    lv = scene.level
    center = Vector2(center)
    origin = center if origin is None else origin
    c0, c1 = int((center.x - radius) // TILE), int((center.x + radius) // TILE)
    r0, r1 = int((center.y - radius) // TILE), int((center.y + radius) // TILE)
    total = 0
    for r in range(max(0, r0), min(lv.row_count - 1, r1) + 1):
        for c in range(max(0, c0), min(lv.col_count - 1, c1) + 1):
            rule = GIMMICKS.get(lv.kind[r][c])
            if rule is None or rule["element"] != element:
                continue
            x, y = c * TILE, r * TILE
            nx, ny = max(x, min(center.x, x + TILE)), max(y, min(center.y, y + TILE))
            if (nx - center.x) ** 2 + (ny - center.y) ** 2 > radius ** 2:
                continue
            h = TILE // 2
            for sx, sy in ((x + h, y + h), (x + h, y + 1), (x + h, y + TILE - 1), (x + 1, y + h), (x + TILE - 1, y + h)):
                target = Vector2(sx, sy)
                dist = (target - center).length()
                if dist < 1e-6:
                    continue
                res = Rope.raycast(center, target, lv, max_len=dist + 6.0)
                if res is None:
                    continue
                hit = res[0]
                if (hit - center).length() <= radius + 2.0 and react_point(scene, element, hit, origin):
                    total += 1
                    break
    return total


class Effect:
    alive = True

    def update(self, dt, scene):
        pass

    def draw(self, screen, ox):
        pass


class FireSlash(Effect):
    TAIL = 2.0 * math.pi
    FIRE_PART = 0.45
    NB = 48
    POP_TIME = 0.2
    FLASH_TIME = 0.12

    def __init__(self, scene):
        self.pal = elements.palette("F")
        self.t = 0.0
        self.origin = Vector2(scene.player.center.x, scene.player.center.y)
        self.mx = 1.0 if scene.player.facing >= 0 else -1.0
        self.dir = 1.0
        self.begin = math.pi / 2.0
        self.progress = 0.0
        self.embers = []
        rng = random.Random(11)
        self.blobs = [(rng.random(), rng.random(), rng.random(), rng.random()) for _ in range(self.NB)]
        self.streaks = [dict(ang=rng.uniform(0, 2 * math.pi), r=rng.uniform(0.25, 0.95), length=rng.uniform(0.16, 0.34) * FIRE_SLASH_RADIUS,
                             tilt=rng.uniform(-0.9, 0.9), width=rng.uniform(0.012, 0.028) * FIRE_SLASH_RADIUS,
                             start=rng.uniform(0.0, 0.45), key=rng.choice(("light", "light", "body", "shine")))
                        for _ in range(18)]
        self.orbs = [(rng.uniform(0.15, 0.62), rng.uniform(0, 2 * math.pi), rng.uniform(0.035, 0.07), rng.choice(("light", "shine")))
                     for _ in range(7)]

        self.ticks_total = max(1, int(round(FIRE_SLASH_TIME / FIRE_TICK)))
        self.ticks_done = 0
        self._boss_hit = set()
        self._hit_mobs(scene)
        react_area(scene, "F", self.origin, FIRE_SLASH_RADIUS, self.origin)

    def _hit_mobs(self, scene):
        self.ticks_done += 1
        per_tick = FIRE_DAMAGE / self.ticks_total
        for mob in scene.mobs:
            if mob.dying > 0:
                continue
            if _circle_hits(mob, self.origin, FIRE_SLASH_RADIUS):
                if _is_boss(mob):
                    if id(mob) not in self._boss_hit:
                        self._boss_hit.add(id(mob))
                        mob.damage(FIRE_DAMAGE)
                else:
                    mob.damage(per_tick)

    def _angle(self, s):
        return self.begin + self.dir * s

    def _d(self):
        f = FIRE_SLASH_TIME * self.FIRE_PART
        return min(1.0, max(0.0, (self.t - f) / max(1e-6, FIRE_SLASH_TIME - f)))

    def update(self, dt, scene):
        self.t += dt
        self.origin = Vector2(scene.player.center.x, scene.player.center.y)
        due = min(self.ticks_total, int(self.t / FIRE_TICK) + 1)
        while self.ticks_done < due:
            self._hit_mobs(scene)
        R = FIRE_SLASH_RADIUS
        if self.t < FIRE_SLASH_TIME:
            d = self._d()
            for _ in range(4 + int(4 * d)):
                ang = random.uniform(0, 2 * math.pi)
                r = R * random.uniform(0.75, 1.05)
                c, sn = math.cos(ang), math.sin(ang)
                pos = self.origin + Vector2(c, sn) * r
                sp = random.uniform(30, 120)
                self.embers.append([pos.x, pos.y, c * sp - sn * 40 * self.mx + random.uniform(-20, 20), sn * sp + c * 40 * self.mx - random.uniform(0, 40), random.uniform(0.25, 0.6), random.choice(("light", "shine", "body"))])
        for e in self.embers:
            e[0] += e[2] * dt
            e[1] += e[3] * dt
            e[4] -= dt
        self.embers = [e for e in self.embers if e[4] > 0]
        if self.t > FIRE_SLASH_TIME and not self.embers:
            self.alive = False

    def draw(self, screen, ox):
        R = FIRE_SLASH_RADIUS
        o = self.origin + Vector2(ox, 0)
        pal = self.pal
        T = FIRE_SLASH_TIME
        d = self._d()
        if self.t < T:
            M = R * 1.35
            cv = PixelCanvas(o.x - M, o.y - M, o.x + M, o.y + M)
            q = cv.s
            gu = min(1.0, self.t / self.POP_TIME)
            grow = 0.15 + 0.85 * (1.0 - (1.0 - gu) ** 3)
            keep = 1.0 - d

            def pol(r, ang):
                return (o.x + self.mx * math.cos(ang) * r, o.y + math.sin(ang) * r)

            def circle(color, r, ang, rad):
                c = cv.pt(pol(r, ang))
                pygame.draw.circle(cv.surf, color, (int(c[0]), int(c[1])), max(1, int(rad / q)))

            def band(color, r1, r2, a, b):
                if r2 > r1:
                    pygame.draw.polygon(cv.surf, color, cv.pts([pol(r1, a), pol(r2, a), pol(r2, b), pol(r1, b)]))

            def profile(ang):
                wob = 0.035 * math.sin(ang * 5.0 + self.t * 30.0) + 0.02 * math.sin(ang * 11.0 - self.t * 41.0)
                ro = R * grow * (0.90 + wob)
                thick = R * grow * 0.30 * (1.0 + 0.5 * wob) * keep ** 0.8
                return 0.6, ro, thick

            disc_a = int(70 - 35 * d)
            pygame.draw.polygon(cv.surf, (70, 12, 22, disc_a), cv.pts([pol(R * 0.96 * grow, i * 2 * math.pi / 48) for i in range(48)]))
            rim_a = int(40 + 150 * d)
            for i in range(48):
                a, b = i * 2 * math.pi / 48, (i + 1) * 2 * math.pi / 48 + 0.01
                band((226, 80, 52, rim_a), R * 0.955 * grow, R * 0.995 * grow, a, b)

            n = 120
            for k in range(n):
                a = k * 2 * math.pi / n
                bi = int(k * self.NB / n) % self.NB
                r0, r1, r2, r3 = self.blobs[bi]
                if r0 > keep or k % 2:
                    continue
                fade, ro, thick = profile(a)
                br = R * (0.06 + 0.07 * fade) * (0.75 + 0.5 * r1) * (0.4 + 0.6 * keep) * min(1.0, 0.4 + (1.0 - fade) / 0.08)
                circle(pal["dark"] if r2 < 0.45 else pal["body"], ro - br * 0.2, a + 0.03 * math.sin(self.t * 25.0 + r3 * 6.0), br * 1.25 * (0.85 + 0.15 * math.sin(self.t * 33.0 + r1 * 6.0)))

            if keep > 0.02:
                ns = 120
                s0 = self.progress - self.TAIL
                for k in range(ns):
                    sa = s0 + self.TAIL * k / ns
                    sb = s0 + self.TAIL * (k + 1) / ns + 0.012
                    a, b = self._angle(sa), self._angle(sb)
                    fade, ro, thick = profile(a)
                    ri = max(R * 0.1, ro - thick)
                    for lo, hi, key in ((0.0, 1.0, "dark"), (0.10, 0.92, "body"), (0.30, 0.78, "light"), (0.45, 0.66, "shine")):
                        if key == "shine" and fade < 0.4:
                            continue
                        band(pal[key], ri + thick * lo, ri + thick * hi, a, b)

            if keep > 0.05:
                for k in range(40):
                    r0, r1, r2, r3 = self.blobs[k % self.NB]
                    if r0 > keep:
                        continue
                    a = k * 2 * math.pi / 40 + 0.07 * math.sin(self.t * 20.0 + r1 * 6.0)
                    pulse = 0.5 + 0.5 * math.sin(self.t * 38.0 + r2 * 6.3)
                    fade, ro, thick = profile(a)
                    ln = R * (0.05 + 0.14 * r3) * (0.45 + 0.55 * pulse) * keep
                    wdt = 0.06 + 0.04 * r1
                    tip = pol(ro + ln, a + 0.30)
                    pts = [pol(ro - thick * 0.15, a - wdt), tip, pol(ro - thick * 0.15, a + wdt)]
                    pygame.draw.polygon(cv.surf, pal["body"] if r2 > 0.4 else pal["light"], cv.pts(pts))

            for k in range(0, 120, 2):
                a = k * 2 * math.pi / 120
                r0, r1, r2, r3 = self.blobs[int(k * self.NB / 120) % self.NB]
                if r0 > keep:
                    continue
                fade, ro, thick = profile(a)
                ri = max(R * 0.1, ro - thick)
                circle(pal["shine"] if r2 > 0.7 else pal["light"], ri + thick * (0.35 + 0.3 * r3), a, max(2.0, thick * (0.10 + 0.12 * r1)))

            for r, ph, size, key in self.orbs:
                a = ph
                circle(pal[key], R * r * (0.8 + 0.2 * keep), a, R * size * keep)

            if self.t < self.FLASH_TIME:
                fu = self.t / self.FLASH_TIME
                fr = R * (0.10 + 0.55 * (1.0 - (1.0 - fu) ** 3))
                fa = int(255 * (1.0 - fu ** 2.5))
                c = cv.pt((o.x, o.y))
                cx, cy = int(c[0]), int(c[1])
                pygame.draw.circle(cv.surf, (*pal["body"], int(fa * 0.9)), (cx, cy), max(1, int(fr / q)))
                pygame.draw.circle(cv.surf, (*pal["light"], fa), (cx, cy), max(1, int(fr * 0.72 / q)))
                pygame.draw.circle(cv.surf, (*pal["shine"], fa), (cx, cy), max(1, int(fr * 0.42 / q)))
                pygame.draw.circle(cv.surf, (255, 255, 255, fa), (cx, cy), max(1, int(fr * 0.2 / q)))

            for st in self.streaks:
                life = (d - st["start"]) / max(1e-6, 1.0 - st["start"])
                if life <= 0 or life >= 1:
                    continue
                c = pol(R * st["r"] * (0.65 + 0.40 * life), st["ang"])
                ph = st["ang"] + math.pi / 2 + st["tilt"]
                ln = st["length"] * math.sin(math.pi * life ** 0.7)
                w = st["width"] * (1.0 - 0.5 * life)
                dx, dy, px, py = self.mx * math.cos(ph), math.sin(ph), -self.mx * math.sin(ph), math.cos(ph)
                pts = [(c[0] + dx * ln, c[1] + dy * ln), (c[0] + px * w, c[1] + py * w), (c[0] - dx * ln * 0.6, c[1] - dy * ln * 0.6), (c[0] - px * w, c[1] - py * w)]
                pygame.draw.polygon(cv.surf, pal[st["key"]], cv.pts(pts))
            cv.blit_to(screen)

        for x, y, _, _, life, key in self.embers:
            _cells(screen, pal[key], x + ox, y, 1 if life < 0.2 else 2)


class WaterJet(Effect):
    TRAVEL = 0.04
    RING_TIME = 0.22
    RINGS = 4

    def __init__(self, scene):
        self.pal = elements.palette("W")
        self.t = 0.0
        self.spray = []
        origin = Vector2(scene.player.center.x, scene.player.center.y)
        d = _aim(origin, scene)
        start = origin + d * 14.0
        level = scene.level
        L = 0.0
        self.hit_wall = False
        if level.is_solid_at(start.x, start.y):
            self.hit_wall = True
        else:
            while L < WATER_JET_RANGE:
                L += 4.0
                p = start + d * L
                if level.is_solid_at(p.x, p.y):
                    L -= 4.0
                    self.hit_wall = True
                    break
        self.start, self.dir, self.length = start, d, L
        self.end = start + d * L
        if self.hit_wall:
            wall_pt = start if level.is_solid_at(start.x, start.y) else start + d * (L + 4.0)
            react_point(scene, "W", wall_pt, origin)

        for mob in scene.mobs:
            if mob.dying > 0:
                continue
            if _seg_hits(mob, self.start, self.end, WATER_JET_HIT_WIDTH):
                mob.damage(WATER_DAMAGE)

        if self.hit_wall:
            for _ in range(14):
                self._splash()

    def _splash(self):
        ang = math.atan2(-self.dir.y, -self.dir.x) + random.uniform(-1.2, 1.2)
        sp = random.uniform(70, 200)
        self.spray.append([self.end.x, self.end.y, math.cos(ang) * sp, math.sin(ang) * sp, random.uniform(0.2, 0.35)])

    @property
    def envelope(self):
        hold = 0.06
        if self.t < hold:
            return 1.0
        return max(0.0, 1.0 - (self.t - hold) / max(1e-6, WATER_JET_TIME - hold)) ** 1.2

    def update(self, dt, scene):
        self.t += dt
        if self.hit_wall and self.t < 0.12 and random.random() < 0.6:
            self._splash()
        for sp in self.spray:
            sp[3] += 600.0 * dt
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[4] -= dt
        self.spray = [sp for sp in self.spray if sp[4] > 0]
        if self.t >= WATER_JET_TIME and not self.spray:
            self.alive = False

    def draw(self, screen, ox):
        pal = self.pal
        env = self.envelope
        w = WATER_JET_WIDTH * env
        vis = self.length * min(1.0, self.t / self.TRAVEL)
        if self.t < WATER_JET_TIME and vis > 2:
            s = self.start + Vector2(ox, 0)
            e = s + self.dir * vis
            pad = WATER_JET_WIDTH * 3 + 40
            cv = PixelCanvas(min(s.x, e.x) - pad, min(s.y, e.y) - pad, max(s.x, e.x) + pad, max(s.y, e.y) + pad)
            q = cv.s
            p1, p2 = cv.pt(s), cv.pt(e)
            if w >= 1.0:
                for frac, color in ((1.0, pal["dark"]), (0.78, pal["body"]), (0.5, pal["light"]), (0.2, pal["shine"])):
                    pygame.draw.line(cv.surf, color, p1, p2, max(1, int(round(w * frac / q))))
                d, L = self.dir, vis
                for i in range(int(L / 30) + 1):
                    u = (i * 30 + self.t * 520.0) % max(1.0, L)
                    side = math.sin(i * 2.3 + self.t * 9.0) * w * 0.3
                    pos = s + d * u + Vector2(-d.y, d.x) * side
                    cx, cy = cv.pt(pos)
                    pygame.draw.rect(cv.surf, pal["white"], (int(cx), int(cy), 1, 1))
            if self.t < 0.06:
                fr = 9.0 * (1.0 - self.t / 0.06) + 3.0
                c = cv.pt(s)
                pygame.draw.circle(cv.surf, pal["light"], (int(c[0]), int(c[1])), max(1, int(fr / q)))
                pygame.draw.circle(cv.surf, pal["white"], (int(c[0]), int(c[1])), max(1, int(fr * 0.5 / q)))
            d = self.dir
            perp = Vector2(-d.y, d.x)
            for i in range(self.RINGS):
                rt = self.t - 0.012 * i
                if rt <= 0 or rt >= self.RING_TIME:
                    continue
                k = rt / self.RING_TIME
                u = 16.0 + 22.0 * i + 300.0 * rt
                if u > vis:
                    continue
                r = (7.0 + 2.5 * i) * (1.0 + 1.6 * k)
                depth = 2.2
                color = pal["shine"] if k < 0.55 else pal["light"]
                c0 = s + d * u
                pts = []
                for j in range(20):
                    th = j * 2 * math.pi / 20
                    pts.append(cv.pt(c0 + d * (math.cos(th) * depth) + perp * (math.sin(th) * r)))
                if k < 0.8:
                    pygame.draw.lines(cv.surf, color, True, pts, 1)
            cv.blit_to(screen)
        for x, y, _, _, life in self.spray:
            _cells(screen, pal["light"] if life > 0.15 else pal["shine"], x + ox, y)


class AcidOrb(Effect):
    def __init__(self, scene):
        self.pal = elements.palette("A")
        o = Vector2(scene.player.center.x, scene.player.center.y - 4)
        target = scene.mouse_world() - o
        dist = target.length()
        if dist > ACID_ORB_RANGE:
            target = target * (ACID_ORB_RANGE / dist)
            dist = ACID_ORB_RANGE
        T = max(0.35, min(0.85, dist / 560.0))
        self.vel = Vector2(target.x / T, target.y / T - 0.5 * ACID_ORB_GRAVITY * T)
        self.pos = o
        self.trail = []
        self.t = 0.0

    def update(self, dt, scene):
        self.t += dt
        steps = 3
        h = dt / steps
        for _ in range(steps):
            prev = Vector2(self.pos.x, self.pos.y)
            self.vel.y += ACID_ORB_GRAVITY * h
            self.pos += self.vel * h
            for mob in scene.mobs:
                if mob.dying > 0:
                    continue
                hb = mob.hitbox
                nx = max(hb.left, min(self.pos.x, hb.right))
                ny = max(hb.top, min(self.pos.y, hb.bottom))
                if (self.pos.x - nx) ** 2 + (self.pos.y - ny) ** 2 <= ACID_ORB_RADIUS ** 2:
                    if mob.kind == "ground":
                        self._burst(scene, self.pos, puddle=True, floor_from=Vector2(mob.rect.centerx, mob.rect.bottom - 1))
                    else:
                        self._burst(scene, self.pos, puddle=False)
                    return
            if scene.level.is_solid_at(self.pos.x, self.pos.y):
                self._burst(scene, prev, puddle=True)
                return
        self.trail.append((self.pos.x, self.pos.y))
        self.trail = self.trail[-7:]
        if self.pos.y > scene.level.pixel_height + 160 or self.t > 3.0:
            self.alive = False

    def _burst(self, scene, pos, puddle, floor_from=None):
        self.alive = False
        scene.skill_fx.append(AcidBurst(scene, pos))
        if puddle:
            src = pos if floor_from is None else floor_from
            for k in range(0, 49, 2):
                if scene.level.is_solid_at(src.x, src.y + k):
                    floor_y = int((src.y + k) // TILE) * TILE
                    scene.skill_fx.append(AcidPuddle(src.x, floor_y))
                    break

    def draw(self, screen, ox):
        pal = self.pal
        r = ACID_ORB_RADIUS
        pts = [(x + ox, y) for x, y in self.trail] + [(self.pos.x + ox, self.pos.y)]
        cv = PixelCanvas(min(p[0] for p in pts) - r - 4, min(p[1] for p in pts) - r - 4,
                         max(p[0] for p in pts) + r + 4, max(p[1] for p in pts) + r + 4)
        for i, (x, y) in enumerate(self.trail):
            rr = max(1.0, r * (0.25 + 0.5 * i / max(1, len(self.trail))) / cv.s)
            pygame.draw.circle(cv.surf, pal["light"], cv.pt((x + ox, y)), int(round(rr)))
        c = cv.pt((self.pos.x + ox, self.pos.y))
        pygame.draw.circle(cv.surf, pal["edge"], c, int(round(r / cv.s)) + 1)
        pygame.draw.circle(cv.surf, pal["body"], c, int(round(r / cv.s)))
        pygame.draw.circle(cv.surf, pal["light"], (c[0] + 0.6, c[1] + 0.8), max(1, int(round(r / cv.s)) - 2))
        pygame.draw.rect(cv.surf, pal["white"], (int(c[0] - 1.5), int(c[1] - 2), 1, 1))
        cv.blit_to(screen)


class AcidBurst(Effect):
    DUR = 0.38

    def __init__(self, scene, pos):
        self.pal = elements.palette("A")
        self.pos = Vector2(pos.x, pos.y)
        self.t = 0.0
        self.drops = [[random.uniform(0, 2 * math.pi), random.uniform(0.5, 1.0)] for _ in range(10)]
        for mob in scene.mobs:
            if mob.dying <= 0 and _circle_hits(mob, self.pos, ACID_BURST_RADIUS):
                mob.damage(ACID_DAMAGE)
        react_area(scene, "A", self.pos, ACID_BURST_RADIUS, self.pos)

    def update(self, dt, scene):
        self.t += dt
        if self.t >= self.DUR:
            self.alive = False

    def draw(self, screen, ox):
        pal = self.pal
        R = ACID_BURST_RADIUS
        u = self.t / self.DUR
        r = R * (1.0 - (1.0 - min(1.0, u * 1.6)) ** 2)
        c = self.pos + Vector2(ox, 0)
        cv = PixelCanvas(c.x - R - 12, c.y - R - 12, c.x + R + 12, c.y + R + 12)
        cc = cv.pt(c)
        thick = max(1, int(round(R * 0.16 * (1.0 - u) / cv.s)) + 1)
        pygame.draw.circle(cv.surf, pal["dark"], cc, max(1, int(r / cv.s)), thick + 1)
        pygame.draw.circle(cv.surf, pal["body"], cc, max(1, int(r / cv.s)), thick)
        if u < 0.7:
            pygame.draw.circle(cv.surf, pal["light"], cc, max(1, int(r * 0.97 / cv.s)), max(1, thick - 1))
            fill = pygame.Surface(cv.surf.get_size(), pygame.SRCALPHA)
            pygame.draw.circle(fill, pal["light"] + (60,), cc, max(1, int(r / cv.s)))
            cv.surf.blit(fill, (0, 0))
        for ang, sp in self.drops:
            dr = r * (0.5 + 0.6 * sp)
            pygame.draw.rect(cv.surf, pal["shine"], (int(cc[0] + math.cos(ang) * dr / cv.s), int(cc[1] + math.sin(ang) * dr / cv.s), 1, 1))
        cv.blit_to(screen)


class AcidPuddle(Effect):

    def __init__(self, x, floor_y):
        self.pal = elements.palette("A")
        w = ACID_PUDDLE_WIDTH
        self.rect = pygame.Rect(int(x - w / 2), int(floor_y - 18), int(w), 18)
        self.floor_y = floor_y
        self.t = 0.0
        self.tick = ACID_PUDDLE_TICK * 0.5
        self.bubbles = [[random.uniform(0.1, 0.9), random.uniform(0, 1)] for _ in range(6)]

    def update(self, dt, scene):
        self.t += dt
        self.tick -= dt
        if self.tick <= 0:
            self.tick += ACID_PUDDLE_TICK
            for mob in scene.mobs:
                if mob.dying <= 0 and self.rect.colliderect(mob.hitbox):
                    mob.damage(ACID_PUDDLE_DAMAGE)
            probe = self.rect.inflate(4, 4)
            for t in scene.level.solids_near(probe):
                if probe.colliderect(t):
                    react_point(scene, "A", Vector2(t.centerx, t.centery), Vector2(self.rect.center))
        if self.t >= ACID_PUDDLE_TIME:
            self.alive = False

    def draw(self, screen, ox):
        left = ACID_PUDDLE_TIME - self.t
        if left < 0.6 and int(self.t * 16) % 2:
            return
        pal = self.pal
        grow = min(1.0, self.t / 0.18)
        w = self.rect.w * grow
        cx = self.rect.centerx + ox
        y = self.floor_y
        cv = PixelCanvas(cx - w / 2 - 6, y - 26, cx + w / 2 + 6, y + 2)
        top = cv.pt((cx - w / 2, y - 9))
        wc, hc = w / cv.s, 9 / cv.s
        pygame.draw.ellipse(cv.surf, pal["edge"], (top[0] - 1, top[1] - 1, wc + 2, hc + 2))
        pygame.draw.ellipse(cv.surf, pal["body"], (top[0], top[1], wc, hc))
        pygame.draw.ellipse(cv.surf, pal["light"], (top[0] + wc * 0.15, top[1] + 1, wc * 0.7, max(1, hc - 3)))
        for k, (fx, ph) in enumerate(self.bubbles):
            u = (self.t * 0.9 + ph) % 1.0
            bx = cx - w / 2 + fx * w
            by = y - 4 - u * 16
            c = cv.pt((bx, by))
            pygame.draw.circle(cv.surf, pal["shine"] if u < 0.85 else pal["white"], c, 1 if u < 0.5 else 2, 1)
        cv.blit_to(screen)


class IcicleVolley(Effect):
    def __init__(self, scene):
        self.pal = elements.palette("I")
        self.t = 0.0
        offs = [(-36, -38), (0, -56), (36, -38)]
        self.icicles = []
        for i in range(ICE_COUNT):
            ox, oy = offs[i % len(offs)]
            self.icicles.append({"off": Vector2(ox, oy), "state": "form", "pos": Vector2(), "vel": Vector2(),
                                 "dir": Vector2(1, 0), "born": 0.06 * i, "launch": ICE_WINDUP + ICE_INTERVAL * i})
        self.shards = []

    def update(self, dt, scene):
        self.t += dt
        player = scene.player
        for ic in self.icicles:
            if ic["state"] == "form":
                bob = math.sin(self.t * 14.0 + ic["off"].x) * 1.5
                ic["pos"] = Vector2(player.center.x + ic["off"].x, player.center.y + ic["off"].y + bob)
                d = scene.mouse_world() - ic["pos"]
                if d.length_squared() > 1e-6:
                    ic["dir"] = d.normalize()
                if self.t >= ic["launch"]:
                    ic["state"] = "fly"
                    ic["vel"] = ic["dir"] * ICE_SPEED
            elif ic["state"] == "fly":
                for _ in range(2):
                    ic["pos"] += ic["vel"] * (dt / 2)
                    tip = ic["pos"] + ic["dir"] * 18
                    if scene.level.is_solid_at(tip.x, tip.y) or scene.level.is_cloud_at(tip.x, tip.y):
                        react_point(scene, "I", tip, ic["pos"])
                        self._shatter(ic)
                        break
                    if not (-200 < ic["pos"].x < scene.level.pixel_width + 200 and -200 < ic["pos"].y < scene.level.pixel_height + 300):
                        self._shatter(ic)
                        break
                    target = None
                    for mob in scene.mobs:
                        if mob.dying <= 0 and mob.hitbox.inflate(8, 8).collidepoint(tip.x, tip.y):
                            target = mob
                            break
                    if target is not None:
                        target.damage(ICE_DAMAGE)
                        self._shatter(ic)
                        break
        for s in self.shards:
            s[3] += 500.0 * dt
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
        self.shards = [s for s in self.shards if s[4] > 0]
        if all(ic["state"] == "dead" for ic in self.icicles) and not self.shards:
            self.alive = False

    def _shatter(self, ic):
        ic["state"] = "dead"
        tip = ic["pos"] + ic["dir"] * 18
        for _ in range(9):
            ang = random.uniform(0, 2 * math.pi)
            sp = random.uniform(60, 220)
            self.shards.append([tip.x, tip.y, math.cos(ang) * sp, math.sin(ang) * sp - 40, random.uniform(0.25, 0.5)])

    def draw(self, screen, ox):
        pal = self.pal
        for ic in self.icicles:
            if ic["state"] == "dead":
                continue
            grow = 1.0 if ic["state"] == "fly" else max(0.0, min(1.0, (self.t - ic["born"]) / 0.12))
            if grow <= 0:
                continue
            p = ic["pos"] + Vector2(ox, 0)
            d = ic["dir"]
            nrm = Vector2(-d.y, d.x)
            half_len, half_w = 21 * grow, 8.0 * grow
            tip = p + d * half_len
            bl, br = p - d * half_len * 0.45 + nrm * half_w, p - d * half_len * 0.45 - nrm * half_w
            back = p - d * half_len * 0.85
            nl, nr = p - d * half_len * 0.7 + nrm * half_w * 0.35, p - d * half_len * 0.7 - nrm * half_w * 0.35
            pts = (tip, bl, back, br)
            xs = [q.x for q in pts]
            ys = [q.y for q in pts]
            cv = PixelCanvas(min(xs) - 10, min(ys) - 10, max(xs) + 10, max(ys) + 10)
            body = cv.pts([tip, bl, nl, back, nr, br])
            pygame.draw.polygon(cv.surf, pal["light"], body)
            pygame.draw.polygon(cv.surf, pal["shine"], cv.pts([tip, bl, p - d * half_len * 0.1 + nrm * half_w * 0.1]))
            pygame.draw.polygon(cv.surf, pal["dark"], cv.pts([tip, br, p - d * half_len * 0.1 - nrm * half_w * 0.1]))
            pygame.draw.polygon(cv.surf, pal["edge"], body, 1)
            tail = back
            if ic["state"] == "fly":
                for k in range(1, 4):
                    q = cv.pt(tail - d * k * 7 + nrm * math.sin(self.t * 40 + k) * 2)
                    pygame.draw.rect(cv.surf, pal["shine"], (int(q[0]), int(q[1]), 1, 1))
            cv.blit_to(screen)
        for x, y, _, _, life in self.shards:
            _cells(screen, pal["shine"] if life > 0.2 else pal["light"], x + ox, y)


def cast(element, scene):
    kinds = {"F": FireSlash, "W": WaterJet, "A": AcidOrb, "I": IcicleVolley}
    cls = kinds.get(element)
    return [cls(scene)] if cls else []
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲