// 无头冒烟测试：桩掉 DOM/Canvas，加载游戏脚本并模拟跑帧
const fs = require("fs");
const html = fs.readFileSync("index.html", "utf8");
const code = html.match(/<script>([\s\S]*)<\/script>/)[1];

function makeCtx() {
  return new Proxy({}, {
    get: (t, p) => {
      if (p === "canvas") return {};
      return (...a) => ({ width: 10 });
    },
    set: () => true,
  });
}
const cache = {};
function elem() {
  const e = {
    classList: { add() {}, remove() {}, contains: () => false, toggle() {} },
    style: { setProperty() {} },
    dataset: {},
    children: [],
    addEventListener() {}, removeEventListener() {},
    querySelectorAll: () => [],
    querySelector: () => null,
    appendChild(c) { this.children.push(c); return c; },
    removeChild() {},
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 1280, height: 800 }),
    width: 1280, height: 800,
    getContext: () => makeCtx(),
    focus() {}, click() {},
    textContent: "", innerHTML: "",
  };
  Object.defineProperty(e, "onclick", { set() {}, get() {} });
  return e;
}
let rafCb = null;
const document = {
  getElementById: id => cache[id] || (cache[id] = elem()),
  createElement: t => { const e = elem(); return e; },
  addEventListener() {}, removeEventListener() {},
  querySelectorAll: () => [],
  querySelector: () => elem(),
  fonts: { ready: Promise.resolve() },
  hidden: false,
};
let __t = 0;
const sandbox = {
  document,
  performance: { now: () => __t },
  requestAnimationFrame: cb => { rafCb = cb; },
  cancelAnimationFrame() {},
  setInterval: () => 0, clearInterval() {},
  setTimeout: () => 0, clearTimeout() {},
  console, Math, Date, JSON, Promise, parseInt, parseFloat, isNaN, isFinite,
};
sandbox.window = sandbox;
for (const k of Object.keys(sandbox)) globalThis[k] = sandbox[k];

// "use strict" 剥离 + 同作用域 eval（测试代码拼进同一作用域，才能访问 const/let）
const full = code.replace(/"use strict";?/, "") + `
;(function smoke(){
  if (typeof newGame === "function") newGame();
  if (typeof S !== "undefined" && S.phase === "intro") { S.phase = "run"; S.paused = false; }
  let t = 0;
  for (let i = 0; i < 1200; i++) {
    t += 1000; __t = t;
    const cb = rafCb; rafCb = null;
    if (!cb) break;
    cb(t);
  }
  console.log("SMOKE OK — phase=" + S.phase + " t=" + (S.time/60).toFixed(1) + "min score=" + S.score +
    " stations=" + S.stations.filter(s=>s.active).length + " routes=" + S.routes.length +
    " drones=" + S.routes.reduce((a,r)=>a+r.drones.length,0));
})();
`;
eval(full);
