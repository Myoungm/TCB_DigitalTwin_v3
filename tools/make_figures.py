"""verify/results.json + verify/logs/*.csv → report/figs/*.png (보고서·PPT 공용 그림)
모든 수치는 디지털 트윈 모의 결과 [모의]. 색: v2 주황, v3 파랑, 부분 수정 청록 (검증된 범주 팔레트 1~3번)."""
import json, csv, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report", "figs"); os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(ROOT, "verify", "results.json"), encoding="utf-8"))
for f in ("Malgun Gothic", "맑은 고딕"):
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = f; break
plt.rcParams.update({"axes.unicode_minus": False, "font.size": 10, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": "#666666",
                     "xtick.color": "#666666", "ytick.color": "#666666", "axes.grid": True, "grid.color": "#e7e7e7", "grid.linewidth": 0.6,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 11.5,
                     "axes.titlecolor": "#191919", "legend.frameon": False, "savefig.dpi": 200, "lines.linewidth": 2})
C2, C3, CA, INK2 = "#f47230", "#257de0", "#00b894", "#666666"


def log(name):
    with open(os.path.join(ROOT, "verify", "logs", name + ".csv"), encoding="utf-8") as fh:
        rd = csv.reader(fh); head = next(rd); rows = list(rd)
    col = {h: i for i, h in enumerate(head)}
    def g(h, cast=float):
        out = []
        for r in rows:
            v = r[col[h]]
            out.append(None if v in ("", "null") else (cast(v) if cast else v))
        return out
    return g


def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(OUT, name), facecolor="white"); plt.close(fig); print("  ", name)


def label_end(ax, x, y, text, color, dy=0):
    ax.annotate(text, (x, y), xytext=(6, dy), textcoords="offset points", color="#191919", fontsize=9, va="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=color, lw=1))


# 1. 열 제어 (400 °C, 60 K/s 요청)
g2, g3 = log("I09_thermal_v2"), log("I09_thermal_v3")
fig, ax = plt.subplots(figsize=(7.2, 3.6))
for g, c, lab in ((g2, C2, "v2 PID"), (g3, C3, "v3 FF+PI+거버너")):
    t, st, th, sp = g("time_s"), g("state", None), g("heater_true_C"), g("T_sp_C")
    idx = [i for i, s in enumerate(st) if s in ("HEAT", "HOLD")]
    t0 = t[idx[0]]; tt = [t[i] - t0 for i in idx]
    ax.plot(tt, [th[i] for i in idx], color=c, label=lab + " 히터 참값")
    ax.plot(tt, [sp[i] for i in idx], color=c, lw=1.2, ls="--", label=lab + " 설정치")
ax.axhline(400, color="#c2c2c2", lw=1); ax.set_xlabel("가열 시작 후 시간 [s]"); ax.set_ylabel("온도 [°C]")
ax.set_title("I-09  출력 한계를 넘는 승온 요청(60 K/s) — v2 설정치는 6 s에 400 °C로 달아나고\n적분 포화로 목표 근처에서 25 s 이상 기어간다 / v3 설정치는 출력 여유를 따라간다", fontsize=10.5)
ax.legend(fontsize=8.5, loc="lower right", ncol=2)
save(fig, "fig_I09_thermal.png")

# 2. 열전대 이탈
fig, ax = plt.subplots(figsize=(7.2, 3.4))
for n, c, lab in (("I05_tc_v2", C2, "v2"), ("I05_tc_v3", C3, "v3")):
    g = log(n); t, th, tm = g("time_s"), g("heater_true_C"), g("heater_meas_C")
    ax.plot(t, th, color=c, label=lab + " 히터 참값")
    ax.plot(t, [x if x is not None else float("nan") for x in tm], color=c, lw=1, ls=":", label=lab + " 열전대 지시값")
ax.axhline(450, color="#dc3c3d", lw=1); ax.text(1, 452, "바이메탈 하드웨어 차단 450 °C", color="#191919", fontsize=8.5, va="bottom")
ax.set_xlabel("시간 [s]"); ax.set_ylabel("온도 [°C]")
ax.set_title(f"I-05  유지 중 열전대 이탈 — v2 히터 참값 {R['I05_tc_detach']['v2']['true_heater_max_C']:.0f} °C, v3 {R['I05_tc_detach']['v3']['detect_after_s']} s 만에 E05")
ax.legend(fontsize=8.5, loc="center left", bbox_to_anchor=(0.01, 0.62)); ax.set_ylim(0, 490)
save(fig, "fig_I05_tc.png")

# 3. 캡 높이 (과붕괴)
fig, ax = plt.subplots(figsize=(7.2, 3.4))
for n, c, lab in (("I04_collapse_v2", C2, "v2 (용융 후에도 20 N 유지)"), ("I04_collapse_v3", C3, "v3 (용융 감지→6 N→갭 유지)")):
    g = log(n); t, h = g("time_s"), g("cap_height_um")
    ax.plot(t, h, color=c, label=lab)
ax.axhline(15 * 0.5, color="#c2c2c2", lw=1, ls="--"); ax.text(35.5, 7.8, "목표 붕괴 50 % (캡 7.5 μm)", fontsize=8.5, color=INK2)
ax.axhline(15 * 0.15, color="#dc3c3d", lw=1); ax.text(35.5, 2.6, "브리지 판정 (붕괴 85 % 초과)", fontsize=8.5, color="#191919")
ax.set_xlim(35, 65); ax.set_xlabel("시간 [s]"); ax.set_ylabel("솔더 캡 높이 [μm]"); ax.set_ylim(0, 16.5)
ax.set_title("I-04  용융 중 과붕괴 — 캡 붕괴율 v2 100 % → v3 61 %")
ax.legend(fontsize=9, loc="upper right")
save(fig, "fig_I04_collapse.png")

# 4. 접촉 오판정 몬테카를로
d = R["I02_contact"]
fig, ax = plt.subplots(figsize=(6.4, 3.2))
groups = ["emi_normal", "emi_high"]; names = [("v2", C2), ("v2+filter", CA), ("v3", C3)]
w = 0.26
for k, (n, c) in enumerate(names):
    vals = [d[f"{g}/{n}"]["no_die_bond"] / d[f"{g}/{n}"]["runs"] * 100 for g in groups]
    xs = [i + (k - 1) * w for i in range(2)]
    bars = ax.bar(xs, vals, w - 0.03, color=c, label={"v2": "v2", "v2+filter": "v2 + 접촉 필터만", "v3": "v3"}[n])
    for x, v in zip(xs, vals): ax.text(x, v + 1.5, f"{v:.1f} %", ha="center", fontsize=8.5, color="#191919")
ax.set_xticks([0, 1]); ax.set_xticklabels(["평상 잡음", "임펄스 잡음 증가"]); ax.set_ylabel("빈 툴 본딩 비율 [%]"); ax.set_ylim(0, 100)
ax.set_title("I-02  로드셀 임펄스 잡음 → 흡착 실패 미감지 (시드 200개)")
ax.legend(fontsize=9, loc="upper left")
save(fig, "fig_I02_contact.png")

# 5. TAL vs 히터 온도
d = R["I03_tal"]
fig, ax = plt.subplots(figsize=(6.4, 3.3))
for n, c, lab in (("v2", C2, "v2 (히터 기준 5 s 유지)"), ("v3", C3, "v3 (계면 추정 TAL 5 s 계측)")):
    ax.plot(d["T"], d[n]["TAL_s"], color=c, marker="o", ms=6, label=lab)
    label_end(ax, d["T"][-1], d[n]["TAL_s"][-1], f"{d[n]['TAL_s'][-1]:.1f} s", c)
ax.set_xlabel("히터 설정 온도 [°C]"); ax.set_ylabel("실제 계면 TAL [s]"); ax.set_xlim(255, 380)
ax.set_title(f"I-03  같은 '5 s 유지'인데 TAL 편차 {d['v2']['TAL_spread_s']:.1f} s → {d['v3']['TAL_spread_s']:.1f} s")
ax.legend(fontsize=9, loc="upper left")
save(fig, "fig_I03_tal.png")

# 6. 고장 검출 시간 (로그 축)
fig, ax = plt.subplots(figsize=(7.2, 2.9))
rows = [("히터 단선", R["I06_heater_open"]), ("로드셀 단선", R["I07_loadcell_break"]), ("열전대 이탈", None)]
ys = []
for i, (n, dd) in enumerate(rows):
    y = 2 - i; ys.append(y)
    if dd is None:
        v3 = R["I05_tc_detach"]["v3"]["detect_after_s"]
        ax.plot([v3], [y], "o", color=C3, ms=9); ax.text(v3 * 1.25, y, f"v3 {v3} s", va="center", fontsize=9)
        ax.text(400, y, "v2 미검출 (참값 421 °C까지 가열)", va="center", ha="right", fontsize=9, color="#191919")
        continue
    a, b = dd["v2"]["stop_after_s"], dd["v3"]["stop_after_s"]
    ax.plot([b, a], [y, y], color="#c2c2c2", lw=2, zorder=1)
    ax.plot([a], [y], "o", color=C2, ms=9, zorder=2); ax.plot([b], [y], "o", color=C3, ms=9, zorder=2)
    ax.text(a * 1.15, y, f"v2 {a:g} s ({dd['v2']['alarm']})", va="center", fontsize=9)
    ax.text(b / 1.15, y, f"v3 {b:g} s ({dd['v3']['alarm']})", va="center", ha="right", fontsize=9)
ax.set_xscale("log"); ax.set_xlim(0.2, 1500); ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in rows]); ax.set_ylim(-0.6, 2.6)
ax.set_xlabel("고장 발생 → 정지까지 [s] (로그 축)"); ax.set_title("I-05·06·07  센서·액추에이터 고장 검출 시간")
save(fig, "fig_safety_detect.png")

# 7. 적층 정렬 누적
S = R["S_stack"]
fig, ax = plt.subplots(figsize=(6.8, 3.4))
for key, c, lab in (("v2_seq_8", C2, "v2 (바로 아래 다이 기준 정렬)"), ("v3_seq_8", C3, "v3 (기판 글로벌 피듀셜 + 시프트 보정)")):
    L = [j["L"] for j in S[key]["joints"]]; a = [j["align"] for j in S[key]["joints"]]
    ax.plot(L, a, color=c, marker="o", ms=6, label=lab); label_end(ax, L[-1], a[-1], f"{a[-1]:.2f} μm", c)
ax.axhline(1.0, color="#dc3c3d", lw=1); ax.text(1, 1.08, "정렬 허용 ±1 μm (PBL 강의 p7)", fontsize=8.5, color="#191919")
ax.set_xlabel("적층 층 번호"); ax.set_ylabel("기판 기준 절대 정렬 오차 [μm]"); ax.set_xlim(0.7, 9.2)
mc = S["align_mc"]
ax.set_title(f"S-02  8단 정렬 누적 — 50시드 최악층 평균 {mc['relative(v2)']['mean_worst_um']} → {mc['global+comp(v3)']['mean_worst_um']} μm (4단)")
ax.legend(fontsize=9, loc="upper left", bbox_to_anchor=(0, 0.92))
save(fig, "fig_S02_align.png")

# 8. 최하층 접합부: 적층 수에 따른 붕괴·재용융
sw = S["sweep_bottom"]
fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.2))
for key, c, lab in (("seq", C2, "순차 TCB (TC-NCF 유사)"), ("gang", C3, "가접 + 일괄 리플로우 (MR-MUF 유사)")):
    axs[0].plot(sw["layers"], [x["collapse"] for x in sw[key]], color=c, marker="o", ms=6, label=lab)
    axs[1].plot(sw["layers"], [x["remelt"] for x in sw[key]], color=c, marker="o", ms=6, label=lab)
axs[0].axhline(85, color="#dc3c3d", lw=1); axs[0].text(1, 87, "브리지 판정 85 %", fontsize=8.5)
axs[0].set_ylim(0, 100); axs[0].set_xlabel("적층 수"); axs[0].set_ylabel("1층 접합부 붕괴율 [%]"); axs[0].set_title("S-01  1층 접합부 붕괴율")
axs[1].set_xlabel("적층 수"); axs[1].set_ylabel("1층 접합부 용융 횟수"); axs[1].set_title("1층 접합부가 녹은 횟수")
axs[1].legend(fontsize=8.5, loc="center right")
save(fig, "fig_S01_bottom.png")

# 9. 4단 층별 붕괴율 비교
fig, ax = plt.subplots(figsize=(6.8, 3.3))
cases = (("v2_seq", C2, "v2 순차"), ("v3_seq", CA, "v3 순차"), ("v3_gang", C3, "v3 가접+일괄"))
w = 0.26
for k, (key, c, lab) in enumerate(cases):
    v = [j["collapse"] for j in S[key]["joints"]]; xs = [i + 1 + (k - 1) * w for i in range(len(v))]
    ax.bar(xs, v, w - 0.03, color=c, label=lab)
ax.axhline(85, color="#dc3c3d", lw=1); ax.text(4.45, 86.5, "브리지 85 %", fontsize=8.5, ha="right")
ax.set_xticks([1, 2, 3, 4]); ax.set_xticklabels(["L1(최하)", "L2", "L3", "L4(최상)"]); ax.set_ylabel("캡 붕괴율 [%]"); ax.set_ylim(0, 110)
ax.set_title("S-01  4단 HBM 적층 — 층별 붕괴율")
ax.legend(fontsize=9, loc="upper right", ncol=3, bbox_to_anchor=(1, 1.0))
save(fig, "fig_S01_layers.png")

# 10. CTE 가장자리 어긋남 vs 척 온도
d = R["I10_cte"]; ch = [100, 150, 200, 230]
fig, ax = plt.subplots(figsize=(6.0, 3.1))
ax.plot(ch, [d[f"chuck_{c}"]["v2"] for c in ch], color=C2, marker="o", ms=6, label="v2 (보정 없음)")
ax.plot(ch, [d[f"chuck_{c}"]["v3"] for c in ch], color=C3, marker="o", ms=6, label="v3 (척 150 °C 기준 피치 보정)")
ax.axhspan(-1, 1, color="#e7e7e7", lw=0); ax.text(102, 1.3, "±1 μm", fontsize=8.5, color=INK2)
ax.set_xlabel("척(기판 예열) 온도 [°C]"); ax.set_ylabel("다이 가장자리 어긋남 [μm]")
ax.set_title("I-10  CTE 보정은 설계 조건 근처에서만 유효")
ax.legend(fontsize=9, loc="upper left")
save(fig, "fig_I10_cte.png")
print("done")


