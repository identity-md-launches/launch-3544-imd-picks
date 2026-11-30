# IMD PICKS — Beyond the Odds

## Delivered films

| Film | File | Duration | Frame | Captions |
| --- | --- | ---: | ---: | --- |
| Main launch commercial | `artifacts/video.mp4` (delivered separately) | 75.000 s | 1280×720, 24 fps, 16:9 | Burned in |
| Social cut | `production/exports/imdpicks_social_30s_9x16_subtitled.mp4` | 30.000 s | 540×960, 24 fps, 9:16 | Burned in |
| Social cut | `production/exports/imdpicks_social_30s_9x16_nosubs.mp4` | 30.000 s | 540×960, 24 fps, 9:16 | None |
| Viral short | `production/exports/imdpicks_viral_15s_9x16_subtitled.mp4` | 15.000 s | 540×960, 24 fps, 9:16 | Burned in |
| Viral short | `production/exports/imdpicks_viral_15s_9x16_nosubs.mp4` | 15.000 s | 540×960, 24 fps, 9:16 | None |
| Brand teaser | `production/exports/imdpicks_teaser_6s_9x16_subtitled.mp4` | 6.000 s | 540×960, 24 fps, 9:16 | Burned in |
| Brand teaser | `production/exports/imdpicks_teaser_6s_9x16_nosubs.mp4` | 6.000 s | 540×960, 24 fps, 9:16 | None |

All seven files use H.264 video, yuv420p pixels, 48 kHz stereo AAC audio and a front `moov` atom for browser playback. The main film is 5,417,638 bytes. The vertical films are deliberately compact for X, TikTok, Instagram Reels, YouTube Shorts, Telegram and link sharing. Matching editable caption timing files are in `production/subtitles/`.

## Production sources

- `production/assets/site-recording.mp4` is an actual screen recording of the [latest official design preview](https://imdpicks-v15-preview.imd.site/) captured on 30 November 2026. It moves from the homepage through Sports and public research into a report, including expanded alternative predictions and market comparison. The still captures are from the same site. The [live site](https://imdpicks.com/) displayed the same design at capture time. The site favicon supplies the official mark.
- The report shown is the actual public [four-game NHL report](https://imdpicks-v15-preview.imd.site/#/r/0xc2f1dc5a545184c011abf99c458c403f8fa5a0e33f370555f08ba9a11752342f/26523980). Its 74.3% Nashville +1.5 forecast is an estimate, **not a settled result**. It states “No verified price for this selection in the report” and shows 0 wager-supported picks. The commercial does not turn a price snapshot into a live bookmaker quote.
- Football, hockey, basketball, tennis, MMA, cricket and fan cutaways are generated illustrations made with [P-Video](https://replicate.com/prunaai/p-video/api), whose model page permits commercial use of outputs. They do not depict verified games, customers, or forecast results. The fan scene is explicitly labeled illustrative.
- Narration is synthetic English speech generated using the `leo` voice of [Grok Text-to-Speech](https://replicate.com/xai/grok-text-to-speech) via Replicate. The seven main scene takes and three short-form takes are included as MP3 assets. The score, percussion hits and transition risers are original procedural synthesis created by `make_music.py`; no stock music or stock sound effect is used. The final mix keeps narration centered and widens the score. Model output use is subject to the applicable [Replicate terms](https://replicate.com/terms) and [xAI terms](https://x.ai/legal/terms-of-service).

## Editable project

`render.py` is the timeline, typography, effects, graphics and caption editor. `mix_audio.py` controls voice timing and the music mix. `make_music.py` generates the original score. The compressed source clips, actual site capture, screenshots, logo, voice takes, and music are included under `production/assets/`. Rendering uses local files only. From the repository root with Python 3, Pillow and FFmpeg installed:

```sh
python3 production/render.py main artifacts/video.mp4 --subtitles
python3 production/render.py main test/scratch/main_nosubs.mp4
python3 production/render.py social test/scratch/social_master.mp4 --subtitles
```

The second command makes a 16:9 master without burned captions. It is an editable option; the delivered 16:9 MP4 is captioned. The social, viral and teaser films each have both delivered versions.

## Accuracy and limits

- The live ESPN schedule feed was unavailable during capture. The film shows the real browsing screen and How It Works page, but it does not claim to record a successful live event selection or payment. The three-step process is editorial explanation.
- The Swarm network is a **conceptual visualization of research inputs**, labeled on screen; it is not agent telemetry.
- The report is pre-event research and includes no verified price for the featured selection. Forecasts and fan celebration are never presented as a real win, profit, or guarantee. The exact disclaimer is displayed on the fan scene and final cards: “Illustrative scenario. Predictions are not guarantees. 18+. Gamble responsibly.”
- The main film is 720p, and vertical films are 540×960, due to the source upload size limit. A 4K export and a separately delivered 16:9 caption-free file are not included.

The export checks were run with `ffprobe`: all files have the durations, frame dimensions and H.264/AAC streams shown above. Representative frames from sports, website, report and final card were inspected after encoding.
