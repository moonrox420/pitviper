"""
pitviper.main
~~~~~~~~~~~~~~
Entry point for PitViper IDE.
Run with: python -m pitviper
"""

import logging
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stderr),
    ],
)

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from pitviper.app.application import PitViperApplication


def main() -> int:
    """Entry point."""
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = PitViperApplication(sys.argv)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
