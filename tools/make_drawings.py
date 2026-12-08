"""v3에서 장비에 새로 추가하는 센서의 설계 도면 (report/drawings/).

  D1  TCB-SY-001  I/O·안전 구성도 (센서 → 제어기 → 구동부, 하드웨어 안전 체인)
  D2  TCB-HD-007  툴 높이 센서 브래킷 (부품도 + 헤드 장착도)
  D3  TCB-VC-001  다이 흡착 진공 라인 · 압력 센서 설치도

중간 과제 도면(tcb_drawings.py)과 같은 양식(3각법, KS B ISO 2768-mK, 표제란, 주기)을 따른다.
중간 과제는 cadquery 모델에서 투상선을 뽑았지만, 여기서 그리는 부품은 단순한 판재·블록이라
치수에서 직접 2D로 그린다. 헤드 치수는 중간 과제 tcb_params.py의 HEAD 스택 값을 그대로 쓴다.
[가정] 표시는 구매품 확정 전 가정값이다.

실행: python tools/make_drawings.py
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon

for f in ("Malgun Gothic", "NanumGothic", "AppleGothic"):
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = [f, "DejaVu Sans"]
        break
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "drawings"
OUT.mkdir(parents=True, exist_ok=True)

# 중간 과제 tcb_params.py 값 (툴 하단 = 0 기준 각 부품 하단 높이)
HEAD = dict(tool=(10, 10, 6), heater=(20, 20, 5), macor=(30, 30, 12), jacket=(40, 40, 15),
            loadcell=(30, 12), adapter=(50, 50, 10), arm=(60, 75, 30))
STACK = ["tool", "heater", "macor", "jacket", "loadcell", "adapter", "arm"]
OFF, z = {}, 0.0
for k in STACK:
    OFF[k] = z
    z += HEAD[k][1] if k == "loadcell" else HEAD[k][2]
CHUCK_TO_TOOL_AT_BOND = 1.5      # 척 상면 95 → 툴 하단 96.5 (기판 1.0 + 다이 0.5)

BLUE = "#1F6FD1"   # v3 신규
ORANGE = "#E8642C"
GRAY = "#555555"
W, H = 297, 210    # A4 가로


class Sheet:
    def __init__(self, title):
        self.fig = plt.figure(figsize=(W / 25.4, H / 25.4))
        a = self.ax = self.fig.add_axes([0, 0, 1, 1])
        a.set_xlim(0, W); a.set_ylim(0, H); a.set_aspect("equal"); a.axis("off")
        a.add_patch(Rectangle((8, 8), W - 16, H - 16, fill=False, lw=1.3))
        a.text(W - 10, H - 10, title, ha="right", va="top", fontsize=7, color="#666")

    # 기본 도형 --------------------------------------------------------
    def rect(self, x, y, w, h, hidden=False, lw=0.9, color="k", fill=None):
        self.ax.add_patch(Rectangle((x, y), w, h, fill=fill is not None, fc=fill or "none", ec=color,
                                    lw=0.45 if hidden else lw, ls=(0, (3, 2)) if hidden else "-"))

    def line(self, xs, ys, hidden=False, lw=0.9, color="k"):
        self.ax.plot(xs, ys, color=GRAY if hidden else color, lw=0.45 if hidden else lw,
                     ls=(0, (3, 2)) if hidden else "-", solid_capstyle="butt")

    def circle(self, x, y, r, hidden=False, lw=0.9):
        self.ax.add_patch(Circle((x, y), r, fill=False, ec=GRAY if hidden else "k",
                                 lw=0.45 if hidden else lw, ls=(0, (3, 2)) if hidden else "-"))

    def center(self, x0, y0, x1, y1):
        self.ax.plot([x0, x1], [y0, y1], color="#c33", lw=0.4, ls=(0, (8, 2, 1, 2)))

    def _arrow(self, x0, y0, x1, y1):
        self.ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                         arrowprops=dict(arrowstyle="<|-|>", lw=0.5, color="k", mutation_scale=6, shrinkA=0, shrinkB=0))

    def dim_h(self, xa, xb, y_part, y_dim, text, fs=6.5):
        s = 1 if y_dim > y_part else -1
        for x in (xa, xb):
            self.ax.plot([x, x], [y_part + s * 0.8, y_dim + s * 1.2], color="k", lw=0.35)
        self._arrow(xa, y_dim, xb, y_dim)
        self.ax.text((xa + xb) / 2, y_dim + 0.8, text, ha="center", va="bottom", fontsize=fs)

    def dim_v(self, ya, yb, x_part, x_dim, text, fs=6.5, side="left"):
        s = 1 if x_dim > x_part else -1
        for y in (ya, yb):
            self.ax.plot([x_part + s * 0.8, x_dim + s * 1.2], [y, y], color="k", lw=0.35)
        self._arrow(x_dim, ya, x_dim, yb)
        if side == "left":
            self.ax.text(x_dim - 0.8, (ya + yb) / 2, text, ha="right", va="center", fontsize=fs, rotation=90)
        else:
            self.ax.text(x_dim + 0.8, (ya + yb) / 2, text, ha="left", va="center", fontsize=fs, rotation=90)

    def note(self, x, y, xt, yt, text, fs=6.5, color="k"):
        self.ax.annotate(text, xy=(x, y), xytext=(xt, yt), fontsize=fs, color=color, va="center",
                         arrowprops=dict(arrowstyle="-|>", lw=0.45, color=color, mutation_scale=5))

    def label(self, x, y, text, fs=7):
        self.ax.text(x, y, text, ha="center", va="top", fontsize=fs, color="#333")

    def notes(self, lines, x, y, fs=6.3, dy=4.3, head="주기 (NOTES)", wrap=None, gap=0.0):
        import textwrap
        self.ax.text(x, y, head, fontsize=7.5, weight="bold", va="top")
        yy = y - 5
        for i, l in enumerate(lines):
            parts = textwrap.wrap(l, wrap) if wrap else [l]
            for j, part in enumerate(parts):
                self.ax.text(x + (0 if j == 0 else 3.2), yy, (f"{i + 1}. " if j == 0 else "") + part, fontsize=fs, va="top")
                yy -= dy
            yy -= gap

    def title_block(self, dwg_no, name, mat, qty, scale, finish, extra=""):
        a = self.ax
        x0, y0, w, h = W - 8 - 125, 8, 125, 4.4
        rows = [("도번", dwg_no), ("품명", name), ("재질", mat), ("수량", qty), ("척도", scale), ("표면처리", finish),
                ("투상법", "3각법 (KS B 0001)"), ("일반공차", "KS B ISO 2768-mK"), ("단위", "mm"),
                ("프로젝트", "TCB 디지털 트윈 v3 (첨단패키징 기말)"), ("작성일", "2026-12-08"),
                ("비고", extra or "개념 설계 도면 — 가공 전 검도 필요")]
        for i, (k, v) in enumerate(rows[::-1]):
            yy = y0 + i * h
            a.add_patch(Rectangle((x0, yy), 20, h, fill=False, lw=0.55))
            a.add_patch(Rectangle((x0 + 20, yy), w - 20, h, fill=False, lw=0.55))
            a.text(x0 + 10, yy + h / 2, k, ha="center", va="center", fontsize=5.8)
            a.text(x0 + 22, yy + h / 2, v, ha="left", va="center", fontsize=6.2,
                   weight="bold" if k in ("도번", "품명") else None)

    def save(self, stem):
        self.fig.savefig(OUT / f"{stem}.pdf")
        self.fig.savefig(OUT / f"{stem}.png", dpi=220)
        plt.close(self.fig)
        print("saved", OUT / f"{stem}.png")


# =====================================================================
# D2  TCB-HD-007  툴 높이 센서 브래킷
# =====================================================================
# 브래킷 좌표 (자켓 앞면에 닿는 판의 뒷면 중앙 하단 = 원점, x 좌우, y 앞(−)/뒤(+), z 위)
PL_W, PL_T, PL_H = 36.0, 5.0, 15.0           # 장착판 (자켓 앞면 40×15에 맞춤)
ARM_W, ARM_H, ARM_END = 20.0, 8.0, -30.0      # 암: 폭 20, 두께 8, 판 뒷면에서 30 mm 앞까지
BORE_D, BORE_Y = 12.0, -15.0                  # 프로브 보어 Ø12 H7 [가정: 프로브 외경 Ø12]
SLIT_W = 1.0
SCREW_Y = -25.5                               # 클램프 나사 M3 (x 방향 관통)
HOLE_X, HOLE_Z = 14.0, 7.5                    # 장착 구멍 Ø3.4, 카운터보어 Ø6.5 깊이 3.3 (암 위로 피함)
PROBE_L = 40.0
PROBE_RECESS = 1.0                            # 프로브 끝이 툴 하단보다 1.0 mm 위 (픽업 시 트레이 간섭 방지)


def drawing_height_bracket():
    sh = Sheet("v3 추가 센서 — 툴 높이 센서 브래킷")
    s = 2.0  # 부품도 척도 2:1

    # --- 정면도 (x–z), 앞(−y)에서 본 모습: 암이 앞에 보임
    fx, fz = 62, 92          # 원점의 도면 위치
    X = lambda x: fx + x * s
    Z = lambda zz: fz + zz * s
    sh.rect(X(-PL_W / 2), Z(0), PL_W * s, PL_H * s)
    sh.rect(X(-ARM_W / 2), Z(0), ARM_W * s, ARM_H * s)
    for hx in (-HOLE_X, HOLE_X):
        sh.circle(X(hx), Z(HOLE_Z), 3.4 / 2 * s)
        sh.center(X(hx) - 6, Z(HOLE_Z), X(hx) + 6, Z(HOLE_Z)); sh.center(X(hx), Z(HOLE_Z) - 6, X(hx), Z(HOLE_Z) + 6)
    # 보어 (z 방향 관통, 정면에서 숨은선), 슬릿 (가시)
    for bx in (-BORE_D / 2, BORE_D / 2):
        sh.line([X(bx), X(bx)], [Z(0), Z(ARM_H)], hidden=True)
    for sx in (-SLIT_W / 2, SLIT_W / 2):
        sh.line([X(sx), X(sx)], [Z(0), Z(ARM_H)])
    sh.center(X(0), Z(-4), X(0), Z(PL_H + 4))
    sh.dim_h(X(-PL_W / 2), X(PL_W / 2), Z(PL_H), Z(PL_H) + 8, f"{PL_W:g}")
    sh.dim_h(X(-HOLE_X), X(HOLE_X), Z(0), Z(0) - 16, f"{2 * HOLE_X:g} (자켓 M3 탭 피치)")
    sh.dim_h(X(-ARM_W / 2), X(ARM_W / 2), Z(0), Z(0) - 8, "20")
    sh.dim_v(Z(0), Z(PL_H), X(-PL_W / 2), X(-PL_W / 2) - 7, "15")
    sh.dim_v(Z(0), Z(ARM_H), X(PL_W / 2), X(PL_W / 2) + 6, "8", side="right")
    sh.dim_v(Z(0), Z(HOLE_Z), X(PL_W / 2), X(PL_W / 2) + 14, f"{HOLE_Z:g}", side="right")
    sh.note(X(HOLE_X) + 2, Z(HOLE_Z) + 2, X(HOLE_X) + 16, Z(PL_H) + 11, "2× Ø3.4 관통 (M3 볼트)")
    sh.label(X(0), Z(0) - 22, "정면도 (2:1)")

    # --- 평면도 (x–y), 정면도 위: 앞(−y)이 아래쪽
    tx, ty = fx, 200
    Y = lambda y: ty + y * s     # y=0(판 뒷면)이 위, 앞으로 갈수록 아래
    sh.rect(X(-PL_W / 2), Y(-PL_T), PL_W * s, PL_T * s)
    sh.rect(X(-ARM_W / 2), Y(ARM_END), ARM_W * s, (ARM_END * -1 - PL_T) * s)
    sh.circle(X(0), Y(BORE_Y), BORE_D / 2 * s)
    sh.center(X(0) - 15, Y(BORE_Y), X(0) + 15, Y(BORE_Y)); sh.center(X(0), Y(BORE_Y) + 15, X(0), Y(ARM_END) - 4)
    for sx in (-SLIT_W / 2, SLIT_W / 2):
        sh.line([X(sx), X(sx)], [Y(BORE_Y - BORE_D / 2), Y(ARM_END)])
    for dy in (-1.7, 1.7):   # 클램프 나사 구멍 (x 방향, 숨은선)
        sh.line([X(-ARM_W / 2), X(ARM_W / 2)], [Y(SCREW_Y + dy), Y(SCREW_Y + dy)], hidden=True)
    for hx in (-HOLE_X, HOLE_X):  # 장착 구멍 (y 방향, 숨은선)
        for dx in (-1.7, 1.7):
            sh.line([X(hx + dx), X(hx + dx)], [Y(0), Y(-PL_T)], hidden=True)
    sh.dim_v(Y(0), Y(-PL_T), X(-PL_W / 2), X(-PL_W / 2) - 6, "5")
    sh.dim_v(Y(0), Y(BORE_Y), X(PL_W / 2), X(PL_W / 2) + 6, "15", side="right")
    sh.dim_v(Y(0), Y(ARM_END), X(PL_W / 2), X(PL_W / 2) + 14, "30", side="right")
    sh.dim_v(Y(BORE_Y), Y(SCREW_Y), X(-ARM_W / 2), X(-ARM_W / 2) - 6, "10.5")
    sh.note(X(0) + BORE_D / 2 * s * 0.7, Y(BORE_Y) + BORE_D / 2 * s * 0.7, X(PL_W / 2) + 24, Y(BORE_Y) + 13,
            "Ø12 H7 관통 (프로브 보어)")
    sh.note(X(SLIT_W / 2), Y(ARM_END) + 3, X(PL_W / 2) + 24, Y(ARM_END) + 8, "슬릿 폭 1.0 (클램프)")
    sh.ax.text(X(-PL_W / 2) - 14, Y(-15), "평면도", fontsize=7, color="#333", va="center")

    # --- 우측면도 (y–z), 정면도 오른쪽: 앞(−y)이 왼쪽
    rx = 125
    R = lambda y: rx + (y + 30) * s     # y=−30(앞) → 왼쪽 끝, y=0 → 오른쪽 끝
    sh.rect(R(-PL_T), Z(0), PL_T * s, PL_H * s)
    sh.rect(R(ARM_END), Z(0), (-ARM_END - PL_T) * s, ARM_H * s)
    for by in (BORE_Y - BORE_D / 2, BORE_Y + BORE_D / 2):
        sh.line([R(by), R(by)], [Z(0), Z(ARM_H)], hidden=True)
    sh.center(R(BORE_Y), Z(-4), R(BORE_Y), Z(ARM_H + 4))
    sh.circle(R(SCREW_Y), Z(ARM_H / 2), 3.4 / 2 * s)
    sh.circle(R(SCREW_Y), Z(ARM_H / 2), 5.5 / 2 * s)
    for hz in (HOLE_Z - 1.7, HOLE_Z + 1.7):
        sh.line([R(-PL_T), R(0)], [Z(hz), Z(hz)], hidden=True)
    sh.dim_h(R(ARM_END), R(0), Z(0), Z(0) - 8, "30")
    sh.note(R(SCREW_Y) + 1, Z(ARM_H / 2) + 2.5, R(ARM_END) + 8, Z(PL_H) + 20, "M3 클램프 볼트 구멍\nØ3.4 / 반대편 M3 탭")
    sh.label((R(ARM_END) + R(0)) / 2, Z(0) - 16, "우측면도")

    # --- 장착도 (y–z 단면 개념도, 1:1): 헤드 스택 + 브래킷 + 프로브 + 척
    ax0, az0 = 245, 78          # 툴 축(y=0) / 척 상면 위치
    t0 = az0 + CHUCK_TO_TOOL_AT_BOND      # 본딩 순간 툴 하단
    Ya = lambda y: ax0 + y      # 앞(−y) = 왼쪽 (우측면도와 같은 방향)
    Za = lambda zz: t0 + zz
    parts = [("tool", "#cfcfcf"), ("heater", "#f2c9b6"), ("macor", "#efe9da"), ("jacket", "#cfe0f2"),
             ("adapter", "#e3e3e3"), ("arm", "#e3e3e3")]
    for k, c in parts:
        wdt = HEAD[k][1]; hgt = HEAD[k][2]
        sh.rect(Ya(-wdt / 2), Za(OFF[k]), wdt, hgt, fill=c, lw=0.7)
    lc_d, lc_h = HEAD["loadcell"]
    sh.rect(Ya(-lc_d / 2), Za(OFF["loadcell"]), lc_d, lc_h, fill="#f5e6a8", lw=0.7)
    names = {"tool": "본딩 툴", "heater": "AlN 히터", "macor": "MACOR 단열", "jacket": "수랭 자켓",
             "loadcell": "로드셀", "adapter": "플렉셔", "arm": "Z 암"}
    for k in STACK:
        hgt = HEAD[k][1] if k == "loadcell" else HEAD[k][2]
        wdt = HEAD[k][0] if k == "loadcell" else HEAD[k][1]
        ymax = min(wdt / 2, 30)
        sh.ax.text(Ya(ymax) + 1.5 if k != "arm" else Ya(10), Za(OFF[k] + hgt / 2), names[k], fontsize=5.6, va="center")
    # 척 · 기판 · 다이
    chuck_l, chuck_r = Ya(-48), Ya(36)
    sh.rect(chuck_l, az0 - 10, chuck_r - chuck_l, 10, fill="#d8d8d8", lw=0.7)
    sh.ax.text(chuck_r - 2, az0 - 5, "진공·예열 척 (150 °C)", fontsize=5.6, ha="right", va="center")
    sh.rect(Ya(-15), az0, 30, 1.0, fill="#9ec5a0", lw=0.5)
    sh.rect(Ya(-5), az0 + 1.0, 10, 0.5, fill="#7a7a7a", lw=0.5)
    # 브래킷 (자켓 앞면 y=−20, 하단 정렬)
    jy = -HEAD["jacket"][1] / 2
    zj = OFF["jacket"]
    sh.rect(Ya(jy) - PL_T, Za(zj), PL_T, PL_H, fill=BLUE, lw=0.7, color=BLUE)
    sh.rect(Ya(jy + ARM_END), Za(zj), -ARM_END - PL_T, ARM_H, fill="#9cc3ef", lw=0.7, color=BLUE)
    probe_y = jy + BORE_Y
    pz0 = PROBE_RECESS
    sh.rect(Ya(probe_y) - 6, Za(pz0), 12, PROBE_L, fill="#e9f1fb", lw=0.8, color=BLUE)
    sh.line([Ya(probe_y), Ya(probe_y)], [Za(pz0 + PROBE_L), Za(pz0 + PROBE_L) + 10], color=BLUE, lw=0.8)
    sh.center(Ya(probe_y), az0 - 3, Ya(probe_y), Za(pz0 + PROBE_L) + 3)
    sh.center(Ya(0), az0 - 3, Ya(0), Za(OFF["arm"] + 30) + 2)
    # 치수
    sh.dim_h(Ya(probe_y), Ya(0), Za(OFF["arm"] + 30), Za(OFF["arm"] + 30) + 7, "35 (툴 축 → 프로브 축)")
    gap = CHUCK_TO_TOOL_AT_BOND + PROBE_RECESS
    sh.dim_v(az0, Za(pz0), Ya(probe_y) - 6, Ya(probe_y) - 12, "")
    sh.note(Ya(probe_y) - 12, az0 + gap / 2, 122, 66,
            f"측정 갭 {gap:.1f} (1단 본딩 순간)\n프로브 끝 = 툴 하단 +1.0 (픽업 시 트레이 간섭 방지)", fs=5.8)
    sh.note(Ya(jy) - 2, Za(zj + PL_H - 2), 158, 158, "TCB-HD-007 브래킷\n(자켓 앞면 M3×2)", color=BLUE)
    sh.note(Ya(probe_y), Za(pz0 + PROBE_L) + 8, 158, 176,
            "정전용량 프로브 Ø12×40 [가정]\n케이블 위로 인출", fs=5.8, color=BLUE)
    sh.label(Ya(0), az0 - 12, "헤드 장착도 (우측에서 본 모습, 1:1, 본딩 순간)")

    sh.notes([
        "재질 Al 6061-T6, 블랙 아노다이징. 프로브 보어 Ø12 H7은 구매 프로브 외경 확정 후 수정 [가정].",
        "수랭 자켓(TCB-HD-004) 앞면(−y)에 M3 탭 2곳(피치 28, 깊이 5) 추가 → HD-004 rev C. 유로 Ø6과 1.5 mm 이상 떨어뜨릴 것 [확인 필요].",
        "자켓 앞면은 피팅(±x면)과 겹치지 않는 유일한 빈 면. 냉각 블록이라 브래킷 온도 ≈ 냉각수 온도 → 열팽창 표류 최소.",
        "프로브: 측정 범위 0.5–5 mm, 분해능 ≤ 0.1 μm, 사용 온도 ≤ 200 °C [가정] — 시뮬레이터 GAP_NOISE_UM = 0.10 μm에 대응.",
        "측정 대상: 척 상면(기판 바깥, 툴 축에서 −y 35 mm). 4단 적층 시 갭 2.5 → 약 4.7 mm (범위 안).",
        "MACOR·히터 열팽창은 프로브가 보지 못함. 본드 높이 제어는 용융 감지 후 '상대 붕괴량'만 쓰므로 유지 구간의 변화분만 오차.",
        "간섭: 대기 높이에서 프로브 끝은 광학 프로브 상면 위 3.5 mm. 다이 트레이는 다이 중심에서 −y 25 mm 이내로 제한.",
        "클램프: 슬릿 1.0 + M3 볼트 1개로 프로브 높이 조정(±5 mm) 후 고정. 조립 후 툴 하단을 척에 닿게 하여 영점 보정.",
    ], x=12, y=62, fs=5.7, dy=4.0)
    sh.title_block("TCB-HD-007", "툴 높이 센서 브래킷", "Al 6061-T6", "1", "2:1 (장착도 1:1)", "블랙 아노다이징",
                   extra="v3 추가 센서용 — 가공 전 검도 필요")
    sh.save("D2_TCB-HD-007_height_sensor_bracket")


# =====================================================================
# D3  TCB-VC-001  다이 흡착 진공 라인 · 압력 센서
# =====================================================================
def drawing_vacuum():
    sh = Sheet("v3 추가 센서 — 다이 흡착 진공 라인 · 압력 센서")
    a = sh.ax
    y0 = 150     # 주 배관 높이

    def box(x, y, w, h, text, ec="k", fc="white", fs=6.3, lw=0.8):
        a.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc=fc, ec=ec, lw=lw))
        a.text(x, y, text, ha="center", va="center", fontsize=fs)

    def pipe(xs, ys, color="k", lw=1.0, ls="-"):
        a.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="butt")

    a.text(14, 196, "(a) 배관 계통도 — ISO 1219 기호를 단순화", fontsize=7.5, weight="bold", va="top")
    # 진공원
    box(28, y0, 26, 14, "진공원\n이젝터 또는\n소형 진공 펌프\n−80 kPa [가정]", fs=5.6)
    pipe([41, 56], [y0, y0])
    # 3포트 솔레노이드 밸브 (흡착 / 파기)
    a.add_patch(Rectangle((56, y0 - 7), 14, 14, fc="white", ec="k", lw=0.8))
    a.add_patch(Rectangle((70, y0 - 7), 14, 14, fc="white", ec="k", lw=0.8))
    a.annotate("", xy=(68, y0 + 4), xytext=(58, y0 - 4), arrowprops=dict(arrowstyle="-|>", lw=0.6, mutation_scale=6))
    a.annotate("", xy=(72, y0 - 4), xytext=(82, y0 + 4), arrowprops=dict(arrowstyle="-|>", lw=0.6, mutation_scale=6))
    a.plot([84, 89], [y0 + 4, y0 + 4], color="k", lw=0.6); a.plot([89, 89], [y0 + 1, y0 + 7], color="k", lw=0.6)
    a.text(70, y0 + 10, "SV1 3포트 솔레노이드 밸브\n(DO: 흡착 ON / OFF 시 대기 개방 = 파기)", ha="center", fontsize=5.6)
    a.text(91, y0 + 4, "대기", fontsize=5.2, va="center")
    pipe([84, 104], [y0 - 3, y0 - 3]); pipe([104, 104], [y0 - 3, y0])
    pipe([104, 112], [y0, y0])
    # 필터
    a.add_patch(Polygon([[112, y0], [119, y0 + 6], [126, y0], [119, y0 - 6]], closed=True, fc="white", ec="k", lw=0.8))
    a.plot([119, 119], [y0 - 6, y0 + 6], color="k", lw=0.5, ls=(0, (2, 1)))
    a.text(119, y0 - 9, "라인 필터\n(플럭스·파티클)", ha="center", va="top", fontsize=5.6)
    pipe([126, 150], [y0, y0])
    # 티 + 압력 센서 (v3 신규)
    a.plot(150, y0, "o", color=BLUE, ms=3.5)
    pipe([150, 150], [y0, y0 + 14], color=BLUE)
    a.add_patch(Circle((150, y0 + 21), 7, fc="#e9f1fb", ec=BLUE, lw=1.0))
    a.text(150, y0 + 21, "PS1", ha="center", va="center", fontsize=6.5, color=BLUE, weight="bold")
    a.text(160, y0 + 24, "디지털 압력 센서 (v3 신규)\n−101 ~ 0 kPa, 아날로그 1–5 V\n+ 스위치 출력 1점 [가정]", fontsize=5.6, color=BLUE, va="center")
    pipe([150, 212], [y0, y0])
    a.text(181, y0 - 2.5, "Ø4 튜브, 티 → 콜렛 300 mm 이하", ha="center", va="top", fontsize=5.6)
    # 콜렛
    a.add_patch(Rectangle((212, y0 - 9), 18, 18, fc="#cfcfcf", ec="k", lw=0.8))
    a.text(221, y0 + 12, "본딩 툴 진공 콜렛\n(KQ2H04-M5A 피팅)", ha="center", fontsize=5.6)
    a.add_patch(Rectangle((215, y0 - 13), 12, 4, fc="#7a7a7a", ec="k", lw=0.6))
    a.text(221, y0 - 15, "다이 10×10", ha="center", va="top", fontsize=5.4)
    pipe([230, 238], [y0, y0], ls=":")
    # 척 라인 (선택)
    yc = 116
    pipe([20, 20, 28], [y0 - 7, yc, yc], ls=(0, (4, 2)), color=GRAY)
    box(38, yc, 20, 9, "SV2 (척 흡착)", ec=GRAY, fs=5.6)
    pipe([48, 150], [yc, yc], ls=(0, (4, 2)), color=GRAY)
    a.add_patch(Circle((150, yc + 9), 5, fc="white", ec=GRAY, lw=0.8, ls=(0, (3, 2))))
    pipe([150, 150], [yc, yc + 4], color=GRAY, ls=(0, (4, 2)))
    a.text(150, yc + 9, "PS2", ha="center", va="center", fontsize=5.6, color=GRAY)
    pipe([150, 212], [yc, yc], ls=(0, (4, 2)), color=GRAY)
    box(221, yc, 18, 9, "진공·예열 척", ec=GRAY, fs=5.6)
    a.text(158, yc + 9, "PS2는 선택 사항 (기판 흡착 확인) — 시뮬레이터에는 미반영", fontsize=5.6, color=GRAY, va="center")

    # (b) 판정 로직 — engine.js PICKUP 단계와 같음
    a.text(14, 100, "(b) 흡착 판정 — 시뮬레이터 engine.js PICKUP 단계와 같은 순서", fontsize=7.5, weight="bold", va="top")
    steps = [("접촉 판정\n(이동평균 필터)", "white"), ("SV1 ON\n진공 시작", "white"), ("0.15 s 안에\nPS1 ≤ −60 kPa?\n[가정 임계값]", "#e9f1fb"),
             ("흡착 성공\n→ ALIGN", "white")]
    xs = [28, 62, 98, 134]
    for (t, fc), x in zip(steps, xs):
        box(x, 78, 28, 16, t, fc=fc, ec=BLUE if fc != "white" else "k", fs=5.8)
    for xa, xb in zip(xs[:-1], xs[1:]):
        a.annotate("", xy=(xb - 14, 78), xytext=(xa + 14, 78), arrowprops=dict(arrowstyle="-|>", lw=0.6, mutation_scale=6))
    a.text(115, 81, "예", fontsize=5.6)
    a.annotate("", xy=(98, 58), xytext=(98, 70), arrowprops=dict(arrowstyle="-|>", lw=0.6, mutation_scale=6))
    a.text(100, 65, "아니오", fontsize=5.6)
    box(98, 52, 50, 11, "W10 경고: SV1 OFF, 0.5 mm 상승 후 재시도 (최대 2회)", ec=ORANGE, fs=5.6)
    box(98, 36, 50, 9, "3회째도 실패 → E10 고장 (다이 트레이·라인 점검)", ec=ORANGE, fs=5.6)
    a.annotate("", xy=(98, 40.5), xytext=(98, 46.5), arrowprops=dict(arrowstyle="-|>", lw=0.6, mutation_scale=6))
    a.annotate("", xy=(62, 70), xytext=(73, 52), arrowprops=dict(arrowstyle="-|>", lw=0.5, mutation_scale=5,
                                                               connectionstyle="arc3,rad=-0.3"))
    a.text(52, 60, "재시도", fontsize=5.6)

    sh.notes([
        "v2는 진공을 켜기만 하고 실제 흡착을 확인하지 않아, 잡음으로 접촉을 잘못 판정하면 빈 툴로 본딩을 진행했다(I-02).",
        "PS1은 티로 분기해 콜렛 가까이(Z 슬라이더 위) 설치 — 튜브 체적이 작아야 0.15 s 판정 창 안에 압력이 형성된다.",
        "PS1 아날로그 출력은 제어기 AI로, 스위치 출력은 DI로 이중 입력. 임계값 −60 kPa는 다이 크기·콜렛 구멍에 맞춰 조정 [가정].",
        "필터는 센서 앞(진공원 쪽)에 둔다: 플럭스 증기가 밸브·진공원으로 가는 것을 막고, 센서는 콜렛 압력을 그대로 본다.",
        "피팅 KQ2H04-M5A·Ø4 튜브는 중간 과제 BOM 품목 재사용. 진공원·밸브·센서 모델은 구매 전 선정 [가정].",
    ], x=152, y=100, fs=5.6, dy=3.3, wrap=80, gap=0.6)
    sh.title_block("TCB-VC-001", "다이 흡착 진공 라인·압력 센서", "— (구매품 조립)", "1 식", "NTS (비척도)", "—",
                   extra="계통도 — 배관 길이·센서 위치만 지정")
    sh.save("D3_TCB-VC-001_vacuum_line")


# =====================================================================
# D1  TCB-SY-001  I/O · 안전 구성도
# =====================================================================
def drawing_io():
    sh = Sheet("v3 I/O · 안전 구성도")
    a = sh.ax

    def box(x, y, w, h, text, ec="k", fc="white", fs=6.2, lw=0.8, bold=False):
        a.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.5", fc=fc, ec=ec, lw=lw))
        a.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight="bold" if bold else None)

    def arrow(x0, y0, x1, y1, color="k", lw=0.7, ls="-"):
        a.annotate("", xy=(x1, y1), xytext=(x0, y0),
                   arrowprops=dict(arrowstyle="-|>", lw=lw, color=color, mutation_scale=6, ls=ls, shrinkA=0, shrinkB=0))

    a.text(14, 198, "센서 → 제어기 → 구동부 (제어 경로)", fontsize=7.5, weight="bold", va="top")
    sensors = [("히터 열전대 K형", "AI · 0.3 s 지연", "k"), ("로드셀 (100 N급)", "AI · 앰프", "k"),
               ("Z 엔코더", "카운터", "k"), ("툴 높이 센서", "AI · v3 신규 (HD-007)", BLUE),
               ("진공 압력 PS1", "AI+DI · v3 신규 (VC-001)", BLUE), ("냉각수 유량 스위치", "DI", "k"),
               ("도어 인터록 스위치", "DI (2채널)", "k")]
    for k, (n, io, c) in enumerate(sensors):
        y = 178 - k * 12.3
        box(14, y, 58, 10, f"{n}\n{io}", ec=c, fc="#e9f1fb" if c == BLUE else "white", fs=5.7,
            lw=1.0 if c == BLUE else 0.8)
        arrow(72, y + 5, 96, y + 5, color=c)
    a.add_patch(FancyBboxPatch((96, 103), 92, 88, boxstyle="round,pad=0,rounding_size=2", fc="#fafafa", ec="k", lw=1.0))
    a.text(142, 187.5, "제어기 (MCU, 1 kHz)", ha="center", va="center", fontsize=7, weight="bold")
    box(101, 172, 82, 11, "상태기계 PICKUP → ALIGN → APPROACH → SEARCH\n→ LOAD → HEAT → HOLD → COOL → RELEASE", fs=5.3)
    box(101, 158, 39, 11, "온도 PID\n+ 기준 거버너", fs=5.6)
    box(144, 158, 39, 11, "하중 PI\n+ 본드 높이 유지", fs=5.6, ec=BLUE)
    a.text(142, 154, "교차 감시 (v3: 감시 대상과 다른 물리량으로 확인)", ha="center", fontsize=5.6, color=BLUE, weight="bold")
    box(101, 136, 82, 14, "열전대 ↔ 전력 모델 예측 온도\n|T_pred − Tmeas| > 25 K, 0.5 s → E05\n출력 80 % 3 s, 승온 < 2 K/s → E06", fs=5.3, ec=BLUE)
    box(101, 120, 82, 14, "로드셀 ↔ Z 위치 (예상 접촉 높이 −0.8 mm)\n하중 미검출 → E09 / 과하중 55 N → E07\n진공 미형성 → W10 재시도 → E10", fs=5.3, ec=BLUE)
    box(101, 106, 39, 11, "과온 420 °C → E08\n열전대 단선 → E04", fs=5.2)
    box(144, 106, 39, 11, "와치독 출력\n(펄스, 정지 시 끊김)", fs=5.4)
    acts = ["히터 SSR (PWM)", "Z 스테핑 모터 드라이버", "X 축 드라이버", "진공 SV1 / 척 SV2", "상태 표시등 · 부저"]
    for k, n in enumerate(acts):
        y = 172 - k * 15
        box(214, y, 58, 10, n, fs=5.8)
        arrow(188, y + 5, 214, y + 5)

    a.text(14, 99, "하드웨어 안전 체인 (제어기를 거치지 않음 — IEC 60204-1 정지 범주 0)", fontsize=7.5, weight="bold", va="top", color=ORANGE)
    chain = [("비상정지 버튼\n(E01)", 14), ("도어 인터록\n가열 중 열림 (E02)", 48), ("바이메탈 서모스탯\n히터 블록 450 °C [가정]", 82),
             ("와치독 타이머\nMCU 정지 감지", 116)]
    for t, x in chain:
        box(x, 76, 31, 13, t, ec=ORANGE, fs=5.4)
        arrow(x + 15.5, 76, x + 15.5, 69, color=ORANGE)
    a.plot([29.5, 131.5], [69, 69], color=ORANGE, lw=0.9)
    a.plot([131.5, 140], [69, 69], color=ORANGE, lw=0.9)
    arrow(140, 69, 152, 69, color=ORANGE)
    box(152, 62, 36, 14, "안전 릴레이\n(직렬 접점, 수동 리셋)", ec=ORANGE, fs=5.8, lw=1.2, bold=True)
    arrow(188, 72, 214, 86, color=ORANGE)
    arrow(188, 66, 214, 67, color=ORANGE)
    box(214, 81, 58, 10, "주 접촉기 → 히터 SSR 전원 차단", ec=ORANGE, fs=5.6)
    box(214, 63, 58, 10, "모터 드라이버 STO / 전원 차단", ec=ORANGE, fs=5.6)
    a.plot([272, 277, 277, 272], [86, 86, 177, 177], color=ORANGE, lw=0.6, ls=(0, (3, 2)))
    a.text(279, 130, "전원 쪽에서 차단", fontsize=5.2, color=ORANGE, va="center", rotation=90)
    arrow(163.5, 106, 131.5, 89, color=ORANGE, ls=(0, (3, 2)))

    a.text(14, 52, "범례:", fontsize=6, weight="bold", va="center")
    a.add_patch(Rectangle((28, 50), 8, 4, fc="#e9f1fb", ec=BLUE, lw=1.0)); a.text(38, 52, "v3에서 추가한 센서·기능", fontsize=5.8, va="center")
    a.add_patch(Rectangle((84, 50), 8, 4, fc="white", ec=ORANGE, lw=1.0)); a.text(94, 52, "하드웨어 안전 (소프트웨어 고장과 무관)", fontsize=5.8, va="center")
    a.text(14, 42, "경보 코드는 engine.js ALARMS 표와 같다. 와치독 → 안전 릴레이 경로와 바이메탈 서모스탯은\n실제 장비 설계 항목이며 시뮬레이터에는 개념만 있다.",
           fontsize=5.5, va="center", color="#444")
    sh.title_block("TCB-SY-001", "I/O·안전 구성도 (v3)", "—", "1 식", "NTS (비척도)", "—",
                   extra="블록도 — 배선도 아님")
    sh.save("D1_TCB-SY-001_io_safety")


if __name__ == "__main__":
    drawing_io()
    drawing_height_bracket()
    drawing_vacuum()
