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

## Portable desktop build

On Windows (PowerShell, from the project directory):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe build_release.py --gui-test
```

The native build creates `dist/GalaxyJourney-1.0-windows-x64.zip` and its
SHA-256 checksum on 64-bit Windows. Extract the entire archive and launch
`GalaxyJourney.exe`; keep the accompanying `_internal` directory. No separate
Python installation is required on the target machine. The package is unsigned,
so local security policy may restrict execution. This is a portable directory,
not an installer. A supported graphics driver is still required.

On Linux, use the same build script from the activated environment. The Linux
native package has passed the bundled asset, audio, simulation and GUI checks.
The Windows build requires native Windows validation. Use `--verify-bundle`
on the executable for a headless self-check and `--self-test` for an isolated
graphical check. See [release notes](RELEASE_NOTES.md).

## Controls

| Key / action | Effect |
| --- | --- |
| Left / A / Q | Steer left |
| Right / D | Steer right |
| Esc | Pause / resume; back in menus |
| Enter / Space after a crash | Retry |
| Touch or mouse hold on left/right half | Steer |

A three-second countdown precedes each launch and resume; no distance, score, or flight time advances during it. Stay within the glowing corridor. Score rewards distance and completed turns, and forward velocity
increases smoothly with active flight time toward a sector-specific cruise limit. Each of the seven sectors has its own palette, speed,
and turn frequency. The four difficulty levels affect speed and turn frequency,
not corridor width. Every straight row is one cell wide; a turn uses exactly
two adjacent cells. Records are separate for each sector and difficulty.

### Flight dynamics

Forward acceleration is automatic: the starting velocity is unchanged, then
the speed rises smoothly toward a cruise limit. Reference values for Joven:

| Difficulty | Initial (u/s) | Cruise limit (u/s) | Ramp time constant (s) |
| --- | ---: | ---: | ---: |
| Beginner | 4.32 | 10.5 | 32 |
| Intermediate | 5.20 | 13.5 | 28 |
| Advanced | 6.03 | 15.5 | 25 |
| Expert | 6.86 | 17.5 | 22 |

The time constant is the time to cover about 63% of the difference from
starting to cruise speed. Other sectors adjust the start and cruise limit.
Holding a steering key ramps up lateral velocity; releasing it brakes smoothly.
The available lateral speed increases with forward speed to keep turns reachable.
Pause freezes the full movement state and restart clears it.

### Progressive route difficulty

The HUD displays one of five distance-based stages. At each stage the probability
of a turn in an eligible row increases toward the selected difficulty's cap
(60% Beginner, 75% Intermediate, 87% Advanced, 95% Expert). These are probabilities
for eligible rows, not proportions of all rows: each turn is followed by at least
one straight row. At stage one the previous sector-specific chance is retained.

| Stage | Starts at distance (u) | Fraction of turn-probability increase |
| --- | ---: | ---: |
| 1 | 0 | 0% |
| 2 | 120 | 25% |
| 3 | 300 | 50% |
| 4 | 600 | 75% |
| 5 | 1000 | 100% |

Each generated row uses its own world distance, so seeded routes do not change
when the renderer looks farther ahead. Already-generated tiles stay fixed,
all cells are grid-aligned, and straight corridors are one tile wide.
Forward acceleration and lateral controls remain unchanged.

### Score and records

The current scoring rules are:

- 10 points per world unit travelled successfully (rounded down to an integer).
- 20 bonus points per turn row completed, only when the next row is entered safely.
- No points for paused time or the step that causes a collision; restarting clears
  the current run. Only completed runs (crashes) enter the leaderboard.

For example, 150 units and 12 completed turns give 1,740 points. More curved
routes can award more points for equal distance; separate sector and difficulty
leaderboards avoid mixing different profiles. The HUD shows the live best
and the game-over screen breaks down distance, turns, time and points.

The Records screen shows the five highest positive scores for each of the 28
sector/difficulty combinations, ordered by score (earlier entries win ties).
Results are stored atomically in the existing save file, with separate
versioned leaderboards. Previous distance-only records remain archived and
visible separately; they are not converted to the new formula. Reset Records
clears only the current scoring season, not archived records. All records are
local, not online. The score formula and saved records remain unchanged by the
progressive route update, although denser routes change the scoring conditions.

![Sector selection](docs/sectors.jpg)

![Home screen](docs/home.jpg)

![Flight records (example scores from the GUI smoke test)](docs/records.jpg)

![End-of-run score breakdown](docs/over.jpg)

### Pilot profile

The home menu now has a Pilot page, with lifetime flights, cumulative distance,
completed turns, best score, and four achievements (First Flight, Pathfinder,
Deep Space and Voyager). The totals track every positive completed run from
this update, even outside the top five. Earlier scoreboards are preserved but
are not extrapolated into lifetime progress. Reset Records does not clear
pilot progress. No online account is required.

![Pilot profile](docs/profile.jpg)

### Presentation preferences

The menus fade in and the launch title appears progressively. The **Effects**
setting switches between full effects and reduced effects. Reduced mode skips
peripheral speed streaks, exhaust/collision particles, extra route glow and
menu fades while retaining the route geometry, collision burst core, score,
timing, countdown, and flight model. This does not change difficulty or scores.

![Launch countdown](docs/countdown.jpg)

### Flight feedback and sound

- Sector-colored propulsion, exhaust particles, peripheral speed streaks,
  subtle route glow and a short localized collision burst. No full-screen
  strobe or camera shake; the end-of-run card fades in after the burst.
- Temporary turn bonus and stage notifications use active flight time;
  pausing freezes them and restarting clears them.
- **Beyond the Horizon**, an original 80-second stereo soundtrack at 96 BPM:
  32 bars of evolving harmony, melodic exploration theme, arpeggios, bass
  and gentle percussion. Circular instrument/reverb tails and a tested loop
  seam; the track continues through menus, launch, flight, pause and retry.
  Music can be muted independently of engine and event SFX.
- Six original synthesized WAV effects: looping engine, start, turn, stage,
  collision and record. Engine volume follows forward speed. These are generated
  once in the user data cache (`audio-v2/`); the soundtrack is a packaged
  Ogg Vorbis asset, decoded by SDL2.
- Original score and rendering source: `tools/compose_exploration.py`
  (requires NumPy and FFmpeg only to regenerate the music; not at runtime).
  No downloaded samples or historical recordings are used.

Listen to [Beyond the Horizon](assets/music/beyond-the-horizon.ogg).

![Stage transition](docs/stage.jpg)

![Collision burst](docs/collision.jpg)

## Features

- Seven sectors, four difficulty settings, infinite procedural routes.
- Fixed 120 Hz simulation independent of rendering performance.
- All route tiles follow the exact global grid. Adjacent rows share a lane;
  turns include a connecting cell. Collision uses the same occupied cells.
- Pause, retry, keyboard controls, local records and adjustable sound.
- Fullscreen or windowed desktop display; no external API or account.
- Translucent midnight-glass menus, neutral graphite controls, silver labels,
  muted lavender primary actions and selected states; coral for destructive
  actions and gold for records. Sector accents remain prominent in flight.
- Seven approved AI-generated sector backgrounds, with aspect-preserving cover
  cropping and lower-area shading during flight. Sector cards show the entire
  image at its native aspect ratio inside a framed matte. Original melodic
  soundtrack and synthesized event cues. No historical images, fonts or recordings loaded at runtime.
- Local settings in the OS-specific Kivy application data directory
  (`journey-v1.json`). No personal information is collected; distance-only
  records from earlier v1 builds are retained as an archive.

![Flight settings](docs/settings.jpg)

## Tests

```bash
python -m unittest discover -s tests -v
python tests/smoke_gui.py
```

Linux headless OpenGL smoke test (SDL2 offscreen driver, silent audio):

```bash
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy python tests/smoke_gui.py
```

Unit tests include a digital-input test pilot at cruise speed across all sectors,
difficulties and multiple route seeds, continuing through stage 5. This verifies simulated reachability rather
than human reaction time. The smoke test opens Kivy, verifies all seven textures, navigates the screens, changes settings, starts a run,
steers, pauses, resumes, completes a turn and stage, crashes, verifies the burst,
checks the saved record and record filters, retries and resizes, including native aspect ratio of all seven cards. Audio unit tests
validate WAV data, loop seams, volume and mute controls with a fake playback backend.
The headless GUI test uses dummy audio rather than physical speakers.
Set `GALAXY_SCREENSHOTS` to an output directory to capture rendered screens.
The smoke suite also verifies the countdown freeze, pilot stats, deduplicated
completion handling and reduced-effects preference.

### Rendering diagnostic

```bash
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy python tests/bench_render.py
```

In the Linux software-rendered test environment, one 300-frame sample measured
17.9 render callbacks/s, median CPU update time 2.12 ms and p95 2.91 ms.
A later 120-callback comparison on the same kind of software-rendered
environment measured 17.7 callbacks/s with full effects and 29.5/s with
reduced effects (median CPU update 1.99 ms vs 0.91 ms). Reproduce with
`GALAXY_BENCH_FRAMES=120` and set `GALAXY_BENCH_REDUCED=1` for the
reduced-mode sample. This is diagnostic, not a hardware-accelerated FPS
guarantee. Check smoothness on the target Windows device.

### Starcraft concept review

The owner selected **B — Vega**, now the active starcraft in every sector.
Vega uses swept wings, a silver hull and sector-colored twin thrusters. Its
visual pose follows lateral velocity (up to 14 degrees of screen tilt), with
synchronized glowing engine outlets and speed-responsive trails. Reduced
effects retains the twin exhaust cores and hull without extra particles.
The collision center, flight dynamics, route and scoring are unchanged.

![Vega banking in Galaxy](docs/vega-left.jpg)

The original four concepts (Aurora, Vega, Orion, Eclipse) are preserved in
the [comparison sheet](art_review/ship-concepts.jpg). The other three are
not activated in gameplay. Regenerate the sheet with:

```bash
python tests/preview_ships.py
python tests/preview_vega.py  # live flight captures at actual scale
```

## Project history

The original tutorial-era Kivy project is kept in `legacy_main.py`, with its
original KV and helper files. That legacy launcher is **not supported** by v1.0.
The new desktop launcher, simulation, graphics and persistence are separated:

- `main.py`: entry point
- `journey_engine.py`: pure Python simulation, procedural routes and states
- `journey_motion.py`: tunable forward acceleration and lateral flight dynamics
- `journey_progression.py`: distance-based route stage rules
- `journey_profile.py`: lifetime statistics and achievements
- `journey_countdown.py`: launch/resume countdown, independent of flight physics
- `journey_ship.py`: Vega runtime geometry, bank transform, twin thrusters and preserved alternative concepts
- `journey_theme.py`: semantic UI color palette
- `journey_glass.py`: reusable translucent surface and reflection graphics
- `journey_score.py`: versioned score calculation and run results
- `journey_ui.py`: Kivy renderer, input and navigation
- `journey_art.py`: sector image mapping and aspect-preserving texture coordinates
- `assets/backgrounds/`: approved active JPEG backgrounds
- `art_review/`: preserved review candidates and historical reference mapping
- `journey_storage.py`: robust JSON settings and records
- `journey_effects.py`: presentation-only particles and event timing
- `journey_sound.py`: original PCM effect synthesis and cache validation
- `journey_music.py`: packaged soundtrack and checksum validation
- `assets/music/`: original stereo soundtrack and manifest
- `journey_audio.py`: mixer and playback lifecycle
- `journey_release.py`: bundle integrity and isolated runtime diagnostics
- `GalaxyJourney.spec`, `build_release.py`: native portable build recipe

Old assets and learning resources remain in the repository as historical material.
Their provenance and redistribution rights have not been audited. They are not
used by the new runtime or included in the portable distribution. Review
third-party dependency notices before public redistribution. Android packaging,
online features, localization and signed installers are outside this desktop release.
