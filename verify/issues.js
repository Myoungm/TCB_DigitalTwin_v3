// 트러블슈팅 정량 검증: Issue별로 같은 플랜트·같은 시드에서 v2와 v3(또는 해당 수정 1개만 ON)를 비교한다.
// 출력: verify/results.json, verify/logs/*.csv  — 보고서 그림은 tools/make_figures.py가 이 파일만 읽어 만든다.
const fs = require('fs'), path = require('path');
const T = require('../app/js/engine.js');
const OUT = __dirname, LOGS = path.join(OUT, 'logs');
fs.mkdirSync(LOGS, { recursive: true });
const V2 = T.CFG_V2, V3 = T.CFG_V3;
const only = (k, on = true) => Object.assign({}, V2, { [k]: on });   // v2에 수정 하나만 적용
const res = {};
const saveLog = (m, name) => fs.writeFileSync(path.join(LOGS, name + '.csv'), [T.Machine.LOG_COLS.join(',')].concat(m.log.map(r => r.join(','))).join('\n'));
const run = (rec, cfg, seed, hook, maxT) => T.run(rec, cfg, seed, { hook, maxT: maxT || 3000 });
const mean = a => a.reduce((s, x) => s + x, 0) / a.length;
const sd = a => { const mu = mean(a); return Math.sqrt(mean(a.map(x => (x - mu) ** 2))); };

// ---------------------------------------------------------------- I-01 도어 열림
{
  const hookHeat = m => { if (m.state === 'HEAT' && m.elapsed > 3 && !m._d) { m._d = 1; m.io.door = false; m._t = m.t; } if (m._d === 1 && m.t > m._t + 3) { m.io.door = true; m._d = 2; } if (m._d === 1 && m.P_actual > 0) m._heatOpen = (m._heatOpen || 0) + T.DT; };
  const hookApp = m => { if (m.state === 'APPROACH' && m.elapsed > 0.3 && !m._d) { m._d = 1; m.io.door = false; m._t = m.t; } if (m._d === 1 && m.t > m._t + 2) { m.io.door = true; m._d = 2; m._zClose = m.zt; } if (m._d === 2 && m.t > m._t + 4 && !m._r) { m._r = 1; m.command('resume'); } if (m._d === 2 && m._zClose !== undefined && m._moved === undefined && Math.abs(m.zt - m._zClose) > 1e-6) m._moved = m.t - m._t - 2; };
  const out = {};
  for (const [n, cfg] of [['v2', V2], ['v3', V3]]) {
    const a = run({}, cfg, 7, hookHeat); const b = run({}, cfg, 7, hookApp);
    out[n] = { heat: { heater_on_with_door_open_s: +(a._heatOpen || 0).toFixed(2), final: a.result.state, verdict: a.result.verdict, alarms: a.result.alarms },
      approach: { auto_restart_after_close_s: b._moved === undefined ? null : +b._moved.toFixed(3), final: b.result.state, alarms: b.result.alarms, paused: b.events.some(e => /피드홀드/.test(e.msg)) } };
    if (n === 'v2') saveLog(a, 'I01_door_v2'); else saveLog(a, 'I01_door_v3');
  }
  res.I01_door = out;
}

// ---------------------------------------------------------------- I-02 접촉 오판정 (몬테카를로)
{
  const N = 200, out = {};
  for (const emi of [false, true]) {
    for (const [n, cfg] of [['v2', V2], ['v2+filter', only('contactFilt')], ['v3', V3]]) {
      let fc = 0, nodie = 0, fault = 0, okc = 0, peakContact = [];
      for (let s = 1; s <= N; s++) {
        const m = run({}, cfg, s, emi ? (mm => { mm.faults.emi_high = true; }) : null);
        if (m.falseContact > 0) fc++;
        if (m.result.defects.some(d => d[0] === 'NO_DIE')) nodie++;
        if (m.result.state === 'FAULT') fault++;
        if (m.result.verdict.startsWith('양호')) okc++;
      }
      out[(emi ? 'emi_high/' : 'emi_normal/') + n] = { runs: N, false_contact_runs: fc, no_die_bond: nodie, fault, ok: okc };
    }
  }
  res.I02_contact = out;
}

// ---------------------------------------------------------------- I-03 계면 TAL 관리 (히터 온도 스윕)
{
  const Ts = [260, 280, 300, 320, 340, 360], out = { T: Ts };
  for (const [n, cfg] of [['v2', V2], ['v2+talHold', only('talHold')], ['v3', V3]]) {
    const tal = [], tim = [], tif = [];
    for (const t of Ts) { const r = run({ T: t }, cfg, 7).result; tal.push(+r.TAL_s.toFixed(2)); tif.push(+r.T_iface_max.toFixed(1)); tim.push(+r.time_s.toFixed(1)); }
    out[n] = { TAL_s: tal, T_iface_max: tif, cycle_s: tim, TAL_spread_s: +(Math.max(...tal) - Math.min(...tal)).toFixed(2) };
  }
  res.I03_tal = out;
}

// ---------------------------------------------------------------- I-04 용융 중 과붕괴
{
  const recs = [{ T: 300, F: 20 }, { T: 330, F: 50, F_melt: 10 }, { T: 280, F: 10 }, { T: 360, F: 30 }];
  const out = { recipes: recs };
  for (const [n, cfg] of [['v2', V2], ['v2+bondHeight', only('bondHeight')], ['v3', V3]]) {
    out[n] = recs.map(r => { const m = run(r, cfg, 7); return +(m.result.collapse * 100).toFixed(1); });
  }
  const a = run({}, V2, 7), b = run({}, V3, 7); saveLog(a, 'I04_collapse_v2'); saveLog(b, 'I04_collapse_v3');
  res.I04_collapse = out;
}

// ---------------------------------------------------------------- I-05 열전대 이탈
{
  const out = {};
  const hook = m => { if (m.state === 'HOLD' && !m._f) { m._f = 1; m.faults.tc_detach = true; m._ft = m.t; } };
  for (const [n, cfg] of [['v2', V2], ['v3', V3]]) {
    const m = run({}, cfg, 7, hook);
    const a = m.alarms.find(x => x.level === 'FAULT');
    out[n] = { true_heater_max_C: +m.result.T_heater_max.toFixed(1), alarm: a ? a.code : null, detect_after_s: a ? +(a.t - m._ft).toFixed(2) : null, final: m.result.state };
    saveLog(m, 'I05_tc_' + n);
  }
  res.I05_tc_detach = out;
}

// ---------------------------------------------------------------- I-06 히터 단선 · I-07 로드셀 단선
{
  const out6 = {}, out7 = {};
  for (const [n, cfg] of [['v2', V2], ['v3', V3]]) {
    const m = run({}, cfg, 7, mm => { if (mm.state === 'HEAT' && !mm._f) { mm._f = 1; mm.faults.heater_open = true; mm._ft = mm.t; } });
    const a = m.alarms.find(x => x.level === 'FAULT');
    out6[n] = { alarm: a ? a.code : null, stop_after_s: a ? +(a.t - m._ft).toFixed(1) : null, final: m.result.state };
    const k = run({}, cfg, 7, mm => { if (mm.state === 'APPROACH' && !mm._f) { mm._f = 1; mm.faults.lc_break = true; mm._ft = mm.t; } });
    const b = k.alarms.find(x => x.level === 'FAULT');
    let fmax = 0, fsecs = 0; for (const r of k.log) { if (r[8] > fmax) fmax = r[8]; if (r[8] > 10) fsecs += 0.01; }
    out7[n] = { alarm: b ? b.code : null, stop_after_s: b ? +(b.t - k._ft).toFixed(1) : null, true_force_max_N: +fmax.toFixed(1), time_above_10N_s: +fsecs.toFixed(1), final: k.result.state };
  }
  res.I06_heater_open = out6; res.I07_loadcell_break = out7;
}

// ---------------------------------------------------------------- I-08 복구
{
  const out = {};
  for (const [n, cfg] of [['v2', V2], ['v3', V3]]) {
    const m = new T.Machine({}, cfg, 7);
    while (!m.result && m.t < 400) { if (m.state === 'HEAT' && m.elapsed > 2) m.io.estop = true; m.step(); }
    m.io.estop = false;
    const ok = m.command('reset');
    let tReady = null;
    for (let i = 0; i < 60000; i++) { m.step(); if (m.state === 'READY') { tReady = (i + 1) * T.DT; break; } }
    out[n] = { reset_accepted: !!ok && m.state === 'READY', time_to_ready_s: tReady == null ? null : +tReady.toFixed(1) };
  }
  res.I08_recovery = out;
}

// ---------------------------------------------------------------- I-09 열 제어 (열전대 지연 하)
{
  const out = {};
  for (const [n, cfg] of [['v2', V2], ['v2+thermalFF', only('thermalFF')], ['v3', V3]]) {
    const row = {};
    for (const [T0, ramp] of [[300, 15], [300, 60], [400, 60]]) {
      const m = run({ T: T0, ramp }, cfg, 7);
      // HEAT~HOLD 구간에서 히터 참값의 최대 초과량과 추종 오차
      // 지표: 목표 초과량(히터 참값), 가열 시작→목표-2 °C 도달 시간, 설정치-측정 최대 괴리(포화·와인드업 정도)
      let over = -1e9, gapMax = 0, t0 = null, tReach = null;
      for (const r of m.log) if (r[1] === 'HEAT' || r[1] === 'HOLD') {
        if (t0 === null) t0 = r[0];
        over = Math.max(over, r[2] - T0); if (r[3] != null) gapMax = Math.max(gapMax, r[6] - r[3]);
        if (tReach === null && r[2] >= T0 - 2) tReach = r[0] - t0;
      }
      row[`${T0}C_${ramp}Kps`] = { overshoot_C: +over.toFixed(2), reach_s: tReach == null ? null : +tReach.toFixed(2), sp_meas_gap_max_C: +gapMax.toFixed(1), final: m.result.state };
      if (T0 === 400 && ramp === 60) saveLog(m, 'I09_thermal_' + n.replace('+', '_'));
    }
    out[n] = row;
  }
  res.I09_thermal = out;
}

// ---------------------------------------------------------------- I-10 CTE 가장자리 어긋남
{
  const out = {};
  for (const ch of [100, 150, 200, 230]) {
    out['chuck_' + ch] = { v2: +run({ chuck_T: ch }, V2, 7).result.edge_um.toFixed(2), v3: +run({ chuck_T: ch }, V3, 7).result.edge_um.toFixed(2) };
  }
  res.I10_cte = out;
}

// ---------------------------------------------------------------- S-01~03 HBM 적층
{
  const stack = {};
  const cases = [['v2_seq', { layers: 4 }, V2], ['v3_seq', { layers: 4 }, V3], ['v3_gang', { layers: 4, stackMode: 'gang' }, V3],
    ['v3_seq_relAlign', { layers: 4 }, Object.assign({}, V3, { globalAlign: false })],
    ['v2_seq_8', { layers: 8 }, V2], ['v3_seq_8', { layers: 8 }, V3], ['v3_gang_8', { layers: 8, stackMode: 'gang' }, V3]];
  for (const [n, rec, cfg] of cases) {
    const m = run(rec, cfg, 7);
    stack[n] = { verdict: m.result.verdict, time_s: +m.result.time_s.toFixed(0), joints: m.result.stack.map(s => ({ L: s.layer, collapse: +(s.collapse * 100).toFixed(0), remelt: s.remelt, tal: +s.tal.toFixed(1), imc: +s.imc_um.toFixed(2), align: +s.abs_um.toFixed(2), defects: s.defects })) };
    if (/_8$/.test(n) === false) saveLog(m, 'S_' + n);
  }
  // 정렬 누적 몬테카를로 (50 시드, 4단)
  const mc = {};
  for (const [n, cfg] of [['relative(v2)', V2], ['global+comp(v3)', V3]]) {
    const top = [];
    for (let s = 1; s <= 50; s++) { const r = run({ layers: 4 }, cfg, s).result; top.push(Math.max(...r.stack.map(j => j.abs_um))); }
    mc[n] = { mean_worst_um: +mean(top).toFixed(2), sd: +sd(top).toFixed(2), exceed_1um: top.filter(x => x > 1).length, runs: 50 };
  }
  stack.align_mc = mc;
  // 적층 수 스윕: 최하층 붕괴·재용융·IMC
  const sweep = { layers: [1, 2, 3, 4, 5, 6, 7, 8] };
  for (const [n, mode] of [['seq', 'seq'], ['gang', 'gang']]) {
    sweep[n] = sweep.layers.map(L => {
      if (L === 1) { const r = run({}, V3, 7).result; return { collapse: +(r.collapse * 100).toFixed(0), remelt: 1, imc: null }; }
      const r = run({ layers: L, stackMode: mode }, V3, 7).result; const j = r.stack[0];
      return { collapse: +(j.collapse * 100).toFixed(0), remelt: j.remelt, imc: +j.imc_um.toFixed(2), tal: +j.tal.toFixed(1) };
    });
  }
  stack.sweep_bottom = sweep;
  res.S_stack = stack;
}

// ---------------------------------------------------------------- 결정성 확인
{
  const a = run({ layers: 4 }, V3, 11).log, b = run({ layers: 4 }, V3, 11).log;
  res.determinism = { identical: JSON.stringify(a) === JSON.stringify(b), rows: a.length };
}

fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(res, null, 1));
console.log(JSON.stringify(res, null, 1).slice(0, 12000));
