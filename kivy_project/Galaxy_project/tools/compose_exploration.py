"""Original Galaxy Journey score: 'Beyond the Horizon'.

A 32-bar, 96 BPM stereo space-adventure composition with pad harmony, a
recurring lead motif, arpeggios, electronic bass and restrained pulse percussion.
No samples or third-party compositions are used. Build-time only: numpy + FFmpeg.
The cyclic mix wraps instrument/reverb tails at the loop boundary.
"""
from pathlib import Path
import subprocess
import hashlib
import json
import tempfile
import wave
import numpy as np

RATE=44100
BPM=96
BEAT=60/BPM
BARS=32
N=round(RATE*BEAT*4*BARS)
TAU=2*np.pi
rng=np.random.default_rng(20261219)
mix=np.zeros((N,2),dtype=np.float32)


def freq(note):
    return 440*2**((note-69)/12)


def envelope(t, duration, attack, release):
    length=max(1,len(t))
    return np.minimum(1,t/max(.001,attack))*np.minimum(1,(duration-t)/max(.001,release)).clip(0,1)


def add(signal, beat, pan=0, amplitude=1):
    """Circular stereo mix; voices and ambience can cross the loop point."""
    start=round(beat*BEAT*RATE)%N
    weights=np.sqrt([(1-pan)/2,(1+pan)/2])*amplitude
    stereo=(signal[:,None]*weights).astype(np.float32)
    count=min(len(stereo),N-start)
    mix[start:start+count]+=stereo[:count]
    if count<len(stereo):
        mix[:len(stereo)-count]+=stereo[count:]


def voice(note, beat, beats, style, amp, pan=0):
    d=beats*BEAT
    t=np.arange(round(d*RATE),dtype=np.float64)/RATE
    f=freq(note)
    p=TAU*f*t
    if style=="pad":
        # Slow detuned harmonic ensemble, rounded brass/string timbre.
        sig=.45*np.sin(p)+.20*np.sin(p*1.003)+.14*np.sin(2*p)+.075*np.sin(3*p)
        sig*=envelope(t,d,.58,.72)*(.86+.14*np.sin(TAU*.38*t))
    elif style=="pluck":
        sig=(.75*np.sin(p)+.26*np.sin(2*p)+.10*np.sin(3*p))*np.exp(-5.0*t)
        sig*=envelope(t,d,.012,.16)
    elif style=="lead":
        # Flute-like main theme, with soft attack and restrained vibrato.
        p+=.045*np.sin(TAU*5.1*t)*np.minimum(1,t/.35)
        sig=(.83*np.sin(p)+.18*np.sin(2*p)+.065*np.sin(3*p))*envelope(t,d,.09,.21)
    elif style=="bass":
        sig=(.82*np.sin(p)+.19*np.sin(2*p)+.07*np.sin(3*p))*envelope(t,d,.035,.18)
    else:
        sig=(.78*np.sin(p)+.20*np.sin(p*2.01)*np.exp(-3*t)+.06*np.sin(p*3.98))*np.exp(-2.2*t)
        sig*=envelope(t,d,.009,.15)
    add(sig,beat,pan,amp)


def drum(beat,kind,amp,pan=0):
    d=.27 if kind=="kick" else .13
    t=np.arange(round(d*RATE))/RATE
    if kind=="kick":
        # Soft cinematic low pulse, pitched downward.
        phase=TAU*(44*t+(95-44)*.026*(1-np.exp(-t/.026)))
        sig=np.sin(phase)*np.exp(-14*t)
    else:
        noise=rng.normal(0,1,len(t))
        sig=np.diff(noise,prepend=0)*np.exp(-35*t)*.35
    sig*=envelope(t,d,.006,.02)
    add(sig,beat,pan,amp)


# Each chord has bass note and a voicing that leaves space for the theme.
chords={
    "Dm9":(38,(50,57,60,64,65)),
    "Bbmaj7":(34,(46,53,57,62,65)),
    "Fadd9":(41,(53,57,60,65,67)),
    "Csus":(36,(48,55,60,62,65)),
    "Gm7":(43,(50,55,58,62,65)),
    "C":(36,(48,55,60,64,67)),
    "Am":(33,(45,52,57,60,64)),
}
progression=(
    "Dm9","Bbmaj7","Fadd9","Csus", "Dm9","Bbmaj7","Fadd9","C",
    "Gm7","Bbmaj7","Dm9","Csus", "Gm7","Bbmaj7","Fadd9","C",
    "Dm9","Bbmaj7","Fadd9","C", "Dm9","Bbmaj7","Fadd9","Csus",
    "Gm7","Bbmaj7","Dm9","Am", "Gm7","Bbmaj7","Csus","C",
)
# Expressive 1- and 2-bar call/response motifs, written for this game.
# Each entry: (beat offset within bar, MIDI note, note duration in beats).
melody={
    2:((0,69,1.4),(1.5,72,.5),(2,74,1.6)),
    3:((0,72,1.4),(1.5,67,1),(3,69,.65)),
    4:((0,74,1.6),(2,76,.8),(3,77,.8)),
    5:((0,77,1.25),(1.5,74,1.25),(3,72,.75)),
    6:((0,69,1.5),(2,72,.75),(3,77,.75)),
    7:((0,76,1.8),(2,72,1.4)),
    8:((0,70,1.3),(1.5,69,.55),(2,67,1.8)),
    9:((0,65,1.3),(1.5,70,.6),(2.5,74,1.3)),
    10:((0,69,1.6),(2,74,1.5)),
    11:((0,72,1.7),(2,67,1.3)),
    12:((0,67,1.),(1,70,1.),(2,74,1.6)),
    13:((0,77,1.25),(1.5,74,1.25),(3,72,.75)),
    14:((0,69,1.4),(1.5,72,.5),(2,77,1.6)),
    15:((0,79,1.3),(1.5,76,1),(3,72,.8)),
    16:((0,81,1.6),(2,79,.75),(3,77,.75)),
    17:((0,77,1.2),(1.5,74,.5),(2,70,1.8)),
    18:((0,72,1.4),(1.5,77,.5),(2,81,1.7)),
    19:((0,79,1.5),(2,76,1.1),(3.25,74,.5)),
    20:((0,74,1.4),(1.5,76,.5),(2,77,1.65)),
    21:((0,77,1.25),(1.5,74,1.25),(3,72,.75)),
    22:((0,69,1.5),(2,72,.75),(3,77,.75)),
    23:((0,79,1.8),(2,74,1.4)),
    24:((0,70,1.3),(1.5,69,.55),(2,67,1.8)),
    25:((0,65,1.3),(1.5,70,.6),(2.5,74,1.3)),
    26:((0,74,1.6),(2,76,.7),(3,77,.75)),
    27:((0,76,1.6),(2,72,1.4)),
    28:((0,70,1.3),(1.5,69,.5),(2,67,1.6)),
    29:((0,65,1.5),(2,70,1.4)),
    30:((0,67,1.4),(1.5,72,.5),(2,74,1.6)),
    31:((0,72,1.2),(1.5,69,1.0),(3,64,.75)),
}

for bar,chord in enumerate(progression):
    base=bar*4
    root,notes=chords[chord]
    energy=(.70 if bar<4 or bar>=28 else .88 if bar<16 else 1.)
    # Overlapping pad releases and stereo panning.
    for j,note in enumerate(notes):
        voice(note,base-.22,4.52,"pad",.051*energy,(-.68,-.31,0,.33,.68)[j])
    voice(root,base,3.8,"bass",.12*energy,0)
    if 4<=bar<28:
        voice(root+12,base+2.55,1.15,"bass",.045*energy,-.05)
    # Light arpeggios, recurring rhythmic figure; sparse introduction/outro.
    pattern=(0,2,4,2,1,3,4,2)
    for k,j in enumerate(pattern):
        if (bar<2 or bar>=30) and k%2: continue
        voice(notes[j]+12,base+k*.5,.92,"pluck",.047*energy,(-.42,.43)[k%2])
    if bar%2==0:
        voice(notes[-1]+12,base+3.1,1.4,"bell",.026*energy,.58)
    for offset,note,length in melody.get(bar,()):
        voice(note,base+offset,length,"lead",.092*energy,.035)
        if 16<=bar<24 and length>=1.2:
            voice(note-12,base+offset,length,"pad",.023,-.34)
    if 4<=bar<28:
        for offset in (0,2):
            drum(base+offset,"kick",.07*energy)
        for offset in (1.5,3.5):
            drum(base+offset,"hat",.018*energy,(-.4,.4)[int(offset>2)])

# Circular short room taps and long ping-pong musical echoes; preserve loop tails.
dry=mix.copy()
for delay, gain in ((.043,.065),(.081,.055),(.137,.045),(.231,.035),(.469,.055),(.938,.025)):
    samples=round(delay*RATE)
    mix += np.roll(dry[:,::-1],samples,axis=0)*gain
# Gentle saturation and headroom, with no fade to silence at the loop seam.
mix=np.tanh(mix*1.35)
mix*=min(1.75,.88/max(.001,float(np.max(np.abs(mix)))))
pcm=(mix*32767).astype("<i2")


def main():
    output=Path(__file__).resolve().parents[1]/"assets"/"music"/"beyond-the-horizon.ogg"
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"score.wav"
        with wave.open(str(path),"wb") as w:
            w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(pcm.tobytes())
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(path),"-c:a","libvorbis","-q:a","4",
                        "-metadata","title=Beyond the Horizon","-metadata","artist=Galaxy Journey",
                        str(output)],check=True)
    manifest={"title":"Beyond the Horizon","duration":N/RATE,"channels":2,
              "sample_rate":RATE,"sha256":hashlib.sha256(output.read_bytes()).hexdigest()}
    (output.parent/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(output,output.stat().st_size,"bytes",N/RATE,"seconds")


if __name__=="__main__":
    main()
