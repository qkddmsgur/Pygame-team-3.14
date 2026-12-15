# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import pygame
from scenes.base import Scene
import ui
from abilities import ABILITIES, ability_name, owned_abilities
from ui import Button, ScrollView, tr, draw_text, fonts_korean
from scenes.cutscene import start_stage as begin_stage
from settings import (SCREEN_W, SCREEN_H, UI_BG_TOP, UI_BG_BOTTOM, UI_PANEL, UI_PANEL_EDGE,
                      UI_ACCENT, UI_TEXT_DIM, UI_STAGE, UI_STAGE_CLEARED, UI_BTN_EDGE,
                      UI_BTN_SHADOW, UI_REWARD, COLOR_TEXT)

COLS = 5
BTN = 140
PAD_V = 10
WHEEL_STEP = 80
SB_W = 16


class StageSelectScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        app.refresh_stages()
        self.stages = app.stages
        self.bg = ui.make_gradient((SCREEN_W, SCREEN_H), UI_BG_TOP, UI_BG_BOTTOM)

        pw, ph = 960, 520
        self.panel = pygame.Rect((SCREEN_W - pw) // 2, 118, pw, ph)
        view = pygame.Rect(self.panel.x + 28, self.panel.y + 22,
                           pw - 28 - 28 - SB_W - 14, ph - 44)
        track = pygame.Rect(self.panel.right - 28 - SB_W, view.y, SB_W, view.h)
        self.scroll = ScrollView(view, track)

        self.gap = max(12, (view.w - COLS * BTN) // (COLS - 1))
        grid_w = COLS * BTN + (COLS - 1) * self.gap
        self.grid_x = view.x + (view.w - grid_w) // 2
        rows = (len(self.stages) + COLS - 1) // COLS
        content_h = rows * BTN + max(0, rows - 1) * self.gap + 2 * PAD_V
        self.scroll.set_content_height(content_h)

        self.dragging = False
        self.grab_dy = 0
        self.press_index = None
        self.back_btn = Button((28, 28, 150, 52), tr("뒤로", "Back"),
                               lambda: app.goto("main_menu"), size=26)

    def stage_rect(self, i):
        row, col = divmod(i, COLS)
        pitch = BTN + self.gap
        return pygame.Rect(self.grid_x + col * pitch,
                           self.scroll.view.y + PAD_V + row * pitch - int(self.scroll.offset),
                           BTN, BTN)

    def index_at(self, pos):
        if not self.scroll.view.collidepoint(pos):
            return None
        pitch = BTN + self.gap
        lx = pos[0] - self.grid_x
        ly = pos[1] - (self.scroll.view.y + PAD_V) + self.scroll.offset
        if lx < 0 or ly < 0:
            return None
        col, row = int(lx // pitch), int(ly // pitch)
        if col >= COLS or (lx % pitch) >= BTN or (ly % pitch) >= BTN:
            return None
        i = row * COLS + col
        return i if i < len(self.stages) else None

    def _drag_to(self, mouse_y):
        thumb = self.scroll.thumb_rect()
        if thumb is not None:
            self.scroll.set_from_thumb_y(mouse_y - self.grab_dy, thumb.h)

    def start_stage(self, idx):
        begin_stage(self.app, idx)

    def handle_event(self, event):
        if self.back_btn.handle_event(event):
            return

        if event.type == pygame.MOUSEWHEEL:
            self.scroll.scroll_by(-event.y * WHEEL_STEP)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            thumb = self.scroll.thumb_rect()
            if thumb is not None and thumb.collidepoint(event.pos):
                self.dragging = True
                self.grab_dy = event.pos[1] - thumb.y
            elif thumb is not None and self.scroll.track.collidepoint(event.pos):
                self.dragging = True
                self.grab_dy = thumb.h // 2
                self._drag_to(event.pos[1])
            else:
                self.press_index = self.index_at(event.pos)

        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self._drag_to(event.pos[1])

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging:
                self.dragging = False
            else:
                idx = self.index_at(event.pos)
                if idx is not None and idx == self.press_index:
                    self.start_stage(idx)
            self.press_index = None

        elif event.type == pygame.KEYDOWN:
            page = self.scroll.view.h * 0.9
            if event.key == pygame.K_ESCAPE:
                self.app.goto("main_menu")
            elif event.key == pygame.K_DOWN:
                self.scroll.scroll_by(WHEEL_STEP)
            elif event.key == pygame.K_UP:
                self.scroll.scroll_by(-WHEEL_STEP)
            elif event.key == pygame.K_PAGEDOWN:
                self.scroll.scroll_by(page)
            elif event.key == pygame.K_PAGEUP:
                self.scroll.scroll_by(-page)
            elif event.key == pygame.K_HOME:
                self.scroll.scroll_to(0)
            elif event.key == pygame.K_END:
                self.scroll.scroll_to(self.scroll.max_scroll)

    def update(self, dt):
        if self.dragging and not pygame.mouse.get_pressed()[0]:
            self.dragging = False
        self.scroll.update(dt)

    def draw_stage_button(self, screen, rect, number, cleared, hover, reward=None):
        base = UI_STAGE_CLEARED if cleared else UI_STAGE
        if hover:
            base = tuple(min(255, c + 26) for c in base)
        pygame.draw.rect(screen, UI_BTN_SHADOW, rect.move(0, 5), border_radius=18)
        pygame.draw.rect(screen, base, rect, border_radius=18)
        pygame.draw.rect(screen, UI_ACCENT if cleared else UI_BTN_EDGE, rect, 3, border_radius=18)
        draw_text(screen, str(number), 64, COLOR_TEXT, rect.center, shadow=True)
        if cleared:
            x, y = rect.right - 30, rect.top + 26
            pygame.draw.lines(screen, UI_ACCENT, False,
                              [(x - 10, y), (x - 3, y + 8), (x + 11, y - 8)], 5)
        if reward:
            x, y = rect.left + 24, rect.top + 24
            gem = [(x, y - 11), (x + 10, y), (x, y + 11), (x - 10, y)]
            pygame.draw.polygon(screen, UI_REWARD if not cleared else (150, 130, 60), gem)
            pygame.draw.polygon(screen, (60, 46, 10), gem, 2)

    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        self.back_btn.draw(screen)
        draw_text(screen, tr("스테이지 선택", "Select Stage"), 56, UI_ACCENT,
                  (SCREEN_W // 2, 64), shadow=True)

        pygame.draw.rect(screen, UI_PANEL, self.panel, border_radius=22)
        pygame.draw.rect(screen, UI_PANEL_EDGE, self.panel, 3, border_radius=22)

        if not self.stages:
            draw_text(screen, tr("levels 폴더에 level01.json 같은 파일을 넣어 주세요",
                                 "Put files like level01.json in the levels folder"),
                      26, UI_TEXT_DIM, self.panel.center)
        else:
            mouse = pygame.mouse.get_pos()
            hover_idx = None if self.dragging else self.index_at(mouse)
            screen.set_clip(self.scroll.view)
            for i, stage in enumerate(self.stages):
                rect = self.stage_rect(i)
                if rect.bottom < self.scroll.view.top - 8 or rect.top > self.scroll.view.bottom + 8:
                    continue
                self.draw_stage_button(screen, rect, stage.number,
                                       self.app.save.is_cleared(stage.file), i == hover_idx,
                                       stage.reward)
            screen.set_clip(None)

        self.draw_scrollbar(screen)
        hint = (tr("마우스 휠 · 스크롤바 드래그 · 위/아래 키로 스크롤",
                   "Scroll: mouse wheel / drag the bar / Up-Down keys")
                if self.scroll.max_scroll > 0 else tr("스테이지를 눌러 시작하세요",
                                                     "Click a stage to play"))
        draw_text(screen, hint, 20, UI_TEXT_DIM, (SCREEN_W // 2, self.panel.bottom + 24))

        owned = owned_abilities(self.stages, self.app.save)
        names = ", ".join(ability_name(a, fonts_korean()) + (f" ({ABILITIES[a]['key']})" if a in ABILITIES else "")
                          for a in owned) or tr("없음", "none")
        draw_text(screen, tr("획득한 능력: ", "Abilities: ") + names, 22, UI_REWARD,
                  (SCREEN_W // 2, self.panel.bottom + 52))

    def draw_scrollbar(self, screen):
        track = self.scroll.track
        pygame.draw.rect(screen, (14, 18, 34), track, border_radius=8)
        thumb = self.scroll.thumb_rect()
        if thumb is None:
            return
        hover = thumb.collidepoint(pygame.mouse.get_pos())
        color = (170, 200, 255) if (self.dragging or hover) else (110, 140, 200)
        pygame.draw.rect(screen, color, thumb, border_radius=8)
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
