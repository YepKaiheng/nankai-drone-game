# 课程源码与测试

对应提交包里的 `课程资料/源码与测试`，保留完整可运行结构。它不是纯 C++ 工程：真正手写的仿真核心是 C++，浏览器界面和桌面壳仍是 JavaScript。

## 目录

| 路径 | 作用 |
| --- | --- |
| `source-and-tests/cpp/sim_core.cpp` | C++ 仿真核心：几何、可达性、中转、装卸、运动、需求、事件、爆仓、计分 |
| `source-and-tests/cpp/build_wasm.py` | 用 Emscripten 重新编译 `wasm/nankai_core.js` |
| `source-and-tests/wasm/nankai_core.js` | Emscripten 生成的 JS/WASM 桥接产物，不手改 |
| `source-and-tests/index.html` | 浏览器界面：Canvas 渲染、交互、存档、商店与档案 |
| `source-and-tests/tests/test_core.js` | 14 项 C++ 核心自动测试 |
| `source-and-tests/desktop/` | Electron 桌面壳 |
| `source-and-tests/doc/img/` | 文档与 PPT 使用的游戏截图 |

## 运行

在 `source-and-tests` 目录：

```bash
npm test          # 14 项 C++ 核心测试
npm run dev -- --port 7100
# 浏览器打开 http://localhost:7100/
```

重新编译 WASM（只有改 C++ 时才需要）：

```bash
python cpp/build_wasm.py --emcc <emcc路径>
```

## 说明

- `wasm/nankai_core.js` 是构建产物，但移除后游戏无法运行，因此随源码保留。
- 14 项测试覆盖：几何 4、网络 2、运动 2、事件 2、计分与规则 4。
- 自动化测试只覆盖 C++ 核心，不替代完整 UI 试玩与目标机桌面版实测。
