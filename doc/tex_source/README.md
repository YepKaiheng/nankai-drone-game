# 《南开空运 · 八里台》课程项目设计文档 —— LaTeX 源码

本目录就是生成 `南开空运-课程项目设计文档_LaTeX排版.pdf`（A4，32 页）的完整源码，可直接重新编译。

## 文件说明

| 文件 | 作用 |
| --- | --- |
| `main.tex` | 正文源码，单文件；导言区、封面、目录、八章正文、两个附录全在这里 |
| `logo.png` | 封面校徽（3.0 cm 宽） |
| `media/fig1.png` … `media/fig11.png` | 正文 11 张插图，按 `图 1`—`图 11` 顺序编号 |
| `build.py` | 从 Word 版《合并版.docx》自动生成 `main.tex` 的转换脚本（改 Word 后重跑它即可，不必手改 tex） |

## 编译

用 **XeLaTeX**（不能用 pdfLaTeX，中文靠 xeCJK + 系统字体）：

```bash
cd doc/tex_source
xelatex -interaction=nonstopmode main.tex
xelatex -interaction=nonstopmode main.tex   # 第二遍为了目录页码正确
```

已验证：TeX Live 2026，两遍编译，32 页，0 个 Overfull box。

也可以直接跑 `build.py`（脚本内先用 Word COM 刷新目录域，再转换、再调 xelatex 编译两遍）：

```bash
python doc/tex_build/build.py
```

## 字体依赖（Windows 自带）

- 正文中文：SimSun 宋体（`\setCJKmainfont`）
- 标题中文：SimHei 黑体
- 等宽中文：FangSong 仿宋
- 西文：Times New Roman

换机器编译若报 `Font "SimSun" not found`，把导言区 27—30 行的字体名换成目标机已装的字体即可（macOS 可换 `Songti SC` / `Heiti SC` / `STFangsong`）。

## 排版设定（想改样式看这里）

| 项 | 设定 | 位置 |
| --- | --- | --- |
| 纸张/页边距 | A4，上下 2.5 cm，左右 2.6 cm，`headheight=15pt` | 第 5 行 `geometry` |
| 正文字号 | 12 pt（小四），行距 `\linespread{1.5}`，首行缩进 2 em | 35—37 行 |
| 页眉 | 左「南开空运 · 八里台」右「课程项目设计文档」，五号宋体，0.4 pt 横线 | 63—69 行 |
| 页脚 | 居中页码，五号宋体 | 67 行 |
| 章节标题 | 一级 三号黑体居中无编号；二级 四号黑体；三级 小四黑体 | 41—46 行 |
| 图表题注 | `small` + 粗体标签 + `labelfont{bf}`，「图 N」「表 N」中文名 | 48—51 行 |
| 表格 | `booktabs` 三线表 + `tabularx` 撑满版心，`\arraystretch{1.2}` | 各表处 |
| 图片 | `width=0.94\linewidth, height=0.52\textheight, keepaspectratio` | 各 figure 处 |
| 目录 | 标题「目 录」三号黑体居中，条目小四宋体，只到二级 | 53—61 行 |
| 链接 | `hyperref[hidelinks]` 黑字无框，PDF 标题/作者已写入元数据 | 21—22 行 |

## 结构

封面 → 目录（罗马页码 i）→ 正文（阿拉伯页码 1 起）

**摘要** · 一、选题思路（1.1—1.6）· 二、亮点与玩法说明（2.1—2.9）· 三、解决方案设计（3.1—3.6）· 四、关键实现（4.1—4.7）· 五、程序运行方法（5.1—5.4）· 六、分析总结（6.1—6.7）· 七、AI 工具使用声明 · 八、参考文献与资料来源 · 附录 A 主要参数 · 附录 B 提交清单

## 注意

- 图 1—图 11 的编号是写死在 `\caption` 里的文字（`图 1 道具卡商店`），增删图时要顺手改后面所有编号和正文里的「见图 N」引用。
- `media/` 里的文件名不可改，`main.tex` 按 `fig1.png`—`fig11.png` 直接引用。
- 每章之间用 `\clearpage` 强制新页（一级标题在 `\section` 内部处理），单栏不分节。
