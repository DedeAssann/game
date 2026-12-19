"""Galaxy Journey 1.0 desktop launcher.

The original Kivy experiments remain alongside this release.
"""
import os

os.environ.setdefault("KIVY_NO_ARGS", "1")
from kivy.config import Config

Config.set("graphics", "width", "1200")
Config.set("graphics", "height", "720")
Config.set("graphics", "resizable", "1")
Config.set("graphics", "maxfps", "60")

from journey_ui import GalaxyJourneyApp

if __name__ == "__main__":
    GalaxyJourneyApp().run()
