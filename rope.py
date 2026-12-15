# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
# 로프: 당기는 힘(물리)과 보이는 줄(그리기)을 분리해서 처리
#
# [당기는 힘] 훅의 법칙 + 감쇠 (스프링-댐퍼)
#   x = 현재 거리 - 휴지 길이           (늘어난 길이)
#   n = (앵커 - 플레이어) / 거리        (앵커 방향 단위벡터)
#   a = k * x - c * (v · n)             (질량 1 로 가정해서 힘 = 가속도)
#   v = v + n * a * dt
#   x <= 0 이면 힘 없음. 줄은 당기기만 하고 밀지 못함
#
#   k = 38, c = 2.8 일 때
#   임계 감쇠 계수 2 * sqrt(k) = 약 12.3
#   감쇠비 = 2.8 / 12.3 = 약 0.23 -> 부족 감쇠라서 탄력 있게 출렁임
#
# [보이는 줄] 베를레(Verlet) 적분 + 거리 제약
#   x_new = x + (x - x_old) * damp + g * dt^2
#   속도를 따로 저장하지 않고 이전 위치와의 차이를 속도로 사용
import math
import pygame
from pygame.math import Vector2
import pixel
import audio
from curves import smooth_open
from settings import (TILE, ROPE_LAUNCH_TIME, ROPE_MAX_LEN, ROPE_MIN_LEN, ROPE_INIT_SLACK, ROPE_STIFFNESS,
                      ROPE_DAMPING, ROPE_REEL_SPEED, ROPE_NODES, ROPE_VIS_GRAVITY,
                      ROPE_VIS_DAMP, ROPE_FULL_TENSION, ROPE_MAX_ACCEL, ROPE_IMPULSE_KEEP,
                      ROPE_SAG_FADE, ROPE_NODE_MAX_STEP, ROPE_SAG_AMOUNT, ROPE_SAG_MAX,
                      ROPE_FOOT_MAX)
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
import keybinds


def _clamp01(v):
    # 0 ~ 1 범위로 제한
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


class Rope:
    def __init__(self):
        self.active = False
        self.launching = False       # 줄이 앵커로 날아가는 중 (아직 당기지 않음)
        self.launch_t = 0.0
        self.anchor = Vector2()      # 벽에 붙은 지점
        self.rest_length = 0.0       # 휴지 길이 (힘이 0 인 길이)
        self.init_stretch = 0.0      # 발사 순간의 늘어난 길이
        self.tension = 0.0           # 현재 늘어난 길이
        self.nodes = []              # 줄의 점 (현재 위치)
        self.prev = []               # 줄의 점 (이전 위치)
        self.shape = []              # 실제로 그리는 점
        self.normal = Vector2(0.0, -1.0)   # 붙은 벽의 바깥 방향
        self.attach_t = 0.0          # 앵커 자국이 퍼지는 진행도 (0 -> 1)
        self.foot = (ROPE_FOOT_MAX, ROPE_FOOT_MAX)   # 자국이 양옆으로 퍼지는 길이

    # ---------- 발사 / 해제 ----------
    # [동작 순서] 방향 벡터 계산 -> step 간격 전진 -> 벽 발견 -> 이분 탐색으로 표면 보정
    @staticmethod
    def raycast(origin, target, level, max_len=ROPE_MAX_LEN, step=4.0):
        # origin 에서 target 방향으로 처음 닿는 벽 찾기
        # 반환: (닿은 점, 붙일 수 있는지) 또는 None
        #
        # 방향 단위벡터 u 를 구한 뒤 p(d) = origin + u * d 를 step 간격으로 검사
        direction = target - origin
        if direction.length_squared() == 0:
            return None
        direction = direction.normalize()
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        skip = (int(origin.x // TILE), int(origin.y // TILE))   # 출발 칸은 구름이어도 통과
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        d = step
        while d <= max_len:
            p = origin + direction * d
            # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
            if level.ray_blocked(p.x, p.y, skip):
            # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
                # 이분 탐색으로 벽 표면 위치 보정. 5번이면 오차 4 / 2^5 = 0.125px
                lo = d - step
                hi = d
                for i in range(5):
                    # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
                    mid = (lo + hi) / 2
                    q = origin + direction * mid
                    if level.ray_blocked(q.x, q.y, skip):
                        hi = mid
                    else:
                        lo = mid
                hit = origin + direction * hi
                return hit, level.is_attachable_at(hit.x, hit.y)
            d += step
        return None
                    # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲

    # [동작 순서] 레이캐스트 -> 부착 가능 확인 -> 휴지 길이 설정 -> 벽 법선 계산 -> 줄 점 배치
    def shoot(self, origin, target, level):
        result = self.raycast(origin, target, level)
        if result is None:
            return False
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        hit, attachable = result
        if not attachable:
            return False
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲

        self.anchor = hit
        dist = (hit - origin).length()
        # 휴지 길이를 실제 거리보다 짧게 잡아서 붙자마자 당겨지게 함
        self.rest_length = max(ROPE_MIN_LEN, dist * ROPE_INIT_SLACK)
        self.init_stretch = max(0.0, dist - self.rest_length)
        self.active = True
        self.launching = True
        self.launch_t = 0.0
        audio.play_sfx("slime_rope_shoot")
        self.tension = 0.0

        # 모서리에 맞아도 자국이 깔끔하게 보이도록 법선을 상하좌우 중 하나로 고정
        normal = level.surface_normal(hit)
        if abs(normal.x) > abs(normal.y) + 0.01:
            if normal.x > 0:
                self.normal = Vector2(1.0, 0.0)
            else:
                self.normal = Vector2(-1.0, 0.0)
        else:
            if normal.y > 0:
                self.normal = Vector2(0.0, 1.0)
            else:
                self.normal = Vector2(0.0, -1.0)

        self.attach_t = 0.0
        self.foot = self._measure_foot(level)

        # 줄의 점들을 플레이어~앵커 직선 위에 균등 배치
        self.nodes = []
        self.prev = []
        self.shape = []
        for i in range(ROPE_NODES):
            p = origin + (hit - origin) * (i / (ROPE_NODES - 1))
            self.nodes.append(p)
            self.prev.append(Vector2(p.x, p.y))
            self.shape.append(Vector2(p.x, p.y))
        return True

    def _measure_foot(self, level):
        # 앵커 자국이 벽 모서리 밖으로 삐져나가지 않게 양쪽 길이 측정
        n = self.normal
        t = Vector2(-n.y, n.x)       # 법선을 90도 돌리면 접선
        result = []
        for sign in (1.0, -1.0):
            length = 0
            while length < ROPE_FOOT_MAX:
                q = self.anchor + t * (sign * (length + 1))
                inside = level.is_solid_at(q.x - n.x * 2, q.y - n.y * 2)
                air = not level.is_solid_at(q.x + n.x * 2, q.y + n.y * 2)
                if not (inside and air):
                    break
                length += 1
            result.append(float(max(4, length)))
        return (result[0], result[1])

    def release(self):
        self.active = False
        self.launching = False
        self.tension = 0.0

    def soften(self, player, keep=None):
        # 점프/밟기/피격 직후에 호출
        # 새로 생긴 속도에 스프링 힘까지 겹치면 과하게 튀므로 늘어난 길이를 일부 흡수
        #   새 휴지 길이 = 기존 + 늘어난 길이 * (1 - keep)
        if not self.active or self.launching:
            return
        if keep is None:
            keep = ROPE_IMPULSE_KEEP
        stretch = (self.anchor - player.center).length() - self.rest_length
        if stretch > 0:
            self.rest_length = min(ROPE_MAX_LEN, self.rest_length + stretch * (1.0 - keep))

    # ---------- 길이 조절 ----------
    def change_length(self, delta):
        if self.active:
            new_length = self.rest_length + delta
            self.rest_length = max(ROPE_MIN_LEN, min(ROPE_MAX_LEN, new_length))

    def reel(self, dt, keys, on_ground):
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # S: 줄 늘리기, W: 줄 감기. 변화량 = 감는 속도 * dt
        if not self.active or self.launching:
            return
        delta = 0.0
        if keys[keybinds.code("down")]:
            delta += ROPE_REEL_SPEED * dt
        if keys[keybinds.code("rope_in")]:
            delta -= ROPE_REEL_SPEED * dt
        if delta:
            self.change_length(delta)
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲

    # [동작 순서] 상태 확인 -> 앵커 방향/거리 -> 늘어난 길이 -> 감쇠 포함 가속도 -> 속도에 반영
    def apply(self, player, dt):
        # 늘어난 만큼 플레이어를 앵커 쪽으로 가속
        if not self.active:
            player.rope_amt = 0.0
            player.rope_launching = False
            return
        if self.launching:
            player.rope_amt = 0.0
            player.rope_launching = True
            self.tension = 0.0
            return
        player.rope_launching = False

        to_anchor = self.anchor - player.center
        dist = to_anchor.length()
        if dist < 1e-6:          # 0 으로 나누기 방지
            return
        direction = to_anchor / dist
        stretch = dist - self.rest_length
        player.rope_dir = direction
        player.rope_amt = 0.5 + 0.5 * min(1.0, max(0.0, stretch) / ROPE_FULL_TENSION)
        if stretch <= 0:
            self.tension = 0.0   # 장력 0. 중력만 받음
            return

        # 내적 v · n = 앵커 방향 속도 성분. 감쇠는 이 성분에만 작용
        # 수직 성분은 그대로 남으므로 진자처럼 스윙
        along = player.vel.dot(direction)
        # a = k * x - c * (v · n), 0 ~ 최대 가속도 범위로 제한
        accel = min(ROPE_MAX_ACCEL, max(0.0, ROPE_STIFFNESS * stretch - ROPE_DAMPING * along))
        player.vel += direction * accel * dt
        self.tension = stretch

    # ---------- 보이는 줄 갱신 ----------
    # [동작 순서] 발사 연출 또는 (베를레 -> 끝점 고정 -> 거리 제약 -> 벽 밀어내기) 2회 -> 그릴 모양 결정
    def update_visual(self, dt, start, level):
        if not self.active:
            return
        if self.launching:
            self._update_launch(dt, start)
            return

        self.attach_t = min(1.0, self.attach_t + dt / 0.18)
        dist = (self.anchor - start).length()
        n = len(self.nodes)

        slack = self.rest_length - dist              # 남는 줄 길이 (음수면 장력 발생)
        taut = _clamp01(1.0 - slack / ROPE_SAG_FADE)    # 장력 정도 0 ~ 1
        seg = max(self.rest_length, dist) / (n - 1)     # 점 사이 목표 거리
        grav = ROPE_VIS_GRAVITY * (1.0 - taut)          # 장력 증가 시 처짐 감소

        # 2번 나눠서 계산 (안정성)
        sub_dt = dt / 2
        for step in range(2):
            self._verlet(sub_dt, grav)
            self.nodes[0].update(start.x, start.y)
            self.nodes[-1].update(self.anchor.x, self.anchor.y)
            self._constrain(seg)
            self._push_out_walls(level)

        self._update_shape(start, taut)

    def _update_launch(self, dt, start):
        # 발사 연출. ease-out 보간: k = 1 - (1 - t)^2 (처음 빠르고 끝에서 느려짐)
        n = len(self.nodes)
        self.launch_t += dt
        t = min(1.0, self.launch_t / max(1e-6, ROPE_LAUNCH_TIME))
        k = 1.0 - (1.0 - t) ** 2
        tip = start + (self.anchor - start) * k
        for i in range(n):
            p = start + (tip - start) * (i / (n - 1))
            self.nodes[i].update(p.x, p.y)
            self.prev[i].update(p.x, p.y)
            self.shape[i].update(p.x, p.y)

        if t >= 1.0:
            # 도착. 발사 중에 떨어진 만큼 에너지가 늘지 않게 처음의 늘어난 길이를 유지
            self.launching = False
            audio.play_sfx("slime_rope_attach")
            d = (self.anchor - start).length()
            self.rest_length = max(ROPE_MIN_LEN, d - self.init_stretch)

    def _verlet(self, dt, grav):
        # 양 끝점은 고정이라 제외
        for i in range(1, len(self.nodes) - 1):
            cur = self.nodes[i]
            old = self.prev[i]
            vx = (cur.x - old.x) * ROPE_VIS_DAMP
            vy = (cur.y - old.y) * ROPE_VIS_DAMP + grav * dt * dt
            # 한 번에 움직이는 거리 제한. 줄이 채찍처럼 튀는 것 방지
            speed = math.hypot(vx, vy)
            if speed > ROPE_NODE_MAX_STEP:
                vx *= ROPE_NODE_MAX_STEP / speed
                vy *= ROPE_NODE_MAX_STEP / speed
            old.update(cur.x, cur.y)
            cur.x += vx
            cur.y += vy

    def _constrain(self, seg):
        # 거리 제약: 이웃한 두 점이 seg 보다 멀면 당김 (가까운 것은 허용)
        #   diff = (d - seg) / d
        #   두 점을 절반씩 이동. 끝점은 고정이라 반대쪽만 전부 이동
        #   8번 반복할수록 조건에 가까워짐
        n = len(self.nodes)
        for count in range(8):
            for i in range(n - 1):
                a = self.nodes[i]
                b = self.nodes[i + 1]
                dx = b.x - a.x
                dy = b.y - a.y
                d = math.hypot(dx, dy)
                if d <= seg or d < 1e-6:
                    continue
                diff = (d - seg) / d
                if i == 0:
                    b.x -= dx * diff
                    b.y -= dy * diff
                elif i + 1 == n - 1:
                    a.x += dx * diff
                    a.y += dy * diff
                else:
                    a.x += dx * diff * 0.5
                    a.y += dy * diff * 0.5
                    b.x -= dx * diff * 0.5
                    b.y -= dy * diff * 0.5

    def _push_out_walls(self, level):
        # 벽에 들어간 점은 표면으로 밀어냄
        for i in range(1, len(self.nodes) - 1):
            p = self.nodes[i]
            px, py, nx, ny, moved = level.push_out(p.x, p.y)
            if moved:
                p.update(px, py)

    def _update_shape(self, start, taut):
        # 시뮬레이션 점과 직선을 섞어서 그릴 모양 결정
        n = len(self.nodes)
        # smoothstep: w = 3t^2 - 2t^3 (양 끝에서 기울기 0 -> 전환이 부드러움)
        w = taut * taut * (3.0 - 2.0 * taut)

        straight = []
        max_dev = 0.0       # 직선에서 가장 많이 벗어난 거리
        for i in range(n):
            f = i / (n - 1)
            sx = start.x + (self.anchor.x - start.x) * f
            sy = start.y + (self.anchor.y - start.y) * f
            straight.append((sx, sy))
            c = self.nodes[i]
            max_dev = max(max_dev, math.hypot(c.x - sx, c.y - sy))

        amt = ROPE_SAG_AMOUNT
        if max_dev * amt > ROPE_SAG_MAX:     # 처지는 깊이 상한
            amt = ROPE_SAG_MAX / max_dev
        amt *= (1.0 - w)

        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        for i in range(n):
            sx, sy = straight[i]
            c = self.nodes[i]
            self.shape[i].update(sx + (c.x - sx) * amt, sy + (c.y - sy) * amt)
        self.shape[0].update(start.x, start.y)
        self.shape[-1].update(self.anchor.x, self.anchor.y)

    def draw(self, screen, offset_x, start, palette=None):
        if not self.active or len(self.shape) < 2:
            return
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        pts = []
        for p in self.shape:
            pts.append(Vector2(p.x + offset_x, p.y))
        pts[0] = Vector2(start.x + offset_x, start.y)   # 시작점은 항상 플레이어 위치

        curve = []
        for p in smooth_open(pts, 4):
            curve.append((p.x, p.y))
        t = min(1.0, self.tension / ROPE_FULL_TENSION)
        pixel.draw_goo_rope(screen, curve, t, self.normal, self.attach_t, palette,
                            launching=self.launching, foot=self.foot)
