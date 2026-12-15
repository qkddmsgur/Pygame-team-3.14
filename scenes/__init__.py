# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
from scenes.main_menu import MainMenuScene
from scenes.options_menu import OptionsScene
from scenes.game import GameScene
from scenes.loading import LoadingScene
from scenes.cutscene import CutsceneScene

SCENES = {
    "main_menu": MainMenuScene,
    "options": OptionsScene,
    "game": GameScene,
    "loading": LoadingScene,
    "cutscene": CutsceneScene,
}
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
