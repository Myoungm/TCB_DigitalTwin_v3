// 엔진 기본 동작 확인: v2 / v3 설정으로 기준 레시피 1회씩
const T = require('../app/js/engine.js');
for (const [name, cfg] of [['v2', T.CFG_V2], ['v3', T.CFG_V3]]) {
  const t0 = Date.now();
  const m = T.run({}, cfg, 7);
  const r = m.result;
  console.log(name, `${Date.now() - t0} ms`, r.verdict, r.state, `t=${r.time_s.toFixed(1)}s`,
    `Ti_max=${r.T_iface_max.toFixed(1)} Th_max=${r.T_heater_max.toFixed(1)} TAL=${r.TAL_s.toFixed(2)} collapse=${(r.collapse * 100).toFixed(0)}%`,
    `Fmax=${r.F_max.toFixed(1)} Fcontact=${r.F_contact_peak.toFixed(1)} align=${r.align_um && r.align_um.toFixed(2)} edge=${r.edge_um.toFixed(1)}`,
    'defects=' + r.defects.map(d => d[0]).join(','), 'alarms=' + r.alarms.join(','));
  console.log('  ' + m.events.map(e => `${e.t}:${e.msg}`).join(' | '));
}
