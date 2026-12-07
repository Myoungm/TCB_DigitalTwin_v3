"""verify/results.json + verify/logs/*.csv → 논문용(흑백, 한국어) / 발표용(영문, 컬러) 그림.
python tools/make_figures2.py paper  → report/figs_paper/*.png
python tools/make_figures2.py en     → report/figs_en/*.png
그림 안에는 제목을 넣지 않는다(논문은 캡션, 발표는 슬라이드 제목이 메시지를 맡는다). 모든 수치는 [모의]."""
import json, csv, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

MODE = sys.argv[1] if len(sys.argv) > 1 else "paper"
EN = MODE == "en"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report", "figs_en" if EN else "figs_paper"); os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(ROOT, "verify", "results.json"), encoding="utf-8"))
S = R["S_stack"]


def L(ko, en): return en if EN else ko


for f in ("Malgun Gothic", "맑은 고딕"):
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = f; break
base = {"axes.unicode_minus": False, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "savefig.dpi": 220, "lines.linewidth": 1.8}
if EN:
    base.update({"font.size": 12, "axes.edgecolor": "#9aa3ad", "axes.labelcolor": "#3d4650", "xtick.color": "#3d4650",
                 "ytick.color": "#3d4650", "axes.grid": True, "grid.color": "#e6e9ed", "grid.linewidth": 0.7, "lines.linewidth": 2.4})
    C2, C3, CA, REF, TXT = "#e8642c", "#1f6fd1", "#9aa3ad", "#b8322f", "#1d242c"
    LS2 = LS3 = "-"; M2 = M3 = "o"; HATCH = (None, None, None)
else:
    base.update({"font.size": 9, "axes.edgecolor": "black", "axes.labelcolor": "black", "xtick.color": "black",
                 "ytick.color": "black", "axes.grid": False, "axes.linewidth": 0.8})
    C2, C3, CA, REF, TXT = "black", "#808080", "#c8c8c8", "black", "black"
    LS2, LS3 = "-", "-"; M2, M3 = "s", "o"; HATCH = (None, "////", None)
plt.rcParams.update(base)
BAR_EC = "none" if EN else "black"


def log(name):
    with open(os.path.join(ROOT, "verify", "logs", name + ".csv"), encoding="utf-8") as fh:
        rd = csv.reader(fh); head = next(rd); rows = list(rd)
    col = {h: i for i, h in enumerate(head)}
    def g(h, cast=float):
        return [None if r[col[h]] in ("", "null") else (cast(r[col[h]]) if cast else r[col[h]]) for r in rows]
    return g


def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(OUT, name), facecolor="white"); plt.close(fig); print("  ", name)


def sz(w, h): return (w * 1.25, h * 1.25) if EN else (w * 0.82, h * 0.82)


def ref(ax, y, text, x, ha="left", dy=0.0, style="-"):
    ax.axhline(y, color=REF, lw=1, ls=style if not EN else ("-" if style == "-" else "--"))
    ax.text(x, y + dy, text, color=TXT, fontsize=8 if not EN else 10.5, ha=ha, va="bottom")


# 1. I-09 승온 요청 60 K/s
g2, g3 = log("I09_thermal_v2"), log("I09_thermal_v3")
fig, ax = plt.subplots(figsize=sz(7.2, 3.5))
for g, c, ls, lab in ((g2, C2, LS2, "v2 PID"), (g3, C3, LS3, L("v3 FF+PI+기준 거버너", "v3 FF + PI + reference governor"))):
    t, st, th, sp = g("time_s"), g("state", None), g("heater_true_C"), g("T_sp_C")
    idx = [i for i, s in enumerate(st) if s in ("HEAT", "HOLD")]
    t0 = t[idx[0]]; tt = [t[i] - t0 for i in idx]
    ax.plot(tt, [th[i] for i in idx], color=c, ls=ls, label=lab + L(" 히터 온도", " heater"))
    ax.plot(tt, [sp[i] for i in idx], color=c, lw=1.0, ls=(0, (4, 2)), label=lab + L(" 설정치", " setpoint"))
ax.set_xlabel(L("가열 시작 후 시간 [s]", "Time from heat start [s]")); ax.set_ylabel(L("온도 [°C]", "Temperature [°C]"))
ax.legend(fontsize=8 if not EN else 10, loc="lower right", ncol=1)
save(fig, "thermal.png")

# 2. I-05 열전대 이탈
fig, ax = plt.subplots(figsize=sz(7.2, 3.4))
for n, c, lab in (("I05_tc_v2", C2, "v2"), ("I05_tc_v3", C3, "v3")):
    g = log(n); t, th, tm = g("time_s"), g("heater_true_C"), g("heater_meas_C")
    ax.plot(t, th, color=c, label=lab + L(" 히터 실제 온도", " actual heater"))
    ax.plot(t, [x if x is not None else float("nan") for x in tm], color=c, lw=1, ls=":", label=lab + L(" 열전대 지시값", " thermocouple reading"))
ref(ax, 450, L("하드웨어 차단 450 °C", "hardware cutoff 450 °C"), 1)
ax.set_xlabel(L("시간 [s]", "Time [s]")); ax.set_ylabel(L("온도 [°C]", "Temperature [°C]")); ax.set_ylim(0, 490)
ax.legend(fontsize=8 if not EN else 10, loc="center left", bbox_to_anchor=(0.01, 0.6))
save(fig, "tc_detach.png")

# 3. I-04 캡 높이
fig, ax = plt.subplots(figsize=sz(7.2, 3.3))
for n, c, lab in (("I04_collapse_v2", C2, L("v2 (용융 후 20 N 유지)", "v2 (holds 20 N after melt)")),
                  ("I04_collapse_v3", C3, L("v3 (용융 감지 후 6 N, 높이 고정)", "v3 (drops to 6 N, holds height)"))):
    g = log(n); ax.plot(g("time_s"), g("cap_height_um"), color=c, label=lab)
ref(ax, 7.5, L("목표 붕괴 50 %", "target 50 % collapse"), 35.5, style="--")
ref(ax, 2.25, L("브리지 판정 85 %", "bridge limit 85 %"), 35.5)
ax.set_xlim(35, 65); ax.set_ylim(0, 16.5)
ax.set_xlabel(L("시간 [s]", "Time [s]")); ax.set_ylabel(L("솔더 캡 높이 [μm]", "Solder cap height [μm]"))
ax.legend(fontsize=8 if not EN else 10.5, loc="upper right")
save(fig, "collapse.png")

# 4. I-02 빈 툴 본딩 비율
d = R["I02_contact"]
fig, ax = plt.subplots(figsize=sz(6.2, 3.2))
names = [("v2", C2, "v2"), ("v2+filter", CA, L("v2 + 접촉 필터", "v2 + contact filter only")), ("v3", C3, "v3")]
w = 0.26
for k, (n, c, lab) in enumerate(names):
    vals = [d[f"{g}/{n}"]["no_die_bond"] / d[f"{g}/{n}"]["runs"] * 100 for g in ("emi_normal", "emi_high")]
    xs = [i + (k - 1) * w for i in range(2)]
    ax.bar(xs, vals, w - 0.03, color=c, label=lab, edgecolor=BAR_EC, lw=0.6, hatch=HATCH[k])
    for x, v in zip(xs, vals): ax.text(x, v + 1.5, f"{v:.1f}", ha="center", fontsize=8 if not EN else 10.5, color=TXT)
ax.set_xticks([0, 1]); ax.set_xticklabels([L("평상 잡음", "normal EMI"), L("임펄스 잡음 증가", "high impulse EMI")])
ax.set_ylabel(L("빈 툴 본딩 비율 [%]", "Bonded with no die [%]")); ax.set_ylim(0, 100)
ax.legend(fontsize=8 if not EN else 10.5, loc="upper left")
save(fig, "contact.png")

# 5. I-03 TAL
d = R["I03_tal"]
fig, ax = plt.subplots(figsize=sz(6.2, 3.2))
for n, c, m, lab in (("v2", C2, M2, L("v2 (히터 기준 5 s 유지)", "v2 (5 s by heater)")), ("v3", C3, M3, L("v3 (계면 추정 TAL 계측)", "v3 (TAL from interface observer)"))):
    ax.plot(d["T"], d[n]["TAL_s"], color=c, marker=m, ms=5, label=lab)
ax.set_xlabel(L("히터 설정 온도 [°C]", "Heater setpoint [°C]")); ax.set_ylabel(L("계면 TAL [s]", "Interface TAL [s]"))
ax.legend(fontsize=8 if not EN else 10.5, loc="upper left")
save(fig, "tal.png")

# 6. 고장 검출 시간
fig, ax = plt.subplots(figsize=sz(7.2, 2.7))
rows = [(L("히터 단선", "Heater open"), R["I06_heater_open"]), (L("로드셀 단선", "Load cell open"), R["I07_loadcell_break"]), (L("열전대 이탈", "Thermocouple off"), None)]
fs = 8 if not EN else 10.5
for i, (n, dd) in enumerate(rows):
    y = 2 - i
    if dd is None:
        v3 = R["I05_tc_detach"]["v3"]["detect_after_s"]
        ax.plot([v3], [y], M3, color=C3, ms=8); ax.text(v3 * 1.25, y, f"v3 {v3} s", va="center", fontsize=fs)
        ax.text(1300, y, L("v2 미검출 (421 °C까지 가열)", "v2 never detects (heater reaches 421 °C)"), va="center", ha="right", fontsize=fs, color=TXT)
        continue
    a, b = dd["v2"]["stop_after_s"], dd["v3"]["stop_after_s"]
    ax.plot([b, a], [y, y], color="#c2c2c2" if EN else "#999999", lw=1.5, zorder=1)
    ax.plot([a], [y], M2, color=C2, ms=8, zorder=2); ax.plot([b], [y], M3, color=C3, ms=8, zorder=2)
    ax.text(a * 1.15, y, f"v2 {a:g} s", va="center", fontsize=fs)
    ax.text(b / 1.15, y, f"v3 {b:g} s", va="center", ha="right", fontsize=fs)
ax.set_xscale("log"); ax.set_xlim(0.2, 1500); ax.set_yticks([2, 1, 0]); ax.set_yticklabels([r[0] for r in rows]); ax.set_ylim(-0.6, 2.6)
ax.set_xlabel(L("고장 발생부터 정지까지 [s] (로그 축)", "Time from fault to stop [s], log scale")); ax.grid(False, axis="y")
save(fig, "detect.png")

# 7. S-02 정렬 누적
fig, ax = plt.subplots(figsize=sz(6.8, 3.3))
for key, c, m, lab in (("v2_seq_8", C2, M2, L("v2 (바로 아래 다이 기준)", "v2: align to die below")),
                       ("v3_seq_8", C3, M3, L("v3 (기판 피듀셜 + 시프트 보정)", "v3: substrate fiducial + shift comp."))):
    Ls = [j["L"] for j in S[key]["joints"]]; a = [j["align"] for j in S[key]["joints"]]
    ax.plot(Ls, a, color=c, marker=m, ms=5, label=lab)
ref(ax, 1.0, L("허용 1 μm", "1 μm spec"), 1, dy=0.05)
ax.set_xlabel(L("층 번호", "Layer")); ax.set_ylabel(L("기판 기준 정렬 오차 [μm]", "Misalignment to substrate [μm]")); ax.set_xlim(0.7, 8.4)
ax.legend(fontsize=8 if not EN else 10.5, loc="upper left", bbox_to_anchor=(0, 0.95))
save(fig, "align.png")

# 8. S-01 최하층 vs 적층 수
sw = S["sweep_bottom"]
fig, axs = plt.subplots(1, 2, figsize=sz(8.4, 3.0))
for key, c, m, lab in (("seq", C2, M2, L("순차 TCB", "sequential TCB")), ("gang", C3, M3, L("가접 + 일괄 리플로우", "tack + gang reflow"))):
    axs[0].plot(sw["layers"], [x["collapse"] for x in sw[key]], color=c, marker=m, ms=5, label=lab)
    axs[1].plot(sw["layers"], [x["remelt"] for x in sw[key]], color=c, marker=m, ms=5, label=lab)
axs[0].axhline(85, color=REF, lw=1); axs[0].text(1, 87, L("브리지 85 %", "bridge 85 %"), fontsize=fs)
axs[0].set_ylim(0, 100); axs[0].set_xlabel(L("적층 수", "Stack height")); axs[0].set_ylabel(L("최하층 붕괴율 [%]", "Bottom-joint collapse [%]"))
axs[1].set_xlabel(L("적층 수", "Stack height")); axs[1].set_ylabel(L("최하층 용융 횟수", "Bottom-joint melt count"))
axs[1].legend(fontsize=fs, loc="center right")
if not EN:
    axs[0].text(-0.2, 1.02, "(a)", transform=axs[0].transAxes, fontsize=9); axs[1].text(-0.2, 1.02, "(b)", transform=axs[1].transAxes, fontsize=9)
save(fig, "bottom.png")

# 9. S-01 4단 층별 붕괴율
fig, ax = plt.subplots(figsize=sz(6.8, 3.2))
cases = (("v2_seq", C2, L("v2 순차", "v2 sequential")), ("v3_seq", CA, L("v3 순차", "v3 sequential")), ("v3_gang", C3, L("v3 가접+일괄", "v3 tack + gang")))
for k, (key, c, lab) in enumerate(cases):
    v = [j["collapse"] for j in S[key]["joints"]]; xs = [i + 1 + (k - 1) * w for i in range(len(v))]
    ax.bar(xs, v, w - 0.03, color=c, label=lab, edgecolor=BAR_EC, lw=0.6, hatch=HATCH[k])
ax.axhline(85, color=REF, lw=1)
ax.set_xticks([1, 2, 3, 4]); ax.set_xticklabels([L("L1 (최하)", "L1 (bottom)"), "L2", "L3", L("L4 (최상)", "L4 (top)")])
ax.set_ylabel(L("붕괴율 [%]", "Collapse [%]")); ax.set_ylim(0, 118)
ax.legend(fontsize=fs, loc="upper right", ncol=3)
save(fig, "layers.png")

# 10. I-10 CTE
d = R["I10_cte"]; ch = [100, 150, 200, 230]
fig, ax = plt.subplots(figsize=sz(6.0, 3.0))
ax.plot(ch, [d[f"chuck_{c}"]["v2"] for c in ch], color=C2, marker=M2, ms=5, label=L("v2 (보정 없음)", "v2 (no compensation)"))
ax.plot(ch, [d[f"chuck_{c}"]["v3"] for c in ch], color=C3, marker=M3, ms=5, label=L("v3 (150 °C 기준 피치 보정)", "v3 (pitch comp. at 150 °C)"))
ax.axhspan(-1, 1, color="#ececec", lw=0)
ax.set_xlabel(L("척 온도 [°C]", "Chuck temperature [°C]")); ax.set_ylabel(L("다이 가장자리 어긋남 [μm]", "Edge misalignment [μm]"))
ax.legend(fontsize=fs, loc="upper left")
save(fig, "cte.png")

# 11. 시스템 구조 블록도
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(9.5, 3.6) if EN else (7.4, 2.9)); ax.set_xlim(0, 30); ax.set_ylim(0, 11); ax.axis("off")
EC = "#3d4650" if EN else "black"; HL = "#1f6fd1" if EN else "black"
def blk(x, y, w, h, t, d="", ec=EC, lw=1.0, fc="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.25", fc=fc, ec=ec, lw=lw))
    ax.text(x + w / 2, y + h - 0.75, t, ha="center", va="top", fontsize=8.5 if not EN else 11, fontweight="bold", color=TXT)
    if d: ax.text(x + w / 2, y + (h - 1.6) / 2, d, ha="center", va="center", fontsize=7 if not EN else 9, color=TXT, linespacing=1.3)
def arr(x1, y1, x2, y2, t="", tx=0, ty=0):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=EC, lw=1.0, mutation_scale=10))
    if t: ax.text((x1 + x2) / 2 + tx, (y1 + y2) / 2 + ty, t, ha="center", va="center", fontsize=7.5 if not EN else 9, color=TXT)
blk(0.2, 6.2, 6.0, 4.3, L("고장 주입", "Fault injection"), L("도어 · 냉각수\n열전대 이탈/단선\n히터 · 로드셀 단선\n임펄스 잡음 · E-stop", "door · coolant\nTC detach / open\nheater · load-cell open\nimpulse EMI · E-stop"))
blk(8.4, 5.6, 9.0, 5.0, L("플랜트 (v2 = v3)", "Plant (identical for v2 and v3)"), L("2-노드 열 모델 · 하중/높이\n솔더 용융·붕괴 · IMC\nN단 열 사슬 · 자기정렬\n센서 잡음 · 지연", "2-node thermal · force / height\nsolder melt & collapse · IMC\nN-layer thermal chain · self-align\nsensor noise & lag"))
blk(19.8, 7.0, 5.0, 3.6, L("센서", "Sensors"), L("열전대 · 로드셀\nZ 엔코더 · 진공", "thermocouple · load cell\nZ encoder · vacuum"))
blk(19.8, 0.4, 5.0, 4.4, L("제어기", "Controller"), L("v2 또는 v3\n7개 플래그로\n개선 항목 분리", "v2 or v3\n7 flags isolate\neach change"), ec=HL, lw=1.8)
blk(8.4, 0.4, 9.0, 3.4, L("판정 (참값)", "Judge (ground truth)"), L("붕괴율 · TAL · IMC · 정렬", "collapse · TAL · IMC · alignment"))
blk(26.6, 3.2, 3.2, 5.0, L("출력", "Output"), L("웹 UI\nresults\n.json", "web UI\nresults\n.json"))
arr(6.3, 8.3, 8.3, 8.3); arr(17.5, 8.8, 19.7, 8.8); arr(22.3, 6.9, 22.3, 4.9)
arr(19.7, 2.6, 17.5, 5.5); ax.text(18.6, 1.4, L("히터 출력\nZ 명령", "heater\nZ cmd"), ha="center", va="center", fontsize=7 if not EN else 9, color=TXT)
arr(12.9, 5.5, 12.9, 3.9); arr(24.9, 5.7, 26.5, 5.7)
save(fig, "arch.png")
print("done", OUT)
