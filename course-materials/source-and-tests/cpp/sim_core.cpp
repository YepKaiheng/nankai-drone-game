// 南开空运 · 八里台 — C++ 仿真核心
// 通过 Emscripten Embind 与现有 Canvas 界面共享 JavaScript 状态对象。
// 几何、可达性、装卸、运动、需求、事件、爆仓与计分均在此实现。

#include <emscripten/bind.h>
#include <algorithm>
#include <cmath>
#include <limits>
#include <string>
#include <unordered_map>
#include <vector>

using namespace emscripten;

namespace {

constexpr double INF = std::numeric_limits<double>::infinity();
constexpr double ACC = 130.0;
constexpr double ITEM_TIME = 0.48;
constexpr double CLEAR_PAD = 0.55;
constexpr double OVERLOAD_TIME = 35.0;
constexpr int QUEUE_CAP = 9;
constexpr int HIGH_AIR = 1;
constexpr int HIGH_ROUTE_LIMIT = 2;

bool present(val v) { return !v.isNull() && !v.isUndefined(); }
int len(val a) { return a["length"].as<int>(); }
double num(val o, const char* key) { return o[key].as<double>(); }
int integer(val o, const char* key) { return o[key].as<int>(); }
std::string text(val o, const char* key) { return o[key].as<std::string>(); }
val jsText(const std::string& value) { return val::u8string(value.c_str()); }
val jsText(const char* value) { return val::u8string(value); }
bool same(val a, val b) {
  return val::global("Object").call<bool>("is", a, b);
}
double random01() { return val::global("Math").call<double>("random"); }

val arrayFrom(const std::vector<val>& items) {
  val out = val::array();
  for (const auto& item : items) out.call<void>("push", item);
  return out;
}

val chooseOne(val items) {
  const int n = len(items);
  if (!n) return val::undefined();
  return items[static_cast<int>(random01() * n)];
}

int addressOf(val st, const std::string& shift) {
  return shift == "lunch" ? integer(st, "id") : integer(st, "type");
}

// 生成一件订单：午班按站点 id 寻址，自由班按目的地类型寻址。
int stationCapacity(val st);
double dist(val a, val b);

void postOrder(val S, const std::string& shift, val st, val active) {
  std::vector<val> others;
  for (int i = 0; i < len(active); ++i) {
    if (addressOf(active[i], shift) != addressOf(st, shift)) others.push_back(active[i]);
  }
  if (others.empty()) return;
  if (shift == "lunch" && len(st["q"]) >= stationCapacity(st)) {
    S.set("missed", integer(S, "missed") + 1);
    return;
  }
  if (shift == "lunch" && random01() < 0.45) {
    std::sort(others.begin(), others.end(), [&](val a, val b) {
      return dist(st, a) < dist(st, b);
    });
    if (others.size() > 3) others.resize(3);
  }
  val destination = chooseOne(arrayFrom(others));
  st["q"].call<void>("push", addressOf(destination, shift));
}

double dist(val a, val b) {
  return std::hypot(num(a, "x") - num(b, "x"), num(a, "y") - num(b, "y"));
}

double ptSegDist(val p, val a, val b) {
  const double dx = num(b, "x") - num(a, "x");
  const double dy = num(b, "y") - num(a, "y");
  const double l2 = dx * dx + dy * dy;
  double t = l2 ? ((num(p, "x") - num(a, "x")) * dx +
                   (num(p, "y") - num(a, "y")) * dy) / l2 : 0.0;
  t = std::max(0.0, std::min(1.0, t));
  return std::hypot(num(p, "x") - (num(a, "x") + t * dx),
                    num(p, "y") - (num(a, "y") + t * dy));
}

// Liang–Barsky 参数化裁剪：返回线段位于矩形内部的长度。
double segInsideRectLen(val p, val q, val r) {
  const double dx = num(q, "x") - num(p, "x");
  const double dy = num(q, "y") - num(p, "y");
  double t0 = 0.0, t1 = 1.0;
  const double slabs[4][2] = {
    {-dx, num(p, "x") - num(r, "x")},
    { dx, num(r, "x") + num(r, "w") - num(p, "x")},
    {-dy, num(p, "y") - num(r, "y")},
    { dy, num(r, "y") + num(r, "h") - num(p, "y")}
  };
  for (const auto& slab : slabs) {
    const double pq = slab[0], qq = slab[1];
    if (pq == 0.0) {
      if (qq < 0.0) return 0.0;
      continue;
    }
    const double t = qq / pq;
    if (pq < 0.0) {
      if (t > t1) return 0.0;
      if (t > t0) t0 = t;
    } else {
      if (t < t0) return 0.0;
      if (t < t1) t1 = t;
    }
  }
  if (t1 <= t0) return 0.0;
  return (t1 - t0) * std::hypot(dx, dy);
}

val temporaryBlock(val S, val a, val b) {
  val e = S["incident"];
  if (present(e) && e["live"].as<bool>() && integer(e, "kind") == 0 &&
      segInsideRectLen(a, b, e["area"]) > 0.0) return e["area"];
  return val::null();
}

val segHitsNoFly(val p, val q, int layer, val S,
                 val nofly, val stationDefs) {
  val restriction = temporaryBlock(S, p, q);
  if (present(restriction)) return restriction;
  if (layer == HIGH_AIR) return val::null();
  const double length = dist(p, q);
  if (length == 0.0) return val::null();
  const double depth = std::min(3.0, length * 0.1);
  for (int i = 0; i < len(nofly); ++i) {
    val r = nofly[i];
    bool skip = false;
    val endpoints = val::array();
    endpoints.call<void>("push", p);
    endpoints.call<void>("push", q);
    for (int k = 0; k < 2; ++k) {
      val endpoint = endpoints[k];
      if (present(endpoint["name"]) && text(endpoint, "name") == text(r, "name")) skip = true;
      for (int j = 0; j < len(stationDefs) && !skip; ++j) {
        val st = stationDefs[j];
        if (text(st, "name") == text(r, "name") &&
            num(st, "x") == num(endpoint, "x") && num(st, "y") == num(endpoint, "y")) {
          skip = true;
        }
      }
    }
    if (skip) continue;
    if (num(r, "w") <= 0.0 || num(r, "h") <= 0.0) continue;
    if (segInsideRectLen(p, q, r) > depth) return r;
  }
  return val::null();
}

void recomputeReach(val S, const std::string& shift) {
  val routes = S["routes"];
  const int n = len(routes);
  std::vector<std::unordered_map<int, int>> costs(n);
  for (int i = 0; i < n; ++i) {
    val route = routes[i];
    if (len(route["drones"]) == 0) continue;
    val stations = route["stations"];
    for (int j = 0; j < len(stations); ++j) costs[i][addressOf(stations[j], shift)] = 0;
  }
  for (int pass = 1; pass < n; ++pass) {
    bool changed = false;
    for (int i = 0; i < n; ++i) {
      for (int j = 0; j < n; ++j) {
        if (i == j || len(routes[i]["drones"]) == 0 || len(routes[j]["drones"]) == 0) continue;
        bool shared = false;
        val a = routes[i]["stations"], b = routes[j]["stations"];
        for (int x = 0; x < len(a) && !shared; ++x) {
          for (int y = 0; y < len(b); ++y) {
            if (same(a[x], b[y])) { shared = true; break; }
          }
        }
        if (!shared) continue;
        for (const auto& [to, cost] : costs[j]) {
          const auto it = costs[i].find(to);
          if (it == costs[i].end() || cost + 1 < it->second) {
            costs[i][to] = cost + 1;
            changed = true;
          }
        }
      }
    }
    if (!changed) break;
  }
  for (int i = 0; i < n; ++i) {
    val map = val::global("Map").new_();
    for (const auto& [to, cost] : costs[i]) map.call<void>("set", to, cost);
    routes[i].set("transfers", map);
  }
}

int stationCapacity(val st) {
  return QUEUE_CAP + (st["hub"].as<bool>() ? 8 : 0);
}

int droneCapacity(val drone) {
  const int pods = present(drone["pods"]) ? integer(drone, "pods") : 0;
  return integer(drone["spec"], "cap") + pods * 3;
}

std::string routeLimitReason(val S, int layer) {
  if (layer < 0 || layer > HIGH_AIR || layer >= integer(S, "layersUnlocked")) return "高空尚未解锁";
  if (len(S["routes"]) >= integer(S, "routesAllowed")) return "航线许可已用完，可延伸已有线路";
  if (layer == HIGH_AIR) {
    int highCount = 0;
    val routes = S["routes"];
    for (int i = 0; i < len(routes); ++i) if (integer(routes[i], "layer") == HIGH_AIR) ++highCount;
    if (highCount >= HIGH_ROUTE_LIMIT) return "高空两条航线已满，可切换低空或延伸已有线路";
  }
  return "";
}

double repairLeft(val S, val drone) {
  val e = S["incident"];
  if (present(e) && e["live"].as<bool>() && integer(e, "kind") == 2 && same(e["aircraft"], drone)) {
    return std::max(0.0, num(e, "end") - num(S, "time"));
  }
  return 0.0;
}

double transferCost(val route, int to) {
  val transfers = route["transfers"];
  if (!present(transfers)) return INF;
  val cost = transfers.call<val>("get", to);
  return cost.isUndefined() ? INF : cost.as<double>();
}

val serviceOptions(val S, const std::string& shift, val route, val drone) {
  val job = drone["job"], st = job["station"];
  std::vector<val> links;
  val routes = S["routes"];
  for (int i = 0; i < len(routes); ++i) {
    val other = routes[i];
    if (same(other, route) || len(other["drones"]) == 0) continue;
    bool shared = false;
    val stations = other["stations"];
    for (int j = 0; j < len(stations); ++j) if (same(stations[j], st)) { shared = true; break; }
    if (shared) links.push_back(other);
  }
  auto better = [&](int to) {
    const double current = transferCost(route, to);
    for (const auto& link : links) if (transferCost(link, to) < current) return true;
    return false;
  };
  val cargo = drone["cargo"];
  const bool hasOrder = present(drone["order"]);
  for (int i = 0; i < len(cargo); ++i) {
    const int to = cargo[i].as<int>();
    const bool direct = to == addressOf(st, shift);
    const double cost = transferCost(route, to);
    if (direct || hasOrder || !std::isfinite(cost) || better(to)) {
      val work = val::object();
      work.set("kind", jsText(direct ? "卸货" : "中转"));
      work.set("index", i);
      return work;
    }
  }
  if (hasOrder || len(cargo) >= droneCapacity(drone)) return val::null();
  int index = -1;
  double best = INF;
  val queue = st["q"];
  for (int i = 0; i < len(queue); ++i) {
    const int to = queue[i].as<int>();
    const double cost = transferCost(route, to);
    if (to != addressOf(st, shift) && !job["transferred"].call<bool>("has", to) &&
        cost < best && !better(to)) {
      index = i;
      best = cost;
    }
  }
  if (index < 0) return val::null();
  val work = val::object();
  work.set("kind", jsText("装货"));
  work.set("index", index);
  return work;
}

void handleStop(val S, const std::string& shift, val route,
                val drone, double dt, val particles) {
  val job = drone["job"], st = job["station"];
  job.set("elapsed", num(job, "elapsed") + dt);
  if (num(job, "elapsed") + 1e-7 >= num(job, "nextItem")) {
    val work = serviceOptions(S, shift, route, drone);
    if (present(work)) {
      const std::string kind = text(work, "kind");
      const int index = integer(work, "index");
      int type;
      if (kind == "装货") {
        type = st["q"].call<val>("splice", index, 1)[0].as<int>();
        drone["cargo"].call<void>("push", type);
      } else {
        type = drone["cargo"].call<val>("splice", index, 1)[0].as<int>();
        if (kind == "卸货") {
          S.set("score", integer(S, "score") + 1);
          val particle = val::object();
          particle.set("x", num(st, "x"));
          particle.set("y", num(st, "y") - 12.0);
          particle.set("vx", 0.0);
          particle.set("vy", -30.0);
          particle.set("life", 0.6);
          particle.set("max", 0.6);
          particle.set("color", route["color"]);
          particle.set("r", 3.0);
          particles.call<void>("push", particle);
        } else {
          st["q"].call<void>("push", type);
          job["transferred"].call<void>("add", type);
        }
      }
      job.set("handled", integer(job, "handled") + 1);
      const std::string previousKind = text(job, "lastKind");
      const int previousBatch = present(job["batchCount"]) ? integer(job, "batchCount") : 0;
      job.set("batchCount", previousKind == kind ? previousBatch + 1 : 1);
      job.set("lastKind", jsText(kind));
      job.set("lastType", type);
      job.set("lastAt", num(job, "elapsed"));
      const double itemTime = ITEM_TIME * (st["hub"].as<bool>() ? 0.85 : 1.0);
      job.set("nextItem", num(job, "elapsed") + itemTime);
      job.set("clearAt", std::max(num(job, "clearAt"), num(job, "elapsed") + CLEAR_PAD));
    }
  }
  drone.set("dwell", std::max(0.0, num(job, "clearAt") - num(job, "elapsed")));
  if (num(drone, "dwell") <= 1e-7) {
    drone.set("dwell", 0.0);
    drone.set("job", val::null());
    if (present(drone["order"]) && len(drone["cargo"]) == 0) {
      val::global("assignAircraft")(drone, drone["order"]["target"]);
    }
  }
}

void updateDrone(val S, const std::string& shift, val route,
                 val drone, double dt, val particles) {
  if (repairLeft(S, drone) > 0.0) return;
  if (present(drone["job"])) {
    handleStop(S, shift, route, drone, dt, particles);
    return;
  }
  if (num(drone, "dwell") > 0.0) {
    drone.set("dwell", std::max(0.0, num(drone, "dwell") - dt));
    return;
  }
  val points = route["stations"];
  const int n = len(points);
  int bIndex = integer(drone, "seg") + integer(drone, "dir");
  if (route["loop"].as<bool>()) bIndex = (bIndex + n) % n;
  val a = points[integer(drone, "seg")], b = points[bIndex];
  if (present(temporaryBlock(S, a, b))) return;
  const double length = std::max(1.0, dist(a, b));
  const double remain = (1.0 - num(drone, "t")) * length;
  const double velocity = num(drone, "v");
  const double decelDist = velocity * velocity / (2.0 * ACC);
  const double vmax = num(drone["spec"], "vmax") * (num(S, "boostUntil") > num(S, "time") ? 1.6 : 1.0);
  if (remain <= decelDist + 3.0) {
    drone.set("v", std::max(14.0, velocity - ACC * dt));
  } else if (velocity < vmax) {
    drone.set("v", std::min(vmax, velocity + ACC * dt));
  }
  drone.set("t", num(drone, "t") + num(drone, "v") * dt / length);
  if (num(drone, "t") >= 1.0) {
    drone.set("t", 0.0);
    drone.set("v", 0.0);
    int node = integer(drone, "seg") + integer(drone, "dir");
    if (route["loop"].as<bool>()) node = (node + n) % n;
    if (route["loop"].as<bool>()) {
      drone.set("seg", node);
    } else if (node == n - 1) {
      drone.set("seg", node);
      drone.set("dir", -1);
    } else if (node == 0) {
      drone.set("seg", 0);
      drone.set("dir", 1);
    } else {
      drone.set("seg", node);
    }
    val::global("arrive")(route, drone);
  }
}

std::vector<val> activeStations(val S) {
  std::vector<val> active;
  val stations = S["stations"];
  for (int i = 0; i < len(stations); ++i) if (stations[i]["active"].as<bool>()) active.push_back(stations[i]);
  return active;
}

void spawnLogic(val S, const std::string& shift, double dt) {
  const auto active = activeStations(S);
  if (active.empty()) return;
  const double time = num(S, "time");
  const double target = shift == "lunch" ? 42.0 + std::min(16.0, time / 15.0)
                                         : 20.0 + std::min(13.0, time / 30.0);
  const double interval = active.size() * 60.0 / target;
  int nearFull = 0;
  for (auto st : active) if (len(st["q"]) >= stationCapacity(st) - 2) ++nearFull;
  const double brake = 1.0 + 0.30 * (static_cast<double>(nearFull) / active.size());
  val activeArray = arrayFrom(active);
  val period = shift == "free" ? val::global("campusPeriod")() : val::null();
  for (auto st : active) {
    double pace = 1.0;
    if (present(period)) {
      const std::string role = present(st["role"]) ? text(st, "role") : "";
      val extra = period["extra"][role.c_str()];
      pace = num(period, "rate") + (extra.isUndefined() ? 0.0 : extra.as<double>()) * interval / 60.0;
    }
    double spawnT;
    if (present(st["spawnT"])) spawnT = num(st, "spawnT");
    else spawnT = interval * (0.25 + 0.65 * random01());
    spawnT -= dt * pace / brake;
    st.set("spawnT", spawnT);
    if (spawnT <= 0.0) {
      postOrder(S, shift, st, activeArray);
      st.set("spawnT", interval * (0.7 + 0.6 * random01()));
    }
  }
}

void stationSpawnLogic(val S, const std::string& shift, double dt) {
  val inactive = val::array();
  val stations = S["stations"];
  for (int i = 0; i < len(stations); ++i) if (!stations[i]["active"].as<bool>()) inactive.call<void>("push", stations[i]);
  if (len(inactive) == 0) return;
  S.set("stationTimer", num(S, "stationTimer") - dt);
  if (num(S, "stationTimer") > 0.0) return;
  const double interval = std::max(28.0, 55.0 - num(S, "time") / 60.0);
  S.set("stationTimer", shift == "lunch" ? 9.0 : interval * (0.8 + 0.4 * random01()));
  val st = chooseOne(inactive);
  st.set("active", true);
  val::global("renderBG")();
  val::global("toast")(jsText(" 新站点开通：" + text(st, "name") + ""), jsText("good"));
}

void overloadLogic(val S, const std::string& shift, double dt) {
  if (shift == "lunch") return;
  val stations = S["stations"];
  for (int i = 0; i < len(stations); ++i) {
    val st = stations[i];
    if (!st["active"].as<bool>()) continue;
    if (len(st["q"]) >= stationCapacity(st)) {
      st.set("over", num(st, "over") + dt);
      if (num(st, "over") >= OVERLOAD_TIME) {
        val::global("gameOver")(jsText(text(st, "name") + " 站满仓太久，本班结束。"));
        return;
      }
    } else {
      st.set("over", std::max(0.0, num(st, "over") - dt * 2.0));
    }
  }
}

void rewardLogic(val S, const std::string& shift) {
  if (text(S, "phase") == "run" && !present(S["pending"]) && integer(S, "score") >= integer(S, "nextMilestone")) {
    const int rewardCount = integer(S, "rewardCount");
    S.set("lastMilestone", integer(S, "nextMilestone"));
    S.set("nextMilestone", integer(S, "nextMilestone") +
          (shift == "lunch" ? 20 + 5 * rewardCount : 40 + rewardCount * 10));
    S.set("rewardCount", rewardCount + 1);
    val::global("openReward")();
  }
}

val planIncident(val S) {
  const int index = integer(S, "incidentNumber");
  const int kind = index % 3;
  const double start = 50.0 + index * 60.0;
  const double lengths[3] = {24.0, 24.0, 30.0};
  const auto active = activeStations(S);
  std::vector<val> served;
  val routes = S["routes"];
  for (auto st : active) {
    bool found = false;
    for (int i = 0; i < len(routes) && !found; ++i) {
      if (len(routes[i]["drones"]) == 0) continue;
      val stations = routes[i]["stations"];
      for (int j = 0; j < len(stations); ++j) if (same(stations[j], st)) { found = true; break; }
    }
    if (found) served.push_back(st);
  }
  val stationPool = arrayFrom(kind == 0 && !served.empty() ? served : active);
  val station = chooseOne(stationPool);
  val working = val::array();
  val fleet = S["fleet"];
  for (int i = 0; i < len(fleet); ++i) if (present(fleet[i]["route"])) working.call<void>("push", fleet[i]);
  val aircraft = kind == 2 ? chooseOne(len(working) ? working : fleet) : val::null();
  val area = val::object();
  area.set("x", num(station, "x") - 42.0);
  area.set("y", num(station, "y") - 32.0);
  area.set("w", 84.0);
  area.set("h", 64.0);
  area.set("name", jsText(text(station, "name") + "临时禁飞区"));
  val incident = val::object();
  incident.set("kind", kind);
  incident.set("start", start);
  incident.set("end", start + lengths[kind]);
  incident.set("live", false);
  incident.set("station", station);
  incident.set("aircraft", aircraft);
  incident.set("area", area);
  incident.set("nextOrder", start);
  return incident;
}

void tickIncident(val S) {
  if (!present(S["incident"]) && num(S, "time") >= 50.0 + integer(S, "incidentNumber") * 60.0 - 12.0) {
    S.set("incident", planIncident(S));
    val e = S["incident"];
    const std::string eventNames[3] = {"禁飞", "爆单", "检修"};
    const std::string place = integer(e, "kind") == 2 ? text(e["aircraft"], "id") : text(e["station"], "name");
    val::global("toast")(jsText("12 秒后：" + place + " · " + eventNames[integer(e, "kind")]), jsText("warn"));
  }
  val e = S["incident"];
  if (!present(e)) return;
  if (num(S, "time") >= num(e, "end")) {
    const std::string eventNames[3] = {"禁飞", "爆单", "检修"};
    const std::string place = integer(e, "kind") == 2 ? text(e["aircraft"], "id") : text(e["station"], "name");
    val::global("toast")(val(place + " · " + eventNames[integer(e, "kind")] + "结束"), jsText("good"));
    S.set("incident", val::null());
    S.set("incidentNumber", integer(S, "incidentNumber") + 1);
    return;
  }
  if (num(S, "time") < num(e, "start")) return;
  if (!e["live"].as<bool>()) {
    e.set("live", true);
    val::global("announceIncident")(e);
  }
  if (integer(e, "kind") == 1 && num(S, "time") >= num(e, "nextOrder")) {
    val active = arrayFrom(activeStations(S));
    while (num(e, "nextOrder") <= num(S, "time") && num(e, "nextOrder") < num(e, "end")) {
      postOrder(S, "free", e["station"], active);
      e.set("nextOrder", num(e, "nextOrder") + 3.0);
    }
  }
}

double lunchInterval(val S) {
  const double time = num(S, "time");
  return time < 120.0 ? 3.8 : time < 240.0 ? 3.2 : 2.6;
}

void tickShift(val S, const std::string& shift) {
  if (shift == "free") {
    tickIncident(S);
    return;
  }
  if (num(S, "time") >= 360.0) {
    S.set("time", 360.0);
    val::global("gameOver")(jsText("每送达一件得 1 分。本班满仓未接 " + std::to_string(integer(S, "missed")) + " 单。"));
    val::global("document").call<val>("getElementById", jsText("goTitle")).set("textContent", jsText("午班得分　" + std::to_string(integer(S, "score"))));
    val::global("updateHUD")();
    return;
  }
  if (num(S, "time") < num(S, "nextPeakOrder")) return;
  if (num(S, "nextPeakOrder") == 45.0) {
    val::global("showEventCard")(1, jsText("午班配送高峰"), jsText("全校开放站点"), jsText("至收班"),
      jsText("各食堂开始集中出餐。先接通积压食堂与订单目的站，再把待命飞机派往繁忙航线。"));
  }
  val active = arrayFrom(activeStations(S));
  val kitchens = val::array();
  for (int i = 0; i < len(active); ++i) {
    if (text(active[i], "name").find("食堂") != std::string::npos) kitchens.call<void>("push", active[i]);
  }
  while (num(S, "nextPeakOrder") <= num(S, "time")) {
    val origin = chooseOne(kitchens);
    postOrder(S, "lunch", origin, active);
    postOrder(S, "lunch", origin, active);
    S.set("nextPeakOrder", num(S, "nextPeakOrder") + lunchInterval(S));
  }
}

val payoutParts(val S, const std::string& shift) {
  const int score = integer(S, "score");
  const int minutes = static_cast<int>(std::floor(num(S, "time") / 60.0));
  const int routes = len(S["routes"]);
  const int stations = static_cast<int>(activeStations(S).size());
  const int bonus = shift == "lunch" ? 30 : 0;
  val out = val::object();
  out.set("score", score);
  out.set("minutes", minutes);
  out.set("routes", routes);
  out.set("stations", stations);
  out.set("bonus", bonus);
  out.set("total", 20 + score * 4 + minutes * 6 + routes * 8 + stations * 3 + bonus);
  return out;
}

std::string stationRole(val st) {
  const std::string name = text(st, "name");
  if (name.find("食堂") != std::string::npos) return "dining";
  if (name == "学生活动中心") return "activity";
  if (name.find("体育馆") != std::string::npos) return "gym";
  if (name.find("公寓") != std::string::npos) return "housing";
  if (name.find("教学楼") != std::string::npos || name.find("学院") != std::string::npos) return "teaching";
  return "";
}

void randomizeOpening(val S, const std::string& mode) {
  const int targetCount = mode == "lunch" ? 10 : 5;
  val stations = S["stations"];
  for (int i = 0; i < len(stations); ++i) {
    stations[i].set("active", false);
    stations[i].set("role", stationRole(stations[i]));
  }
  const std::vector<std::string> roles = mode == "lunch"
      ? std::vector<std::string>{"dining", "housing"}
      : std::vector<std::string>{"dining", "housing", "teaching"};
  for (const auto& role : roles) {
    val pool = val::array();
    for (int i = 0; i < len(stations); ++i) {
      if (!stations[i]["active"].as<bool>() && text(stations[i], "role") == role) pool.call<void>("push", stations[i]);
    }
    if (len(pool)) chooseOne(pool).set("active", true);
  }
  while (static_cast<int>(activeStations(S).size()) < targetCount) {
    val pool = val::array();
    for (int i = 0; i < len(stations); ++i) if (!stations[i]["active"].as<bool>()) pool.call<void>("push", stations[i]);
    if (!len(pool)) break;
    chooseOne(pool).set("active", true);
  }
}

}  // namespace

EMSCRIPTEN_BINDINGS(nankai_sim_core) {
  function("dist", &dist);
  function("ptSegDist", &ptSegDist);
  function("segInsideRectLen", &segInsideRectLen);
  function("segHitsNoFly", &segHitsNoFly);
  function("temporaryBlock", &temporaryBlock);
  function("recomputeReach", &recomputeReach);
  function("stationCapacity", &stationCapacity);
  function("postOrder", &postOrder);
  function("droneCapacity", &droneCapacity);
  function("routeLimitReason", &routeLimitReason);
  function("repairLeft", &repairLeft);
  function("updateDrone", &updateDrone);
  function("spawnLogic", &spawnLogic);
  function("stationSpawnLogic", &stationSpawnLogic);
  function("overloadLogic", &overloadLogic);
  function("rewardLogic", &rewardLogic);
  function("tickShift", &tickShift);
  function("payoutParts", &payoutParts);
  function("randomizeOpening", &randomizeOpening);
}
