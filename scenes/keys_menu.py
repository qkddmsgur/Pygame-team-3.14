# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import pygame
from scenes.base import Scene
import ui
import keybinds
from ui import tr, draw_text
from settings import (SCREEN_W, SCREEN_H, UI_BG_TOP, UI_BG_BOTTOM, UI_ACCENT, UI_TEXT_DIM, COLOR_TEXT, UI_PANEL,
                      UI_PANEL_EDGE, UI_BTN, UI_BTN_HOVER, UI_BTN_EDGE, UI_BTN_SHADOW)
from widgets import ColorButton

BACK_COLORS = ((84, 90, 108), (110, 116, 138), (186, 192, 212))
WARN = (255, 170, 120)

ROW_H, ROW_PITCH = 46, 52
W = 780
KEY_W, RESET_W = 170, 110


class KeysScene(Scene):
    def __init__(self, app, parent):
        super().__init__(app)
        self.parent = parent
        self.bg = parent.bg
        self.capturing = None
        self.message = ""
        self.message_t = 0.0
        self.x0 = (SCREEN_W - W) // 2
        self.y0 = 150
        self.rows = [(a, tr(ko, en)) for a, ko, en in keybinds.ACTIONS]
        n = len(self.rows) + 1
        by = self.y0 + n * ROW_PITCH + 14
        self.back_button = ColorButton((self.x0, by, W, 48), tr("뒤로", "Back"), self.back, BACK_COLORS,
                                       (246, 248, 252), size=28)

    def row_rect(self, i):
        return pygame.Rect(self.x0, self.y0 + i * ROW_PITCH, W, ROW_H)

    def key_rect(self, i):
        r = self.row_rect(i)
        return pygame.Rect(r.x + 430, r.y + 5, KEY_W, ROW_H - 10)

    def reset_rect(self, i):
        r = self.row_rect(i)
        return pygame.Rect(r.right - 16 - RESET_W, r.y + 5, RESET_W, ROW_H - 10)

    def say(self, text):
        self.message, self.message_t = text, 2.5

    def back(self):
        self.app.save.save()
        self.app.resume(self.parent, fade=False)

    def assign(self, action, key_code):
        try:
            other = keybinds.set_key(action, key_code)
        except ValueError as e:
            self.say(tr(f"{e} 키는 고정 키라 쓸 수 없어요", f"{e} is a fixed key and can't be used"))
            return False
        if other is not None:
            names = dict((a, tr(ko, en)) for a, ko, en in keybinds.ACTIONS)
            self.say(tr(f"'{names[other]}'와(과) 키를 맞바꿨어요", f"Swapped keys with '{names[other]}'"))
        self.app.save.save()
        return True

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if self.capturing is not None:
                if event.key == pygame.K_ESCAPE and self.capturing != "pause":
                    self.capturing = None
                elif self.assign(self.capturing, event.key):
                    self.capturing = None
                return
            if event.key == pygame.K_ESCAPE:
                self.back()
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self.capturing = None
            return
        if self.back_button.handle_event(event):
            self.capturing = None
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            hit_key = None
            for i, (action, _) in enumerate(self.rows):
                if self.reset_rect(i).collidepoint(event.pos):
                    if not keybinds.is_default(action):
                        keybinds.reset(action)
                        self.app.save.save()
                    self.capturing = None
                    return
                if self.key_rect(i).collidepoint(event.pos):
                    hit_key = action
            if hit_key is not None:
                self.capturing = None if self.capturing == hit_key else hit_key
            else:
                self.capturing = None

    def update(self, dt):
        self.message_t = max(0.0, self.message_t - dt)

    def _draw_button(self, screen, rect, text, active=False, disabled=False, size=22):
        hover = rect.collidepoint(pygame.mouse.get_pos()) and not disabled
        pygame.draw.rect(screen, UI_BTN_SHADOW, rect.move(0, 3), border_radius=10)
        base = (36, 42, 66) if disabled else ((92, 120, 190) if active else (UI_BTN_HOVER if hover else UI_BTN))
        pygame.draw.rect(screen, base, rect, border_radius=10)
        pygame.draw.rect(screen, UI_ACCENT if active else UI_BTN_EDGE, rect, 2, border_radius=10)
        col = UI_TEXT_DIM if disabled else COLOR_TEXT
        draw_text(screen, text, size, col, rect.center)

    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        draw_text(screen, tr("조작 키 설정", "Controls"), 54, UI_ACCENT, (SCREEN_W // 2, 72), shadow=True)
        hy = self.y0 - 22
        draw_text(screen, tr("기능", "Action"), 20, UI_TEXT_DIM, (self.x0 + 18, hy), anchor="midleft")
        draw_text(screen, tr("키", "Key"), 20, UI_TEXT_DIM, (self.key_rect(0).centerx, hy))
        draw_text(screen, tr("초기화", "Reset"), 20, UI_TEXT_DIM, (self.reset_rect(0).centerx, hy))

        for i, (action, name) in enumerate(self.rows):
            r = self.row_rect(i)
            pygame.draw.rect(screen, UI_PANEL, r, border_radius=12)
            pygame.draw.rect(screen, UI_ACCENT if self.capturing == action else UI_PANEL_EDGE, r, 2, border_radius=12)
            draw_text(screen, name, 22, COLOR_TEXT, (r.x + 18, r.centery), anchor="midleft")
            waiting = self.capturing == action
            self._draw_button(screen, self.key_rect(i),
                              tr("키를 누르세요...", "Press a key...") if waiting else keybinds.label(keybinds.code(action)),
                              active=waiting, size=20 if waiting else 24)
            self._draw_button(screen, self.reset_rect(i), tr("초기화", "Reset"),
                              disabled=keybinds.is_default(action), size=20)
        j = len(self.rows)
        r = self.row_rect(j)
        pygame.draw.rect(screen, UI_PANEL, r, border_radius=12)
        pygame.draw.rect(screen, UI_PANEL_EDGE, r, 2, border_radius=12)
        draw_text(screen, tr("로프 사용", "Use rope"), 22, COLOR_TEXT, (r.x + 18, r.centery), anchor="midleft")
        self._draw_button(screen, self.key_rect(j), "LMB", disabled=True, size=24)
        self._draw_button(screen, self.reset_rect(j), "-", disabled=True, size=20)

        self.back_button.draw(screen)
        if self.message_t > 0:
            draw_text(screen, self.message, 22, WARN, (SCREEN_W // 2, self.back_button.rect.bottom + 28))
        elif self.capturing is not None:
            hint = tr("바꿀 키를 누르세요 · 취소: 다른 곳 클릭", "Press the new key · Cancel: click elsewhere")
            draw_text(screen, hint, 20, UI_ACCENT, (SCREEN_W // 2, self.back_button.rect.bottom + 28))
        else:
            draw_text(screen, tr("키 버튼을 누른 뒤 원하는 키를 누르세요 (R은 다시 시작 키로 고정)",
                                 "Click a key, then press the new key (R is fixed for restart)"),
                      20, UI_TEXT_DIM, (SCREEN_W // 2, self.back_button.rect.bottom + 28))
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
