"""SSD Inspector Pro - Application entry point."""

import sys

from app.utils import setup_logging


def main():
    if "--gui" in sys.argv:
        setup_logging("INFO")
        try:
            from app.gui import run_gui
            sys.exit(run_gui())
        except ImportError as e:
            print(f"GUI mode unavailable: {e}")
            print("Install PySide6: pip install PySide6")
            sys.exit(1)

    from app.cli import run_cli
    sys.exit(run_cli())


if __name__ == "__main__":
    main()
