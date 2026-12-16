"""계산기 입력 양식. 계산 자체는 assets/tools.js 의 CALC[name] 이 한다."""
import html

# 필드: ("id", "라벨", "단위", 기본값)  /  선택: ("id", "라벨", [(값, 글자), ...], 기본값)
TOOLS = {
    "pyeong": dict(title="평 ↔ ㎡ 계산기", inputs="넓이, 단위", outputs="㎡와 평",
        fields=[("v", "넓이", "", 84)], selects=[("d", "입력한 단위", [("m2", "㎡ → 평"), ("py", "평 → ㎡")], "m2")]),
    "ratio": dict(title="전용률 계산기", inputs="전용면적, 공급면적(㎡)", outputs="전용률, 각 면적의 평수",
        fields=[("a", "전용면적", "㎡", 84.97), ("b", "공급면적", "㎡", 112.5)], selects=[]),
    "room": dict(title="방 넓이 계산기", inputs="사각형 최대 3개의 가로·세로(m)", outputs="합계 ㎡와 평",
        fields=[("w1", "① 가로", "m", 3.2), ("l1", "① 세로", "m", 4.0), ("w2", "② 가로", "m", 1.5), ("l2", "② 세로", "m", 1.2), ("w3", "③ 가로", "m", 0), ("l3", "③ 세로", "m", 0)], selects=[]),
    "wallpaper": dict(title="도배지 롤 수 계산기", inputs="방 가로·세로·높이, 문과 창 넓이, 벽지 종류", outputs="바를 넓이, 필요한 롤 수",
        fields=[("w", "방 가로", "m", 3.0), ("l", "방 세로", "m", 4.0), ("h", "천장 높이", "m", 2.3), ("o", "문·창 넓이 합", "㎡", 3.5), ("loss", "여유(손실)", "%", 10)],
        selects=[("k", "벽지 종류", [("6.625", "소폭 합지 (53cm × 12.5m)"), ("16.5075", "광폭 합지 (93cm × 17.75m)"), ("16.536", "실크 (106cm × 15.6m)")], "16.536"), ("c", "천장", [("1", "천장도 바름"), ("0", "벽만 바름")], "1")]),
    "paint": dict(title="페인트 필요량 계산기", inputs="칠할 넓이, 1L로 칠하는 넓이, 칠 횟수", outputs="필요한 페인트 L",
        fields=[("a", "칠할 넓이", "㎡", 30), ("c", "1L로 칠하는 넓이(제품 표기)", "㎡/L", 7), ("n", "칠 횟수", "회", 2), ("loss", "여유", "%", 10)], selects=[]),
    "tile": dict(title="타일 수량 계산기", inputs="바닥·벽 가로세로, 타일 크기, 여유율", outputs="필요한 타일 장수",
        fields=[("w", "붙일 면 가로", "m", 1.8), ("l", "붙일 면 세로", "m", 2.4), ("tw", "타일 가로", "mm", 300), ("tl", "타일 세로", "mm", 600), ("loss", "여유(재단 손실)", "%", 10), ("box", "한 상자 장수(모르면 0)", "장", 8)], selects=[]),
    "curtain": dict(title="커튼 크기 계산기", inputs="레일 길이, 레일에서 바닥까지 높이, 주름 배수", outputs="커튼 가로와 세로",
        fields=[("r", "레일(봉) 길이", "cm", 300), ("h", "레일에서 바닥까지", "cm", 230), ("gap", "바닥에서 띄울 높이", "cm", 1)],
        selects=[("f", "주름", [("1.5", "민자·형상기억 (1.5배)"), ("2", "나비주름 (2배)"), ("2.5", "풍성한 속커튼 (2.5배)")], "1.5"), ("n", "장 수", [("2", "양쪽 2장"), ("1", "한쪽 1장")], "2")]),
    "fit": dict(title="문 통과 계산기", inputs="가구의 가로·깊이·높이, 문 폭과 높이", outputs="통과 여부, 세울 때 필요한 천장 높이",
        fields=[("a", "가구 가로", "cm", 200), ("b", "가구 깊이", "cm", 95), ("c", "가구 높이", "cm", 85), ("dw", "문 폭(열린 안쪽)", "cm", 88), ("dh", "문 높이", "cm", 205), ("m", "여유", "cm", 2)], selects=[]),
    "bed": dict(title="침대 배치 계산기", inputs="방 가로·세로, 남길 통로 폭", outputs="규격별 배치 가능 여부",
        fields=[("w", "방 가로(침대 머리 쪽 벽)", "cm", 270), ("l", "방 세로", "cm", 300), ("p", "남길 통로 폭", "cm", 60)], selects=[]),
    "tv": dict(title="TV·모니터 크기 계산기", inputs="대각선 인치, 화면 비율", outputs="화면 가로·세로 cm",
        fields=[("i", "대각선", "인치", 65)], selects=[("r", "화면 비율", [("16:9", "16:9 (TV·대부분의 모니터)"), ("21:9", "21:9 (울트라와이드)"), ("16:10", "16:10 (노트북)"), ("4:3", "4:3 (옛 화면·태블릿)")], "16:9")]),
    "tvdist": dict(title="TV 시청 거리 계산기", inputs="TV 인치 또는 소파까지 거리, 해상도", outputs="권장 거리 범위, 거리에 맞는 인치",
        fields=[("i", "TV 크기", "인치", 65), ("d", "화면에서 눈까지 거리", "m", 3.0)], selects=[("px", "해상도", [("1920", "풀HD (1920×1080)"), ("3840", "4K UHD (3840×2160)"), ("7680", "8K (7680×4320)")], "3840")]),
    "ppi": dict(title="화소 밀도(PPI) 계산기", inputs="대각선 인치, 가로·세로 해상도", outputs="PPI, 화소 간격, 화면 크기",
        fields=[("i", "대각선", "인치", 27), ("w", "가로 해상도", "px", 2560), ("h", "세로 해상도", "px", 1440)], selects=[]),
    "photo": dict(title="사진 인화 크기 계산기", inputs="사진의 가로·세로 화소 수", outputs="선명하게 뽑을 수 있는 최대 크기",
        fields=[("w", "가로", "px", 4032), ("h", "세로", "px", 3024)], selects=[]),
    "units": dict(title="전통 단위 계산기", inputs="값, 단위", outputs="g·ml·cm·㎡ 환산값",
        fields=[("v", "값", "", 1)], selects=[("u", "단위", [("don", "돈 (귀금속)"), ("nyang", "냥"), ("geun600", "근 (고기 600g)"), ("geun400", "근 (채소·과일 400g)"), ("gwan", "관"), ("hop", "홉"), ("doe", "되"), ("mal", "말"), ("chi", "치"), ("ja", "자"), ("gan", "간"), ("ma", "마 (원단)"), ("ri", "리"), ("py", "평"), ("danbo", "단보"), ("jeongbo", "정보")], "don")]),
    "cook": dict(title="요리 계량 계산기", inputs="양, 계량 도구, 재료", outputs="ml와 대략의 g",
        fields=[("v", "양", "", 2)], selects=[("u", "계량 도구", [("15", "큰술 (15ml)"), ("5", "작은술 (5ml)"), ("200", "계량컵 (200ml)"), ("240", "미국식 컵 (240ml)"), ("180", "밥솥 컵 (180ml)")], "15"),
                 ("m", "재료", [("1", "물"), ("1.17", "간장"), ("0.92", "식용유"), ("0.85", "설탕"), ("1.2", "고운 소금"), ("0.55", "밀가루"), ("1.4", "꿀·물엿"), ("0.83", "쌀")], "1.17")]),
    "inch": dict(title="인치·피트 ↔ cm 계산기", inputs="cm 또는 피트·인치", outputs="서로 바꾼 값",
        fields=[("cm", "cm로 입력", "cm", 175), ("ft", "피트", "ft", 5), ("in", "인치", "in", 10)], selects=[]),
}


def render(name):
    t = TOOLS[name]
    f = "".join(
        f'<label><span>{html.escape(lab)}</span><span class="inp"><input type="number" inputmode="decimal" step="any" name="{i}" value="{d}">{f"<em>{html.escape(u)}</em>" if u else ""}</span></label>'
        for i, lab, u, d in t["fields"])
    s = "".join(
        f'<label><span>{html.escape(lab)}</span><select name="{i}">' + "".join(f'<option value="{v}"{" selected" if v == d else ""}>{html.escape(x)}</option>' for v, x in opts) + "</select></label>"
        for i, lab, opts, d in t["selects"])
    return f"""<section class="tool" data-tool="{name}" aria-label="{html.escape(t['title'])}">
<h2>{html.escape(t['title'])}</h2>
<form onsubmit="return false">{f}{s}</form>
<dl class="out" aria-live="polite"></dl>
<p class="tool-note">숫자를 바꾸면 바로 다시 계산합니다. 입력한 값은 이 기기 밖으로 나가지 않습니다.</p>
</section>"""
