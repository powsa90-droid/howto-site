# 생활노트 · 책 읽는 노트 (saenghwal-note.com)

책 한 권을 읽고 남기는 독서 노트 사이트. `build.py`가 `reviews/`를 읽어 `site/`를 만들고 Cloudflare Pages가 배포한다.

## 노트 한 편 올리기
1. `reviews/<영문-소문자-하이픈>/` 폴더를 만든다. 폴더 이름이 글 주소가 된다.
2. 그 안에 사진(`cover.jpg` 표지, `toc.jpg` 목차, `page1.jpg` 본문 등)과 `review.md`를 넣는다.
3. `review.md`는 `reviews/example-note/review.md`를 복사해 고친다. `draft: true` 줄을 지워야 공개된다.
4. `python3 build.py` 후 push.

category: self(자기계발) economy(경제·경영) humanities(인문·교양) essay(에세이) novel(소설) science(과학·기술) family(육아·가정) etc
빌드는 본문 1,500자 미만, 사진 3장 미만을 경고한다. `python3 build.py --drafts`는 초안까지 넣어 미리 본다(커밋 전에는 옵션 없이 다시 빌드).
