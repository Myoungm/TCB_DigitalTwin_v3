/* 불량 아틀라스: 강의 불량 유형 ↔ 장비 변수 ↔ 트윈 재현 레시피 */
(function (root) {
  'use strict';
  const L = '칩렛 기술 강의(12/03)';
  root.ATLAS = [
    {
      code: 'NON_WET', name: '미접합 · 콜드 조인트', lec: `${L} p62 오픈/비접합(Non-wetting)`,
      mech: '계면이 융점(221 °C)보다 충분히 높게, 충분히 오래 올라가지 못하면 솔더가 패드를 적시지 못한다. 히터 설정 온도와 실제 계면 온도의 차이(약 30~50 °C)를 모르면 생긴다.',
      knob: '히터 온도, 유지 시간, 기판 예열(척) 온도',
      v3: '계면온도 관측기로 TAL(액상 유지 시간)을 직접 계측하고, 융점 미도달 시 경고',
      repro: { label: '히터 250 °C로 낮추기', preset: 'single', recipe: { T: 250 } }, draw: 'nonwet',
    },
    {
      code: 'BRIDGE', name: '과붕괴 → 솔더 브리지(단락)', lec: `${L} p62 브리지·단락`,
      mech: '솔더가 녹은 뒤에도 본딩 하중을 계속 걸면 캡이 끝까지 눌려 옆 범프와 이어진다. 적층에서는 위층을 본딩할 때마다 아래층이 다시 녹아 같은 하중을 받는다.',
      knob: '용융 중 하중, 유지 시간, 적층 시 재용융 횟수',
      v3: '용융 감지 → 하중 감소 → 목표 붕괴 도달 시 갭 유지(툴측 높이 센서). 적층은 가접 + 일괄 리플로우 전략',
      repro: { label: 'v2 제어기로 단일 다이', preset: 'single', ver: 'v2' }, draw: 'bridge',
    },
    {
      code: 'OPEN', name: '붕괴 부족 · 오픈', lec: `${L} p62 오픈 / p61 워피지`,
      mech: '캡이 충분히 내려앉지 않으면 일부 범프가 패드에 닿지 않는다. 실제로는 다이·기판 휨(워피지)과 평탄도 불량이 함께 원인이 된다.',
      knob: '목표 붕괴율, 용융 중 하중, 워피지',
      v3: '목표 붕괴율을 레시피로 관리. (현재 모델은 표면장력 젖음으로 최소 붕괴가 생겨 재현이 어렵다 — 워피지 모델은 다음 과제)',
      repro: null, draw: 'open',
    },
    {
      code: 'OVERHEAT', name: '과열 · IMC 과성장 · 기판 손상', lec: `${L} p62 보이드·IMC 과성장`,
      mech: '계면이 너무 뜨거우면 금속간화합물(Cu6Sn5)이 빠르게 두꺼워져 취성 파괴가 쉬워지고, 유기 기판은 열 손상을 입는다.',
      knob: '히터 온도, 유지 시간',
      v3: '계면 추정 온도 표시, 판정 기준 320 °C',
      repro: { label: '히터 400 °C', preset: 'single', recipe: { T: 400 } }, draw: 'overheat',
    },
    {
      code: 'IMC', name: '적층 재용융에 의한 IMC 누적', lec: `${L} p62 IMC 과성장, p23 3D 적층`,
      mech: '순차 TCB로 N단을 쌓으면 1층 접합부는 N번 녹는다. 액상에 머무는 시간이 쌓일수록 IMC가 두꺼워진다.',
      knob: '적층 수, 층별 유지 시간, 공정 전략',
      v3: '접합부별 재용융 횟수·누적 TAL·IMC 두께 추적, 가접 + 일괄 리플로우로 열이력을 1회로',
      repro: { label: '8단 순차 · 유지 20 s', preset: 'seq4', recipe: { layers: 8, dwell: 20 } }, draw: 'imc',
    },
    {
      code: 'MISALIGN', name: '정렬 오차 누적 (적층)', lec: `${L} p61 얼라인먼트 어긋남`,
      mech: '바로 아래 다이를 기준으로 정렬하면 층마다 생기는 본딩 시프트(가압 중 헤드 횡변위)가 계속 더해진다. 중간 rev B 계산값 1.36 μm @ 50 N을 사용.',
      knob: '정렬 기준(상대/글로벌), 본딩 하중',
      v3: '기판 글로벌 피듀셜 기준 정렬 + 레시피 하중으로 시프트 사전 보정',
      repro: { label: 'v2로 4단 순차', preset: 'seq4', ver: 'v2' }, draw: 'misalign',
    },
    {
      code: 'CTE_SHIFT', name: 'CTE 불일치 가장자리 어긋남', lec: `${L} p41 CTE 정합, p61 CTE 불일치`,
      mech: '유기 기판(16 ppm/K)은 실리콘 다이(2.6 ppm/K)보다 훨씬 많이 늘어난다. 가열 상태에서 다이 가장자리 범프와 패드가 어긋난다.',
      knob: '기판 예열 온도, 피치 보정',
      v3: '기준 조건에서의 열팽창 차이만큼 기판 피치를 미리 보정',
      repro: { label: '척 230 °C · 피치 보정 OFF', preset: 'single', recipe: { chuck_T: 230 }, cfgOff: ['pitchComp'] }, draw: 'cte',
    },
    {
      code: 'CRACK', name: '다이·패드 크랙', lec: `${L} p61 다이 크랙`,
      mech: '용융 전 범프에 큰 압력이 걸리면 다이나 패드 하부 저유전층이 깨진다. 플렉셔 없이 위치 제어로 가열하면 헤드 열팽창으로 하중이 치솟는다(중간 S6).',
      knob: '플렉셔 유무, 하중 제어, 과하중 인터록',
      v3: '55 N 과하중 인터록이 크랙 기준(150 MPa ≈ 118 N) 전에 정지',
      repro: { label: '플렉셔 제거', preset: 'single', recipe: { flexure: false } }, draw: 'crack',
    },
    {
      code: 'NO_DIE', name: '흡착 실패 미감지 (장비 결함)', lec: '장비 에러 핸들링 — 과제 안내 p9 "에러 핸들링"',
      mech: '로드셀 임펄스 잡음 한 번으로 접촉을 잘못 판정하면 다이에 닿기 전에 진공을 켠다. v2는 진공 압력을 확인하지 않아 빈 툴로 본딩을 진행한다.',
      knob: '접촉 판정 필터, 진공 압력 확인',
      v3: '5샘플 평균 + 연속 3회 판정, 진공 압력 확인 후 최대 2회 재시도',
      repro: { label: 'v2 + 임펄스 잡음 증가', preset: 'single', ver: 'v2', fault: 'emi_high' }, draw: 'nodie',
    },
  ];

  function drawSection(cv, kind) {
    const d = window.devicePixelRatio || 1, r = cv.getBoundingClientRect();
    if (r.width < 50) { cv.dataset.pending = kind; return; }       // 숨겨진 탭: 보일 때 다시 그림
    cv.width = r.width * d; cv.height = r.height * d;
    const c = cv.getContext('2d'), W = cv.width, H = cv.height;
    c.scale(d, d); const w = W / d, h = H / d;
    c.clearRect(0, 0, w, h);
    const sub = h - 28, n = 6, pitch = (w - 60) / n;
    c.fillStyle = '#5a7d4a'; c.fillRect(20, sub, w - 40, 14);                       // 기판
    c.fillStyle = '#c9893b'; for (let i = 0; i < n; i++) c.fillRect(30 + i * pitch + (kind === 'cte' ? i * 2.2 : 0), sub - 3, pitch * 0.45, 3);   // 패드
    let capH = 12, dieY = 0, shift = 0, tilt = 0;
    if (kind === 'bridge') capH = 2; if (kind === 'open') { capH = 12; tilt = 7; } if (kind === 'nonwet') capH = 12;
    if (kind === 'misalign') shift = 8;
    const pill = 10;
    dieY = sub - 3 - capH - pill - 16;
    c.save();
    c.translate(w / 2, dieY + 8); c.rotate(tilt * Math.PI / 180 / 6); c.translate(-w / 2, -(dieY + 8));
    c.fillStyle = '#3a4a63'; c.fillRect(24 + shift, dieY, w - 48, 16);                // 다이
    if (kind === 'crack') { c.strokeStyle = '#fff'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(w * 0.45, dieY); c.lineTo(w * 0.5, dieY + 8); c.lineTo(w * 0.47, dieY + 16); c.stroke(); }
    for (let i = 0; i < n; i++) {
      const x = 30 + i * pitch + shift + (kind === 'cte' ? 0 : 0);
      c.fillStyle = '#b87333'; c.fillRect(x + pitch * 0.08, dieY + 16, pitch * 0.3, pill);        // Cu 필러
      const ch = capH + (kind === 'open' ? (i - n / 2) * 1.6 : 0);
      c.fillStyle = kind === 'nonwet' ? '#9aa3ad' : '#b9c3cc';
      if (kind === 'bridge') { c.beginPath(); c.ellipse(x + pitch * 0.23, dieY + 16 + pill + 2, pitch * 0.45, 4, 0, 0, 7); c.fill(); }
      else c.fillRect(x + pitch * 0.02, dieY + 16 + pill, pitch * 0.42, Math.max(1, ch));
      if (kind === 'overheat' || kind === 'imc') { c.fillStyle = '#7b5ea7'; c.fillRect(x + pitch * 0.02, sub - 3 - (kind === 'imc' ? 5 : 3.5), pitch * 0.42, kind === 'imc' ? 5 : 3.5); }
    }
    c.restore();
    if (kind === 'nonwet') { c.fillStyle = '#c0392b'; c.font = '11px sans-serif'; c.fillText('패드를 적시지 못함', 26, sub + 26 - 12); }
    if (kind === 'nodie') { c.clearRect(0, 0, w, sub - 4); c.fillStyle = '#888'; c.fillRect(w / 2 - 20, 8, 40, 20); c.fillStyle = '#c0392b'; c.font = '12px sans-serif'; c.fillText('빈 툴로 본딩 진행', w / 2 - 48, 48); }
  }

  root.redrawAtlas = function (el) { el.querySelectorAll('canvas[data-pending]').forEach(cv => { const k = cv.dataset.pending; delete cv.dataset.pending; drawSection(cv, k); }); };
  root.renderAtlas = function (el, onRepro) {
    el.innerHTML = '';
    for (const a of root.ATLAS) {
      const card = document.createElement('div'); card.className = 'card';
      card.innerHTML = `<h3>${a.name} <span class="tag">${a.code}</span></h3><canvas></canvas>
        <dl><dt>메커니즘</dt><dd>${a.mech}</dd><dt>장비 변수</dt><dd>${a.knob}</dd><dt>v3 장비의 대응</dt><dd>${a.v3}</dd><dt>강의 근거</dt><dd>${a.lec}</dd></dl>`;
      if (a.repro) {
        const b = document.createElement('button'); b.className = 'primary'; b.style.marginTop = '8px';
        b.textContent = '▶ 트윈에서 재현: ' + a.repro.label; b.onclick = () => onRepro(a.repro);
        card.appendChild(b);
      }
      el.appendChild(card);
      requestAnimationFrame(() => drawSection(card.querySelector('canvas'), a.draw));
    }
  };
})(window);
