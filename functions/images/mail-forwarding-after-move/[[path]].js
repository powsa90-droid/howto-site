// 삭제된 예전 글의 이미지도 함께 내린다.
export function onRequest() {
  return new Response("Gone", { status: 410, headers: { "Cache-Control": "public, max-age=3600" } });
}
