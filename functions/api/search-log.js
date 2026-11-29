// 사이트 내 검색어 1건 기록: 검색 결과 페이지가 sendBeacon('/api/search-log', {q, n}) 으로 호출
// n = 그 검색어로 찾은 글 수 (0이면 관리자 화면에 '결과 없음'으로 표시 → 새 글 주제 후보)
import { ensureSchema, BOT_RE, kstDay, sha256Hex, isAdmin } from "../../lib/common.js";

export async function onRequestPost({ request, env }) {
  const ok = new Response(null, { status: 204, headers: { "Cache-Control": "no-store" } });
  try {
    if (!env.DB) return ok;
    const ua = request.headers.get("User-Agent") || "";
    if (!ua || BOT_RE.test(ua)) return ok;
    if (await isAdmin(request, env)) return ok;          // 관리자 본인 검색은 세지 않음

    let body = {};
    try { body = JSON.parse(await request.text()); } catch { return ok; }
    const q = String(body.q || "").replace(/\s+/g, " ").trim().toLowerCase().slice(0, 60);
    const n = Math.max(0, Math.min(9999, parseInt(body.n, 10) || 0));
    if (!q || /https?:|www\.|<|>/.test(q)) return ok;

    const now = new Date();
    const day = kstDay(now);
    const ip = request.headers.get("CF-Connecting-IP") || "";
    const vid = (await sha256Hex(`${day}|${ip}|${ua}|${env.ADMIN_PASSWORD || "salt"}`)).slice(0, 16);

    await ensureSchema(env.DB);
    // 같은 사람이 같은 날 같은 검색어를 새로고침하면 한 번만 센다
    const dup = await env.DB.prepare("SELECT 1 FROM searches WHERE day = ? AND vid = ? AND q = ? LIMIT 1").bind(day, vid, q).first();
    if (dup) {
      await env.DB.prepare("UPDATE searches SET n = ? WHERE day = ? AND vid = ? AND q = ?").bind(n, day, vid, q).run();
      return ok;
    }
    await env.DB.prepare("INSERT INTO searches (ts, day, q, n, vid) VALUES (?,?,?,?,?)")
      .bind(now.getTime(), day, q, n, vid).run();
  } catch (e) {
    // 기록 실패가 방문자에게 영향을 주지 않도록 조용히 무시
  }
  return ok;
}
