"""Create final voice and original score mixes in test/scratch/.

Usage: python3 production/mix_audio.py main|social|short|teaser
"""
import subprocess
import sys
from pathlib import Path

A = Path('production/assets')
OUT = Path('test/scratch')
OUT.mkdir(parents=True, exist_ok=True)
kind = sys.argv[1]
durations = {'main': 75, 'social': 30, 'short': 15, 'teaser': 6}
if kind == 'main':
    voices = [(f'vo{i}.mp3', offset) for i, offset in enumerate([0.15, 8.15, 16.15, 28.1, 42.25, 55.4, 65.3], 1)]
    music_start = 0
else:
    voices = [(f'{kind}_vo.mp3', {'social': 2.2, 'short': 1.0, 'teaser': .35}[kind])]
    music_start = {'social': 8, 'short': 28, 'teaser': 65}[kind]

cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(A / 'music.m4a')]
for name, _ in voices:
    cmd += ['-i', str(A / name)]
filter_parts = [f'[0:a]atrim=start={music_start}:duration={durations[kind]},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,haas=side_gain=0.32,volume=0.40[m]']
labels = ['[m]']
for i, (_, offset) in enumerate(voices, 1):
    label = f'[v{i}]'
    filter_parts.append(f'[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={int(offset*1000)}:all=1,volume=1.60{label}')
    labels.append(label)
filter_parts.append(''.join(labels) + f'amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.92[out]')
cmd += ['-filter_complex', ';'.join(filter_parts), '-map', '[out]', '-t', str(durations[kind] - .12), '-c:a', 'aac', '-b:a', '160k', str(OUT / f'{kind}_audio.m4a')]
subprocess.run(cmd, check=True)
