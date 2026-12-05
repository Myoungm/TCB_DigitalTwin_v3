/* TCB Digital Twin v3 — 화면 로직 */
(function () {
  'use strict';
  const T = window.TCB, P = T.P;
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];

  // ------------------------------------------------------------ 레시피 입력
  const FIELDS = [
    ['sep', '공통 (중간과 같은 항목)'],
    ['T', '히터 온도 [°C]', 150, 400, 5], ['F', '본딩 하중 [N]', 1, 50, 1], ['dwell', '유지 시간 [s]', 1, 30, 0.5],
    ['ramp', '승온 속도 [K/s]', 5, 60, 1], ['chuck_T', '기판 예열 [°C]', 25, 240, 5], ['F_melt', 'v2 용융 시 하중 [N]', 1, 50, 1],
    ['sep', 'v3 본드 높이 제어'],
    ['F_wet', '용융 중 하중 [N]', 1, 30, 0.5], ['collapse_target', '목표 붕괴율', 0.1, 0.8, 0.05],
    ['sep', 'HBM 적층'],
    ['layers', '적층 수 [단]', 1, 8, 1],
    ['stackMode', '공정 전략', null],
    ['T_tack', '가접 히터 [°C]', 150, 260, 5], ['F_tack', '가접 하중 [N]', 1, 30, 1], ['T_gang', '리플로우 피크 [°C]', 225, 300, 5], ['t_gang', '리플로우 액상 시간 [s]', 3, 60, 1],
  ];
  const PRESETS = {
    single: { layers: 1, stackMode: 'seq' },
    seq4: { layers: 4, stackMode: 'seq' },
    gang4: { layers: 4, stackMode: 'gang' },
  };
  let recipe = Object.assign({}, T.DEFAULT_RECIPE);
  function buildRecipe() {
    const el = $('#recipe'); el.innerHTML = '';
    for (const f of FIELDS) {
      if (f[0] === 'sep') { const s = document.createElement('div'); s.className = 'sep'; s.textContent = f[1]; el.appendChild(s); continue; }
      const [k, label, mn, mx, st] = f;
      const lab = document.createElement('label'); lab.textContent = label; el.appendChild(lab);
      let inp;
      if (k === 'stackMode') {
        inp = document.createElement('select'); inp.innerHTML = '<option value="seq">순차 TCB</option><option value="gang">가접+일괄 리플로우</option>';
        inp.value = recipe[k];
      } else { inp = document.createElement('input'); inp.type = 'number'; inp.min = mn; inp.max = mx; inp.step = st; inp.value = recipe[k]; }
      inp.id = 'r_' + k;
      inp.onchange = () => { recipe[k] = k === 'stackMode' ? inp.value : Math.min(mx, Math.max(mn, +inp.value)); inp.value = recipe[k]; };
      el.appendChild(inp);
    }
  }
  function applyPreset(name, extra) {
    recipe = Object.assign({}, T.DEFAULT_RECIPE, PRESETS[name] || {}, extra || {});
    buildRecipe();
  }

  // ------------------------------------------------------------ 제어기 버전
  let ver = 'v3', customCfg = Object.assign({}, T.CFG_V3);
  function cfgNow() { return ver === 'v2' ? Object.assign({}, T.CFG_V2) : ver === 'v3' ? Object.assign({}, T.CFG_V3) : Object.assign({}, customCfg); }
  function buildCfg() {
    const el = $('#cfgList'); el.innerHTML = '';
    const cur = cfgNow();
    for (const k in T.CFG_INFO) {
      const [t, d] = T.CFG_INFO[k];
      const lab = document.createElement('label');
      lab.innerHTML = `<input type="checkbox" ${cur[k] ? 'checked' : ''} ${ver === 'custom' ? '' : 'disabled'}><span>${t}<small>${d}</small></span>`;
      lab.querySelector('input').onchange = e => { customCfg[k] = e.target.checked; };
      el.appendChild(lab);
    }
    $$('#verSeg button').forEach(b => b.classList.toggle('on', b.dataset.v === ver));
  }
  $$('#verSeg button').forEach(b => b.onclick = () => { if (b.dataset.v === 'custom') customCfg = cfgNow(); ver = b.dataset.v; buildCfg(); });

  // ------------------------------------------------------------ 고장 주입
  const FAULTS = [['tc_detach', '열전대 이탈'], ['tc_open', '열전대 단선'], ['heater_open', '히터 단선'], ['lc_break', '로드셀 단선'], ['emi_high', '임펄스 잡음 증가']];
  const faultState = {};
  function buildFaults() {
    const el = $('#faults'); el.innerHTML = '';
    for (const [k, l] of FAULTS) {
      const b = document.createElement('button'); b.textContent = l; b.dataset.k = k;
      b.onclick = () => { faultState[k] = !faultState[k]; b.classList.toggle('on', faultState[k]); if (m) m.faults[k] = faultState[k]; };
      el.appendChild(b);
    }
  }

  // ------------------------------------------------------------ 장면 · 상태
  const scene = new window.TwinScene($('#viewer'));
  scene.onPick = p => {
    const box = $('#partinfo');
    if (!p) { box.style.display = 'none'; return; }
    const MOT = { fixed: '고정', z: 'Z축과 함께 이동', x: 'X 캐리지와 함께 이동', optics: '광학 이송축과 함께 이동' };
    const SRC = { vendor: '미스미 정품 STEP', design: '자체 설계', approx: '등급 근사 외형', catalog: '카탈로그 치수' };
    box.innerHTML = `<b>${p.n}</b><br>${p.pn || ''} · ${p.mat || ''}<br>형상: ${SRC[p.src] || p.src} · ${MOT[p.m]}<br>${p.note || ''}`;
    box.style.display = 'block';
  };
  $$('.hud.right button').forEach(b => b.onclick = () => scene.setCam(b.dataset.cam));
  $('#showCover').onchange = e => scene.showCover(e.target.checked);

  let m = null, running = false, speed = 15, lastFrame = performance.now(), lastChart = 0, lastLogN = -1;
  const FLOW = ['PICKUP', 'ALIGN', 'APPROACH', 'SEARCH', 'LOAD', 'HEAT', 'HOLD', 'COOL', 'RELEASE', 'GANG', 'DONE'];
  function newMachine() {
    m = new T.Machine(recipe, cfgNow(), +(new URLSearchParams(location.search).get('seed') || 7));
    m.io.door = $('#ioDoor').checked; m.io.coolant = $('#ioCool').checked; m.io.estop = $('#bEstop').classList.contains('on');
    Object.assign(m.faults, faultState);
    lastLogN = -1;
  }
  $('#bStart').onclick = () => { newMachine(); running = true; $('#resultBox').innerHTML = '진행 중…'; };
  $('#bPause').onclick = () => { running = !running; $('#bPause').textContent = running ? '⏸' : '▶'; };
  $('#bResume').onclick = () => m && m.command('resume');
  $('#bReset').onclick = () => { if (m) { m.command('reset'); running = true; } };
  $('#bEstop').onclick = () => { const on = $('#bEstop').classList.toggle('on'); if (m) m.io.estop = on; };
  $('#ioDoor').onchange = e => { if (m) m.io.door = e.target.checked; };
  $('#ioCool').onchange = e => { if (m) m.io.coolant = e.target.checked; };
  $('#speed').oninput = e => { speed = +e.target.value; $('#speedV').textContent = speed + '×'; };
  $$('.preset button').forEach(b => b.onclick = () => applyPreset(b.dataset.preset));
  $('#bCsv').onclick = () => {
    if (!m) return;
    const rows = [T.Machine.LOG_COLS.join(',')].concat(m.log.map(r => r.join(',')));
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['﻿' + rows.join('\n')], { type: 'text/csv' }));
    a.download = `tcb_v3_run_${Date.now()}.csv`; a.click();
  };

  // ------------------------------------------------------------ 표시
  const fmt = (x, d = 1) => (x == null || Number.isNaN(x)) ? '—' : x.toFixed(d);
  function updateReadout() {
    if (!m) return;
    $('#readout').innerHTML = `
      <span>시간</span><b>${fmt(m.t, 1)} s</b>
      <span>히터 측정 / 참값</span><b>${fmt(m.Th_meas)} / ${fmt(m.Th)} °C</b>
      <span>계면 참값 / 추정</span><b>${fmt(m.Ti)} / ${m.cfg.talHold || m.cfg.thermalFF ? fmt(m.Ti_est) : '—'} °C</b>
      <span>하중 측정 / 설정</span><b>${fmt(m.F_meas, 2)} / ${fmt(m.F_sp, 1)} N</b>
      <span>툴 높이</span><b>${fmt(m.zt, 3)} mm</b>
      <span>솔더 캡</span><b>${fmt(m.h_cap, 1)} μm (${fmt((1 - m.h_cap / P.CAP_H0_UM) * 100, 0)}%)</b>
      <span>히터 출력</span><b>${fmt(m.P_actual, 0)} W</b>`;
    const sc = $('#stateChip');
    sc.textContent = T.STATES_KR[m.state] || m.state;
    sc.className = 'chip' + (m.state === 'FAULT' ? ' fault' : m.state === 'DONE' ? ' done' : (m.state === 'PAUSE' || m.state === 'ABORT') ? ' pause' : '');
    $('#layerChip').textContent = m.N > 1 ? `${m.k + 1} / ${m.N}층 · ${m.r.stackMode === 'gang' ? '가접+리플로우' : '순차 TCB'}` : '단일 다이';
    const vc = $('#verChip'); vc.textContent = ver === 'custom' ? '개별 설정' : ver; vc.className = 'chip ver ' + ver;
    // 흐름
    const idx = FLOW.indexOf(m.state === 'PAUSE' ? m.pausedFrom : m.state);
    $('#flow').innerHTML = FLOW.filter(s => s !== 'GANG' || (m.N > 1 && m.r.stackMode === 'gang')).map(s => {
      const i = FLOW.indexOf(s);
      const cls = m.state === 'FAULT' && i === FLOW.indexOf(m.prevState) ? 'bad' : i === idx ? 'on' : (idx > i ? 'done' : '');
      return `<div class="${cls}">${T.STATES_KR[s]}</div>`;
    }).join('');
    // 알람
    const ab = $('#alarmBox'), a = m.activeAlarm || (m.state === 'PAUSE' ? m.alarms[m.alarms.length - 1] : null);
    if (a) {
      ab.className = 'alarmbox ' + (a.level === 'FAULT' ? 'fault' : 'warn');
      ab.innerHTML = `<span class="code">${a.code}</span><b>${a.title}</b>${a.extra ? ` <small>(${a.extra})</small>` : ''}<div style="margin-top:4px">${a.cause}</div><ol>${a.action.map(x => `<li>${x}</li>`).join('')}</ol>
        ${m.cfg.safety ? '' : '<div style="color:#9b1c10;margin-top:4px"><b>v2:</b> 복구 절차 없음 — 프로그램 재시작 필요</div>'}`;
    } else if (!m.io.door && !m.cfg.safety && !['DONE', 'FAULT', 'READY'].includes(m.state)) {
      ab.className = 'alarmbox warn'; ab.innerHTML = '<b>v2: 도어 열림을 알리지 않음</b><br>축 이네이블만 꺼져 조용히 멈춘 상태 — 공정 시간 초과(400 s)까지 대기';
    } else { ab.className = 'alarmbox ok'; ab.textContent = '이상 없음'; }
    // 로그
    if (m.events.length !== lastLogN) {
      lastLogN = m.events.length;
      $('#eventLog').innerHTML = m.events.slice(-200).map(e => `<div class="${/^\[/.test(e.msg) ? 'a' : ''}">${e.t.toFixed(2).padStart(7)}  ${e.msg}</div>`).join('');
      $('#eventLog').scrollTop = 1e9;
    }
  }

  function series(log, col, every) { const out = []; const s = every || 1; for (let i = 0; i < log.length; i += s) out.push([log[i][0], log[i][col]]); return out; }
  function drawCharts() {
    if (!m || !m.log.length) return;
    const L = m.log, t1 = Math.max(30, L[L.length - 1][0]);
    const melt = { y: P.T_MELT, color: '#c62828', dash: true, label: '융점 221' };
    Charts.draw($('#cT'), {
      x0: 0, x1: t1, y0: 0, y1: Math.max(320, m.peak.Th + 20), hlines: [melt], xunit: 's',
      series: [{ data: series(L, 3), color: '#e4572e' }, { data: series(L, 2), color: '#f2a541', width: 1 }, { data: series(L, 4), color: '#1f6feb' },
        { data: m.cfg.talHold || m.cfg.thermalFF ? series(L, 5) : [], color: '#7aa6ff', dash: true }, { data: series(L, 18), color: '#8e44ad' }],
    });
    Charts.draw($('#cF'), {
      x0: 0, x1: t1, y0: -1, y1: Math.max(25, m.peak.F + 3), xunit: 's', hlines: [{ y: P.F_LIMIT, color: '#c62828', dash: true, label: '과하중 55 N' }],
      series: [{ data: series(L, 9), color: '#9ccc65', width: 1 }, { data: series(L, 8), color: '#2e7d32' }, { data: series(L, 10), color: '#555', dash: true }],
    });
    Charts.draw($('#cH'), {
      x0: 0, x1: t1, y0: 0, y1: 16, xunit: 's', hlines: [{ y: P.CAP_H0_UM * 0.15, color: '#c62828', dash: true, label: '브리지 경계' }],
      series: [{ data: series(L, 13), color: '#00897b' }],
    });
  }

  function drawStack() {
    const cv = $('#stackCv'), c = cv.getContext('2d'), W = cv.width, H = cv.height;
    c.clearRect(0, 0, W, H);
    $('#stackMode').textContent = m ? (m.N > 1 ? `${m.N}단 · ${m.r.stackMode === 'gang' ? '가접+리플로우' : '순차 TCB'}` : '단일 다이') : '';
    if (!m) return;
    const nSlots = m.N, base = H - 26, slot = Math.min(36, (base - 30) / nSlots), dieH = slot * 0.55, capMax = slot * 0.45, x0 = 30, w = 96;
    c.fillStyle = '#5a7d4a'; c.fillRect(20, base, W - 40, 14); c.fillStyle = '#fff'; c.font = '10px Malgun Gothic'; c.fillText(`기판 (척 ${m.chuckT.toFixed(0)} °C)`, 26, base + 11);
    const col = T => { const a = Math.max(0, Math.min(1, (T - 25) / 260)); return `hsl(${(0.62 - 0.62 * a) * 360},85%,${45 + 8 * a}%)`; };
    const rows = m.joints.map(j => ({ T: j.T, h: j.h, rem: j.remelt, imc: j.imc, layer: j.layer, molten: j.T >= P.T_MELT }));
    if ((m.dieOnTool || m.dieBonded) && m.joints.length === m.k) rows.push({ T: m.Ti, h: m.h_cap, rem: m.remelt, imc: m.imc, layer: m.k + 1, cur: true, molten: m.molten, lift: m.contact ? 0 : 1 });
    let y = base;
    rows.forEach(rw => {
      const ch = capMax * rw.h / P.CAP_H0_UM, lift = rw.lift ? 14 : 0;
      y -= ch;
      c.fillStyle = col(rw.T);
      const nb = 6, pw = w / nb;
      for (let i = 0; i < nb; i++) c.fillRect(x0 + i * pw + pw * 0.2, y - lift, pw * 0.6, Math.max(1, ch));
      y -= dieH;
      c.fillStyle = rw.cur ? '#22344f' : '#3a4a63'; c.fillRect(x0 - 6, y - lift, w + 12, dieH);
      c.fillStyle = '#fff'; c.font = '10px Malgun Gothic'; c.fillText(`L${rw.layer}`, x0 - 2, y - lift + dieH - 2);
      c.fillStyle = '#1b2333'; c.font = '10.5px Malgun Gothic';
      c.fillText(`${rw.T.toFixed(0)}°C · 용융 ${rw.rem}회 · 붕괴 ${((1 - rw.h / P.CAP_H0_UM) * 100).toFixed(0)}%`, x0 + w + 12, y - lift + dieH);
      if (rw.molten) { c.strokeStyle = '#e4572e'; c.lineWidth = 2; c.strokeRect(x0 - 8, y - lift - 1, w + 16, dieH + ch + 2); }
    });
    for (let i = rows.length; i < nSlots; i++) { y -= slot; c.strokeStyle = '#c9d1dd'; c.setLineDash([3, 3]); c.strokeRect(x0 - 6, y, w + 12, dieH); c.setLineDash([]); }
  }

  function showResult() {
    const r = m && m.result; if (!r) return;
    const cls = r.verdict.startsWith('양호') ? 'ok' : r.verdict === '중단' ? 'stop' : 'bad';
    let html = `<div class="verdict ${cls}">${r.verdict}</div>`;
    if (r.defects.length) html += `<ul>${r.defects.map(d => `<li>${d[1]}</li>`).join('')}</ul>`;
    if (r.stack) {
      html += `<table><tr><th>층</th><th>붕괴</th><th>재용융</th><th>TAL s</th><th>IMC μm</th><th>정렬 μm</th><th></th></tr>` +
        r.stack.map(s => `<tr><td>L${s.layer}</td><td>${(s.collapse * 100).toFixed(0)}%</td><td>${s.remelt}</td><td>${s.tal.toFixed(1)}</td><td>${s.imc_um.toFixed(2)}</td><td>${s.abs_um.toFixed(2)}</td><td class="d">${s.defects.join(' ')}</td></tr>`).join('') + '</table>';
    } else {
      html += `<div>계면 최고 ${r.T_iface_max.toFixed(0)} °C · TAL ${r.TAL_s.toFixed(1)} s · 붕괴 ${(r.collapse * 100).toFixed(0)}% · 정렬 ${fmt(r.align_um, 2)} μm · CTE 어긋남 ${r.edge_um.toFixed(1)} μm</div>`;
    }
    $('#resultBox').innerHTML = html;
  }

  // ------------------------------------------------------------ 루프
  function frame(now) {
    const dt = Math.min(0.1, (now - lastFrame) / 1000); lastFrame = now;
    if (m && running) {
      const steps = Math.min(30000, Math.round(speed * dt / T.DT));
      for (let i = 0; i < steps; i++) { m.step(); if (m.result && !m.resultShown) break; }
      if (m.result && !m.resultShown) { m.resultShown = true; showResult(); }
      if (m.state === 'READY' && m.idle) running = false;
    }
    if (m) { scene.update(m); updateReadout(); }
    if (now - lastChart > 200) { lastChart = now; drawCharts(); drawStack(); }
    scene.render();
    requestAnimationFrame(frame);
  }

  // ------------------------------------------------------------ ② 비교
  const SCEN = {
    single: { recipe: {}, hook: null },
    seq4: { recipe: { layers: 4, stackMode: 'seq' } },
    gang4: { recipe: { layers: 4, stackMode: 'gang' }, v2recipe: { layers: 4, stackMode: 'seq' }, note: 'v2에는 가접 전략이 없으므로 v2는 순차 TCB로 실행' },
    fault_door: { recipe: {}, hook: (mm) => { if (mm.state === 'HEAT' && mm.elapsed > 3 && !mm._d) { mm._d = 1; mm.io.door = false; mm._dt = mm.t; } if (mm._d === 1 && mm.t > mm._dt + 3) { mm.io.door = true; mm._d = 2; } } },
    fault_tc: { recipe: {}, hook: (mm) => { if (mm.state === 'HOLD' && !mm._f) { mm._f = 1; mm.faults.tc_detach = true; } } },
    fault_emi: { recipe: {}, hook: (mm) => { mm.faults.emi_high = true; } },
  };
  function summary(mm, label) {
    const r = mm.result;
    const cls = r.verdict.startsWith('양호') ? 'ok' : r.verdict === '중단' ? 'stop' : 'bad';
    let h = `<div class="result"><div class="verdict ${cls}">${r.verdict}</div>`;
    h += `<div>최종 상태 <b>${T.STATES_KR[r.state]}</b> · 시뮬레이션 ${r.time_s.toFixed(0)} s · 알람 ${r.alarms.length ? r.alarms.join(', ') : '없음'}</div>`;
    h += `<div>히터 참값 최고 ${r.T_heater_max.toFixed(0)} °C · 계면 최고 ${r.T_iface_max.toFixed(0)} °C</div>`;
    if (r.defects.length) h += `<ul>${r.defects.map(d => `<li>${d[1]}</li>`).join('')}</ul>`;
    if (r.stack) h += `<table><tr><th>층</th><th>붕괴</th><th>재용융</th><th>IMC μm</th><th>정렬 μm</th><th></th></tr>` + r.stack.map(s => `<tr><td>L${s.layer}</td><td>${(s.collapse * 100).toFixed(0)}%</td><td>${s.remelt}</td><td>${s.imc_um.toFixed(2)}</td><td>${s.abs_um.toFixed(2)}</td><td class="d">${s.defects.join(' ')}</td></tr>`).join('') + '</table>';
    else h += `<div>붕괴 ${(r.collapse * 100).toFixed(0)}% · TAL ${r.TAL_s.toFixed(1)} s</div>`;
    h += `<details style="margin-top:6px"><summary>이벤트 ${mm.events.length}건</summary><div class="log" style="height:160px">${mm.events.map(e => `<div class="${/^\[/.test(e.msg) ? 'a' : ''}">${e.t.toFixed(2)}  ${e.msg}</div>`).join('')}</div></details></div>`;
    return h;
  }
  function runCompare() {
    const key = $('#cmpPreset').value, sc = SCEN[key], seed = +$('#cmpSeed').value || 7;
    const opts = { maxT: 3000, hook: sc.hook };
    const a = T.run(Object.assign({}, sc.v2recipe || sc.recipe), T.CFG_V2, seed, opts);
    const b = T.run(Object.assign({}, sc.recipe), T.CFG_V3, seed, opts);
    $('#cmpA').innerHTML = (sc.note ? `<p class="hint">${sc.note}</p>` : '') + summary(a);
    $('#cmpB').innerHTML = summary(b);
    const t1 = Math.max(a.log[a.log.length - 1][0], b.log[b.log.length - 1][0]);
    Charts.draw($('#cmpT'), {
      x0: 0, x1: t1, y0: 20, y1: Math.max(300, a.peak.Th, b.peak.Th) + 10, xunit: 's', hlines: [{ y: P.T_MELT, color: '#c62828', dash: true, label: '융점' }],
      series: [{ data: series(a.log, 4, 2), color: '#b23b3b' }, { data: series(a.log, 18, 2), color: '#b23b3b', dash: true, width: 1 }, { data: series(a.log, 2, 2), color: '#e9a3a3', width: 1 },
        { data: series(b.log, 4, 2), color: '#1f5fbf' }, { data: series(b.log, 18, 2), color: '#1f5fbf', dash: true, width: 1 }, { data: series(b.log, 2, 2), color: '#a9c4ee', width: 1 }],
    });
    Charts.draw($('#cmpH'), {
      x0: 0, x1: t1, y0: 0, y1: 16, xunit: 's', hlines: [{ y: P.CAP_H0_UM * 0.15, color: '#c62828', dash: true, label: '브리지 경계' }],
      series: [{ data: series(a.log, 13, 2), color: '#b23b3b' }, { data: series(b.log, 13, 2), color: '#1f5fbf' }],
    });
    window.__cmp = { a: a.result, b: b.result };
  }
  $('#bCmp').onclick = () => { $('#bCmp').disabled = true; $('#bCmp').textContent = '계산 중…'; setTimeout(() => { runCompare(); $('#bCmp').disabled = false; $('#bCmp').textContent = '비교 실행'; }, 30); };

  // ------------------------------------------------------------ ③ 공정 윈도우
  const WCOL = { OK: '#43a047', NON_WET: '#5c8ee6', BRIDGE: '#d84343', OVERHEAT: '#f39c12', MISALIGN: '#8e44ad', IMC: '#a0522d', CTE_SHIFT: '#e91e63', CRACK: '#333', NO_DIE: '#777', FAULT: '#9e9e9e', OPEN: '#26c6da', INCOMPLETE: '#bbb' };
  const WKR = { OK: '양호', NON_WET: '미접합', BRIDGE: '브리지(과붕괴)', OVERHEAT: '과열', MISALIGN: '정렬 초과', IMC: 'IMC 과성장', CTE_SHIFT: 'CTE 어긋남', FAULT: '장비 정지(인터록)', OPEN: '오픈', CRACK: '크랙', NO_DIE: '다이 없음', INCOMPLETE: '미완료' };
  const PRIO = ['FAULT', 'NO_DIE', 'CRACK', 'NON_WET', 'BRIDGE', 'OVERHEAT', 'IMC', 'MISALIGN', 'CTE_SHIFT', 'OPEN', 'INCOMPLETE'];
  let winBusy = false;
  function runWindow() {
    if (winBusy) return; winBusy = true;
    const mode = $('#winMode').value, cfg = $('#winVer').value === 'v2' ? T.CFG_V2 : T.CFG_V3;
    const stack = mode !== 'single';
    const Ts = stack ? [240, 260, 280, 300, 320, 340, 360] : [230, 240, 250, 260, 270, 280, 300, 320, 340, 360, 380, 400];
    const Fs = stack ? [5, 10, 20, 30, 40] : [2, 5, 10, 15, 20, 25, 30, 40, 50];
    const base = Object.assign({}, PRESETS[mode]);
    const cells = []; for (const F of Fs) for (const Tt of Ts) cells.push({ T: Tt, F });
    let i = 0;
    const cv = $('#winCv'), c = cv.getContext('2d'), W = cv.width, H = cv.height, L = 80, B = 50, pw = W - L - 20, ph = H - B - 20;
    const cw = pw / Ts.length, chh = ph / Fs.length;
    c.clearRect(0, 0, W, H); c.font = '13px Malgun Gothic'; c.fillStyle = '#1b2333';
    Ts.forEach((t, k) => { c.textAlign = 'center'; c.fillText(t, L + cw * (k + 0.5), H - B + 20); });
    Fs.forEach((f, k) => { c.textAlign = 'right'; c.fillText(f + ' N', L - 8, 20 + ph - chh * (k + 0.5) + 4); });
    c.textAlign = 'center'; c.fillText(stack && mode === 'gang4' ? '가접·본딩 히터 온도 [°C] (가접 전략은 리플로우가 접합을 담당)' : '히터 온도 [°C]', L + pw / 2, H - 10);
    c.save(); c.translate(18, 20 + ph / 2); c.rotate(-Math.PI / 2); c.fillText('본딩 하중 [N]', 0, 0); c.restore();
    const seen = new Set();
    function next() {
      const t0 = performance.now();
      while (i < cells.length && performance.now() - t0 < 30) {      // 30 ms씩 계산 후 양보 → 지도 계산 중에도 화면·조작이 멈추지 않음
        const cell = cells[i];
        const rec = Object.assign({}, base, { T: cell.T, F: cell.F, F_melt: cell.F });
        if (mode === 'gang4') Object.assign(rec, { T_tack: Math.min(cell.T, 215), F_tack: cell.F });
        const r = T.run(rec, cfg, 7, { maxT: 3000 }).result;
        let key = r.state === 'FAULT' ? 'FAULT' : 'OK';
        if (key === 'OK') for (const p of PRIO) if (r.defects.some(d => d[0] === p)) { key = p; break; }
        seen.add(key);
        const k = i % Ts.length, f = Math.floor(i / Ts.length);
        c.fillStyle = WCOL[key] || '#999'; c.fillRect(L + cw * k + 1, 20 + ph - chh * (f + 1) + 1, cw - 2, chh - 2);
        c.fillStyle = '#fff'; c.font = '11px Malgun Gothic'; c.textAlign = 'center';
        const lab = r.stack ? `${Math.max(...r.stack.map(s => s.collapse * 100)).toFixed(0)}%` : `${r.T_iface_max.toFixed(0)}°`;
        c.fillText(lab, L + cw * (k + 0.5), 20 + ph - chh * (f + 0.5) + 4);
        i++;
      }
      $('#winProg').textContent = `${i} / ${cells.length}`;
      $('#winLegend').innerHTML = '<b>판정</b>' + [...seen].map(k => `<div><i style="background:${WCOL[k]}"></i>${WKR[k] || k}</div>`).join('') +
        `<p class="hint">칸 숫자: ${stack ? '가장 많이 붕괴한 층의 붕괴율' : '계면 최고 온도'}</p>`;
      if (i < cells.length) setTimeout(next, 12); else winBusy = false;
    }
    next();
  }
  $('#bWin').onclick = runWindow;

  // ------------------------------------------------------------ 탭 · 아틀라스
  function showTab(t) { $$('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === t)); $$('.tab').forEach(s => s.classList.toggle('on', s.id === 'tab-' + t)); if (t === 'run') scene.resize(); if (t === 'atlas') requestAnimationFrame(() => window.redrawAtlas($('#atlas'))); }
  $$('#tabs button').forEach(b => b.onclick = () => showTab(b.dataset.tab));
  window.renderAtlas($('#atlas'), rp => {
    applyPreset(rp.preset, rp.recipe);
    ver = rp.ver || 'v3';
    if (rp.cfgOff) { customCfg = Object.assign({}, T.CFG_V3); rp.cfgOff.forEach(k => customCfg[k] = false); ver = 'custom'; }
    buildCfg();
    for (const k in faultState) faultState[k] = false;
    if (rp.fault) faultState[rp.fault] = true;
    $$('#faults button').forEach(b => b.classList.toggle('on', !!faultState[b.dataset.k]));
    showTab('run'); newMachine(); running = true; $('#resultBox').innerHTML = '진행 중…';
    if (recipe.layers > 1) scene.setCam('head');
  });

  // ------------------------------------------------------------ 시작
  buildRecipe(); buildCfg(); buildFaults();
  const q = new URLSearchParams(location.search);
  if (q.get('preset')) applyPreset(q.get('preset'));
  if (q.get('ver')) { ver = q.get('ver'); buildCfg(); }
  if (q.get('speed')) { speed = +q.get('speed'); $('#speed').value = speed; $('#speedV').textContent = speed + '×'; }
  if (q.get('tab')) showTab(q.get('tab'));
  if (q.get('autostart')) { newMachine(); running = true; }
  requestAnimationFrame(frame);

  // 자동 녹화·검증용 핸들
  window.APP = {
    get m() { return m; }, scene, start: () => { newMachine(); running = true; $('#resultBox').innerHTML = '진행 중…'; }, setSpeed: s => { speed = s; },
    preset: (p, extra) => applyPreset(p, extra), setVer: v => { ver = v; buildCfg(); }, showTab, runCompare, runWindow,
    setCam: c => scene.setCam(c), setDoor: on => { $('#ioDoor').checked = on; if (m) m.io.door = on; },
    fault: (k, on) => { faultState[k] = on; $$('#faults button').forEach(b => b.classList.toggle('on', !!faultState[b.dataset.k])); if (m) m.faults[k] = on; },
    get running() { return running; }, set running(v) { running = v; },
  };
})();
