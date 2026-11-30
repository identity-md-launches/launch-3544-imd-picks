"""Generate the original IMD PICKS electronic score (standard library only).

Usage: python3 production/make_music.py test/scratch/music.wav
"""
import math
import random
import struct
import sys
import wave

RATE = 24000
DURATION = 75
TAU = math.tau
rand = random.Random(8719)
roots = [82.41, 65.41, 98.00, 73.42]  # Em, C, G, D
chords = [[0, 3, 7], [0, 4, 7], [0, 4, 7], [0, 4, 7]]


def envelope(t, spacing, decay):
    phase = t % spacing
    return math.exp(-phase * decay)


def main(path):
    with wave.open(path, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        chunk = bytearray()
        for i in range(RATE * DURATION):
            t = i / RATE
            bar = int(t // 2) % 4
            root = roots[bar]
            intensity = 0.55 if t < 8 else (0.72 if t < 28 else 0.92)
            if t >= 55:
                intensity = 1.0
            # A sustained, slightly beating minor-key analog pad.
            pad = 0.0
            for step in chords[bar]:
                f = root * 2 ** (step / 12)
                pad += math.sin(TAU * f * t) + .22 * math.sin(TAU * (f * 1.004) * t)
            pad *= .026 * intensity
            # 8th-note crystalline pulse and a low synth bass.
            note = chords[bar][int(t * 4) % 3]
            arp_f = root * 4 * 2 ** (note / 12)
            pluck = .092 * envelope(t, .25, 15) * math.sin(TAU * arp_f * t)
            bass = .13 * envelope(t, .5, 2.1) * (math.sin(TAU * root * .5 * t) + .28 * math.sin(TAU * root * t))
            # Synthetic percussion. All samples are generated, no stock loops.
            beat_phase = t % .5
            kick = .34 * math.exp(-beat_phase * 23) * math.sin(TAU * (53 + 80 * math.exp(-beat_phase * 40)) * beat_phase)
            snare_phase = (t - .5) % 1.0
            noise = rand.random() * 2 - 1
            snare = .12 * math.exp(-snare_phase * 35) * noise
            hat = .035 * envelope(t, .25, 76) * noise
            # Ascending noise at chapter changes.
            riser = 0.0
            for cut in (8, 16, 28, 42, 55, 65):
                if cut - 1.1 < t < cut:
                    riser += .06 * (t - cut + 1.1) * noise
            ending = max(0.0, min(1.0, (75 - t) / 2.5))
            x = (pad + pluck + bass + kick + snare + hat + riser) * ending
            x = math.tanh(x * 1.35) * .73
            chunk.extend(struct.pack('<h', int(max(-1, min(1, x)) * 32767)))
            if len(chunk) >= 96000:
                wav.writeframes(chunk)
                chunk.clear()
        wav.writeframes(chunk)


if __name__ == '__main__':
    main(sys.argv[1])
