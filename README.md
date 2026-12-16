# 생활노트 (saenghwal-note.com)

집과 생활의 치수·수량 계산 사이트. 정적 HTML을 `build.py`로 만들어 `site/`에 두고 Cloudflare Pages가 배포한다.

- `content/pages_*.py` 본문(분류별), `content/tables.py` 표 계산, `content/figures.py` SVG 그림, `content/tools.py` 계산기 양식
- `content/assets/tools.js` 계산기, `content/assets/style.css` 스타일
- `content/static.py` 소개·문의·개인정보처리방침·이용약관
- `functions/`, `lib/` 방문 통계 API(변경 없음)

빌드: `python3 build.py` (글자 수·FAQ 수·깨진 내부 링크 검사 포함)
