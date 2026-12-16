/* 생활노트 사이트 검색: 자동완성(연관 검색어·바로 가기 글), 검색 결과 페이지, 최근·인기 검색어
   데이터: /search.json (build.py가 만듦) — {posts:[...], words:[[문구, 가중치]], syn:[[비슷한 말...]], pop:[...]} */
(function () {
  'use strict';
  var IDX = null, LOADING = null, POPULAR = null;
  var RKEY = 'sn_recent_q';
  var ICON_Q = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>';
  var ICON_T = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>';

  // ------------------------------------------------------------ 한글 정규화
  var CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ';
  var JUNG = ['ㅏ','ㅐ','ㅑ','ㅒ','ㅓ','ㅔ','ㅕ','ㅖ','ㅗ','ㅗㅏ','ㅗㅐ','ㅗㅣ','ㅛ','ㅜ','ㅜㅓ','ㅜㅔ','ㅜㅣ','ㅠ','ㅡ','ㅡㅣ','ㅣ'];
  var JONG = ['','ㄱ','ㄲ','ㄱㅅ','ㄴ','ㄴㅈ','ㄴㅎ','ㄷ','ㄹ','ㄹㄱ','ㄹㅁ','ㄹㅂ','ㄹㅅ','ㄹㅌ','ㄹㅍ','ㄹㅎ','ㅁ','ㅂ','ㅂㅅ','ㅅ','ㅆ','ㅇ','ㅈ','ㅊ','ㅋ','ㅌ','ㅍ','ㅎ'];
  var COMP = {'ㄳ':'ㄱㅅ','ㄵ':'ㄴㅈ','ㄶ':'ㄴㅎ','ㄺ':'ㄹㄱ','ㄻ':'ㄹㅁ','ㄼ':'ㄹㅂ','ㄽ':'ㄹㅅ','ㄾ':'ㄹㅌ','ㄿ':'ㄹㅍ','ㅀ':'ㄹㅎ','ㅄ':'ㅂㅅ','ㅘ':'ㅗㅏ','ㅙ':'ㅗㅐ','ㅚ':'ㅗㅣ','ㅝ':'ㅜㅓ','ㅞ':'ㅜㅔ','ㅟ':'ㅜㅣ','ㅢ':'ㅡㅣ'};
  var SKIP = /[\s\-_.,·:;!?'"“”‘’()[\]{}~/|<>…]/;

  function norm(s) {           // 소문자 + 띄어쓰기·기호 제거
    s = String(s || '').toLowerCase(); var o = '';
    for (var i = 0; i < s.length; i++) if (!SKIP.test(s[i])) o += s[i];
    return o;
  }
  function jamo(s) {           // 자모 단위로 풀기 (입력 중인 글자도 맞추기 위해)
    var o = '';
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      if (c >= 0xAC00 && c <= 0xD7A3) { c -= 0xAC00; o += CHO[(c / 588) | 0] + JUNG[((c % 588) / 28) | 0] + JONG[c % 28]; }
      else o += COMP[s[i]] || s[i];
    }
    return o;
  }
  function cho(s) {            // 초성만
    var o = '';
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      o += (c >= 0xAC00 && c <= 0xD7A3) ? CHO[((c - 0xAC00) / 588) | 0] : s[i];
    }
    return o;
  }
  var isCho = function (s) { return s.length >= 2 && /^[ㄱ-ㅎ]+$/.test(s); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }

  // 원문에서 정규화된 검색어 위치를 찾아 <mark>로 감싸기
  function ranges(text, terms) {
    var map = [], comp = '', low = String(text).toLowerCase(), out = [];
    for (var i = 0; i < low.length; i++) if (!SKIP.test(low[i])) { comp += low[i]; map.push(i); }
    terms.forEach(function (t) {
      if (!t) return;
      var from = 0, k;
      while ((k = comp.indexOf(t, from)) > -1) { out.push([map[k], map[k + t.length - 1] + 1]); from = k + t.length; }
    });
    out.sort(function (a, b) { return a[0] - b[0]; });
    var m = [];
    out.forEach(function (r) { if (m.length && r[0] <= m[m.length - 1][1]) m[m.length - 1][1] = Math.max(m[m.length - 1][1], r[1]); else m.push(r.slice()); });
    return m;
  }
  function hl(text, terms) {
    text = String(text || ''); var r = ranges(text, terms), o = '', p = 0;
    r.forEach(function (x) { o += esc(text.slice(p, x[0])) + '<mark>' + esc(text.slice(x[0], x[1])) + '</mark>'; p = x[1]; });
    return o + esc(text.slice(p));
  }

  // ------------------------------------------------------------ 데이터
  function load() {
    if (IDX) return Promise.resolve(IDX);
    if (!LOADING) LOADING = fetch('/search.json').then(function (r) { return r.json(); }).then(function (d) {
      if (Array.isArray(d)) d = { posts: d, words: [], syn: [], pop: [] };
      d.posts.forEach(function (p) {
        p.n = { t: norm(p.t), k: norm(p.k), g: norm((p.g || []).join('|')), h: norm((p.h || []).join('|')),
                q: norm((p.q || []).join('|')), c: norm(p.c), d: norm(p.d), x: norm(p.x) };
        p.jx = jamo(p.n.t + '|' + p.n.k + '|' + p.n.g + '|' + p.n.h + '|' + p.n.d);
      });
      d.W = d.words.map(function (w) {
        var n = norm(w[0]), segs = String(w[0]).split(/[,·:]+/).map(norm).filter(Boolean);
        var ws = String(w[0]).split(/[\s,·:]+/).filter(Boolean), starts = [];
        for (var i = 0; i < ws.length; i++) starts.push(norm(ws.slice(i).join('')));
        return { s: w[0], w: w[1], n: n, segs: segs, starts: starts, js: starts.map(jamo), c: cho(n) };
      });
      d.S = (d.syn || []).map(function (g) { return g.map(norm); });
      d.SO = d.syn || [];
      IDX = d; return d;
    }).catch(function () { LOADING = null; return { posts: [], W: [], S: [], pop: [] }; });
    return LOADING;
  }
  function popular() {
    if (POPULAR) return Promise.resolve(POPULAR);
    return Promise.all([load(), fetch('/api/popular-searches').then(function (r) { return r.ok ? r.json() : { list: [] }; }).catch(function () { return { list: [] }; })])
      .then(function (a) {
        var seen = {}, out = [];
        (a[1].list || []).concat(a[0].pop || []).forEach(function (q) { var n = norm(q); if (n && !seen[n] && out.length < 10) { seen[n] = 1; out.push(q); } });
        POPULAR = out; return out;
      });
  }
  function recent() { try { return JSON.parse(localStorage.getItem(RKEY) || '[]'); } catch (e) { return []; } }
  function saveRecent(q) {
    try { var l = recent().filter(function (x) { return norm(x) !== norm(q); }); l.unshift(q); localStorage.setItem(RKEY, JSON.stringify(l.slice(0, 8))); } catch (e) {}
  }
  function delRecent(q) {
    try { localStorage.setItem(RKEY, JSON.stringify(q == null ? [] : recent().filter(function (x) { return x !== q; }))); } catch (e) {}
  }

  // ------------------------------------------------------------ 검색
  function variants(w, d) {    // 비슷한 말까지 넓히기
    var v = [w];
    d.S.forEach(function (g) {
      if (g.some(function (t) { return t === w || (t.length >= 2 && w.indexOf(t) > -1); }))
        g.forEach(function (t) { if (v.indexOf(t) < 0) v.push(t); });
    });
    return v;
  }
  var FW = { k: 12, t: 10, g: 8, h: 6, q: 5, c: 4, d: 3 };
  function scoreWord(p, vs) {
    var best = 0;
    vs.forEach(function (v, i) {
      var s = 0, f;
      for (f in FW) if (p.n[f].indexOf(v) > -1) s = Math.max(s, FW[f]);
      if (!s && p.n.x.indexOf(v) > -1) s = 1 + Math.min(2, p.n.x.split(v).length - 2);
      if (i > 0) s *= v.slice(0, 2) === vs[0].slice(0, 2) ? 0.85 : 0.6;   // 비슷한 말로 찾은 건 조금 낮게
      best = Math.max(best, s);
    });
    return best;
  }
  function search(q, d) {
    var words = q.trim().split(/\s+/).map(norm).filter(Boolean);
    if (!words.length) return { list: [], terms: [], mode: 'none' };
    var whole = norm(q), vlist = words.map(function (w) { return variants(w, d); });
    if (words.length > 1) {                       // '가구 버리기'처럼 여러 단어짜리 비슷한 말
      var pv = variants(whole, d);
      if (pv.length > 1) { words = [whole]; vlist = [pv]; }
    }
    var terms = [].concat.apply([], vlist);
    function run(any) {
      var out = [];
      d.posts.forEach(function (p, i) {
        var sum = 0, hit = 0;
        vlist.forEach(function (vs) { var s = scoreWord(p, vs); if (s) { hit++; sum += s; } });
        if (!(any ? hit : hit === words.length)) return;
        if (words.length > 1 && (p.n.t.indexOf(whole) > -1 || p.n.k.indexOf(whole) > -1)) sum += 15;
        if (p.n.k === whole) sum += 8; else if (p.n.k.indexOf(whole) === 0 || p.n.t.indexOf(whole) === 0) sum += 4;
        out.push({ p: p, s: sum + hit * 2 - i * 0.01 });
      });
      return out.sort(function (a, b) { return b.s - a.s; }).map(function (x) { return x.p; });
    }
    var list = run(false), mode = 'all';
    if (!list.length && words.length > 1) { list = run(true); mode = 'any'; }
    if (!list.length) {                           // 입력 중·초성 검색
      var jq = jamo(whole);
      list = d.posts.filter(function (p) { return isCho(whole) ? cho(p.n.t + p.n.k).indexOf(whole) > -1 : (jq.length >= 3 && p.jx.indexOf(jq) > -1); });
      mode = 'jamo';
    }
    return { list: list, terms: terms, mode: list.length ? mode : 'none' };
  }
  function suggest(q, d, max) {
    var nq = norm(q); if (!nq) return [];
    var jq = jamo(nq), ch = isCho(nq), seen = {}, out = [];
    var pre = function (a) { return a.some(function (x) { return x.indexOf(nq) === 0; }); };
    var jpre = function (a) { return jq.length >= 2 && a.some(function (x) { return x.indexOf(jq) === 0; }); };
    d.W.forEach(function (w) {
      var s = 0;
      if (w.n.indexOf(nq) === 0) s = 100;
      else if (pre(w.starts)) s = 85;                                   // 단어 첫머리
      else if (jpre(w.js)) s = w.js[0].indexOf(jq) === 0 ? 80 : 70;     // 입력 중인 글자(전이 → 전입)
      else if (w.segs.some(function (x) { return x.indexOf(nq) > -1; })) s = 55;   // 단어 중간(신고 → 전입신고)
      else if (ch && w.c.indexOf(nq) > -1) s = 50;                      // 초성
      if (s) out.push({ s: w.s, n: w.n, v: s + w.w - w.n.length * 0.2 });
    });
    d.S.forEach(function (g, i) {                                       // 비슷한 말 → 대표 검색어 추천
      if (nq.length >= 2 && g.some(function (t) { return t.indexOf(nq) === 0 || nq.indexOf(t) === 0; }))
        out.push({ s: d.SO[i][0], n: g[0], v: 75 });
    });
    return out.sort(function (a, b) { return b.v - a.v; }).filter(function (x) {
      if (seen[x.n]) return false; seen[x.n] = 1; return true;
    }).slice(0, max || 8).map(function (x) { return x.s; });
  }
  function lev(a, b) {
    var m = [], i, j;
    for (i = 0; i <= a.length; i++) m[i] = [i];
    for (j = 1; j <= b.length; j++) m[0][j] = j;
    for (i = 1; i <= a.length; i++) for (j = 1; j <= b.length; j++)
      m[i][j] = Math.min(m[i - 1][j] + 1, m[i][j - 1] + 1, m[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    return m[a.length][b.length];
  }
  function didYouMean(q, d) {                    // 오타일 때 비슷한 검색어
    var jq = jamo(norm(q)); if (jq.length < 3) return [];
    var lim = Math.max(2, Math.round(jq.length * 0.3));
    return d.W.map(function (w) {
      var full = w.js[0] || '', dist = Math.min(lev(jq, full), lev(jq, full.slice(0, jq.length)));
      return { s: w.s, v: dist };
    }).filter(function (x) { return x.v <= lim; }).sort(function (a, b) { return a.v - b.v; })
      .filter(function (x, i, a) { return a.findIndex(function (y) { return norm(y.s) === norm(x.s); }) === i; })
      .slice(0, 6).map(function (x) { return x.s; });
  }
  function snippet(p, terms) {
    var x = p.x || '', r = ranges(x, terms);
    if (!r.length) return hl(p.d, terms);
    var st = Math.max(0, r[0][0] - 40), en = Math.min(x.length, st + 130);
    return (st > 0 ? '…' : '') + hl(x.slice(st, en), terms) + (en < x.length ? '…' : '');
  }
  function section(p, terms) {
    var hs = (p.h || []).concat(p.q || []);
    for (var i = 0; i < hs.length; i++) if (ranges(hs[i], terms).length) return hs[i];
    return '';
  }
  var go = function (q) { saveRecent(q); location.href = '/search/?q=' + encodeURIComponent(q); };

  // ------------------------------------------------------------ 자동완성 드롭다운
  function attach(form) {
    var input = form.querySelector('input[name=q]'); if (!input) return;
    input.setAttribute('autocomplete', 'off');
    var inline = form.classList.contains('ac-inline');
    var wrap = document.createElement('div'); wrap.className = 'ac-wrap' + (inline ? ' inline' : '');
    form.parentNode.insertBefore(wrap, form); wrap.appendChild(form);
    var pop = document.createElement('div'); pop.className = 'ac-pop'; pop.hidden = true; pop.setAttribute('role', 'listbox');
    wrap.appendChild(pop);
    var cur = -1, timer;

    function items() { return [].slice.call(pop.querySelectorAll('.ac-item')); }
    function mark(i) { var l = items(); l.forEach(function (x, k) { x.classList.toggle('on', k === i); }); cur = i; if (l[i]) l[i].scrollIntoView({ block: 'nearest' }); }
    function open(html) { pop.innerHTML = html; pop.hidden = !html; cur = -1; }
    function close() { if (!inline) pop.hidden = true; cur = -1; }

    function renderEmpty() {
      var rc = recent();
      popular().then(function (pop) {
        if (norm(input.value)) return;
        var h = '';
        if (rc.length) h += '<div class="ac-sec"><h4>최근 검색어<button type="button" class="ac-clear">전체 삭제</button></h4>' +
          rc.map(function (q) { return '<a class="ac-item" href="/search/?q=' + encodeURIComponent(q) + '" data-q="' + esc(q) + '">' + ICON_T + '<span>' + esc(q) + '</span><button type="button" class="ac-del" data-del="' + esc(q) + '" aria-label="삭제">×</button></a>'; }).join('') + '</div>';
        if (pop.length) h += '<div class="ac-sec"><h4>많이 찾는 검색어</h4><div class="ac-chips">' +
          pop.map(function (q, i) { return '<a href="/search/?q=' + encodeURIComponent(q) + '" data-q="' + esc(q) + '"><b>' + (i + 1) + '</b>' + esc(q) + '</a>'; }).join('') + '</div></div>';
        open(h);
      });
    }
    function render() {
      var q = input.value;
      if (!norm(q)) return renderEmpty();
      load().then(function (d) {
        if (input.value !== q) return;
        var nq = norm(q), sg = suggest(q, d, 7), r = search(q, d), terms = r.terms.concat([nq]), h = '';
        if (sg.length) h += '<div class="ac-sec"><h4>연관 검색어</h4>' + sg.map(function (s) {
          return '<a class="ac-item" href="/search/?q=' + encodeURIComponent(s) + '" data-q="' + esc(s) + '">' + ICON_Q + '<span>' + hl(s, [nq]) + '</span></a>'; }).join('') + '</div>';
        if (r.list.length) h += '<div class="ac-sec"><h4>바로 가기 글</h4>' + r.list.slice(0, 4).map(function (p) {
          return '<a class="ac-item ac-post" href="' + p.u + '"><img src="' + p.i + '" alt="" loading="lazy"><span><strong>' + hl(p.t, terms) + '</strong><small>' + esc(p.c) + ' · ' + esc(p.dt) + '</small></span></a>'; }).join('') + '</div>';
        if (!h) {
          var dm = didYouMean(q, d);
          h = '<p class="ac-empty">"' + esc(q) + '"와 일치하는 글이 아직 없습니다.</p>' + (dm.length ? '<div class="ac-sec"><h4>혹시 이 검색어를 찾으셨나요?</h4><div class="ac-chips">' +
            dm.map(function (s) { return '<a href="/search/?q=' + encodeURIComponent(s) + '" data-q="' + esc(s) + '">' + esc(s) + '</a>'; }).join('') + '</div></div>' : '');
        }
        h += '<a class="ac-all" href="/search/?q=' + encodeURIComponent(q) + '" data-q="' + esc(q) + '">"' + esc(q) + '" 검색 결과 전체 보기 ' + (r.list.length ? '(' + r.list.length + ')' : '') + ' →</a>';
        open(h);
      });
    }

    input.addEventListener('focus', function () { load(); render(); });
    input.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(render, 80); });
    input.addEventListener('keydown', function (e) {
      var l = items();
      if (e.key === 'ArrowDown' && l.length) { e.preventDefault(); mark(cur + 1 >= l.length ? 0 : cur + 1); }
      else if (e.key === 'ArrowUp' && l.length) { e.preventDefault(); mark(cur <= 0 ? l.length - 1 : cur - 1); }
      else if (e.key === 'Enter' && cur > -1 && l[cur]) { e.preventDefault(); l[cur].click(); }
      else if (e.key === 'Escape') { close(); }
    });
    form.addEventListener('submit', function (e) { e.preventDefault(); var q = input.value.trim(); if (q) go(q); else input.focus(); });
    pop.addEventListener('mousedown', function (e) { e.preventDefault(); });   // 클릭할 때 입력창 포커스 유지
    pop.addEventListener('click', function (e) {
      var del = e.target.closest('.ac-del'), clr = e.target.closest('.ac-clear'), a = e.target.closest('a');
      if (del) { e.preventDefault(); e.stopPropagation(); delRecent(del.getAttribute('data-del')); renderEmpty(); return; }
      if (clr) { e.preventDefault(); delRecent(null); renderEmpty(); return; }
      if (a && a.hasAttribute('data-q')) { e.preventDefault(); go(a.getAttribute('data-q')); }
    });
    document.addEventListener('click', function (e) { if (!wrap.contains(e.target)) close(); });
    input.addEventListener('blur', function () { setTimeout(function () { if (document.activeElement !== input) close(); }, 150); });
    return input;
  }

  // ------------------------------------------------------------ 헤더 검색창(오버레이)
  function overlay() {
    var sx = document.getElementById('sx'), btn = document.getElementById('searchBtn');
    if (!sx || !btn) return;
    var input = sx.querySelector('input[name=q]');
    function show() { sx.hidden = false; document.body.classList.add('sx-open'); setTimeout(function () { input.focus(); }, 30); }
    function hide() { sx.hidden = true; document.body.classList.remove('sx-open'); }
    btn.addEventListener('click', function (e) { e.preventDefault(); show(); });
    btn.addEventListener('mouseenter', load);
    [].slice.call(sx.querySelectorAll('[data-close]')).forEach(function (b) { b.addEventListener('click', hide); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !sx.hidden) hide();
      var t = e.target.tagName;
      if (e.key === '/' && sx.hidden && t !== 'INPUT' && t !== 'TEXTAREA') { e.preventDefault(); show(); }
    });
  }

  // ------------------------------------------------------------ 메인 화면 인기 검색어
  function homeChips() {
    var box = document.getElementById('popChips'); if (!box) return;
    popular().then(function (l) {
      if (l.length) box.innerHTML = '<span>많이 찾는 검색어</span>' + l.slice(0, 8).map(function (q) { return '<a href="/search/?q=' + encodeURIComponent(q) + '">' + esc(q) + '</a>'; }).join('');
    });
  }

  // ------------------------------------------------------------ 검색 결과 페이지
  function page() {
    var box = document.getElementById('results'); if (!box) return;
    var qEl = document.getElementById('q'), info = document.getElementById('info'), rel = document.getElementById('rel'), tabs = document.getElementById('tabs');
    var q = (new URLSearchParams(location.search).get('q') || '').trim();
    qEl.value = q;
    load().then(function (d) {
      if (!q) {
        qEl.focus();
        info.textContent = '찾고 싶은 방법을 입력해 보세요. 띄어쓰기가 달라도, 초성(ㅈㅇㅅㄱ)만 넣어도 찾아 드립니다.';
        popular().then(function (l) { rel.innerHTML = l.length ? '<span>많이 찾는 검색어</span>' + l.map(function (s) { return '<a href="/search/?q=' + encodeURIComponent(s) + '">' + esc(s) + '</a>'; }).join('') : ''; });
        list(d.posts.slice(0, 6), [], '최근 글');
        return;
      }
      saveRecent(q);
      var r = search(q, d), nq = norm(q);
      document.title = q + ' 검색 결과 | 생활노트';
      try {
        var b = JSON.stringify({ q: q, n: r.list.length });
        if (!(navigator.sendBeacon && navigator.sendBeacon('/api/search-log', b))) fetch('/api/search-log', { method: 'POST', body: b, keepalive: true });
      } catch (e) {}
      var sg = suggest(q, d, 10).filter(function (s) { return norm(s) !== nq; });
      if (r.list.length) {
        info.innerHTML = '<b>"' + esc(q) + '"</b> 검색 결과 <b>' + r.list.length + '</b>개' +
          (r.mode === 'any' ? ' <small>(모든 단어가 들어간 글이 없어 일부 단어가 맞는 글을 보여 드립니다)</small>' : '');
        if (sg.length) rel.innerHTML = '<span>연관 검색어</span>' + sg.map(function (s) { return '<a href="/search/?q=' + encodeURIComponent(s) + '">' + hl(s, [nq]) + '</a>'; }).join('');
        var cats = {};
        r.list.forEach(function (p) { cats[p.c] = (cats[p.c] || 0) + 1; });
        var names = Object.keys(cats);
        if (names.length > 1) {
          tabs.innerHTML = '<button type="button" class="on" data-c="">전체 ' + r.list.length + '</button>' + names.map(function (c) { return '<button type="button" data-c="' + esc(c) + '">' + esc(c) + ' ' + cats[c] + '</button>'; }).join('');
          tabs.onclick = function (e) {
            var b = e.target.closest('button'); if (!b) return;
            [].slice.call(tabs.children).forEach(function (x) { x.classList.toggle('on', x === b); });
            var c = b.getAttribute('data-c');
            list(r.list.filter(function (p) { return !c || p.c === c; }), r.terms.concat([nq]));
          };
        }
        list(r.list, r.terms.concat([nq]));
      } else {
        var dm = didYouMean(q, d);
        info.innerHTML = '<b>"' + esc(q) + '"</b>에 맞는 글을 찾지 못했습니다.';
        box.innerHTML = '<div class="box sr-none"><p>단어를 짧게 줄이거나(예: "전입신고 온라인 방법" → "전입신고") 비슷한 말로 다시 검색해 보세요.</p>' +
          (dm.length ? '<p class="sr-dym">혹시 이걸 찾으셨나요? ' + dm.map(function (s) { return '<a href="/search/?q=' + encodeURIComponent(s) + '">' + esc(s) + '</a>'; }).join('') + '</p>' : '') +
          '<p class="sr-note">찾으시는 내용을 <a href="/contact/">문의</a>로 남겨 주시면 글로 정리해 보겠습니다.</p></div>';
        var more = document.createElement('div'); box.after(more); more.className = 'sr-more';
        more.innerHTML = '<h2 class="sr-h">최근 올라온 글</h2>';
        var l2 = document.createElement('div'); l2.className = 'sr-list'; more.appendChild(l2);
        l2.innerHTML = d.posts.slice(0, 4).map(function (p) { return row(p, []); }).join('');
      }
    });
    function row(p, terms) {
      var sec = terms.length ? section(p, terms) : '';
      return '<article class="sr"><a class="sr-img" href="' + p.u + '"><img src="' + p.i + '" alt="' + esc(p.k) + '" loading="lazy"></a><div class="sr-body">' +
        '<span class="badge">' + esc(p.c) + '</span><h3><a href="' + p.u + '">' + hl(p.t, terms) + '</a></h3>' +
        (sec ? '<span class="sr-sec">📌 ' + hl(sec, terms) + '</span>' : '') +
        '<p>' + (terms.length ? snippet(p, terms) : esc(p.d)) + '</p><small class="sr-dt">' + esc(p.dt) + '</small></div></article>';
    }
    function list(ps, terms, title) {
      box.innerHTML = (title ? '<h2 class="sr-h">' + esc(title) + '</h2>' : '') + ps.map(function (p) { return row(p, terms); }).join('');
    }
  }

  function init() {
    [].slice.call(document.querySelectorAll('form.ac')).forEach(attach);
    overlay(); homeChips(); page();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
