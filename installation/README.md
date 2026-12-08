# 装置版：在地球另一端，和极光共振

网页版（`tools/aurora-art.html`）的 TouchDesigner + Arduino 版本。画面和网页版是同一个着色器，玩法也一样：手握住一根磁力线；握住时积蓄能量（增长相），松开时引发亚暴。装置版多了一种输入：观众把一块磁铁靠近传感器，搅乱局部磁场，就是在积蓄能量；把磁铁拿开，亚暴爆发。真实的地面台站也是用磁力计记录亚暴的。

## 共振：和网页版连在一起

装置和网页版连在同一个「共振」房间里（`worker.js` 的 `Resonance`）。展厅里有人拿开磁铁引发亚暴，所有正在看网页的人那边也会爆发，并出现「地球另一端，有人松开了手。」；网页上有人松手，展厅的投影也会爆发，出现同一句话。`aurora` 里的 `ws1`（WebSocket DAT）负责连接，`debug` 里显示 `resonance connected` 和收发次数。想让装置单独运行，关掉 `ws1` 的 Active。

**在家连不上（`resonance offline`）：** 她那边的网络会在加密握手时直接重置到 `workers.dev` 的连接。浏览器能用，是因为走了系统代理（127.0.0.1:7897）；TouchDesigner 不走系统代理。不想开 TUN 模式的话，用本机中转（`bridge/resonance-bridge.mjs`）：TD 连本机的 8790 端口，中转程序再通过代理连到线上。搭网络时把那一行换成：

```
AURORA_BRIDGE = True; exec(open('/Users/shiyali/Downloads/poketto/installation/td/build.py').read())
```

TD 会自动启动中转程序（已经在运行就不重复启动），日志在 `/tmp/resonance-bridge.log`。它只监听本机，只转发 `/api/resonance`。TD 关掉后它还会留在后台，占用很少；要停掉，在终端运行 `pkill -f resonance-bridge`。代理端口不是 7897 的话，先自己运行 `node installation/bridge/resonance-bridge.mjs --proxy=http://127.0.0.1:端口`。展览现场能直接访问 `workers.dev`，就用原来那一行，不需要中转。

## 文件

- `td/build.py`：在 TouchDesigner 里运行它，自动搭好整个网络。
- `td/aurora.glsl`：GLSL TOP 用的着色器，由 `td/make_shader.py` 从网页版生成。不要直接改它，改网页版的着色器以后重新运行 `python3 installation/td/make_shader.py`。
- `td/state.py`：每帧运行的状态逻辑（握住、亚暴、乱挥、life），从网页版的主循环移植过来。磁铁的灵敏度在文件开头。
- `arduino/aurora_field/aurora_field.ino`：Arduino 程序，读磁力计，每秒 30 次把磁场 `x y z`（单位微特斯拉）发给电脑。

## 需要的东西

- 一块 Arduino，Uno 或 Nano 都可以。
- 一块磁力计模块 GY-271，十几块钱。板子上的芯片是 QMC5883L 或 HMC5883L，程序会自动识别，不用装库。
- 一块小磁铁，冰箱贴或钕磁铁都可以。钕磁铁更强，离传感器远一点就有反应。
- 四根杜邦线，一根 USB 线。

## 接线

GY-271 的 VCC 接 Arduino 的 5V，GND 接 GND，SDA 接 A4，SCL 接 A5。板子上如果有专门标着 SDA、SCL 的针脚，接那两个也可以。

## 步骤

1. **烧录 Arduino。** 用 Arduino IDE 打开 `arduino/aurora_field/aurora_field.ino`，选好板子和端口，上传。打开串口监视器，波特率选 115200，应该看到一行行三个数字。磁铁靠近时，数字会大幅变化。如果看到 `# no magnetometer found`，就是接线有问题。**看完后关掉串口监视器**，否则 TouchDesigner 连不上。
2. **搭网络。** 打开 TouchDesigner，新建项目。菜单 Dialogs > Textport and DATs，粘贴下面这行，按回车：

   ```
   exec(open('/Users/shiyali/Downloads/poketto/installation/td/build.py').read())
   ```

   它会建好 `/project1/aurora` 和 `/project1/window1`。再运行一次，会把这两个替换成新的。
3. **连 Arduino。** 进入 `aurora`，选中 `serial1`，在 Port 里选 Arduino 的端口，Mac 上一般叫 `/dev/cu.usbmodem…` 或 `/dev/cu.usbserial…`，然后打开 Active。`debug` 里显示 `serial ok`，就是连上了。
4. **试玩。** 鼠标放在 `aurora` 的画面上，光幕会跟着走；按住再松开，引发亚暴。拿磁铁靠近传感器，`debug` 里的 disturbance 会升高，超过 40 µT 显示 `magnet on`。停几秒，再拿开，亚暴爆发。
5. **投影。** 选中 `window1`，点 Open 打开窗口，拖到投影仪那块屏幕上。

## 让 Kiro 连上你的 TouchDesigner

用的是第三方开源工具 touchdesigner-mcp v2.3.0（作者 8beeeaaat，不是 Derivative 官方出的）。连上以后，Kiro 能直接读你的网络、建节点、改参数、看报错、截取画面。
- TD 组件下载在 `~/TouchDesigner/touchdesigner-mcp-td/`，不要移动里面的文件。
- Kiro 的配置在 `~/.kiro/settings/mcp.json` 的 `touchdesigner` 一项，版本固定为 2.3.0。
- 在 TD 的 Textport 里运行下面这行，再保存项目（Cmd+S）：

  ```
  exec(open('/Users/shiyali/Downloads/poketto/installation/td/connect_kiro.py').read())
  ```

- **安全：** 这个组件会执行收到的任何 Python 代码，而且 TD 的 Web Server DAT 会监听所有网络接口，同一个 Wi-Fi 里的人原本也能连上。我在下载的副本里加了一道本机检查（`modules/mcp/controllers/api_controller.py`，搜 `Local guard`），只回应这台 Mac，也拒绝网页发来的请求。测过：本机能通，局域网 IP 和网页请求都返回 403。以后升级这个组件，要重新加上这道检查。
- **断开：** 删掉 `/project1/mcp_webserver_base`，或者关掉里面的 `mpc_webserver`。

## 调参

都在 `td/state.py` 开头，改完保存，TouchDesigner 会自动重新载入：
- `MAG_ON` / `MAG_OFF`：磁铁"来了"和"走了"的阈值。磁铁太弱就调低，环境干扰大就调高。
- `MAG_BASE_TAU`：安静时，基准磁场跟随传感器漂移的速度。
- `MAG_HAND`：只用磁铁、没有鼠标时，光幕聚在屏幕的哪个位置。

## 已验证（2026-12，她的 Mac，TouchDesigner 2025.32440）

- 用一个临时项目启动 TouchDesigner，让 `build.py` 自动运行：网络建好，着色器编译，没有错误和警告，1280×720 约 57 帧。
- 画面和网页版一致，包括地平线山脊和粉色光晕。
- 共振（线上，经本机中转）：真实浏览器打开线上页面，松手后 TD 收到并爆发；TD 松手，浏览器收到并显示那句话。TD 能自己启动中转程序。
- 共振：对着本地 `wrangler dev` 测过，网页发来的亚暴 TD 收到并爆发、显示那句话（宋体，和网页一致）；TD 松手，网页收到。
- 用模拟的串口数据测了磁铁：安静时 `magnet off`；磁场偏移约 100 µT 时 `magnet on`，约 2 秒后 hold 达到 0.83；拿开后 sub 约 0.8 秒升到 0.58，之后慢慢退去。

## 未验证

- 没有真的 Arduino 和磁力计，所以 `.ino` 没有编译过，也没有跑过。
- TouchDesigner 里鼠标的跟随和按住，没法自动测，要你自己试。
- 真磁铁的手感，还有阈值合不合适。

## 下一步

- **用手：** 接 MediaPipe 的 TouchDesigner 插件（torinmb/mediapipe-touchdesigner），做到和网页版一样用手控制。
- **地球的合唱：** 用 Audio File In CHOP 播放 `assets/audio/` 里的录音，取低频让光脉动。
- **灯带：** TouchDesigner 把当前极光的颜色发回 Arduino，驱动 WS2812 灯带，把房间染成极光的颜色。
