# Galaxy Journey 1.0 — Desktop edition

Extract the complete archive to a writable folder and launch GalaxyJourney.exe
(Windows) or GalaxyJourney (Linux). Keep the accompanying _internal folder.
No separate Python installation is needed for this native build. A compatible
graphics driver and OpenGL support are required. The Windows build is unsigned;
Windows may show a security prompt. Only run builds from sources you trust.

Controls: Left / A / Q and Right / D steer; Esc pauses or resumes.
Click or hold either half of the playfield for mouse/touch steering.
Enter or Space retries after a crash. A three-second countdown precedes launch
and resume. The Pilot page tracks lifetime progress from this update; the
Effects setting can reduce visual rendering effects without changing gameplay.
The owner-approved Vega spacecraft features twin thrusters and speed-responsive
exhaust, with visual banking that follows lateral motion.

Scores and settings live in the per-user Kivy application data directory.
The application creates its own audio cache there; it does not need network
access at runtime. Previous Galaxy Journey v1 saves are retained.

The package includes the seven approved newly generated sector JPEGs and
the original 80-second stereo score "Beyond the Horizon", and locally
synthesized flight sound effects. Music continues across menus and flights;
use Music in Settings to mute it. Historical artwork and recordings are excluded.
Third-party software retains its respective license terms; notices present
in the installed distribution metadata are bundled in _internal/THIRD_PARTY_LICENSES.
Review third-party native dependency notices before any public redistribution.

Optional diagnostics: run the executable with --verify-bundle to check packaged
artwork checksums, synthesis and simulation without opening a window. Run with
--self-test to open a temporary isolated graphical test session.
