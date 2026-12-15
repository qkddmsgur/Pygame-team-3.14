# ▼▼▼▼▼▼▼▼▼▼ AI 수정 구간 시작 ▼▼▼▼▼▼▼▼▼▼
import glob
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
LEVEL_DIR = os.path.join(HERE, "..", "levels")

KNOWN = set(".12#hPG^vFWAIVfwcRMB")
NEEDS = {"V": "F", "f": "W", "c": "I", "w": "I", "R": "A"}
NAMES = {"V": "식물(V)", "f": "불타는 블록(f)", "c": "구름 블록(c)", "w": "구름 블록(w, 예전 글자)", "R": "철 블록(R)",
         "F": "불(F)", "W": "물(W)", "I": "얼음(I)", "A": "산성(A)"}


def main():
    files = sorted(glob.glob(os.path.join(LEVEL_DIR, "level*.json")))
    problems, warnings = 0, 0
    nums = []
    for path in files:
        fn = os.path.basename(path)
        m = re.fullmatch(r"level(\d+)\.json", fn)
        if not m:
            continue
        nums.append(int(m.group(1)))
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        rows = d["rows"]
        cnt = Counter("".join(rows))
        errs = []
        if len({len(r) for r in rows}) != 1:
            errs.append("줄 길이가 서로 다름")
        if len(rows) != 22:
            errs.append(f"줄 수가 22가 아님({len(rows)})")
        if cnt["P"] != 1:
            errs.append(f"P(시작)가 {cnt['P']}개")
        if d.get("boss"):
            if cnt["G"] > 1:
                errs.append(f"G(골)가 {cnt['G']}개")
            elif cnt["G"] == 0:
                print(f"[참고] {fn}: 보스 스테이지 - 골(G) 없음 (보스를 쓰러뜨리면 \"boss\" 의 door 위치에 문이 생김)")
                warnings += 1
        elif cnt["G"] != 1:
            errs.append(f"G(골)가 {cnt['G']}개")
        unknown = sorted(set(cnt) - KNOWN)
        if unknown:
            errs.append(f"모르는 글자 {unknown}")
        for blk, el in NEEDS.items():
            if cnt[blk] and not cnt[el]:
                errs.append(f"{NAMES[blk]} 가 있는데 바꿀 {NAMES[el]} 타일이 없음")
        if errs:
            problems += 1
            print(f"[오류] {fn}: " + " / ".join(errs))
        if cnt["v"] or cnt["^"]:
            warnings += 1
            print(f"[참고] {fn}: 가시 ^={cnt['^']} v(소문자)={cnt['v']}  (대문자 V 식물과 다른 타일)")
    if nums and nums != list(range(1, len(nums) + 1)):
        print(f"[경고] 스테이지 번호가 끊겨 있음: {nums[0]}~{nums[-1]} 중 {sorted(set(range(1, nums[-1] + 1)) - set(nums))} 없음")
        warnings += 1
    print(f"레벨 {len(nums)}개 검사: 오류 {problems}개, 참고/경고 {warnings}개")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
# ▲▲▲▲▲▲▲▲▲▲ AI 수정 구간 끝 ▲▲▲▲▲▲▲▲▲▲
