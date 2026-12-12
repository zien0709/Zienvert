import sys
from cli import parse_and_run
from ui.app import launch_gui


def main():
    """程式入口點，供 pyproject.toml 的 [project.scripts] 使用"""
    if len(sys.argv) > 1:
        parse_and_run(sys.argv[1:])
    else:
        launch_gui()


if __name__ == "__main__":
    main()
