// 검색창 '많이 찾는 검색어'용 공개 목록
// 최근 30일 동안 서로 다른 방문자 3명 이상이 검색했고, 결과가 있는 검색어만 보여 준다(엉뚱한 검색어 노출 방지)
import { ensureSchema, json, kstDay, addDays } from "../../lib/common.js";

export async function onRequestGet({ env }) {
  const cache = { "Cache-Control": "public, max-age=3600" };
  try {
    if (!env.DB) return json({ list: [] }, 200, cache);
    await ensureSchema(env.DB);
    const today = kstDay();
    const r = await env.DB.prepare(
      `SELECT q, COUNT(DISTINCT vid) u FROM searches
       WHERE day BETWEEN ? AND ? AND n > 0 GROUP BY q HAVING u >= 3 ORDER BY u DESC LIMIT 10`
    ).bind(addDays(today, -29), today).all();
    return json({ list: (r.results || []).map(x => x.q) }, 200, cache);
  } catch (e) {
    return json({ list: [] }, 200, cache);
  }
}
