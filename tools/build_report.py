"""기술 보고서(논문 형식) 생성: verify/results.json + report/figs_paper + report/shots → report/TCB_DigitalTwin_v3_기술보고서.docx
흑백, 단일 단, 번호 매긴 절·표·그림·식, 참고문헌. 본문 수치는 results.json에서 직접 읽는다."""
import json, os, re
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, "verify", "results.json"), encoding="utf-8"))
FIG = lambda n: os.path.join(ROOT, "report", "figs_paper", n)
SHOT = lambda n: os.path.join(ROOT, "report", "shots", n)
OUT = os.path.join(ROOT, "report", "TCB_DigitalTwin_v3_기술보고서.docx")
KO, LAT = "바탕", "Times New Roman"
URL, WEB = "https://github.com/Myoungm/TCB_DigitalTwin_v3", "https://myoungm.github.io/TCB_DigitalTwin_v3/"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.5); sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.3)
W = 21.0 - 5.0


def font(obj, size=None, bold=None, italic=None):
    obj.font.name = LAT
    rpr = obj.element.get_or_add_rPr() if hasattr(obj, "element") else obj._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None: rf = OxmlElement("w:rFonts"); rpr.append(rf)
    rf.set(qn("w:eastAsia"), KO); rf.set(qn("w:ascii"), LAT); rf.set(qn("w:hAnsi"), LAT)
    if size: obj.font.size = Pt(size)
    if bold is not None: obj.font.bold = bold
    if italic is not None: obj.font.italic = italic


st = doc.styles
font(st["Normal"], 10)
pf = st["Normal"].paragraph_format; pf.space_after = Pt(0); pf.line_spacing = 1.45
for name, size in (("Heading 1", 11.5), ("Heading 2", 10.5)):
    s = st[name]; font(s, size, True); s.font.color.rgb = None
    s.element.rPr.find(qn("w:color")) is not None and s.element.rPr.remove(s.element.rPr.find(qn("w:color")))
    s.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 9); s.paragraph_format.space_after = Pt(5)
    s.paragraph_format.keep_with_next = True; s.paragraph_format.line_spacing = 1.2
font(st["Caption"], 9, False, False); st["Caption"].font.color.rgb = None
for e in st["Caption"].element.rPr.findall(qn("w:color")): st["Caption"].element.rPr.remove(e)


def runs(p, text, size=None):
    """**굵게**, _기울임_ 지원"""
    for tok in re.split(r"(\*\*[^*]+\*\*|_\{[^}]+\})", text):
        if not tok: continue
        if tok.startswith("**"): r = p.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("_{"): r = p.add_run(tok[2:-1]); r.font.subscript = True
        else: r = p.add_run(tok)
        font(r, size)
    return p


def P(text, indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=None, after=3):
    p = runs(doc.add_paragraph(), text, size); p.alignment = align
    p.paragraph_format.first_line_indent = Cm(0.5) if indent else None
    p.paragraph_format.space_after = Pt(after)
    return p


def H(text, lv=1):
    h = doc.add_heading("", lv); runs(h, text); return h


def borders_3line(t):
    tblPr = t._element.tblPr; b = OxmlElement("w:tblBorders")
    for e, sz in (("top", "12"), ("bottom", "12"), ("left", None), ("right", None), ("insideH", None), ("insideV", None)):
        x = OxmlElement(f"w:{e}")
        if sz: x.set(qn("w:val"), "single"); x.set(qn("w:sz"), sz); x.set(qn("w:color"), "000000")
        else: x.set(qn("w:val"), "nil")
        b.append(x)
    tblPr.append(b)


def cell_bottom(c):
    tcPr = c._element.get_or_add_tcPr(); b = OxmlElement("w:tcBorders"); x = OxmlElement("w:bottom")
    x.set(qn("w:val"), "single"); x.set(qn("w:sz"), "6"); x.set(qn("w:color"), "000000"); b.append(x); tcPr.append(b)


tno = [0]
def T(caption, rows, widths, size=8.5, align=None):
    tno[0] += 1
    c = doc.add_paragraph(style="Caption"); runs(c, f"**표 {tno[0]}.** {caption}", 9)
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER; c.paragraph_format.space_before = Pt(6); c.paragraph_format.space_after = Pt(3)
    c.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.alignment = WD_TABLE_ALIGNMENT.CENTER; borders_3line(t)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cl = t.cell(i, j); cl.width = Cm(widths[j]); cl.text = ""
            p = cl.paragraphs[0]; p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.line_spacing = 1.15; p.paragraph_format.keep_with_next = i < len(rows) - 1
            if align and align[j] == "c": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            runs(p, f"**{val}**" if i == 0 and val else str(val), size)
            if i == 0: cell_bottom(cl)
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(4)
    return t


fno = [0]
def F(path, caption, width=13.5):
    fno[0] += 1
    doc.add_picture(path, width=Cm(width)); pic = doc.paragraphs[-1]
    pic.alignment = WD_ALIGN_PARAGRAPH.CENTER; pic.paragraph_format.keep_with_next = True; pic.paragraph_format.space_before = Pt(6)
    c = doc.add_paragraph(style="Caption"); runs(c, f"**그림 {fno[0]}.** {caption}", 9)
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER; c.paragraph_format.space_after = Pt(8)
    return fno[0]


eno = [0]
def EQ(expr):
    eno[0] += 1
    p = doc.add_paragraph(); p.paragraph_format.tab_stops.add_tab_stop(Cm(W / 2), WD_TAB_ALIGNMENT.CENTER)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(W), WD_TAB_ALIGNMENT.RIGHT)
    p.paragraph_format.space_before = Pt(3); p.paragraph_format.space_after = Pt(3)
    runs(p, "\t" + expr + f"\t({eno[0]})")
    return eno[0]


def pagebreak(): doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------- 수치
I01, I02, I03, I04 = R["I01_door"], R["I02_contact"], R["I03_tal"], R["I04_collapse"]
I05, I06, I07, I08, I09, I10 = R["I05_tc_detach"], R["I06_heater_open"], R["I07_loadcell_break"], R["I08_recovery"], R["I09_thermal"], R["I10_cte"]
S = R["S_stack"]; mc = S["align_mc"]
pct = lambda k: I02[k]["no_die_bond"] / I02[k]["runs"] * 100
nd_n2, nd_h2, nd_n3, nd_h3 = pct("emi_normal/v2"), pct("emi_high/v2"), pct("emi_normal/v3"), pct("emi_high/v3")
th15 = I09["v2"]["300C_15Kps"], I09["v3"]["300C_15Kps"]; th60 = I09["v2"]["300C_60Kps"], I09["v3"]["300C_60Kps"]
j4 = {k: S[k]["joints"] for k in ("v2_seq", "v3_seq", "v3_gang")}
mv2, mv3 = mc["relative(v2)"], mc["global+comp(v3)"]
sw = S["sweep_bottom"]

# ================================================================= 제목·초록
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(6)
runs(p, "단일 다이 TCB 장비의 HBM 적층 확장에 대한\n디지털 트윈 기반 결함 분석과 제어·공정 개선", 16); p.runs[0].bold = True
p.paragraph_format.line_spacing = 1.3; p.paragraph_format.space_after = Pt(6)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
runs(p, "Digital-Twin-Based Fault Analysis and Control/Process Improvement for Extending a Single-Die TCB Bonder to HBM Stacking", 10.5)
p.runs[0].italic = True; p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; runs(p, "정명진 (20251325)", 10.5)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; runs(p, "UNIST · 첨단패키징 기말고사 대체 보고서 · 2026년 12월 9일", 9)
p.paragraph_format.space_after = Pt(14)

def abstract(head, text, kw_head, kw):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; runs(p, f"**{head}**", 10); p.paragraph_format.space_after = Pt(3)
    p = runs(doc.add_paragraph(), text, 9.5); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = p.paragraph_format.right_indent = Cm(0.8); p.paragraph_format.line_spacing = 1.3
    p = runs(doc.add_paragraph(), f"**{kw_head}** {kw}", 9.5); p.paragraph_format.left_indent = p.paragraph_format.right_indent = Cm(0.8)
    p.paragraph_format.space_before = Pt(3); p.paragraph_format.space_after = Pt(10)

abstract("요 약",
         "중간 과제에서 설계한 단일 다이 열압착 본딩(TCB) 장비와 그 제어기(v2)를 1 ms 고정 스텝의 결정론적 디지털 트윈으로 이식하고, HBM 적층 공정 조건에서 고장 주입과 몬테카를로 실행으로 결함을 탐색하였다. "
         "플랜트 모델은 고정한 채 제어기만 교체하는 비교 구조와, 개선 항목을 7개 플래그로 분리하는 제거 실험(ablation)을 통해 각 수정의 효과를 독립적으로 측정하였다. "
         f"탐색 결과 안전 5건, 센싱·공정 제어 5건, 적층 3건의 결함을 확인하였다. 개선 제어기(v3)는 열전대 이탈 시 히터 최고 온도를 {I05['v2']['true_heater_max_C']:.0f} °C에서 {I05['v3']['true_heater_max_C']:.0f} °C로, "
         f"로드셀 단선 시 실제 하중을 {I07['v2']['true_force_max_N']:.0f} N에서 {I07['v3']['true_force_max_N']:.1f} N으로 제한하였고, 임펄스 잡음 하의 빈 툴 본딩을 {nd_h2:.1f} %에서 0 %로, 기본 레시피의 솔더 붕괴율을 {I04['v2'][0]:.0f} %에서 {I04['v3'][0]:.0f} %로 낮추었다. "
         f"그러나 순차 TCB 적층에서 최하층 접합부의 반복 재용융({j4['v3_seq'][0]['remelt']}회, 붕괴 {j4['v3_seq'][0]['collapse']} %)은 제어로 해소되지 않았으며, 가접 후 일괄 리플로우로 공정 순서를 바꾸었을 때 모든 층이 1회 용융, 붕괴 {j4['v3_gang'][0]['collapse']} %로 균일해졌다. "
         f"또한 중간 과제의 구조 해석값인 본딩 시프트 1.36 μm @ 50 N이 적층 정렬 오차의 누적 원인임을 확인하고, 기판 기준 정렬과 시프트 선보상으로 4단 최악층 오차를 {mv2['mean_worst_um']} μm에서 {mv3['mean_worst_um']} μm로 줄였다. "
         "모든 수치는 모델 내 상대 비교이며 실측 검증은 수행하지 않았다.",
         "주제어:", "열압착 본딩, HBM, 디지털 트윈, 고장 주입, 기준 거버너, 재용융, 일괄 리플로우")
abstract("Abstract",
         "The single-die thermo-compression bonding (TCB) machine and controller (v2) designed in the mid-term project were ported into a deterministic digital twin with a 1 ms fixed step "
         "and stressed under HBM stacking conditions using fault injection and Monte Carlo runs. Keeping the plant model fixed and swapping only the controller, with seven flags isolating each change, "
         f"allowed the effect of every fix to be measured separately. Thirteen defects were found (five safety, five sensing/process control, three stacking). The revised controller (v3) limited the heater to {I05['v3']['true_heater_max_C']:.0f} °C "
         f"after thermocouple detachment (v2: {I05['v2']['true_heater_max_C']:.0f} °C), capped the true force at {I07['v3']['true_force_max_N']:.1f} N after a load-cell break (v2: {I07['v2']['true_force_max_N']:.0f} N), eliminated no-die bonding under impulse noise, "
         f"and reduced cap collapse from {I04['v2'][0]:.0f} % to {I04['v3'][0]:.0f} %. Repeated remelting of the bottom joint in sequential stacking could not be fixed by control; switching to tack bonding followed by a single gang reflow "
         f"gave uniform {j4['v3_gang'][0]['collapse']} % collapse with one melt per joint. The mid-term bonding-shift estimate (1.36 μm at 50 N) was identified as the source of cumulative misalignment; "
         f"substrate-referenced alignment with shift pre-compensation reduced the worst-layer error from {mv2['mean_worst_um']} to {mv3['mean_worst_um']} μm. All results are relative comparisons within the model.",
         "Keywords:", "thermo-compression bonding, HBM, digital twin, fault injection, reference governor, remelting, gang reflow")

# ================================================================= 1. 서론
H("1. 서론")
P("HBM은 DRAM 다이를 8~12단 수직 적층하여 대역폭을 확보하는 메모리로, 적층 과정에서 동일한 접합이 층 수만큼 반복된다[1]. 열압착 본딩(TCB)은 다이를 한 장씩 가압·가열하여 접합하므로 미세 피치 범프에 적합하나, "
  "적층에서는 위층 접합 시의 열과 하중이 이미 접합된 아래층에 전달된다는 점에서 단일 다이 공정과 근본적으로 다르다. 따라서 단일 다이 조건에서 검증된 장비가 적층 조건에서도 안전하고 일관된 품질을 내는지는 별도로 확인해야 한다.")
P("본 연구의 출발점은 중간 과제에서 설계한 TCB 장비(이하 v2)이다. v2는 플렉셔 기반 하중 경로(강성 24.87 N/mm), AlN 펄스 히터, 2-노드 열 모델, 광학 정렬 프로브와 PID 온도·PI 하중 제어기를 갖추었으나, "
  "정상 시나리오에서만 검증되었고, 단일 다이만을 다루었으며, 일부 판단에 실제 장비에서는 측정할 수 없는 계면 온도를 사용하였다. 이 세 가지 한계는 장비를 적층 공정으로 확장할 때 그대로 위험 요인이 된다.")
P("본 연구는 v2를 디지털 트윈[2]으로 이식하여 “v2로 HBM을 적층하면 무엇이 실패하며, 그 원인이 제어·안전 설계에 있는가 공정 전략에 있는가”를 묻는다. 기여는 세 가지이다. "
  "첫째, 플랜트를 고정하고 제어기만 교체하며 개선 항목을 플래그로 분리하는 비교 구조를 구성하여, 개선 효과를 항목별로 귀속시켰다. "
  "둘째, 센서·액추에이터 고장과 잡음을 운전 중 주입하는 시험 체계로 13건의 결함을 정량화하고 수정 전후를 동일 난수 시드에서 비교하였다. "
  "셋째, 적층 고유 결함 중 제어로 해소되지 않는 문제를 식별하고 공정 순서 변경으로 해결함으로써, 제어 개선과 공정 개선의 경계를 실험적으로 제시하였다.")
P("2장은 관련 배경을, 3장과 4장은 플랜트 모델과 제어기를, 5장은 검증 방법을 다룬다. 6장에서 결과를 제시하고 7장에서 고찰하며, 8장과 9장에서 한계와 결론을 정리한다.")

# ================================================================= 2. 배경
H("2. 관련 배경")
H("2.1 적층 접합 공정", 2)
P("HBM 적층의 대표적 흐름은 층마다 비전도성 필름(NCF)과 함께 TCB로 완전 접합하는 순차 방식과, 각 층을 임시로 고정한 뒤 일괄 리플로우하고 몰딩 언더필로 채우는 방식(MR-MUF 계열)으로 나뉜다[1]. "
  "전자는 층별 공정 제어가 용이하나 아래층이 반복 가열되고, 후자는 접합부가 1회만 용융되는 대신 자기정렬과 휨 관리에 의존한다. 본 연구는 언더필·NCF의 재료 거동은 모델에 포함하지 않고, 용융 횟수와 하중 이력이라는 공정 구조적 차이만을 비교한다.")
H("2.2 제약 하 온도 제어와 상태 추정", 2)
P("구동기 포화가 있는 PID 제어에서 적분 포화(windup)는 오버슈트의 주요 원인이며 안티와인드업으로 완화된다[3]. 그러나 설정치 자체가 구동기가 추종할 수 있는 속도를 넘으면 안티와인드업만으로는 추종 오차를 막을 수 없고, "
  "설정치를 제약 만족 범위 안에서 수정하는 기준 거버너(reference governor)가 필요하다[4], [5]. 직접 측정이 불가능한 다이-기판 계면 온도는 측정 가능한 히터 온도와 모델로 추정할 수 있으며[6], 본 연구의 유지 시간 제어와 용융 감지는 이 추정치에 기반한다.")
H("2.3 장비 안전 기능", 2)
P("기계 안전 규격은 보호 장치가 해제된 후 자동 재기동을 금지하고, 안전 기능의 진단 범위를 고려하여 설계할 것을 요구한다[7], [8]. 특히 안전 기능이 감시 대상과 동일한 센서에 의존하면 그 센서의 고장이 공통 원인 고장(common-cause failure)이 되어 안전 기능도 함께 상실된다. "
  "6.1절의 로드셀 단선과 열전대 이탈 결과는 이 원칙의 직접적인 사례이다.")

# ================================================================= 3. 시스템 모델
H("3. 시스템 모델")
H("3.1 구조", 2)
P("디지털 트윈은 플랜트, 센서, 제어기, 판정, 고장 주입의 다섯 요소로 구성된다(그림 1). 제어기는 실제 장비에서 측정 가능한 신호(히터 열전대, 로드셀, Z 엔코더, 툴 높이 센서, 진공 압력)만을 입력으로 받고, "
  "플랜트가 가진 참값(계면 온도, 실제 하중, 솔더 높이)은 품질 판정에만 사용한다. 시뮬레이션은 1 ms 고정 스텝으로 진행하며 모든 잡음은 시드가 고정된 의사난수로 생성한다. "
  f"동일 입력에 대한 재실행 결과는 {R['determinism']['rows']:,}개 로그 행 전체가 일치하였다.")
F(FIG("arch.png"), "디지털 트윈 구성. 플랜트는 v2와 v3에서 동일하며 제어기만 교체된다.", 14.5)
P("공정 엔진(engine.js)은 웹 사용자 인터페이스와 검증 스크립트(verify/issues.js)가 공유한다. 따라서 화면에서 재현한 시나리오와 본 보고서의 수치는 동일한 코드 경로에서 산출된다. "
  "3D 화면은 중간 과제 CAD 97개 부품을 삼각형 메시로 변환하여 공정 상태에 따라 구동하며, 화면 구성은 부록 B에 수록하였다.")
H("3.2 플랜트", 2)
P("열 모델은 히터 노드와 계면 노드로 이루어진 2-노드 집중 정수 모델이다. 히터 최대 출력 200 W, 히터 열용량 6.1 J/K는 중간 과제 계산값이며, 히터 열전대는 0.3 s의 1차 지연을 가진다. "
  "출력 포화 시 달성 가능한 최대 승온 속도는 식 (1)로 주어지며, 본 파라미터에서 약 25 K/s이다.")
EQ("(dT_{h}/dt)_{max} = (P_{max} − P_{loss}(T_{h})) / C_{h}")
P("하중 경로는 플렉셔 강성으로 Z 변위와 접촉 하중을 연결하고, 로드셀 신호에는 가우시안 잡음과 확률적 임펄스 잡음(0.15~0.45 N)을 더한다. 솔더 캡(초기 높이 h_{0} = 15 μm, SnAg, 액상선 221 °C)은 계면 온도가 액상선을 넘으면 하중에 따라 붕괴하며, "
  "붕괴율 c를 식 (2)로 정의한다.")
EQ("c = (h_{0} − h) / h_{0} × 100 %")
P("IMC 두께는 용융 시간에 대한 포물선 성장 법칙을, CTE 불일치는 유기 기판 16 ppm/K와 실리콘 2.6 ppm/K의 차이를 사용하였다. IMC 성장 계수와 자기정렬 시상수는 문헌 범위에서 정한 가정값이다.")
H("3.3 N단 적층 모델", 2)
P("N단 적층에서는 접합된 층들을 다이 두께 0.1 mm의 열 사슬로 연결하고, 각 접합부가 온도, 솔더 높이, 용융 횟수, 누적 TAL, IMC 두께, 기판 기준 위치를 독립적으로 유지한다. "
  "위층 가열 시 전달된 열로 아래 접합부가 액상선을 넘으면 용융 횟수가 증가하며, 이때 위층에 가해지는 본딩 하중이 아래 접합부에도 작용하여 추가 붕괴가 발생한다. "
  "일괄 리플로우 단계에서는 척 온도를 올려 전 접합부를 동시에 용융시키고, 표면장력에 의한 자기정렬을 시상수 2 s, 잔류 오차 0.15 μm의 1차 수렴으로 모사한다.")
P("가압 중 헤드의 횡방향 변위(본딩 시프트)는 중간 과제 rev B 구조 해석값 1.36 μm @ 50 N을 하중에 비례시켜 적용한다. 층 i를 바로 아래 다이 기준으로 정렬하면 시프트가 식 (3)과 같이 누적된다.")
EQ("e_{i} = Σ_{k=1…i} δ_{k} + ε_{i},     δ_{k} = 1.36 μm × F_{k} / 50 N")
H("3.4 판정 지표", 2)
P("판정 기준은 표 1과 같다. 정렬 허용치는 PBL 강의 자료의 ±1 μm를, 불량 유형은 칩렛 기술 강의 자료의 분류를 따랐다[9].")
T("접합 품질 판정 기준", [
    ["지표", "정의", "판정"],
    ["붕괴율 c", "식 (2)", "c ≥ 85 %: 브리지, 목표 50 %"],
    ["TAL", "계면 온도가 221 °C를 넘은 누적 시간", "목표 5 s"],
    ["IMC 두께", "포물선 성장, 재용융 시 누적", "3 μm 초과 시 취성 위험"],
    ["정렬 오차", "기판 기준 절대 위치 오차", "1 μm 초과 시 불합격"],
    ["미접합", "가열 시점에 다이가 있었으나 계면이 액상선 미도달", "불량"],
    ["빈 툴 본딩", "다이 없이 본딩 시퀀스를 완료", "불량(미검출 시 치명)"]], [2.6, 7.4, 6.0])

# ================================================================= 4. 제어기
H("4. 제어기 설계")
H("4.1 기준 제어기 v2", 2)
P("v2는 히터 열전대를 궤환하는 PID 온도 제어, 로드셀을 궤환하는 PI 하중 제어, 그리고 PICKUP → ALIGN → APPROACH → SEARCH → LOAD → HEAT → HOLD → COOL → RELEASE의 상태기계로 구성된다. "
  "접촉은 로드셀 단일 샘플이 0.3 N을 넘을 때 판정하고, 유지 시간은 히터가 목표 온도에 진입한 뒤 5 s로 계수한다. 안전 기능은 도어 인터록(이동 정지), 55 N 과하중 인터록, 공정 400 s 시간 초과로 한정된다.")
H("4.2 개선 제어기 v3", 2)
P("v3의 변경은 표 2의 7개 플래그로 분리된다. 모든 플래그를 끄면 v2와 동일한 코드 경로가 실행되고, 개별 플래그만 켠 실행으로 해당 항목의 기여를 측정한다.")
T("v3 개선 항목과 대응 결함", [
    ["플래그", "내용", "대응"],
    ["thermalFF", "모델 기반 피드포워드, 조건부 적분 안티와인드업, 기준 거버너, 열전대 지연 정합 설정치", "I-09"],
    ["contactFilt", "5-샘플 이동평균의 연속 3회 초과로 접촉 판정, 진공 확인 및 재시도", "I-02"],
    ["bondHeight", "용융 감지 시 하중 20 → 6 N 전환, 목표 붕괴 도달 시 툴 높이 고정", "I-04"],
    ["talHold", "계면 온도 관측기 기반 TAL 계수", "I-03"],
    ["safety", "타당성 검사, 가열 워치독, 탐색 깊이 제한, 피드홀드, 복구 시퀀스", "I-01, I-05~I-08"],
    ["pitchComp", "기판 패드 피치의 CTE 선보상(척 150 °C 기준)", "I-10"],
    ["globalAlign", "기판 글로벌 피듀셜 기준 정렬, 본딩 시프트 선보상", "S-02"]], [2.4, 11.0, 2.6])
P("온도 제어에서 기준 거버너는 매 스텝 식 (1)의 출력 여유로부터 허용 승온 속도를 계산하고, 요청 속도가 이를 넘으면 설정치 증가율을 제한한다. 또한 0.3 s 지연된 열전대와 비교되는 설정치에도 같은 지연을 적용하여, "
  "승온 중 구조적으로 발생하는 추종 오차가 적분항에 누적되지 않게 하였다. 계면 온도 관측기는 측정된 히터 온도와 투입 전력을 2-노드 모델에 입력하여 계면 온도를 추정하며, 이 추정치가 용융 감지(bondHeight)와 TAL 계수(talHold)에 사용된다.")
P("안전 기능은 감시 대상과 독립된 물리량을 사용하도록 설계하였다. 열전대의 타당성은 투입 전력으로 예측한 히터 온도와의 잔차로 판단하며(식 (4)), 로드셀의 고장은 하중이 아니라 Z 위치, 즉 예상 접촉 높이 대비 하강 깊이로 감시한다. "
  "가열 워치독은 출력 80 % 이상에서 3 s 동안 승온 속도가 2 K/s 미만이면 고장으로 판정한다. 도어 개방 시에는 가열 구간이면 히터를 즉시 차단하고 하중을 유지한 채 냉각하는 안전 중단을, 그 외 구간이면 피드홀드를 수행하며, 재개는 작업자 명령으로만 허용한다.")
EQ("|T̂_{h} − T_{meas}| > 25 K,  t > 0.5 s  ⇒  E05 (히터 차단)")
H("4.3 적층 공정 전략", 2)
P("순차 TCB는 각 층을 완전 용융 접합한다. 대안으로 구현한 가접-일괄 리플로우 전략은 각 층을 액상선 아래인 200 °C, 10 N에서 2 s간 가압하여 위치만 고정하고, 전 층 적층 후 척을 255 °C로 승온하여 모든 접합부를 1회 용융시킨다. "
  "두 전략은 동일한 v3 제어기와 플랜트에서 실행되며 레시피만 다르다.")

# ================================================================= 5. 검증 방법
H("5. 검증 방법")
P("검증 시나리오는 표 3과 같다. 단일 실행 시나리오는 특정 시점에 고장을 주입하고 정지까지의 시간, 참값 기준 최대 온도·하중, 경보 코드를 기록한다. 통계 시나리오는 시드를 바꾸어 반복 실행한다. "
  "모든 비교에서 v2와 v3는 같은 시드를 사용하므로 두 제어기는 동일한 잡음 열과 고장 시점을 경험한다. 제거 실험은 v2에 단일 플래그를 추가한 구성(예: v2+contactFilt)으로 수행하였다.")
T("검증 시나리오", [
    ["ID", "시나리오", "실행"],
    ["I-01", "가열 중 도어 3 s 개방 / 접근 중 개방 후 폐쇄", "단일"],
    ["I-02", "로드셀 평상 잡음 / 임펄스 잡음 증가", "시드 200 × 2"],
    ["I-03", "히터 설정 260~360 °C, 5 s 유지", "6조건"],
    ["I-04", "레시피 4종(300 °C·20 N 등)", "4조건"],
    ["I-05~I-07", "유지 중 열전대 이탈 / 히터 단선 / 로드셀 단선", "단일"],
    ["I-08", "비상정지 후 RESET", "단일"],
    ["I-09", "300 °C·15 K/s, 300 °C·60 K/s, 400 °C·60 K/s 승온 요청", "3조건"],
    ["I-10", "척 100~230 °C", "4조건"],
    ["S-01", "4단·8단 순차 TCB vs 가접+일괄, 1~8단 최하층 추적", "단일 + 스윕"],
    ["S-02", "8단 층별 정렬, 4단 정렬", "단일 + 시드 50"],
    ["S-03", "재용융에 따른 IMC 두께", "S-01과 동일"]], [2.0, 10.6, 3.4])

# ================================================================= 6. 결과
H("6. 결과")
P("표 4는 전체 결과를 요약한다. 이하 절에서는 결함의 원인과 수정의 효과를 항목별로 기술한다.")
T("결함별 v2/v3 비교 (동일 시드)", [
    ["ID", "결함", "v2", "v3"],
    ["I-01", "도어 개방 중 히터 유지, 폐쇄 시 자동 재기동", f"히터 {I01['v2']['heat']['heater_on_with_door_open_s']} s 유지, 즉시 재기동", "즉시 차단(E02), 수동 재개"],
    ["I-02", "임펄스 잡음에 의한 접촉 오판정, 빈 툴 본딩", f"{nd_n2:.1f} % / {nd_h2:.1f} %", f"{nd_n3:.0f} % / {nd_h3:.0f} %"],
    ["I-03", "히터 기준 유지에 따른 TAL 편차", f"{I03['v2']['TAL_spread_s']} s", f"{I03['v3']['TAL_spread_s']} s"],
    ["I-04", "용융 후 하중 유지에 의한 과붕괴", f"{I04['v2'][0]:.0f} %", f"{I04['v3'][0]:.1f} %"],
    ["I-05", "열전대 이탈 시 히터 폭주", f"{I05['v2']['true_heater_max_C']:.0f} °C, 미검출", f"{I05['v3']['true_heater_max_C']:.0f} °C, {I05['v3']['detect_after_s']} s"],
    ["I-06", "히터 단선 검출 지연", f"{I06['v2']['stop_after_s']} s ({I06['v2']['alarm']})", f"{I06['v3']['stop_after_s']} s ({I06['v3']['alarm']})"],
    ["I-07", "로드셀 단선 시 과하중", f"{I07['v2']['true_force_max_N']:.0f} N", f"{I07['v3']['true_force_max_N']:.1f} N"],
    ["I-08", "고장 후 복구 경로 부재", "RESET 불가", f"{I08['v3']['time_to_ready_s']} s 후 READY"],
    ["I-09", "출력 한계 초과 승온 요청(60 K/s)", f"추종 오차 {th60[0]['sp_meas_gap_max_C']:.0f} °C", f"{th60[1]['sp_meas_gap_max_C']:.1f} °C"],
    ["I-10", "CTE 불일치 가장자리 오차(척 150 °C)", f"{I10['chuck_150']['v2']:.2f} μm", f"{abs(I10['chuck_150']['v3']):.2f} μm"],
    ["S-01", "순차 적층 최하층 재용융·과붕괴(4단)", "전 층 100 %", f"순차 {j4['v3_seq'][0]['collapse']} %, 일괄 {j4['v3_gang'][0]['collapse']} %"],
    ["S-02", "정렬 오차 누적(4단 최악층, 시드 50)", f"{mv2['mean_worst_um']} μm, {mv2['exceed_1um']}/50 불합격", f"{mv3['mean_worst_um']} μm, {mv3['exceed_1um']}/50"],
    ["S-03", "재용융에 따른 IMC 증가", "< 3 μm", "< 3 μm"]], [1.3, 6.6, 4.1, 4.0], size=8)

H("6.1 안전 및 고장 대응", 2)
P(f"I-01에서 v2의 도어 인터록은 이동만 정지시켰으므로 가열 중 도어가 열린 {I01['v2']['heat']['heater_on_with_door_open_s']} s 동안 히터가 유지되었고, 접근 중 도어를 닫자 {I01['v2']['approach']['auto_restart_after_close_s']*1000:.0f} ms 만에 Z축이 재기동되었다. "
  "이는 보호 장치 해제 후 자동 재기동을 금지하는 요구[7]에 어긋난다. v3는 가열 구간에서 E02 안전 중단으로 히터 유지 시간을 0 s로 만들었고, 비가열 구간에서는 피드홀드 후 작업자 재개 명령을 요구한다.")
P(f"I-05에서 유지 중 열전대가 이탈하자 v2는 하강한 지시값을 냉각으로 해석하여 출력을 포화시켰고, 실제 히터 온도는 하드웨어 차단 온도 450 °C 직전인 {I05['v2']['true_heater_max_C']:.1f} °C까지 상승하였다(그림 2). 경보는 발생하지 않았다. "
  f"v3는 식 (4)의 잔차 조건으로 {I05['v3']['detect_after_s']} s 만에 E05를 발생시켜 {I05['v3']['true_heater_max_C']:.0f} °C에서 가열을 중단하였다.")
F(FIG("tc_detach.png"), "유지 단계 열전대 이탈 시 히터 실제 온도(실선)와 열전대 지시값(점선).", 12.5)
P(f"I-06(히터 단선)에서 v2의 유일한 범용 감시는 공정 시간 초과였으므로 정지까지 {I06['v2']['stop_after_s']} s가 걸렸다. v3는 가열 워치독과 타당성 검사를 모두 갖추었으며, 본 시험에서는 타당성 검사가 먼저 작동하여 {I06['v3']['stop_after_s']} s에 정지하였다. "
  f"I-07(로드셀 단선)에서 하중 신호가 0으로 고정되자 v2는 미접촉으로 판단하여 하강을 계속하였고, 실제 하중은 {I07['v2']['true_force_max_N']:.1f} N에 도달한 뒤 하중 수렴 시간 초과(E12)로 {I07['v2']['stop_after_s']} s에 정지하였다. "
  "55 N 과하중 인터록은 측정 하중을 감시하므로 센서 단선과 함께 무력화되었다. "
  f"v3는 하강 깊이로 감시하여 {I07['v3']['stop_after_s']} s에 E09로 정지하였고, 실제 최대 하중은 {I07['v3']['true_force_max_N']:.1f} N이었다. 그림 3은 고장 발생부터 정지까지의 시간을 비교한다. "
  f"I-08에서 v2는 고장 상태에서 복귀할 경로가 없었으나, v3는 RESET → 복구(Z 상승, 광학 후퇴, X 원점) → READY 경로로 비상정지 후 {I08['v3']['time_to_ready_s']} s 만에 새 공정을 시작할 수 있었다.")
F(FIG("detect.png"), "센서·구동기 고장 발생부터 정지까지의 시간(로그 축).", 12.5)

H("6.2 센싱과 공정 제어", 2)
P(f"I-02에서 v2는 시드 200회 중 평상 잡음에서 {I02['emi_normal/v2']['false_contact_runs']}회, 임펄스 잡음 증가 조건에서 {I02['emi_high/v2']['false_contact_runs']}회 접촉을 오판정하였고, 그중 각각 {nd_n2:.1f} %와 {nd_h2:.1f} %의 실행이 다이 없이 본딩 시퀀스를 완료하였다(그림 4). "
  "단일 샘플 임계 판정이 임펄스 잡음 하나로 진공을 조기 작동시켰고, 흡착 여부를 확인하지 않았기 때문이다. v2에 contactFilt 플래그만 추가한 구성에서 두 조건 모두 0 %가 되어, 원인이 접촉 판정 로직 하나로 귀속됨을 확인하였다.")
F(FIG("contact.png"), "다이 없이 본딩을 완료한 실행의 비율(시드 200).", 10.5)
P(f"I-04에서 v2는 시험한 레시피 4종 모두에서 붕괴율 100 %를 보였다. 액상 솔더는 하중을 지지하지 못함에도 20 N이 유지되었기 때문이다. v3는 관측기로 용융을 감지하여 하중을 6 N으로 낮추고 목표 붕괴에서 툴 높이를 고정하여, 기본 레시피에서 {I04['v3'][0]:.1f} %를 얻었다(그림 5). "
  f"다만 330 °C·50 N 레시피에서는 v3도 {I04['v3'][1]:.1f} %로 브리지 기준을 넘었다. 용융 감지 지연 동안 고하중이 작용하기 때문이며, 이 영역은 제어가 아니라 레시피 상한으로 배제해야 한다.")
F(FIG("collapse.png"), "기본 레시피(300 °C, 20 N)에서 솔더 캡 높이.", 12.5)
P(f"I-03에서 히터 설정을 260 °C에서 360 °C로 바꾸면 v2의 계면 TAL은 {min(I03['v2']['TAL_s']):.1f} s에서 {max(I03['v2']['TAL_s']):.1f} s로 변하였다. 계면은 히터보다 30~50 °C 낮고 늦게 응답하는데 유지 시간을 히터 기준으로 계수했기 때문이다. "
  f"관측기 기반 계수로 편차는 {I03['v2']['TAL_spread_s']} s에서 {I03['v3']['TAL_spread_s']} s로 줄었다(그림 6). 잔여 편차와 목표보다 긴 TAL은 냉각 중 용융 시간에서 비롯되며, v3도 냉각 속도는 제어하지 않는다.")
F(FIG("tal.png"), "히터 설정 온도에 따른 계면 TAL.", 10.5)
P(f"I-09는 v3의 첫 구현에서 검증 스크립트가 발견한 결함이다. 15 K/s 요청에서 v2의 오버슈트는 {th15[0]['overshoot_C']:.2f} °C였고, 출력 한계(약 25 K/s)를 넘는 60 K/s 요청에서는 설정치가 6 s 만에 목표에 도달하여 추종 오차가 최대 {th60[0]['sp_meas_gap_max_C']:.1f} °C로 벌어졌다(그림 7). "
  "피드포워드와 안티와인드업만 적용한 첫 구현은 60 K/s에서 개선을 보이지 않았다. 설정치 자체가 실현 불가능한 궤적이었기 때문이다. "
  f"기준 거버너와 지연 정합 설정치를 추가한 후 오버슈트는 {th15[1]['overshoot_C']:.2f} °C, 60 K/s 추종 오차는 {th60[1]['sp_meas_gap_max_C']:.1f} °C가 되었다.")
F(FIG("thermal.png"), "400 °C를 60 K/s로 요청했을 때 히터 온도(실선)와 설정치(파선).", 12.5)
P(f"I-10에서 척 150 °C의 CTE 불일치는 다이 가장자리 범프에 {I10['chuck_150']['v2']:.2f} μm의 오차를 만들었다. 기판 패드 피치 선보상으로 150 °C에서 {abs(I10['chuck_150']['v3']):.2f} μm가 되었으나, 보상은 기판에 고정된 값이므로 "
  f"척 온도가 100 °C이면 {I10['chuck_100']['v3']:.2f} μm, 230 °C이면 {I10['chuck_230']['v3']:.2f} μm로 다시 벗어났다(그림 8). 척 온도는 레시피에서 고정해야 하는 변수이다.")
F(FIG("cte.png"), "척 온도에 따른 다이 가장자리 오차. 음영은 ±1 μm.", 10.5)

H("6.3 적층", 2)
P(f"S-01에서 4단 순차 TCB 시 v2는 모든 층이 붕괴 100 %였다. 단일 다이 결함을 모두 수정한 v3에서도 최하층은 {j4['v3_seq'][0]['remelt']}회 용융되어 붕괴 {j4['v3_seq'][0]['collapse']} %로 브리지 판정을 받았고, "
  f"위층으로 갈수록 용융 횟수와 붕괴율이 감소하였다(최상층 {j4['v3_seq'][3]['remelt']}회, {j4['v3_seq'][3]['collapse']} %). 표 5와 그림 9는 층별 결과를 보인다. "
  "위층 접합 시의 열이 0.1 mm 다이를 통해 아래로 전달되어 아래 접합부를 재용융시키고, 재용융된 접합부에 위층 본딩 하중이 작용하기 때문이다. v3의 높이 고정은 현재 접합 중인 층만 보호하므로 이 기구는 제어로 차단되지 않는다.")
T("4단 적층 층별 용융 횟수와 붕괴율", [
    ["층", "v2 순차", "v3 순차", "v3 가접+일괄"]] + [
    [f"L{i+1}" + (" (최하)" if i == 0 else " (최상)" if i == 3 else ""),
     f"{j4['v2_seq'][i]['remelt']}회, {j4['v2_seq'][i]['collapse']} %", f"{j4['v3_seq'][i]['remelt']}회, {j4['v3_seq'][i]['collapse']} %",
     f"{j4['v3_gang'][i]['remelt']}회, {j4['v3_gang'][i]['collapse']} %"] for i in range(4)] + [
    ["공정 시간", f"{S['v2_seq']['time_s']} s", f"{S['v3_seq']['time_s']} s", f"{S['v3_gang']['time_s']} s"]],
  [3.0, 4.0, 4.0, 4.0], align="lccc")
F(FIG("layers.png"), "4단 적층 층별 붕괴율. 가로선은 브리지 기준 85 %.", 11.5)
P(f"가접-일괄 리플로우로 전략을 바꾸자 모든 층이 1회 용융, 붕괴 {j4['v3_gang'][0]['collapse']} %로 균일해졌다. 그림 10은 적층 수에 따른 최하층 거동이다. 순차 방식에서 최하층 용융 횟수는 5단까지 층 수와 함께 증가한 뒤 포화되는데, "
  f"5단 이상에서는 최상층의 열이 최하층까지 액상선 이상으로 전달되지 않기 때문이다. 공정 시간은 4단에서 일괄 방식이 {S['v3_gang']['time_s']} s로 순차({S['v3_seq']['time_s']} s)보다 길었으나, 8단에서는 {S['v3_gang_8']['time_s']} s로 순차({S['v3_seq_8']['time_s']} s)보다 짧아 적층 수가 클수록 유리하였다.")
F(FIG("bottom.png"), "적층 수에 따른 최하층 접합부의 (a) 붕괴율과 (b) 용융 횟수.", 13.5)
P(f"S-02에서 v2 방식(바로 아래 다이 기준 정렬)으로 8단을 적층하면 기판 기준 오차가 1층 {S['v2_seq_8']['joints'][0]['align']} μm에서 8층 {S['v2_seq_8']['joints'][-1]['align']} μm로 단조 증가하였다(그림 11). 식 (3)의 시프트 누적이 원인이며, "
  "이 시프트는 중간 과제의 구조 해석값을 그대로 사용한 것이다. 기판 글로벌 피듀셜 기준 정렬은 누적 항을 제거하고, 레시피 하중에서 예상되는 시프트의 선보상은 층별 편향을 제거한다. "
  f"시드 50회 4단 적층에서 최악층 오차는 {mv2['mean_worst_um']} ± {mv2['sd']} μm에서 {mv3['mean_worst_um']} ± {mv3['sd']} μm로, 불합격은 {mv2['exceed_1um']}/50에서 {mv3['exceed_1um']}/50으로 감소하였다.")
F(FIG("align.png"), "8단 적층 층별 기판 기준 정렬 오차.", 11.5)
P(f"S-03에서 재용융이 IMC를 증가시킬 것으로 예상하였으나, 모든 조건에서 IMC는 2.3 μm 이하로 기준 3 μm에 미치지 않았다. 일괄 방식은 용융 시간이 길어 오히려 약간 두꺼웠다(8단 최하층 {S['v3_gang_8']['joints'][0]['imc']} μm 대 {S['v3_seq_8']['joints'][0]['imc']} μm). "
  "IMC 성장 계수가 가정값이므로 본 모델로는 IMC를 근거로 두 전략의 우열을 판단하지 않는다.")

# ================================================================= 7. 고찰
H("7. 고찰")
H("7.1 제어 문제와 공정 구조 문제의 경계", 2)
P("13건 중 10건은 제어기 또는 안전 로직의 수정으로 해소되었고, 각 수정은 단일 플래그로 효과가 귀속되었다. 반면 S-01의 재용융은 v3의 모든 플래그를 켠 상태에서도 남았다. 이 결함은 특정 순간의 제어 오차가 아니라 "
  "‘이미 접합된 층이 이후 공정의 열과 하중에 노출된다’는 공정 순서에서 비롯되며, 제어기가 관측·조작할 수 있는 변수(현재 층의 온도와 하중) 밖에 있다. 따라서 해결은 제어 이득이 아니라 공정 순서에서 나와야 했다. "
  "플랜트 고정·플래그 분리 구조는 이 경계를 판별하는 데 결정적이었다. 모든 제어 플래그를 켜도 남는 결함은 제어의 범위 밖에 있다고 판단할 수 있기 때문이다.")
H("7.2 센서 공통 원인 고장", 2)
P("I-05와 I-07은 같은 구조를 가진다. 제어 루프와 안전 기능이 같은 센서를 사용하면, 그 센서의 고장은 제어를 잘못된 방향으로 포화시키는 동시에 안전 기능을 무력화한다. v3의 대응은 다른 물리량에 의한 교차 감시, 즉 열전대에는 전력 기반 모델 예측을, "
  "로드셀에는 Z 위치를 사용하는 것이었다. 이는 안전 기능의 진단 범위를 센서 단위가 아닌 고장 모드 단위로 검토해야 함을 보여 준다[8].")
H("7.3 설계 계산의 재사용", 2)
P("본딩 시프트 1.36 μm @ 50 N은 중간 과제에서 플렉셔 구조의 강성 검토 결과로 산출된 값으로, 단일 다이 정렬 오차 예산 안에 있었다. 동일한 값이 적층에서는 층 수만큼 누적되어 4단에서 평균 2.25 μm의 불합격을 만들었다. "
  "설계 단계의 해석값을 다음 단계의 플랜트 파라미터로 직접 사용했기 때문에 이 결함을 공정 시작 전에 정량적으로 예측하고 보상할 수 있었다.")
H("7.4 구현 과정에서 발견된 결함", 2)
P("표 6은 개발 중 실제로 발생한 결함이다. D-02는 잡음 대책으로 추가한 필터가 위험을 만든 사례로, 필터 상태가 탐색 단계에서만 갱신되어 가압 단계에서 과거의 0 N이 남았고 하중 제어가 495 N까지 가압하였다. "
  "이후 모든 센서 처리를 매 스텝 실행되는 단일 함수로 통합하였다. D-06은 수치 검증으로는 드러나지 않고 시연 화면에서 발견되었다. 모든 수정은 저장소 커밋 이력과 docs/TROUBLESHOOTING.md에 개발 순서대로 기록되어 있다.")
T("구현 과정의 결함", [
    ["ID", "현상", "원인", "조치"],
    ["D-01", "CAD 변환 실패", "cadquery 배포판의 표시 클래스 누락", "대체 클래스로 형상 변환만 사용"],
    ["D-02", "v3 하중 495 N", "필터 상태가 SEARCH에서만 갱신", "센서 처리 단일 함수화"],
    ["D-03", "최상층 중복 렌더링", "접합 완료 플래그 미해제", "조건 수정"],
    ["D-04", "숨김 탭 렌더링 오류", "캔버스 폭 0에서 음의 반지름", "표시 시 재렌더링"],
    ["D-05", "230 °C 열 ‘다이 없음’ 오판", "미접합을 흡착 실패로 분류", "가열 시점 다이 유무로 판정"],
    ["D-06", "3D 다이가 척에 묻힘", "엔진·CAD 높이 기준 16 mm 차이", "표시 좌표 보정(계산 무관)"]], [1.3, 4.2, 5.5, 5.0], size=8)

# ================================================================= 8. 한계
H("8. 한계")
P("첫째, 실측 검증을 수행하지 않았다. 열·하중 파라미터는 중간 과제의 계산값이고 IMC 성장, 자기정렬, 젖음 관련 값은 가정값이므로, v2 대비 v3의 상대 비교는 의미가 있으나 절대값을 실제 장비 성능으로 해석해서는 안 된다. "
  "둘째, 휨(warpage)에 의한 오픈과 다이 크랙은 현재 모델에서 재현되지 않는다. 셋째, 수정 후에도 냉각 중 TAL(I-03), 고온·고하중 과붕괴(I-04), 설계 온도 밖의 CTE 오차(I-10)가 남아 있다. "
  "넷째, 하이브리드 본딩은 표면 평탄도와 활성화가 지배하는 공정으로 본 플랜트 모델의 범위 밖이며, NCF와 언더필의 재료 거동도 포함하지 않았다.")

# ================================================================= 9. 결론
H("9. 결론")
P(f"단일 다이 TCB 장비 v2를 디지털 트윈으로 이식하여 HBM 적층 조건에서 13건의 결함을 정량화하고, 플랜트를 고정한 비교 구조에서 수정 효과를 항목별로 측정하였다. 안전 결함은 감시 대상과 독립된 물리량에 의한 교차 감시로, "
  f"센싱·제어 결함은 접촉 필터, 계면 온도 관측기, 본드 높이 제어, 기준 거버너로 해소되었다. 순차 적층의 최하층 재용융은 제어로 해소되지 않았고 가접-일괄 리플로우로 해결되었으며, 8단에서는 공정 시간도 {S['v3_seq_8']['time_s']} s에서 {S['v3_gang_8']['time_s']} s로 단축되었다. "
  "중간 과제의 본딩 시프트 해석값은 적층 정렬 오차의 원인으로 재등장하였고 기판 기준 정렬과 선보상으로 제거되었다. 후속 연구로 휨 모델과 냉각 속도 제어를 추가하고, 실험 장비 데이터로 열 파라미터를 보정할 계획이다.")

# ================================================================= 참고문헌
H("참고문헌")
refs = [
    "칩렛 기술 강의자료, 첨단패키징, UNIST, 2026. 12. 3. (HBM 구조 pp. 13–14, 23; 정렬·CTE pp. 41, 61; 불량 유형 p. 62)",
    "M. Grieves and J. Vickers, “Digital twin: Mitigating unpredictable, undesirable emergent behavior in complex systems,” in Transdisciplinary Perspectives on Complex Systems, Springer, 2017, pp. 85–113.",
    "K. J. Åström and T. Hägglund, Advanced PID Control. Research Triangle Park, NC, USA: ISA, 2006.",
    "A. Bemporad, “Reference governor for constrained nonlinear systems,” IEEE Trans. Autom. Control, vol. 43, no. 3, pp. 415–419, 1998.",
    "E. Garone, S. Di Cairano, and I. Kolmanovsky, “Reference and command governors for systems with constraints: A survey on theory and applications,” Automatica, vol. 75, pp. 306–328, 2017.",
    "D. G. Luenberger, “Observing the state of a linear system,” IEEE Trans. Mil. Electron., vol. 8, no. 2, pp. 74–80, 1964.",
    "IEC 60204-1, Safety of machinery – Electrical equipment of machines – Part 1: General requirements.",
    "ISO 13849-1, Safety of machinery – Safety-related parts of control systems – Part 1: General principles for design.",
    "PBL 강의자료 및 기말고사 대체 과제 안내, 첨단패키징, UNIST, 2026. (정렬 정밀도 ±1 μm p. 7; 고도화 방향 pp. 9, 11)",
    "정명진, “TCB 장비 설계 중간 보고서 rev B,” 첨단패키징 중간 과제, UNIST, 2026. (플렉셔 강성 24.87 N/mm, 본딩 시프트 1.36 μm @ 50 N, 열 모델)",
]
for i, r in enumerate(refs, 1):
    p = runs(doc.add_paragraph(), f"[{i}] {r}", 9); p.paragraph_format.left_indent = Cm(0.7); p.paragraph_format.first_line_indent = Cm(-0.7)
    p.paragraph_format.space_after = Pt(2); p.paragraph_format.line_spacing = 1.25

# ================================================================= 부록
pagebreak()
H("부록 A. 재현 방법")
P(f"소스와 데이터는 {URL}에 공개되어 있다. 웹 트윈은 {WEB}에서 설치 없이 실행되며, 로컬에서는 app/index.html을 브라우저로 연다. "
  "주소 파라미터로 시나리오를 재현할 수 있다(예: index.html?preset=gang4&ver=v3&autostart=1&speed=20). 본 보고서의 모든 수치는 node verify/issues.js로 재생성되며 결과는 verify/results.json과 verify/logs/*.csv에 저장된다. "
  "그림은 python tools/make_figures2.py paper로, 본 문서는 python tools/build_report.py로 생성된다.", align=WD_ALIGN_PARAGRAPH.LEFT)
H("부록 B. 웹 트윈 화면")
P("웹 트윈은 장비 운전, v2/v3 비교, 공정 윈도우, 불량 아틀라스의 네 화면으로 구성된다. 그림 B1은 4단 가접-일괄 리플로우를 완료한 운전 화면이며, 그림 B2는 히터 온도와 하중 108개 조합의 판정 지도이다.", indent=True)
fno[0] = 0
def FB(path, caption, width):
    fno[0] += 1
    doc.add_picture(path, width=Cm(width)); pic = doc.paragraphs[-1]; pic.alignment = WD_ALIGN_PARAGRAPH.CENTER; pic.paragraph_format.keep_with_next = True
    c = doc.add_paragraph(style="Caption"); runs(c, f"**그림 B{fno[0]}.** {caption}", 9); c.alignment = WD_ALIGN_PARAGRAPH.CENTER; c.paragraph_format.space_after = Pt(8)
FB(SHOT("ui_run_gang_c.png"), "장비 운전 화면(v3, 4단 가접+일괄 리플로우 완료). 중앙은 중간 과제 CAD 기반 3D, 하단은 온도·하중·캡 높이, 우측은 적층 단면과 판정.", W)
FB(SHOT("ui_window_c.png"), "공정 윈도우(v3, 단일 다이). 가로축 히터 온도, 세로축 하중.", W)

for s in doc.sections:
    p = s.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(); f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    r._element.append(f1); r._element.append(it); r._element.append(f2); font(r, 9)
doc.save(OUT); print("saved", OUT)
