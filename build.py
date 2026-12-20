# -*- coding: utf-8 -*-
"""수업 영상 서랍 만들기.

videos.json 에 영상을 적고 `python build.py` 를 돌리면
  1) 원본 mp4 를 웹용으로 줄여 videos/<slug>.mp4 로 저장 (이미 있고 원본이 그대로면 건너뜀)
  2) 첫 장면에서 표지 그림 posters/<slug>.jpg 를 뽑음
  3) 원본 옆 _작업 폴더의 script.py / timings.json 이 있으면 장면 목록과 내레이션 전문을 만듦
  4) 영상마다 v/<slug>.html, 목록 index.html, 홈페이지용 manifest.json 을 씀
"""
import datetime, html, json, os, re, runpy, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://junho1-commits.github.io/class-videos/'
HOME = 'https://junho1-commits.github.io/app-drawer/'


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def probe_duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def encode(src, dst):
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return False
    tmp = dst + '.part.mp4'
    run(['ffmpeg', '-y', '-i', src, '-c:v', 'libx264', '-crf', '26', '-preset', 'slow', '-tune', 'animation',
         '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', tmp])
    os.replace(tmp, dst)
    return True


def poster(src, dst, t):
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return
    run(['ffmpeg', '-y', '-ss', f'{t:.2f}', '-i', src, '-frames:v', '1', '-vf', 'scale=1280:-2', '-q:v', '4', dst])


def scenes_from_work(src):
    """원본 옆 _작업/script.py 와 timings.json 으로 장면 시작 시각과 내레이션을 계산 (build.py 와 같은 식)."""
    work = os.path.join(os.path.dirname(src), '_작업')
    sp, tp = os.path.join(work, 'script.py'), os.path.join(work, 'timings.json')
    if not (os.path.exists(sp) and os.path.exists(tp)):
        return []
    mod = runpy.run_path(sp)
    names = re.findall(r'^\s*#\s*\d+\s+(.+?)\s*$', open(sp, encoding='utf-8').read(), re.M)
    tim = json.load(open(tp, encoding='utf-8'))
    lead, gap, tail, overlap = mod['LEAD'], mod['GAP'], mod['TAIL'], mod['OVERLAP']
    out, cur = [], 0.0
    for i, ds in enumerate(tim):
        x, end = lead[i], 0.0
        for d in ds:
            end = x + d
            x += d + gap
        lines = [cap for _, cap in mod['SCENES'][i]]
        out.append({'t': round(cur, 2), 'name': names[i] if i < len(names) else f'{i + 1}장면', 'lines': lines})
        cur += end + tail[i] - overlap
    return out


def mmss(sec):
    sec = int(round(sec))
    return f'{sec // 60}:{sec % 60:02d}'


def esc(s):
    return html.escape(s, quote=True)


HEAD = '''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#EEF1EC">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect x='3' y='7' width='26' height='18' rx='4' fill='%2333302B'/%3E%3Cpath d='M13 11.5v9l8-4.5z' fill='%23FBFCFA'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Do+Hyeon&display=swap">
<link rel="stylesheet" href="{root}style.css">
</head>
<body>
<a class="skip" href="#main">본문으로 건너뛰기</a>
'''


def page_video(v, vids):
    root = '../'
    chap = ''
    if v['scenes']:
        items = '\n'.join(
            f'<li><a class="chapter" href="#t={s["t"]}" data-t="{s["t"]}"><span class="chapter-time">{mmss(s["t"])}</span>'
            f'<span class="chapter-name">{esc(s["name"])}</span></a></li>' for s in v['scenes'])
        script = '\n'.join(
            f'<h3>{esc(s["name"])} <span class="chapter-time">{mmss(s["t"])}</span></h3>\n<p>{"<br>".join(esc(l) for l in s["lines"])}</p>'
            for s in v['scenes'])
        chap = f'''
  <section class="panel" aria-labelledby="h-chapters">
    <h2 id="h-chapters">장면</h2>
    <p class="hint">누르면 그 장면부터 재생돼요.</p>
    <ol class="chapters">
{items}
    </ol>
  </section>
  <details class="panel script">
    <summary>내레이션 전문 보기</summary>
{script}
  </details>'''
    others = [o for o in vids if o['slug'] != v['slug']]
    more = '\n'.join(card(o, '../v/') for o in others)
    return HEAD.format(title=esc(v['title']) + ' · 준호쌤 수업 영상', desc=esc(v['desc']), root=root) + f'''<header class="top">
  <nav class="crumbs" aria-label="위치"><a href="{HOME}">앱 서랍</a> <span aria-hidden="true">›</span> <a href="../">수업 영상</a></nav>
</header>
<main id="main" class="watch">
  <h1>{esc(v['title'])}</h1>
  <p class="meta"><span>{esc(v['audience'])}</span> <span>{mmss(v['duration'])}</span></p>
  <div class="player">
    <video id="video" controls playsinline preload="metadata" poster="../posters/{v['slug']}.jpg" width="1920" height="1080">
      <source src="../videos/{v['slug']}.mp4" type="video/mp4">
      이 브라우저에서는 영상을 재생할 수 없어요. <a href="../videos/{v['slug']}.mp4">영상 파일 내려받기</a>
    </video>
  </div>
  <p class="desc">{esc(v['desc'])}</p>
  <p class="actions"><a class="btn" href="../videos/{v['slug']}.mp4" download="{esc(v['title'])}.mp4">영상 파일 내려받기 ({v['size_mb']:.0f}MB)</a></p>
{chap}
  {('<section aria-labelledby="h-more"><h2 id="h-more">다른 영상</h2><ul class="cards">' + more + '</ul></section>') if others else ''}
</main>
<footer class="foot"><p>모덕초등학교 준호쌤이 만든 수업 영상이에요.</p></footer>
<script src="../watch.js"></script>
</body>
</html>
'''


def card(v, base):
    return f'''
<li><a class="card" href="{base}{v['slug']}.html">
  <span class="thumb"><img src="{'../' if base.startswith('../') else ''}posters/{v['slug']}.jpg" alt="" width="1280" height="720" loading="lazy"><span class="dur">{mmss(v['duration'])}</span></span>
  <span class="card-title">{esc(v['title'])}</span>
  <span class="card-desc">{esc(v['desc'])}</span>
</a></li>'''


def page_index(vids):
    cards = '\n'.join(card(v, 'v/') for v in vids)
    return HEAD.format(title='준호쌤 수업 영상', desc='창의적 체험활동, 계기교육에 쓰는 수업 영상 모음', root='') + f'''<header class="top">
  <nav class="crumbs" aria-label="위치"><a href="{HOME}">앱 서랍</a> <span aria-hidden="true">›</span> <span aria-current="page">수업 영상</span></nav>
</header>
<main id="main" class="list">
  <h1>수업 영상</h1>
  <p class="lede">계기교육과 창의적 체험활동 시간에 틀어 주는 영상이에요. 고르면 큰 화면으로 바로 재생돼요.</p>
  <ul class="cards">
{cards}
  </ul>
</main>
<footer class="foot"><p>모덕초등학교 준호쌤이 만든 수업 영상이에요.</p></footer>
</body>
</html>
'''


def main():
    vids = json.load(open(os.path.join(HERE, 'videos.json'), encoding='utf-8'))
    for d in ('videos', 'posters', 'v'):
        os.makedirs(os.path.join(HERE, d), exist_ok=True)
    for v in vids:
        src = v['src']
        dst = os.path.join(HERE, 'videos', v['slug'] + '.mp4')
        print(v['slug'], '줄이는 중…' if encode(src, dst) else '이미 있음', flush=True)
        v['scenes'] = scenes_from_work(src)
        v['duration'] = probe_duration(dst)
        v['size_mb'] = os.path.getsize(dst) / 1e6
        v.setdefault('added', datetime.date.fromtimestamp(os.path.getmtime(src)).isoformat())
        first = v['scenes'][1]['t'] - 2 if len(v['scenes']) > 1 else min(5, v['duration'] / 3)
        poster(dst, os.path.join(HERE, 'posters', v['slug'] + '.jpg'), max(first, 1))
        print(f"   {mmss(v['duration'])}, {v['size_mb']:.1f}MB (원본 {os.path.getsize(src) / 1e6:.1f}MB), 장면 {len(v['scenes'])}개")
    for v in vids:
        open(os.path.join(HERE, 'v', v['slug'] + '.html'), 'w', encoding='utf-8', newline='\n').write(page_video(v, vids))
    open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8', newline='\n').write(page_index(vids))
    manifest = [{k: v[k] for k in ('slug', 'title', 'desc', 'audience', 'added')} | {
        'url': SITE + 'v/' + v['slug'] + '.html', 'duration': mmss(v['duration'])} for v in vids]
    json.dump(manifest, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('끝: index.html, v/*.html, manifest.json')


if __name__ == '__main__':
    main()
