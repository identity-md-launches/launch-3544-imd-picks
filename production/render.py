"""Edit and render the IMD PICKS launch films from the included production assets.

Run from repository root. Requires Pillow and ffmpeg. Source footage and real
website captures are under production/assets; extracted frames are temporary.

Examples:
  python3 production/render.py main artifacts/video.mp4 --subtitles
  python3 production/render.py social production/exports/social_30s.mp4 --subtitles
"""
import argparse
import functools
import math
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ASSETS = Path('production/assets')
TMP = Path('test/scratch/frames')
MINT = (64, 229, 172)
WHITE = (247, 250, 254)
MUTED = (176, 193, 209)
NAVY = (7, 14, 25)
FONT_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_R = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FPS = 24
SUBS_MAIN = [
    (0.15, 2.40, 'Every game has a story.'),
    (2.40, 5.58, 'Every decision has a thousand possibilities.'),
    (5.58, 7.80, 'But what if you could see beyond the odds?'),
    (8.15, 10.90, 'Introducing IMD PICKS.'),
    (10.90, 15.20, 'A new generation of sports intelligence, powered by IMD Swarm.'),
    (16.15, 17.72, 'You choose the games.'),
    (17.72, 19.62, 'The Swarm does the research.'),
    (19.62, 22.72, 'IMD PICKS brings the intelligence directly to you.'),
    (28.10, 33.10, 'Powered by IMD Swarm, advanced research brings together statistics,'),
    (33.10, 35.55, 'team form, player availability, tactical matchups'),
    (35.55, 40.35, 'and market intelligence to uncover evidence-supported predictions.'),
    (42.25, 45.44, 'Clear predictions. Real explanations.'),
    (45.44, 47.06, 'Market comparisons.'),
    (47.06, 50.35, 'Understand not only what the Swarm predicts, but why.'),
    (55.55, 59.05, 'Because understanding the game changes the way you experience it.'),
    (65.30, 68.12, 'IMD PICKS. Beyond the odds.'),
    (68.12, 70.30, 'Discover a new way to understand sports.'),
]
SUBS_SOCIAL = [
    (2.2, 4.3, 'Every game tells a story.'), (4.3, 7.4, 'IMD PICKS goes beyond the odds.'),
    (7.4, 9.4, 'Choose the games.'), (9.4, 13.9, 'The Swarm researches form, tactics, availability and markets.'),
    (13.9, 19.0, 'Explore clear predictions, probabilities, and the reasons behind them.'),
    (19.0, 22.0, 'IMD PICKS. A new way to understand sports.'),
]
SUBS_SHORT = [(1.0, 3.1, 'Stop guessing. Choose your games.'), (3.1, 6.4, 'IMD Swarm researches the evidence.'),
              (6.4, 10.0, 'Clear predictions you can understand.'), (10.0, 11.5, 'Beyond the odds.')]
SUBS_TEASER = [(.35, 2.2, 'IMD PICKS. Beyond the odds.'), (2.2, 4.6, 'Discover the Swarm.')]


@functools.lru_cache(maxsize=64)
def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT_R, int(size))


def text(draw, xy, value, size, color=WHITE, bold=False, anchor=None, stroke=0):
    draw.text(xy, value, font=font(size, bold), fill=color, anchor=anchor,
              stroke_width=stroke, stroke_fill=(0, 0, 0) if stroke else None)


def wrapped(draw, xy, value, width, size, color=WHITE, bold=False, gap=1.2):
    words = value.split()
    lines, line = [], ''
    for word in words:
        trial = (line + ' ' + word).strip()
        if line and draw.textlength(trial, font=font(size, bold)) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    x, y = xy
    for ln in lines:
        text(draw, (x, y), ln, size, color, bold)
        y += int(size * gap)
    return y


def extract_frames():
    TMP.mkdir(parents=True, exist_ok=True)
    icon = Path('test/scratch/favicon.png')
    if not icon.exists():
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(ASSETS/'favicon.svg'),
                        '-frames:v','1',str(icon)],check=True)
    for name in ('football', 'basketball', 'hockey', 'mixed', 'mma', 'cricket', 'fans2', 'site-recording'):
        dst = TMP / name
        if (dst / '0001.jpg').exists():
            continue
        dst.mkdir(exist_ok=True)
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(ASSETS / f'{name}.mp4'),
                        '-vf', 'fps=12', '-q:v', '5', str(dst / '%04d.jpg')], check=True)


@functools.lru_cache(maxsize=96)
def clip_frame(name, frame):
    path = TMP / name / f'{frame:04d}.jpg'
    if not path.exists():
        path = TMP / name / '0001.jpg'
    return Image.open(path).convert('RGB')


def clip(name, seconds):
    frame = min(int(max(0, seconds) * 12) + 1, 277 if name == 'site-recording' else 60)
    return clip_frame(name, frame)


@functools.lru_cache(maxsize=24)
def still(name):
    return Image.open(ASSETS / name).convert('RGB')


@functools.lru_cache(maxsize=8)
def flat_bg(size):
    w, h = size
    im = Image.new('RGB', size, NAVY)
    glow = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    d.ellipse((w * .18, -h * .45, w * 1.1, h * .86), fill=(24, 192, 135, 55))
    d.ellipse((-w * .3, h * .44, w * .6, h * 1.3), fill=(0, 128, 160, 37))
    glow = glow.filter(ImageFilter.GaussianBlur(w * .14))
    return Image.alpha_composite(im.convert('RGBA'), glow).convert('RGB')


def fit(src, size, centering=(.5, .5)):
    return ImageOps.fit(src, size, Image.Resampling.LANCZOS, centering=centering)


def dim(img, opacity):
    return Image.blend(img, Image.new('RGB', img.size, NAVY), opacity)


def rule(draw, x, y, width, color=MINT, thickness=4):
    draw.rounded_rectangle((x, y, x + width, y + thickness), radius=thickness / 2, fill=color)


def brand(img, x, y, scale=1, tagline=False):
    d = ImageDraw.Draw(img)
    s = int(65 * scale)
    mark = Image.open('test/scratch/favicon.png').convert('RGBA').resize((s, s), Image.Resampling.LANCZOS)
    img.paste(mark, (int(x), int(y)), mark)
    text(d, (x + s + 12 * scale, y + 5 * scale), 'IMD', 34 * scale, WHITE, True)
    text(d, (x + s + 105 * scale, y + 5 * scale), 'PICKS', 34 * scale, MINT, True)
    if tagline:
        text(d, (x + s + 12 * scale, y + 49 * scale), 'BEYOND THE ODDS', 13 * scale, MUTED, True)


def screen(img, source, rect, crop=None, border=True):
    x, y, w, h = map(int, rect)
    if crop is not None:
        source = source.crop(crop)
    frame = fit(source, (w, h))
    img.paste(frame, (x, y))
    if border:
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((x - 2, y - 2, x + w + 2, y + h + 2), radius=15,
                            outline=(70, 125, 139), width=2)
        d.rounded_rectangle((x + 20, y + 13, x + 58, y + 19), radius=3, fill=MINT)


def chapter(draw, number, title):
    text(draw, (60, 42), f'{number:02d} / {title}', 17, MINT, True)
    rule(draw, 60, 76, 90, MINT, 3)


def vignette(im):
    # Fast letterbox treatment, common to sports footage and browser captures.
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 24), fill=(3, 8, 15))
    d.rectangle((0, im.height - 24, im.width, im.height), fill=(3, 8, 15))


def transition_flash(im, sec, cuts):
    # A four-to-six-frame emerald light sweep punctuates each chapter change.
    strength = max((1 - abs(sec - cut) / .16 for cut in cuts), default=0)
    if strength <= 0:
        return im
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    d.rectangle((0, 0, im.width, im.height), fill=(54, 224, 169, int(58 * strength)))
    x = int((.5 + (sec - min(cuts, key=lambda c: abs(sec-c))) / .32) * im.width)
    d.polygon(((x-55, 0), (x+35, 0), (x+95, im.height), (x+5, im.height)),
              fill=(210, 255, 237, int(82 * strength)))
    return Image.alpha_composite(im.convert('RGBA'), glow).convert('RGB')


def node_scene(im, t, vertical=False):
    w, h = im.size
    d = ImageDraw.Draw(im)
    if vertical:
        cx, cy = w // 2, h // 2 - 45
        pts = [(85, 290), (360, 220), (635, 290), (95, 455), (625, 455),
               (90, 650), (360, 730), (625, 650)]
        labels = ['FORM', 'STATISTICS', 'AVAILABILITY', 'TACTICS', 'WEATHER', 'MOMENTUM', 'MARKETS', 'MATCHUPS']
        radius = 34
    else:
        cx, cy = 630, 365
        pts = [(180, 185), (400, 142), (678, 135), (1050, 180), (1125, 390),
               (946, 555), (585, 565), (225, 510)]
        labels = ['STATISTICS', 'TEAM FORM', 'AVAILABILITY', 'TACTICS', 'WEATHER', 'MARKETS', 'MOMENTUM', 'PREVIOUS MEETINGS']
        radius = 29
    # Fine graticule and orbital paths distinguish this as a conceptual diagram.
    step = 58 if vertical else 66
    for x in range(0, w, step):
        d.line((x, 0, x, h), fill=(14, 32, 43), width=1)
    for y in range(0, h, step):
        d.line((0, y, w, y), fill=(14, 32, 43), width=1)
    for r in (125, 235, 340):
        d.ellipse((cx-r, cy-r, cx+r, cy+r), outline=(23, 65, 65), width=1)
    for i, (x, y) in enumerate(pts):
        d.line((x, y, cx, cy), fill=(25, 91, 79), width=2)
        phase = (t * (.26 + i * .027) + i * .13) % 1
        px = int(x + (cx - x) * phase)
        py = int(y + (cy - y) * phase)
        d.ellipse((px - 6, py - 6, px + 6, py + 6), fill=MINT)
        d.ellipse((x-radius, y-radius, x+radius, y+radius), fill=(13, 45, 51), outline=MINT, width=2)
        d.ellipse((x-5, y-5, x+5, y+5), fill=WHITE)
        size = 13 if vertical else 16
        text(d, (x, y + radius + 10), labels[i], size, WHITE, True, anchor='mt')
    pulse = 10 + 9 * (1 + math.sin(t * 3.9)) / 2
    d.ellipse((cx-70-pulse, cy-70-pulse, cx+70+pulse, cy+70+pulse), outline=(35, 151, 116), width=3)
    d.ellipse((cx-65, cy-65, cx+65, cy+65), fill=(8, 50, 48), outline=MINT, width=4)
    text(d, (cx, cy-12), 'IMD', 28 if vertical else 30, WHITE, True, anchor='mm')
    text(d, (cx, cy+23), 'SWARM', 19 if vertical else 20, MINT, True, anchor='mm')


def subtitle(img, sec, cues, vertical=False):
    match = next((s for a, b, s in cues if a <= sec < b), None)
    if not match:
        return
    w, h = img.size
    d = ImageDraw.Draw(img)
    if vertical:
        size, maxw, y = 29, w - 74, h - 190
    else:
        size, maxw, y = 27, w - 190, h - 114
    lines = []
    words = match.split()
    line = ''
    for word in words:
        candidate = (line + ' ' + word).strip()
        if line and d.textlength(candidate, font=font(size, True)) > maxw:
            lines.append(line); line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    boxh = len(lines) * (size + 11) + 30
    d.rounded_rectangle((w/2-maxw/2-18, y-13, w/2+maxw/2+18, y+boxh),
                        radius=14, fill=(4, 10, 17))
    for i, line in enumerate(lines):
        text(d, (w/2, y + i * (size + 11)), line, size, WHITE, True, anchor='mt')


def disclaimer(d, w, h, vertical=False):
    phrase = 'Illustrative scenario. Predictions are not guarantees. 18+. Gamble responsibly.'
    if vertical:
        wrapped(d, (45, h - 69), phrase, w - 90, 19, WHITE, False, 1.1)
    else:
        text(d, (w/2, h-35), phrase, 19, WHITE, False, anchor='mm')


def endcard(im, vertical=False):
    w, h = im.size
    d = ImageDraw.Draw(im)
    if vertical:
        brand(im, 118, 170, 1.25)
        text(d, (w/2, 360), 'BEYOND', 63, WHITE, True, anchor='mm')
        text(d, (w/2, 433), 'THE ODDS', 63, WHITE, True, anchor='mm')
        rule(d, 190, 493, 340, MINT, 5)
        text(d, (w/2, 560), 'POWERED BY IMD SWARM', 25, MINT, True, anchor='mm')
        text(d, (w/2, 661), 'YOU CHOOSE THE GAMES.', 26, WHITE, True, anchor='mm')
        text(d, (w/2, 701), 'THE SWARM DOES THE RESEARCH.', 21, WHITE, True, anchor='mm')
        text(d, (w/2, 802), 'IMDPICKS.COM', 32, MINT, True, anchor='mm')
        disclaimer(d, w, h, True)
    else:
        brand(im, 445, 105, 1.36)
        text(d, (w/2, 275), 'BEYOND THE ODDS', 68, WHITE, True, anchor='mm')
        rule(d, 437, 327, 406, MINT, 5)
        text(d, (w/2, 375), 'POWERED BY IMD SWARM', 27, MINT, True, anchor='mm')
        text(d, (w/2, 454), 'YOU CHOOSE THE GAMES.', 29, WHITE, True, anchor='mm')
        text(d, (w/2, 494), 'THE SWARM DOES THE RESEARCH.', 29, WHITE, True, anchor='mm')
        text(d, (w/2, 568), 'IMDPICKS.COM', 32, MINT, True, anchor='mm')
        disclaimer(d, w, h)


def main_frame(sec):
    im = flat_bg((1280, 720)).copy()
    d = ImageDraw.Draw(im)
    if sec < 8:
        clips = [('football', 0), ('hockey', 1.05), ('basketball', 2.1), ('mixed', 3.15),
                 ('mma', 4.2), ('cricket', 5.25), ('fans2', 6.45)]
        name, start = max((pair for pair in clips if pair[1] <= sec), key=lambda x: x[1])
        im = dim(fit(clip(name, sec-start), (1280, 720)), .43 if sec < 6.45 else .55)
        d = ImageDraw.Draw(im)
        chapter(d, 1, 'STOP GUESSING')
        if sec < 3.3:
            headline = 'EVERY GAME\nHAS A STORY.'
        elif sec < 6.45:
            headline = 'A THOUSAND\nPOSSIBILITIES.'
        else:
            headline = 'SEE BEYOND\nTHE ODDS.'
            for j, s in enumerate(('FORM', 'ODDS', 'OPINIONS', 'LINEUPS')):
                text(d, (1020, 150+j*64), s, 22, MUTED, True, anchor='mm')
        for j, ln in enumerate(headline.split('\n')):
            text(d, (61, 275+j*95), ln, 69, WHITE, True, stroke=2)
        rule(d, 62, 495, 250, MINT, 6)
    elif sec < 16:
        if sec < 10.55:
            p = sec - 8
            for j in range(3):
                radius = 155 + j*65 + p*(45+j*20)
                d.arc((640-radius, 365-radius*.57, 640+radius, 365+radius*.57),
                      start=195 + p*35 + j*55, end=330 + p*35 + j*55,
                      fill=(33, 130+j*24, 105+j*20), width=3)
            for j in range(24):
                angle = j*2.399 + p*.8
                radius = 210 + (j%5)*28 + p*35
                x = 640 + math.cos(angle)*radius
                y = 358 + math.sin(angle)*radius*.57
                d.ellipse((x-2, y-2, x+2, y+2), fill=MINT)
            brand(im, 322-int(max(0, 1-p/.65)*40), 218, 2.0, True)
            d = ImageDraw.Draw(im)
            text(d, (640, 442), 'INTELLIGENCE FOR EVERY GAME', 30, WHITE, True, anchor='mm')
            rule(d, 520, 490, 240, MINT, 6)
        else:
            screen(im, clip('site-recording', 5.5+(sec-10.55)*1.05), (78, 90, 1124, 562))
            d = ImageDraw.Draw(im)
            text(d, (86, 47), 'THE REAL PLATFORM', 21, MINT, True)
            text(d, (1125, 47), 'IMDPICKS.COM', 18, WHITE, True, anchor='ra')
            text(d, (96, 675), 'Actual website capture', 17, MUTED)
    elif sec < 28:
        if sec < 21:
            screen(im, clip('site-recording', 11+(sec-16)*.35), (75, 85, 1130, 560))
            d = ImageDraw.Draw(im)
            chapter(d, 2, 'CHOOSE YOUR GAMES')
            text(d, (85, 670), 'Actual sports browser • schedules unavailable at capture', 17, MUTED)
        elif sec < 24.2:
            screen(im, still('how.jpg'), (75, 95, 1130, 550))
            d = ImageDraw.Draw(im)
            chapter(d, 3, 'ACTIVATE THE SWARM')
            text(d, (85, 669), 'Actual How It Works page', 17, MUTED)
        else:
            screen(im, still('research.jpg'), (75, 95, 1130, 550))
            d = ImageDraw.Draw(im)
            chapter(d, 4, 'RECEIVE YOUR ANALYSIS')
            text(d, (85, 669), 'Actual public research archive', 17, MUTED)
    elif sec < 42:
        node_scene(im, sec-28)
        d = ImageDraw.Draw(im)
        chapter(d, 5, 'THE POWER OF THE SWARM')
        text(d, (640, 95), 'EVIDENCE, CONNECTED.', 39, WHITE, True, anchor='mm')
        text(d, (65, 664), 'Conceptual visualization of research inputs • not agent telemetry', 17, MUTED)
        if sec >= 38:
            # A genuine report becomes the destination of the conceptual flow.
            panel = still('report.jpg').crop((55, 320, 712, 850))
            x = int(865 + max(0, 40-sec)*90)
            screen(im, panel, (x, 160, 360, 360), border=True)
            text(ImageDraw.Draw(im), (x+180, 550), 'STRUCTURED REPORT', 17, MINT, True, anchor='mm')
    elif sec < 55:
        if sec < 45:
            screen(im, clip('site-recording', 16+(sec-42)*.8), (65, 80, 1150, 570))
            d = ImageDraw.Draw(im)
            chapter(d, 6, 'INTELLIGENCE MADE SIMPLE')
            text(d, (76, 675), 'Actual public IMD PICKS report', 17, MUTED)
        elif sec < 49:
            panel = still('report.jpg').crop((55, 320, 713, 900))
            screen(im, panel, (480, 80, 735, 570))
            d = ImageDraw.Draw(im)
            chapter(d, 6, 'REAL REPORT')
            text(d, (72, 170), 'CLEAR\nPREDICTIONS.', 42, WHITE, True)
            text(d, (74, 360), 'Market name', 23, MINT, True)
            text(d, (74, 404), 'Estimated probability', 23, WHITE)
            text(d, (74, 448), 'Confidence level', 23, WHITE)
            text(d, (74, 492), 'Evidence and rationale', 23, WHITE)
            text(d, (72, 670), 'Actual report • no verified price for this selection', 16, MUTED)
        elif sec < 52:
            panel = still('report-expanded.jpg').crop((55, 95, 715, 810))
            screen(im, panel, (480, 80, 735, 570))
            d = ImageDraw.Draw(im)
            chapter(d, 6, 'MORE CONTEXT')
            text(d, (72, 188), 'ALTERNATIVE\nMARKETS.', 40, WHITE, True)
            text(d, (74, 390), 'Recorded price snapshots', 22, MINT, True)
            text(d, (74, 435), 'Comparisons where stated', 22, WHITE)
            text(d, (72, 670), 'Bookmaker names and live prices are not asserted', 16, MUTED)
        else:
            screen(im, still('report.jpg').crop((45, 75, 1400, 500)), (75, 155, 1130, 355))
            d = ImageDraw.Draw(im)
            chapter(d, 6, 'REPORTS YOU CAN KEEP')
            text(d, (640, 570), 'DOWNLOADABLE PDF REPORT', 38, WHITE, True, anchor='mm')
            text(d, (640, 625), 'The report includes sources, alternatives and the why.', 23, MUTED, anchor='mm')
    elif sec < 65:
        local = sec - 55
        if local < 5:
            im = dim(fit(clip('fans2', local), (1280, 720)), .26)
        elif local < 7:
            im = dim(fit(clip('hockey', local-5), (1280, 720)), .44)
        else:
            im = dim(fit(clip('fans2', min(4.9, 2+local-7)), (1280, 720)), .28)
        d = ImageDraw.Draw(im)
        chapter(d, 7, 'THE MOMENT')
        text(d, (62, 410), 'FEEL THE GAME\nDIFFERENTLY.', 57, WHITE, True, stroke=2)
        d.rounded_rectangle((58, 90, 316, 130), radius=6, fill=(4, 16, 26))
        text(d, (70, 99), 'ILLUSTRATIVE SCENARIO', 17, MINT, True)
        if 59.3 <= sec < 62.5:
            d.rounded_rectangle((920, 160, 1215, 212), radius=7, fill=(3, 20, 25))
            text(d, (1067, 186), 'FINAL WHISTLE', 22, MINT, True, anchor='mm')
        disclaimer(d, 1280, 720)
    else:
        if sec < 68.7:
            clips = [('football',65), ('cricket',65.7), ('basketball',66.4),
                     ('mma',67.1), ('hockey',67.8), ('site-recording',68.4)]
            name, start = max((pair for pair in clips if pair[1] <= sec), key=lambda x: x[1])
            local = sec - start
            im = dim(fit(clip(name, 14+local if name=='site-recording' else local), (1280, 720)), .38)
            d = ImageDraw.Draw(im)
            text(d, (640, 335), 'BEYOND THE ODDS', 60, WHITE, True, anchor='mm', stroke=2)
        else:
            endcard(im)
    d = ImageDraw.Draw(im)
    vignette(im)
    return transition_flash(im, sec, (8, 16, 28, 42, 55, 65, 68.7))


def vertical_frame(sec, kind):
    w, h = 720, 1280
    im = flat_bg((w, h)).copy()
    d = ImageDraw.Draw(im)
    duration = {'social':30, 'short':15, 'teaser':6}[kind]
    # Each cut has its own complete, mobile-first editorial sequence.
    if kind == 'social':
        stages = [(0,3,'sport'), (3,7,'brand'), (7,12,'browser'), (12,19,'network'),
                  (19,25,'report'), (25,27,'moment'), (27,30,'end')]
    elif kind == 'short':
        stages = [(0,2.3,'sport'), (2.3,4.5,'brand'), (4.5,7,'browser'),
                  (7,10,'network'), (10,12,'report'), (12,15,'end')]
    else:
        stages = [(0,1.45,'sport'), (1.45,2.9,'network'), (2.9,6,'end')]
    a,b,stage = next(x for x in stages if x[0] <= sec < x[1])
    local = sec-a
    if stage == 'sport':
        name = ['football','hockey','basketball','mixed','mma','cricket'][int(sec/.5)%6]
        im = dim(fit(clip(name, sec%3), (w,h), (.5,.5)), .43)
        d = ImageDraw.Draw(im)
        text(d, (38, 115), '01 / STOP GUESSING', 23, MINT, True)
        text(d, (w/2, 550), 'EVERY GAME\nHAS A STORY.', 63, WHITE, True, anchor='mm', stroke=2)
    elif stage == 'brand':
        brand(im, 67, 345, 1.65)
        d = ImageDraw.Draw(im)
        text(d, (w/2, 580), 'BEYOND\nTHE ODDS.', 68, WHITE, True, anchor='mm')
        rule(d, 220, 700, 280, MINT, 6)
        text(d, (w/2, 762), 'POWERED BY IMD SWARM', 27, MINT, True, anchor='mm')
    elif stage == 'browser':
        brand(im, 44, 85, .85)
        d = ImageDraw.Draw(im)
        text(d, (45, 245), 'CHOOSE YOUR GAMES.', 37, WHITE, True)
        hero = still('home.jpg').crop((55, 85, 1000, 555))
        screen(im, hero, (38, 325, 644, 360))
        panel = still('sports.jpg').crop((55, 80, 1030, 355))
        screen(im, panel, (38, 724, 644, 195))
        text(d, (46, 950), 'Actual website and sports browser', 19, MINT, True)
        text(d, (46, 989), 'Schedules unavailable at capture', 17, MUTED)
        text(d, (46, 1045), 'The Swarm researches.', 29, WHITE, True)
    elif stage == 'network':
        node_scene(im, sec, True)
        d = ImageDraw.Draw(im)
        text(d, (w/2, 110), 'THE POWER OF THE SWARM', 28, MINT, True, anchor='mm')
        text(d, (w/2, 970), 'EVIDENCE, CONNECTED.', 34, WHITE, True, anchor='mm')
        text(d, (w/2, 1018), 'Conceptual visualization', 19, MUTED, anchor='mm')
    elif stage == 'report':
        brand(im, 42, 65, .85)
        d = ImageDraw.Draw(im)
        text(d, (45, 210), 'PREDICTIONS,\nEXPLAINED.', 43, WHITE, True)
        panel = still('report.jpg').crop((57, 320, 715, 895))
        screen(im, panel, (30, 350, 660, 575))
        text(d, (45, 955), 'Actual public report', 20, MINT, True)
        text(d, (45, 991), 'Estimates, confidence, rationale, PDF.', 18, WHITE)
    elif stage == 'moment':
        im = dim(fit(clip('fans2', min(local*2.6,4.9)), (w,h)), .40)
        d = ImageDraw.Draw(im)
        text(d, (w/2, 305), 'THE MOMENT', 55, WHITE, True, anchor='mm', stroke=2)
        text(d, (w/2, 377), 'ILLUSTRATIVE SCENARIO', 24, MINT, True, anchor='mm')
        if local > 1:
            text(d, (w/2, 433), 'FINAL WHISTLE', 25, WHITE, True, anchor='mm')
        disclaimer(d,w,h,True)
    else:
        endcard(im, True)
    vignette(im)
    return transition_flash(im, sec, tuple(a for a,_,_ in stages[1:]))


def render(kind, destination, subtitles):
    extract_frames()
    duration = {'main':75, 'social':30, 'short':15, 'teaser':6}[kind]
    w,h = (1280,720) if kind == 'main' else (720,1280)
    cues = {'main':SUBS_MAIN,'social':SUBS_SOCIAL,'short':SUBS_SHORT,'teaser':SUBS_TEASER}[kind]
    dest = Path(destination); dest.parent.mkdir(parents=True, exist_ok=True)
    audio = Path(f'test/scratch/{kind}_audio.m4a')
    if not audio.exists():
        subprocess.run(['python3','production/mix_audio.py',kind],check=True)
    cmd = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}',
           '-r',str(FPS),'-i','-','-i',str(audio),'-map','0:v','-map','1:a',
           '-c:v','libx264','-preset','veryfast','-crf','23' if kind=='main' else '28',
           '-pix_fmt','yuv420p','-c:a','aac','-b:a','160k' if kind=='main' else '48k',
           '-movflags','+faststart',str(dest)]
    p = subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(duration*FPS):
            sec=i/FPS
            im=main_frame(sec) if kind=='main' else vertical_frame(sec,kind)
            if subtitles:
                subtitle(im,sec,cues,kind!='main')
            p.stdin.write(im.tobytes())
            if i%(FPS*5)==0:
                print(f'{kind}: {sec:.0f}/{duration}s',flush=True)
    except BrokenPipeError:
        pass
    finally:
        p.stdin.close()
        code=p.wait()
    if code:
        raise RuntimeError(f'ffmpeg exited {code}')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('kind',choices=['main','social','short','teaser'])
    parser.add_argument('destination')
    parser.add_argument('--subtitles',action='store_true')
    args=parser.parse_args()
    render(args.kind,args.destination,args.subtitles)
