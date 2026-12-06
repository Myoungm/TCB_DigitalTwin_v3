"""음성 해설 시뮬레이션 영상: Edge 신경망 TTS(나레이션) + 헤드리스 Edge 녹화(트윈 조작) → ffmpeg 합성(자막 포함)
사용: python tools/make_video.py   → video/TCB_DigitalTwin_v3_시연.mp4, video/narration.srt"""
import asyncio, base64, json, os, subprocess, time, shutil
from pathlib import Path
import edge_tts
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
VID = ROOT / "video"; TMP = VID / "_tmp"; TMP.mkdir(parents=True, exist_ok=True)
VOICE = "ko-KR-SunHiNeural"
URL = (ROOT / "app" / "index.html").as_uri()

# 페이지 안에서 쓰는 보조 함수: 자막 배너, 버튼 클릭, 상태 대기 후 실행
HELPERS = r"""
window.V = {
  banner(t){ return; let b=document.getElementById('vbanner'); if(!b){ b=document.createElement('div'); b.id='vbanner';
    b.style.cssText='position:fixed;left:24px;top:76px;z-index:99;background:rgba(15,27,45,.92);color:#fff;font:600 22px "Malgun Gothic";padding:10px 18px;border-radius:10px;box-shadow:0 4px 14px rgba(0,0,0,.25)';
    document.body.appendChild(b);} b.textContent=t; b.style.display=t?'block':'none'; },
  click(txt){ const b=[...document.querySelectorAll('button')].find(x=>x.textContent.trim().includes(txt)); if(b) b.click(); return !!b; },
  after(state, ms, fn){ let t=null; const id=setInterval(()=>{ const m=APP.m; if(t===null && m && m.state===state) t=Date.now(); if(t!==null && Date.now()-t>=ms){ clearInterval(id); fn(); } }, 50); },
  overlay(src){ let o=document.getElementById('vovl'); if(!src){ if(o) o.remove(); return; } if(!o){ o=document.createElement('img'); o.id='vovl'; o.style.cssText='position:fixed;left:0;top:'+(src.includes('title_card')?0:62)+'px;width:100%;height:'+(src.includes('title_card')?'100%':'auto')+';object-fit:cover;z-index:90;background:#eef2f7'; document.body.appendChild(o);} o.src=src; },
  when(state, fn){ const id=setInterval(()=>{ const m=APP.m; if(m && m.state===state){ clearInterval(id); fn(); } }, 50); },
  speed(s){ APP.setSpeed(s); const r=document.querySelector('#speed'); if(r){ r.value=s; } const l=document.querySelector('#speedV'); if(l) l.textContent=s+'×'; },
};
"""

SEG = [
    dict(t="TCB Digital Twin v3", js=["APP.showTab('run')", "APP.preset('single')", "APP.setVer('v3')", "V.speed(3)", "APP.setCam('iso')", "APP.start()"],
         say="중간 과제에서 설계한 TCB 장비를 그대로 옮긴 디지털 트윈입니다. 중간 CAD 97개 부품이 공정 상태에 맞춰 움직이고, 아래 그래프는 히터 온도, 하중, 솔더 캡 높이를 실시간으로 보여줍니다. 이번 과제의 질문은 하나입니다. 이 장비로 HBM을 쌓으면 무엇이 깨지는가."),
    dict(t="① v2 제어기로 HBM 4단 순차 본딩", js=["APP.preset('seq4')", "APP.setVer('v2')", "V.speed(24)", "APP.start()", "APP.setCam('head')"],
         say="먼저 중간 버전인 v2 제어기로 네 단을 순차 본딩해 보겠습니다. 오른쪽 적층 단면을 보시면, 위층을 붙일 때마다 아래층 접합부가 다시 녹습니다. 녹은 솔더에 같은 하중이 계속 걸리면서 모든 층의 붕괴율이 100퍼센트, 즉 옆 범프와 이어지는 브리지 불량이 됩니다."),
    dict(t="② 고장 주입: 가열 중 열전대 이탈 (v2)", js=["APP.preset('single')", "APP.setVer('v2')", "V.speed(5)", "APP.setCam('iso')", "APP.start()", "V.when('HOLD', ()=>{ APP.fault('tc_detach', true); V.speed(2); })"],
         say="이번에는 고장을 넣어 보겠습니다. 유지 단계에서 열전대가 히터에서 떨어지면, v2는 온도가 떨어졌다고 착각해 출력을 최대로 올립니다. 왼쪽 위 수치에서 실제 히터 온도가 400도를 넘어가는데도, 경보는 울리지 않습니다.", pad=3.0),
    dict(t="③ 같은 고장, v3: 타당성 검사로 0.55 s 차단 → RESET → 복구", js=["APP.fault('tc_detach', false)", "APP.setVer('v3')", "V.speed(5)", "APP.start()", "V.when('HOLD', ()=>{ APP.fault('tc_detach', true); V.speed(2); })",
                                                                   "V.after('FAULT', 5000, ()=>{ APP.fault('tc_detach', false); V.speed(5); V.click('RESET'); })"],
         say="같은 고장을 v3에 넣으면, 투입 전력으로 예측한 온도와 측정값이 어긋나는 순간 0.5초 만에 E05 경보와 함께 히터를 차단합니다. 경보 창에는 원인과 조치가 표시되고, 리셋을 누르면 장비가 스스로 원점으로 복귀합니다.", pad=4.0),
    dict(t="④ 공정 전략 변경: 가접 + 일괄 리플로우 (v3)", js=["APP.preset('gang4')", "APP.setVer('v3')", "V.speed(22)", "APP.start()", "APP.setCam('head')"],
         say="아래층 재용융은 제어만으로는 풀리지 않았습니다. 그래서 공정 전략을 바꿨습니다. 각 층을 융점 아래에서 가접만 해 두고, 네 층을 다 쌓은 뒤 한 번에 리플로우합니다. 모든 접합부가 단 한 번만 녹고, 붕괴율은 30퍼센트로 균일하며, 판정은 양호입니다.", pad=3.0),
    dict(t="⑤ v2 vs v3 — 같은 플랜트, 같은 시드, 제어기만 다르게", js=["APP.showTab('cmp')", "document.querySelector('#cmpPreset').value='seq4'", "APP.runCompare()"],
         say="비교 탭에서는 같은 레시피, 같은 난수 시드로 v2와 v3를 나란히 실행합니다. 플랜트 모델은 완전히 같고 제어기만 다르기 때문에, 결과의 차이는 오직 설계에서 나옵니다. v3는 정렬 오차를 0.3 마이크로미터 이하로 억제하지만, 순차 본딩에서는 여전히 최하층이 브리지라는 것도 그대로 보여줍니다."),
    dict(t="⑥ 공정 윈도우 — 온도 × 하중 108조합", js=["APP.showTab('win')", "V.overlay(OVL)"], minDur=0,
         say="공정 윈도우 탭은 히터 온도와 하중 108개 조합마다 전체 공정을 실행해 판정 지도를 그립니다. 낮은 온도에서는 미접합, 높은 온도와 큰 하중에서는 브리지, 그 사이가 양호 영역입니다. 강의에서 배운 공정 윈도우를 장비로 직접 찾는 실습입니다.", pad=6.0),
    dict(t="⑦ 불량 아틀라스 — 강의 불량 유형 ↔ 장비 변수 ↔ 재현", js=["V.overlay(null)", "APP.showTab('atlas')"],
         say="불량 아틀라스는 강의에서 배운 불량 유형을 장비 변수와 연결합니다. 카드마다 메커니즘, 조절할 장비 변수, v3의 대응, 강의 근거를 정리했고, 재현 버튼을 누르면 해당 불량이 트윈에서 바로 만들어집니다. 강의 내용과 장비 설계가 한 화면에서 이어집니다.", pad=5.0),
    dict(t="TCB Digital Twin v3 · GitHub에서 코드·검증·이력 확인", js=["V.banner('')", "V.overlay(TTL)"],
         say="정리하면, 중간 장비를 적층 공정으로 몰아붙여 열세 건의 결함을 찾았고, 모두 같은 조건에서 고친 결과를 숫자로 비교했습니다. 모든 코드와 검증 과정, 개발 이력은 GitHub 저장소에 있습니다. 감사합니다.", pad=1.5),
]


async def tts():
    for i, s in enumerate(SEG):
        p = TMP / f"n{i:02d}.mp3"
        await edge_tts.Communicate(s["say"], VOICE, rate="+6%").save(str(p))


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode().strip())


def srt_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int((s - int(s)) * 1000):03d}"


def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def split_sentences(t):
    import re
    return [x.strip() for x in re.split(r"(?<=[.?])\s+", t) if x.strip()]


def chunks(sent, n=44):
    """자막 한 줄(띠 안에 한 줄)로 들어가도록 쉼표 → 공백 순으로 나눔"""
    if len(sent) <= n: return [sent]
    parts, cur = [], ""
    for w in [x + ("," if i < len(sent.split(", ")) - 1 else "") for i, x in enumerate(sent.split(", "))]:
        if cur and len(cur) + 1 + len(w) > n: parts.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    if cur: parts.append(cur)
    out = []
    for p_ in parts:
        while len(p_) > n:
            cut = p_.rfind(" ", 0, n) if p_.rfind(" ", 0, n) > n // 3 else p_.find(" ", n // 2)
            if cut < 0: break
            out.append(p_[:cut]); p_ = p_[cut + 1:]
        out.append(p_)
    return out


W, H_PAGE, H = 1600, 784, 900  # 페이지 1600×784 + 아래 자막 띠 116 px = 1600×900 (16:9)


def main():
    asyncio.run(tts())
    D = [dur(TMP / f"n{i:02d}.mp3") for i in range(len(SEG))]
    print("narration", [round(d, 1) for d in D], "total", round(sum(D), 1))
    FR = TMP / "frames"
    if FR.exists(): shutil.rmtree(FR)
    FR.mkdir()
    ts, starts = [], []
    with sync_playwright() as p:
        # GPU(D3D11) 렌더 + CDP 스크린캐스트(JPEG q92): Playwright 기본 녹화(VP8 저비트레이트)보다 글자가 선명함
        b = p.chromium.launch(channel="msedge", headless=True, args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])
        ctx = b.new_context(viewport={"width": W, "height": H_PAGE})
        pg = ctx.new_page(); cdp = ctx.new_cdp_session(pg)

        def on_frame(e):
            (FR / f"f{len(ts):06d}.jpg").write_bytes(base64.b64decode(e["data"]))
            ts.append(e["metadata"]["timestamp"])
            cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
        cdp.on("Page.screencastFrame", on_frame)

        def wait_until(t):
            ms = (t - time.time()) * 1000
            if ms > 0: pg.wait_for_timeout(ms)

        pg.goto(URL); pg.wait_for_function("() => !!window.APP"); pg.evaluate(HELPERS)
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": W, "maxHeight": H_PAGE})
        while not ts: pg.wait_for_timeout(20)
        T0 = ts[0]
        pg.wait_for_timeout(1000)
        for i, s in enumerate(SEG):
            starts.append(time.time() - T0)
            seg0 = time.time(); timed = []
            for js in s["js"]:
                if isinstance(js, str): js = js.replace("OVL", json.dumps((ROOT / 'report' / 'shots' / 'ui_window_c.png').as_uri())).replace("TTL", json.dumps((ROOT / 'report' / 'shots' / 'title_card.png').as_uri()))
                if isinstance(js, tuple): timed.append(js)
                else: pg.evaluate(js)
            L = max(D[i] + s.get("pad", 1.2), s.get("minDur", 0))
            for dly, js in sorted(timed):
                wait_until(seg0 + dly); pg.evaluate(js)
            wait_until(seg0 + L)
        pg.wait_for_timeout(500)
        total = time.time() - T0
        cdp.send("Page.stopScreencast")
        ctx.close(); b.close()
    print("frames", len(ts), "avg fps", round(len(ts) / total, 1))
    # 가변 간격 프레임 → concat 목록(각 프레임의 실제 표시 시간)
    rel = [t - T0 for t in ts] + [total]
    with open(TMP / "frames.txt", "w", encoding="utf-8") as f:
        for k in range(len(ts)):
            f.write(f"file 'frames/f{k:06d}.jpg'\nduration {max(0.001, rel[k + 1] - rel[k]):.4f}\n")
        f.write(f"file 'frames/f{len(ts) - 1:06d}.jpg'\n")
    # 오디오: 각 나레이션을 세그먼트 시작 + 0.4 s
    inputs, filt = [], []
    for i in range(len(SEG)):
        inputs += ["-i", f"n{i:02d}.mp3"]
        ms = int((starts[i] + 0.4) * 1000); filt.append(f"[{i + 1}:a]adelay={ms}|{ms}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(SEG))) + f"amix=inputs={len(SEG)}:normalize=0,apad[aout]"
    # 자막: 문장 → 한 줄 단위, 나레이션 길이를 글자 수 비례 배분. SRT(제출용) + ASS(영상 하단 띠에 굽기)
    srt, ev, k = [], [], 1
    for i, s in enumerate(SEG):
        lines = [c for x in split_sentences(s["say"]) for c in chunks(x)]
        tot = sum(len(x) for x in lines); t = starts[i] + 0.4
        for x in lines:
            d = D[i] * len(x) / tot
            srt.append(f"{k}\n{srt_time(t)} --> {srt_time(t + d)}\n{x}\n"); k += 1
            ev.append(f"Dialogue: 0,{ass_time(t)},{ass_time(t + d)},Sub,,0,0,0,,{x}")
            t += d
        end = starts[i + 1] if i + 1 < len(SEG) else total
        ev.append(f"Dialogue: 0,{ass_time(starts[i])},{ass_time(end)},Title,,0,0,0,,{s['t']}")
    (VID / "narration.srt").write_text("\n".join(srt), encoding="utf-8")
    (VID / "narration.md").write_text("# 음성 해설 원고 (Edge TTS, " + VOICE + ")\n\n" + "\n\n".join(f"## {s['t']}\n{s['say']}" for s in SEG) + "\n", encoding="utf-8")
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Malgun Gothic,21,&H003D8BF7,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,7,28,28,{H_PAGE + 12},1
Style: Sub,Malgun Gothic,32,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,40,40,{H_PAGE + 48},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
    (TMP / "sub.ass").write_text(ass, encoding="utf-8")
    out = VID / "TCB_DigitalTwin_v3_시연.mp4"
    vf = (f"[0:v]fps=30,pad={W}:{H}:0:0:color=0x0f1b2d,drawbox=x=0:y={H_PAGE}:w={W}:h=3:color=0xf47230:t=fill,"
          f"ass=sub.ass,format=yuv420p[vout]")
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "frames.txt"] + inputs + [
        "-filter_complex", vf + ";" + ";".join(filt) + ";" + mix, "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-tune", "stillimage", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", "-t", f"{total:.2f}", str(out)]
    subprocess.run(cmd, cwd=TMP, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.rmtree(FR)
    print("saved", out, f"{total:.1f}s", round(out.stat().st_size / 1e6, 1), "MB", "starts", [round(x, 1) for x in starts])

if __name__ == "__main__":
    main()
