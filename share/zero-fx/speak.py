"""Local Japanese news voice, mono 48 kHz S16LE over a private pipe."""
import sys
import numpy as np
import pyopenjtalk

text = sys.stdin.buffer.read(1024).decode("utf-8", "replace")
signal, rate = pyopenjtalk.tts(text, speed=1.24, half_tone=3.0)
if rate != 48000:
    raise RuntimeError("unexpected voice sample rate")
signal = signal[:rate * 12]
if len(signal):
    fade = min(len(signal), 2400)
    signal[-fade:] *= np.linspace(1, 0, fade)
    signal *= 23900 / max(100, np.max(np.abs(signal)))
    sys.stdout.buffer.write(signal.astype("<i2").tobytes())
