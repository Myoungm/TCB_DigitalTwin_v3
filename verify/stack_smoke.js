// HBM 적층 모드 동작 확인
const T = require('../app/js/engine.js');
const cases = [
  ['단일 v2', {}, T.CFG_V2], ['단일 v3', {}, T.CFG_V3],
  ['4단 순차 v2', { layers: 4 }, T.CFG_V2], ['4단 순차 v3', { layers: 4 }, T.CFG_V3],
  ['4단 가접+리플로우 v3', { layers: 4, stackMode: 'gang' }, T.CFG_V3],
  ['8단 순차 v3', { layers: 8 }, T.CFG_V3],
  ['8단 가접+리플로우 v3', { layers: 8, stackMode: 'gang' }, T.CFG_V3],
];
for (const [name, rec, cfg] of cases) {
  const t0 = Date.now();
  const m = T.run(rec, cfg, 7, { maxT: 3000 });
  const r = m.result;
  console.log(`\n${name}: ${r.verdict} ${r.state} sim ${r.time_s.toFixed(0)} s (${Date.now() - t0} ms) alarms=${r.alarms.join(',')}`);
  console.log('  defects:', r.defects.map(d => d[1]).join(' / ') || '-');
  if (r.stack) for (const s of r.stack) console.log(`  L${s.layer}: 붕괴 ${(s.collapse * 100).toFixed(0)}%  TAL ${s.tal.toFixed(1)}s  재용융 ${s.remelt}  IMC ${s.imc_um.toFixed(2)}μm  peak ${s.peakT.toFixed(0)}°C  정렬 ${s.abs_um.toFixed(2)}μm  ${s.defects.join(',')}`);
  else console.log(`  붕괴 ${(r.collapse * 100).toFixed(0)}%  TAL ${r.TAL_s.toFixed(1)}  Ti ${r.T_iface_max.toFixed(0)}`);
  if (r.state === 'FAULT') console.log('  ' + m.events.slice(-4).map(e => `${e.t}:${e.msg}`).join(' | '));
}
