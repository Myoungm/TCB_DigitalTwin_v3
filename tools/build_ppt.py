"""발표 자료 생성: report/figs, report/shots, verify/results.json → report/TCB_DigitalTwin_v3_발표.pptx
처음 보는 청중도 따라오도록: 배경 지식 3장 → 문제 → 방법 → 결과 → 한계 → 용어 부록.
결과 슬라이드 아래에는 '쉽게 말하면' 띠를 둔다. 발표 원고는 슬라이드 노트에 있다."""
import json, os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, "verify", "results.json"), encoding="utf-8"))
FIG = lambda n: os.path.join(ROOT, "report", "figs", n)
SHOT = lambda n: os.path.join(ROOT, "report", "shots", n)
OUT = os.path.join(ROOT, "report", "TCB_DigitalTwin_v3_발표.pptx")
URL, WEB = "github.com/Myoungm/TCB_DigitalTwin_v3", "myoungm.github.io/TCB_DigitalTwin_v3"

NAVY, INK, MUTE = RGBColor(0x0F, 0x1B, 0x2D), RGBColor(0x1B, 0x23, 0x33), RGBColor(0x5F, 0x6B, 0x7A)
COPPER, BLUE, CARD, WHITE = RGBColor(0xD9, 0x6A, 0x2B), RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF2, 0xF4, 0xF7), RGBColor(255, 255, 255)
ICE, DEEP, PALE, WARM = RGBColor(0xBF, 0xD3, 0xEE), RGBColor(0x1C, 0x2D, 0x47), RGBColor(0xE6, 0xF0, 0xFC), RGBColor(0xFF, 0xF3, 0xE8)
FONT = "맑은 고딕"

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def bg(s, color):
    f = s.background.fill; f.solid(); f.fore_color.rgb = color


def text(s, x, y, w, h, content, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.15):
    """content: str 또는 [(text, {size,color,bold,after})...]. 문단 내 **굵게** 지원"""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame
    tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, m, 0)
    paras = content if isinstance(content, list) else [content]
    for i, para in enumerate(paras):
        t, o = para if isinstance(para, tuple) else (para, {})
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = spacing; p.space_after = Pt(o.get("after", 6))
        for k, part in enumerate(t.split("**")):
            if not part: continue
            r = p.add_run(); r.text = part; f = r.font
            f.name = FONT; f.size = Pt(o.get("size", size)); f.color.rgb = o.get("color", color)
            f.bold = o.get("bold", bold) or (k % 2 == 1)
            rPr = r._r.get_or_add_rPr(); rPr.append(rPr.makeelement(qn("a:ea"), {"typeface": FONT}))
    return tb


def box(s, x, y, w, h, fill=CARD, radius=0.08, line=None):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = radius; sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line: sh.line.color.rgb = line; sh.line.width = Pt(1)
    else: sh.line.fill.background()
    sp = sh._element.spPr; sp.append(sp.makeelement(qn("a:effectLst"), {}))
    return sh


def chip(s, x, y, label, fill=COPPER, w=None, size=12, h=0.34):
    w = w or (0.3 + sum(0.19 if ord(ch) > 0x3000 else 0.105 for ch in label))
    c = box(s, x, y, w, h, fill, radius=0.5)
    tf = c.text_frame
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, m, 0)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = label
    r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = WHITE; r.font.name = FONT
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return c


def pic(s, path, x, y, w=None, h=None, maxw=None, maxh=None):
    """w/h 하나만 주면 비율 유지, maxw+maxh를 주면 상자 안에 맞춰 가운데 배치. 실제 (x, y, w, h)를 돌려준다"""
    im = Image.open(path); ar = im.height / im.width
    if maxw and maxh:
        w = maxw; h = w * ar
        if h > maxh: h = maxh; w = h / ar
        x += (maxw - w) / 2
    elif w and not h: h = w * ar
    elif h and not w: w = h / ar
    s.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    return x, y, w, h


def title(s, t, sub=None, label=None):
    y = 0.5
    if label: chip(s, 0.6, 0.45, label); y = 0.9
    text(s, 0.6, y, 12.1, 0.7, t, 28, INK, True)
    if sub: text(s, 0.6, y + 0.66, 12.1, 0.45, sub, 14.5, MUTE)


def foot(s, dark=False):
    n = len(prs.slides)
    text(s, 0.6, 7.05, 9, 0.3, "TCB Digital Twin v3 · 첨단패키징 기말 대체 과제 · 수치는 모두 디지털 트윈 모의 결과 [모의]", 9.5, ICE if dark else MUTE)
    text(s, 12.2, 7.05, 0.55, 0.3, str(n), 9.5, ICE if dark else MUTE, align=PP_ALIGN.RIGHT)


def easy(s, t):
    """슬라이드 아래 '쉽게 말하면' 띠 (y 6.38~6.88)"""
    box(s, 0.6, 6.38, 12.15, 0.5, WARM, radius=0.25)
    chip(s, 0.72, 6.46, "쉽게 말하면", COPPER, w=1.25, size=11)
    text(s, 2.12, 6.38, 10.5, 0.5, t, 13, INK, anchor=MSO_ANCHOR.MIDDLE)


def stat(s, x, y, w, label, before, after, unit="", big=26, h=1.45):
    box(s, x, y, w, h)
    text(s, x + 0.25, y + 0.16, w - 0.5, 0.35, label, 12.5, MUTE)
    text(s, x + 0.25, y + 0.52, w - 0.5, 0.8, [(f"{before} → **{after}**{unit}", {"size": big, "color": INK})], big)


def notes(s, t): s.notes_slide.notes_text_frame.text = t


def new(dark=False):
    s = prs.slides.add_slide(BLANK); bg(s, NAVY if dark else WHITE); return s


I02, I04, I05, I06, I07, I09 = R["I02_contact"], R["I04_collapse"], R["I05_tc_detach"], R["I06_heater_open"], R["I07_loadcell_break"], R["I09_thermal"]
S = R["S_stack"]; mc = S["align_mc"]; mv2, mv3 = mc["relative(v2)"], mc["global+comp(v3)"]
nd = lambda k: I02[k]["no_die_bond"] / I02[k]["runs"] * 100
th15 = I09["v2"]["300C_15Kps"], I09["v3"]["300C_15Kps"]; th60 = I09["v2"]["300C_60Kps"], I09["v3"]["300C_60Kps"]

# 1 표지 -------------------------------------------------------------
s = new(True)
text(s, 0.8, 1.2, 11, 0.4, "첨단패키징 · 기말고사 대체 과제", 16, ICE)
text(s, 0.8, 1.8, 11.5, 1.2, "단일 다이 TCB 장비를\nHBM 적층 본더로", 46, WHITE, True, spacing=1.05)
text(s, 0.8, 3.75, 11, 0.5, "내 중간 프로토타입(v2)을 적층 공정으로 몰아붙여 결함을 찾고, 고치고, 숫자로 증명한 기록", 18, ICE)
chip(s, 0.8, 4.65, "TCB Digital Twin v3", COPPER, size=14, w=2.6)
text(s, 0.8, 6.2, 6, 0.4, "정명진 (20251325)  ·  2026. 12. 9.", 15, WHITE)
pic(s, SHOT("ui_run_iso_c.png"), 8.4, 4.6, w=4.3)
notes(s, "중간 과제에서 설계한 TCB 장비를, HBM 적층이라는 실제 산업 요구로 확장한 기말 대체 과제입니다. 발표 주제는 한 문장입니다. 내 장비로 HBM을 쌓으면 무엇이 깨지는가.")

# 2 한 장 요약 ----------------------------------------------------------
s = new(True)
text(s, 0.8, 0.75, 11.5, 0.5, "이번 과제의 질문", 16, ICE)
text(s, 0.8, 1.25, 11.8, 1.5, "\"내 v2 장비로 HBM을 쌓으면\n무엇이 깨지는가?\"", 38, WHITE, True, spacing=1.1)
steps = [("1", "가상 장비로 옮김", "중간 CAD 97부품과 v2 제어 프로그램을 그대로 디지털 트윈에"),
         ("2", "일부러 망가뜨림", "센서 고장 · 잡음 · 조건 변경 · 수천 번 반복 실행"),
         ("3", "결함 13건 발견", "안전 5 · 공정 제어 5 · 칩 적층 3"),
         ("4", "고치고 다시 비교", "v3로 수정 → 같은 조건으로 전후 비교, 안 되면 공정 순서를 바꿈")]
for i, (n, h, d) in enumerate(steps):
    x = 0.8 + i * 3.0
    box(s, x, 3.55, 2.75, 2.55, DEEP)
    chip(s, x + 0.25, 3.8, n, COPPER, w=0.42, size=14)
    text(s, x + 0.25, 4.35, 2.3, 0.5, h, 18, WHITE, True)
    text(s, x + 0.25, 4.9, 2.3, 1.1, d, 13, ICE)
text(s, 0.8, 6.35, 11.8, 0.4, "다음 세 장은 처음 보는 분을 위한 배경 지식입니다: TCB가 무엇인지 · 공정 순서 · 좋은 접합과 불량", 13.5, ICE)
foot(s, True)
notes(s, "중간 과제의 장비는 칩 한 장을 붙이는 장비였습니다. HBM은 같은 접합을 8번, 12번 반복합니다. 그래서 v2를 가상 장비로 옮기고, 일부러 망가뜨려 보고, 적층으로 확장했습니다. 찾은 결함은 13건이고, 전부 같은 조건에서 고친 전후를 비교했습니다. 본론에 앞서 배경 지식 세 가지를 짧게 설명드리겠습니다.")

# 3 배경① TCB ----------------------------------------------------------
s = new()
title(s, "배경 ① TCB = 누르면서 데워서 칩을 붙이는 공정", "Thermo-Compression Bonding(열압착 본딩). 칩을 하나씩 집어 기판 위에 놓고 위에서 힘과 열을 준다", label="배경 지식")
pic(s, FIG("concept_tcb.png"), 0.6, 1.95, maxw=7.9, maxh=4.3)
pts = [("칩 아래에는 수천 개의 범프", "구리 기둥 끝에 솔더(납땜 재료)를 얹은 돌기. 이 솔더를 녹여 기판 패드에 붙인다"),
       ("힘과 온도를 정밀하게", "칩 전체를 오븐에 넣는 방식보다 정밀해서, 범프 간격이 좁은 최신 칩과 HBM에 쓰인다"),
       ("장비가 재는 것", "히터 온도(열전대) · 누르는 힘(로드셀) · 높이(엔코더). 칩 아래 온도는 직접 못 잰다")]
for i, (h, d) in enumerate(pts):
    y = 1.95 + i * 1.45
    box(s, 8.75, y, 4.0, 1.3)
    text(s, 8.98, y + 0.14, 3.6, 0.4, h, 15, INK, True)
    text(s, 8.98, y + 0.55, 3.6, 0.75, d, 12, MUTE)
easy(s, "칩 밑의 작은 납땜 돌기를 다리미처럼 눌러 데워 녹여 붙인다. 너무 누르면 옆과 붙고, 덜 데우면 안 붙는다.")
foot(s)
notes(s, "TCB는 칩을 하나씩 집어 기판 위에 놓고, 위에서 누르면서 데워서 칩 밑의 솔더를 녹여 붙이는 공정입니다. 장비는 히터 온도, 누르는 힘, 높이를 잴 수 있지만, 칩 바로 아래의 온도는 직접 잴 수 없습니다. 이 점이 뒤에서 중요해집니다.")

# 4 배경② 공정 순서 ------------------------------------------------------
s = new()
title(s, "배경 ② 장비는 이 여섯 단계를 반복한다", "프로그램은 '지금 어느 단계인지'를 기억하는 상태기계로 동작한다. 영어 이름은 화면과 코드에 쓰이는 이름", label="배경 지식")
pic(s, FIG("concept_steps.png"), 0.6, 1.9, maxw=12.15, maxh=3.55)
cards = [("④에서만 뜨겁다", "솔더가 녹는 구간. 온도·힘·시간이 품질을 결정한다"),
         ("③ 접촉 판정이 중요", "언제 닿았는지 잘못 알면 허공을 누르거나 칩을 짓누른다"),
         ("고장은 어느 단계에서든", "도어 열림, 센서 이탈 등. 그때 장비가 어떻게 반응하는지가 안전이다")]
for i, (h, d) in enumerate(cards):
    x = 0.6 + i * 4.1
    box(s, x, 5.5, 3.9, 0.78, CARD)
    text(s, x + 0.2, 5.56, 3.6, 0.3, h, 13.5, INK, True)
    text(s, x + 0.2, 5.9, 3.6, 0.35, d, 11, MUTE)
easy(s, "집고 → 맞추고 → 내려가서 → 누르며 데우고 → 식히고 → 놓는다. 이번 과제는 이 과정이 잘못될 때를 시험했다.")
foot(s)
notes(s, "장비는 집고, 위치를 맞추고, 내려가서 닿는 순간을 찾고, 누르면서 데우고, 식히고, 놓는 여섯 단계를 반복합니다. 솔더가 녹는 건 네 번째 단계뿐이고, 세 번째 단계에서 닿는 순간을 잘못 판단하면 문제가 생깁니다. 이번 과제는 각 단계에서 무언가 잘못됐을 때 장비가 어떻게 반응하는지를 시험했습니다.")

# 5 배경③ 판정 ----------------------------------------------------------
s = new()
title(s, "배경 ③ 좋은 접합과 불량은 '얼마나 눌렸나'로 가른다", "붕괴율 = 처음 솔더 높이에서 얼마나 낮아졌는지. 목표 50 %, 85 % 이상이면 브리지", label="배경 지식")
pic(s, FIG("concept_joint.png"), 0.6, 1.9, maxw=12.15, maxh=3.5)
m = [("TAL", "솔더가 녹아 있던 시간. 짧으면 덜 젖고, 길면 IMC가 두꺼워진다"),
     ("IMC", "솔더와 구리가 반응한 단단한 층. 두꺼우면 잘 깨진다(기준 3 μm)"),
     ("정렬 오차", "칩이 옆으로 어긋난 거리. 허용 ±1 μm")]
for i, (h, d) in enumerate(m):
    x = 0.6 + i * 4.1
    box(s, x, 5.5, 3.9, 0.78, CARD)
    text(s, x + 0.2, 5.56, 3.6, 0.3, h, 13.5, INK, True)
    text(s, x + 0.2, 5.9, 3.6, 0.35, d, 11, MUTE)
easy(s, "초록(양호)이 목표다. 너무 누르면 빨강(브리지, 단락), 덜 녹이면 주황(미접합). 뒤의 그래프도 이 기준으로 읽으면 된다.")
foot(s)
notes(s, "접합 품질은 솔더가 얼마나 눌렸는지로 판단합니다. 적당히 눌리면 양호, 너무 눌리면 옆 범프와 이어져 단락되는 브리지, 덜 녹으면 붙지 않는 미접합입니다. 이 밖에 녹아 있던 시간, 금속간 화합물 두께, 정렬 오차도 함께 봅니다.")

# 6 출발점 v2 ----------------------------------------------------------
s = new()
title(s, "출발점: 중간 과제의 TCB 장비 (v2)", "플렉셔 하중 경로 · AlN 펄스 히터 · 광학 정렬 · PID/PI 제어 · 상태기계 시뮬레이터")
pic(s, SHOT("ui_run_iso_c.png"), 0.6, 1.85, w=7.2)
lims = [("정상 시나리오만 검증", "고장·잡음·센서 이상에서의 거동을 본 적이 없다"),
        ("칩 한 장만", "HBM처럼 같은 공정을 반복하면 어떻게 되는지 모른다"),
        ("참값에 기댄 판단", "실제 장비가 잴 수 없는 칩 아래 온도를 제어에 썼다")]
text(s, 8.1, 1.85, 4.7, 0.4, "중간 발표 때 스스로 밝힌 한계", 15, MUTE, True)
for i, (h, d) in enumerate(lims):
    y = 2.35 + i * 1.3
    box(s, 8.1, y, 4.65, 1.12)
    text(s, 8.35, y + 0.15, 4.2, 0.4, h, 17, INK, True)
    text(s, 8.35, y + 0.57, 4.2, 0.5, d, 13, MUTE)
easy(s, "중간 장비는 '잘 될 때'만 확인했다. 기말에서는 같은 장비를 가상으로 옮겨 '잘못될 때'와 '여러 장 쌓을 때'를 시험했다.")
foot(s)
notes(s, "왼쪽이 중간 과제에서 만든 장비를 그대로 옮긴 3D 모델입니다. 중간 발표에서 제가 밝힌 한계는 세 가지였습니다. 정상 시나리오만 검증했고, 칩 한 장만 다뤘고, 일부 판단이 실제로는 측정할 수 없는 참값에 기대고 있었습니다. 기말은 이 세 가지를 정면으로 다룹니다.")

# 7 왜 적층 -----------------------------------------------------------
s = new()
title(s, "왜 '적층'으로 가는가", "한 장을 잘 붙이는 장비 → 여러 장을 반복해서 쌓아도 망가지지 않는 장비")
bx, by = 0.9, 2.05
box(s, bx, by + 3.6, 4.6, 0.35, RGBColor(0x5A, 0x7D, 0x4A), radius=0.1)
for i in range(8):
    y = by + 3.6 - (i + 1) * 0.42
    box(s, bx + 0.5, y, 3.6, 0.26, RGBColor(0x3A, 0x4A, 0x63), radius=0.12)
    for k in range(6): box(s, bx + 0.75 + k * 0.58, y + 0.27, 0.22, 0.13, COPPER, radius=0.3)
text(s, bx, by - 0.3, 4.6, 0.35, "HBM: 메모리 칩 8~12장을 수직으로 쌓는다", 13, MUTE, align=PP_ALIGN.CENTER)
cards = [("칩렛 기술 강의 p13~14, p23", "HBM은 칩을 수직으로 쌓아 대역폭을 얻는다. 접합 횟수 = 쌓는 층 수"),
         ("과제 안내 p11", "고도화 방향으로 HBM TC 본딩 · 하이브리드 본딩 · 디지털 트윈을 직접 제시"),
         ("그래서 질문이 바뀐다", "\"한 번 잘 붙는가?\"가 아니라 \"N번 반복해도 아래층이 버티는가?\"")]
for i, (h, d) in enumerate(cards):
    y = 1.85 + i * 1.47
    box(s, 6.3, y, 6.45, 1.3)
    text(s, 6.6, y + 0.2, 5.9, 0.4, h, 16, COPPER if i < 2 else INK, True)
    text(s, 6.6, y + 0.65, 5.9, 0.6, d, 14, INK)
easy(s, "AI 반도체의 메모리(HBM)는 칩을 아파트처럼 쌓는다. 같은 접합을 층 수만큼 반복하면, 한 장일 때 없던 문제가 생긴다.")
foot(s)
notes(s, "칩렛 강의에서 HBM은 칩을 수직으로 쌓아 대역폭을 얻는다고 배웠고, 과제 안내 11쪽은 고도화 방향으로 HBM TC 본딩을 직접 제시합니다. 적층에서는 질문이 바뀝니다. 한 번 잘 붙는가가 아니라, N번 반복해도 아래층이 버티는가입니다.")

# 8 설계 철학 ----------------------------------------------------------
s = new()
title(s, "설계 철학: 개선을 '증명할 수 있게' 만든다")
ph = [("같은 장비, 다른 두뇌", "장비 모델(열·힘·솔더·센서)은 v2와 v3가 완전히 같다. 바뀌는 것은 제어 프로그램뿐. 개선은 스위치 7개로 나눠 하나씩 켜서 효과를 따로 잰다."),
      ("제어기는 센서값만 본다", "칩 아래 온도는 실제로 못 잰다 → 잴 수 있는 값과 모델로 추정(관측기). 시뮬레이터만 아는 참값은 불량 판정에만 쓴다."),
      ("실패를 먼저 설계한다", "도어·냉각수·열전대 이탈/단선·히터 단선·로드셀 단선·잡음·비상정지를 운전 중 언제든 주입. 고장에 대한 반응이 곧 시험 항목."),
      ("숫자에는 출처를 붙인다", "[모의] 시뮬레이션 · [계산] 중간 해석값 · [가정] 문헌 기반 · [목표] 설계 목표. 난수 시드를 고정해 같은 입력이면 같은 결과.")]
for i, (h, d) in enumerate(ph):
    x = 0.6 + (i % 2) * 6.15; y = 1.55 + (i // 2) * 2.4
    box(s, x, y, 5.95, 2.2)
    chip(s, x + 0.3, y + 0.28, f"0{i + 1}", BLUE, w=0.55)
    text(s, x + 1.0, y + 0.25, 4.7, 0.45, h, 19, INK, True)
    text(s, x + 0.3, y + 0.85, 5.35, 1.3, d, 14, INK)
easy(s, "같은 시험지(같은 장비·같은 잡음)를 v2와 v3에게 풀게 했다. 점수 차이는 오직 제어 프로그램 차이에서 나온다.")
foot(s)
notes(s, "좋아졌다고 말하려면 증명할 수 있어야 합니다. 그래서 네 가지 원칙을 세웠습니다. 장비 모델은 v2와 v3가 완전히 같고 제어 프로그램만 다릅니다. 제어기는 실제 장비처럼 센서값만 봅니다. 고장을 일부러 넣는 기능을 장비의 일부로 만들었습니다. 그리고 모든 숫자에 출처 표기를 붙였습니다.")

# 9 시스템 구성 ---------------------------------------------------------
s = new()
title(s, "시스템 구성: 중간 CAD가 그대로 움직이는 웹 디지털 트윈", f"설치 없이 index.html 하나로 실행 · {WEB}")
pic(s, FIG("concept_arch.png"), 0.6, 1.8, maxw=8.0, maxh=3.2)
pic(s, SHOT("ui_run_gang_c.png"), 0.6, 5.0, maxw=2.9, maxh=1.33)
text(s, 3.65, 5.1, 4.9, 1.2, [("**실제 화면**  중간 CAD 97부품이 공정에 맞춰 움직이고, 아래 그래프와 오른쪽 판정이 실시간으로 바뀐다", {"size": 12.5})])
flow = [("중간 CAD → 웹 3D", "97부품을 삼각형 메시로 변환·압축 (15만 삼각형)"),
        ("engine.js", "장비 모델 + v2/v3 제어기 + 상태기계 + 판정, 1 ms 간격"),
        ("웹 화면 (4개 탭)", "운전 · v2/v3 비교 · 공정 윈도우 · 불량 아틀라스"),
        ("verify/issues.js", "결함별 v2/v3 비교 · 반복 실행 → results.json")]
for i, (h, d) in enumerate(flow):
    y = 1.8 + i * 1.12
    box(s, 8.85, y, 3.9, 0.98)
    text(s, 9.08, y + 0.12, 3.5, 0.35, h, 14.5, BLUE, True)
    text(s, 9.08, y + 0.48, 3.5, 0.5, d, 11.5, INK)
easy(s, "화면에서 보는 결과와 보고서의 숫자가 같은 엔진 코드에서 나온다. 그래서 시연과 보고서가 어긋나지 않는다.")
foot(s)
notes(s, "가운데가 가상 장비 모델이고, 제어기는 센서값만 보고 명령을 냅니다. 고장은 장비 모델과 센서에 넣습니다. 이 엔진 하나를 웹 화면과 검증 스크립트가 함께 씁니다. 그래서 화면에서 보는 결과와 보고서의 숫자가 같은 코드에서 나옵니다.")

# 10 결과 한눈에 ----------------------------------------------------------
s = new()
title(s, "결과 한눈에: v2 → v3", "같은 장비 모델 · 같은 난수 시드에서 제어 프로그램만 바꾼 비교 [모의]")
st_ = [("기본 조건 솔더 붕괴율", f"{I04['v2'][0]:.0f}", f"{I04['v3'][0]:.0f}", " %", "옆 범프와 붙던 것이 적당히만 눌림"),
       ("잡음 때문에 빈손으로 접합 (200회)", f"{nd('emi_high/v2'):.1f}", f"{nd('emi_high/v3'):.0f}", " %", "다이 없이 '완료'하던 일이 사라짐"),
       ("열전대가 빠졌을 때 히터 최고", f"{I05['v2']['true_heater_max_C']:.0f}", f"{I05['v3']['true_heater_max_C']:.0f}", " °C", "온도계가 빠져도 폭주하지 않음"),
       ("로드셀이 끊겼을 때 실제 힘", f"{I07['v2']['true_force_max_N']:.0f}", f"{I07['v3']['true_force_max_N']:.0f}", " N", "힘 센서가 죽어도 칩을 안 깨뜨림"),
       ("4단 적층 정렬 오차 (50회)", f"{mv2['mean_worst_um']}", f"{mv3['mean_worst_um']}", " μm", "층마다 쌓이던 어긋남이 사라짐"),
       ("4단 적층 1층 붕괴율", f"{S['v2_seq']['joints'][0]['collapse']}", f"{S['v3_gang']['joints'][0]['collapse']}", " %", "공정 순서를 바꿔 모든 층 양호")]
for i, (l, a, b, u, e) in enumerate(st_):
    x = 0.6 + (i % 3) * 4.1; y = 1.75 + (i // 3) * 2.05
    stat(s, x, y, 3.9, l, a, b, u)
    text(s, x + 0.25, y + 1.5, 3.6, 0.35, e, 11.5, BLUE)
text(s, 0.6, 5.85, 12, 0.4, "발견 13건: 안전 5 · 센싱/제어 5 · 적층 3   +   개발 중 실제 버그 6건 (GitHub 커밋 이력으로 확인 가능)", 14, INK)
easy(s, "왼쪽 숫자가 중간(v2), 굵은 오른쪽 숫자가 기말(v3)이다. 여섯 가지 모두 같은 조건에서 비교했다.")
foot(s)
notes(s, "결과부터 보여드리겠습니다. 너무 눌려 브리지를 만들던 솔더가 100에서 61퍼센트로, 잡음 때문에 빈손으로 접합하던 비율이 85.5에서 0으로, 열전대가 빠지면 421도까지 폭주하던 히터가 298도에서 멈춥니다. 적층에서는 정렬 오차가 2.25에서 0.21마이크로미터로, 1층 붕괴는 100에서 30퍼센트로 줄었습니다.")

# 11 안전 ---------------------------------------------------------------
s = new()
title(s, "센서가 죽으면, 그 센서를 쓰는 안전장치도 함께 죽는다", label="I-05 · I-06 · I-07")
pic(s, FIG("fig_I05_tc.png"), 0.6, 1.5, maxw=6.6, maxh=3.15)
text(s, 0.6, 4.72, 6.6, 0.5, "그래프 읽는 법: 점선 = 제어기가 보는 온도, 실선 = 실제 히터 온도. 주황(v2)은 실제 온도가 421 °C까지 치솟는다", 11, MUTE)
pic(s, FIG("fig_safety_detect.png"), 7.4, 1.5, maxw=5.35, maxh=2.2)
box(s, 7.4, 3.8, 5.35, 2.45)
text(s, 7.62, 3.95, 4.95, 2.2, [
    ("**열전대 이탈** v2는 측정 온도가 떨어지자 '식었다'고 보고 최대 가열 → 실제 421 °C, 경보 없음. v3: 전력으로 예측한 온도와 25 K 넘게 어긋나면 0.55 s에 차단", {"size": 12.5}),
    (f"**로드셀 단선** 55 N 과하중 인터록은 측정된 힘을 본다 → 함께 무력화, 실제 {I07['v2']['true_force_max_N']:.0f} N. v3: 위치로 감시(탐색 깊이 제한) → {I07['v3']['true_force_max_N']:.0f} N", {"size": 12.5})])
easy(s, "온도계가 빠지면 v2는 '추워졌다'며 불을 최대로 올렸다. v3는 '이 전력이면 이 온도여야 한다'와 비교해 바로 끈다.")
foot(s)
notes(s, "가장 위험했던 결함입니다. 열전대가 히터에서 떨어지면 v2는 온도가 떨어졌다고 착각하고 출력을 최대로 올립니다. 실제 히터는 421도까지 갔고 경보는 없었습니다. v3는 투입 전력으로 예측한 온도와 비교해 0.55초 만에 차단합니다. 로드셀이 끊기면 과하중 인터록도 함께 무력화돼 실제 힘이 514뉴턴까지 갑니다. 그래서 위치라는 다른 물리량으로 감시를 이중화했습니다.")

# 12 공정 제어 ----------------------------------------------------------
s = new()
title(s, "잡음 한 번, 하중 한 번이 불량을 만든다", label="I-02 · I-04")
pic(s, FIG("fig_I02_contact.png"), 0.6, 1.5, maxw=5.95, maxh=2.95)
pic(s, FIG("fig_I04_collapse.png"), 6.8, 1.5, maxw=5.95, maxh=2.95)
box(s, 0.6, 4.55, 5.95, 1.72)
text(s, 0.82, 4.68, 5.5, 1.5, [("**빈 툴 본딩 (I-02)** 막대가 높을수록 나쁨", {"size": 13, "color": MUTE}),
                              ("v2는 샘플 1개로 '닿았다'고 판단하고 진공을 확인하지 않았다. **5개 평균 + 연속 3회 + 진공 확인**으로 0 %. 이 필터 하나만 켜도 0 % → 원인 특정", {"size": 12.5})])
box(s, 6.8, 4.55, 5.95, 1.72)
text(s, 7.02, 4.68, 5.5, 1.5, [("**과붕괴 (I-04)** 세로축 = 솔더 높이, 빨간 선 아래 = 브리지", {"size": 13, "color": MUTE}),
                              ("녹은 솔더는 힘을 못 버티는데 v2는 계속 20 N. **녹으면 6 N → 목표 높이에서 고정**. 단, 330 °C·50 N에서는 v3도 93 % → 레시피 상한으로 관리", {"size": 12.5})])
easy(s, "센서의 순간 잡음 하나에 속아 허공에서 칩을 집었고, 녹은 솔더를 계속 눌러 납작하게 만들었다. 둘 다 '확인'을 더해 고쳤다.")
foot(s)
notes(s, "로드셀 잡음 한 번에 v2는 허공에서 진공을 켰고, 평상시에도 21퍼센트가 다이 없이 본딩을 끝냈습니다. 필터 하나로 0이 됩니다. 오른쪽은 강의 62쪽의 브리지 불량입니다. 솔더가 녹은 뒤에도 같은 힘을 거니 끝까지 눌립니다. v3는 녹은 것을 감지하면 힘을 낮추고 목표 높이에서 멈춥니다. 고온 고하중 조합에서는 여전히 넘는다는 것도 그대로 보고합니다.")

# 13 I-09 --------------------------------------------------------------
s = new()
title(s, "검증 스크립트가 v3 자신의 결함을 잡았다", "피드포워드 + 안티와인드업이면 충분하다고 생각했지만, 빠른 승온 요청에서는 v2보다 나아지지 않았다", label="I-09")
pic(s, FIG("fig_I09_thermal.png"), 0.6, 2.15, maxw=7.4, maxh=3.65)
text(s, 0.6, 5.85, 7.4, 0.4, "그래프 읽는 법: 점선 = 목표 온도, 실선 = 실제 온도. 주황(v2)은 점선만 혼자 앞서 달아난다", 11, MUTE)
text(s, 8.4, 2.15, 4.4, 0.4, "원인 두 가지", 16, MUTE, True)
text(s, 8.4, 2.6, 4.4, 1.4, [("① 목표가 히터 한계(약 25 K/s)를 모른다", {"size": 14}), ("② 열전대가 0.3 s 늦어, 데우는 동안 쌓인 오차가 나중에 넘친다", {"size": 14})])
text(s, 8.4, 3.85, 4.4, 0.4, "수정", 16, MUTE, True)
text(s, 8.4, 4.25, 4.4, 0.5, "**기준 거버너**(낼 수 있는 속도까지만 목표를 올림) + **지연 보상**", 13)
stat(s, 8.4, 4.85, 2.1, "넘침 15 K/s", f"{th15[0]['overshoot_C']:.1f}", f"{th15[1]['overshoot_C']:.2f}", "°C", big=18, h=1.4)
stat(s, 10.65, 4.85, 2.1, "60 K/s 최대 오차", f"{th60[0]['sp_meas_gap_max_C']:.0f}", f"{th60[1]['sp_meas_gap_max_C']:.1f}", "°C", big=18, h=1.4)
easy(s, "할 수 없는 속도로 데우라고 하면 목표만 앞서 나간다. 내가 만든 v3도 처음엔 틀렸고, 자동 검증이 그걸 찾아냈다.")
foot(s)
notes(s, "제가 만든 v3도 처음엔 틀렸습니다. 히터가 낼 수 있는 속도보다 빠르게 데우라고 하면 목표값이 실제를 버리고 달아납니다. 검증 스크립트를 처음 돌렸을 때 이걸 발견했고, 출력 여유만큼만 목표를 올리는 기준 거버너와 열전대 지연 보상을 넣었습니다. 넘침은 3.6도에서 0.02도가 됐습니다.")

# 14 S-01 --------------------------------------------------------------
s = new()
title(s, "적층의 벽: 아래층은 위층을 붙일 때마다 다시 녹는다", "단일 칩 문제를 모두 고친 v3도 1층은 브리지 → 장비가 아니라 공정 구조의 문제 → 공정 순서를 바꿨다", label="S-01")
pic(s, FIG("concept_hbm.png"), 0.6, 2.05, maxw=12.15, maxh=4.25)
easy(s, f"층마다 녹이면 1층은 네 번 녹아 납작(88 %). 가접 후 한 번만 녹이면 모든 층 30 %, 8단 시간도 {S['v3_seq_8']['time_s']} → {S['v3_gang_8']['time_s']} s.")
foot(s)
notes(s, "적층으로 가면 새로운 벽이 나옵니다. 가운데 표를 보시면, 위층을 녹이는 열이 아래로 내려가 1층은 네 번 녹고, 그때마다 힘을 받아 결국 붕괴 88퍼센트, 브리지가 됩니다. v3의 높이 고정은 지금 붙이는 층만 지키기 때문에 제어로는 못 풉니다. 그래서 공정 전략을 바꿨습니다. 오른쪽처럼 층마다 녹는점 아래에서 자리만 잡아 두고, 다 쌓은 뒤 한 번에 녹입니다. 모든 층이 30퍼센트로 균일해졌고, 8단에서는 시간도 줄었습니다.")

# 15 S-02 --------------------------------------------------------------
s = new()
title(s, "중간에서 계산한 1.36 μm가 기말의 결함으로 돌아왔다", label="S-02")
pic(s, FIG("concept_align.png"), 0.6, 1.5, maxw=6.9, maxh=2.5)
pic(s, FIG("fig_S02_align.png"), 0.6, 4.05, maxw=6.9, maxh=2.25)
box(s, 7.8, 1.55, 4.95, 2.25)
text(s, 8.05, 1.72, 4.5, 2.0, [("**원인**", {"size": 15, "color": COPPER}), ("누를 때 헤드가 옆으로 밀리는 양 = 중간 rev B 해석값 **1.36 μm @ 50 N** [계산]. 바로 아래 칩을 기준으로 맞추면 층마다 더해져 8단이면 4.8 μm", {"size": 13})])
box(s, 7.8, 3.95, 4.95, 2.3, PALE)
text(s, 8.05, 4.12, 4.5, 2.1, [("**수정**", {"size": 15, "color": BLUE}), ("모든 층이 기판의 기준 마크를 보고 정렬 + 밀릴 양을 미리 반대로 보정", {"size": 13}),
                              (f"50번 반복, 4단 최악층 {mv2['mean_worst_um']} → **{mv3['mean_worst_um']} μm**, 불합격 {mv2['exceed_1um']} → **{mv3['exceed_1um']}**/50", {"size": 13})])
easy(s, "앞 사람 어깨만 보고 줄을 서면 줄이 점점 휜다. 모두가 바닥의 선을 보고 서게 바꿨다.")
foot(s)
notes(s, "제가 가장 의미 있다고 생각하는 결과입니다. 중간 과제에서 구조 해석으로 계산한 헤드 밀림 1.36마이크로미터가, 적층에서는 층마다 쌓여 8단이면 4.8마이크로미터가 됩니다. 앞 사람만 보고 줄을 서면 줄이 휘는 것과 같습니다. 모든 층이 기판의 기준 마크를 보게 하고 밀림을 미리 보정해, 50번 중 50번 불합격이 0번이 됐습니다.")

# 16 UI ----------------------------------------------------------------
s = new()
title(s, "장비 고도화: 운전 · 비교 · 공정 윈도우 · 불량 아틀라스", "경보마다 원인·조치 표시, RESET → 원점 복귀, CSV 기록, 주소창으로 시나리오 재현")
shots = [("ui_run_seq_mid_c.png", "① 장비 운전 — v2 4단 순차, 모든 층 브리지"), ("ui_compare_c.png", "② v2 vs v3 같은 시드 비교"),
         ("ui_window_c.png", "③ 공정 윈도우: 초록 = 안전하게 쓸 수 있는 온도·힘"), ("ui_atlas_c.png", "④ 불량 아틀라스 — 강의 불량 ↔ 재현 버튼")]
for i, (f, cap) in enumerate(shots):
    x = 0.6 + (i % 2) * 6.2; y = 1.65 + (i // 2) * 2.45
    _, _, w, h = pic(s, SHOT(f), x, y, maxw=6.0, maxh=2.0)
    text(s, x, y + 2.03, 6.0, 0.3, cap, 11.5, MUTE)
foot(s)
notes(s, "고도화된 장비 화면입니다. 운전 탭에서는 중간 CAD가 공정에 맞춰 움직이고, 고장을 넣으면 원인과 조치가 바로 뜹니다. 비교 탭은 같은 시드로 v2와 v3를 나란히 돌립니다. 공정 윈도우 탭은 온도와 힘 108개 조합을 모두 실행해 지도를 그리고, 초록이 안전하게 쓸 수 있는 영역입니다. 불량 아틀라스는 강의의 불량 유형을 버튼 하나로 재현합니다.")

# 17 개발 과정 ---------------------------------------------------------
s = new()
title(s, "과정의 증거: 개발 중 실제로 부딪힌 문제와 커밋 이력")
dev = [("D-01", "중간 CAD를 웹으로 옮기기 실패", "라이브러리에 3D 표시 클래스 없음 → 빈 껍데기로 대체, 형상 변환만 사용"),
       ("D-02", "v3 힘 제어가 495 N까지 누름", "필터 기억값이 탐색 단계에서만 갱신 → 매 순간 갱신으로 구조 변경"),
       ("D-03", "적층 마지막 층이 두 번 그려짐", "'접합됨' 표시가 남음 → 조건 수정"),
       ("D-04", "숨은 탭의 그림 오류", "보이지 않는 캔버스 폭 0 → 보일 때 다시 그림"),
       ("D-05", "덜 녹은 칩을 '칩 없음'으로 오판정", "공정 윈도우 지도의 회색 열에서 발견 → 가열 시점 기준으로 판정"),
       ("D-06", "3D에서 칩이 척 안에 파묻히고 떠 보임", "엔진·CAD 높이 기준 16 mm 차이 → 표시 보정 (시연 중 발견)")]
for i, (k, h, d) in enumerate(dev):
    y = 1.5 + i * 0.8
    box(s, 0.6, y, 7.4, 0.7)
    chip(s, 0.78, y + 0.18, k, COPPER, w=0.75, size=11)
    text(s, 1.72, y + 0.06, 6.15, 0.32, h, 14, INK, True)
    text(s, 1.72, y + 0.38, 6.15, 0.32, d, 11.5, MUTE)
box(s, 8.25, 1.5, 4.5, 4.7, DEEP)
text(s, 8.5, 1.68, 4.0, 0.4, "git log (발췌, 실제 순서)", 13, ICE, True)
logs = ["feat(cad) 중간 CAD → 웹 메시", "feat(engine) v3 엔진, 개선 항목 스위치화", "feat(stack) HBM N단 적층 모드", "feat(ui) 웹 디지털 트윈",
        "fix(thermal) 기준 거버너 + 지연 보상", "test(verify) 정량 검증 스위트", "fix(eval) 칩 없음 오판정", "docs(report) 기술 보고서",
        "fix(video) 영상 화질 개선", "fix(scene) 3D 높이 기준 보정"]
text(s, 8.5, 2.15, 4.0, 4.0, [(l, {"size": 11.5, "color": WHITE, "after": 3}) for l in logs])
easy(s, "보고서용 시험만 한 게 아니다. 만들면서 실제로 넘어진 6번도 숨기지 않고 기록했고, GitHub에 순서대로 남아 있다.")
foot(s)
notes(s, "보고서에 쓴 문제만 있었던 게 아닙니다. 개발 중에 실제로 부딪힌 버그도 기록했습니다. 특히 필터를 넣었더니 오히려 힘이 495뉴턴까지 폭주한 D-02는, 신호 처리를 넣을 때 언제 갱신되는지까지 설계해야 한다는 교훈을 줬습니다. D-06은 시연 화면을 본 사람이 발견했습니다. 모든 과정은 GitHub 커밋 이력에 실제 순서대로 남아 있습니다.")

# 18 한계 ---------------------------------------------------------------
s = new()
title(s, "정직하게: 이 트윈이 말할 수 없는 것")
lim = [("실측 검증 없음", "v2→v3의 상대 비교는 의미 있지만, 절대값을 실제 장비 성능으로 읽으면 안 된다. IMC·자기정렬·젖음 값은 [가정]."),
       ("재현 못한 불량", "휨(워피지)에 의한 오픈과 칩 크랙은 현재 모델에서 나타나지 않는다 → 휨 모델이 다음 과제."),
       ("고친 뒤에도 남은 문제", "냉각 중 TAL 미제어(I-03), 고온·고하중 과붕괴(I-04), 열팽창 보정은 척 150 °C 근처에서만 유효(I-10)."),
       ("범위 밖", "하이브리드 본딩(솔더 없이 구리끼리)은 평탄도·표면 활성화가 핵심이라 다른 모델이 필요하다. IMC는 이 모델에서 전략 차이 없음(S-03).")]
for i, (h, d) in enumerate(lim):
    y = 1.5 + i * 1.18
    box(s, 0.6, y, 12.15, 1.02)
    text(s, 0.9, y + 0.12, 3.0, 0.8, h, 17, INK, True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 3.9, y + 0.12, 8.6, 0.8, d, 14, INK, anchor=MSO_ANCHOR.MIDDLE)
easy(s, "가상 장비 안에서의 '전과 후' 비교다. 실제 장비 성능을 보장하는 숫자는 아니며, 못 한 것도 그대로 적었다.")
foot(s)
notes(s, "한계도 분명히 말씀드리겠습니다. 실측 데이터는 없고, v2 대비 v3의 상대적 개선만 의미가 있습니다. 휨과 크랙은 재현하지 못했고, 고친 뒤에도 남은 문제와 하이브리드 본딩처럼 범위 밖인 것도 있습니다. 이걸 숨기지 않는 것도 설계의 일부라고 생각했습니다.")

# 19 결론 ---------------------------------------------------------------
s = new(True)
text(s, 0.8, 0.8, 11, 0.5, "배운 것", 16, ICE)
text(s, 0.8, 1.35, 11.8, 1.2, "장비를 아무리 잘 제어해도,\n공정 구조가 만드는 문제는 공정 전략을 바꿔야 풀린다", 32, WHITE, True, spacing=1.1)
text(s, 0.8, 3.05, 11.8, 0.5, "설계 계산은 끝나는 것이 아니라 다음 설계의 입력이 된다 — 중간의 1.36 μm처럼", 21, ICE)
text(s, 0.8, 3.6, 11.8, 0.5, "센서가 고장 나면 그 센서를 쓰는 안전장치도 함께 죽는다 — 다른 물리량으로 겹쳐 감시한다", 21, ICE)
box(s, 0.8, 4.65, 11.75, 1.65, DEEP)
text(s, 1.1, 4.85, 11.2, 1.35, [("**직접 해 보기**  웹 주소 접속 → 프리셋 'HBM 4단 · 순차 TCB'를 v2로 실행 → 고장 주입 → v3로 전환 → '가접+일괄 리플로우'", {"size": 15, "color": WHITE}),
                              (f"{WEB}   ·   {URL}", {"size": 14, "color": ICE})])
foot(s, True)
notes(s, "정리하겠습니다. 첫째, 장비를 아무리 잘 제어해도 공정 구조가 만드는 문제는 공정 전략을 바꿔야 풀립니다. 둘째, 중간에 계산한 숫자가 기말의 결함 원인으로 돌아왔듯, 설계 계산은 다음 설계의 입력입니다. 셋째, 센서가 고장 나면 그 센서를 쓰는 안전장치도 함께 죽습니다. 웹 주소로 누구나 직접 돌려 볼 수 있습니다. 이제 트윈으로 직접 보여드리겠습니다.")

# 20 부록 용어 -----------------------------------------------------------
s = new()
title(s, "부록: 용어 한 장", "발표에 나온 용어를 쉬운 말로")
terms = [("다이 · 범프 · 솔더", "반도체 칩 · 칩 아래 접합 돌기 · 녹여 붙이는 납땜 재료(SnAg, 221 °C)"),
         ("TCB", "누르면서 데워 칩을 하나씩 붙이는 공정"),
         ("붕괴율 · 브리지", "솔더가 눌린 비율 · 너무 눌려 옆과 이어진 단락(85 % 이상)"),
         ("미접합 · TAL · IMC", "덜 녹아 안 붙음 · 녹아 있던 시간 · 솔더-구리 반응층"),
         ("HBM · 적층", "메모리 칩 8~12장을 쌓은 메모리 · 칩을 위로 쌓는 것"),
         ("가접 · 일괄 리플로우", "녹는점 아래로 자리만 잡기 · 다 쌓고 한 번에 녹이기"),
         ("디지털 트윈 · 플랜트", "컴퓨터 속 가상 장비 · 제어 대상(장비 자체)의 모델"),
         ("v2 · v3 · 시드", "중간 제어 프로그램 · 기말 제어 프로그램 · 난수 출발값(같으면 같은 잡음)"),
         ("열전대 · 로드셀 · 엔코더", "온도 센서 · 힘 센서 · 위치 센서"),
         ("인터록 · 타당성 검사", "위험하면 강제로 멈추는 장치 · 센서 값이 말이 되는지 모델과 비교"),
         ("관측기 · 기준 거버너", "못 재는 값을 추정하는 계산 · 목표를 장비가 낼 수 있는 속도로 제한"),
         ("피듀셜 · 자기정렬", "정렬 기준 마크 · 녹은 솔더가 칩을 패드 중심으로 끌어당기는 현상")]
for i, (k, d) in enumerate(terms):
    x = 0.6 + (i % 2) * 6.15; y = 1.6 + (i // 2) * 0.88
    box(s, x, y, 5.95, 0.76)
    text(s, x + 0.22, y + 0.08, 5.5, 0.3, k, 13.5, BLUE, True)
    text(s, x + 0.22, y + 0.4, 5.5, 0.35, d, 11.5, INK)
foot(s)
notes(s, "발표에 나온 용어를 한 장으로 정리했습니다. 질문 시간에 참고해 주세요.")

prs.save(OUT); print("saved", OUT, len(prs.slides), "slides")
