# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import json
import keybinds


class SaveData:
    DEFAULT_OPTIONS = {
        "show_fps": True,
        "aim_preview": True,
        "display_mode": "windowed",
        "mouse_lock": False,
        "master_volume": 0.8,
        "bgm_volume": 0.7,
        "se_volume": 0.8,
        "jelly": 1,
    }

    DISPLAY_MODES = ("fullscreen", "windowed", "borderless")

    def __init__(self, path):
        self.path = path
        self.cleared = set()
        self.last_stage = None
        self.options = dict(self.DEFAULT_OPTIONS)
        self.options["keys"] = keybinds.sanitize(None)
        keybinds.use(self.options["keys"])
        self.load()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        self.cleared = set(data.get("cleared", []))
        last = data.get("last_stage")
        self.last_stage = last if isinstance(last, str) else None
        saved = data.get("options", {})
        for key, default in self.DEFAULT_OPTIONS.items():
            self.options[key] = saved.get(key, default)
        if "display_mode" not in saved and saved.get("fullscreen"):
            self.options["display_mode"] = "fullscreen"
        for key in ("master_volume", "bgm_volume", "se_volume"):
            try:
                self.options[key] = max(0.0, min(1.0, float(self.options[key])))
            except (TypeError, ValueError):
                self.options[key] = self.DEFAULT_OPTIONS[key]
        self.options["keys"].clear()
        self.options["keys"].update(keybinds.sanitize(saved.get("keys")))
        if self.options["display_mode"] not in self.DISPLAY_MODES:
            self.options["display_mode"] = self.DEFAULT_OPTIONS["display_mode"]

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"cleared": sorted(self.cleared), "last_stage": self.last_stage, "options": self.options},
                          f, indent=1, ensure_ascii=False)
        except OSError:
            pass

    def is_cleared(self, stage_file):
        return stage_file in self.cleared

    def mark_cleared(self, stage_file):
        self.cleared.add(stage_file)
        self.save()

    def set_last_stage(self, stage_file):
        if stage_file != self.last_stage:
            self.last_stage = stage_file
            self.save()

    def reset_progress(self):
        self.cleared.clear()
        self.last_stage = None
        self.save()
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
