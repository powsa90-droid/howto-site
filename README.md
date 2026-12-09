# 생활노트

- 글 원본: `data/posts/{slug}.json`, 이미지: `site/images/{slug}/01~16.jpg`
- 빌드: `python3 build.py` → `site/` 전체 재생성
- Cloudflare Pages: 빌드 명령 없음, 출력 폴더 `site`

## 단계별 묶음 구조 (2026-12 개편)
- `data/config.json`의 `categories` 5개가 이사 단계다: contract → report → moving → settle → deposit. 각 항목의 `order`가 단계 페이지와 홈에서 글이 놓이는 순서다.
- 새 글은 글 JSON의 `category`에 단계 slug를 쓰고, 놓일 자리에 맞춰 `order`에 slug를 넣는다. `order`에 없으면 그 단계 맨 뒤에 붙는다.
- 글 아래 '이전 글·다음 글'과 '이 단계에서 이어서 볼 글'은 `order` 순서로 자동 연결된다.
- `situations`: 홈의 '지금 어떤 상황이세요?' 바로가기. `offers`: 단계별 제휴 안내 상자(`{"moving": {"title","desc","url","label"}}`), 비워 두면 나오지 않는다.
- `/checklist/` 이사 날짜 체크리스트의 항목은 build.py의 `CHECKLIST`에 있다. 글의 기한·조건을 고치면 여기 문구도 함께 고친다.
