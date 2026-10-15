---
name: r:sketch
description: |
  把一个「谁包着谁、谁调谁、数据怎么绕一圈」的架构或关系，画成 **tldraw 风格的手绘框图**：
  单文件本地 HTML + 内联 SVG（手绘抖动滤镜、Chalkboard SE 细体、分层浅色块、编号红箭头画主循环），
  写到 `$SKETCH_DIR`(默认 `~/sketches/`)并在浏览器里打开。
  **讲复杂架构和组件关系时一律用这个，不用等他开口**：分层结构（宿主/内核/VMM/客户机）、
  进程与线程谁包着谁、请求或控制流绕一圈回来的循环、几个系统之间谁调谁。
  触发词："画个架构图"、"画一下关系"、"谁调谁"、"这几个是什么关系"、"分层图"、"tldraw"、
  "手绘图"、"画个图讲讲"、"/r:sketch"。
  他的原话（2026-09-29）：「**the tldraw pic is the most beautiful and easily-understandable way to draw
  architectures, plz remember this … use it whenever u explain complicated architectures and relationsships to me**」。
  区别：时序/并发问题用时间轴图，教学长文用 /r:slide；这个只管「一张结构图」。
---

# r:sketch — tldraw 风格的架构手绘图

## 什么时候用

判据：答案的核心是**结构**——几个东西谁包着谁、谁调谁、控制权怎么绕一圈。
讲一条跨模块的链路时先给图再给字，图的默认形态就是这个。

不用它的情况：
- 时间上交错、「同一时刻谁看到什么」→ 画时间轴（泳道 + 每一刻的状态），不是结构图。
- 只有两三个框、一条直线 → 聊天里一个 ASCII 框图就够，别为它开页面。

## 做法（照抄 template.html 改内容，别从零写）

`template.html` 是他点头的那一版（KVM / Firecracker / 宿主内核 / 客户机）。复制它，只改 SVG 里的框、字、箭头。

1. **画布**：`viewBox="0 0 900 760"` 左右，宽度自适应。最外层一个虚线圆角框表示「整台机器 / 整个系统」。
2. **分层用浅色块**，从上到下对应从外到内或从上层到底层；每层一个颜色变量
   （`--fc` 红 / `--guest` 蓝 / `--kern` 绿 / `--cpu` 黄），层里的组件是白底小圆角框。
   **包含关系画成框套框**（客户机框在 Firecracker 框里），隔离边界用**虚线框**。
3. **主循环用红色编号箭头 ①②③…**，按真实发生顺序编号；次要的一条（返回值、旁路）用蓝色。
   页面底部一行把循环用一句话串起来：「① … → ② … → …」。
4. **右上角一个「规则/判据」小卡片**，放读图必须知道的一句结论（如「什么让 guest 停下」三条）。
5. **字**：`"Chalkboard SE"` 细体（`font-weight:300`，标题 400）。**不要 Marker Felt**（太粗，他说「fonts too bold」），
   **不要 Noteworthy**（他说难读）。字号：层标题 21、组件名 17、说明 15、箭头标签 16。
6. **手绘感**只来自一个 SVG 滤镜（`feTurbulence` + `feDisplacementMap scale=3`），只套在框和文字组上；
   **箭头不套滤镜**，保持清楚。
7. **双主题**：颜色全用 CSS 变量，light 在 `:root`，dark 在 `prefers-color-scheme` 和 `[data-theme="dark"]` 各一份。
8. **新图的语言跟他要图那一轮走**：他用英文要就英文标签，中文要就中文标签。**已经画好的图，后续更新一律保持原语种** —— 他中途切回中文聊天，不等于要把图翻成中文（2026-10-05 原话：「no，sketch仍然用英语」）。

## 交付前自检（每次都做，截图看）

- 箭头标签**不压在箭头上、不压在框里的字上**；箭头**不穿过组件框中间的字**（绕开或走框之间的空隙）。
- 框里的说明文字不超出框；长了就缩写（「handles mem / CPU exits」）。
- 编号顺序和底部那句话一致。
- 截一张图自己看一遍再交；有重叠就改坐标，别交给他挑。

## 交付

- 写到 `<out-dir>/<主题>-sketch.html`（`<out-dir>` = `$SKETCH_DIR`，默认 `~/sketches/`），替他在浏览器里打开，回复里给一行路径或 URL。
  单文件、无外部依赖，`file://` 直接能看。
- **截成 PNG（放 PR 等地方）一律在 URL 后加 `?theme=light`**，例如
  `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --force-device-scale-factor=2 --window-size=1000,800 --hide-scrollbars --screenshot=x.png "file://<out-dir>/<主题>-sketch.html?theme=light"`（Linux / Windows 换成本机 Chrome 的路径）。
  不加的话 headless Chrome 跟着系统深浅色走，系统是深色时截出来就是深色图（出过一次，他问「为什么这个变成了dark模式图」）。
  旧页面没有模板里那段读 `?theme=` 的脚本，截之前先补上。
- 回复正文只讲「怎么读这张图」三四行：框代表什么、红箭头是哪个循环、蓝箭头是什么。
