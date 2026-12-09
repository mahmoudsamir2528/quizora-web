"""Generates the mashrabiya sound pack into the app's assets folder.

Short, soft tones: a fast attack and an exponential decay, so an effect reads as
a tap on a table rather than a beep. Run from the repository root during the
design preview build: python3 design-src/gen_sounds.py
"""
import math
import os
import struct
import wave

SR = 44100
OUT = os.path.join('src', 'assets', 'sounds')


def tone(freqs, dur, amp=0.22, decay=6.0, detune=0.0):
    n = int(SR * dur)
    out = []
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.006) * math.exp(-decay * t)
        s = 0.0
        for k, f in enumerate(freqs):
            s += math.sin(2 * math.pi * (f + detune * k) * t) / (k + 1)
        out.append(env * amp * s)
    return out


def sweep(f0, f1, dur, amp=0.2):
    n = int(SR * dur)
    out = []
    ph = 0.0
    for i in range(n):
        t = i / SR
        f = f0 + (f1 - f0) * (t / dur)
        ph += 2 * math.pi * f / SR
        out.append(min(1.0, t / 0.006) * math.exp(-5.0 * t) * amp * math.sin(ph))
    return out


def arp(freqs, step, amp=0.22, tail=0.12):
    out = []
    for f in freqs:
        out += tone([f], step + tail, amp)
    return out


SOUNDS = {
    'tap': tone([660], 0.075, 0.20, 9.0),
    'tick': tone([880], 0.070, 0.13, 11.0),
    'select': sweep(520, 660, 0.140, 0.18),
    'correct': arp([523.25, 659.25, 783.99], 0.085),
    'wrong': tone([233.08, 196.00], 0.340, 0.20, 5.0),
    'welcome': tone([392.00, 493.88, 587.33], 1.700, 0.16, 1.9, 0.4),
    'timeup': arp([329.63, 261.63, 196.00], 0.110),
    'score': sweep(587, 784, 0.320, 0.18),
    'medal': arp([659.25, 783.99, 987.77], 0.100),
    'transition': sweep(300, 450, 0.220, 0.16),
    'tab': tone([700], 0.120, 0.15, 8.0),
    'streak': arp([440.00, 554.37, 659.25], 0.090),
    'coin': arp([1046.50, 1318.51], 0.075, 0.16),
    'reward': arp([587.33, 739.99], 0.090),
    'levelup': arp([523.25, 659.25, 783.99, 1046.50], 0.100),
    'finish': arp([392.00, 523.25, 659.25, 783.99], 0.120),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, samples in SOUNDS.items():
        path = os.path.join(OUT, name + '.wav')
        with wave.open(path, 'w') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(
                b''.join(
                    struct.pack('<h', int(max(-1.0, min(1.0, s)) * 32767))
                    for s in samples
                )
            )
        print('%s %.2fs' % (name, len(samples) / SR))
    print('wrote %d files to %s' % (len(SOUNDS), OUT))


if __name__ == '__main__':
    main()
