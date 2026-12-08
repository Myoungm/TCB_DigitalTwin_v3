"""제출용 ZIP 생성. 사용: python tools/make_zip.py [GitHub URL]
출력: ../제출_첨단패키징_기말_정명진.zip (저장소 바깥, 과제 폴더)"""
import os, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = sys.argv[1] if len(sys.argv) > 1 else (
    "저장소: https://github.com/Myoungm/TCB_DigitalTwin_v3\n"
    "웹 실행(설치 없이): https://myoungm.github.io/TCB_DigitalTwin_v3/")
OUT = ROOT.parent / "제출_첨단패키징_기말_정명진.zip"
TOP = "제출_첨단패키징_기말_정명진"
SKIP_DIRS = {".git", "_tmp", "_frames", "_scratch", "__pycache__"}

files = [
    (ROOT / "report" / "TCB_DigitalTwin_v3_기술보고서.pdf", "01_기술보고서.pdf"),
    (ROOT / "report" / "TCB_DigitalTwin_v3_기술보고서.docx", "01_기술보고서.docx"),
    (ROOT / "report" / "TCB_DigitalTwin_v3_발표.pptx", "02_발표자료.pptx"),
    (ROOT / "report" / "TCB_DigitalTwin_v3_발표.pdf", "02_발표자료.pdf"),
    (ROOT / "video" / "TCB_DigitalTwin_v3_시연.mp4", "03_시연영상_음성해설.mp4"),
    (ROOT / "video" / "narration.srt", "03_시연영상_자막.srt"),
] + [(f, "05_설계도면/" + f.name) for f in sorted((ROOT / "report" / "drawings").glob("*.pdf"))]
guide = f"""첨단패키징 기말고사 대체 보고서 — TCB Digital Twin v3 (단일 다이 TCB → HBM 적층 본더)
제출자: 정명진 (20251325)

[구성]
01_기술보고서.pdf / .docx   논문 형식 보고서: 시스템 모델 · 제어기 설계 · 검증 방법 · 결과(I-01~10, S-01~03) · 고찰(D-01~06) · 한계
02_발표자료.pptx / .pdf     발표 16장, 슬라이드 영어 · 발표 한국어 (슬라이드 노트에 한국어 원고)
03_시연영상_음성해설.mp4     약 3분 24초, Edge 신경망 TTS 음성 해설 + 한국어 자막
04_디지털트윈_소스/          웹 디지털 트윈 전체 소스 · 검증 스크립트 · 결과 데이터
05_설계도면/                v3 추가 센서 도면 3장 (I/O·안전 구성도, 높이 센서 브래킷, 진공 라인) — 보고서 부록 D

[실행]
04_디지털트윈_소스/app/index.html 을 Edge 또는 Chrome으로 더블클릭 (설치·서버·인터넷 불필요)
  예) index.html?preset=gang4&ver=v3&autostart=1&speed=20
검증 재현: node verify/issues.js  →  verify/results.json

[GitHub]
{URL}
커밋 이력과 docs/TROUBLESHOOTING.md 에 개발 과정이 실제 순서대로 남아 있습니다.

[수치 표기]
모든 결과는 디지털 트윈 모의 결과 [모의]이며 실측 장비 데이터가 아닙니다. [계산] 중간 해석값, [가정] 문헌 기반 파라미터, [목표] 설계 목표.
"""
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr(f"{TOP}/00_제출안내.txt", guide.encode("utf-8"))
    for src, name in files:
        z.write(src, f"{TOP}/{name}")
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            p = Path(dp) / fn
            if p.suffix == ".mp4" or fn.startswith("~$"): continue
            z.write(p, f"{TOP}/04_디지털트윈_소스/" + p.relative_to(ROOT).as_posix())
print("saved", OUT, round(OUT.stat().st_size / 1e6, 1), "MB")
