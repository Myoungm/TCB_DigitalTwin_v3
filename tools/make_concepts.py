"""처음 읽는 사람을 위한 개념 그림 → report/figs/concept_*.png
TCB 원리 · 공정 순서 · 솔더 접합 판정 · HBM 적층 전략 · 정렬 누적 · 접근 방법 · 시스템 구조
적층 그림의 용융 횟수는 verify/results.json에서 읽는다."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Ellipse, FancyArrowPatch, Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report", "figs")
R = json.load(open(os.path.join(ROOT, "verify", "results.json"), encoding="utf-8"))
plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False, "font.size": 11})

INK, MUTE = "#1b2333", "#5f6b7a"
SUB, DIE, BUMP, PAD = "#5a8a4a", "#3a4a63", "#c9a227", "#d96a2b"
TOOL, HEAT, HEAD, CHUCK = "#b9c0ca", "#e0533a", "#7f8ea3", "#a9b2bf"
V2, V3, OK = "#f47230", "#257de0", "#00b894"
BAD = "#d63031"


def canvas(w, h, xl, yl):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect("equal"); ax.axis("off")
    return fig, ax


def rect(ax, x, y, w, h, c, ec="none", lw=0, r=0.0, z=2, alpha=1):
    if r: p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=c, ec=ec, lw=lw, zorder=z, alpha=alpha)
    else: p = Rectangle((x, y), w, h, fc=c, ec=ec, lw=lw, zorder=z, alpha=alpha)
    ax.add_patch(p); return p


def arrow(ax, x0, y0, x1, y1, c=INK, lw=2, ms=16, style="-|>", z=5, ls="-", cs="arc3"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=ms, color=c, lw=lw, zorder=z, linestyle=ls, connectionstyle=cs))


def label(ax, x, y, t, tx, ty, size=10.5, c=INK, bold=False, ha="left"):
    ax.plot([x, tx - (0.08 if ha == "left" else -0.08)], [y, ty], color=MUTE, lw=0.8, zorder=6)
    ax.text(tx, ty, t, fontsize=size, color=c, va="center", ha=ha, fontweight="bold" if bold else None, zorder=7)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", pad_inches=0.08, facecolor="white"); plt.close(fig); print("saved", name)


# ---------------------------------------------------------------- 1. TCB 원리 단면
def bumps(ax, x0, x1, n, ytop, ybot, squash=0.0, pad=True, w=0.36):
    xs = [x0 + (x1 - x0) * (i + 0.5) / n for i in range(n)]
    h = ytop - ybot
    for x in xs:
        if pad: rect(ax, x - 0.24, ybot - 0.06, 0.48, 0.06, PAD, z=3)
        hh = h * (1 - squash); ww = w * (1 + 0.9 * squash)
        ax.add_patch(Ellipse((x, ybot + hh / 2), ww, hh, fc=BUMP, ec="#8a6d12", lw=0.6, zorder=3))
        rect(ax, x - 0.1, ytop - 0.08, 0.2, 0.08, "#9aa4b1", z=3)   # Cu 필러
    return xs


fig, ax = canvas(11, 5.2, (0, 15), (-0.4, 6.6))
rect(ax, 0.5, 0, 9.5, 0.9, CHUCK, r=0.08)
rect(ax, 1.5, 0.9, 7.5, 0.4, SUB, r=0.04)
bumps(ax, 3.4, 7.1, 6, 1.95, 1.36)
rect(ax, 3.2, 1.95, 4.1, 0.38, DIE, r=0.04)
rect(ax, 3.45, 2.33, 3.6, 0.55, TOOL, r=0.05)
rect(ax, 3.25, 2.88, 4.0, 0.42, HEAT, r=0.05)
rect(ax, 3.7, 3.3, 3.1, 1.0, HEAD, r=0.08)
rect(ax, 4.5, 4.3, 1.5, 1.2, "#95a3b6", r=0.05)
arrow(ax, 5.25, 6.4, 5.25, 5.55, INK, lw=3, ms=24)
ax.text(5.55, 6.05, "누르는 힘(하중)\n6 ~ 20 N", fontsize=11, color=INK, va="center", fontweight="bold")
for x in (2.6, 7.9):
    ax.plot([x, x + 0.15, x - 0.15, x], [3.05, 2.6, 2.25, 1.8], color=HEAT, lw=2.2, zorder=6)
    arrow(ax, x, 1.95, x + (0.45 if x < 5 else -0.45), 1.7, HEAT, lw=2, ms=12)
ax.text(1.0, 3.35, "열 → 솔더를 녹임\n(SnAg 융점 221 °C)", fontsize=10.5, color=HEAT, fontweight="bold", ha="left")
label(ax, 6.8, 4.95, "로드셀 · Z축: 힘과 높이를 잰다", 10.4, 4.95)
label(ax, 6.8, 3.8, "본딩 헤드", 10.4, 3.95)
label(ax, 7.25, 3.09, "펄스 히터 (열전대로 온도 측정)", 10.4, 3.25)
label(ax, 7.05, 2.6, "본딩 툴: 다이를 진공으로 잡는다", 10.4, 2.6)
label(ax, 7.3, 2.14, "다이(칩), 두께 수십~수백 μm", 10.4, 2.0)
label(ax, 6.8, 1.62, "범프: 구리 기둥 + 솔더 캡(높이 15 μm)", 10.4, 1.42, c=INK, bold=True)
label(ax, 8.6, 1.1, "기판(패드 위에 접합)", 10.4, 0.85)
label(ax, 9.5, 0.45, "스테이지(척): 기판을 150 °C로 예열", 10.4, 0.3)
save(fig, "concept_tcb.png")


# ---------------------------------------------------------------- 2. 공정 순서
steps = [("① 픽업", "PICKUP", "툴이 트레이의 다이를\n진공으로 집는다"),
         ("② 정렬", "ALIGN", "광학 프로브로 다이와\n기판 위치를 맞춘다"),
         ("③ 접근·접촉", "APPROACH·SEARCH", "천천히 내려가며\n닿는 순간을 찾는다"),
         ("④ 가압·가열", "LOAD·HEAT·HOLD", "누르면서 가열 →\n솔더가 녹아 젖는다"),
         ("⑤ 냉각", "COOL", "히터를 끄고 식혀\n솔더를 굳힌다"),
         ("⑥ 해제", "RELEASE", "진공을 풀고 툴만\n올라간다 → 접합 완료")]
fig, ax = canvas(13, 3.9, (0, 30), (-3.0, 5.2))
for i, (t, s, d) in enumerate(steps):
    x = i * 5.0
    rect(ax, x + 0.15, -2.85, 4.7, 7.9, "#f2f4f7", r=0.25, z=0)
    rect(ax, x + 0.8, 0.0, 3.4, 0.35, SUB, z=2)
    tool_y = {0: 3.0, 1: 3.0, 2: 1.45, 3: 1.1, 4: 1.1, 5: 3.1}[i]
    die_on_tool = i < 5
    hot = i == 3; cool = i == 4
    rect(ax, x + 1.6, tool_y, 1.8, 0.45, HEAT if hot else ("#7fb3e6" if cool else TOOL), r=0.05)
    rect(ax, x + 1.85, tool_y + 0.45, 1.3, 0.75, HEAD, r=0.05)
    if die_on_tool and i != 0:
        dy = tool_y - 0.25
        rect(ax, x + 1.5, dy, 2.0, 0.25, DIE)
        if i >= 3:
            for k in range(4): ax.add_patch(Ellipse((x + 1.75 + k * 0.5, 0.35 + (dy - 0.35) / 2), 0.34 if i == 3 else 0.3, (dy - 0.35), fc=BUMP, ec="none", zorder=3))
        else:
            for k in range(4): ax.add_patch(Ellipse((x + 1.75 + k * 0.5, dy - 0.15), 0.26, 0.3, fc=BUMP, ec="none", zorder=3))
    if i == 0:
        rect(ax, x + 1.5, tool_y - 0.25, 2.0, 0.25, DIE)
        for k in range(4): ax.add_patch(Ellipse((x + 1.75 + k * 0.5, tool_y - 0.4), 0.26, 0.3, fc=BUMP, ec="none", zorder=3))
        ax.text(x + 2.5, tool_y - 1.0, "진공 ON", ha="center", fontsize=9.5, color=V3, fontweight="bold")
    if i == 1:
        rect(ax, x + 3.3, 1.25, 1.3, 0.5, "#9fd3ea", r=0.05, alpha=0.9)
        ax.text(x + 3.95, 2.0, "광학 프로브", ha="center", va="bottom", fontsize=8.5, color=MUTE)
    if i == 2: arrow(ax, x + 4.3, 2.8, x + 4.3, 1.6, V3, lw=2, ms=12)
    if i == 3:
        arrow(ax, x + 2.5, 3.6, x + 2.5, 2.6, INK, lw=2.5, ms=14)
        ax.text(x + 2.5, 3.75, "힘 + 열", ha="center", fontsize=9.5, color=HEAT, fontweight="bold")
    if i == 5:
        rect(ax, x + 1.5, 0.75, 2.0, 0.25, DIE)
        for k in range(4): ax.add_patch(Ellipse((x + 1.75 + k * 0.5, 0.55), 0.34, 0.42, fc=BUMP, ec="none", zorder=3))
        arrow(ax, x + 4.3, 2.4, x + 4.3, 3.6, MUTE, lw=2, ms=12)
    ax.text(x + 2.5, 4.55, t, ha="center", fontsize=13, fontweight="bold", color=INK)
    ax.text(x + 2.5, -0.45, s, ha="center", fontsize=8.5, color=MUTE)
    ax.text(x + 2.5, -1.25, d, ha="center", va="top", fontsize=9.6, color=INK, linespacing=1.35)
    if i < 5: arrow(ax, x + 4.75, 2.0, x + 5.25, 2.0, MUTE, lw=1.6, ms=11)
save(fig, "concept_steps.png")


# ---------------------------------------------------------------- 3. 솔더 접합 판정
fig, ax = canvas(13, 3.8, (0, 28), (-2.4, 4.6))
cases = [("접합 전", "솔더 캡 높이 h0 = 15 μm", 0.0, None, MUTE),
         ("양호 (정상 접합)", "붕괴율 30 ~ 60 %\n솔더가 패드에 젖어 붙음", 0.45, None, OK),
         ("과붕괴 → 브리지", "붕괴율 ≥ 85 %\n옆 범프와 이어져 단락", 0.95, "bridge", BAD),
         ("미접합 (비젖음)", "온도·시간 부족으로\n솔더가 안 녹음", 0.0, "gap", V2)]
for i, (t, d, sq, kind, col) in enumerate(cases):
    x = i * 7.0
    rect(ax, x + 0.2, -2.25, 6.6, 6.7, "#f2f4f7", r=0.3, z=0)
    rect(ax, x + 1.0, 0.0, 5.0, 0.45, SUB)
    for k in range(2):
        rect(ax, x + 2.0 + k * 2.2 - 0.45, 0.45, 0.9, 0.1, PAD, z=3)
    top = 2.35 - (1.1 * sq if kind != "gap" else 0) + (0.35 if kind == "gap" else 0)
    rect(ax, x + 1.0, top, 5.0, 0.5, DIE)
    for k in range(2):
        cx = x + 2.0 + k * 2.2
        rect(ax, cx - 0.22, top - 0.55, 0.44, 0.55, "#9aa4b1", z=3)
        h = (top - 0.55) - 0.55 if kind != "gap" else 0.95
        y0 = 0.55 if kind != "gap" else (top - 0.55) - 0.95
        w = 0.9 + 1.6 * sq
        if kind == "bridge":
            ax.add_patch(Ellipse((cx + (0.55 if k == 0 else -0.55), y0 + h / 2), w, max(h, 0.18), fc=BUMP, ec="none", zorder=3))
        else:
            ax.add_patch(Ellipse((cx, y0 + h / 2), w * (0.85 if kind == "gap" else 1), h, fc=BUMP, ec="none", zorder=3))
    if kind == "bridge":
        ax.text(x + 3.1, 2.3, "솔더가 이어져 단락!", ha="center", fontsize=10, color=BAD, fontweight="bold")
    if kind == "gap":
        ax.annotate("", xy=(x + 4.2, 0.55), xytext=(x + 4.2, 1.15), arrowprops=dict(arrowstyle="<->", color=V2, lw=1.4))
        ax.text(x + 4.75, 0.85, "틈", fontsize=9.5, color=V2, va="center")
    if i == 0:
        ax.annotate("", xy=(x + 5.6, 0.55), xytext=(x + 5.6, top - 0.55), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.4))
        ax.text(x + 5.8, 1.2, "h0", fontsize=11, color=INK, va="center")
    ax.text(x + 3.5, 3.85, t, ha="center", fontsize=13, fontweight="bold", color=col)
    ax.text(x + 3.5, -0.4, d, ha="center", va="top", fontsize=10, color=INK, linespacing=1.35)
ax.text(14.0, -2.95, "붕괴율 = (h0 - 지금 높이) ÷ h0 × 100 %   ·   이 프로젝트의 목표는 50 %, 85 % 이상이면 브리지로 판정",
        ha="center", fontsize=11, color=INK, fontweight="bold")
save(fig, "concept_joint.png")


# ---------------------------------------------------------------- 4. HBM 적층 전략
S = R["S_stack"]
seq = [j["remelt"] for j in S["v3_seq"]["joints"]]; seqc = [j["collapse"] for j in S["v3_seq"]["joints"]]
gangc = [j["collapse"] for j in S["v3_gang"]["joints"]]
fig = plt.figure(figsize=(13, 4.9), dpi=200)
ax0 = fig.add_axes([0.0, 0.02, 0.25, 0.92]); ax0.set_xlim(0, 6); ax0.set_ylim(-0.6, 8.2); ax0.axis("off"); ax0.set_aspect("equal")
rect(ax0, 0.4, 0.0, 5.2, 0.5, SUB)
rect(ax0, 0.9, 0.75, 4.2, 0.45, "#6b7a92")
ax0.text(3.0, 0.97, "베이스(로직) 다이", ha="center", va="center", fontsize=8.5, color="white")
for k in range(8):
    y = 1.45 + k * 0.72
    for b in range(6): rect(ax0, 1.2 + b * 0.68, y - 0.2, 0.2, 0.2, BUMP, z=3)
    rect(ax0, 0.9, y, 4.2, 0.42, DIE)
    ax0.text(3.0, y + 0.21, f"DRAM {k + 1}", ha="center", va="center", fontsize=8, color="white")
ax0.text(3.0, 7.75, "HBM: 메모리 칩 8~12장을\n수직으로 쌓아 붙인다", ha="center", fontsize=11, fontweight="bold", color=INK)
ax0.text(3.0, -0.45, "같은 접합을 층 수만큼 반복", ha="center", fontsize=9.5, color=MUTE)


def grid(axx, title_, sub, cells, cols, col_labels, collapse, colr, gang=False):
    axx.set_xlim(-1.6, len(cols) * 1.5 + 2.6); axx.set_ylim(-1.5, 5.6); axx.axis("off")
    axx.text(-1.6, 5.25, title_, fontsize=13, fontweight="bold", color=colr)
    axx.text(-1.6, 4.65, sub, fontsize=9.8, color=MUTE)
    for c, lab in enumerate(col_labels): axx.text(c * 1.5 + 0.65, 4.05, lab, ha="center", fontsize=9, color=INK)
    for L in range(4):
        y = L * 0.95
        axx.text(-0.25, y + 0.4, f"{L + 1}층", ha="right", va="center", fontsize=10, color=INK)
        for c in range(len(cols)):
            st = cells[L][c]
            fc = {"melt": "#f8b9a4", "tack": "#d9dee6", "none": "white", "gang": "#a9d0f5"}[st]
            rect(axx, c * 1.5, y, 1.3, 0.8, fc, ec="#c3cad4", lw=0.8, r=0.08)
            txt = {"melt": "녹음", "tack": "가접", "none": "", "gang": "녹음"}[st]
            if txt: axx.text(c * 1.5 + 0.65, y + 0.4, txt, ha="center", va="center", fontsize=9, color=INK)
        n = sum(1 for s_ in cells[L] if s_ in ("melt", "gang"))
        cc = BAD if collapse[L] >= 85 else INK
        axx.text(len(cols) * 1.5 + 0.2, y + 0.4, f"{n}회 · 붕괴 {collapse[L]}%", va="center", fontsize=10, color=cc, fontweight="bold")
    axx.text(len(cols) * 1.5 + 0.2, 4.05, "용융 횟수 · 결과", fontsize=9, color=MUTE)


cells = [["none"] * 4 for _ in range(4)]
for L in range(4):
    for c in range(L, min(4, L + seq[L])): cells[L][c] = "melt"
ax1 = fig.add_axes([0.27, 0.05, 0.36, 0.9])
grid(ax1, "순차 TCB: 층마다 녹여 붙인다", "위층을 녹이는 열이 아래로 내려가 아래층이 다시 녹는다",
     cells, range(4), ["1층 본딩", "2층 본딩", "3층 본딩", "4층 본딩"], seqc, V2)
cells2 = [["none"] * 5 for _ in range(4)]
for L in range(4):
    cells2[L][L] = "tack"; cells2[L][4] = "gang"
ax2 = fig.add_axes([0.645, 0.05, 0.355, 0.9])
grid(ax2, "가접 + 일괄 리플로우", "녹는점 아래로 살짝 붙여 두고, 다 쌓은 뒤 한 번에 녹인다",
     cells2, range(5), ["1층", "2층", "3층", "4층", "일괄"], gangc, V3, gang=True)
fig.text(0.27, 0.0, f"v3 제어기, 4단 적층 [모의]. 셀 = 그 단계에서 해당 층 접합부의 상태. 85 % 이상이면 브리지.", fontsize=9.5, color=MUTE)
save(fig, "concept_hbm.png")


# ---------------------------------------------------------------- 5. 정렬 누적
fig, ax = canvas(12, 4.2, (0, 26), (-1.6, 7.4))
for side in range(2):
    x0 = side * 13.0
    rect(ax, x0 + 0.3, -1.45, 12.4, 8.6, "#f2f4f7", r=0.3, z=0)
    rect(ax, x0 + 1.5, 0.0, 9.0, 0.6, SUB)
    ax.plot([x0 + 6.0, x0 + 6.0], [0.6, 5.6], color=OK, ls="--", lw=1.6, zorder=6)
    ax.add_patch(Polygon([[x0 + 5.75, 0.6], [x0 + 6.25, 0.6], [x0 + 6.0, 1.0]], fc=OK, zorder=6))
    for k in range(4):
        off = (k + 1) * 0.45 if side == 0 else 0.06 * (1 if k % 2 else -1)
        y = 0.9 + k * 1.1
        rect(ax, x0 + 3.5 + off, y, 5.0, 0.7, DIE, z=3)
        ax.text(x0 + 4.4 + off, y + 0.35, f"{k + 1}층", ha="center", va="center", fontsize=9.5, color="white", zorder=4)
        if side == 0:
            ax.annotate("", xy=(x0 + 8.5 + off, y + 0.35), xytext=(x0 + 8.5, y + 0.35), arrowprops=dict(arrowstyle="->", color=BAD, lw=1.6), zorder=7)
            ax.text(x0 + 9.15 + off, y + 0.35, f"{k + 1}δ", fontsize=10, color=BAD, va="center")
    if side == 0:
        ax.text(x0 + 6.5, 6.55, "v2: 바로 아래 칩을 기준으로 정렬", ha="center", fontsize=13, fontweight="bold", color=V2)
        ax.text(x0 + 6.5, -0.95, "누를 때 헤드가 옆으로 밀리는 양(δ)이 층마다 더해진다", ha="center", fontsize=10, color=INK)
    else:
        ax.text(x0 + 6.5, 6.55, "v3: 모든 층이 기판의 기준 마크를 본다", ha="center", fontsize=13, fontweight="bold", color=V3)
        ax.text(x0 + 6.5, -0.95, "밀릴 양을 미리 반대로 보정 → 층이 늘어도 오차가 쌓이지 않는다", ha="center", fontsize=10, color=INK)
    ax.text(x0 + 6.25, 5.85, "기준 마크(피듀셜)", fontsize=9, color=OK)
save(fig, "concept_align.png")


# ---------------------------------------------------------------- 6. 접근 방법(흐름)
fig, ax = canvas(13, 3.0, (0, 31), (-2.6, 4.4))
flow = [("중간 장비 v2", "CAD 97부품 +\n제어 로직 그대로", MUTE),
        ("디지털 트윈", "가상 장비에서\n공정을 실행", INK),
        ("고장·잡음 시험", "일부러 망가뜨려 봄\n레시피 · 반복 실행", V2),
        ("결함 13건 발견", "원인 분석", BAD),
        ("v3로 수정", "제어 · 안전 ·\n정렬 개선", V3),
        ("같은 조건 재검증", "같은 난수 시드로\n전후 비교", OK)]
for i, (h, d, c) in enumerate(flow):
    x = i * 5.2
    rect(ax, x, 0.0, 4.5, 3.6, "#f2f4f7", ec=c, lw=1.6, r=0.3)
    ax.text(x + 2.25, 2.7, h, ha="center", fontsize=12.5, fontweight="bold", color=c)
    ax.text(x + 2.25, 1.45, d, ha="center", va="center", fontsize=10, color=INK, linespacing=1.35)
    if i < 5: arrow(ax, x + 4.55, 1.8, x + 5.15, 1.8, MUTE, lw=1.8, ms=13)
arrow(ax, 28.25, -0.1, 22.5, -0.1, MUTE, lw=1.4, ms=11, cs="arc3,rad=-0.25", ls="--")
ax.text(25.4, -2.2, "안 고쳐지면 → 공정 전략 자체를 바꾼다 (적층 S-01)", ha="center", fontsize=10.5, color=V3, fontweight="bold")
save(fig, "concept_method.png")


# ---------------------------------------------------------------- 7. 시스템 구조
fig, ax = canvas(13, 4.6, (0, 30), (-1.0, 10.0))
def blk(x, y, w, h, t, d, c, fc="#f2f4f7"):
    rect(ax, x, y, w, h, fc, ec=c, lw=1.8, r=0.3)
    ax.text(x + w / 2, y + h - 0.65, t, ha="center", fontsize=12, fontweight="bold", color=c)
    ax.text(x + w / 2, y + (h - 0.9) / 2, d, ha="center", va="center", fontsize=9.8, color=INK, linespacing=1.35)
blk(0.0, 5.2, 6.2, 3.6, "고장 주입", "도어 열림 · 열전대 이탈/단선\n히터·로드셀 단선 · 잡음\n비상정지", V2)
blk(8.2, 4.2, 8.6, 5.6, "플랜트 모델 (가상 장비)", "히터·계면 열 모델 · 하중/높이\n솔더 용융·붕괴 · IMC 성장\n센서 잡음·지연\n\nv2와 v3가 완전히 같다", INK, "#ffffff")
blk(19.0, 5.6, 5.4, 3.0, "센서값", "열전대 · 로드셀\nZ 엔코더 · 진공 압력", MUTE)
blk(19.0, 0.2, 5.4, 3.8, "제어기", "v2 또는 v3\n(유일하게 바뀌는 부분)\n플래그 7개로 개선 분리", V3, "#eaf2fc")
blk(8.2, 0.2, 8.6, 2.8, "판정", "참값(실제 온도·높이)으로\n양호 / 브리지 / 미접합 판단", OK)
blk(26.0, 2.2, 4.0, 5.2, "출력", "웹 화면\n(3D·그래프)\n\n검증 스크립트\n(results.json)", INK)
arrow(ax, 6.3, 7.0, 8.1, 7.0, V2); arrow(ax, 16.9, 7.1, 18.9, 7.1, MUTE); arrow(ax, 21.7, 5.5, 21.7, 4.1, MUTE)
arrow(ax, 18.9, 2.1, 16.0, 4.1, V3, cs="arc3,rad=0.0"); ax.text(17.9, 1.1, "명령\n(히터·Z)", fontsize=9, color=V3, ha="center", va="center")
arrow(ax, 12.5, 4.1, 12.5, 3.1, OK); arrow(ax, 24.5, 5.0, 25.9, 5.0, MUTE)
ax.text(0.1, -0.7, "제어기는 실제 장비처럼 센서값만 본다. 참값은 판정에만 쓴다 → 같은 입력이면 항상 같은 결과(1 ms 스텝, 난수 시드 고정)",
        fontsize=10, color=MUTE)
save(fig, "concept_arch.png")
