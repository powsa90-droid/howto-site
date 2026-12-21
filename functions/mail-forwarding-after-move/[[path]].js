// 예전 생활 글 삭제: 검색엔진에 영구 삭제(410)를 알린다.
const GONE_HTML = "<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><meta name=\"robots\" content=\"noindex\"><title>삭제된 글 | 생활노트</title></head><body style=\"font-family:sans-serif;max-width:640px;margin:80px auto;padding:0 20px;line-height:1.7\"><h1>삭제된 글입니다</h1><p>생활노트는 책 읽는 노트로 바뀌었습니다. 예전 글은 더 이상 제공하지 않습니다.</p><p><a href=\"/\">서가로 가기</a></p></body></html>";
export function onRequest() {
  return new Response(GONE_HTML, {
    status: 410,
    headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=3600" },
  });
}
