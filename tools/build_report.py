"""기술 보고서 생성: verify/results.json + report/figs + report/shots → report/TCB_DigitalTwin_v3_기술보고서.docx
수치는 results.json에서 직접 읽어 본문과 검증 결과가 어긋나지 않게 한다."""
import json, os, re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, "verify", "results.json"), encoding="utf-8"))
FIG = lambda n: os.path.join(ROOT, "report", "figs", n)
SHOT = lambda n: os.path.join(ROOT, "report", "shots", n)
OUT = os.path.join(ROOT, "report", "TCB_DigitalTwin_v3_기술보고서.docx")
NAVY = RGBColor(0x1B, 0x2A, 0x4A); GRAY = RGBColor(0x59, 0x59, 0x59); FONT = "맑은 고딕"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.2); sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(2.0)
W = 21.0 - 4.4


def set_font(style, size, bold=False, color=None):
    style.font.name = FONT; style.font.size = Pt(size); style.font.bold = bold
    style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    if color is not None: style.font.color.rgb = color


st = doc.styles
set_font(st["Normal"], 10.5)
st["Normal"].paragraph_format.space_after = Pt(5); st["Normal"].paragraph_format.line_spacing = 1.3
for name, size, before, after in (("Heading 1", 16, 18, 8), ("Heading 2", 12.5, 12, 5), ("Heading 3", 11, 8, 3)):
    s = st[name]; set_font(s, size, True, NAVY)
    s.paragraph_format.space_before = Pt(before); s.paragraph_format.space_after = Pt(after); s.paragraph_format.keep_with_next = True
set_font(st["Title"], 24, True, NAVY)
set_font(st["Caption"], 9, False, GRAY)


def runs(p, text, size=None, color=None):
    """**굵게** 표기를 지원하는 문단 채우기"""
    for i, part in enumerate(re.split(r"\*\*", text)):
        if not part: continue
        r = p.add_run(part); r.bold = (i % 2 == 1)
        r.font.name = FONT; r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        if size: r.font.size = Pt(size)
        if color is not None: r.font.color.rgb = color
    return p


def P(text, size=None, color=None, align=None, after=None):
    p = runs(doc.add_paragraph(), text, size, color)
    if align: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p


def B(items, style="List Bullet"):
    for t in items:
        p = runs(doc.add_paragraph(style=style), t); p.paragraph_format.space_after = Pt(2)


def H(text, lv=1): return doc.add_heading(text, lv)


def shade(cell, hexcolor):
    tcPr = cell._element.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hexcolor); tcPr.append(s)


def T(rows, widths, head=True, size=9, hl_col=None):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j); c.width = Cm(widths[j]); c.text = ""
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.1
            runs(p, str(val), size, RGBColor(255, 255, 255) if (head and i == 0) else None)
            if head and i == 0: shade(c, "1B2A4A")
            elif hl_col is not None and j == hl_col: shade(c, "EAF2FC")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


figno = [0]
def F(path, caption, width=W):
    figno[0] += 1
    doc.add_picture(path, width=Cm(width)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = doc.add_paragraph(f"그림 {figno[0]}. {caption}", style="Caption"); c.alignment = WD_ALIGN_PARAGRAPH.CENTER


def note(text):
    p = P(text, 9, GRAY); p.paragraph_format.left_indent = Cm(0.4)


def pagebreak(): doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------- 수치 준비
I01, I02, I03, I04 = R["I01_door"], R["I02_contact"], R["I03_tal"], R["I04_collapse"]
I05, I06, I07, I08, I09, I10 = R["I05_tc_detach"], R["I06_heater_open"], R["I07_loadcell_break"], R["I08_recovery"], R["I09_thermal"], R["I10_cte"]
S = R["S_stack"]; mc = S["align_mc"]
pct = lambda k: I02[k]["no_die_bond"] / I02[k]["runs"] * 100
nd_n2, nd_h2 = pct("emi_normal/v2"), pct("emi_high/v2"); nd_n3, nd_h3 = pct("emi_normal/v3"), pct("emi_high/v3")
th15 = I09["v2"]["300C_15Kps"], I09["v3"]["300C_15Kps"]; th60 = I09["v2"]["300C_60Kps"], I09["v3"]["300C_60Kps"]
j4 = {k: S[k]["joints"] for k in ("v2_seq", "v3_seq", "v3_gang")}

# ================================================================= 표지
for _ in range(5): doc.add_paragraph()
P("첨단패키징 · 기말고사 대체 보고서", 12, GRAY, WD_ALIGN_PARAGRAPH.CENTER)
t = doc.add_paragraph("TCB Digital Twin v3", style="Title"); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
P("단일 다이 TCB 장비에서 HBM 적층 본더로", 15, NAVY, WD_ALIGN_PARAGRAPH.CENTER)
P("— 내 중간 프로토타입(v2)을 적층 공정으로 몰아붙여 결함을 찾고, 고치고, 숫자로 증명한 기록 —", 10.5, GRAY, WD_ALIGN_PARAGRAPH.CENTER)
for _ in range(9): doc.add_paragraph()
P("정명진 (20251325)", 12, None, WD_ALIGN_PARAGRAPH.CENTER, 2)
P("2026. 12. 9.", 10.5, GRAY, WD_ALIGN_PARAGRAPH.CENTER, 2)
P("제출물: 기술 보고서(본 문서) · 웹 디지털 트윈(app/index.html) · 발표 자료 · 음성 해설 시뮬레이션 영상 · GitHub 저장소 github.com/Myoungm/TCB_DigitalTwin_v3 (웹 실행: myoungm.github.io/TCB_DigitalTwin_v3)", 9, GRAY, WD_ALIGN_PARAGRAPH.CENTER)
pagebreak()

# ================================================================= 요약
H("요약")
P("중간 과제에서 설계한 TCB 장비(v2)는 **다이 한 장**을 붙이는 장비였다. 강의에서 다룬 HBM은 같은 접합을 **8~12번 반복해 쌓는다**. "
  "그래서 이번 과제의 질문을 이렇게 정했다. **\"내 v2 장비로 HBM을 쌓으면 무엇이 깨지는가, 그리고 어떻게 고치는가?\"**")
P("중간 CAD 97부품과 v2 제어 로직을 그대로 옮겨 **웹 디지털 트윈**을 만들었다. 같은 플랜트 모델 위에서 v2와 v3 제어기만 바꿔 가며 비교했다. "
  "고장 주입, 잡음, 레시피 스윕, 몬테카를로로 v2를 스트레스 테스트했다. 그 결과 단일 다이 장비 결함 10건(I-01~10)과 적층 확장 문제 3건(S-01~03)을 찾았다. "
  "하나씩 고친 v3를 같은 시드로 다시 돌려 전후 수치를 남겼다. "
  "장비 수정만으로 해결되지 않은 아래층 재용융 문제는 **공정 전략을 순차 TCB에서 가접 + 일괄 리플로우로 바꿔** 풀었다.")
T([["항목", "v2 (중간)", "v3 (기말)"],
   ["기본 레시피 솔더 캡 붕괴율", f"{I04['v2'][0]:.0f} % (브리지)", f"**{I04['v3'][0]:.0f} %**"],
   ["로드셀 임펄스 잡음 시 빈 툴 본딩 (시드 200)", f"{nd_h2:.1f} %", f"**{nd_h3:.1f} %**"],
   ["열전대 이탈 시 히터 참값 최고", f"{I05['v2']['true_heater_max_C']:.0f} °C, 미검출", f"**{I05['v3']['true_heater_max_C']:.0f} °C, {I05['v3']['detect_after_s']} s 검출**"],
   ["로드셀 단선 시 실제 최대 하중", f"{I07['v2']['true_force_max_N']:.0f} N", f"**{I07['v3']['true_force_max_N']:.1f} N**"],
   ["히터 단선 → 정지", f"{I06['v2']['stop_after_s']:.0f} s", f"**{I06['v3']['stop_after_s']} s**"],
   ["4단 적층 최악층 정렬 오차 (시드 50)", f"{mc['relative(v2)']['mean_worst_um']} μm, 불합격 {mc['relative(v2)']['exceed_1um']}/50", f"**{mc['global+comp(v3)']['mean_worst_um']} μm, 불합격 {mc['global+comp(v3)']['exceed_1um']}/50**"],
   ["4단 적층 판정", "4층 모두 브리지", "**가접+일괄: 4층 모두 붕괴 30 %, 양호**"]],
  [8.0, 4.2, 4.4], hl_col=2)
note("모든 수치는 디지털 트윈 모의 결과 [모의]이며 실측 장비 데이터가 아니다. 재현: node verify/issues.js. 표기 원칙은 2.4절 참고.")

# ================================================================= 1. 배경
H("1. 문제 정의 — 왜 '적층'인가")
H("1.1 중간 과제(v2)의 위치", 2)
P("중간 과제에서는 플렉셔 기반 하중 경로(강성 24.87 N/mm [계산]), AlN 펄스 히터, 2노드 열 모델, 광학 정렬 프로브를 갖춘 TCB 장비를 설계했다. "
  "PID 온도 제어, PI 하중 제어, 상태기계 시뮬레이터(v2)까지 만들었다. 그러나 발표 때 스스로 밝힌 한계가 있었다. "
  "v2는 **정상 시나리오만** 검증했고, **다이 한 장**만 다뤘으며, 일부 판단이 실제 장비가 측정할 수 없는 '참값'(계면 온도 등)에 기대고 있었다.")
H("1.2 산업이 요구하는 방향", 2)
P("칩렛 기술 강의(12/03)는 HBM이 DRAM 다이를 수직으로 쌓아 대역폭을 얻는다고 설명한다(p13~14, p23). 과제 안내(p11)도 고도화 방향으로 **HBM TC 본딩과 하이브리드 본딩**을 직접 언급한다. "
  "즉 '한 장을 잘 붙이는 장비'에서 '**여러 장을 반복해서 쌓아도 망가지지 않는 장비**'로 가는 것이 자연스러운 다음 단계다.")
H("1.3 이번 과제의 질문과 접근", 2)
B(["**질문**: v2 장비로 HBM을 쌓으면 무엇이 깨지는가? 그 원인은 장비(제어·안전)인가, 공정 전략인가?",
   "**접근**: v2를 그대로 옮긴 트윈 → 스트레스 테스트로 결함 발굴 → 원인 분석 → v3 수정 → 같은 시드로 재검증 → 필요하면 공정 전략 변경",
   "**과제 3대 요구와의 대응**: ① 장비 고도화 = v3 제어·에러 핸들링·UI, ② 기술 보고서 = 본 문서(특히 4장 트러블슈팅), ③ 최종 시연 = 웹 트윈 + 음성 해설 영상"])

# ================================================================= 2. 설계 철학
H("2. 설계 철학")
H("2.1 같은 플랜트, 다른 두뇌", 2)
P("열·하중·솔더·센서 모델(플랜트)은 v2와 v3가 **완전히 같다**. 바뀌는 것은 제어기뿐이다. 그래야 '좋아졌다'는 말이 모델을 바꿔서가 아니라 설계를 바꿔서 나온 것임을 보일 수 있다. "
  "v3의 개선은 플래그 7개(thermalFF, contactFilt, bondHeight, talHold, safety, pitchComp, globalAlign)로 나눴다. 모두 끄면 v2, 모두 켜면 v3이고, **하나씩 켜서 각 수정의 순수 효과**를 따로 잴 수 있다.")
H("2.2 제어기는 센서값만 본다", 2)
P("실제 장비는 계면 온도를 직접 측정할 수 없다. v3 제어기는 히터 열전대, 로드셀, Z 엔코더, 툴측 높이 센서, 진공 압력만 사용한다. "
  "계면 온도는 관측기로 **추정**한다. 참값은 판정(불량 여부)에만 쓴다. v2 원본이 참값으로 과온을 검사하던 부분도 센서값 기준으로 고쳤다.")
H("2.3 실패를 먼저 설계한다", 2)
P("정상 동작은 v2도 했다. 이번에는 **고장을 일부러 넣는 기능**을 장비의 일부로 만들었다. "
  "도어 열림, 냉각수 상실, 열전대 이탈·단선, 히터 단선, 로드셀 단선, 임펄스 잡음, 비상정지를 운전 중 언제든 주입할 수 있다. "
  "각 고장에서 v2와 v3가 어떻게 반응하는지를 시험 항목으로 삼았다.")
H("2.4 숫자는 출처를 붙인다", 2)
T([["표기", "의미"], ["[모의]", "디지털 트윈 시뮬레이션 결과"], ["[계산]", "중간 과제의 해석값 (rev B 횡변위 1.36 μm @ 50 N, 플렉셔 강성 등)"],
   ["[가정]", "강의·문헌을 근거로 정한 모델 파라미터 (IMC 성장 상수, 자기정렬 시상수 등) — 실측 아님"], ["[목표]", "설계 목표값 (정렬 ±1 μm, 목표 붕괴 50 % 등)"]], [2.5, 14.1])

# ================================================================= 3. 아키텍처
H("3. 시스템 아키텍처")
F(SHOT("ui_run_gang_c.png"), "웹 디지털 트윈 ① 장비 운전 탭 — 중간 CAD 97부품 3D, 레시피·제어기 버전·고장 주입(좌), 공정 그래프(하), 적층 단면·경보·판정·이벤트 로그(우). 4단 가접+일괄 리플로우 완료 화면", W)
H("3.1 소프트웨어 구성", 2)
T([["모듈", "역할", "핵심 사항"],
   ["engine.js", "공정 엔진: 플랜트 + v2/v3 제어기 + 상태기계 + 판정", "1 ms 고정 스텝, 시드 고정 난수 → 같은 입력이면 같은 로그(결정성 검증 " + ("통과" if R["determinism"]["identical"] else "실패") + "). 브라우저·Node 공용"],
   ["scene.js", "3D 장면", "중간 CAD를 cadquery로 테셀레이션 → Int16 양자화(97부품, 15만 삼각형, 3.6 MB). 이동 그룹(고정/X/Z/광학)은 축별 +10 mm 자세 비교로 자동 분류"],
   ["app.js", "UI", "운전·비교·공정 윈도우·불량 아틀라스 4개 탭, CSV 로그, URL 파라미터로 시나리오 재현"],
   ["atlas.js", "불량 아틀라스", "강의 불량 유형(칩렛 강의 p41, 61, 62) ↔ 장비 변수 ↔ 트윈 재현 버튼"],
   ["verify/issues.js", "정량 검증 스위트", "Issue별 v2/v3 비교, 몬테카를로, results.json + CSV 로그"]],
  [2.6, 5.0, 9.0])
H("3.2 공정 상태기계", 2)
P("READY → PICKUP → ALIGN → APPROACH → SEARCH → LOAD → HEAT → HOLD → COOL → RELEASE → (적층이면 다음 층 반복) → (가접 전략이면 GANG) → DONE. "
  "v3에는 PAUSE(피드홀드), ABORT(안전 중단: 히터 차단 후 하중 유지 냉각), FAULT, RECOVER(원점 복귀)를 추가했다. 경보 17종은 코드·원인·조치를 한국어로 표시한다.")
H("3.3 v3 제어 구조", 2)
T([["계층", "v2 (중간)", "v3 (기말)"],
   ["온도", "PID (Kp 6, Ki 0.25, 조건부 적분), 히터 열전대 기준", "모델 피드포워드 + PI + 백계산 안티와인드업 + **기준 거버너** + 열전대 지연 보상 기준 + **계면 온도 관측기**"],
   ["하중·높이", "PI 하중 제어, 용융과 무관하게 목표 하중 유지", "용융 감지 → F_wet(6 N) → 목표 붕괴 도달 시 **갭 유지**(툴측 높이 센서)"],
   ["접촉 판정", "샘플 1개 > 0.3 N", "5샘플 평균 + 연속 3회, 하중 제어는 중앙값 필터"],
   ["유지 시간", "히터가 목표에 들어온 후 5 s", "계면 추정 온도 > 221 °C 시간(TAL)을 직접 계측"],
   ["안전", "도어 → 이송 정지(자동 재기동), 400 s 시간 초과", "피드홀드/안전 중단, 타당성 검사, 가열 워치독, 탐색 깊이 제한, 진공 확인·재시도, RESET→RECOVER"],
   ["정렬", "바로 아래 다이 기준", "기판 글로벌 피듀셜 기준 + 레시피 하중으로 본딩 시프트 사전 보정, 기판 피치 열팽창 보정"]],
  [2.2, 5.6, 8.8], hl_col=2)
H("3.4 HBM 적층 모델", 2)
P("N단 적층에서는 이미 본딩된 접합부를 **열 사슬**(접합부 간 전도 G_JJ, 다이 두께 0.1 mm [가정])로 연결했다. 각 접합부는 온도, 캡 높이, 용융 횟수, 누적 TAL, IMC 두께(포물선 성장, 아레니우스 [가정]), 기판 기준 절대 위치를 갖는다. "
  "위층을 가열하면 열이 아래로 내려가 하부 접합부가 다시 녹을 수 있다. 녹은 하부 접합부는 위층 본딩 하중을 받아 다시 눌린다. "
  "일괄 리플로우 단계에서는 척(오븐) 온도 프로파일로 모든 접합부를 한 번에 녹인다. 이때 액상 표면장력에 의한 자기정렬(시상수 2 s, 잔류 0.15 μm [가정])을 적용한다.")
note("과제 안내 p11의 하이브리드 본딩(Cu-Cu 직접 접합)은 솔더가 없으므로 이 모델의 범위 밖이다. 6장 한계에 명시했다.")

# ================================================================= 4. 트러블슈팅
pagebreak()
H("4. 트러블슈팅 — 결함 발견, 원인, 수정, 결과")
P("각 이슈는 **현상(어떻게 발견했나) → 원인 → 수정 → 결과(같은 시드에서 전후 비교)** 순서로 기록했다. GitHub 저장소의 docs/TROUBLESHOOTING.md와 커밋 이력에도 같은 내용이 있다.")
T([["ID", "이슈", "v2", "v3", "개선 수단"],
   ["I-01", "가열 중 도어 열림", f"히터 {I01['v2']['heat']['heater_on_with_door_open_s']} s 계속, 닫으면 즉시 재기동", "E02 즉시 차단 / W02 피드홀드", "인터록 재설계"],
   ["I-02", "임펄스 잡음 → 빈 툴 본딩", f"{nd_n2:.1f} / {nd_h2:.1f} %", f"{nd_n3:.0f} / {nd_h3:.0f} %", "접촉 필터 + 진공 확인"],
   ["I-03", "TAL 레시피 의존", f"편차 {I03['v2']['TAL_spread_s']} s", f"편차 {I03['v3']['TAL_spread_s']} s", "계면 관측기"],
   ["I-04", "용융 중 과붕괴", f"{I04['v2'][0]:.0f} %", f"{I04['v3'][0]:.0f} %", "본드 높이 제어"],
   ["I-05", "열전대 이탈", f"{I05['v2']['true_heater_max_C']:.0f} °C 미검출", f"{I05['v3']['detect_after_s']} s 검출", "타당성 검사"],
   ["I-06", "히터 단선", f"{I06['v2']['stop_after_s']:.0f} s 후 정지", f"{I06['v3']['stop_after_s']} s", "워치독 + 타당성"],
   ["I-07", "로드셀 단선", f"실하중 {I07['v2']['true_force_max_N']:.0f} N", f"{I07['v3']['true_force_max_N']:.1f} N", "탐색 깊이 제한"],
   ["I-08", "복구 경로 없음", "재시작 필요", f"{I08['v3']['time_to_ready_s']} s 후 READY", "RESET→RECOVER"],
   ["I-09", "승온 요청 > 출력 한계", f"괴리 {th60[0]['sp_meas_gap_max_C']:.0f} °C", f"{th60[1]['sp_meas_gap_max_C']:.1f} °C", "기준 거버너"],
   ["I-10", "CTE 가장자리 어긋남", f"{I10['chuck_150']['v2']:.1f} μm", f"{abs(I10['chuck_150']['v3']):.1f} μm", "피치 보정"],
   ["S-01", "적층 하부 재용융·과붕괴", "4층 모두 브리지", "가접+일괄: 30 %", "공정 전략 변경"],
   ["S-02", "정렬 누적 (4단, 50시드)", f"{mc['relative(v2)']['mean_worst_um']} μm", f"{mc['global+comp(v3)']['mean_worst_um']} μm", "글로벌 정렬 + 보정"],
   ["S-03", "IMC 누적", "< 3 μm", "< 3 μm", "추적만 (변별력 없음)"]],
  [1.2, 4.6, 3.8, 3.4, 3.6], size=8.5)

H("4.1 안전·에러 핸들링 (I-01, I-05~I-08)", 2)
H("I-01 도어를 열어도 히터와 이송이 멈추지 않는다", 3)
P(f"**현상** 가열 중 도어를 3 s 열었다. v2는 그동안 히터 출력을 계속 냈고, 경보 없이 공정을 끝까지 진행했다. 접근 중 도어를 열었다 닫으면 **{I01['v2']['approach']['auto_restart_after_close_s']} s 만에 Z축이 다시 움직였다**. "
  "작업자의 손이 아직 장비 안에 있을 수 있는 순간이다. **원인** v2 인터록은 '이송 정지'만 했다. 히터는 끄지 않았고, 도어가 닫히면 저절로 다시 움직였다. "
  "**수정** 고온 구간의 도어 열림은 E02로 히터를 즉시 차단하고, 하중을 유지한 채 냉각하는 안전 중단으로 바꿨다. 비가열 구간은 W02 피드홀드로 상태를 유지하고, **작업자가 RESUME을 눌러야만** 재개한다. "
  f"**결과** 도어 열림 중 히터 ON 시간 {I01['v2']['heat']['heater_on_with_door_open_s']} s → {I01['v3']['heat']['heater_on_with_door_open_s']} s. 자동 재기동은 사라졌다(v3는 RESUME 이후에만 재개).")
H("I-05 열전대가 빠지면 히터가 폭주한다", 3)
F(FIG("fig_I05_tc.png"), "유지 중 열전대 이탈. 점선은 제어기가 보는 지시값, 실선은 실제 히터 온도 [모의]", 14.5)
P(f"**현상** 열전대가 떨어지자 지시값이 내려갔다. v2 PID는 '온도가 떨어졌다'고 보고 출력을 최대로 올렸다. 실제 히터는 **{I05['v2']['true_heater_max_C']:.0f} °C**까지 올랐고 경보는 0건이었다. 바이메탈 하드웨어 차단(450 °C)에 닿기 직전이다. "
  "**원인** 측정값이 물리적으로 그럴듯한지 확인하는 기능이 없었다. "
  "**수정** 투입 전력으로 히터 온도를 예측하는 모델을 함께 돌렸다. 예측과 측정이 25 K 이상, 0.5 s 넘게 어긋나면 E05로 차단한다. "
  f"**결과** 히터 최고 {I05['v3']['true_heater_max_C']:.0f} °C, 이탈 후 **{I05['v3']['detect_after_s']} s** 만에 정지.")
H("I-06 · I-07 · I-08 단선과 복구", 3)
F(FIG("fig_safety_detect.png"), "고장 발생부터 정지까지 걸린 시간 (로그 축) [모의]", 14.5)
P(f"**히터 단선(I-06)** v2의 유일한 범용 감시는 공정 400 s 시간 초과였다. 그래서 {I06['v2']['stop_after_s']:.0f} s 동안 아무 일도 하지 않았다. v3는 '출력 80 % 이상인데 3 s 동안 승온률 < 2 K/s'인 가열 워치독(E06)과 타당성 검사를 갖췄다. 이번 시험에서는 E05가 먼저 걸려 {I06['v3']['stop_after_s']} s에 정지했다.")
P(f"**로드셀 단선(I-07)** 신호가 0에 고정되자 v2 하중 제어는 계속 내려갔다. 실제 하중은 **{I07['v2']['true_force_max_N']:.0f} N**에 이르렀다. 크랙 기준(범프 응력 150 MPa ≈ 118 N [가정])의 4배를 넘는 값이다. "
  "55 N 과하중 인터록(E07)은 **측정 하중**을 보기 때문에 로드셀이 끊기면 동작하지 않는다. v3는 위치 기반 감시를 넣었다. 예상 접촉 위치보다 탐색 깊이 한계 이상 내려가면 E09로 멈춘다. "
  f"실제 최대 하중은 {I07['v3']['true_force_max_N']:.1f} N이 됐다. 교훈: **센서가 고장 나면 그 센서를 쓰는 인터록도 함께 죽는다. 다른 물리량으로 이중화해야 한다.**")
P(f"**복구(I-08)** v2는 고장 뒤 RESET 경로가 없어 프로그램을 다시 시작해야 했다. v3는 FAULT → RESET → RECOVER(Z 상승 → 광학 후퇴 → X 원점) → READY 경로를 갖췄다. 비상정지 후 {I08['v3']['time_to_ready_s']} s 만에 새 공정을 시작할 수 있다. 비상정지나 도어가 해제되지 않으면 RESET을 거부한다.")

H("4.2 센싱과 공정 제어 (I-02~I-04, I-09, I-10)", 2)
H("I-02 로드셀 잡음 한 번에 '접촉' → 빈 툴로 본딩", 3)
F(FIG("fig_I02_contact.png"), "시드 200개 몬테카를로: 흡착 실패를 감지하지 못하고 빈 툴로 본딩을 끝낸 비율 [모의]", 13)
P(f"**현상** 평상 잡음에서도 {nd_n2:.1f} %, 임펄스 잡음 증가 시 **{nd_h2:.1f} %**의 실행이 다이 없이 본딩을 끝까지 진행했다. v2는 그래도 '완료'를 표시했다. "
  "**원인** v2는 접촉 판정(0.3 N)을 샘플 1개로 비교했다. 0.15~0.45 N 임펄스 하나로 다이 위 허공에서 진공을 켰고, 그 뒤 진공 압력을 확인하지 않았다. "
  "**수정** 5샘플 평균 + 연속 3회 판정을 넣었다. 진공 압력이 형성되지 않으면 W10으로 최대 2회 재시도하고, 그래도 실패하면 E10으로 멈춘다. "
  f"**결과** {nd_n3:.0f} % / {nd_h3:.0f} %. 접촉 필터 **하나만** v2에 켜도 0 %가 된다. 플래그 분리 설계 덕분에 원인을 하나로 특정할 수 있었다.")
H("I-04 솔더가 녹은 뒤에도 하중을 계속 건다 → 과붕괴·브리지", 3)
F(FIG("fig_I04_collapse.png"), "솔더 캡 높이. v2는 용융 직후 0까지 눌리고, v3는 목표 부근에서 멈춘다 [모의]", 14.5)
P(f"**현상** 기본 레시피(300 °C, 20 N)에서 붕괴율 **{I04['v2'][0]:.0f} %**, 브리지가 생겼다. 시험한 레시피 4종 모두 100 %였다. 칩렛 강의 p62의 '브리지·단락' 불량이 장비 설정 하나로 재현된 것이다. "
  "**원인** 액상 솔더는 하중을 지지하지 못한다. 그런데 v2는 용융 여부를 모른 채 같은 힘을 계속 걸었다. "
  "**수정** 계면 추정 온도로 용융을 감지하면 하중을 F_wet(6 N)로 낮춘다. 툴측 높이 센서로 목표 붕괴(50 % [목표])에 도달하면 위치 고정(갭 유지)으로 전환한다. "
  f"**결과** {I04['v2'][0]:.0f} % → **{I04['v3'][0]:.0f} %**. 단, 330 °C·50 N 레시피에서는 v3도 {I04['v3'][1]:.0f} %로 브리지 경계를 넘었다. "
  "용융을 감지하는 지연 동안 이미 눌리기 때문이다. 고온·고하중 조합은 레시피 상한으로 막아야 한다(③ 공정 윈도우 탭에서 확인 가능).")
H("I-03 '5 s 유지'의 기준이 히터라서 실제 TAL이 흔들린다", 3)
F(FIG("fig_I03_tal.png"), "히터 설정 온도별 실제 계면 TAL [모의]", 13)
P(f"**현상** 히터 온도를 260~360 °C로 바꾸면 같은 '5 s 유지'라도 실제 계면 TAL이 {min(I03['v2']['TAL_s']):.1f}~{max(I03['v2']['TAL_s']):.1f} s로 변했다. "
  "**원인** 계면은 히터보다 30~50 °C 낮고 늦게 따라온다. v2는 히터 기준으로 시간을 쟀다. "
  "**수정** 히터 측정값과 2노드 열 모델로 계면 온도를 추정하는 관측기를 넣었다. 계면 추정 온도가 융점을 넘은 시간을 직접 셌다. "
  f"**결과** TAL 편차 {I03['v2']['TAL_spread_s']} s → **{I03['v3']['TAL_spread_s']} s**. "
  "남은 편차와 '목표 5 s보다 긴 TAL'은 냉각 꼬리 구간 때문이다. v3도 냉각 중에는 TAL을 제어하지 않는다. 다음 단계로 '냉각 속도 제어'가 필요하다는 것까지 확인했다.")
H("I-09 출력 한계를 넘는 승온 요청 — v3 1차 구현에서 검증 스위트가 잡은 결함", 3)
F(FIG("fig_I09_thermal.png"), "400 °C, 60 K/s 승온 요청. 점선은 설정치, 실선은 히터 실제 온도 [모의]", 14.5)
P(f"**현상** 히터가 낼 수 있는 승온률은 약 25 K/s다(P_MAX 200 W, C_H 6.1 J/K [계산]). 그런데 60 K/s를 요청하면 v2 설정치는 6 s 만에 목표로 달아났다. 설정치와 측정값의 차이는 {th60[0]['sp_meas_gap_max_C']:.0f} °C(300 °C 목표)까지 벌어졌다. "
  f"적분항이 포화해 목표 근처에서 25 s 이상 느리게 수렴했다. 15 K/s 정상 램프에서도 히터가 {th15[0]['overshoot_C']:.1f} °C 오버슈트했다. "
  "**v3 1차 구현(피드포워드 + 안티와인드업)도 60 K/s에서는 나아지지 않았다.** 이 사실은 검증 스위트를 처음 돌렸을 때 드러났다. "
  "**원인** ① 설정치가 액추에이터 한계를 모른다. ② 열전대 지연(τ 0.3 s) 때문에 램프 중에는 항상 오차가 남고, 그것이 적분항에 쌓여 오버슈트가 된다. "
  "**수정** ① **기준 거버너**: 현재 손실을 빼고 남은 히터 출력 여유로 낼 수 있는 승온률까지만 설정치를 올린다. ② 열전대와 같은 0.3 s 지연을 거친 설정치를 비교 기준으로 쓴다. "
  f"**결과** 오버슈트 {th15[0]['overshoot_C']:.2f} → **{th15[1]['overshoot_C']:.2f} °C**(15 K/s), 설정치-측정 괴리 {th60[0]['sp_meas_gap_max_C']:.0f} → **{th60[1]['sp_meas_gap_max_C']:.1f} °C**(60 K/s). 수정 내역은 커밋 66a84d4에 있다.")
H("I-10 CTE 불일치 가장자리 어긋남 — 보정의 유효 범위까지 확인", 3)
F(FIG("fig_I10_cte.png"), "척(기판 예열) 온도별 다이 가장자리 범프 어긋남 [모의]", 12.5)
P(f"유기 기판(16 ppm/K)과 실리콘(2.6 ppm/K)의 열팽창 차이로 척 150 °C에서 다이 가장자리가 {I10['chuck_150']['v2']:.1f} μm 어긋났다(칩렛 강의 p41, p61). "
  f"기준 조건의 팽창 차이만큼 기판 패드 피치를 미리 줄이면 {abs(I10['chuck_150']['v3']):.1f} μm가 된다. "
  f"그러나 보정은 **기판에 새겨진 고정값**이다. 척 온도를 바꾸면 다시 어긋난다(100 °C에서 {I10['chuck_100']['v3']:.1f} μm, 230 °C에서 {I10['chuck_230']['v3']:.1f} μm). "
  "결론: **척 온도는 레시피에서 잠가야 하는 파라미터다.** 고친 뒤에도 그 수정이 어디까지 유효한지 확인했다.")

H("4.3 HBM 적층 확장에서 생긴 문제 (S-01~S-03)", 2)
H("S-01 순차 TCB로 쌓으면 아래층이 매번 다시 녹아 눌린다", 3)
F(FIG("fig_S01_layers.png"), "4단 적층 층별 캡 붕괴율 [모의]", 13.5)
P(f"**현상** 4단 순차 TCB에서 v2는 4층 모두 브리지(100 %)였다. 단일 다이 문제를 모두 고친 v3도 **최하층(L1)은 {j4['v3_seq'][0]['remelt']}회 녹아 붕괴 {j4['v3_seq'][0]['collapse']} %**로 브리지가 됐다. "
  "위층일수록 덜 녹고 덜 눌린다(L4 1회, 52 %). **원인** 위층을 녹이는 열이 다이(0.1 mm)를 지나 아래 접합부로 전도된다. 다시 녹은 아래 접합부에는 위층 본딩 하중이 그대로 실린다. "
  "v3의 갭 유지는 지금 본딩 중인 층만 지킨다. **장비 제어만으로는 풀 수 없는 공정 구조의 문제**다.")
F(FIG("fig_S01_bottom.png"), "적층 수에 따른 최하층 접합부 붕괴율과 용융 횟수. 5단 이상에서는 위층 열이 최하층까지 충분히 내려가지 않아 포화된다 [모의]", W)
P("**수정 — 공정 전략 변경: 가접(tack) + 일괄 리플로우(gang reflow).** 각 층은 융점보다 낮은 200 °C, 10 N으로 2 s만 눌러 위치만 고정한다. "
  "모두 쌓은 뒤 척을 255 °C로 올려 **모든 접합부를 단 한 번** 녹인다. 이때 액상 솔더의 표면장력이 다이를 패드 중심으로 끌어당긴다(자기정렬). "
  "산업에서 MR-MUF 계열이 택한 '층마다 녹이지 않는' 흐름을 개념적으로 모사한 것이다. 언더필 몰딩은 모델에 넣지 않았다. "
  f"**결과** 4단: 모든 층 붕괴 **{j4['v3_gang'][0]['collapse']} %, 용융 1회**, 판정 양호. 8단: 공정 시간도 순차 {S['v3_seq_8']['time_s']} s → 일괄 {S['v3_gang_8']['time_s']} s로 줄었다. "
  f"4단에서는 일괄이 {S['v3_gang']['time_s']} s로 순차({S['v3_seq']['time_s']} s)보다 약간 길다. **적층 수가 많을수록 일괄 전략이 유리하다.**")
H("S-02 바로 아래 다이를 기준으로 정렬하면 오차가 층마다 쌓인다", 3)
F(FIG("fig_S02_align.png"), "8단 적층 층별 기판 기준 절대 정렬 오차 [모의]", 14.5)
P(f"**현상** v2 방식(바로 아래 다이를 기준으로 상대 정렬)으로 8단을 쌓으면 절대 오차가 {S['v2_seq_8']['joints'][0]['align']} → {S['v2_seq_8']['joints'][-1]['align']} μm로 늘었다. "
  f"4단 시드 50개 중 {mc['relative(v2)']['exceed_1um']}개 모두가 정렬 허용 ±1 μm(PBL 강의 p7)를 넘었다. "
  "**원인** 가압 중 헤드가 옆으로 밀리는 본딩 시프트가 층마다 더해진다. 시프트 크기는 중간 과제 rev B 구조 해석에서 계산한 **1.36 μm @ 50 N [계산]**을 하중에 비례해 썼다. **중간에서 계산한 숫자가 기말에서 결함의 원인으로 돌아온 것이다.** "
  "**수정** 모든 층을 기판 글로벌 피듀셜 기준으로 정렬한다. 레시피 하중에서 예상되는 시프트만큼 미리 반대로 보정한다. "
  f"**결과** 최악층 평균 {mc['relative(v2)']['mean_worst_um']} ± {mc['relative(v2)']['sd']} → **{mc['global+comp(v3)']['mean_worst_um']} ± {mc['global+comp(v3)']['sd']} μm**, 불합격 {mc['relative(v2)']['exceed_1um']}/50 → **{mc['global+comp(v3)']['exceed_1um']}/50**.")
H("S-03 재용융은 IMC를 키우는가 — 정직하게 '변별력 없음'", 3)
P(f"접합부별 IMC 두께를 추적했다. 모든 경우 2.3 μm 이하로 판정 기준 3 μm에 못 미쳤다. 일괄 리플로우는 액상 시간이 길어 오히려 IMC가 약간 두꺼웠다(8단 L1 {S['v3_gang_8']['joints'][0]['imc']} vs {S['v3_seq_8']['joints'][0]['imc']} μm). "
  "IMC 성장 상수가 [가정]값이므로, 이 모델로는 IMC를 근거로 전략 우열을 말하지 않는다.")

H("4.4 개발 중 실제로 겪은 문제 (D-01~D-05)", 2)
T([["ID", "문제", "원인", "해결"],
   ["D-01", "중간 CAD를 웹으로 옮기려는데 cadquery import 실패", "설치된 OCP 빌드에 VTK 연동 클래스가 없음", "import 전에 해당 클래스 3개를 빈 클래스로 대체, OCC 테셀레이션만 사용. 이동 그룹 자동 분류"],
   ["D-02", "v3 하중 제어가 495 N까지 누름(E12)", "중앙값 필터 버퍼가 탐색 단계에서만 갱신 → 하중 단계에서 과거 0 N이 남음", "측정 함수 sense()에서 매 스텝 갱신하도록 구조 변경"],
   ["D-03", "적층 단면·3D에 마지막 층이 두 번 그려짐", "하부 목록에 넣은 뒤에도 '본딩됨' 플래그 잔존", "joints.length === k일 때만 현재 층 추가"],
   ["D-04", "숨겨진 탭에서 아틀라스 그림 예외", "캔버스 폭 0 → 타원 반지름 음수", "폭 50 px 미만이면 보류, 탭 표시 시 다시 그림"],
   ["D-05", "공정 윈도우 230 °C 열 전체가 '다이 없음'", "융점 미달로 접합 안 된 다이를 해제 후 '흡착 실패'로 해석", "가열 시작 시점의 다이 유무로 판정 → 미접합(NON_WET)으로 정상화"]],
  [1.2, 4.4, 5.0, 6.0], size=8.5)
P("특히 D-02는 '필터를 넣었더니 오히려 위험해진' 사례다. **신호 처리를 추가할 때는 그 상태가 언제 갱신되는지까지 설계해야 한다**는 교훈을 남겼다. "
  "이 문제 이후 모든 센서 신호 처리를 sense() 한 곳에 모았다.")

# ================================================================= 5. 장비 고도화 결과
pagebreak()
H("5. 장비 고도화 결과 — UI/UX와 기능 완결성")
F(SHOT("ui_compare_c.png"), "② v2 vs v3 비교 탭: 같은 레시피·같은 시드에서 두 제어기를 나란히 실행 (4단 순차 TCB)", W)
B(["**① 장비 운전**: 중간 CAD 3D가 공정 상태에 맞춰 움직인다(Z·X·광학 축, 히터 발열색, 적층 다이). 경보가 뜨면 원인과 조치가 바로 보이고, RESET → RECOVER로 복구한다. CSV 로그를 저장할 수 있다.",
   "**② v2 vs v3 비교**: 단일·4단 순차·4단 가접, 도어·열전대·잡음 고장 시나리오를 버튼 하나로 비교한다.",
   "**③ 공정 윈도우**: 히터 온도 × 하중 격자(108칸)마다 전체 공정을 실행해 판정 지도를 그린다. 강의의 '공정 윈도우'를 장비로 직접 찾는 실습이다.",
   "**④ 불량 아틀라스**: 강의 불량 유형 9종마다 메커니즘, 장비 변수, v3 대응, 강의 근거를 정리했다. '트윈에서 재현' 버튼으로 해당 불량을 바로 만들어 볼 수 있다.",
   "**설치 없이 실행**: index.html 하나를 더블클릭하면 된다(서버·인터넷 불필요). 시연 환경 위험을 줄였다."])
F(SHOT("ui_window_c.png"), "③ 공정 윈도우(v3, 단일 다이): 저온은 미접합, 50 N·고온은 브리지, 그 사이가 양호 영역 [모의]", W)
F(SHOT("ui_atlas_c.png"), "④ 불량 아틀라스: 강의 불량 유형 ↔ 장비 변수 ↔ 재현 버튼", W)

# ================================================================= 6. 한계
H("6. 한계와 다음 단계")
B(["**실측 검증 없음.** 모든 결과는 모델 안에서의 비교다. 열·하중 파라미터는 중간 과제의 계산값이고, IMC·자기정렬·젖음 파라미터는 [가정]이다. v2→v3의 **상대적 개선**은 의미가 있지만, 절대값을 실제 장비 성능으로 읽으면 안 된다.",
   "**재현하지 못한 불량.** 워피지에 의한 오픈(OPEN)과 다이 크랙(CRACK)은 표면장력 젖음 모델과 55 N 인터록 때문에 정상 경로에서 재현되지 않는다. 워피지 모델이 다음 과제다.",
   "**냉각 구간 TAL 미제어(I-03 잔여).** 냉각 속도 제어 또는 능동 냉각이 필요하다.",
   "**고온·고하중 조합의 과붕괴(I-04 잔여).** 용융 감지 지연을 줄이는 센서(툴 변위 미분 등) 또는 레시피 상한이 필요하다.",
   "**하이브리드 본딩·NCF·언더필 미포함.** 과제 안내 p11의 하이브리드 본딩은 솔더가 없는 Cu-Cu 접합이다. 표면 평탄도·활성화·어닐링이 핵심이라 이번 솔더 모델과 다른 플랜트가 필요하다.",
   "**CTE 보정의 유효 범위(I-10).** 척 온도를 레시피에서 잠그는 운용 규칙으로 대응했다."])

# ================================================================= 7. 결론
H("7. 결론")
P("중간 과제의 장비는 '정상 시나리오에서 한 장을 붙이는' 수준이었다. 이번 과제에서는 그 장비를 HBM 적층이라는 실제 산업 요구로 몰아붙였다. "
  "그 과정에서 **안전 5건, 센싱·제어 5건, 적층 3건의 결함**을 수치로 드러냈고, 모두 같은 조건에서 고친 결과를 비교했다. "
  "가장 중요한 배움은 두 가지다. 첫째, **장비를 아무리 잘 제어해도 공정 구조가 만드는 문제(아래층 재용융)는 공정 전략을 바꿔야 풀린다.** "
  "둘째, **중간에서 계산한 숫자(본딩 시프트 1.36 μm)가 다음 단계에서 결함의 원인으로 돌아온다.** 설계 계산은 끝나는 것이 아니라 다음 설계의 입력이 된다.")

# ================================================================= 부록
H("부록 A. 실행·재현 방법")
T([["목적", "방법"],
   ["웹 트윈 실행", "app/index.html 더블클릭 (Edge/Chrome). 예: index.html?preset=gang4&ver=v3&autostart=1&speed=20"],
   ["검증 재현", "node verify/issues.js → verify/results.json, verify/logs/*.csv"],
   ["그림 재생성", "python tools/make_figures.py → report/figs/"],
   ["CAD 메시 재생성", "cadquery 환경에서 python tools/export_meshes.py <중간 소스 폴더> app/assets/tcb_mesh.js"],
   ["개발 이력", "GitHub 저장소(github.com/Myoungm/TCB_DigitalTwin_v3) 커밋 이력과 docs/TROUBLESHOOTING.md"]], [3.4, 13.2])
H("부록 B. 강의·과제 근거")
T([["근거", "본문 사용처"],
   ["칩렛 기술 강의(12/03) p13~14, p23 — HBM·3D 적층", "1.2절 적층 확장의 동기"],
   ["칩렛 기술 강의 p41, p61 — CTE 정합·불일치, 얼라인먼트, 크랙", "I-10, S-02, 불량 아틀라스"],
   ["칩렛 기술 강의 p62 — 브리지, 오픈/비접합, 보이드·IMC", "I-03, I-04, S-03, 불량 아틀라스"],
   ["과제 안내 p9 — 정밀 제어·에러 핸들링", "4.1절 전체"],
   ["과제 안내 p11 — HBM TC 본딩·하이브리드 본딩, 디지털 트윈", "1.2절, 6장"],
   ["PBL 강의 p7 — 정렬 정밀도 ±1 μm", "S-02 판정 기준"],
   ["중간 과제 rev B — 횡변위 1.36 μm @ 50 N, 플렉셔 24.87 N/mm, 2노드 열 모델", "S-02, 플랜트 모델 전반"]], [8.6, 8.0])

# 쪽 번호
for s in doc.sections:
    p = s.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(); f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    r._element.append(f1); r._element.append(it); r._element.append(f2); r.font.size = Pt(9)
doc.save(OUT); print("saved", OUT)
