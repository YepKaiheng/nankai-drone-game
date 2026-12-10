# 桌面版（Electron）

## 运行
```bash
npm install
npm start
```

## 打包
```bash
npm run dist
```
产物在 `release/南开空运-八里台-1.0.0.exe`（portable 单文件）。

## 存档
Electron 的 `userData` 固定为：

```
%APPDATA%\NankaiDrone
```

包含 localStorage（积分、皮肤、荣誉、历史）。菜单“存档 → 打开存档文件夹”可直达。

## 结构
- `main.js`：窗口、菜单、外链、存档目录
- `app/`：游戏文件副本（index/preview/buy-test/fonts）
- `icon.ico`：由 `../assets/logo.png` 生成

> 注意：打包前的 `app/` 是副本；游戏更新后需重新复制 `index.html` 等文件再打包。
