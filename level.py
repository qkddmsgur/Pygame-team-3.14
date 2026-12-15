import json
import math
import pygame
from pygame.math import Vector2
import elements
import gimmick_tiles as gt
from settings import (TILE, PLAYER_W, PLAYER_H, PIXEL_SIZE, COLOR_BG, COLOR_GOAL,
                      COLOR_STICKY, COLOR_STICKY_MORTAR, COLOR_STICKY_TOP, COLOR_SLICK,
                      COLOR_SLICK_EDGE, COLOR_SLICK_STRIPE, COLOR_SLICK_RIVET, HALF_TILE_H,
                      COLOR_SPIKE, COLOR_SPIKE_EDGE, COLOR_SPIKE_BASE,
                      COLOR_HALF_STRIPE_A, COLOR_HALF_STRIPE_B,
                      CLOUD_MELT_TIME, CLOUD_MELT_WARN, SCREEN_W)

KIND_EMPTY, KIND_STICKY, KIND_SLICK, KIND_HALF = 0, 1, 2, 3
KIND_FIRE, KIND_WATER, KIND_ACID, KIND_ICE = 4, 5, 6, 7
KIND_PLANT, KIND_BURNING, KIND_CLOUD, KIND_IRON = 8, 9, 10, 11
KIND_CHARRED, KIND_FROZEN = 12, 13
NONSOLID_KINDS = {KIND_CLOUD}
_CHAR_KIND = {"1": KIND_STICKY, "#": KIND_STICKY, "2": KIND_SLICK, "h": KIND_HALF,
              "F": KIND_FIRE, "W": KIND_WATER, "A": KIND_ACID, "I": KIND_ICE,
              "V": KIND_PLANT, "f": KIND_BURNING, "c": KIND_CLOUD, "w": KIND_CLOUD, "R": KIND_IRON}
GIMMICKS = {
    KIND_PLANT:    {"element": "F", "result": KIND_EMPTY, "rope": False},
    KIND_BURNING:  {"element": "W", "result": KIND_CHARRED},
    KIND_CLOUD:    {"element": "I", "result": KIND_FROZEN, "rope": False},
    KIND_IRON:     {"element": "A", "result": KIND_EMPTY},
}
HAZARD_KINDS = {KIND_BURNING}
ELEMENT_OF_KIND = {KIND_FIRE: "F", KIND_WATER: "W", KIND_ACID: "A", KIND_ICE: "I"}
ATTACHABLE_KINDS = {KIND_STICKY, KIND_FIRE, KIND_WATER, KIND_ACID, KIND_ICE, KIND_FROZEN}
_GIMMICK_DRAW = {KIND_PLANT: gt.draw_plant, KIND_BURNING: gt.draw_burning, KIND_CLOUD: gt.draw_cloud,
                 KIND_IRON: gt.draw_iron, KIND_CHARRED: gt.draw_charred, KIND_FROZEN: gt.draw_frozen}
_SPIKE_CHARS = {"^": "up", "v": "down"}
_MOB_CHARS = {"M": "ground", "B": "air"}


def _as_lines(value):
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    return [str(v) for v in value if str(v).strip()]


class Level:
    # [동작 순서] JSON 읽기 -> 격자 크기 결정 -> 문자별 타일/시작점/골/가시/몹 생성 -> 맵 미리 그리기
    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        self.name = data.get("name", "Untitled")
        self.reward = data.get("reward")
        self.hud = _as_lines(data.get("hud"))
        self.hud_en = _as_lines(data.get("hud_en")) or self.hud
        boss = data.get("boss")
        self.boss_spec = boss if isinstance(boss, dict) else None
        rows = data["rows"]
        self.row_count = len(rows)
        self.col_count = max(len(r) for r in rows)
        rows = [r.ljust(self.col_count, ".") for r in rows]

        self.pixel_width = self.col_count * TILE
        self.pixel_height = self.row_count * TILE

        self.kind = [[KIND_EMPTY] * self.col_count for _ in range(self.row_count)]
        self.grid = [[None] * self.col_count for _ in range(self.row_count)]
        self.player_start = (TILE * 2, TILE * 2)
        self.goal_rect = None
        self._melt = {}
        self._temp = {}
        self.keep_clear = None
        self._melt_tile = None
        self._orig = {}
        self.spikes = []
        self.mob_specs = []

        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                kind = _CHAR_KIND.get(ch, KIND_EMPTY)
                if kind:
                    self.kind[r][c] = kind
                    if kind not in NONSOLID_KINDS:
                        h = HALF_TILE_H if kind == KIND_HALF else TILE
                        self.grid[r][c] = pygame.Rect(c * TILE, r * TILE, TILE, h)
                elif ch == "P":
                    self.player_start = (c * TILE + (TILE - PLAYER_W) // 2,
                                         (r + 1) * TILE - PLAYER_H)
                elif ch == "G":
                    self.goal_rect = pygame.Rect(c * TILE, (r - 1) * TILE, TILE, TILE * 2)
                elif ch in _SPIKE_CHARS:
                    cell = pygame.Rect(c * TILE, r * TILE, TILE, TILE)
                    if _SPIKE_CHARS[ch] == "up":
                        hit = pygame.Rect(cell.x + 4, cell.y + 14, TILE - 8, TILE - 14)
                    else:
                        hit = pygame.Rect(cell.x + 4, cell.y, TILE - 8, TILE - 14)
                    self.spikes.append((hit, _SPIKE_CHARS[ch], cell))
                elif ch in _MOB_CHARS:
                    self._add_mob(_MOB_CHARS[ch], c, r, {})

        for m in data.get("mobs", []):
            try:
                if m["type"] in ("ground", "air"):
                    self._add_mob(m["type"], int(m["col"]), int(m["row"]), m)
            except (KeyError, TypeError, ValueError):
                continue

        self._base_goal = self.goal_rect
        self.surface = self._render_surface()

    def _add_mob(self, kind, col, row, extra):
        x = col * TILE + TILE // 2
        y = (row + 1) * TILE if kind == "ground" else row * TILE + TILE // 2
        self.mob_specs.append({"type": kind, "x": x, "y": y, "speed": extra.get("speed"),
                               "range": extra.get("range"), "dir": extra.get("dir", -1)})

    def solids_near(self, rect, margin=1):
        # rect 주변 타일만 반환. 맵 전체를 검사하지 않기 위함
        c0 = max(0, rect.left // TILE - margin)
        c1 = min(self.col_count - 1, rect.right // TILE + margin)
        r0 = max(0, rect.top // TILE - margin)
        r1 = min(self.row_count - 1, rect.bottom // TILE + margin)
        out = []
        for r in range(r0, r1 + 1):
            row = self.grid[r]
            for c in range(c0, c1 + 1):
                tile = row[c]
                if tile is not None:
                    out.append(tile)
        return out

    def gimmick_at(self, x, y):
        return GIMMICKS.get(self.kind_at(x, y))

    def touching_hazard(self, rect):
        probe = rect.inflate(2, 2)
        for t in self.solids_near(probe):
            if self.kind_at(t.x + 1, t.y + 1) in HAZARD_KINDS and probe.colliderect(t):
                return t
        return None

    def _set_kind(self, c, r, kind):
        if (c, r) not in self._orig:
            self._orig[(c, r)] = self.kind[r][c]
        self.kind[r][c] = kind
        if kind == KIND_EMPTY or kind in NONSOLID_KINDS:
            self.grid[r][c] = None
        else:
            h = HALF_TILE_H if kind == KIND_HALF else TILE
            self.grid[r][c] = pygame.Rect(c * TILE, r * TILE, TILE, h)

    # [동작 순서] 시작 칸 확인 -> 스택 DFS 로 같은 블록 수집 -> 플레이어 칸 제외(얼음) -> 변환 -> 다시 그리기
    def convert_cluster(self, x, y):
        # (x, y) 의 기믹 블록과 연결된 같은 종류 칸을 모두 변환
        # 연결 요소 탐색: 스택 DFS, 상하좌우 4방향. 시간 O(연결된 칸 수)
        # 반환: 바뀐 칸 목록 [(col, row), ...]
        c0, r0 = int(x // TILE), int(y // TILE)
        if not (0 <= c0 < self.col_count and 0 <= r0 < self.row_count):
            return []
        kind = self.kind[r0][c0]
        rule = GIMMICKS.get(kind)
        if rule is None:
            return []
        cells, stack = [], [(c0, r0)]
        seen = {(c0, r0)}
        while stack:
            c, r = stack.pop()
            cells.append((c, r))
            for nc, nr in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
                if (nc, nr) in seen or not (0 <= nc < self.col_count and 0 <= nr < self.row_count):
                    continue
                if self.kind[nr][nc] == kind:
                    seen.add((nc, nr))
                    stack.append((nc, nr))
        if rule["result"] == KIND_FROZEN:
            busy = self.keep_clear() if self.keep_clear else []
            cells = [(c, r) for c, r in cells
                     if not any(b.colliderect(pygame.Rect(c * TILE, r * TILE, TILE, TILE)) for b in busy)]
        for c, r in cells:
            self._set_kind(c, r, rule["result"])
            if rule["result"] == KIND_FROZEN:
                self._melt[(c, r)] = CLOUD_MELT_TIME
        self._redraw_cells(cells)
        return cells

    def is_cloud_at(self, x, y):
        return self.kind_at(x, y) == KIND_CLOUD

    def in_cloud(self, rect):
        # rect 가 구름 블록과 겹치는지 확인
        c0, c1 = max(0, rect.left // TILE), min(self.col_count - 1, (rect.right - 1) // TILE)
        r0, r1 = max(0, rect.top // TILE), min(self.row_count - 1, (rect.bottom - 1) // TILE)
        for r in range(r0, r1 + 1):
            row = self.kind[r]
            for c in range(c0, c1 + 1):
                if row[c] == KIND_CLOUD:
                    return True
        return False

    def ray_blocked(self, x, y, skip_cell=None):
        # 로프/스킬 조준선이 막히는 점인지. 벽 또는 (출발 칸이 아닌) 구름
        if self.is_solid_at(x, y):
            return True
        if self.kind_at(x, y) == KIND_CLOUD:
            return (int(x // TILE), int(y // TILE)) != skip_cell
        return False

    def update(self, dt):
        if not self._melt:
            return []
        done = []
        for key in list(self._melt):
            self._melt[key] -= dt
            if self._melt[key] <= 0:
                done.append(key)
        for key in done:
            del self._melt[key]
            if self.kind[key[1]][key[0]] == KIND_FROZEN:
                self._set_kind(key[0], key[1], KIND_CLOUD)
        if done:
            self._redraw_cells(done)
        return done

    def draw_melt(self, screen, ox, t):
        if not self._melt:
            return
        if self._melt_tile is None:
            self._melt_tile = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
            self._melt_tile.fill((255, 255, 255, 120))
        for (c, r), left in self._melt.items():
            if left > CLOUD_MELT_WARN:
                continue
            x = c * TILE + ox
            if x < -TILE or x > SCREEN_W:
                continue
            y = r * TILE
            speed = 8.0 + 14.0 * (1.0 - left / CLOUD_MELT_WARN)
            if math.sin(t * speed) > 0:
                screen.blit(self._melt_tile, (x, y))
            if not self.solid_cell(c, r + 1):
                for k in range(2):
                    ph = (t * 1.6 + c * 0.37 + k * 0.5) % 1.0
                    pygame.draw.rect(screen, (150, 208, 248), (x + 8 + k * 14, int(y + TILE + ph * 16), 3, 4))

    def reset_gimmicks(self):
        self._melt = {}
        self._temp = {}
        self.goal_rect = self._base_goal
        if not self._orig:
            return
        cells = list(self._orig)
        for (c, r), kind in self._orig.items():
            self._set_kind(c, r, kind)
        self._orig = {}
        self._redraw_cells(cells)

    def _redraw_cells(self, cells):
        todo = set(cells)
        todo.update((c, r + 1) for c, r in cells if r + 1 < self.row_count)
        for c, r in todo:
            pygame.draw.rect(self.surface, COLOR_BG, (c * TILE, r * TILE, TILE, TILE))
        for c, r in todo:
            kind = self.kind[r][c]
            if kind:
                self._draw_tile(self.surface, c * TILE, r * TILE, kind, not self.solid_cell(c, r - 1))
        for hit, direction, cell in self.spikes:
            if any(cell.colliderect((c * TILE, r * TILE, TILE, TILE)) for c, r in todo):
                self._draw_spikes(self.surface, cell, direction)
        if self.goal_rect is not None and any(self.goal_rect.colliderect((c * TILE, r * TILE, TILE, TILE)) for c, r in todo):
            self._draw_goal(self.surface)

    # [동작 순서] 칸마다: 이미 임시 타일이면 시간 갱신, 돌/금속 벽이면 원래 종류를 저장한 뒤 변환
    def temp_convert(self, cells, element, seconds):
        kind = {v: k for k, v in ELEMENT_OF_KIND.items()}[element]
        done = []
        for c, r in cells:
            if not (0 <= c < self.col_count and 0 <= r < self.row_count):
                continue
            if (c, r) in self._temp:
                self._temp[(c, r)][0] = seconds
                if self.kind[r][c] != kind:
                    self._set_kind(c, r, kind)
                    done.append((c, r))
                continue
            if self.kind[r][c] not in (KIND_STICKY, KIND_SLICK):
                continue
            self._temp[(c, r)] = [seconds, self.kind[r][c]]
            self._set_kind(c, r, kind)
            done.append((c, r))
        if done:
            self._redraw_cells(done)
        return done

    def update_temp(self, dt):
        if not self._temp:
            return []
        back = []
        for key in list(self._temp):
            self._temp[key][0] -= dt
            if self._temp[key][0] <= 0:
                back.append(key)
        for c, r in back:
            self._set_kind(c, r, self._temp.pop((c, r))[1])
        if back:
            self._redraw_cells(back)
        return back

    def draw_temp(self, screen, ox, t):
        if not self._temp:
            return
        if self._melt_tile is None:
            self._melt_tile = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
            self._melt_tile.fill((255, 255, 255, 120))
        for (c, r), (left, _) in self._temp.items():
            if left > 0.9:
                continue
            x = c * TILE + ox
            if -TILE < x < SCREEN_W and math.sin(t * (14.0 + 18.0 * (1.0 - left / 0.9))) > 0:
                screen.blit(self._melt_tile, (x, r * TILE))

    def open_door(self, col, row):
        cells = [(col, row - 1), (col, row)]
        for c, r in cells:
            if 0 <= c < self.col_count and 0 <= r < self.row_count:
                self._set_kind(c, r, KIND_EMPTY)
        self.goal_rect = pygame.Rect(col * TILE, (row - 1) * TILE, TILE, TILE * 2)
        self._redraw_cells(cells)
        return cells

    def touching_element(self, rect):
        # 1px 여유로 닿아 있는 속성 타일의 글자. 없으면 None
        probe = rect.inflate(2, 2)
        for t in self.solids_near(probe):
            el = ELEMENT_OF_KIND.get(self.kind_at(t.x + 1, t.y + 1))
            if el and probe.colliderect(t):
                return el
        return None

    def solid_cell(self, c, r):
        # 칸 (c, r) 이 벽인지. 좌/우/위 바깥은 벽, 아래 바깥은 빈 공간
        if c < 0 or c >= self.col_count or r < 0:
            return True
        if r >= self.row_count:
            return False
        return self.grid[r][c] is not None

    def kind_at(self, x, y):
        c, r = int(x // TILE), int(y // TILE)
        if c < 0 or c >= self.col_count or r < 0 or r >= self.row_count:
            return KIND_EMPTY
        return self.kind[r][c]

    def is_attachable_at(self, x, y):
        # 로프를 붙일 수 있는 점인지
        return self.kind_at(x, y) in ATTACHABLE_KINDS

    def is_solid_at(self, x, y):
        # 좌표 한 점이 벽 안인지. 좌/우/위 바깥은 벽, 아래는 빈 공간
        if x < 0 or x >= self.pixel_width or y < 0:
            return True
        if y >= self.pixel_height:
            return False
        tile = self.grid[int(y // TILE)][int(x // TILE)]
        return tile is not None and tile.collidepoint(x, y)

    # [동작 순서] 맵 바깥 처리 -> 빈 칸 확인 -> 열린 면 후보 수집 -> 거리가 최소인 면 선택
    def push_out(self, x, y):
        # 벽 안의 점을 가장 가까운 열린 면으로 밀어냄
        # 반환: (x, y, nx, ny, moved). (nx, ny) 는 벽 바깥쪽 법선
        if x < 0:
            return 0.0, y, 1.0, 0.0, True
        if x >= self.pixel_width:
            return self.pixel_width - 0.01, y, -1.0, 0.0, True
        if y < 0:
            return x, 0.0, 0.0, 1.0, True
        c = int(x // TILE)
        r = int(y // TILE)
        if not self.solid_cell(c, r):
            return x, y, 0.0, 0.0, False
        tile = self.grid[r][c]
        if tile is not None and not tile.collidepoint(x, y):
            return x, y, 0.0, 0.0, False
        # 후보: (표면까지 거리, 새 x, 새 y, 법선 x, 법선 y). 열린 면만 추가
        cands = []
        if not self.solid_cell(c - 1, r):
            cands.append((x - c * TILE, c * TILE - 0.01, y, -1.0, 0.0))
        if not self.solid_cell(c + 1, r):
            cands.append(((c + 1) * TILE - x, (c + 1) * TILE, y, 1.0, 0.0))
        if not self.solid_cell(c, r - 1):
            cands.append((y - r * TILE, x, r * TILE - 0.01, 0.0, -1.0))
        if not self.solid_cell(c, r + 1):
            cands.append(((r + 1) * TILE - y, x, (r + 1) * TILE, 0.0, 1.0))
        if not cands:                    # 사방이 벽이면 그대로 둠
            return x, y, 0.0, 0.0, False
        best = min(cands)
        return best[1], best[2], best[3], best[4], True

    def surface_normal(self, p, reach=6.0):
        # 주변 8방향 중 빈 곳의 방향 벡터를 모두 더한 뒤 정규화 -> 법선 근사값
        #   n = normalize(sum(빈 방향))
        n = Vector2(0.0, 0.0)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                if not self.is_solid_at(p.x + dx * reach, p.y + dy * reach):
                    n += Vector2(dx, dy)
        if n.length_squared() == 0:
            return Vector2(0.0, -1.0)
        return n.normalize()

    def _draw_element_tile(self, surf, x, y, el):
        t, p = TILE, PIXEL_SIZE
        base, accent, dark = elements.ELEMENTS[el]["tile"]
        pygame.draw.rect(surf, base, (x, y, t, t))
        if el == "F":
            for i, yy in enumerate((7, 17, 26)):
                for xx in range(0, t, 12):
                    pygame.draw.rect(surf, accent, (x + (xx + (6 if i % 2 else 0)) % t, y + yy, 8, p))
            for dx, dy in ((5, 12), (21, 22), (14, 4)):
                pygame.draw.rect(surf, dark, (x + dx, y + dy, p * 2, p * 2))
        elif el == "W":
            for i, yy in enumerate((8, 20)):
                for xx in range(0, t, 8):
                    pygame.draw.rect(surf, accent, (x + (xx + (4 if i else 0)) % t, y + yy + (p if (xx // 8) % 2 else 0), 6, p))
        elif el == "A":
            for dx, dy, r in ((9, 10, 4), (22, 19, 3), (12, 25, 2), (24, 7, 2)):
                pygame.draw.circle(surf, accent, (x + dx, y + dy), r, p)
        else:
            pygame.draw.line(surf, accent, (x + 4, y + t - 5), (x + t - 6, y + 5), p)
            pygame.draw.line(surf, accent, (x + 14, y + t - 4), (x + t - 4, y + 14), p)
            pygame.draw.rect(surf, (255, 255, 255), (x + 5, y + 5, p * 2, p * 2))
        pygame.draw.rect(surf, dark, (x, y, t, t), p)

    def _draw_half_tile(self, surf, x, y):
        t, p, h = TILE, PIXEL_SIZE, HALF_TILE_H
        pygame.draw.rect(surf, COLOR_SLICK, (x, y, t, h))
        pygame.draw.rect(surf, COLOR_SLICK_EDGE, (x, y, t, h), p)
        for i in range(0, t, 8):
            color = COLOR_HALF_STRIPE_A if (i // 8) % 2 == 0 else COLOR_HALF_STRIPE_B
            pygame.draw.rect(surf, color, (x + i, y + h - 5, 8, 5))

    def _draw_spikes(self, surf, cell, direction):
        t = TILE
        n = 3
        w = t / n
        if direction == "up":
            base_y, tip_y = cell.y + t, cell.y + t - 20
            pygame.draw.rect(surf, COLOR_SPIKE_BASE, (cell.x, base_y - 4, t, 4))
        else:
            base_y, tip_y = cell.y, cell.y + 20
            pygame.draw.rect(surf, COLOR_SPIKE_BASE, (cell.x, base_y, t, 4))
        for i in range(n):
            bx = cell.x + i * w
            tri = [(bx + 1, base_y), (bx + w / 2, tip_y), (bx + w - 1, base_y)]
            pygame.draw.polygon(surf, COLOR_SPIKE, tri)
            pygame.draw.polygon(surf, COLOR_SPIKE_EDGE, tri, 1)

    def _draw_tile(self, surf, x, y, kind, top_open):
        t, p = TILE, PIXEL_SIZE
        if kind == KIND_STICKY:
            pygame.draw.rect(surf, COLOR_STICKY, (x, y, t, t))
            for by in (0, t // 2):
                pygame.draw.rect(surf, COLOR_STICKY_MORTAR, (x, y + by, t, p))
            for bx in (0, t // 2):
                pygame.draw.rect(surf, COLOR_STICKY_MORTAR, (x + bx, y, p, t // 2))
            for bx in (t // 4, 3 * t // 4):
                pygame.draw.rect(surf, COLOR_STICKY_MORTAR, (x + bx, y + t // 2, p, t // 2))
            if top_open:
                pygame.draw.rect(surf, COLOR_STICKY_TOP, (x, y, t, p * 2))
        elif kind == KIND_SLICK:
            pygame.draw.rect(surf, COLOR_SLICK, (x, y, t, t))
            surf.set_clip(pygame.Rect(x, y, t, t))
            for i in range(-t, t, 10):
                pygame.draw.line(surf, COLOR_SLICK_STRIPE, (x + i, y + t), (x + i + t, y), p)
            surf.set_clip(None)
            pygame.draw.rect(surf, COLOR_SLICK_EDGE, (x, y, t, t), p)
            for rx, ry in ((4, 4), (t - 4 - 2 * p, 4), (4, t - 4 - 2 * p), (t - 4 - 2 * p, t - 4 - 2 * p)):
                pygame.draw.rect(surf, COLOR_SLICK_RIVET, (x + rx, y + ry, 2 * p, 2 * p))
        elif kind == KIND_HALF:
            self._draw_half_tile(surf, x, y)
        elif kind in ELEMENT_OF_KIND:
            self._draw_element_tile(surf, x, y, ELEMENT_OF_KIND[kind])
        elif kind in _GIMMICK_DRAW:
            _GIMMICK_DRAW[kind](surf, x, y)

    def _render_surface(self):
        surf = pygame.Surface((self.pixel_width, self.pixel_height))
        surf.fill(COLOR_BG)
        for r in range(self.row_count):
            for c in range(self.col_count):
                kind = self.kind[r][c]
                if kind:
                    self._draw_tile(surf, c * TILE, r * TILE, kind, not self.solid_cell(c, r - 1))
        for _, direction, cell in self.spikes:
            self._draw_spikes(surf, cell, direction)
        self._draw_goal(surf)
        return surf

    def _draw_goal(self, surf):
        if self.goal_rect is not None:
            pygame.draw.rect(surf, COLOR_GOAL, self.goal_rect, border_radius=6)
            pygame.draw.rect(surf, (255, 240, 170), self.goal_rect.inflate(-12, -12), border_radius=4)
