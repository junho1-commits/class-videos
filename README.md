# 준호쌤 수업 영상

계기교육·창의적 체험활동 시간에 쓰는 영상 모음입니다. https://junho1-commits.github.io/class-videos/

## 새 영상 넣는 법
1. `videos.json`에 한 덩어리를 더 적습니다 (`slug`는 영어 소문자와 `-`만, `src`는 원본 mp4 경로).
2. `python build.py` — 영상을 웹용으로 줄이고, 표지와 페이지를 만듭니다.
   원본 옆에 `_작업/script.py`, `timings.json`이 있으면 장면 목록과 내레이션 전문도 만듭니다.
3. 올립니다: `git add -A && git commit -m "영상 추가" && git push`
4. 앱 서랍 홈페이지에도 보이게 하려면 홈페이지를 다시 만듭니다 (`manifest.json`을 읽음).

ffmpeg가 필요합니다. 영상 한 편은 100MB를 넘으면 GitHub에 올라가지 않습니다.
