# 실행 파일: python main.py
# [동작 순서] Windows 화면 배율 대응 -> App 생성 -> 메인 루프
import sys

if sys.platform == "win32":
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

from app import App

if __name__ == "__main__":
    App().run()