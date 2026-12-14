const assert = require('node:assert/strict');
const NankaiCore = require('../wasm/nankai_core.js');

function point(x, y, name) { return {x, y, ...(name ? {name} : {})}; }
function station(id, type, x = 0, y = 0, name = `站${id}`) {
  return {id, type, x, y, name, active: true, hub: false, q: [], over: 0, role: ''};
}
function route(stations, drones = [{}]) {
  return {stations, drones, loop: false, layer: 0, color: '#000', transfers: new Map()};
}
function close(actual, expected, eps = 1e-8) {
  assert.ok(Math.abs(actual - expected) <= eps, `${actual} != ${expected}`);
}

(async () => {
  const Core = await NankaiCore();
  let passed = 0;
  function test(name, fn) { fn(); passed++; console.log(`PASS ${name}`); }

  globalThis.arrive = () => {};
  globalThis.assignAircraft = () => {};
  globalThis.postOrder = () => {};
  globalThis.renderBG = () => {};
  globalThis.toast = () => {};
  globalThis.openReward = () => {};
  globalThis.announceIncident = () => {};
  globalThis.updateHUD = () => {};
  globalThis.campusPeriod = () => ({rate: 1, extra: {}});

  test('Liang-Barsky 线段矩形穿行长度', () => {
    close(Core.segInsideRectLen(point(0, 0), point(10, 0), {x: 2, y: -1, w: 6, h: 2}), 6);
  });

  test('点到线段距离', () => {
    close(Core.ptSegDist(point(5, 5), point(0, 0), point(10, 0)), 5);
  });

  test('低空禁飞与高空永久楼宇绕行的差异', () => {
    const S = {incident: null};
    const nofly = [{x: 4, y: -1, w: 2, h: 2, name: '测试楼'}];
    const hit = Core.segHitsNoFly(point(0, 0), point(10, 0), 0, S, nofly, []);
    assert.equal(hit.name, '测试楼');
    assert.equal(Core.segHitsNoFly(point(0, 0), point(10, 0), 1, S, nofly, []), null);
  });

  test('临时禁飞区同时约束低空和高空', () => {
    const area = {x: 4, y: -1, w: 2, h: 2, name: '临时区'};
    const S = {incident: {live: true, kind: 0, area}};
    const hit = Core.segHitsNoFly(point(0, 0), point(10, 0), 1, S, [], []);
    assert.equal(hit.name, '临时区');
  });

  test('两条共站航线的可达性与中转次数', () => {
    const A = station(0, 0), B = station(1, 1), C = station(2, 2);
    const r1 = route([A, B]), r2 = route([B, C]);
    const S = {routes: [r1, r2]};
    Core.recomputeReach(S, 'free');
    assert.equal(r1.transfers.get(0), 0);
    assert.equal(r1.transfers.get(2), 1);
    assert.equal(r2.transfers.get(0), 1);
    assert.equal(r2.transfers.get(2), 0);
  });

  test('真实积分公式：底分、时长、航线、站点与午班奖励', () => {
    const S = {
      score: 10, time: 125, routes: [{}, {}],
      stations: [station(0, 0), station(1, 1), station(2, 2), station(3, 3), station(4, 4)],
    };
    const pay = Core.payoutParts(S, 'lunch');
    assert.equal(pay.minutes, 2);
    assert.equal(pay.total, 20 + 10 * 4 + 2 * 6 + 2 * 8 + 5 * 3 + 30);
  });

  test('容量与吊舱规则', () => {
    const st = station(0, 0); st.hub = true;
    assert.equal(Core.stationCapacity(st), 17);
    assert.equal(Core.droneCapacity({spec: {cap: 8}, pods: 2}), 14);
    const other = station(1, 2);
    const demand = {missed: 0};
    st.q = Array(17).fill(0);
    Core.postOrder(demand, 'lunch', st, [st, other]);
    assert.equal(demand.missed, 1);
    assert.equal(st.q.length, 17);
    st.q = [];
    Core.postOrder(demand, 'free', st, [st, other]);
    assert.deepEqual(st.q, [2]);
  });

  test('无人机梯形速度曲线的加速更新', () => {
    const S = {time: 0, boostUntil: 0, incident: null, score: 0};
    const r = route([point(0, 0), point(100, 0)]);
    const d = {seg: 0, dir: 1, t: 0, v: 0, dwell: 0, job: null, cargo: [], order: null, pods: 0, spec: {vmax: 85, cap: 8}};
    Core.updateDrone(S, 'free', r, d, 0.1, []);
    close(d.v, 13);
    close(d.t, 0.013);
  });

  test('到站直送增加送达数并生成反馈粒子', () => {
    const B = station(1, 2);
    const r = route([B]);
    r.transfers = new Map([[2, 0]]);
    const d = {
      cargo: [2], order: null, pods: 0, spec: {cap: 8}, dwell: 0,
      job: {station: B, elapsed: 0, nextItem: 0, clearAt: 1, transferred: new Set(), handled: 0, lastKind: '', lastType: null, lastAt: -10},
    };
    const S = {routes: [r], score: 0, time: 0, boostUntil: 0, incident: null};
    const particles = [];
    Core.updateDrone(S, 'free', r, d, 0.01, particles);
    assert.equal(S.score, 1);
    assert.equal(d.job.lastKind, '卸货');
    assert.equal(d.cargo.length, 0);
    assert.equal(particles.length, 1);
  });

  test('共站中转：更优线路可用时卸下包裹', () => {
    const A = station(0, 0), B = station(1, 1), C = station(2, 2);
    const r1 = route([A, B]), r2 = route([B, C]);
    r1.transfers = new Map([[0, 0], [1, 0], [2, 1]]);
    r2.transfers = new Map([[1, 0], [2, 0], [0, 1]]);
    const d = {
      cargo: [2], order: null, pods: 0, spec: {cap: 8}, dwell: 0,
      job: {station: B, elapsed: 0, nextItem: 0, clearAt: 1, transferred: new Set(), handled: 0, lastKind: '', lastType: null, lastAt: -10},
    };
    const S = {routes: [r1, r2], score: 0, time: 0, boostUntil: 0, incident: null};
    Core.updateDrone(S, 'free', r1, d, 0.01, []);
    assert.equal(S.score, 0);
    assert.equal(d.cargo.length, 0);
    assert.deepEqual(B.q, [2]);
  });

  test('自由班连续满仓 35 秒结束，午班不触发', () => {
    let ended = '';
    globalThis.gameOver = message => { ended = message; };
    const st = station(0, 0); st.q = Array(9).fill(1); st.over = 34.8;
    const S = {stations: [st]};
    Core.overloadLogic(S, 'free', 0.3);
    assert.ok(ended.includes('满仓'));
    ended = '';
    st.over = 34.8;
    Core.overloadLogic(S, 'lunch', 0.3);
    assert.equal(ended, '');
  });

  test('午班里程碑奖励阈值推进', () => {
    let opened = 0;
    globalThis.openReward = () => { opened++; };
    const S = {phase: 'run', pending: null, score: 15, nextMilestone: 15, lastMilestone: 0, rewardCount: 0};
    Core.rewardLogic(S, 'lunch');
    assert.equal(opened, 1);
    assert.equal(S.lastMilestone, 15);
    assert.equal(S.nextMilestone, 35);
    assert.equal(S.rewardCount, 1);
  });

  test('自由班事件提前 12 秒预告并按时生效', () => {
    const notices = [];
    let announced = 0;
    globalThis.toast = message => notices.push(message);
    globalThis.announceIncident = () => { announced++; };
    const st = station(0, 0, 100, 100, '测试食堂');
    const S = {time: 38, incident: null, incidentNumber: 0, stations: [st], routes: [], fleet: []};
    Core.tickShift(S, 'free');
    assert.ok(S.incident);
    assert.equal(S.incident.live, false);
    assert.equal(notices.length, 1);
    S.time = 50;
    Core.tickShift(S, 'free');
    assert.equal(S.incident.live, true);
    assert.equal(announced, 1);
  });

  test('随机开局数量及食堂、公寓、教学保底', () => {
    const names = ['一食堂', '二食堂', '学者公寓', '西区公寓', '主教学楼', '第二主教学楼', '体育场', '图书馆', '校医院', '办公楼'];
    const stations = names.map((name, id) => station(id, id % 5, 0, 0, name));
    const S = {stations};
    Core.randomizeOpening(S, 'free');
    const active = stations.filter(s => s.active);
    assert.equal(active.length, 5);
    assert.ok(active.some(s => s.role === 'dining'));
    assert.ok(active.some(s => s.role === 'housing'));
    assert.ok(active.some(s => s.role === 'teaching'));
  });

  console.log(`\n${passed} 项 C++ 核心测试全部通过。`);
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
