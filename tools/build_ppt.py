"""발표 자료 생성 (슬라이드 영어, 발표 원고 한국어 노트): report/figs_en, report/shots, verify/results.json
→ report/TCB_DigitalTwin_v3_발표.pptx
원칙: 슬라이드 하나에 주장 하나. 제목은 주장 문장, 본문은 그 근거가 되는 그림 하나. 장식 칩·요약 띠·카드 격자 없음."""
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
FIG = lambda n: os.path.join(ROOT, "report", "figs_en", n)
SHOT = lambda n: os.path.join(ROOT, "report", "shots", n)
OUT = os.path.join(ROOT, "report", "TCB_DigitalTwin_v3_발표.pptx")
WEB = "myoungm.github.io/TCB_DigitalTwin_v3"

INK, MUTE, LINE = RGBColor(0x1D, 0x24, 0x2C), RGBColor(0x6B, 0x75, 0x80), RGBColor(0xD5, 0xDA, 0xE0)
V2, V3, WHITE, DARK = RGBColor(0xE8, 0x64, 0x2C), RGBColor(0x1F, 0x6F, 0xD1), RGBColor(255, 255, 255), RGBColor(0x14, 0x19, 0x20)
MELT, TACK, PAPER = RGBColor(0xF6, 0xC1, 0xA6), RGBColor(0xDD, 0xE1, 0xE6), RGBColor(0xFA, 0xFA, 0xF8)
LAT, LAT_B, EA = "Segoe UI", "Segoe UI Semibold", "맑은 고딕"

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(s, x, y, w, h, content, size=18, color=INK, font=LAT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.1, after=8):
    """content: str 또는 [str | (str, {size,color,font,after})]. '**굵게**' 지원(Semibold)."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame
    tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, m, 0)
    for i, para in enumerate(content if isinstance(content, list) else [content]):
        t, o = para if isinstance(para, tuple) else (para, {})
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = spacing; p.space_after = Pt(o.get("after", after))
        for k, part in enumerate(t.split("**")):
            if not part: continue
            r = p.add_run(); r.text = part; f = r.font
            f.name = LAT_B if k % 2 == 1 else o.get("font", font); f.size = Pt(o.get("size", size)); f.color.rgb = o.get("color", color)
            rPr = r._r.get_or_add_rPr(); rPr.append(rPr.makeelement(qn("a:ea"), {"typeface": EA}))
    return tb


def rect(s, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line: sh.line.color.rgb = line; sh.line.width = Pt(0.75)
    else: sh.line.fill.background()
    sp = sh._element.spPr; sp.append(sp.makeelement(qn("a:effectLst"), {}))
    return sh


def label(sh, t, size=11, color=INK, font=LAT):
    tf = sh.text_frame
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, m, 0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.color.rgb = color; r.font.name = font


def pic(s, path, x, y, maxw, maxh, center=True):
    im = Image.open(path); ar = im.height / im.width
    w = maxw; h = w * ar
    if h > maxh: h = maxh; w = h / ar
    if center: x += (maxw - w) / 2
    s.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    return x, y, w, h


def new(dark=False):
    s = prs.slides.add_slide(BLANK)
    f = s.background.fill; f.solid(); f.fore_color.rgb = DARK if dark else PAPER
    return s


def head(s, claim, section=None):
    if section: text(s, 0.7, 0.42, 6, 0.3, section.upper(), 11, MUTE, after=0)
    text(s, 0.7, 0.72, 11.9, 1.2, claim, 30, INK, LAT_B, spacing=1.0, after=0)


def num(s, dark=False):
    text(s, 12.2, 7.0, 0.5, 0.3, str(len(prs.slides)), 10, MUTE, align=PP_ALIGN.RIGHT, after=0)


def sim(s, x, y, w=5):
    text(s, x, y, w, 0.3, "Digital-twin simulation. v2 and v3 run with the same random seed.", 10.5, MUTE, after=0)


def notes(s, t): s.notes_slide.notes_text_frame.text = t


I01, I02, I03, I04 = R["I01_door"], R["I02_contact"], R["I03_tal"], R["I04_collapse"]
I05, I06, I07, I08, I09 = R["I05_tc_detach"], R["I06_heater_open"], R["I07_loadcell_break"], R["I08_recovery"], R["I09_thermal"]
S = R["S_stack"]; mc = S["align_mc"]; mv2, mv3 = mc["relative(v2)"], mc["global+comp(v3)"]
nd = lambda k: I02[k]["no_die_bond"] / I02[k]["runs"] * 100
th60 = I09["v2"]["300C_60Kps"], I09["v3"]["300C_60Kps"]
j4 = {k: S[k]["joints"] for k in ("v2_seq", "v3_seq", "v3_gang")}

# 1 ------------------------------------------------------------------ title
s = new(True)
pic(s, SHOT("title_machine.png"), 7.0, 1.55, 5.6, 4.4)
text(s, 0.8, 0.9, 5.5, 0.4, "Advanced Packaging · Final project", 14, RGBColor(0x9A, 0xA3, 0xAD))
text(s, 0.8, 1.6, 5.6, 3.0, "What breaks when my mid-term TCB bonder stacks HBM?", 38, WHITE, LAT_B, spacing=1.0)
text(s, 0.8, 4.35, 5.4, 1.0, "A digital twin of the v2 bonder, thirteen defects, and what actually fixed them", 17, RGBColor(0xC9, 0xD1, 0xDA), spacing=1.15)
text(s, 0.8, 6.45, 5.5, 0.4, "정명진 · 20251325 · 9 Dec 2026", 14, WHITE)
notes(s, "안녕하세요, 정명진입니다. 중간 과제에서 TCB 장비를 설계했는데요, 오늘은 그 장비로 HBM을 쌓으면 무엇이 깨지는지 확인한 이야기를 하겠습니다. "
         "슬라이드는 영어로 만들었고 설명은 한국어로 드리겠습니다. 결론부터 말씀드리면, 결함 13개를 찾았고 대부분은 제어로 고쳤지만, 하나는 제어로 절대 안 고쳐져서 공정 순서를 바꿔야 했습니다. 오늘은 그 하나가 가장 중요한 이야기입니다.")

# 2 ------------------------------------------------------------------ v2 starting point
s = new()
head(s, "In the mid-term, I built a bonder that bonds one die under normal conditions", "Where I started")
pic(s, SHOT("ui_run_seq_mid_c.png"), 0.7, 2.05, 7.6, 4.6, center=False)
text(s, 8.85, 2.1, 3.9, 4.6, [
    ("**What v2 had**", {"size": 17, "after": 6}),
    ("Flexure load path, 24.87 N/mm", {"size": 15, "after": 3}),
    ("AlN pulse heater, 2-node thermal model", {"size": 15, "after": 3}),
    ("PID temperature, PI force, state machine", {"size": 15, "after": 22}),
    ("**What I never tested**", {"size": 17, "after": 6}),
    ("Sensor faults, noise, operator mistakes", {"size": 15, "after": 3}),
    ("More than one die", {"size": 15, "after": 3}),
    ("Decisions without the true interface temperature, which a real machine can't measure", {"size": 15, "after": 3})], 15)
num(s)
notes(s, "출발점은 중간 과제의 v2 장비입니다. 플렉셔 하중 경로, AlN 펄스 히터, PID 온도 제어까지 갖췄습니다. "
         "그런데 돌아보면 세 가지를 안 했습니다. 고장이나 잡음 상황을 본 적이 없고, 칩은 한 장만 붙였고, 일부 판단에 실제 장비에선 잴 수 없는 칩 아래 온도를 썼습니다. "
         "왼쪽 화면이 이번에 만든 디지털 트윈에서 v2로 네 장을 쌓는 장면인데, 오른쪽 위 단면이 전부 빨간색입니다. 전 층이 불량이라는 뜻이고, 이게 오늘 이야기의 시작입니다.")

# 3 ------------------------------------------------------------------ why stacking is different
s = new()
head(s, "HBM repeats the same bond 8 to 12 times, and every bond heats the joints below it", "Why stacking is different")
x0, y0, w, h, gap = 1.3, 2.95, 4.4, 0.4, 0.32
rect(s, x0 - 0.3, y0 + 4 * (h + gap) - 0.05, w + 0.6, 0.32, RGBColor(0x5E, 0x8C, 0x5A))
for i in range(4):
    y = y0 + (3 - i) * (h + gap)
    rect(s, x0, y, w, h, RGBColor(0x2E, 0x3A, 0x48)); text(s, x0 + 0.15, y + 0.07, 2, 0.3, f"DRAM {i+1}", 12, WHITE, after=0)
    for b in range(6):
        rect(s, x0 + 0.35 + b * 0.68, y + h, 0.3, gap, RGBColor(0xC9, 0x8B, 0x2E) if i < 3 else MELT)
hy = y0 - 0.8
rect(s, x0 + 0.6, hy, w - 1.2, 0.5, V2); text(s, x0 + 0.6, hy + 0.1, w - 1.2, 0.3, "heater + force on die 4", 12, WHITE, align=PP_ALIGN.CENTER, after=0)
ar = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x0 + w + 0.5), Inches(y0 - 0.2), Inches(0.45), Inches(3.2))
ar.fill.solid(); ar.fill.fore_color.rgb = MELT; ar.line.fill.background()
text(s, x0 + w + 0.95, y0 + 0.9, 1.3, 1.2, "heat flows down through 0.1 mm dies", 11, MUTE)
text(s, 8.3, 2.5, 4.4, 4.2, [
    ("A single-die bonder only has to get one joint right.", {"after": 14}),
    ("In a stack, the joints you already finished keep getting heated, and pressed, every time the next die goes on.", {"after": 14}),
    ("So the question changes from “does one bond work?” to “do the bottom layers survive the rest of the stack?”", {"after": 0})], 17, spacing=1.15)
num(s)
notes(s, "HBM은 메모리 칩을 8장에서 12장까지 수직으로 쌓습니다. TCB로 쌓으면 같은 접합을 층 수만큼 반복하는데, 문제는 4층을 붙일 때 그 열이 얇은 칩을 타고 아래로 내려간다는 겁니다. "
         "이미 붙여 놓은 아래층 솔더가 다시 녹을 수 있고, 녹은 상태에서 위에서 누르는 힘까지 받습니다. "
         "그래서 질문이 바뀝니다. 한 장이 잘 붙느냐가 아니라, 다 쌓을 때까지 아래층이 버티느냐. 이 질문을 실제 장비로 실험하기는 어려워서 디지털 트윈을 만들었습니다.")

# 4 ------------------------------------------------------------------ method
s = new()
head(s, "I moved v2 into a digital twin, froze the plant, and changed only the controller", "Method")
pic(s, FIG("arch.png"), 0.7, 2.0, 8.2, 4.2, center=False)
text(s, 9.3, 2.15, 3.5, 4.5, [
    ("**Same plant.** Heater, solder, sensors and noise are identical for v2 and v3.", {"after": 14}),
    ("**Seven flags.** Each fix can be switched on alone, so its effect is measured alone.", {"after": 14}),
    ("**Same seed.** Both controllers see the same noise and the same fault at the same time.", {"after": 14}),
    ("**Controller sees sensors only.** True values are used just to judge the joint.", {"after": 0})], 15, spacing=1.12)
text(s, 0.7, 6.45, 8.2, 0.4, "97 parts of the mid-term CAD drive the 3D view. The browser and the test script share one engine (1 ms step).", 12, MUTE)
num(s)
notes(s, "방법은 이렇습니다. 장비 모델, 즉 히터 열, 솔더, 센서 잡음은 v2와 v3가 완전히 같습니다. 바뀌는 건 제어기 하나뿐입니다. "
         "v3에서 고친 내용은 스위치 일곱 개로 나눠서, 하나씩 켜 보면 그 수정의 효과만 따로 볼 수 있게 했습니다. "
         "그리고 난수 시드를 고정해서 두 제어기가 똑같은 잡음, 똑같은 고장을 같은 순간에 겪게 했습니다. 그래야 차이가 났을 때 제어기 때문이라고 말할 수 있습니다. "
         "마지막으로, 제어기는 실제 장비에 달 수 있는 센서만 봅니다. 칩 아래 실제 온도 같은 참값은 불량 판정에만 씁니다.")

# 5 ------------------------------------------------------------------ overview
s = new()
head(s, "Thirteen defects: ten were controller problems, three came from stacking", "What I found")
text(s, 0.7, 2.2, 3.0, 2.0, "13", 120, INK, LAT_B, after=0)
text(s, 0.75, 4.15, 3.0, 0.8, "defects, each compared\nv2 vs v3 on the same seed", 14, MUTE, spacing=1.1)
cols = [("Safety · 5", ["Door open, heater stays on", "Thermocouple off → 421 °C", "Heater open, 373 s to notice", "Load cell open → 514 N", "No way back after a fault"]),
        ("Sensing & control · 5", ["One noise spike = “contact”", "Solder crushed to 100 %", "TAL depends on heater setpoint", "Setpoint outruns the heater", "CTE edge offset 6.8 μm"]),
        ("Stacking · 3", ["Bottom joint remelts 4×", "Alignment error adds up per layer", "IMC growth (no difference found)"])]
for i, (h_, items) in enumerate(cols):
    x = 4.1 + i * 2.95
    rect(s, x, 2.3, 0.012, 4.0, LINE)
    text(s, x + 0.2, 2.25, 2.7, 0.4, h_, 16, V3 if i == 2 else INK, LAT_B)
    text(s, x + 0.2, 2.85, 2.65, 3.6, [(t, {"after": 9}) for t in items], 13.5, INK, spacing=1.05)
text(s, 0.7, 6.55, 11, 0.4, "Plus six real bugs I hit while building it, kept in the commit history.", 12, MUTE)
num(s)
notes(s, "결과적으로 결함 13개를 찾았습니다. 안전 관련 다섯 개, 센싱과 공정 제어 다섯 개, 적층에서 생긴 세 개입니다. "
         "앞의 열 개는 제어기나 안전 로직을 고쳐서 해결됐습니다. 그런데 적층에서 나온 첫 번째, 아래층이 네 번 녹는 문제는 제어를 아무리 고쳐도 안 없어졌습니다. "
         "시간 관계상 전부는 못 보여드리고, 대표적인 것 몇 개와 그 적층 문제를 중심으로 말씀드리겠습니다. 개발하면서 실제로 부딪힌 버그 여섯 개도 커밋 이력에 그대로 남겨 두었습니다.")

# 6 ------------------------------------------------------------------ I-05
s = new()
head(s, "When the thermocouple falls off, v2 heats to 421 °C and never raises an alarm", "Safety")
pic(s, FIG("tc_detach.png"), 0.5, 1.95, 8.3, 4.5, center=False)
text(s, 9.1, 2.1, 3.7, 1.2, [(f"{I05['v2']['true_heater_max_C']:.0f} °C", {"size": 40, "color": V2, "font": LAT_B, "after": 0})], 40)
text(s, 9.1, 2.95, 3.7, 0.5, "v2, no alarm. Hardware cutoff is 450 °C.", 13, MUTE)
text(s, 9.1, 3.7, 3.7, 1.2, [(f"{I05['v3']['detect_after_s']} s", {"size": 40, "color": V3, "font": LAT_B, "after": 0})], 40)
text(s, 9.1, 4.55, 3.7, 0.5, f"v3 stops at {I05['v3']['true_heater_max_C']:.0f} °C.", 13, MUTE)
text(s, 9.1, 5.25, 3.7, 1.3, "v3 predicts the heater temperature from the power it applies. If the reading is off by 25 K for 0.5 s, it cuts the heater.", 13.5, INK, spacing=1.12)
sim(s, 0.7, 6.6)
num(s)
notes(s, "첫 번째는 열전대, 즉 히터 온도계가 떨어지는 경우입니다. 점선이 제어기가 보는 온도, 실선이 실제 히터 온도입니다. "
         "주황색 v2를 보시면, 열전대가 떨어지면서 측정값이 뚝 떨어지죠. v2는 이걸 식었다고 판단해서 출력을 최대로 올립니다. 실제 히터는 421도까지 올라가고, 경보는 한 번도 안 울립니다. 하드웨어 차단이 450도니까 거의 직전입니다. "
         "v3는 넣은 전력으로 히터 온도를 예측하는 모델을 같이 돌립니다. 측정값이 예측과 25도 넘게, 0.5초 넘게 어긋나면 센서를 못 믿는다고 보고 히터를 끕니다. 0.55초 만에 멈췄습니다.")

# 7 ------------------------------------------------------------------ I-07
s = new()
head(s, "The over-force interlock died with the load cell it was watching", "Safety")
text(s, 0.7, 2.15, 5.6, 0.4, "True force on the die after the load cell wire breaks", 14, MUTE)
text(s, 0.7, 2.6, 2.8, 1.2, [(f"{I07['v2']['true_force_max_N']:.0f} N", {"size": 54, "color": V2, "font": LAT_B, "after": 0})], 54)
text(s, 0.7, 3.65, 2.8, 0.4, "v2", 14, MUTE)
text(s, 3.6, 2.6, 2.8, 1.2, [(f"{I07['v3']['true_force_max_N']:.1f} N", {"size": 54, "color": V3, "font": LAT_B, "after": 0})], 54)
text(s, 3.6, 3.65, 2.8, 0.4, "v3", 14, MUTE)
text(s, 0.7, 4.4, 5.6, 2.0, [
    ("The 55 N interlock compares the measured force. A broken sensor reads 0 N, so v2 keeps driving down until a timeout.", {"after": 10}),
    ("v3 watches Z position instead. If the tool goes deeper than the expected contact height, it stops.", {"after": 0})], 15, spacing=1.12)
pic(s, FIG("detect.png"), 6.7, 2.2, 6.1, 3.6, center=False)
sim(s, 0.7, 6.6)
num(s)
notes(s, "두 번째는 힘 센서, 로드셀 선이 끊기는 경우입니다. 끊긴 센서는 0 뉴턴을 읽습니다. v2는 아직 안 닿았다고 생각하고 계속 내려가고, 칩에 실제로 514 뉴턴이 걸립니다. "
         "55 뉴턴 과하중 인터록이 있었는데 왜 안 막았느냐. 그 인터록이 바로 그 고장 난 센서 값을 보고 있었기 때문입니다. 센서가 죽으면 그 센서를 쓰는 안전장치도 같이 죽습니다. "
         "그래서 v3는 힘이 아니라 위치를 봅니다. 닿을 거라고 예상한 높이보다 더 내려가면 멈춥니다. 오른쪽 그래프는 고장 종류별로 멈추기까지 걸린 시간인데, 로그 축이라 차이가 수십 배에서 백 배 이상입니다.")

# 8 ------------------------------------------------------------------ I-02
s = new()
head(s, "One noise spike on the load cell was enough to bond an empty tool", "Sensing")
pic(s, FIG("contact.png"), 0.6, 1.95, 7.6, 4.5, center=False)
text(s, 8.7, 2.15, 4.1, 4.3, [
    (f"Over 200 runs with heavy impulse noise, v2 finished **{nd('emi_high/v2'):.1f} %** of bonds with no die on the tool, and reported them as done.", {"after": 14}),
    ("v2 called contact on a single sample above 0.3 N, then never checked that vacuum actually held a die.", {"after": 14}),
    ("Turning on only the contact filter (5-sample mean, 3 in a row) took it to 0 %. That one flag was the whole cause.", {"after": 0})], 15.5, spacing=1.12)
sim(s, 0.7, 6.6)
num(s)
notes(s, "다음은 센싱 문제입니다. v2는 로드셀 샘플 하나가 0.3 뉴턴을 넘으면 닿았다고 판단했습니다. 그런데 순간 잡음 하나가 0.3을 넘으면, 허공에서 진공을 켜고 다이를 집었다고 생각합니다. "
         "200번 반복해 보니 잡음이 심한 조건에서 85퍼센트가 다이 없이 접합을 끝까지 진행했고, 장비는 완료라고 표시했습니다. "
         "회색 막대가 핵심인데요, v2에 접촉 필터 스위치 하나만 켰더니 0퍼센트가 됐습니다. 원인이 정확히 그 판정 로직 하나였다는 걸 이렇게 확인할 수 있었습니다.")

# 9 ------------------------------------------------------------------ I-04
s = new()
head(s, "Molten solder can't carry 20 N, but v2 kept pushing until the cap was gone", "Process control")
pic(s, FIG("collapse.png"), 0.6, 1.95, 7.8, 4.5, center=False)
text(s, 8.85, 2.1, 4.0, 1.2, [(f"100 → {I04['v3'][0]:.0f} %", {"size": 40, "font": LAT_B, "after": 0})], 40)
text(s, 8.85, 2.95, 4.0, 0.4, "cap collapse, default recipe (300 °C, 20 N)", 13, MUTE)
text(s, 8.85, 3.75, 4.0, 2.7, [
    ("v3 detects the melt from the interface estimate, drops to 6 N, and holds the tool height once collapse reaches the target.", {"after": 14}),
    (f"It is not a cure-all. At 330 °C and 50 N, v3 still bridges ({I04['v3'][1]:.1f} %). That corner has to be blocked in the recipe.", {"after": 0})], 15, spacing=1.12)
sim(s, 0.7, 6.6)
num(s)
notes(s, "이건 솔더 높이 그래프입니다. 세로축이 높이, 빨간 선 아래로 가면 옆 범프와 붙는 브리지입니다. "
         "v2는 솔더가 녹은 뒤에도 20 뉴턴으로 계속 눌러서, 녹자마자 0까지 떨어집니다. 시험한 레시피 네 개가 전부 100퍼센트였습니다. "
         "v3는 칩 아래 온도 추정값으로 녹는 순간을 잡아서 힘을 6 뉴턴으로 낮추고, 목표 높이에 오면 위치를 고정합니다. 61퍼센트에서 멈췄습니다. "
         "다만 330도에 50 뉴턴처럼 세게 누르면 v3도 브리지가 납니다. 이건 제어가 아니라 레시피에서 막아야 할 영역이라고 판단했습니다.")

# 10 ----------------------------------------------------------------- I-09
s = new()
head(s, "My first v3 failed this test too: the setpoint ran away from the heater", "Process control")
pic(s, FIG("thermal.png"), 0.6, 1.95, 7.8, 4.5, center=False)
text(s, 8.85, 2.15, 4.0, 4.3, [
    ("I asked for 60 K/s. The heater can do about 25 K/s at full power.", {"after": 14}),
    (f"v2's setpoint (dashed) reached 400 °C in 6 s and left the heater {th60[0]['sp_meas_gap_max_C']:.0f} °C behind. My first v3, with feedforward and anti-windup, did no better. The test script caught it.", {"after": 14}),
    (f"Adding a reference governor, which only raises the setpoint as fast as the remaining power allows, cut the gap to **{th60[1]['sp_meas_gap_max_C']:.1f} °C**.", {"after": 0})], 15, spacing=1.12)
sim(s, 0.7, 6.6)
num(s)
notes(s, "이건 제가 만든 v3도 처음엔 틀렸던 사례입니다. 히터가 최대 출력으로 낼 수 있는 속도는 초당 25도 정도인데, 60도로 올리라고 요청했습니다. "
         "점선이 목표값입니다. v2의 목표값은 6초 만에 400도에 가 버리고, 실제 히터는 한참 뒤에서 따라옵니다. 차이가 152도까지 벌어졌습니다. "
         "처음 만든 v3는 피드포워드와 안티와인드업을 넣었는데도 똑같았습니다. 검증 스크립트를 처음 돌렸을 때 이게 드러났습니다. 목표 자체가 불가능한 궤적이었던 거죠. "
         "그래서 남은 출력 여유만큼만 목표를 올리는 기준 거버너를 넣었고, 파란 선처럼 목표와 실제가 붙어서 올라가게 됐습니다.")

# 11 ----------------------------------------------------------------- S-01 remelt map
s = new()
head(s, "In a sequential stack the bottom joint melts four times, and no controller fix stops it", "Stacking")
def grid(x0, y0, title, cols_, cells, results, sub):
    text(s, x0, y0, 5.6, 0.4, title, 16, INK, LAT_B, after=0)
    text(s, x0, y0 + 0.38, 5.6, 0.4, sub, 12, MUTE, after=0)
    cw, ch, gx = 0.74, 0.5, 0.08
    for j, c in enumerate(cols_):
        text(s, x0 + 0.55 + j * (cw + gx), y0 + 0.95, cw, 0.3, c, 11, MUTE, align=PP_ALIGN.CENTER, after=0)
    text(s, x0 + 0.55 + len(cols_) * (cw + gx) + 0.1, y0 + 0.95, 1.2, 0.3, "collapse", 11, MUTE, after=0)
    for r in range(4):
        L = 4 - r; y = y0 + 1.3 + r * (ch + gx)
        text(s, x0, y + 0.12, 0.5, 0.3, f"L{L}", 12, MUTE, after=0)
        for j in range(len(cols_)):
            kind = cells(L, j)
            sh = rect(s, x0 + 0.55 + j * (cw + gx), y, cw, ch, MELT if kind == "melt" else TACK if kind == "tack" else WHITE, None if kind else LINE)
            if kind: label(sh, kind, 10.5)
        res = results[L - 1]
        text(s, x0 + 0.55 + len(cols_) * (cw + gx) + 0.1, y + 0.1, 1.4, 0.35, f"{res['collapse']} %", 14,
             V2 if res["collapse"] >= 85 else INK, LAT_B if res["collapse"] >= 85 else LAT, after=0)
grid(0.7, 2.0, "Sequential TCB (v3)", ["bond 1", "bond 2", "bond 3", "bond 4"], lambda L, j: "melt" if j + 1 >= L else "",
     j4["v3_seq"], "every bond reheats the joints underneath")
grid(7.0, 2.0, "Tack, then one gang reflow (v3)", ["tack 1", "tack 2", "tack 3", "tack 4", "reflow"],
     lambda L, j: "melt" if j == 4 else ("tack" if j + 1 == L else ""), j4["v3_gang"], "200 °C tack below the melting point, 255 °C reflow once")
text(s, 0.7, 5.85, 12, 0.8, [
    (f"Even with all seven fixes on, L1 melts {j4['v3_seq'][0]['remelt']} times and ends at {j4['v3_seq'][0]['collapse']} %, a bridge. The height hold only protects the layer being bonded; "
     "the damage happens to layers the controller isn't looking at.", {"after": 0})], 15, spacing=1.12)
sim(s, 0.7, 6.6)
num(s)
notes(s, "여기가 오늘 가장 중요한 장면입니다. 왼쪽은 v3로 네 장을 차례로 쌓을 때, 각 층이 언제 녹는지를 표시한 겁니다. 주황색 칸이 녹은 순간입니다. "
         "1층은 자기를 붙일 때 한 번, 2층 붙일 때 또 한 번, 결국 네 번 녹습니다. 녹을 때마다 위에서 누르는 힘을 받으니까 붕괴율이 88퍼센트, 브리지가 됩니다. "
         "중요한 건 이게 v3, 즉 스위치 일곱 개를 다 켠 상태라는 점입니다. v3의 높이 고정은 지금 붙이는 층만 지킵니다. 망가지는 건 제어기가 보고 있지 않은 아래층입니다. 그래서 제어로는 안 풀린다고 결론 내렸습니다. "
         "오른쪽은 공정 순서를 바꾼 경우입니다. 각 층은 녹는점보다 낮은 200도에서 살짝 눌러 자리만 잡아 두고, 다 쌓은 뒤에 한 번만 녹입니다. 모든 층이 딱 한 번 녹고, 붕괴율이 30퍼센트로 같아집니다.")

# 12 ----------------------------------------------------------------- S-01 result
s = new()
head(s, "Changing the process order fixed what the controller couldn't, and it gets faster as the stack grows", "Stacking")
pic(s, FIG("layers.png"), 0.6, 1.95, 7.4, 4.5, center=False)
text(s, 8.5, 2.1, 4.3, 1.2, [(f"{S['v3_seq_8']['time_s']} → {S['v3_gang_8']['time_s']} s", {"size": 40, "font": LAT_B, "after": 0})], 40)
text(s, 8.5, 2.95, 4.3, 0.4, "8-high stack, sequential vs tack + gang", 13, MUTE)
text(s, 8.5, 3.75, 4.3, 2.7, [
    (f"At 4-high, gang reflow is a little slower ({S['v3_gang']['time_s']} s vs {S['v3_seq']['time_s']} s). At 8-high it is faster, because each tack is short and the melt happens once.", {"after": 14}),
    ("This follows the idea behind MR-MUF style flows: don't melt each layer as you go. Underfill and warpage are not in my model.", {"after": 0})], 15, spacing=1.12)
sim(s, 0.7, 6.6)
num(s)
notes(s, "층별 붕괴율로 보면 이렇습니다. 주황 v2는 전 층이 100퍼센트, 회색 v3 순차는 1층만 85 선을 넘고, 파란 가접 후 일괄 리플로우는 네 층 모두 30퍼센트입니다. "
         "시간도 봤는데, 4단에서는 일괄 방식이 조금 더 깁니다. 그런데 8단에서는 460초에서 384초로 오히려 짧아집니다. 층이 많을수록 유리하다는 뜻입니다. "
         "산업에서 MR-MUF 계열이 층마다 녹이지 않는 흐름을 택한 이유를 개념적으로 재현한 셈인데, 언더필이나 휨은 제 모델에 없다는 점은 분명히 말씀드립니다.")

# 13 ----------------------------------------------------------------- S-02
s = new()
head(s, "The 1.36 μm I calculated in the mid-term came back as a stacking defect", "Stacking")
pic(s, FIG("align.png"), 0.6, 1.95, 7.4, 4.5, center=False)
text(s, 8.5, 2.1, 4.3, 1.2, [(f"{mv2['mean_worst_um']} → {mv3['mean_worst_um']} μm", {"size": 40, "font": LAT_B, "after": 0})], 40)
text(s, 8.5, 2.95, 4.3, 0.4, f"worst layer, 4-high, 50 seeds · fails {mv2['exceed_1um']}/50 → {mv3['exceed_1um']}/50", 13, MUTE)
text(s, 8.5, 3.75, 4.3, 2.7, [
    ("In the mid-term FEA, the head shifted sideways 1.36 μm at 50 N. For one die that was inside the budget.", {"after": 14}),
    ("Aligning each die to the one below adds that shift again on every layer. v3 aligns every layer to the substrate fiducial and offsets the expected shift in advance.", {"after": 0})], 15, spacing=1.12)
sim(s, 0.7, 6.6)
num(s)
notes(s, "적층 두 번째 문제는 정렬입니다. 중간 과제 구조 해석에서, 50 뉴턴으로 누를 때 헤드가 옆으로 1.36 마이크로미터 밀린다는 값을 계산했습니다. 칩 한 장일 때는 허용 범위 안이었습니다. "
         "그런데 v2처럼 바로 아래 칩을 기준으로 맞추면, 그 밀림이 층마다 더해집니다. 주황 선처럼 8층에서는 4.8 마이크로미터까지 갑니다. "
         "v3는 모든 층을 기판의 기준 마크에 맞추고, 레시피 힘에서 예상되는 밀림만큼 미리 반대로 옮겨 둡니다. 50번 반복에서 최악층 평균 2.25가 0.21이 됐고, 불합격 50번이 0번이 됐습니다. "
         "중간에서 계산하고 끝났다고 생각한 숫자가 기말에서 결함 원인으로 돌아온 거라 개인적으로 가장 기억에 남는 결과입니다.")

# 14 ----------------------------------------------------------------- UI
s = new()
head(s, "Everything above can be replayed in a browser, with no install", "The twin")
pic(s, SHOT("ui_run_gang_c.png"), 0.7, 1.85, 11.9, 4.55)
text(s, 0.7, 6.5, 11.9, 0.4, f"{WEB}   ·   operate · v2 vs v3 · process window · defect atlas   ·   CSV log, alarms with cause and action, RESET to recover", 12.5, MUTE, align=PP_ALIGN.CENTER)
num(s)
notes(s, "지금까지 보여드린 결과는 전부 이 웹 화면에서 그대로 재현할 수 있습니다. 설치 없이 주소만 열면 됩니다. "
         "가운데가 중간 과제 CAD 97개 부품이 공정에 맞춰 움직이는 3D이고, 아래가 온도, 힘, 솔더 높이 그래프, 오른쪽이 적층 단면과 판정입니다. "
         "경보가 뜨면 원인과 조치가 같이 나오고, RESET으로 원점에 돌아옵니다. 비교 탭에서는 같은 시드로 v2와 v3를 나란히 돌려 볼 수 있습니다. 화면의 숫자와 보고서의 숫자는 같은 엔진 코드에서 나옵니다.")

# 15 ----------------------------------------------------------------- limits
s = new()
head(s, "What this twin can't tell you", "Limits")
items = [("No hardware validation.", "Thermal and force values come from my mid-term calculations; IMC, wetting and self-alignment are assumed. Read v2 vs v3 as a relative comparison, not as machine specs."),
         ("Defects it can't produce.", "Warpage opens and die cracks don't appear. A warpage model is the next step."),
         ("Problems that are still there.", "TAL during cooling, overcollapse at 330 °C / 50 N, and CTE offset away from a 150 °C chuck."),
         ("Out of scope.", "Hybrid bonding needs a different plant model. NCF and underfill aren't modelled.")]
for i, (a, b) in enumerate(items):
    y = 2.1 + i * 1.12
    text(s, 0.7, y, 3.6, 0.9, a, 17, INK, LAT_B)
    text(s, 4.4, y + 0.02, 8.3, 0.95, b, 15, INK, spacing=1.12)
num(s)
notes(s, "한계도 분명히 말씀드리겠습니다. 실제 장비로 검증하지 않았습니다. 열과 힘 값은 중간 과제 계산값이고, IMC나 자기정렬은 가정값입니다. 그래서 v2와 v3의 상대 비교로 봐 주셔야 하고, 절대값을 장비 성능으로 읽으면 안 됩니다. "
         "휨에 의한 불량이나 칩 크랙은 지금 모델에서 안 나옵니다. 고친 뒤에도 남은 문제가 세 개 있고, 하이브리드 본딩은 솔더가 없어서 아예 다른 모델이 필요합니다.")

# 16 ----------------------------------------------------------------- close
s = new(True)
text(s, 0.9, 1.4, 11.5, 3.2, "Fixing everything I could in the controller is what showed me which problem wasn't a control problem.", 36, WHITE, LAT_B, spacing=1.05)
text(s, 0.9, 4.2, 11.0, 1.4, [
    ("A sensor fault takes down every safety check that reads that sensor.", {"after": 8}),
    ("A number from one design stage becomes an input to the next.", {"after": 0})], 18, RGBColor(0xC9, 0xD1, 0xDA), spacing=1.1)
text(s, 0.9, 6.3, 11.5, 0.4, f"{WEB}   ·   github.com/Myoungm/TCB_DigitalTwin_v3", 14, RGBColor(0x9A, 0xA3, 0xAD))
notes(s, "정리하겠습니다. 제어기에서 고칠 수 있는 건 다 고쳐 봤기 때문에, 오히려 무엇이 제어 문제가 아닌지 알 수 있었습니다. 아래층 재용융은 공정 순서를 바꿔야 풀리는 문제였습니다. "
         "그 밖에 두 가지를 배웠습니다. 센서가 고장 나면 그 센서를 읽는 안전장치도 함께 죽는다는 것, 그리고 한 단계에서 계산한 숫자는 다음 단계의 입력이 된다는 것입니다. "
         "웹 주소와 저장소는 화면에 있습니다. 들어 주셔서 감사합니다.")

prs.save(OUT); print("saved", OUT, len(prs.slides), "slides")
