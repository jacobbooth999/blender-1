#!/usr/bin/env python3
"""Photo helpers for Openverse search results.
  sheets <searchdir> <outdir>            numbered contact sheets of thumbnails per job
  get <searchdir> <name> <idx> <photosdir>  download the full image, record credit in photos/CREDITS.md
"""
import io, json, os, sys, time, urllib.request
from PIL import Image, ImageDraw, ImageFont

UA = {'User-Agent': 'quiz-shorts/1.0 (generic client)'}


def fetch(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except Exception as e:
            err = e
            time.sleep(3 + 5 * i)
    raise err


def sheets(sd, od):
    os.makedirs(od, exist_ok=True)
    f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Black.otf', 30)
    for fn in sorted(os.listdir(sd)):
        if not fn.endswith('.json'):
            continue
        name = fn[:-5]
        res = json.load(open(os.path.join(sd, fn))).get('results', [])
        tw, th = 320, 200
        sheet = Image.new('RGB', (tw * 5, th * 4), 'gray')
        for i, r in enumerate(res[:20]):
            try:
                im = Image.open(io.BytesIO(fetch(r.get('thumbnail') or r['url'], 2))).convert('RGB')
                im.thumbnail((tw, th))
                sheet.paste(im, ((i % 5) * tw, (i // 5) * th))
            except Exception as e:
                print(name, i, 'thumb failed', e)
            d = ImageDraw.Draw(sheet)
            d.text(((i % 5) * tw + 8, (i // 5) * th + 4), str(i), font=f, fill='yellow', stroke_width=3, stroke_fill='black')
        sheet.save(os.path.join(od, f'{name}.jpg'), quality=80)
        print('sheet', name, len(res))


def get(sd, name, idx, pd):
    r = json.load(open(os.path.join(sd, name + '.json')))['results'][int(idx)]
    os.makedirs(pd, exist_ok=True)
    im = Image.open(io.BytesIO(fetch(r['url']))).convert('RGB')
    if im.width > 1600:
        im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
    im.save(os.path.join(pd, name + '.jpg'), quality=90)
    lic = f"CC {r['license'].upper()} {r.get('license_version') or ''}".strip()
    if r['license'] in ('cc0', 'pdm'):
        lic = 'Public domain (' + r['license'].upper() + ')'
    line = f"- **{name}**: \"{r.get('title') or 'untitled'}\" by {r.get('creator') or 'unknown'}, {lic} — {r.get('foreign_landing_url')}\n"
    cp = os.path.join(pd, 'CREDITS.md')
    lines = open(cp).readlines() if os.path.exists(cp) else ['# Photo credits\n\n']
    lines = [l for l in lines if not l.startswith(f'- **{name}**')] + [line]
    open(cp, 'w').writelines(lines)
    print(name, im.size, line.strip())


if __name__ == '__main__':
    {'sheets': sheets, 'get': get}[sys.argv[1]](*sys.argv[2:])
