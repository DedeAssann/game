# Galaxy Journey — v1.0

A standalone desktop space arcade game built with Python and Kivy. Guide your ship
through an endless procedurally generated tile corridor, discover seven sectors,
and beat your own records.

![Flight view](docs/flight.jpg)

## Run

From the repository root:

```bash
cd kivy_project/Galaxy_project
python -m venv .venv
```

Activate the environment:

- Windows PowerShell: ` .\.venv\Scripts\Activate.ps1`
- Linux/macOS: `source .venv/bin/activate`

Then:

```bash
python -m pip install -r requirements.txt
python main.py
```

Use Python 3.10–3.13 (validated with Python 3.12 and Kivy 2.3.1). On a
locked-down Windows machine, installation can also be run with
`.venv\Scripts\python.exe -m pip install -r requirements.txt` and the game with
`.venv\Scripts\python.exe main.py`, without activating the environment.
A working graphical environment and OpenGL support are required.

## Controls

| Key / action | Effect |
| --- | --- |
| Left / A / Q | Steer left |
| Right / D | Steer right |
| Esc | Pause / resume; back in menus |
| Enter / Space after a crash | Retry |
| Touch or mouse hold on left/right half | Steer |

Stay within the glowing corridor. Score tracks distance, and forward velocity
increases as you progress. Each of the seven sectors has its own palette, speed,
and turn frequency. The four difficulty levels affect speed and turn frequency,
not corridor width. Every straight row is one cell wide; a turn uses exactly
two adjacent cells. Records are separate for each sector and difficulty.

![Sector selection](docs/sectors.jpg)

![Home screen](docs/home.jpg)

## Features

- Seven sectors, four difficulty settings, infinite procedural routes.
- Fixed 120 Hz simulation independent of rendering performance.
- All route tiles follow the exact global grid. Adjacent rows share a lane;
  turns include a connecting cell. Collision uses the same occupied cells.
- Pause, retry, keyboard controls, local records and adjustable sound.
- Fullscreen or windowed desktop display; no external API or account.
- Seven approved AI-generated sector backgrounds, with aspect-preserving cover
  cropping and lower-area shading during flight. Original synthesized ambient
  audio and cues. No historical images, fonts or recordings loaded at runtime.
- Local settings in the OS-specific Kivy application data directory
  (`journey-v1.json`). Factory personal information is not read or collected;
  old scores are not automatically migrated.

## Tests

```bash
python -m unittest discover -s tests -v
python tests/smoke_gui.py
```

Linux headless OpenGL smoke test (SDL2 offscreen driver, silent audio):

```bash
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy python tests/smoke_gui.py
```

The smoke test opens Kivy, verifies all seven textures, navigates the screens, changes settings, starts a run,
steers, pauses, resumes, crashes, checks the saved record, retries and resizes.
Set `GALAXY_SCREENSHOTS` to an output directory to capture rendered screens.

## Project history

The original tutorial-era Kivy project is kept in `legacy_main.py`, with its
original KV and helper files. That legacy launcher is **not supported** by v1.0.
The new desktop launcher, simulation, graphics and persistence are separated:

- `main.py`: entry point
- `journey_engine.py`: pure Python physics, procedural routes and states
- `journey_ui.py`: Kivy renderer, input and navigation
- `journey_art.py`: sector image mapping and aspect-preserving texture coordinates
- `assets/backgrounds/`: approved active JPEG backgrounds
- `art_review/`: preserved review candidates and historical reference mapping
- `journey_storage.py`: robust JSON settings and records
- `journey_audio.py`: original synthesized sound

Old assets and learning resources remain in the repository as historical material.
Their provenance and redistribution rights have not been audited. They are not
used by the new runtime; review them before publishing a distributable package.
Android packaging, online features, localization and binary installers are
outside this desktop release.
