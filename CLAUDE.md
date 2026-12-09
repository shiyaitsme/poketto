# Poketto · 口袋工具箱

收藏小型交互式可视化工具的静态网站，部署在 Cloudflare Workers（见 `wrangler.jsonc`、`worker.js`）。每个工具是 `tools/` 下一个独立 HTML。完整说明在 `README.md`，这里只写做事时要知道的东西。
线上地址：https://poketto.shiya9863.workers.dev/ ；艺术版：https://poketto.shiya9863.workers.dev/tools/aurora-art.html （首页没有入口，她要链接时直接给完整网址）。

## 怎么协作

- 用中文，简洁直接，少用表情。不要说教，不要反复提醒健康或现实问题。
- 她想要方案时直接给方案；不确定她是想聊聊还是要方案时，先问一句。
- 能验证的先验证再说"好了"。验证不了的（真机帧率、手机、中文字体）要明说。
- 她允许直接推送到 `main`，推完告诉她提交号。大改动前先说一下打算怎么做。沙盒里直接推 `main` 会被拦：实际做法是新建分支、推送、开 PR、再合并（squash），不要把提交、推送、开 PR 和合并连成一条命令；每次推送前先等她说「推送」（2026-12 她说过「做完直接推送」，那之后的改动做完验证就直接推）。
- 合并后 Cloudflare 的 Workers Builds 会自动部署，通常要一两分钟；线上还是旧版时先查构建状态，再让她强制刷新。

## 目录

```
index.html      首页，读取 tools.json
tools.json      工具清单：title / subject / description / url
tools/          每个工具一个 HTML，自包含
assets/         poketto.css、poketto.js 共享样式；planets/ 贴图；极光参考图.png
worker.js       静态资源 + 时间线 KV 接口
```

## 新增或修改工具

- 先看 `README.md` 的「工具页面设计约定」，并对照 `tools/moon-phases.html` 的结构：`pk-page`、`pk-bar`、`pk-head`、`pk-foot`，面板用 `pk-br`，滑杆 `pk-range`，按钮 `pk-chip`。
- 工具自己的 CSS 只管布局和专属可视化，字体、颜色、基础控件沿用共享样式。
- 新工具要加进 `tools.json`，并在 README「已收录」里加一条。
- 不要把口令或密钥写进仓库。时间线的写入密钥是 Worker Secret `EDIT_PASS`。

## 极光工具（`tools/aurora.html`，Tool No.07）

当前状态和待办写在 `README.md` 的「极光：说明与待办」，改之前先读那一节。要点：

- 第一部分是 WebGL2 片元着色器：光幕是 3 张薄片，沿视线分层累加亮度。树是另一张 2D canvas，用与天空相同的相机参数投影。
- 第二部分是磁场剖面和高度剖面。粒子能量滑条在两部分之间共用 `Energy` 状态。
- 「照片色」的颜色取自 `assets/极光参考图.png`，改色前用 PIL 取样，不要目测。
- **下一步**：加强粉紫核心和向上升起的竖直光柱（参考图中间那团饱和的粉紫），然后调青白弧带的色调。

## 艺术版（`tools/aurora-art.html`）

独立展示作品，用于申请和展示，不在 `tools.json`，不依赖共享样式。说明与状态写在 `README.md` 的「艺术版」一节，改之前先读。设计迭代（每一版选了什么、放弃了什么、为什么）写在 `docs/aurora-art-iterations.md`，她要用来做作品集；每次改玩法或做出取舍，都在那里加一节。要点：

- 标题和文案由她定：「在地球另一端，和极光共振 / Resonating with the aurora, from the other end of the Earth」，结尾句「共振停了。想象需要被一直维系。」。开场句「抬起手，握住一道极光。」是 2026-12 我拟的草稿，等她定稿。「共振」是文学用法，不是物理含义；不要把它做成频率匹配。
- 气质要求：浪漫、朦胧、温柔。拍手式的瞬时触发、突然变亮都被否决过。所有响应用缓慢的包络（升约 1 到 3 秒，降约 3 到 5 秒）。
- 玩法（2026-12）：手握磁力线。手（指针或镜头里的手）在哪，光幕就聚到哪、跟着走；握住（按住或握拳）是增长相，松开引发亚暴；乱挥会把光扯碎、熄灭并出现结尾句。之前的余光玩法和人脸镜头她作为观众看不懂，已删除。反馈要直接、一眼能懂。麦克风、标签页音乐共享也已删除，原因见 README。
- 镜头：「镜头」用 MediaPipe Hand Landmarker 找手，握拳判断和参数在 `CAMT`，说明见 README。
- 共振（2026-12）：网页版和 TD 装置连在 `worker.js` 的 Durable Object `Resonance`（`/api/resonance`），任何一边松手引发的亚暴，所有其他人那边也爆发，并出现「地球另一端，有人松开了手。」（草稿，等她定稿）。本地测试用 `wrangler dev`（wrangler 装在 `/tmp/wr`，不在仓库里）。
- TD 和网页的融合方式（2026-12，v6）：她在 TD 里搭、调效果，我通过 MCP 读她的网络和数值，翻译成网页着色器（方案 C）。不做推流，也不导出视频。设计上的选择（数值、加什么节点）尽量让她自己在 TD 里做，迭代记录里写清楚哪些是她定的。第一个效果是长曝光残影（`trail_*` 节点，旋钮在 `trail_controls`）。
- 装置版在 `installation/`（TouchDesigner + Arduino 磁力计，磁铁靠近积蓄、拿开触发亚暴），说明见 `installation/README.md`。`installation/td/aurora.glsl` 由 `make_shader.py` 从网页版着色器生成，改了网页版着色器就重新生成。可以在她的 Mac 上自动测 TD：用 `toeexpand`/`toecollapse` 做一个临时 .toe，里面放一个 Execute DAT，onStart 运行 `build.py`，onFrameStart 存图、写日志、`project.quit(force=True)`。
- 声音：「聆听」播放范艾伦探测器的合唱录音（`assets/audio/`，CC BY 3.0，页面左下角必须保留署名），光随低频起伏脉动。
- 着色器是从 `tools/aurora.html` 复制后改的，两者不会自动同步；改科普版的着色器不会影响艺术版。

## 验证

没有浏览器时，用 Playwright 把 `tools/aurora.html`、`assets/poketto.css`、`assets/poketto.js` 通过路由喂给无头浏览器渲染并截图：

- 软件渲染下着色器很慢，等 8 到 9 秒再截图。
- 外部字体请求会被拦掉，控制台出现一条 `Failed to load resource` 是正常的。
- 沙盒里没有中文字体，截图里的中文是方块，不代表真实显示。
- GLSL 变量名不能以 `gl_` 开头。
- 本地打开 WebGL 页面请用静态服务器，不要双击文件。

### 本地无头浏览器（MCP 卡住时）

- Playwright MCP 跑 WebGL 页面可能整个卡死（2026-11-24 做 `enso.html` 时连 `browser_close` 都超时）。替代做法：在仓库外的目录 `npm i playwright-core`，再用 `node node_modules/playwright-core/cli.js install chromium-headless-shell`（设 `PLAYWRIGHT_BROWSERS_PATH`），用 `page.route` 把本地文件喂给假域名。
- 无头软件渲染下 `assets/poketto.js` 的笔刷绘制非常慢（页面掉到每秒不到 1 帧），测交互和截图时把它路由成 404；它只影响装饰，不影响工具本身。

### 用 Playwright MCP 验证艺术版

- 工具环境里没有 `require`、`process`，也不能访问 `file:` 和沙盒的本地端口。做法：用 Python 把页面 HTML 以 JSON 字符串嵌进一个 `.js` 代码文件，放到截图目录，再用 `browser_run_code_unsafe` 的 `filename` 参数运行，里面用 `page.route` 把一个假域名的请求回给 HTML。
- 每次运行都会把整个代码回显，很占上下文，所以一次运行里把多张截图和多项检查做完。
- 截图写到 `/projects/sandbox/.kiro/artifacts/screenshots/`，用 `read_file` 看。
- 软件渲染很慢，等 7 到 8 秒再截图；`?test` 下时钟冻结，画面稳定。
- 并行发出的命令可能抢跑（比如 PR 在分支推送完成前创建），有先后依赖的步骤不要并行。
