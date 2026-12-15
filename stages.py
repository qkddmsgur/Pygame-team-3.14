import json
import os
import re


class StageInfo:
    def __init__(self, index, file, path, name, reward=None):
        self.reward = reward
        self.index = index
        self.file = file
        self.path = path
        self.name = name

    @property
    def number(self):
        return self.index + 1


def discover_stages(levels_dir):
    found = []
    try:
        names = os.listdir(levels_dir)
    except OSError:
        return []
    for fn in names:
        m = re.fullmatch(r"level(\d+)\.json", fn, re.IGNORECASE)
        if m:
            found.append((int(m.group(1)), fn))
    found.sort()

    stages = []
    for _, fn in found:
        path = os.path.join(levels_dir, fn)
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if "rows" not in data:
                continue
            name = data.get("name", fn)
            reward = data.get("reward")
        except (OSError, ValueError):
            continue
        stages.append(StageInfo(len(stages), fn, path, name, reward))
    return stages
