"""Original, deterministic PCM synthesizer: no downloaded tracks or assets."""
from array import array
import math
from pathlib import Path
import sys
import tempfile
import wave
import os

RATE = 22050
DURATIONS = {"music": 12., "engine": 2., "start": .38, "turn": .15,
             "stage": .65, "over": .72, "record": 1.05}
LOOPS = {"music", "engine"}
TAU = math.tau


def tone(f, t):
    return math.sin(TAU*f*t)


def sample(name, t):
    duration = DURATIONS[name]
    if name == "music":
        # Frequencies and modulation cycles are integral over the 12 s loop.
        pad = .13*tone(55,t)+.09*tone(82.5,t)+.065*tone(110,t)+.045*tone(165,t)
        shimmer = (.5+.5*math.cos(TAU*t/6))*(.045*tone(220,t)+.025*tone(330,t))
        return (.70+.30*math.cos(TAU*t/12))*pad+shimmer
    if name == "engine":
        return (.70+.30*math.cos(TAU*2*t))*(.20*tone(48,t)+.08*tone(96,t)+.04*tone(144,t))
    if not 0 <= t < duration:
        return 0.
    env = min(1.,t/.018)*max(0.,1-t/duration)**1.4
    if name == "over":
        phase = TAU*(160*t-85*t*t)
        return env*(.38*math.sin(phase)+.12*math.sin(phase*1.7)+.09*tone(49,t))
    if name == "start":
        phase = TAU*(230*t+380*t*t)
        return env*(.27*math.sin(phase)+.12*math.sin(phase*1.5))
    if name == "turn":
        return env*(.24*tone(660,t)+.12*tone(990,t))
    # Original ascending cue; each note fades in/out at note boundaries.
    if name == "record":
        if t < .23:
            phase = TAU*(160*t-85*t*t)
            return min(1.,t/.018)*max(0.,1-t/.23)*(.38*math.sin(phase)+.12*math.sin(phase*1.7))
        t -= .23
        duration -= .23
        env = min(1.,t/.018)*max(0.,1-t/duration)**1.4
    notes = (440, 554.37, 659.25, 880) if name=="stage" else (330,440,554.37,659.25,880)
    length = duration/len(notes)
    index = min(len(notes)-1,int(t/length))
    local = t-index*length
    note_env = math.sin(math.pi*local/length)**2
    f = notes[index]
    return env*note_env*(.35*tone(f,local)+.08*tone(2*f,local))


def synthesize(path, name):
    """Write bounded mono PCM data atomically, including versioned cache files."""
    path = Path(path)
    count = round(DURATIONS[name]*RATE)
    samples = array("h",(round(max(-1.,min(1.,sample(name,i/RATE)))*26000)
                         for i in range(count)))
    if sys.byteorder == "big":
        samples.byteswap()
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as handle:
            tmp=handle.name
            with wave.open(handle,"wb") as file:
                file.setnchannels(1)
                file.setsampwidth(2)
                file.setframerate(RATE)
                file.writeframes(samples.tobytes())
        os.replace(tmp,path)
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)


def valid_track(path,name):
    try:
        with wave.open(str(path),"rb") as file:
            return (file.getnchannels()==1 and file.getsampwidth()==2
                    and file.getframerate()==RATE
                    and file.getnframes()==round(DURATIONS[name]*RATE)
                    and len(file.readframes(file.getnframes()))==file.getnframes()*2)
    except (OSError, EOFError, wave.Error):
        return False
