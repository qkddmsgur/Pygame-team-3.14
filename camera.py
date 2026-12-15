# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
# 가로 스크롤 카메라
# 플레이어가 화면 가운데 영역(데드존)을 벗어나면 따라가고, 맵 양 끝에서는 정지
import pygame
from settings import CAMERA_LEFT_RATIO, CAMERA_RIGHT_RATIO


class Camera:
    def __init__(self, screen_w, level_w):
        self.screen_w = screen_w
        self.level_w = level_w
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        self.x = 0.0          # 화면 왼쪽 끝의 월드 좌표

    @property
    def max_x(self):
        return max(0, self.level_w - self.screen_w)

    def _clamp(self):
        # 맵 바깥이 보이지 않게 0 ~ max_x 로 제한
        self.x = max(0.0, min(self.x, float(self.max_x)))

    def snap(self, target_rect):
        # 플레이어를 화면 중앙으로 즉시 이동 (재시작용)
        self.x = target_rect.centerx - self.screen_w * 0.5
        self._clamp()

    def update(self, target_rect):
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # [동작 순서] 데드존 좌우 경계 계산 -> 벗어난 쪽에 맞춰 이동 -> 범위 제한
        left_line = self.x + self.screen_w * CAMERA_LEFT_RATIO
        right_line = self.x + self.screen_w * CAMERA_RIGHT_RATIO
        if target_rect.centerx < left_line:
            self.x = target_rect.centerx - self.screen_w * CAMERA_LEFT_RATIO
        elif target_rect.centerx > right_line:
            self.x = target_rect.centerx - self.screen_w * CAMERA_RIGHT_RATIO
        self._clamp()

    @property
    def offset_x(self):
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
        # 월드 좌표에 더하면 화면 좌표
        return -int(self.x)

    def screen_to_world(self, pos):
        # ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
        # 마우스 화면 좌표 -> 월드 좌표
        return pygame.Vector2(pos[0] + int(self.x), pos[1])
        # ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
