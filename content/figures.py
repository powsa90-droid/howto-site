"""그림은 전부 치수에서 직접 그린 SVG다. 다른 사이트의 이미지를 쓰지 않는다."""
import math
from .tables import tv_dims, BEDS


def fig(svg, cap, w, h, label):
    return (f'<figure class="fig"><svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}" xmlns="http://www.w3.org/2000/svg">'
            f'{svg}</svg><figcaption>{cap}</figcaption></figure>')


def t(x, y, s, cls="", anchor="middle"):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" class="{cls}">{s}</text>'


def r(x, y, w, h, cls="bx"):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" class="{cls}"/>'


def ln(x1, y1, x2, y2, cls="dim"):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{cls}"/>'


def tv_nested(sizes, W=720, pad=30):
    s = (W - 2 * pad) / tv_dims(max(sizes))[0]
    H = tv_dims(max(sizes))[1] * s + 50
    base = H - 30
    out = [ln(pad - 10, base, W - pad + 10, base, "ground")]
    for k, i in enumerate(sorted(sizes, reverse=True)):
        w, h = tv_dims(i)
        x, y = W / 2 - w * s / 2, base - h * s
        out.append(r(x, y, w * s, h * s, f"bx b{k % 4}"))
        out.append(t(x + 8, y + 18, f"{i}인치 · {w:.0f} × {h:.0f}cm", "lab", "start"))
    return "".join(out), H


def hero():
    g, H = tv_nested((43, 55, 65, 75, 85))
    return fig(g, "같은 축척으로 그린 43·55·65·75·85인치 TV 화면. 인치가 10 늘 때마다 가로는 약 22cm씩 넓어집니다.", 720, round(H), "TV 크기 비교 그림")


def tv():
    g, H = tv_nested((32, 43, 55, 65, 75, 85))
    return fig(g, "16:9 화면을 같은 축척으로 겹쳐 그린 그림. 숫자는 화면만의 가로 × 세로입니다.", 720, round(H), "32인치부터 85인치까지 TV 화면 크기 비교")


def angle():
    W, H = 720, 330
    sx, sy, sw = 110, 40, 500  # 화면(위에서 본 모습)
    out = [r(sx, sy - 8, sw, 8, "bx b0"), t(sx + sw / 2, sy - 16, "위에서 내려다본 TV 화면 (가로 W)", "lab")]
    cx = sx + sw / 2
    for ang, cls, name in ((40, "b1", "시야각 40° · 거리 = W × 1.37"), (30, "b2", "시야각 30° · 거리 = W × 1.87")):
        d = sw / 2 / math.tan(math.radians(ang / 2)) * 0.33
        y = sy + d
        out.append(f'<polygon points="{sx},{sy} {sx + sw},{sy} {cx},{y:.1f}" class="wedge {cls}"/>')
        out.append(f'<circle cx="{cx}" cy="{y:.1f}" r="5" class="dot"/>')
        out.append(t(cx + 14, y + 5, name, "lab", "start"))
    return fig("".join(out), "화면 양 끝과 눈이 이루는 각이 시야각입니다. 가까이 앉을수록 각이 커지고 화면이 시야를 더 많이 채웁니다.", W, H, "TV 시야각 30도와 40도 비교")


def paper():
    # A0 를 반씩 접어 나가는 그림 (가로로 눕힌 A0: 1189 × 841)
    s = 0.52
    x, y, w, h = 20, 20, 1189 * s, 841 * s
    out = [r(x, y, w, h, "bx b3")]
    for k in range(1, 7):
        if w >= h:
            w /= 2
            out.append(r(x, y, w, h, f"bx b{k % 4}"))
            out.append(t(x + w / 2, y + h / 2 + 5, f"A{k}", "lab big" if k < 4 else "lab"))
            x += w
        else:
            h /= 2
            out.append(r(x, y, w, h, f"bx b{k % 4}"))
            out.append(t(x + w / 2, y + h / 2 + 5, f"A{k}", "lab big" if k < 4 else "lab"))
            y += h
    return fig("".join(out), "A0(841 × 1189mm) 한 장을 긴 변 기준으로 반씩 나누면 A1, A2, … 가 됩니다. A4 16장이 A0 한 장입니다.", 660, 480, "A0를 반으로 나눠 A1부터 A6까지 만드는 그림")


def bed():
    s, x, base = 0.9, 20, 215
    out = []
    for k, (name, w) in enumerate(BEDS):
        out.append(r(x, base - 200 * s, w * s, 200 * s, f"bx b{k % 4}"))
        out.append(t(x + w * s / 2, base - 100 * s, name.split(" ")[0], "lab"))
        out.append(t(x + w * s / 2, base + 18, f"{w}cm", "lab"))
        x += w * s + 14
    return fig("".join(out), "길이는 모두 200cm로 같고 폭만 달라집니다. 싱글과 라지킹은 폭이 80cm 차이 납니다.", x + 6, 245, "매트리스 여섯 가지 크기 비교")


def room():
    s = 70
    out = [f'<polygon points="40,30 {40 + 3.2 * s},30 {40 + 3.2 * s},{30 + 4.0 * s} {40 + 4.7 * s},{30 + 4.0 * s} {40 + 4.7 * s},{30 + 5.2 * s} {40 + 3.2 * s},{30 + 5.2 * s} 40,{30 + 5.2 * s}" class="bx b3"/>']
    out.append(r(40, 30, 3.2 * s, 5.2 * s, "bx b0"))
    out.append(r(40 + 3.2 * s, 30 + 4.0 * s, 1.5 * s, 1.2 * s, "bx b1"))
    out.append(t(40 + 1.6 * s, 30 + 2.6 * s, "① 3.2 × 5.2m = 16.64㎡", "lab"))
    out.append(t(40 + 3.95 * s, 30 + 4.65 * s, "② 1.5 × 1.2m", "lab"))
    out.append(t(40 + 3.95 * s, 30 + 4.65 * s + 18, "= 1.80㎡", "lab"))
    out.append(t(40 + 1.6 * s, 22, "3.2m", "lab"))
    out.append(t(40 + 3.95 * s, 30 + 4.0 * s - 8, "1.5m", "lab"))
    return fig("".join(out), "ㄱ자 방은 사각형 두 개로 나눠 각각 구한 뒤 더합니다. 그림의 방은 16.64 + 1.80 = 18.44㎡(약 5.6평)입니다.", 420, 420, "ㄱ자 방을 사각형 두 개로 나눈 그림")


def fit():
    # 옆에서 본 모습: 눕힌 가구를 세울 때 대각선이 천장에 닿는지
    s = 1.0
    c, a = 179, 91  # 냉장고 높이, 깊이(가장 짧은 변 예시)
    ox, oy = 60, 290
    diag = math.hypot(c, a)
    ang = math.atan2(c, a)
    out = [ln(20, oy, 600, oy, "ground"), ln(20, oy - 230, 600, oy - 230, "ground"), t(590, oy - 236, "천장 230cm", "lab", "end")]
    out.append(r(ox + 300, oy - c * s, a * s, c * s, "bx b0"))
    out.append(t(ox + 300 + a / 2, oy - c / 2, "세운 모습", "lab"))
    out.append(t(ox + 300 + a / 2, oy + 18, f"{a}cm", "lab"))
    out.append(t(ox + 300 + a + 8, oy - c / 2, f"{c}cm", "lab", "start"))
    # 세우는 도중: 모서리를 축으로 돌려 대각선이 수직이 된 순간
    rot = 90 - math.degrees(ang)
    out.append(f'<g transform="translate({ox + 120},{oy}) rotate({-rot:.1f})"><rect x="0" y="{-c}" width="{a}" height="{c}" class="bx b1"/><line x1="0" y1="0" x2="{a}" y2="{-c}" class="dim"/></g>')
    out.append(t(ox + 120 + 12, oy - diag - 6, f"대각선 {diag:.0f}cm", "lab", "start"))
    out.append(t(ox + 60, oy + 18, "세우는 도중 가장 높아지는 순간", "lab"))
    return fig("".join(out), "높이 179cm, 깊이 91cm인 가구를 눕혀 들인 뒤 세우면 도중에 대각선 길이(약 201cm)만큼 높아집니다. 천장이 그보다 낮으면 세울 수 없습니다.", 620, 320, "가구를 세울 때 대각선이 천장에 닿는지 보여 주는 그림")


def money():
    s = 3.0
    out, y = [], 16
    for name, w in (("5만 원권 154mm", 154), ("1만 원권 148mm", 148), ("5천 원권 142mm", 142), ("1천 원권 136mm", 136)):
        out.append(r(20, y, w * s, 68 * s * 0.28, "bx b0"))
        out.append(t(28, y + 68 * s * 0.28 / 2 + 5, name, "lab", "start"))
        y += 68 * s * 0.28 + 8
    out.append(r(20, y, 85.6 * s, 54 * s * 0.28, "bx b1"))
    out.append(t(28, y + 54 * s * 0.28 / 2 + 5, "카드 긴 변 85.6mm", "lab", "start"))
    x = 20 + 85.6 * s + 40
    for name, d in (("500원", 26.5), ("100원", 24.0), ("50원", 21.6), ("10원", 18.0)):
        out.append(f'<circle cx="{x + d * s / 2:.1f}" cy="{y + 24:.1f}" r="{d * s / 2:.1f}" class="bx b2"/>')
        out.append(t(x + d * s / 2, y + 28, name, "lab"))
        x += d * s + 8
    for k in range(0, 16):
        out.append(ln(20 + k * 10 * s, y + 70, 20 + k * 10 * s, y + (84 if k % 5 == 0 else 78), "dim"))
        if k % 5 == 0:
            out.append(t(20 + k * 10 * s, y + 100, f"{k}cm", "lab"))
    return fig("".join(out), "지폐는 세로가 모두 68mm이고 가로만 6mm씩 길어집니다. 긴 변 길이를 같은 축척으로 그렸습니다(세로는 줄여 그림).", 720, y + 112, "지폐와 카드, 동전의 길이 비교")


def photo():
    s = 14
    base, out = 300, []
    for k, (name, w, h) in enumerate([("8×10", 20.3, 25.4), ("5×7", 12.7, 17.8), ("4×6", 10.2, 15.2), ("3×5", 8.9, 12.7), ("여권 3.5×4.5", 3.5, 4.5)]):
        y = 20 if k == 0 else 20 + (25.4 - h) * s * 0.8
        out.append(r(20, base + 60 - 25.4 * s * 0.8 + (25.4 - h) * s * 0.8 - 40, w * s * 0.8, h * s * 0.8, f"bx b{k % 4}"))
        out.append(t(20 + w * s * 0.8 - 6, base + 60 - 25.4 * s * 0.8 + (25.4 - h) * s * 0.8 - 40 + 16, name, "lab", "end"))
    return fig("".join(out), "왼쪽 아래 모서리를 맞춰 같은 축척으로 겹친 인화 규격. 4×6이 가장 흔한 기본 크기입니다.", 280, 330, "사진 인화 규격 크기 비교")


def ratio():
    W = 660
    a, b, svc = 84.97, 112.5, 30.0
    s = (W - 40) / (b + svc)
    out = [r(20, 40, a * s, 60, "bx b0"), r(20 + a * s, 40, (b - a) * s, 60, "bx b1"), r(20 + b * s, 40, svc * s, 60, "bx b3")]
    out += [t(20 + a * s / 2, 76, "전용면적 84.97㎡", "lab"), t(20 + a * s + (b - a) * s / 2, 76, "주거공용", "lab"), t(20 + b * s + svc * s / 2, 76, "발코니(서비스)", "lab")]
    out += [ln(20, 120, 20 + b * s, 120), t(20 + b * s / 2, 140, "공급면적 112.5㎡ → 34.0평 (‘34평형’)", "lab"), ln(20, 22, 20 + a * s, 22), t(20 + a * s / 2, 16, "실제로 쓰는 방·거실·주방·욕실 → 25.7평", "lab")]
    return fig("".join(out), "‘34평형’이라는 이름은 전용면적이 아니라 공급면적에서 나옵니다. 발코니는 어느 면적에도 들어가지 않습니다(넓이는 예시).", W, 150, "전용면적과 공급면적, 서비스면적의 관계")


def curtain():
    out = [r(170, 70, 320, 190, "bx b3"), t(330, 170, "창", "lab big"), ln(110, 50, 550, 50, "rail"), t(330, 38, "레일 길이 = 재는 기준", "lab")]
    for x in list(range(110, 200, 15)) + list(range(465, 555, 15)):
        out.append(f'<path d="M{x},50 q7,120 0,236" class="pleat"/>')
    out += [ln(580, 50, 580, 286), t(590, 170, "레일~바닥", "lab", "start"), ln(100, 290, 600, 290, "ground"), t(330, 310, "바닥에서 1~2cm 띄움", "lab")]
    return fig("".join(out), "가로는 창이 아니라 레일 길이를 재고, 세로는 레일에서 바닥까지 잰 뒤 조금 뺍니다.", 700, 320, "커튼 치수를 재는 위치")


FIGS = dict(hero=hero, tv=tv, angle=angle, paper=paper, bed=bed, room=room, fit=fit, money=money, photo=photo, ratio=ratio, curtain=curtain)
