"""발표 자료 생성: report/figs, report/shots, verify/results.json → report/TCB_DigitalTwin_v3_발표.pptx"""
import json, os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, "verify", "results.json"), encoding="utf-8"))
FIG = lambda n: os.path.join(ROOT, "report", "figs", n)
SHOT = lambda n: os.path.join(ROOT, "report", "shots", n)
OUT = os.path.join(ROOT, "report", "TCB_DigitalTwin_v3_발표.pptx")

NAVY, INK, MUTE = RGBColor(0x0F, 0x1B, 0x2D), RGBColor(0x1B, 0x23, 0x33), RGBColor(0x5F, 0x6B, 0x7A)
COPPER, BLUE, CARD, WHITE = RGBColor(0xD9, 0x6A, 0x2B), RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF2, 0xF4, 0xF7), RGBColor(255, 255, 255)
ICE = RGBColor(0xBF, 0xD3, 0xEE)
FONT = "맑은 고딕"

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5


def bg(s, color):
    f = s.background.fill; f.solid(); f.fore_color.rgb = color


def text(s, x, y, w, h, content, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.15, name=None):
    """content: str 또는 [(text, {size,color,bold})...] 문단 리스트. 문단 내 **굵게** 지원"""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame
    tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, m, 0)
    paras = content if isinstance(content, list) else [content]
    for i, para in enumerate(paras):
        if isinstance(para, tuple): t, o = para
        else: t, o = para, {}
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = spacing; p.space_after = Pt(o.get("after", 6))
        for k, part in enumerate(t.split("**")):
            if not part: continue
            r = p.add_run(); r.text = part; f = r.font
            f.name = FONT; f.size = Pt(o.get("size", size)); f.color.rgb = o.get("color", color)
            f.bold = o.get("bold", bold) or (k % 2 == 1)
            rPr = r._r.get_or_add_rPr(); ea = rPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}ea", {"typeface": FONT}); rPr.append(ea)
    if name: tb.name = name
    return tb


def box(s, x, y, w, h, fill=CARD, radius=0.08, line=None, shadow=False):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = radius; sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line: sh.line.color.rgb = line; sh.line.width = Pt(1)
    else: sh.line.fill.background()
    if not shadow:
        from pptx.oxml.ns import qn
        sp = sh._element.spPr; ef = sp.makeelement(qn("a:effectLst"), {}); sp.append(ef)
    return sh


def chip(s, x, y, label, fill=COPPER, w=None, size=12):
    w = w or (0.22 + 0.105 * len(label))
    c = box(s, x, y, w, 0.34, fill, radius=0.5)
    tf = c.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = label
    r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = WHITE; r.font.name = FONT
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return c


def pic(s, path, x, y, w=None, h=None):
    im = Image.open(path); ar = im.height / im.width
    if w and not h: h = w * ar
    if h and not w: w = h / ar
    return s.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))


def title(s, t, sub=None, label=None):
    x = 0.6
    if label: chip(s, x, 0.5, label); x2 = x
    text(s, 0.6, 0.92 if label else 0.55, 12.1, 0.8, t, 30, INK, True)
    if sub: text(s, 0.6, (0.92 if label else 0.55) + 0.72, 12.1, 0.5, sub, 15, MUTE)


def foot(s, n, dark=False):
    text(s, 0.6, 7.05, 9, 0.3, "TCB Digital Twin v3 · 첨단패키징 기말 대체 과제 · 수치는 모두 디지털 트윈 모의 결과 [모의]", 9.5, ICE if dark else MUTE)
    text(s, 12.2, 7.05, 0.55, 0.3, str(n), 9.5, ICE if dark else MUTE, align=PP_ALIGN.RIGHT)


def stat(s, x, y, w, label, before, after, unit="", big=26):
    box(s, x, y, w, 1.55)
    text(s, x + 0.25, y + 0.18, w - 0.5, 0.35, label, 12.5, MUTE)
    text(s, x + 0.25, y + 0.55, w - 0.5, 0.8, [(f"{before} → **{after}**{unit}", {"size": big, "color": INK})], big)


slides_notes = []
def new(dark=False):
    s = prs.slides.add_slide(BLANK); bg(s, NAVY if dark else WHITE); return s


I02, I04, I05, I06, I07, I09 = R["I02_contact"], R["I04_collapse"], R["I05_tc_detach"], R["I06_heater_open"], R["I07_loadcell_break"], R["I09_thermal"]
S = R["S_stack"]; mc = S["align_mc"]
nd = lambda k: I02[k]["no_die_bond"] / I02[k]["runs"] * 100

# 1 표지 -------------------------------------------------------------
s = new(True)
text(s, 0.8, 1.2, 11, 0.4, "첨단패키징 · 기말고사 대체 과제", 16, ICE)
text(s, 0.8, 1.8, 11.5, 1.2, "단일 다이 TCB 장비를\nHBM 적층 본더로", 46, WHITE, True, spacing=1.05)
text(s, 0.8, 3.75, 11, 0.5, "내 중간 프로토타입(v2)을 적층 공정으로 몰아붙여 결함을 찾고, 고치고, 숫자로 증명한 기록", 18, ICE)
chip(s, 0.8, 4.65, "TCB Digital Twin v3", COPPER, size=14, w=2.6)
text(s, 0.8, 6.2, 6, 0.4, "정명진 (20251325)  ·  2026. 12. 9.", 15, WHITE)
pic(s, SHOT("ui_run_iso_c.png"), 8.4, 4.6, w=4.3)
s.notes_slide.notes_text_frame.text = "중간 과제에서 설계한 TCB 장비를, HBM 적층이라는 실제 산업 요구로 확장한 기말 대체 과제입니다. 발표 주제는 한 문장입니다. 내 장비로 HBM을 쌓으면 무엇이 깨지는가."

# 2 질문 -------------------------------------------------------------
s = new(True)
text(s, 0.8, 0.9, 11.5, 0.5, "이번 과제의 질문", 16, ICE)
text(s, 0.8, 1.45, 11.8, 1.6, "\"내 v2 장비로 HBM을 쌓으면\n무엇이 깨지는가?\"", 40, WHITE, True, spacing=1.1)
steps = [("1", "v2 그대로 트윈에", "중간 CAD 97부품 + v2 제어 로직 + 중간 계산 파라미터"),
         ("2", "스트레스 테스트", "고장 주입 · 잡음 · 레시피 스윕 · 몬테카를로"),
         ("3", "결함 13건 발견", "단일 다이 10건 + 적층 확장 3건"),
         ("4", "v3 수정 · 전략 변경", "같은 시드로 전후 비교, 안 되면 공정 전략을 바꿈")]
for i, (n, h, d) in enumerate(steps):
    x = 0.8 + i * 3.0
    box(s, x, 4.05, 2.75, 2.3, RGBColor(0x1C, 0x2D, 0x47))
    chip(s, x + 0.25, 4.3, n, COPPER, w=0.42, size=14)
    text(s, x + 0.25, 4.85, 2.3, 0.5, h, 18, WHITE, True)
    text(s, x + 0.25, 5.4, 2.3, 0.9, d, 13, ICE)
foot(s, 2, True)
s.notes_slide.notes_text_frame.text = "중간 과제의 장비는 다이 한 장을 붙이는 장비였습니다. HBM은 같은 접합을 8번, 12번 반복합니다. 그래서 v2를 그대로 디지털 트윈에 옮기고, 일부러 망가뜨려 보고, 적층으로 확장했습니다. 찾은 결함은 13건이고, 전부 같은 조건에서 고친 전후를 비교했습니다."

# 3 중간 v2 ----------------------------------------------------------
s = new()
title(s, "출발점: 중간 과제의 TCB 장비 (v2)", "플렉셔 하중 경로 · AlN 펄스 히터 · 광학 정렬 · PID/PI 제어 · 상태기계 시뮬레이터")
pic(s, SHOT("ui_run_iso_c.png"), 0.6, 1.95, w=7.0)
lims = [("정상 시나리오만 검증", "고장·잡음·센서 이상에서의 거동을 본 적이 없다"),
        ("다이 한 장", "HBM처럼 같은 공정을 반복하면 어떻게 되는지 모른다"),
        ("참값에 기댄 판단", "실제 장비가 잴 수 없는 계면 온도 등을 제어에 썼다")]
text(s, 8.0, 2.0, 4.8, 0.4, "중간 발표 때 스스로 밝힌 한계", 15, MUTE, True)
for i, (h, d) in enumerate(lims):
    y = 2.5 + i * 1.4
    box(s, 8.0, y, 4.75, 1.2)
    text(s, 8.25, y + 0.17, 4.3, 0.4, h, 17, INK, True)
    text(s, 8.25, y + 0.6, 4.3, 0.5, d, 13, MUTE)
foot(s, 3)
s.notes_slide.notes_text_frame.text = "왼쪽이 중간 과제에서 만든 장비를 그대로 옮긴 3D 모델입니다. 중간 발표에서 제가 밝힌 한계는 세 가지였습니다. 정상 시나리오만 검증했고, 다이 한 장만 다뤘고, 일부 판단이 실제로는 측정할 수 없는 참값에 기대고 있었습니다. 기말은 이 세 가지를 정면으로 다룹니다."

# 4 왜 적층 -----------------------------------------------------------
s = new()
title(s, "왜 '적층'으로 가는가", "강의와 과제 안내가 가리키는 방향: 한 장을 잘 붙이는 장비 → 여러 장을 반복해서 쌓아도 망가지지 않는 장비")
# 적층 다이어그램
bx, by = 0.9, 2.3
s.shapes  # noqa
sub = box(s, bx, by + 3.6, 4.6, 0.35, RGBColor(0x5A, 0x7D, 0x4A), radius=0.1)
for i in range(8):
    y = by + 3.6 - (i + 1) * 0.42
    box(s, bx + 0.5, y, 3.6, 0.26, RGBColor(0x3A, 0x4A, 0x63), radius=0.12)
    for k in range(6): box(s, bx + 0.75 + k * 0.58, y + 0.27, 0.22, 0.13, COPPER, radius=0.3)
text(s, bx, by - 0.45, 4.6, 0.35, "HBM: DRAM 다이 8~12단 수직 적층", 13, MUTE, align=PP_ALIGN.CENTER)
cards = [("칩렛 기술 강의 p13~14, p23", "HBM은 다이를 수직으로 쌓아 대역폭을 얻는다. 접합 횟수 = 적층 수"),
         ("과제 안내 p11", "고도화 방향으로 HBM TC 본딩 · 하이브리드 본딩 · 디지털 트윈을 직접 제시"),
         ("그래서 질문이 바뀐다", "\"한 번 잘 붙는가?\"가 아니라 \"N번 반복해도 아래층이 버티는가?\"")]
for i, (h, d) in enumerate(cards):
    y = 2.05 + i * 1.5
    box(s, 6.3, y, 6.45, 1.3)
    text(s, 6.6, y + 0.2, 5.9, 0.4, h, 16, COPPER if i < 2 else INK, True)
    text(s, 6.6, y + 0.65, 5.9, 0.6, d, 14, INK)
foot(s, 4)
s.notes_slide.notes_text_frame.text = "칩렛 강의에서 HBM은 다이를 수직으로 쌓아 대역폭을 얻는다고 배웠고, 과제 안내 11쪽은 고도화 방향으로 HBM TC 본딩을 직접 제시합니다. 적층에서는 질문이 바뀝니다. 한 번 잘 붙는가가 아니라, N번 반복해도 아래층이 버티는가입니다."

# 5 설계 철학 ----------------------------------------------------------
s = new()
title(s, "설계 철학: 개선을 '증명할 수 있게' 만든다")
ph = [("같은 플랜트, 다른 두뇌", "열·하중·솔더·센서 모델은 v2와 v3가 완전히 같다. 바뀌는 것은 제어기뿐. 개선 항목은 플래그 7개로 나눠 하나씩 켜서 효과를 분리한다."),
      ("제어기는 센서값만 본다", "계면 온도는 측정 불가 → 관측기로 추정. 참값은 판정에만. v2 원본이 참값으로 하던 과온 검사도 센서값 기준으로 바꿨다."),
      ("실패를 먼저 설계한다", "도어·냉각수·열전대 이탈/단선·히터 단선·로드셀 단선·임펄스 잡음·비상정지를 운전 중 언제든 주입. 고장 반응이 곧 시험 항목."),
      ("숫자에는 출처를 붙인다", "[모의] 트윈 결과 · [계산] 중간 해석값 · [가정] 문헌 기반 파라미터 · [목표] 설계 목표. 1 ms 고정 스텝, 시드 고정 → 같은 입력이면 같은 결과.")]
for i, (h, d) in enumerate(ph):
    x = 0.6 + (i % 2) * 6.15; y = 1.75 + (i // 2) * 2.55
    box(s, x, y, 5.95, 2.3)
    chip(s, x + 0.3, y + 0.3, f"0{i + 1}", BLUE, w=0.55)
    text(s, x + 1.0, y + 0.27, 4.7, 0.45, h, 19, INK, True)
    text(s, x + 0.3, y + 0.9, 5.35, 1.3, d, 14, INK)
foot(s, 5)
s.notes_slide.notes_text_frame.text = "좋아졌다고 말하려면 증명할 수 있어야 합니다. 그래서 네 가지 원칙을 세웠습니다. 플랜트는 v2와 v3가 완전히 같고 제어기만 다릅니다. 제어기는 실제 장비처럼 센서값만 봅니다. 고장을 일부러 넣는 기능을 장비의 일부로 만들었습니다. 그리고 모든 숫자에 출처 표기를 붙였습니다."

# 6 아키텍처 -----------------------------------------------------------
s = new()
title(s, "시스템 구성: 중간 CAD가 그대로 움직이는 웹 디지털 트윈", "설치 없이 index.html 하나로 실행 · 브라우저와 Node가 같은 엔진을 공유")
pic(s, SHOT("ui_run_gang_c.png"), 0.6, 1.95, w=7.6)
flow = [("중간 CAD (cadquery)", "97부품 → 테셀레이션 → Int16 양자화 (15만 삼각형)"),
        ("engine.js", "플랜트 + v2/v3 제어기 + 상태기계 + 판정, 1 ms 스텝"),
        ("웹 UI (three.js)", "운전 · 비교 · 공정 윈도우 · 불량 아틀라스"),
        ("verify/issues.js", "Issue별 v2/v3 비교 · 몬테카를로 → results.json")]
for i, (h, d) in enumerate(flow):
    y = 1.95 + i * 1.22
    box(s, 8.55, y, 4.2, 1.02)
    text(s, 8.8, y + 0.14, 3.8, 0.35, h, 15, BLUE, True)
    text(s, 8.8, y + 0.5, 3.8, 0.5, d, 12, INK)
foot(s, 6)
s.notes_slide.notes_text_frame.text = "중간 CAD 97부품을 그대로 웹으로 옮겼습니다. 공정 엔진 하나를 브라우저와 검증 스크립트가 함께 씁니다. 그래서 화면에서 보는 결과와 보고서의 숫자가 같은 코드에서 나옵니다."

# 7 결과 요약 ----------------------------------------------------------
s = new()
title(s, "결과 한눈에: v2 → v3", "같은 플랜트 · 같은 시드에서 제어기만 바꾼 비교 [모의]")
st = [("기본 레시피 솔더 캡 붕괴율", f"{I04['v2'][0]:.0f}", f"{I04['v3'][0]:.0f}", " %"),
      ("임펄스 잡음 시 빈 툴 본딩 (시드 200)", f"{nd('emi_high/v2'):.1f}", f"{nd('emi_high/v3'):.0f}", " %"),
      ("열전대 이탈 시 히터 최고 온도", f"{I05['v2']['true_heater_max_C']:.0f}", f"{I05['v3']['true_heater_max_C']:.0f}", " °C"),
      ("로드셀 단선 시 실제 최대 하중", f"{I07['v2']['true_force_max_N']:.0f}", f"{I07['v3']['true_force_max_N']:.0f}", " N"),
      ("4단 적층 최악층 정렬 (시드 50)", f"{mc['relative(v2)']['mean_worst_um']}", f"{mc['global+comp(v3)']['mean_worst_um']}", " μm"),
      ("4단 적층 최하층 붕괴율", f"{S['v2_seq']['joints'][0]['collapse']}", f"{S['v3_gang']['joints'][0]['collapse']}", " %")]
for i, (l, a, b, u) in enumerate(st):
    stat(s, 0.6 + (i % 3) * 4.1, 1.85 + (i // 3) * 1.85, 3.9, l, a, b, u)
text(s, 0.6, 5.7, 12, 0.8, [("발견 13건: 안전 5 · 센싱/제어 5 · 적층 3  +  개발 중 실제 버그 4건 (GitHub 커밋 이력으로 확인 가능)", {"size": 15, "color": INK})])
foot(s, 7)
s.notes_slide.notes_text_frame.text = "결과부터 보여드리겠습니다. 브리지를 만들던 과붕괴가 100에서 61퍼센트로, 잡음 때문에 빈 툴로 본딩하던 비율이 85.5에서 0으로, 열전대가 빠지면 421도까지 폭주하던 히터가 298도에서 멈춥니다. 적층에서는 정렬 오차가 2.25에서 0.21마이크로미터로, 최하층 붕괴는 100에서 30퍼센트로 줄었습니다."

# 8 안전 ---------------------------------------------------------------
s = new()
title(s, "센서가 죽으면, 그 센서를 쓰는 인터록도 함께 죽는다", label="I-05 · I-06 · I-07")
pic(s, FIG("fig_I05_tc.png"), 0.6, 2.0, w=6.6)
pic(s, FIG("fig_safety_detect.png"), 7.4, 2.0, w=5.35)
box(s, 7.4, 4.35, 5.35, 2.35)
text(s, 7.65, 4.55, 4.9, 2.0, [
    ("**열전대 이탈** v2 PID는 지시값 하락을 '식었다'로 보고 출력 최대 → 실제 421 °C. v3: 전력 기반 예측과 25 K 이상 어긋나면 0.55 s에 차단", {"size": 13}),
    (f"**로드셀 단선** 55 N 인터록은 측정 하중을 본다 → 무력화. 실제 {I07['v2']['true_force_max_N']:.0f} N. v3: 위치 기반 탐색 깊이 제한(E09) → {I07['v3']['true_force_max_N']:.0f} N", {"size": 13})])
foot(s, 8)
s.notes_slide.notes_text_frame.text = "가장 위험했던 결함입니다. 열전대가 히터에서 떨어지면 v2는 온도가 떨어졌다고 착각하고 출력을 최대로 올립니다. 실제 히터는 421도까지 갔고 경보는 없었습니다. v3는 투입 전력으로 예측한 온도와 비교해 0.55초 만에 차단합니다. 로드셀이 끊기면 과하중 인터록도 함께 무력화돼 실제 하중이 514뉴턴까지 갑니다. 그래서 위치라는 다른 물리량으로 감시를 이중화했습니다."

# 9 공정 제어 ----------------------------------------------------------
s = new()
title(s, "잡음 한 번, 하중 한 번이 불량을 만든다", label="I-02 · I-04")
pic(s, FIG("fig_I02_contact.png"), 0.6, 1.95, w=5.9)
pic(s, FIG("fig_I04_collapse.png"), 6.75, 1.95, w=6.0)
box(s, 0.6, 5.1, 5.9, 1.6)
text(s, 0.85, 5.28, 5.4, 1.3, "v2는 샘플 1개로 접촉을 판정하고 진공을 확인하지 않았다. **5샘플 평균 + 연속 3회 + 진공 확인**으로 0 %. 이 필터 하나만 켜도 0 % → 원인 특정.", 13.5)
box(s, 6.75, 5.1, 6.0, 1.6)
text(s, 7.0, 5.28, 5.5, 1.3, "액상 솔더는 하중을 버티지 못하는데 v2는 계속 20 N. **용융 감지 → 6 N → 목표 붕괴에서 갭 유지**. 단, 330 °C·50 N에서는 v3도 93 % — 레시피 상한으로 관리.", 13.5)
foot(s, 9)
s.notes_slide.notes_text_frame.text = "로드셀 잡음 한 번에 v2는 허공에서 진공을 켰고, 평상시에도 21퍼센트가 다이 없이 본딩을 끝냈습니다. 필터 하나로 0이 됩니다. 오른쪽은 강의 62쪽의 브리지 불량입니다. 솔더가 녹은 뒤에도 같은 하중을 거니 끝까지 눌립니다. v3는 용융을 감지하면 하중을 낮추고 목표 높이에서 멈춥니다. 고온 고하중 조합에서는 여전히 넘는다는 것도 그대로 보고합니다."

# 10 I-09 --------------------------------------------------------------
s = new()
title(s, "검증 스위트가 v3 자신의 결함을 잡았다", "피드포워드 + 안티와인드업으로 충분하다고 생각했지만, 60 K/s 요청에서는 v2보다 나아지지 않았다", label="I-09")
pic(s, FIG("fig_I09_thermal.png"), 0.6, 2.25, w=7.4)
th15 = I09["v2"]["300C_15Kps"], I09["v3"]["300C_15Kps"]; th60 = I09["v2"]["300C_60Kps"], I09["v3"]["300C_60Kps"]
text(s, 8.4, 2.3, 4.4, 0.4, "원인 두 가지", 16, MUTE, True)
text(s, 8.4, 2.8, 4.4, 1.6, [("① 설정치가 히터 한계(약 25 K/s)를 모른다", {"size": 14}), ("② 열전대 지연 0.3 s만큼 램프 중 오차가 적분에 쌓인다", {"size": 14})])
text(s, 8.4, 4.0, 4.4, 0.4, "수정", 16, MUTE, True)
text(s, 8.4, 4.45, 4.4, 1.0, "**기준 거버너** + **지연 보상 비교 기준**", 14)
stat(s, 8.4, 5.1, 2.1, "오버슈트 15 K/s", f"{th15[0]['overshoot_C']:.1f}", f"{th15[1]['overshoot_C']:.2f}", "°C", big=19)
stat(s, 10.65, 5.1, 2.1, "괴리 60 K/s", f"{th60[0]['sp_meas_gap_max_C']:.0f}", f"{th60[1]['sp_meas_gap_max_C']:.1f}", "°C", big=19)
foot(s, 10)
s.notes_slide.notes_text_frame.text = "제가 만든 v3도 처음엔 틀렸습니다. 히터가 낼 수 있는 승온 속도보다 빠르게 요청하면 설정치가 실제를 버리고 달아납니다. 검증 스위트를 처음 돌렸을 때 이걸 발견했고, 출력 여유만큼만 설정치를 올리는 기준 거버너와 열전대 지연 보상을 넣었습니다. 오버슈트는 3.6도에서 0.02도가 됐습니다."

# 11 S-01 --------------------------------------------------------------
s = new()
title(s, "적층의 벽: 아래층은 위층을 붙일 때마다 다시 녹는다", "단일 다이 문제를 모두 고친 v3도 최하층은 브리지 → 장비가 아니라 공정 구조의 문제", label="S-01")
pic(s, FIG("fig_S01_layers.png"), 0.6, 2.3, w=6.2)
# 전략 비교 다이어그램
x0 = 7.2
box(s, x0, 2.3, 5.55, 1.95)
text(s, x0 + 0.25, 2.45, 5.1, 0.4, "순차 TCB (TC-NCF 유사 흐름)", 15, COPPER, True)
text(s, x0 + 0.25, 2.9, 5.1, 1.3, f"층마다 녹여 붙임 → 위층 열이 아래로 전도 → 최하층 {S['v3_seq']['joints'][0]['remelt']}회 용융, 붕괴 {S['v3_seq']['joints'][0]['collapse']} %", 13.5)
box(s, x0, 4.45, 5.55, 2.25, RGBColor(0xE6, 0xF0, 0xFC))
text(s, x0 + 0.25, 4.6, 5.1, 0.4, "가접 + 일괄 리플로우 (MR-MUF 유사 흐름)", 15, BLUE, True)
text(s, x0 + 0.25, 5.05, 5.1, 1.6, [("층마다 200 °C·10 N·2 s 가접(융점 미만) → 다 쌓고 255 °C로 **단 한 번** 용융 + 표면장력 자기정렬", {"size": 13.5}),
                                     (f"4단 모든 층 붕괴 **{S['v3_gang']['joints'][0]['collapse']} %**, 용융 1회 · 8단 공정 시간 {S['v3_seq_8']['time_s']} → {S['v3_gang_8']['time_s']} s", {"size": 13.5})])
foot(s, 11)
s.notes_slide.notes_text_frame.text = "적층으로 가면 새로운 벽이 나옵니다. 위층을 녹이는 열이 아래로 내려가 최하층은 네 번 녹고, 그때마다 하중을 받아 결국 브리지가 됩니다. v3의 갭 유지는 지금 붙이는 층만 지키기 때문에 장비 제어로는 못 풉니다. 그래서 공정 전략을 바꿨습니다. 층마다 융점 아래에서 살짝 붙여만 두고, 다 쌓은 뒤 한 번에 녹입니다. 모든 층이 30퍼센트로 균일해졌고, 8단에서는 시간도 줄었습니다."

# 12 S-02 --------------------------------------------------------------
s = new()
title(s, "중간에서 계산한 1.36 μm가 기말의 결함으로 돌아왔다", label="S-02")
pic(s, FIG("fig_S02_align.png"), 0.6, 1.75, w=7.2)
box(s, 8.15, 1.8, 4.6, 2.3)
text(s, 8.4, 2.0, 4.1, 2.0, [("**원인**", {"size": 15, "color": COPPER}), ("가압 중 헤드 횡변위 = 중간 rev B 해석값 1.36 μm @ 50 N [계산]. 바로 아래 다이를 기준으로 정렬하면 층마다 더해진다.", {"size": 13.5})])
box(s, 8.15, 4.3, 4.6, 2.4, RGBColor(0xE6, 0xF0, 0xFC))
text(s, 8.4, 4.5, 4.1, 2.1, [("**수정**", {"size": 15, "color": BLUE}), ("기판 글로벌 피듀셜 기준 정렬 + 레시피 하중으로 시프트 사전 보정", {"size": 13.5}),
                              (f"50시드 4단 최악층 {mc['relative(v2)']['mean_worst_um']} → **{mc['global+comp(v3)']['mean_worst_um']} μm**, 불합격 {mc['relative(v2)']['exceed_1um']} → **{mc['global+comp(v3)']['exceed_1um']}**/50", {"size": 13.5})])
foot(s, 12)
s.notes_slide.notes_text_frame.text = "제가 가장 의미 있다고 생각하는 결과입니다. 중간 과제에서 구조 해석으로 계산한 헤드 횡변위 1.36마이크로미터가, 적층에서는 층마다 쌓여 8단이면 4.8마이크로미터가 됩니다. 설계 계산이 끝나는 게 아니라 다음 설계의 입력이 된다는 걸 보여줍니다. 기판 기준 정렬과 사전 보정으로 50번 중 50번 불합격이 0번이 됐습니다."

# 13 UI ----------------------------------------------------------------
s = new()
title(s, "장비 고도화: 운전 · 비교 · 공정 윈도우 · 불량 아틀라스", "경보마다 원인·조치 표시, RESET → 원점 복귀, CSV 로그, URL로 시나리오 재현")
shots = [("ui_run_seq_mid_c.png", "① 장비 운전 — v2 4단 순차, 모든 층 브리지"), ("ui_compare_c.png", "② v2 vs v3 같은 시드 비교"),
         ("ui_window_c.png", "③ 공정 윈도우 108칸 (v3 단일 다이)"), ("ui_atlas_c.png", "④ 불량 아틀라스 — 강의 불량 ↔ 재현 버튼")]
for i, (f, cap) in enumerate(shots):
    x = 0.6 + (i % 2) * 6.2; y = 1.85 + (i // 2) * 2.6
    im = Image.open(SHOT(f)); ar = im.height / im.width; w = 6.0; h = min(2.1, w * ar)
    if w * ar > 2.1: w = 2.1 / ar
    pic(s, SHOT(f), x, y, w=w, h=h)
    text(s, x, y + h + 0.05, 6.0, 0.3, cap, 11.5, MUTE)
foot(s, 13)
s.notes_slide.notes_text_frame.text = "고도화된 장비 화면입니다. 운전 탭에서는 중간 CAD가 공정에 맞춰 움직이고, 고장을 넣으면 원인과 조치가 바로 뜹니다. 비교 탭은 같은 시드로 v2와 v3를 나란히 돌립니다. 공정 윈도우 탭은 온도와 하중 108개 조합을 모두 실행해 지도를 그리고, 불량 아틀라스는 강의의 불량 유형을 버튼 하나로 재현합니다."

# 14 개발 과정 ---------------------------------------------------------
s = new()
title(s, "과정의 증거: 개발 중 실제로 부딪힌 문제와 커밋 이력")
dev = [("D-01", "cadquery import 실패", "OCP에 VTK 클래스 없음 → 3개 stub 후 OCC 테셀레이션만 사용"),
       ("D-02", "v3 하중 제어 495 N 폭주", "필터 버퍼가 탐색 단계에서만 갱신 → sense()에서 매 스텝 갱신"),
       ("D-03", "적층 마지막 층 이중 표시", "'본딩됨' 플래그 잔존 → 조건 수정"),
       ("D-04", "숨은 탭 캔버스 폭 0 예외", "보일 때 다시 그리기"),
       ("fix", "융점 미달을 '다이 없음'으로 오판정", "공정 윈도우 지도에서 회색 열 발견 → 가열 시점 다이 유무로 판정")]
for i, (k, h, d) in enumerate(dev):
    y = 1.75 + i * 0.98
    box(s, 0.6, y, 7.3, 0.85)
    chip(s, 0.8, y + 0.25, k, COPPER if k != "fix" else BLUE, w=0.75, size=11)
    text(s, 1.75, y + 0.1, 6.0, 0.35, h, 14.5, INK, True)
    text(s, 1.75, y + 0.45, 6.0, 0.35, d, 12, MUTE)
box(s, 8.2, 1.75, 4.55, 4.75, RGBColor(0x1C, 0x2D, 0x47))
text(s, 8.45, 1.95, 4.1, 0.4, "git log (발췌)", 13, ICE, True)
logs = ["feat(cad) 중간 CAD → 웹 메시", "feat(engine) v3 엔진, 개선 항목 플래그화", "feat(stack) HBM N단 적층 모드", "feat(ui) 웹 디지털 트윈",
        "fix(thermal) 기준 거버너 + 지연 보상", "test(verify) 정량 검증 스위트", "docs(figs) 검증 그림", "docs README + 트러블슈팅",
        "fix(eval) NO_DIE 오판정", "docs(report) 기술 보고서"]
text(s, 8.45, 2.45, 4.1, 4.0, [(l, {"size": 11.5, "color": WHITE, "after": 3}) for l in logs])
foot(s, 14)
s.notes_slide.notes_text_frame.text = "보고서에 쓴 문제만 있었던 게 아닙니다. 개발 중에 실제로 부딪힌 버그도 기록했습니다. 특히 필터를 넣었더니 오히려 하중이 495뉴턴까지 폭주한 D-02는, 신호 처리를 넣을 때 언제 갱신되는지까지 설계해야 한다는 교훈을 줬습니다. 모든 과정은 GitHub 커밋 이력에 실제 개발 순서대로 남아 있습니다."

# 15 한계 ---------------------------------------------------------------
s = new()
title(s, "정직하게: 이 트윈이 말할 수 없는 것")
lim = [("실측 검증 없음", "상대 비교(v2→v3)는 의미 있지만, 절대값을 실제 장비 성능으로 읽으면 안 된다. IMC·자기정렬·젖음 파라미터는 [가정]."),
       ("재현 못한 불량", "워피지 오픈과 다이 크랙은 현재 모델에서 정상 경로로 재현되지 않는다 → 워피지 모델이 다음 과제."),
       ("남은 잔여 문제", "냉각 구간 TAL 미제어(I-03), 고온·고하중 과붕괴(I-04), CTE 보정은 척 150 °C 근처에서만 유효(I-10)."),
       ("범위 밖", "하이브리드 본딩(Cu-Cu, 솔더 없음)은 평탄도·활성화·어닐링 중심이라 다른 플랜트가 필요하다. IMC는 이 모델에서 전략 변별력 없음(S-03).")]
for i, (h, d) in enumerate(lim):
    y = 1.75 + i * 1.25
    box(s, 0.6, y, 12.15, 1.08)
    text(s, 0.9, y + 0.15, 3.0, 0.8, h, 17, INK, True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 3.9, y + 0.15, 8.6, 0.8, d, 14, INK, anchor=MSO_ANCHOR.MIDDLE)
foot(s, 15)
s.notes_slide.notes_text_frame.text = "한계도 분명히 말씀드리겠습니다. 실측 데이터는 없고, v2 대비 v3의 상대적 개선만 의미가 있습니다. 워피지와 크랙은 재현하지 못했고, 고친 뒤에도 남은 문제와 하이브리드 본딩처럼 범위 밖인 것도 있습니다. 이걸 숨기지 않는 것도 설계의 일부라고 생각했습니다."

# 16 결론 ---------------------------------------------------------------
s = new(True)
text(s, 0.8, 0.9, 11, 0.5, "배운 것", 16, ICE)
text(s, 0.8, 1.5, 11.8, 1.2, "장비를 아무리 잘 제어해도,\n공정 구조가 만드는 문제는 공정 전략을 바꿔야 풀린다", 32, WHITE, True, spacing=1.1)
text(s, 0.8, 3.3, 11.8, 1.0, "설계 계산은 끝나는 것이 아니라 다음 설계의 입력이 된다 — 중간의 1.36 μm처럼", 22, ICE)
box(s, 0.8, 4.7, 11.75, 1.6, RGBColor(0x1C, 0x2D, 0x47))
text(s, 1.1, 4.9, 11.2, 1.3, [("**시연**  app/index.html → 프리셋 'HBM 4단 · 순차 TCB'를 v2로 실행 → 고장 주입 → v3로 전환 → '가접+일괄 리플로우'", {"size": 15, "color": WHITE}),
                              ("github.com/Myoungm/TCB_DigitalTwin_v3  ·  웹 실행 myoungm.github.io/TCB_DigitalTwin_v3", {"size": 13, "color": ICE})])
foot(s, 16, True)
s.notes_slide.notes_text_frame.text = "정리하겠습니다. 첫째, 장비를 아무리 잘 제어해도 공정 구조가 만드는 문제는 공정 전략을 바꿔야 풀립니다. 둘째, 중간에 계산한 숫자가 기말의 결함 원인으로 돌아왔듯, 설계 계산은 다음 설계의 입력입니다. 이제 트윈으로 직접 보여드리겠습니다."

prs.save(OUT); print("saved", OUT, len(prs.slides), "slides")
