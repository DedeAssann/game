"""Galaxy Journey 1.0 desktop launcher."""
import os
import sys
import traceback
from pathlib import Path

os.environ.setdefault("KIVY_NO_ARGS", "1")

# This option works even on a headless build runner: no window is opened.
if __name__ == "__main__" and "--verify-bundle" in sys.argv:
    from journey_release import verify_bundle
    try:
        verify_bundle()
        if sys.stdout:
            print("Galaxy Journey bundle verification passed.")
    except Exception:
        if sys.stderr:
            traceback.print_exc()
        raise SystemExit(1)
    raise SystemExit(0)

from kivy.config import Config

Config.set("graphics", "width", "1200")
Config.set("graphics", "height", "720")
Config.set("graphics", "resizable", "1")
Config.set("graphics", "maxfps", "60")
Config.set("kivy", "window_icon", str(Path(__file__).resolve().parent / "assets" / "branding" / "icon.png"))

from journey_ui import GalaxyJourneyApp

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        from journey_release import gui_self_test
        gui_self_test()
        if sys.stdout:
            print("Galaxy Journey graphical self-test passed.")
    else:
        GalaxyJourneyApp().run()
