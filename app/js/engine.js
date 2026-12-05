/* TCB Digital Twin v3 — 공정 엔진 (플랜트 + 장비 제어기)
 *
 * 브라우저(<script>)와 node(require) 양쪽에서 같은 코드를 쓴다. 고정 스텝 1 ms, 시드 고정 난수 → 결정적.
 * 수치 표기: [목표] 과제 KPI · [가정] 물성/센서 등급 · [계산] 중간 calc 결과 · [모의] 이 엔진 출력. 실물 시험값 없음.
 *
 * 구조
 *   Plant  : 물리 세계 (열 2절점, 하중 루프 강성, 헤드 열팽창, 솔더 캡 용융 붕괴, 센서 잡음/지연, 하드웨어 안전 회로)
 *   Ctrl   : 장비 제어기가 '볼 수 있는 값'(센서)만으로 판단 — v2 레거시 로직 / v3 개선 로직을 cfg 플래그로 전환
 *
 * 중간(v2) 대비 cfg 플래그 (false = v2 동작 재현)
 *   thermalFF   : 열 제어 피드포워드 + 백계산 안티와인드업 + 계면온도 관측기
 *   contactFilt : 접촉 판정 이동평균 + 연속 3샘플 디바운스
 *   bondHeight  : 용융 감지 후 하중 감소 → 목표 붕괴량 도달 시 갭 유지 (툴측 높이 센서 사용)
 *   talHold     : 유지 시간을 '계면 추정 온도의 액상선 이상 시간(TAL)'으로 계측
 *   safety      : 도어 피드홀드/안전 중단, 센서 타당성 검사, 가열 워치독, 흡착 확인, 탐색 깊이 제한, 복구 절차
 *   pitchComp   : 기판 피치 열팽창 보정 (CTE 불일치 정렬 오차)
 */
(function (root) {
  'use strict';

  // ------------------------------------------------------------------ 상수
  const P = {
    // 기구 [계산/설계] — tcb_params.py와 동일
    ZT_BOND: 96.5, ZT_SAFE: 115.0, ZT_MAX: 170.0, X_STROKE: 120.0, OPT_STROKE: 100.0,
    Z_MM_PER_PULSE: 2.0 / (200 * 16),          // 리드 2 mm, 200 step × 16 마이크로스텝 → 0.625 μm
    K_FLEX_LOOP: 24.87,                         // N/mm 플렉셔 포함 루프 강성 [계산]
    K_RIGID_LOOP: 4755.0 * 50e3 / (4755.0 + 50e3), // N/mm 플렉셔 없음 [계산]
    DZ_PER_K: 38.96e-3 / 375,                   // mm/K 헤드 열팽창 [계산]
    // 열 [계산: v2 회귀]
    C_H: 6.1, G_H: 0.113, C_I: 0.558, G_HI: 0.164, G_IS: 0.039, P_MAX: 200.0, T_AMB: 25.0,
    T_MELT: 221.0,                              // Sn-3.5Ag 공정 융점 [문헌]
    // 범프 [설계/가정]
    BUMP_N: 400, BUMP_D_UM: 50, CAP_H0_UM: 15.0,
    CAP_VISC: 2.0,                              // N per (μm/s): 용융 캡 붕괴 저항 [가정]
    CAP_FST: 1.0,                               // N: 표면장력이 지지하는 하중 [가정]
    DIE_MM: 10.0, CTE_DIE: 2.6e-6, CTE_SUB: 16e-6,
    // 센서 [가정]
    TC_TAU: 0.30, TC_NOISE: 0.30, TC_LSB: 0.25,           // K형 열전대 + 0.25°C 변환기 등급
    LC_NOISE: 0.02, LC_LSB: 100 / 65536,                  // 로드셀 100 N, 16 bit
    EMI_RATE: 0.5, EMI_MIN: 0.15, EMI_MAX: 0.45,          // 척 히터 SSR 스위칭 임펄스 잡음 (회/s, N)
    GAP_NOISE_UM: 0.10,                                   // 툴측 높이 센서(정전용량/리니어 스케일 등급)
    BIMETAL_C: 450.0,                                     // 히터 바이메탈 하드웨어 차단
    // 한계
    T_LIMIT: 420.0, F_LIMIT: 55.0, CONTACT_N: 0.3,
    // HBM 적층 확장 [가정]
    Z_SUB_TOP: 96.0, DIE_T_STACK: 0.10,                   // 박형 다이 100 μm
    G_JJ: 0.40, C_J: 0.12,                                // 다이-범프-다이 층간 열전도 [W/K], 하부 접합부 열용량 [J/K]
    G_OVEN: 0.05,                                         // 일괄 리플로우 중 대류 [W/K]
    WET_EQ: 0.70, WET_TAU: 1.0,                           // 무하중 용융 시 표면장력에 의한 평형 캡 높이 비, 시정수 [s]
    IMC_K250: 0.10, IMC_Q: 60e3, IMC_X0: 0.30, IMC_SOLID: 0.02, IMC_LIMIT: 3.0,   // Cu6Sn5 포물선 성장 [μm²/s @250°C], 활성화 에너지, 초기, 고상 계수, 취성 기준 [μm]
    SELF_ALIGN_TAU: 2.0, SELF_ALIGN_FLOOR: 0.15,          // 리플로우 자기정렬 시정수 [s], 하한 [μm]
    ALIGN_ABS_LIMIT: 1.0,                                 // PBL 목표 ±1 μm [목표]
  };
  P.BUMP_AREA = P.BUMP_N * Math.PI * Math.pow(P.BUMP_D_UM / 1000, 2) / 4;   // mm²

  const DT = 0.001;

  const STATES_KR = {
    READY: '대기', PICKUP: '픽업', ALIGN: '비전 정렬', APPROACH: '접근', SEARCH: '접촉 탐색', LOAD: '하중 상승',
    HEAT: '가열', HOLD: '유지', COOL: '냉각', RELEASE: '해제·복귀', DONE: '완료', FAULT: '정지(FAULT)',
    PAUSE: '일시정지(피드홀드)', ABORT: '안전 중단(냉각 후 해제)', RECOVER: '복구(원점 복귀)',
  };

  // 알람 정의: code → [등급, 제목, 원인, 조치]
  const ALARMS = {
    'E01': ['FAULT', '비상정지 입력', '비상정지 버튼이 눌림 — 안전 릴레이가 히터·모터 전원을 직접 차단', ['원인 확인 후 비상정지 해제', 'RESET → 자동 원점 복귀']],
    'E02': ['FAULT', '도어 열림(가열 중)', '고온 공정 중 인터록 도어 열림', ['도어 닫기', '다이 상태 확인 후 RESET']],
    'W02': ['WARN', '도어 열림 — 피드홀드', '비가열 구간에서 도어 열림: 축 정지, 상태 유지', ['도어 닫기', 'RESUME으로 이어서 진행']],
    'E03': ['FAULT', '냉각수 유량 상실', '수랭 자켓 유량 스위치 OFF — 로드셀 과열 위험', ['히터 차단, 하중 유지 냉각 후 해제', '배관·펌프 점검 후 RESET']],
    'E04': ['FAULT', '열전대 단선', '열전대 입력이 개방(오픈 회로) 값', ['배선·커넥터 점검', 'RESET']],
    'E05': ['FAULT', '온도 센서 타당성 이상', '공급 전력으로 예측한 히터 온도와 측정값의 차이가 25 K 이상 0.5 s 지속 — 열전대 이탈/접촉 불량 의심', ['열전대 고정 상태 점검', '바이메탈 동작 여부 확인 후 RESET']],
    'E06': ['FAULT', '가열 불가(히터 단선 의심)', '출력 80% 이상 3 s 동안 승온률 < 2 K/s', ['히터·SSR·퓨즈 점검', 'RESET']],
    'E07': ['FAULT', '과하중', '측정 하중이 55 N 초과', ['하중 레시피·플렉셔 확인', 'RESET → 상승']],
    'E08': ['FAULT', '과온', '측정 히터 온도가 420 °C 초과', ['레시피 확인', 'RESET']],
    'E09': ['FAULT', '접촉 미검출', '탐색 깊이 한계까지 하강했으나 접촉 하중이 감지되지 않음 — 로드셀 단선/다이 없음 의심', ['로드셀 배선 점검', 'RESET → 상승']],
    'W10': ['WARN', '다이 흡착 실패 — 재시도', '진공 압력 미형성(오접촉 판정 또는 다이 없음)', ['자동 재시도 (최대 2회)']],
    'E10': ['FAULT', '다이 흡착 실패', '재시도 후에도 진공 압력 미형성', ['다이 트레이·진공 라인 점검', 'RESET']],
    'E11': ['FAULT', '정렬 실패', '정렬 반복 시간 초과', ['피듀셜 오염·조명 점검', 'RESET']],
    'E12': ['FAULT', '하중 수렴 실패', '하중 상승 단계가 10 s 안에 목표에 도달하지 못함', ['하중 루프 이득·플렉셔 확인', 'RESET']],
    'E13': ['FAULT', '하드웨어 과온 차단', '히터 바이메탈(450 °C)이 열려 하드웨어가 히터 전원 차단', ['센서 점검 — 소프트웨어 감시를 우회한 과온', 'RESET']],
    'E99': ['FAULT', '공정 시간 초과', '전체 공정 400 s 초과 (v2의 유일한 범용 감시)', ['로그에서 정지한 단계 확인']],
  };

  const DEFAULT_RECIPE = {
    T: 300, F: 20, dwell: 5, F_melt: 20, ramp: 15, chuck_T: 150,
    collapse_target: 0.5,   // v3: 목표 붕괴율 (캡 높이 대비)
    F_wet: 6,               // v3: 용융 중 하중
    flexure: true,
    // HBM 적층
    layers: 1,              // 1 = 중간과 같은 단일 다이
    stackMode: 'seq',       // 'seq' 순차 TCB(층마다 용융) | 'gang' 층별 가접 + 일괄 리플로우
    T_tack: 200, F_tack: 10, dwell_tack: 2,           // 가접 (계면이 융점 아래에 머무는 조건)
    T_gang: 255, t_gang: 25, gang_ramp: 2.0,          // 일괄 리플로우: 피크 [°C], 액상 유지 목표 [s], 승온 [K/s]
  };

  const CFG_V2 = { thermalFF: false, contactFilt: false, bondHeight: false, talHold: false, safety: false, pitchComp: false, globalAlign: false };
  const CFG_V3 = { thermalFF: true, contactFilt: true, bondHeight: true, talHold: true, safety: true, pitchComp: true, globalAlign: true };
  const CFG_INFO = {
    thermalFF: ['열 제어 피드포워드', '모델 기반 FF + PI + 백계산 안티와인드업'],
    contactFilt: ['접촉 판정 필터', '5샘플 평균 + 연속 3회 디바운스, 하중 제어에 중앙값'],
    bondHeight: ['본드 높이 제어', '용융 감지 → 하중 감소 → 목표 붕괴 시 갭 유지 (툴측 높이 센서)'],
    talHold: ['TAL 기반 유지', '계면온도 관측기로 액상선 이상 시간을 계측'],
    safety: ['에러 핸들링', '피드홀드·안전중단·타당성검사·워치독·흡착확인·복구'],
    pitchComp: ['피치 열팽창 보정', 'CTE 불일치 가장자리 어긋남 사전 보정'],
    globalAlign: ['글로벌 정렬 기준', '적층 시 바로 아래 다이가 아니라 기판 피듀셜 기준으로 정렬'],
  };
  function imcRate(T, x) {                                           // dx/dt [μm/s]
    const Tk = T + 273.15, K = P.IMC_K250 * Math.exp(-P.IMC_Q / 8.314 * (1 / Tk - 1 / 523.15));
    return (T >= P.T_MELT ? 1 : P.IMC_SOLID) * K / (2 * x);
  }

  // ------------------------------------------------------------------ 난수 (결정적)
  function RNG(seed) {
    let s = (seed >>> 0) || 1;
    this.u = function () { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
    this.n = function () { return (this.u() + this.u() + this.u() + this.u() - 2) * 1.7320508; }; // ≈N(0,1)
  }
  const clip = (v, a, b) => (v < a ? a : v > b ? b : v);

  // ------------------------------------------------------------------ 장비
  function Machine(recipe, cfg, seed) {
    this.r = Object.assign({}, DEFAULT_RECIPE, recipe || {});
    this.cfg = Object.assign({}, CFG_V3, cfg || {});
    this.rng = new RNG(seed == null ? 7 : seed);
    this.seed = seed == null ? 7 : seed;
    this.k_loop = this.r.flexure ? P.K_FLEX_LOOP : P.K_RIGID_LOOP;
    this.t = 0; this.state = 'READY'; this.prevState = null; this.elapsed = 0; this.sub = 0;
    // 축
    this.z_cmd = P.ZT_MAX; this.z_pulse = Math.round(P.ZT_MAX / P.Z_MM_PER_PULSE);
    this.x = 0; this.optics = P.OPT_STROKE;
    // 공정 상태
    this.vacuum = false; this.dieOnTool = false; this.dieBonded = false; this.diePresent = true;
    this.h_cap = P.CAP_H0_UM; this.molten = false;
    // 정렬
    this.offset = [4.0 + 2 * this.rng.n(), -3.0 + 2 * this.rng.n()]; this.angle = 0.7 + 0.2 * this.rng.n();
    this.alignErr = null; this.edgeMis = null; this.alignTries = 0;
    // 열·하중 (참값)
    this.Th = 25; this.Ti = 25; this.heater = 0; this.T_sp = 25; this.F = 0;
    // 센서
    this.tc = 25; this.Th_meas = 25; this.F_meas = 0; this.gap_meas = 0;
    // 제어기 내부
    this.integT = 0; this.integF = 0; this.F_sp = 0; this.Fbuf = []; this.contactCnt = 0; this.contact = false;
    this.Ti_est = 25; this.Th_mod = 25; this.plausCnt = 0; this.wdT0 = null; this.wdCnt = 0;
    this.tal = 0; this.tal_est = 0; this.meltSeen = false; this.meltDetected = false; this.zMelt = null; this.gapHold = false;
    this.pickRetry = 0; this.Tsp_prev = 25; this.hwCut = false;
    // 입력 (운전자/고장 주입)
    this.io = { door: true, estop: false, coolant: true };
    this.faults = { tc_detach: false, tc_open: false, heater_open: false, lc_break: false, emi_high: false };
    // 기록
    this.log = []; this.events = []; this.alarms = []; this.activeAlarm = null; this.result = null;
    this.peak = { F: 0, F_premelt: 0, Th: 25, Ti: 25, F_contact: 0 };
    this.falseContact = 0;
    // HBM 적층
    this.N = Math.max(1, Math.min(8, this.r.layers | 0));
    this.k = 0;                                  // 현재 본딩 중인 층 (0 = 기판 위 첫 다이)
    this.dieT = this.N > 1 ? P.DIE_T_STACK : 0.5;
    this.joints = [];                            // 완료된 하부 접합부 [{T,h,tal,remelt,imc,molten,peakT,abs:[x,y],layer}]
    this.chuckT = this.r.chuck_T;
    this.imc = P.IMC_X0; this.remelt = 0; this.wasMolten = false;
    this.absPrev = [0, 0];                       // 바로 아래 다이의 절대 정렬 오차 (v2 상대 정렬 누적용)
    this.layerT = 0; this.gangTAL = 0;
  }

  // 현재 층의 공칭 접촉 높이(툴 하단, 캡 붕괴 전)와 하부 접합부 누적 붕괴
  Machine.prototype.lowerCollapse = function () { let s = 0; for (const j of this.joints) s += (j.h - P.CAP_H0_UM) / 1000; return s; };
  Machine.prototype.zBond = function () { return P.Z_SUB_TOP + (this.k + 1) * this.dieT; };
  Machine.prototype.tacking = function () { return this.N > 1 && this.r.stackMode === 'gang'; };

  Machine.prototype.ev = function (msg) { this.events.push({ t: +this.t.toFixed(3), state: this.state, msg }); };
  Machine.prototype.go = function (s, note) {
    this.prevState = this.state; this.state = s; this.elapsed = 0; this.sub = 0;
    if (s === 'HEAT') this.hadDie = !!this.dieOnTool;          // 판정용: 가열 시작 시점에 툴에 다이가 있었는가
    this.ev((STATES_KR[s] || s) + (note ? ' — ' + note : ''));
  };
  Machine.prototype.alarm = function (code, extra) {
    const a = ALARMS[code];
    const rec = { t: +this.t.toFixed(3), code, level: a[0], title: a[1], cause: a[2], action: a[3], extra: extra || '', state: this.state };
    this.alarms.push(rec);
    if (a[0] === 'FAULT') this.activeAlarm = rec;
    this.ev(`[${code}] ${a[1]}${extra ? ' (' + extra + ')' : ''}`);
    return rec;
  };

  Object.defineProperty(Machine.prototype, 'zt', { get() { return this.z_pulse * P.Z_MM_PER_PULSE; } });

  // ---- 축 이동 (속도 제한, 펄스 양자화) ----
  Machine.prototype.motionAllowed = function () {
    if (this.io.estop || this.hwSafetyOpen) return false;
    if (!this.io.door) return false;            // v2/v3 공통: 도어 열림 시 모터 이네이블 OFF
    return true;
  };
  Machine.prototype.moveZ = function (target, speed) {
    if (!this.motionAllowed()) return false;
    const d = target - this.z_cmd, s = speed * DT;
    this.z_cmd += clip(d, -s, s);
    this.z_pulse = Math.round(this.z_cmd / P.Z_MM_PER_PULSE);
    return Math.abs(this.z_cmd - target) < 1e-9;
  };
  Machine.prototype.nudgeZ = function (dz) {            // 하중 제어용 증분 (아래 −)
    if (!this.motionAllowed()) return;
    this.z_cmd += dz; this.z_pulse = Math.round(this.z_cmd / P.Z_MM_PER_PULSE);
  };
  Machine.prototype.moveX = function (target, speed) {
    if (!this.motionAllowed()) return false;
    const d = target - this.x, s = (speed || 40) * DT; this.x += clip(d, -s, s); return Math.abs(this.x - target) < 1e-9;
  };
  Machine.prototype.moveOptics = function (target, speed) {
    if (!this.motionAllowed()) return false;
    const d = target - this.optics, s = (speed || 60) * DT; this.optics += clip(d, -s, s); return Math.abs(this.optics - target) < 1e-9;
  };

  // ================================================================== 플랜트
  Machine.prototype.plant = function () {
    const r = this.r;
    // 하드웨어 안전 회로 (소프트웨어와 무관): 비상정지·바이메탈·(v3) 도어 가열 차단
    if (this.Th >= P.BIMETAL_C) this.hwCut = true;
    this.hwSafetyOpen = this.io.estop;
    const heaterPower = (this.hwSafetyOpen || this.hwCut || this.faults.heater_open) ? 0 : this.heater;
    this.P_actual = heaterPower;

    // --- 접촉 기하: 툴 하단(자유) 높이 = 명령 위치 − 헤드 열팽창
    const growth = P.DZ_PER_K * (this.Th - P.T_AMB);
    const zFree = this.zt - growth;
    const capOff = (this.h_cap - P.CAP_H0_UM) / 1000;   // 캡이 붕괴한 만큼 접촉면 하강
    const lower = this.lowerCollapse();                   // 하부 접합부 누적 붕괴
    const zB = this.zBond();
    let zSurf = null;
    if (this.dieOnTool || this.dieBonded) zSurf = zB + lower + capOff;                    // 다이 범프-하부 패드
    else if (this.x > 60 && this.diePresent) zSurf = P.ZT_BOND;                          // 픽업: 트레이의 다이 윗면
    else zSurf = zB - this.dieT + lower;                                                  // 다이 없이 적층 윗면(툴 직접 접촉)
    const pen = zSurf - zFree;
    this.F = pen > 0 ? this.k_loop * pen : 0;
    this.zTool = pen > 0 ? zSurf : zFree;                // 실제 툴 하단 높이 (접촉 중에는 접촉면)
    const inContact = this.F > 0;
    const bonding = (this.dieOnTool || this.dieBonded);
    const loadPath = inContact && bonding;               // 하중이 적층 전체를 통과하는가

    // --- 솔더 캡: 융점 이상에서 하중 → 점성 유동 붕괴, 무하중이어도 표면장력으로 평형 높이까지 젖음
    const capStep = (T, h, F) => {
      if (T < P.T_MELT) return h;
      let dh = Math.max(0, F - P.CAP_FST) / P.CAP_VISC * DT;
      const heq = P.WET_EQ * P.CAP_H0_UM;
      if (h > heq) dh += (h - heq) / P.WET_TAU * DT;
      return Math.max(0, h - dh);
    };
    this.molten = bonding && this.Ti >= P.T_MELT && inContact;
    if (this.molten) this.h_cap = capStep(this.Ti, this.h_cap, this.F);
    if (this.molten && !this.wasMolten) this.remelt++;
    this.wasMolten = this.molten;
    for (const j of this.joints) {
      j.molten = j.T >= P.T_MELT;
      if (j.molten && !j.wasMolten) j.remelt++;
      j.wasMolten = j.molten;
      if (j.molten) {
        j.h = capStep(j.T, j.h, loadPath ? this.F : 0); j.tal += DT;
        if (this.state === 'GANG') {                      // 리플로우 자기정렬 [가정]
          for (const a of [0, 1]) j.abs[a] = Math.sign(j.abs[a]) * Math.max(P.SELF_ALIGN_FLOOR, Math.abs(j.abs[a]) * (1 - DT / P.SELF_ALIGN_TAU));
        }
      }
      if (j.T > j.peakT) j.peakT = j.T;
      if (j.T > 150) j.imc += imcRate(j.T, j.imc) * DT;
    }
    if (bonding && this.Ti > 150) this.imc += imcRate(this.Ti, this.imc) * DT;

    // --- 열 (v2 2절점 모델 유지 [계산]) + 하부 접합부 열 사슬 (적층 확장)
    const gHI = bonding ? P.G_HI : 0;
    let loss = this.io.coolant ? P.G_H * (this.Th - P.T_AMB) : 0.07 * (this.Th - P.T_AMB);
    if (this.state === 'COOL' || this.state === 'ABORT') loss *= 4.0;              // 툴 에어블로 [가정]
    this.Th += DT * (heaterPower - loss - gHI * (this.Th - this.Ti)) / P.C_H;
    const J = this.joints, nJ = J.length;
    // 현재 계면의 아래쪽 이웃: 단일 다이면 척(G_IS, v2와 동일), 적층이면 최상단 하부 접합부(G_JJ)
    let qDown = 0;
    if (loadPath) qDown = nJ === 0 ? P.G_IS * (this.Ti - this.chuckT) : P.G_JJ * (this.Ti - J[nJ - 1].T);
    else qDown = 0.02 * (this.Ti - P.T_AMB);
    this.Ti += DT * (gHI * (this.Th - this.Ti) - qDown) / P.C_I;
    if (nJ) {
      const oven = this.state === 'GANG' ? P.G_OVEN : 0;
      const dT = new Array(nJ);
      for (let i = 0; i < nJ; i++) {
        const below = i === 0 ? P.G_IS * (this.chuckT - J[0].T) : P.G_JJ * (J[i - 1].T - J[i].T);
        const above = i === nJ - 1 ? (loadPath ? qDown : 0.01 * (P.T_AMB - J[i].T)) : P.G_JJ * (J[i + 1].T - J[i].T);
        dT[i] = (below + above + oven * (this.chuckT - J[i].T)) / P.C_J;
      }
      for (let i = 0; i < nJ; i++) J[i].T += DT * dT[i];
    }

    // --- 센서: 열전대 (1차 지연 + 잡음 + 양자화), 고장 주입
    let tcTarget = this.Th;
    if (this.faults.tc_detach) tcTarget = P.T_AMB + 0.35 * (this.Th - P.T_AMB);   // 이탈: 공기 쪽으로 열이 빠져 낮게 읽음
    this.tc += (tcTarget - this.tc) * DT / P.TC_TAU;
    this.tcOpen = this.faults.tc_open;
    this.Th_meas = this.tcOpen ? NaN : Math.round((this.tc + P.TC_NOISE * this.rng.n()) / P.TC_LSB) * P.TC_LSB;

    // --- 센서: 로드셀 (잡음 + 16 bit + 임펄스 잡음), 단선 고장
    const rate = P.EMI_RATE * (this.faults.emi_high ? 4 : 1);
    let emi = 0;
    if (this.rng.u() < rate * DT) emi = (P.EMI_MIN + (P.EMI_MAX - P.EMI_MIN) * this.rng.u()) * (this.faults.emi_high ? 1.6 : 1);
    const fRaw = this.faults.lc_break ? 0 : this.F;
    this.F_meas = Math.round((fRaw + P.LC_NOISE * this.rng.n() + emi) / P.LC_LSB) * P.LC_LSB;
    this.emiNow = emi;

    // --- 툴측 높이 센서 (v3 장비 추가 항목)
    this.gap_meas = this.zTool + P.GAP_NOISE_UM / 1000 * this.rng.n();

    // --- 진공 압력 (흡착 확인용): 다이가 툴에 붙어 있을 때만 형성
    this.vacOK = this.vacuum && this.dieOnTool;

    // --- 공정 지표 (참값)
    if (this.Ti >= P.T_MELT && (this.dieOnTool || this.dieBonded) && inContact) { this.tal += DT; this.talCur = (this.talCur || 0) + DT; this.meltSeen = true; }
    if (bonding && this.Ti > (this.peakTiCur || 0)) this.peakTiCur = this.Ti;
    if (bonding && !this.molten && this.F > (this.peakFCur || 0)) this.peakFCur = this.F;
    if (this.F > this.peak.F) this.peak.F = this.F;
    if (!this.meltSeen && this.F > this.peak.F_premelt) this.peak.F_premelt = this.F;
    if (this.Th > this.peak.Th) this.peak.Th = this.Th;
    if (this.Ti > this.peak.Ti) this.peak.Ti = this.Ti;
  };

  // ================================================================== 제어기 (센서값만 사용)
  // ---- 접촉 판정
  // 매 스텝 센서 전처리 (버퍼 갱신은 여기서만)
  Machine.prototype.sense = function () {
    this.Fbuf.push(this.F_meas); if (this.Fbuf.length > 5) this.Fbuf.shift();
    const avg = this.Fbuf.reduce((a, b) => a + b, 0) / this.Fbuf.length;
    this.contactCnt = avg > P.CONTACT_N ? this.contactCnt + 1 : 0;
  };
  Machine.prototype.contactDetected = function () {
    if (!this.cfg.contactFilt) return this.F_meas > P.CONTACT_N;            // v2: 단일 샘플 임계값
    return this.contactCnt >= 3;                                            // v3: 5샘플 평균이 연속 3회 초과
  };
  Machine.prototype.resetContact = function () { this.contactCnt = 0; };
  Machine.prototype.Ffilt = function () {
    if (!this.cfg.contactFilt) return this.F_meas;
    // 임펄스 잡음 제거: 최근 5샘플 중앙값
    const b = this.Fbuf.length ? this.Fbuf.slice() : [this.F_meas];
    b.sort((a, c) => a - c); return b[b.length >> 1];
  };

  // ---- 온도 제어
  Machine.prototype.tempControl = function (active) {
    const meas = this.Th_meas;
    if (!active || !this.io.coolant || Number.isNaN(meas)) { this.heater = 0; this.integT = 0; this.Tsp_lag = undefined; return; }
    if (!this.cfg.thermalFF) {
      const err = this.T_sp - meas;                                            // v2 그대로 (조건부 적분)
      const cand = this.integT + err * DT;
      const raw = 6.0 * err + 0.25 * cand;
      if ((raw > 0 && raw < 200) || (raw >= 200 && err < 0) || (raw <= 0 && err > 0)) this.integT = cand;
      this.heater = clip(6.0 * err + 0.25 * this.integT, 0, P.P_MAX);
      return;
    }
    // v3: 모델 기반 피드포워드 + PI + 백계산 안티와인드업
    const dTsp = (this.T_sp - this.Tsp_prev) / DT; this.Tsp_prev = this.T_sp;
    const ff = P.G_H * (this.T_sp - P.T_AMB) + P.C_H * dTsp + (this.dieOnTool || this.dieBonded ? P.G_HI * (this.T_sp - this.Ti_est) : 0);
    // 열전대 지연(τ 0.3 s)을 아는 만큼 비교 기준도 같은 지연을 거친 설정치로 → 램프 중 적분 누적(오버슈트 원인) 제거
    this.Tsp_lag = (this.Tsp_lag === undefined ? meas : this.Tsp_lag) + (this.T_sp - (this.Tsp_lag === undefined ? meas : this.Tsp_lag)) * DT / P.TC_TAU;
    const err = this.Tsp_lag - meas;
    const kp = 3.0, ki = 0.8, kb = 2.0;
    const u = ff + kp * err + ki * this.integT;
    const us = clip(u, 0, P.P_MAX);
    this.integT += (err + kb * (us - u) / ki) * DT;
    this.heater = us;
  };

  // ---- 관측기: 계면 온도 추정 + 히터 온도 예측 (타당성 검사용)
  Machine.prototype.observer = function () {
    const contact = this.contact && (this.dieOnTool || this.dieBonded);
    const meas = Number.isNaN(this.Th_meas) ? this.Th_mod : this.Th_meas;
    const gHI = (this.dieOnTool || this.dieBonded) ? P.G_HI : 0;
    // 하부 적층 온도는 제어기가 같은 열 사슬 모델로 추정 (Jest) — 센서 없음
    if (!this.Jest || this.Jest.length !== this.joints.length) this.Jest = this.joints.map(j => j.T);
    const nJ = this.Jest.length;
    const down = contact ? (nJ ? P.G_JJ * (this.Ti_est - this.Jest[nJ - 1]) : P.G_IS * (this.Ti_est - this.chuckT)) : 0.02 * (this.Ti_est - P.T_AMB);
    this.Ti_est += DT * (gHI * (meas - this.Ti_est) - down) / P.C_I;
    for (let i = 0; i < nJ; i++) {
      const below = i === 0 ? P.G_IS * (this.chuckT - this.Jest[0]) : P.G_JJ * (this.Jest[i - 1] - this.Jest[i]);
      const above = i === nJ - 1 ? (contact ? down : 0.01 * (P.T_AMB - this.Jest[i])) : P.G_JJ * (this.Jest[i + 1] - this.Jest[i]);
      this.Jest[i] += DT * (below + above + (this.state === 'GANG' ? P.G_OVEN * (this.chuckT - this.Jest[i]) : 0)) / P.C_J;
    }
    // 히터 예측 모델: 명령 전력으로 적분 + 약한 측정 보정(0.2 /s) → 센서가 실제와 어긋나면 잔차 누적
    let loss = this.io.coolant ? P.G_H * (this.Th_mod - P.T_AMB) : 0.07 * (this.Th_mod - P.T_AMB);
    if (this.state === 'COOL' || this.state === 'ABORT') loss *= 4.0;
    this.Th_mod += DT * (this.heater - loss - gHI * (this.Th_mod - this.Ti_est)) / P.C_H;
    if (!Number.isNaN(this.Th_meas)) this.Th_mod += 0.2 * DT * (this.Th_meas - this.Th_mod);
  };

  // ---- 하중 제어 (v2 어드미턴스 PI 유지)
  Machine.prototype.forceControl = function () {
    const err = this.F_sp - this.Ffilt();
    this.integF = clip(this.integF + err * DT, -5, 5);
    const v = clip(1.2 * err + 0.5 * this.integF, -2.0, 2.0);
    this.nudgeZ(-v * DT);
  };

  // ---- 안전 감시 (매 스텝)
  Machine.prototype.supervise = function () {
    const c = this.cfg, st = this.state;
    if (st === 'FAULT' || st === 'DONE') return;
    if (this.io.estop) { this.heater = 0; return this.fault('E01'); }
    if (this.hwCut) { this.heater = 0; return this.fault('E13', `실제 히터 ${this.Th.toFixed(0)} °C`); }
    const heating = ['HEAT', 'HOLD'].includes(st);
    // 냉각수
    if (!this.io.coolant && heating) {
      this.heater = 0;
      if (c.safety) { this.alarm('E03'); return this.go('ABORT', '히터 차단, 하중 유지 냉각 후 해제'); }
      return this.fault('E03');
    }
    // 도어
    if (!this.io.door) {
      if (c.safety) {
        if (heating || st === 'LOAD' || st === 'COOL') { this.heater = 0; this.alarm('E02'); return this.go('ABORT', '도어 열림 — 가열 중단, 냉각 후 해제'); }
        if (st !== 'PAUSE' && st !== 'ABORT' && st !== 'RECOVER') { this.alarm('W02'); this.pausedFrom = st; this.pausedSub = this.sub; this.pausedElapsed = this.elapsed; this.state = 'PAUSE'; this.ev('일시정지(피드홀드)'); }
      }
      // v2: 아무 처리 없음 → 축만 멈춘 채 대기 (400 s 시간 초과까지)
    }
    // 열전대
    if (Number.isNaN(this.Th_meas)) {
      this.heater = 0;
      if (c.safety) return this.fault('E04');
      // v2: NaN 입력 → 히터 0 (조용히 가열 불가)
    }
    // 측정 한계 (v2와 동일: 단, v2 원본은 '참값'으로 검사했음 — 실제 장비는 센서값만 볼 수 있다)
    if (this.Th_meas > P.T_LIMIT) { this.heater = 0; return this.fault('E08', `측정 ${this.Th_meas.toFixed(0)} °C`); }
    if (this.F_meas > P.F_LIMIT && (!c.contactFilt || this.Ffilt() > P.F_LIMIT)) { this.heater = 0; return this.fault('E07', `측정 ${this.F_meas.toFixed(1)} N`); }
    if (!c.safety) { if (this.layerT > 400) return this.fault('E99'); return; }
    // v3 타당성 검사: 예측 히터 온도와 측정 비교
    if (heating || st === 'LOAD' || st === 'COOL') {
      const res = this.Th_mod - this.Th_meas;
      this.plausCnt = Math.abs(res) > 25 ? this.plausCnt + 1 : 0;
      if (this.plausCnt > 500) { this.heater = 0; return this.fault('E05', `예측 ${this.Th_mod.toFixed(0)} / 측정 ${this.Th_meas.toFixed(0)} °C`); }
    }
    // 가열 워치독
    if (heating && this.heater > 0.8 * P.P_MAX) {
      if (this.wdT0 === null) { this.wdT0 = this.Th_meas; this.wdCnt = 0; }
      this.wdCnt++;
      if (this.wdCnt >= 3000) {
        const rate = (this.Th_meas - this.wdT0) / 3.0;
        if (rate < 2.0) { this.heater = 0; return this.fault('E06', `승온률 ${rate.toFixed(2)} K/s`); }
        this.wdT0 = this.Th_meas; this.wdCnt = 0;
      }
    } else { this.wdT0 = null; this.wdCnt = 0; }
    if (this.layerT > 400) return this.fault('E99');
  };

  Machine.prototype.fault = function (code, extra) {
    this.heater = 0; this.alarm(code, extra); this.go('FAULT', ALARMS[code][1]);
  };

  // ---- 운전자 명령
  Machine.prototype.command = function (cmd) {
    if (cmd === 'resume' && this.state === 'PAUSE' && this.io.door) {
      this.state = this.pausedFrom; this.sub = this.pausedSub; this.elapsed = this.pausedElapsed; this.ev('RESUME — 이어서 진행');
    } else if (cmd === 'reset' && this.state === 'FAULT') {
      if (this.io.estop || !this.io.door) { this.ev('RESET 거부 — 비상정지 해제/도어 닫힘 필요'); return false; }
      if (!this.cfg.safety) { this.ev('RESET — v2: 복구 절차 없음 (프로그램 재시작 필요)'); return false; }
      this.hwCut = false; this.activeAlarm = null; this.heater = 0; this.vacuum = false;
      if (this.dieOnTool && !this.dieBonded) this.dieOnTool = false;
      this.go('RECOVER', '안전 높이로 상승 후 원점 복귀');
    }
    return true;
  };

  // ================================================================== 시퀀스
  Machine.prototype.ctrl = function () {
    const r = this.r, c = this.cfg, st = this.state;
    if (st === 'DONE' || st === 'FAULT' || st === 'PAUSE') { this.heater = 0; return; }
    const meltRef = c.talHold ? this.Ti_est : this.Ti;   // v2는 계면 '참값'을 제어에 사용했다 (측정 불가)
    const tack = this.tacking();
    const R = tack ? Object.assign({}, r, { T: r.T_tack, F: r.F_tack, F_melt: r.F_tack, dwell: r.dwell_tack }) : r;

    if (st === 'READY') this.go('PICKUP', '다이 트레이로 이동');
    else if (st === 'PICKUP') {
      if (this.sub === 0) { const a = this.moveZ(P.ZT_SAFE + 20, 20), b = this.moveX(P.X_STROKE); if (a && b) this.sub = 1; }
      else if (this.sub === 1) { if (this.moveZ(P.ZT_BOND + 0.5, 4)) { this.sub = 3; this.resetContact(); } }
      else if (this.sub === 3) {
        this.moveZ(P.ZT_BOND - 1.0, 0.5);
        if (this.contactDetected()) {
          this.vacuum = true;
          // 실제 흡착은 툴이 다이에 닿아 있을 때만 성립
          if (this.F > 0.05 && this.diePresent) this.dieOnTool = true; else this.falseContact++;
          this.sub = 4; this.ev(`접촉 판정 ${this.F_meas.toFixed(2)} N → 진공 ON`);
        } else if (c.safety && this.zt < P.ZT_BOND - 0.8) return this.fault('E09');
      } else if (this.sub === 4) {
        if (c.safety) {                                   // v3: 진공 압력 확인
          if (this.elapsed > 0.15 || this.vacOK) {
            if (this.vacOK) { this.sub = 2; this.ev('진공 압력 확인 — 흡착 성공'); }
            else if (this.pickRetry < 2) { this.pickRetry++; this.vacuum = false; this.alarm('W10', `재시도 ${this.pickRetry}`); this.sub = 1; this.z_cmd = Math.max(this.z_cmd, P.ZT_BOND + 0.5); }
            else return this.fault('E10');
          }
        } else { this.dieOnToolClaimed = true; this.sub = 2; }  // v2: 확인 없이 진행
      } else if (this.sub === 2) { const a = this.moveZ(P.ZT_SAFE, 20), b = this.moveX(0); if (a && b) this.go('ALIGN', '광학 프로브 삽입'); }
    }
    else if (st === 'ALIGN') {
      if (this.sub === 0) { if (this.moveOptics(0)) this.sub = 1; }
      else if (this.sub === 1) {
        if (Math.round(this.elapsed * 1000) % 100 === 0) {        // 100 ms마다 측정·보정 (v2와 동일 이득 0.65)
          const n = 0.15;
          const mx = this.offset[0] + n * this.rng.n(), my = this.offset[1] + n * this.rng.n(), ma = this.angle + 0.003 * this.rng.n();
          this.offset[0] -= 0.65 * mx; this.offset[1] -= 0.65 * my; this.angle -= 0.65 * ma;
          this.alignErr = Math.max(Math.abs(mx), Math.abs(my));
          this.alignTries++;
          if (this.alignErr < 1.0 && Math.abs(ma) < 0.02) {
            this.sub = 2;
            // 절대 정렬 오차: v2 = 바로 아래 다이 기준(오차 누적), v3 = 기판 글로벌 피듀셜 기준
            const base = (c.globalAlign || this.k === 0) ? [0, 0] : this.absPrev;
            this.absCur = [base[0] + this.offset[0], base[1] + this.offset[1]];
          }
          else if (this.elapsed > 8) return this.fault('E11');
        }
      } else if (this.sub === 2) { if (this.moveOptics(P.OPT_STROKE)) this.go('APPROACH', '급이송 4 mm/s'); }
    }
    else if (st === 'APPROACH') { if (this.moveZ(this.zBond() + 0.5, 4.0)) { this.go('SEARCH', '서치 0.5 mm/s'); this.resetContact(); } }
    else if (st === 'SEARCH') {
      this.moveZ(this.zBond() - 1.0, 0.5);
      if (this.contactDetected()) {
        if (this.F <= 0) this.falseContact++;
        this.contact = true; this.F_sp = this.Ffilt(); this.integF = 0; this.peak.F_contact = 0;
        this.go('LOAD', `접촉 판정 ${this.F_meas.toFixed(2)} N → 하중 제어 전환`);
      } else if (c.safety && this.zt < this.zBond() - 0.8) return this.fault('E09');
    }
    else if (st === 'LOAD' || st === 'HEAT' || st === 'HOLD') {
      const r = R;
      // --- 하중 설정값 프로파일
      let target = r.F, rate = 15.0;
      if (c.bondHeight && !tack) {
        if (!this.meltDetected && (this.Ti_est >= P.T_MELT || (this.zMeltRef != null && (this.zMeltRef - this.gap_meas) * 1000 > 1.0))) {
          this.meltDetected = true; this.zMelt = this.gap_meas; this.ev(`용융 감지 (계면 추정 ${this.Ti_est.toFixed(0)} °C) → 하중 ${r.F_wet} N`);
        }
        if (st !== 'LOAD' && this.zMeltRef == null && this.Ti_est > P.T_MELT - 30) this.zMeltRef = this.gap_meas;
        if (this.meltDetected) {
          const col = (this.zMelt - this.gap_meas) * 1000 / P.CAP_H0_UM;
          this.collapseEst = col;
          if (!this.gapHold && col >= r.collapse_target) { this.gapHold = true; this.ev(`목표 붕괴 ${(col * 100).toFixed(0)}% 도달 → 갭 유지`); }
          target = this.gapHold ? P.CAP_FST * 1.2 : r.F_wet; rate = 80;
        }
      } else {
        const preMelt = meltRef >= P.T_MELT - 15 && st !== 'LOAD';
        target = preMelt ? r.F_melt : r.F; rate = preMelt ? 50 : 15;
      }
      this.F_sp = this.F_sp < target ? Math.min(target, this.F_sp + rate * DT) : Math.max(target, this.F_sp - rate * DT);
      this.forceControl();
      if (this.F > this.peak.F_contact && st === 'LOAD') this.peak.F_contact = this.F;
      if (st === 'LOAD' && this.elapsed > 10) return this.fault('E12');
      if (st === 'LOAD' && Math.abs(this.Ffilt() - r.F) < 0.3 && this.elapsed > 0.5) this.go('HEAT', `하중 ${r.F} N 도달 → 가열`);
      if (st === 'HEAT' || st === 'HOLD') {
        let ramp = r.ramp;
        if (c.thermalFF) {   // v3 기준 거버너: 히터 출력 여유로 낼 수 있는 승온률까지만 설정치를 올림 (포화·와인드업 방지)
          const loss = P.G_H * (this.T_sp - P.T_AMB) + (this.dieOnTool || this.dieBonded ? P.G_HI * Math.max(0, this.T_sp - this.Ti_est) : 0);
          ramp = Math.min(ramp, Math.max(1, 0.85 * (P.P_MAX - loss) / P.C_H));
        }
        this.T_sp = Math.min(r.T, this.T_sp + ramp * DT);
      }
      const talMode = c.talHold && !tack;
      if (st === 'HEAT') {
        const ready = talMode ? this.Ti_est >= P.T_MELT : (this.T_sp >= r.T && Math.abs(this.Th_meas - r.T) < 2);
        if (ready) this.go('HOLD', talMode ? `계면 추정 ${P.T_MELT} °C 도달 → TAL ${r.dwell} s 계측` : (tack ? `가접 ${r.dwell} s (융점 미만)` : `${r.dwell} s 유지`));
        else if (talMode && this.T_sp >= r.T && this.elapsed > 30) { this.go('HOLD', '계면이 융점에 도달하지 못함 (미접합 예상)'); }
      }
      if (st === 'HOLD') {
        if (talMode && this.Ti_est >= P.T_MELT) this.tal_est += DT;
        const done = talMode ? (this.tal_est >= r.dwell || this.elapsed > r.dwell + 10) : this.elapsed >= r.dwell;
        if (done) this.go('COOL', tack ? '가접 완료, 냉각' : '히터 OFF, 하중 유지 냉각');
      }
    }
    else if (st === 'COOL' || st === 'ABORT') {
      if (this.contact) this.forceControl();
      const ref = c.talHold ? this.Ti_est : this.Ti;
      if (ref < P.T_MELT - 40 || !this.contact) {
        this.vacuum = false; this.dieOnTool = false; this.dieBonded = this.contact && (this.meltSeen || tack);
        if (st === 'ABORT') { this.go('FAULT', '안전 중단 완료 — 다이 고정 후 해제'); this.activeAlarm = this.activeAlarm || this.alarms[this.alarms.length - 1]; return; }
        this.go('RELEASE', '진공 해제, 상승');
      }
    }
    else if (st === 'RELEASE') {
      this.contact = false;
      const top = this.N > 1 ? this.zBond() + 2.0 : P.ZT_MAX;
      if (this.moveZ(this.k < this.N - 1 ? Math.max(top, P.ZT_SAFE + 20) : P.ZT_MAX, 20)) {
        if (this.N > 1) this.pushJoint();
        if (this.k < this.N - 1) { this.nextLayer(); return; }
        if (tack) { this.go('GANG', `${this.N}단 가접 완료 → 일괄 리플로우 (피크 ${r.T_gang} °C)`); this.gangPhase = 0; return; }
        this.go('DONE', this.N > 1 ? `${this.N}단 적층 완료` : '공정 종료');
      }
    }
    else if (st === 'GANG') {
      // 일괄 리플로우: 툴 상승 상태, 척(오븐) 온도 프로파일. 모든 접합부가 한 번에 용융·젖음·자기정렬 [가정]
      const Js = this.joints;
      const minTal = Math.min(...Js.map(j => j.tal - (j.talBeforeGang || 0)));
      if (this.gangPhase === 0) { this.chuckT = Math.min(r.T_gang, this.chuckT + r.gang_ramp * DT); if (this.chuckT >= r.T_gang) { this.gangPhase = 1; this.ev('리플로우 피크 도달'); } }
      else if (this.gangPhase === 1) { if (minTal >= r.t_gang || this.elapsed > 200) { this.gangPhase = 2; this.ev(`모든 접합부 액상 ${r.t_gang} s 이상 → 냉각`); } }
      else { this.chuckT = Math.max(r.chuck_T, this.chuckT - 3.0 * DT); if (this.chuckT <= r.chuck_T && Math.max(...Js.map(j => j.T)) < P.T_MELT - 40) this.go('DONE', `${this.N}단 일괄 리플로우 완료`); }
    }
    else if (st === 'RECOVER') {
      this.contact = false; this.dieBonded = false;
      const a = this.moveZ(P.ZT_MAX, 10), b = this.moveOptics(P.OPT_STROKE), cX = this.moveX(0);
      if (a && b && cX) { this.go('READY', '원점 복귀 완료 — 새 공정 가능'); this.resetRun(); }
      return;
    }
    this.tempControl(['HEAT', 'HOLD'].includes(this.state));
  };

  // 적층: 방금 본딩한 접합부를 하부 접합부 목록으로 넘긴다
  Machine.prototype.pushJoint = function () {
    // 본딩 시프트: 가압 중 헤드 횡변위로 다이가 밀림 — 중간 rev B 계산 1.36 μm @ 50 N [계산], 하중 비례
    const shift = 1.36 * (this.peakFCur || 0) / 50;
    const comp = this.cfg.globalAlign ? 1.36 * (this.tacking() ? this.r.F_tack : this.r.F) / 50 : 0;   // v3: 레시피 하중으로 사전 보정
    this.absCur = this.absCur || [0, 0];
    this.absCur = [this.absCur[0] + shift - comp, this.absCur[1]];
    this.joints.push({
      layer: this.k + 1, T: this.Ti, h: this.h_cap, tal: this.talCur || 0, remelt: this.remelt, imc: this.imc,
      molten: false, wasMolten: false, peakT: this.peakTiCur || this.Ti, abs: (this.absCur || [0, 0]).slice(),
      talBeforeGang: this.talCur || 0,
    });
    this.absPrev = (this.absCur || [0, 0]).slice();
  };
  Machine.prototype.nextLayer = function () {
    this.k++; this.layerT = 0;
    // 새 다이는 트레이(상온)에서 온다. 계면 노드 = 새 다이 + 그 아래 범프
    this.Ti = P.T_AMB; this.Ti_est = P.T_AMB; this.h_cap = P.CAP_H0_UM; this.imc = P.IMC_X0; this.remelt = 0; this.wasMolten = false;
    this.talCur = 0; this.peakTiCur = 0; this.peakFCur = 0; this.tal_est = 0;
    this.contact = false; this.meltDetected = false; this.gapHold = false; this.zMelt = null; this.zMeltRef = null; this.collapseEst = null;
    this.vacuum = false; this.dieOnTool = false; this.dieBonded = false; this.diePresent = true; this.pickRetry = 0; this.hadDie = false;
    this.F_sp = 0; this.integF = 0; this.integT = 0; this.T_sp = Math.min(this.T_sp, this.Th_meas || 25); this.Tsp_prev = this.T_sp;
    this.offset = [4.0 + 2 * this.rng.n(), -3.0 + 2 * this.rng.n()]; this.angle = 0.7 + 0.2 * this.rng.n(); this.alignErr = null; this.absCur = null;
    this.Jest = this.joints.map(j => j.T);
    this.go('PICKUP', `${this.k + 1}/${this.N}층 다이 픽업`);
  };

  Machine.prototype.resetRun = function () {
    const keep = { io: this.io, faults: this.faults, events: this.events, alarms: this.alarms };
    const m = new Machine(this.r, this.cfg, this.seed + 1);
    Object.assign(this, m, keep); this.state = 'READY'; this.idle = true;
  };

  // ================================================================== 1 스텝
  Machine.prototype.step = function () {
    if (this.state === 'READY' && this.idle) return;
    this.t += DT; this.elapsed += DT; this.layerT += DT;
    this.sense();
    this.ctrl();
    if (this.cfg.thermalFF || this.cfg.talHold || this.cfg.safety || this.cfg.bondHeight) this.observer();
    this.supervise();
    if (this.state === 'FAULT' || this.state === 'DONE' || this.state === 'PAUSE') this.heater = 0;
    this.plant();
    if (Math.round(this.t * 1000) % 10 === 0) this.record();
    if ((this.state === 'DONE' || this.state === 'FAULT') && !this.result) this.evaluate();
  };

  Machine.prototype.record = function () {
    const hasDie = this.dieOnTool || (this.dieBonded && this.joints.length === this.k);
    this.log.push([+this.t.toFixed(2), this.state, +this.Th.toFixed(2), Number.isNaN(this.Th_meas) ? null : +this.Th_meas.toFixed(2), hasDie ? +this.Ti.toFixed(2) : null,
      hasDie ? +this.Ti_est.toFixed(2) : null, +this.T_sp.toFixed(1), +this.P_actual.toFixed(1), +this.F.toFixed(3), +this.F_meas.toFixed(3), +this.F_sp.toFixed(2),
      +this.zt.toFixed(5), +this.zTool.toFixed(5), +this.h_cap.toFixed(3), +this.x.toFixed(2), +this.optics.toFixed(1), this.vacuum ? 1 : 0,
      this.k + 1, this.joints.length ? +Math.max(...this.joints.map(j => j.T)).toFixed(2) : null, +this.chuckT.toFixed(1)]);
  };
  Machine.LOG_COLS = ['time_s', 'state', 'heater_true_C', 'heater_meas_C', 'iface_true_C', 'iface_est_C', 'T_sp_C', 'heater_W', 'force_true_N', 'force_meas_N',
    'force_sp_N', 'z_cmd_mm', 'tool_z_mm', 'cap_height_um', 'carriage_x_mm', 'optics_x_mm', 'vacuum', 'layer', 'lower_joint_max_C', 'chuck_C'];

  // ================================================================== 판정 (강의 불량 유형과 연결)
  Machine.prototype.evaluate = function () {
    const r = this.r, cfg = this.cfg;
    const collapse = (P.CAP_H0_UM - this.h_cap) / P.CAP_H0_UM;
    // 열팽창 정렬 오차: 다이 가장자리 범프의 기판 대비 상대 변위 (용융 시점 온도 기준)
    const dSub = r.chuck_T - P.T_AMB, dDie = Math.max(0, this.peak.Ti - P.T_AMB);
    let edge = (P.DIE_MM / 2) * 1000 * (P.CTE_SUB * dSub - P.CTE_DIE * dDie);   // μm
    if (cfg.pitchComp) edge -= (P.DIE_MM / 2) * 1000 * (P.CTE_SUB * (150 - P.T_AMB) - P.CTE_DIE * (265 - P.T_AMB)); // 기준 조건으로 피치 사전 보정
    this.edgeMis = edge;
    const pMax = this.peak.F_premelt / P.BUMP_AREA;
    const defects = [];
    const wetted = this.peak.Ti >= P.T_MELT + 20 && this.tal >= 2.0;
    const reached = this.dieBonded || ['COOL', 'RELEASE', 'DONE'].includes(this.state) || this.meltSeen;
    if (!this.diePresentOnBond && this.state === 'DONE' && !this.dieBonded) defects.push(['NO_DIE', '다이 없음 — 흡착 실패를 감지하지 못하고 공정 진행']);
    if (reached && !wetted) defects.push(['NON_WET', '미접합/콜드 조인트 — 계면 최고 ' + this.peak.Ti.toFixed(0) + ' °C, TAL ' + this.tal.toFixed(1) + ' s']);
    if (wetted && collapse > 0.85) defects.push(['BRIDGE', '과붕괴 → 솔더 브리지(단락) 위험 — 붕괴율 ' + (collapse * 100).toFixed(0) + '%']);
    if (wetted && collapse < 0.15) defects.push(['OPEN', '붕괴 부족 → 오픈(비접촉) 위험 — 붕괴율 ' + (collapse * 100).toFixed(0) + '%']);
    if (this.peak.Ti > 320) defects.push(['OVERHEAT', '과열 → IMC 과성장·기판 손상 위험 — 계면 최고 ' + this.peak.Ti.toFixed(0) + ' °C']);
    if (pMax > 150) defects.push(['CRACK', '용융 전 범프 압력 ' + pMax.toFixed(0) + ' MPa > 150 → 다이/패드 크랙 위험']);
    if (this.alignErr != null && this.alignErr >= 1.0) defects.push(['MISALIGN', '정렬 잔차 ' + this.alignErr.toFixed(2) + ' μm ≥ 1']);
    if (Math.abs(edge) > 0.25 * P.BUMP_D_UM) defects.push(['CTE_SHIFT', 'CTE 불일치 가장자리 어긋남 ' + edge.toFixed(1) + ' μm > 범프 지름의 25%']);
    // 적층: 접합부별 판정 (강의 불량 유형: 미접합·브리지·오픈·IMC 과성장·정렬)
    let stack = null;
    if (this.N > 1) {
      defects.length = 0;
      if (this.alignErr != null && this.alignErr >= 1.0 && !this.joints.length) defects.push(['MISALIGN', '정렬 잔차 ≥ 1 μm']);
      stack = this.joints.map(j => {
        const col = (P.CAP_H0_UM - j.h) / P.CAP_H0_UM, absE = Math.hypot(j.abs[0], j.abs[1]);
        const d = [];
        const wet = j.peakT >= P.T_MELT + 20 && j.tal >= 2.0;
        if (!wet) d.push('NON_WET');
        if (wet && col > 0.85) d.push('BRIDGE');
        if (wet && col < 0.15) d.push('OPEN');
        if (j.imc > P.IMC_LIMIT) d.push('IMC');
        if (absE > P.ALIGN_ABS_LIMIT) d.push('MISALIGN');
        return { layer: j.layer, collapse: col, cap_um: j.h, tal: j.tal, remelt: j.remelt, imc_um: j.imc, peakT: j.peakT, abs_um: absE, defects: d };
      });
      const KR = { NON_WET: '미접합', BRIDGE: '브리지', OPEN: '오픈', IMC: 'IMC 과성장', MISALIGN: '정렬 초과' };
      for (const s of stack) for (const d of s.defects) defects.push([d, `${s.layer}층 접합부: ${KR[d]}`]);
      if (this.state === 'DONE' && stack.length < this.N) defects.push(['INCOMPLETE', '적층 미완료']);
    }
    const ok = this.state === 'DONE' && defects.length === 0;
    this.result = {
      stack, layers: this.N, mode: this.N > 1 ? this.r.stackMode : 'single',
      verdict: this.state === 'FAULT' ? '중단' : ok ? '양호(모의)' : '불량 위험(모의)',
      state: this.state, defects, collapse, cap_um: this.h_cap, T_iface_max: this.peak.Ti, T_heater_max: this.peak.Th, TAL_s: this.tal,
      F_max: this.peak.F, F_contact_peak: this.peak.F_contact, p_premelt_MPa: pMax, align_um: this.alignErr, edge_um: edge, time_s: this.t,
      alarms: this.alarms.map(a => a.code), falseContact: this.falseContact,
    };
    return this.result;
  };

  // 다이가 실제로 붙어 있는 상태로 본딩에 들어갔는지 (v2 흡착 미확인 버그 판정용)
  Object.defineProperty(Machine.prototype, 'diePresentOnBond', { get() { return this.hadDie || this.dieOnTool || this.dieBonded; } });

  // ================================================================== 헬퍼
  function run(recipe, cfg, seed, opts) {
    const m = new Machine(recipe, cfg, seed);
    const maxT = (opts && opts.maxT) || 420;
    const hook = opts && opts.hook;
    while (!m.result && m.t < maxT) { if (hook) hook(m); m.step(); }
    if (!m.result) m.evaluate();
    return m;
  }

  STATES_KR.GANG = '일괄 리플로우';
  const API = { P, DT, Machine, run, STATES_KR, ALARMS, DEFAULT_RECIPE, CFG_V2, CFG_V3, CFG_INFO };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  else root.TCB = API;
})(typeof self !== 'undefined' ? self : this);
