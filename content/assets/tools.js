/* 생활노트 계산기. 각 함수는 입력값 v 를 받아 [라벨, 값, 강조?] 줄의 배열을 돌려준다. */
(function () {
  var PY = 400 / 121; // 1평 = 400/121 ㎡
  function f(n, d) { if (!isFinite(n)) return '-'; return n.toLocaleString('ko-KR', { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function up(n) { return Math.ceil(n - 1e-9); }
  var BEDS = [['싱글', 100], ['슈퍼싱글', 110], ['더블', 140], ['퀸', 150], ['킹', 160], ['라지킹', 180]];
  var PRINTS = [['3×5', 3.5, 5], ['4×6', 4, 6], ['5×7', 5, 7], ['8×10', 8, 10], ['A4', 8.27, 11.69], ['A3', 11.69, 16.54]];
  var UNITS = { don: [3.75, 'g'], nyang: [37.5, 'g'], geun600: [600, 'g'], geun400: [400, 'g'], gwan: [3750, 'g'],
    hop: [180, 'ml'], doe: [1800, 'ml'], mal: [18000, 'ml'], chi: [100 / 33, 'cm'], ja: [1000 / 33, 'cm'], gan: [6000 / 33, 'cm'],
    ma: [91.44, 'cm'], ri: [39272.7, 'cm'], py: [PY, 'm2'], danbo: [300 * PY, 'm2'], jeongbo: [3000 * PY, 'm2'] };

  var CALC = {
    pyeong: function (v) {
      return v.d === 'm2'
        ? [['평', f(v.v / PY, 2) + '평', 1], ['계산', f(v.v, 2) + '㎡ ÷ 3.3058']]
        : [['제곱미터', f(v.v * PY, 2) + '㎡', 1], ['계산', f(v.v, 2) + '평 × 3.3058']];
    },
    ratio: function (v) {
      return [['전용률', f(v.a / v.b * 100, 1) + '%', 1], ['전용면적', f(v.a / PY, 1) + '평'], ['공급면적(흔히 부르는 평수)', f(v.b / PY, 1) + '평'], ['공용으로 빠지는 넓이', f(v.b - v.a, 2) + '㎡']];
    },
    room: function (v) {
      var a = v.w1 * v.l1 + v.w2 * v.l2 + v.w3 * v.l3;
      return [['넓이', f(a, 2) + '㎡', 1], ['평으로', f(a / PY, 2) + '평'], ['사각형별', [v.w1 * v.l1, v.w2 * v.l2, v.w3 * v.l3].filter(function (x) { return x > 0; }).map(function (x) { return f(x, 2); }).join(' + ') + ' ㎡']];
    },
    wallpaper: function (v) {
      var wall = Math.max(0, 2 * (v.w + v.l) * v.h - v.o), ceil = v.c === '1' ? v.w * v.l : 0;
      var need = (wall + ceil) * (1 + v.loss / 100), roll = parseFloat(v.k);
      return [['필요한 롤 수', up(need / roll) + '롤', 1], ['벽 넓이(문·창 제외)', f(wall, 1) + '㎡'], ['천장 넓이', f(ceil, 1) + '㎡'], ['여유를 더한 넓이', f(need, 1) + '㎡'], ['1롤로 바르는 넓이', f(roll, 1) + '㎡']];
    },
    paint: function (v) {
      var l = v.a / v.c * v.n * (1 + v.loss / 100);
      return [['필요한 페인트', f(l, 1) + 'L', 1], ['4L 통으로', up(l / 4) + '통'], ['계산', f(v.a, 1) + '㎡ ÷ ' + f(v.c, 1) + ' × ' + f(v.n, 0) + '회 × ' + f(1 + v.loss / 100, 2)]];
    },
    tile: function (v) {
      var a = v.w * v.l, t = v.tw * v.tl / 1e6, n = up(a / t * (1 + v.loss / 100));
      var rows = [['필요한 타일', f(n, 0) + '장', 1], ['붙일 넓이', f(a, 2) + '㎡'], ['여유 없이 딱 맞는 수', f(a / t, 1) + '장'], ['1㎡에 들어가는 수', f(1 / t, 1) + '장']];
      if (v.box > 0) rows.splice(1, 0, ['상자로', up(n / v.box) + '상자 (' + up(n / v.box) * v.box + '장)']);
      return rows;
    },
    curtain: function (v) {
      var total = v.r * parseFloat(v.f), n = parseInt(v.n, 10);
      return [['커튼 한 장의 가로', f(total / n, 0) + 'cm × ' + n + '장', 1], ['커튼 세로(길이)', f(v.h - v.gap, 0) + 'cm', 1], ['원단 가로 합계', f(total, 0) + 'cm']];
    },
    fit: function (v) {
      var s = [v.a, v.b, v.c].sort(function (x, y) { return x - y; });
      var lo = Math.min(v.dw, v.dh) - v.m, hi = Math.max(v.dw, v.dh) - v.m, ok = s[0] <= lo && s[1] <= hi;
      return [['판정', ok ? '통과합니다' : '그대로는 통과하지 못합니다', 1],
        ['문으로 들어가는 단면', f(s[0], 0) + ' × ' + f(s[1], 0) + 'cm (가장 긴 ' + f(s[2], 0) + 'cm 변이 앞뒤 방향)'],
        ['쓸 수 있는 문 크기', f(lo, 0) + ' × ' + f(hi, 0) + 'cm (여유 ' + f(v.m, 0) + 'cm 제외)'],
        ['부족하거나 남는 폭', f(lo - s[0], 0) + 'cm'],
        ['눕혔다가 세울 때 필요한 천장 높이', f(Math.sqrt(v.c * v.c + Math.min(v.a, v.b) * Math.min(v.a, v.b)), 0) + 'cm 이상 (높이 ' + f(v.c, 0) + 'cm 기준)']];
    },
    bed: function (v) {
      return BEDS.map(function (b) {
        var side = v.w - b[1], foot = v.l - 200, t;
        if (side < 0 || foot < 0) t = '들어가지 않음';
        else if (foot < v.p) t = '들어가지만 발치 통로가 ' + f(foot, 0) + 'cm뿐';
        else if (side >= 2 * v.p) t = '양쪽 통로 가능 (한쪽 ' + f(side / 2, 0) + 'cm씩)';
        else if (side >= v.p) t = '한쪽 벽에 붙이면 가능 (통로 ' + f(side, 0) + 'cm)';
        else t = '놓을 수는 있지만 옆 통로가 ' + f(side, 0) + 'cm뿐';
        return [b[0] + ' ' + b[1] + '×200', t];
      });
    },
    tv: function (v) {
      var r = v.r.split(':'), a = +r[0], b = +r[1], k = v.i * 2.54 / Math.sqrt(a * a + b * b);
      return [['화면 가로', f(a * k, 1) + 'cm', 1], ['화면 세로', f(b * k, 1) + 'cm', 1], ['대각선', f(v.i * 2.54, 1) + 'cm'], ['화면 넓이', f(a * k * b * k / 1e4, 2) + '㎡']];
    },
    tvdist: function (v) {
      var w = v.i * 2.54 * 16 / Math.sqrt(337) / 100, d30 = w / 2 / Math.tan(Math.PI / 12), d40 = w / 2 / Math.tan(Math.PI / 9);
      var pix = w / parseFloat(v.px) / Math.tan(Math.PI / 180 / 60);
      var k = 16 / Math.sqrt(337) * 0.0254, i30 = 2 * v.d * Math.tan(Math.PI / 12) / k, i40 = 2 * v.d * Math.tan(Math.PI / 9) / k;
      return [[f(v.i, 0) + '인치 권장 거리', f(d40, 1) + ' ~ ' + f(d30, 1) + 'm', 1], ['화소가 구분되지 않기 시작하는 거리', f(pix, 1) + 'm'],
        [f(v.d, 1) + 'm 거리에 맞는 크기', f(i30, 0) + ' ~ ' + f(i40, 0) + '인치', 1], ['지금 조합의 시야각', f(2 * Math.atan(w / 2 / v.d) * 180 / Math.PI, 0) + '°']];
    },
    ppi: function (v) {
      var p = Math.sqrt(v.w * v.w + v.h * v.h) / v.i;
      return [['화소 밀도', f(p, 1) + ' PPI', 1], ['화소 간격', f(25.4 / p, 3) + 'mm'], ['화면 크기', f(v.w / p * 2.54, 1) + ' × ' + f(v.h / p * 2.54, 1) + 'cm'], ['화소가 구분되지 않는 거리', f(25.4 / p / Math.tan(Math.PI / 180 / 60) / 10, 0) + 'cm 이상']];
    },
    photo: function (v) {
      var L = Math.max(v.w, v.h), S = Math.min(v.w, v.h);
      var fit = function (dpi) { var ok = PRINTS.filter(function (p) { return S >= p[1] * dpi && L >= p[2] * dpi; }); return ok.length ? ok[ok.length - 1][0] + ' 까지' : '3×5도 부족'; };
      return [['화소 수', f(v.w * v.h / 1e6, 1) + '백만 화소'], ['300dpi로 뽑는 최대 크기', f(L / 300 * 2.54, 1) + ' × ' + f(S / 300 * 2.54, 1) + 'cm', 1], ['200dpi로 뽑는 최대 크기', f(L / 200 * 2.54, 1) + ' × ' + f(S / 200 * 2.54, 1) + 'cm'], ['선명한 인화 규격(300dpi)', fit(300)], ['무난한 인화 규격(200dpi)', fit(200)]];
    },
    units: function (v) {
      var u = UNITS[v.u], x = v.v * u[0];
      if (u[1] === 'g') return [['무게', f(x, 2) + 'g', 1], ['kg으로', f(x / 1000, 4) + 'kg'], ['계산', f(v.v, 2) + ' × ' + f(u[0], 2) + 'g']];
      if (u[1] === 'ml') return [['부피', f(x, 0) + 'ml', 1], ['L로', f(x / 1000, 2) + 'L']];
      if (u[1] === 'cm') return [['길이', f(x, 1) + 'cm', 1], ['m로', f(x / 100, 3) + 'm']];
      return [['넓이', f(x, 2) + '㎡', 1], ['평으로', f(x / PY, 1) + '평']];
    },
    cook: function (v) {
      var ml = v.v * parseFloat(v.u);
      return [['부피', f(ml, 0) + 'ml', 1], ['대략의 무게', '약 ' + f(ml * parseFloat(v.m), 0) + 'g', 1], ['큰술로', f(ml / 15, 1) + '큰술'], ['계량컵(200ml)으로', f(ml / 200, 2) + '컵']];
    },
    inch: function (v) {
      var ti = v.cm / 2.54, ft = Math.floor(ti / 12), cm2 = (v.ft * 12 + v['in']) * 2.54;
      return [[f(v.cm, 1) + 'cm는', ft + '피트 ' + f(ti - ft * 12, 1) + '인치 (' + f(ti, 1) + '인치)', 1], [f(v.ft, 0) + '피트 ' + f(v['in'], 1) + '인치는', f(cm2, 1) + 'cm', 1]];
    }
  };
  window.SN_CALC = CALC;

  function run(box) {
    var v = {}, bad = false;
    box.querySelectorAll('input,select').forEach(function (el) {
      if (el.tagName === 'SELECT') v[el.name] = el.value;
      else { var n = parseFloat(el.value); if (!isFinite(n) || n < 0) { bad = true; n = 0; } v[el.name] = n; }
    });
    var out = box.querySelector('.out'), rows;
    try { rows = CALC[box.dataset.tool](v); } catch (e) { rows = [['오류', '입력값을 확인해 주세요']]; }
    out.innerHTML = '';
    if (bad) rows = [['입력 확인', '0 이상의 숫자를 넣어 주세요']];
    rows.forEach(function (r) {
      var dt = document.createElement('dt'), dd = document.createElement('dd');
      dt.textContent = r[0]; dd.textContent = r[1]; if (r[2]) dd.className = 'em';
      out.appendChild(dt); out.appendChild(dd);
    });
  }
  document.querySelectorAll('.tool').forEach(function (box) {
    box.addEventListener('input', function () { run(box); });
    box.addEventListener('change', function () { run(box); });
    run(box);
  });
})();
