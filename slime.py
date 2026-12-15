# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
# 슬라임 몸체: 윤곽 점들이 스프링으로 연결된 말랑한 덩어리
# 충돌 판정은 player.py 의 사각형 담당, 여기는 보이는 모양만 담당
#
# [점 하나의 운동] 목표 위치를 따라가는 스프링-댐퍼
#   a = k * (목표 - p) - c * (v - v_body) + s * (이웃 평균 - p)
#   v = v + a * dt
#   p = p + v * dt
#   감쇠를 몸 속도 기준의 상대 속도에 적용 -> 등속 이동 중에는 뒤로 처지지 않음
import math
from pygame.math import Vector2
import pixel
from curves import smooth_closed, dome_points
from settings import (PLAYER_W, PLAYER_H, SLIME_POINTS, SLIME_MARGIN, SLIME_BASE_ROUND, SLIME_K,
                      SLIME_C, SLIME_SMOOTH, SLIME_MAX_DEV, SQUASH_K, SQUASH_C, SLIME_IMPACT_GAIN,
                      SLIME_IMPACT_MIN, SLIME_STRETCH_PER_SPEED, SLIME_STRETCH_MAX,
                      SLIME_FLAT_SPEED, SLIME_FLAT_SX, SLIME_FLAT_SY, SLIME_TIP_LENGTH,
                      SLIME_TIP_TAPER, SLIME_TIP_REACH)


class SlimeBody:
    def __init__(self, player):
        self.n = SLIME_POINTS
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        # 기준 모양: 바닥 중앙이 원점인 돔 (y 는 아래가 +)
        self.rest = dome_points(0.0, SLIME_MARGIN, PLAYER_W / 2 + SLIME_MARGIN,
                                PLAYER_H + 2 * SLIME_MARGIN, self.n, SLIME_BASE_ROUND)
        self.pos = [Vector2() for _ in range(self.n)]
        self.vel = [Vector2() for _ in range(self.n)]
        self.sq = Vector2(0.0, 0.0)    # 가로/세로 크기 변화량 (0 이면 원래 크기)
        self.sq_vel = Vector2(0.0, 0.0)    # 크기 변화 속도
        self.flat = 0.0    # 납작해진 정도 (0 ~ 1)
        self.softness = 1.0    # 작을수록 말랑함
        self.time = 0.0
        self.snap(player)

    @staticmethod
    def _origin(player):
        # 몸 바닥 중앙
        return player.pos.x + player.w / 2, player.pos.y + player.h

    def snap(self, player):
        # 모양 즉시 초기화 (리스폰용)
        ox, oy = self._origin(player)
        for i, r in enumerate(self.rest):
            self.pos[i].update(ox + r.x, oy + r.y)
            self.vel[i].update(0.0, 0.0)
        self.sq.update(0.0, 0.0)
        self.sq_vel.update(0.0, 0.0)
        self.flat = 1.0 if player.sliding else 0.0

    # ------------------------------------------------------------
    # [동작 순서] 충격 반영 -> 크기 복원 -> 목표 모양 계산 -> 점별 스프링 힘 -> 이동/벽 처리
    def update(self, dt, player, level):
        self.time += dt
        body_vel = player.vel

        # 1) 충돌 충격을 찌그러짐 속도에 더함. 부딪힌 축은 압축, 다른 축은 0.6배 팽창
        for nx, ny, speed in player.consume_impacts():
            if speed < SLIME_IMPACT_MIN:
                continue
            amt = min(speed, 1500.0) * SLIME_IMPACT_GAIN
            self.sq_vel.x += (-abs(nx) + 0.6 * abs(ny)) * amt
            self.sq_vel.y += (-abs(ny) + 0.6 * abs(nx)) * amt

        # 2) 감쇠 진동으로 원래 크기 복원: a = -k * x - c * v
        #    softness 를 바꿔도 감쇠비가 유지되도록 c 에는 sqrt(softness) 적용
        #    (감쇠비 = c / (2 * sqrt(k)))
        ks = SQUASH_K * self.softness
        cs = SQUASH_C * math.sqrt(self.softness)
        self.sq_vel.x += (-ks * self.sq.x - cs * self.sq_vel.x) * dt
        self.sq_vel.y += (-ks * self.sq.y - cs * self.sq_vel.y) * dt
        self.sq.x = max(-0.55, min(0.6, self.sq.x + self.sq_vel.x * dt))
        self.sq.y = max(-0.55, min(0.6, self.sq.y + self.sq_vel.y * dt))

        # 납작한 정도는 지수적으로 목표에 접근
        flat_target = 1.0 if player.sliding else 0.0
        self.flat += (flat_target - self.flat) * min(1.0, SLIME_FLAT_SPEED * dt)

        # 3) 점들의 목표 모양 계산
        c = player.contacts
        w, h = player.w, player.h
        ox, oy = self._origin(player)
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 닿은 면이 고정되도록 변형 기준점 이동
        ax = (w / 2 if c["right"] else 0.0) - (w / 2 if c["left"] else 0.0)
        if c["floor"] and not c["ceil"]:
            ay = 0.0
        elif c["ceil"] and not c["floor"]:
            ay = -h
        else:
            ay = -h / 2
        sx = (1.0 + self.sq.x) * (1.0 + (SLIME_FLAT_SX - 1.0) * self.flat)
        sy = (1.0 + self.sq.y) * (1.0 - (1.0 - SLIME_FLAT_SY) * self.flat)
        speed = body_vel.length()
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        if c["floor"] and speed < 60 and not player.sliding:    # 정지 상태의 숨쉬기 움직임 (sin 파)
            breathe = 0.025 * math.sin(self.time * 2.6)
            sy += breathe
            sx -= breathe * 0.6
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 속도 방향으로 k 배 늘리고 수직 방향은 1/k 배 (넓이 유지)
        k = 1.0 + min(SLIME_STRETCH_MAX, speed * SLIME_STRETCH_PER_SPEED)
        stretch = k > 1.001 and speed > 30
        if stretch:
            dirx, diry = body_vel.x / speed, body_vel.y / speed

        targets = []
        for r in self.rest:
            dx = (r.x - ax) * sx
            dy = (r.y - ay) * sy
            if stretch:
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
                along = dx * dirx + dy * diry      # 내적: 속도 방향 성분
                px, py = dx - along * dirx, dy - along * diry
                dx = dirx * along * k + px / k
                dy = diry * along * k + py / k
            targets.append(Vector2(ox + ax + dx, oy + ay + dy))

        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 로프에 매달린 경우: 앵커 쪽이 뾰족한 물방울 모양
        if player.rope_amt > 0.01:
            cen = player.center
            ux, uy = player.rope_dir.x, player.rope_dir.y
            amt = player.rope_amt
            for t in targets:
                dx, dy = t.x - cen.x, t.y - cen.y
                along = dx * ux + dy * uy
                px, py = dx - along * ux, dy - along * uy
                s = max(-1.0, min(1.0, along / SLIME_TIP_REACH))
                if s > 0:
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
                    smooth = s * s * (3.0 - 2.0 * s)      # smoothstep
                    taper = 1.0 - SLIME_TIP_TAPER * amt * smooth
                    along += SLIME_TIP_LENGTH * amt * s * s
                else:
                    taper = 1.0 - 0.10 * amt * s
                t.x = cen.x + ux * along + px * taper
                t.y = cen.y + uy * along + py * taper

        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 4) 점마다 스프링 힘 계산 (몸에 대한 상대 속도로 감쇠)
        kk = SLIME_K * self.softness
        cc = SLIME_C * math.sqrt(self.softness)
        n = self.n
        for i in range(n):
            p, v, t = self.pos[i], self.vel[i], targets[i]
            a, b = self.pos[i - 1], self.pos[(i + 1) % n]
            v.x += ((t.x - p.x) * kk - (v.x - body_vel.x) * cc
                    + ((a.x + b.x) * 0.5 - p.x) * SLIME_SMOOTH) * dt
            v.y += ((t.y - p.y) * kk - (v.y - body_vel.y) * cc
                    + ((a.y + b.y) * 0.5 - p.y) * SLIME_SMOOTH) * dt

        # 5) 위치 갱신, 최대 이탈 거리 제한, 벽 밖으로 밀어내기
        max_dev2 = SLIME_MAX_DEV * SLIME_MAX_DEV
        for i in range(n):
            p, v, t = self.pos[i], self.vel[i], targets[i]
            p.x += v.x * dt
            p.y += v.y * dt
            dx, dy = p.x - t.x, p.y - t.y
            d2 = dx * dx + dy * dy
            if d2 > max_dev2:
                s = SLIME_MAX_DEV / math.sqrt(d2)
                p.x, p.y = t.x + dx * s, t.y + dy * s
            px, py, nx, ny, moved = level.push_out(p.x, p.y)
            if moved:
                p.x, p.y = px, py
                vn = v.x * nx + v.y * ny
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
                if vn < 0:    # 벽으로 향하는 속도 성분 제거: v = v - (v·n)n
                    v.x -= vn * nx
                    v.y -= vn * ny

    # ------------------------------------------------------------
    def outline(self, offset_x=0.0):
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 화면에 그릴 윤곽선 (곡선으로 다듬은 점). 몸에 붙는 이펙트의 기준선
        pts = [Vector2(p.x + offset_x, p.y) for p in self.pos]
        return [(p.x, p.y) for p in smooth_closed(pts, 3)]

    def draw(self, screen, offset_x, facing, vel, palette=None):
        poly = self.outline(offset_x)
        look = (max(-3.0, min(3.0, vel.x / 140.0 + facing * 1.0)),
                max(-2.0, min(2.0, vel.y / 240.0)))
        blink = (self.time % 3.6) < 0.12
        pixel.draw_slime_body(screen, poly, look, blink, palette)
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲