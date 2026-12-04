# War Thunder HUD 工具集 / War Thunder HUD Toolkit

基于 PyQt5 的《战争雷霆》屏幕覆盖层工具集：空战 HUD、陆战 HUD、图形化启动器、动力曲线记录器。
数据来源是游戏客户端内置的本地 HTTP 服务 **`localhost:8111`**——纯 HTTP GET，不读内存、不注入、不拆包，无封号风险。

> ⚠ 游戏必须以 **窗口化 / 无边框窗口** 模式运行。全屏独占模式下透明窗口会被完全遮盖。
> ⚠ The game **must run in Windowed / Borderless mode**. In fullscreen-exclusive mode the transparent overlay is completely hidden.

A PyQt5-based screen-overlay toolkit for War Thunder: air-battle HUD, ground-battle HUD, a GUI launcher, and a power-curve recorder.
All data comes from the game client's built-in local HTTP service **`localhost:8111`** — plain HTTP GET, no memory reading, no injection, no datamining, no ban risk.

---

## 环境要求 / Requirements

| 项 / Item | 要求 / Requirement |
|---|---|
| Python | **必须**用项目根目录下的虚拟环境 `.venv_wt\Scripts\python.exe`；GUI 用同目录的 `pythonw.exe`（无控制台）。受管 Python 的 site-packages 会被环境重置周期性清空，别用它<br>**Must** use the repo-local venv `.venv_wt\Scripts\python.exe` (GUI uses `pythonw.exe`, no console). The managed interpreter's site-packages gets wiped periodically — do not use it |
| PyQt5 | 5.15.x，装在 `.venv_wt`。**所有启动脚本会自动检查并安装**（见下）<br>Installed in `.venv_wt`; **every launcher auto-checks and installs it** (see below) |
| 游戏 / Game | 运行中且 8111 端口可用；窗口化/无边框<br>Running with port 8111 alive; windowed / borderless |

### 自动安装依赖 / Automatic dependency bootstrap

双击任意启动脚本（`start_hud_gui.vbs` / `start_wt_hud.bat` / `start_power_curve.bat` /
`wt_air_hud\start_air_hud.bat`）时，会先运行 `wt_deps.py`：

- 若 `.venv_wt` 不存在 → 用受管 Python 创建；
- 若 venv 里 PyQt5 不可导入 → `pip install PyQt5 --no-cache-dir`；
- 已就绪则**秒过，不重装**；全程写 `wt_deps.log`，成功时**无窗口、无弹窗**。

`wt_deps.py` 只用标准库、自身不 import PyQt5，所以 PyQt5 完全丢失时也能自愈——
这正是过去「双击没反应」的根因。手动检查：`.venv_wt\Scripts\python.exe wt_deps.py --dry-run`。

Double-clicking any launcher first runs `wt_deps.py`: it creates `.venv_wt` if missing,
installs PyQt5 if it can't be imported, and does nothing if already ready (no window,
no popup; details in `wt_deps.log`). It imports no PyQt5 itself, so it self-heals even
when PyQt5 is completely gone — the cause of past "double-click does nothing" failures.

---

## 快速开始 / Quick Start

推荐用法：**双击 `start_hud_gui.vbs`**（零 cmd 黑窗口），点「启动 HUD（自动识别载具）」，之后不用管——
进战斗后守护进程按载具类型自动拉起空战或陆战 HUD，**游戏退出则自动收起**。
Recommended: **double-click `start_hud_gui.vbs`** (no console window), click "Start HUD (auto-detect)" —
a daemon picks the air or ground HUD per vehicle and **clears it when the game exits**.

> GUI 只有「启动 / 停止」两个按钮，**不区分空战陆战**——手动选模式容易选错，
> 分类交给守护进程。The GUI has only Start/Stop; it does **not** ask you to pick a mode.

| 双击运行 / Double-click | 打开的是 / What it opens | 说明 / Notes |
|---|---|---|
| `start_hud_gui.vbs` | **启动器窗口**（推荐）/ **Launcher GUI** (recommended) | 状态显示 + 启停按钮 + **自动切换** + 布局设置；隐藏启动，**无 cmd 黑窗口**<br>Status + start/stop + **auto-switch** + layout; hidden start, **no console window** |
| `start_hud_gui.bat` | 同上（兼容入口）/ same (compat) | 仅转发到 vbs；双击仍会短暂闪一下控制台<br>Only forwards to the vbs; flashes a console briefly |
| `start_wt_hud.bat` | 守护模式 / Daemon mode | 无窗口，按载具自动切空战/陆战 HUD（`--watch`）<br>Headless; auto-switches air/ground HUD by vehicle (`--watch`) |
| `start_power_curve.bat` | 动力曲线窗口 / Power-curve window | 独立工具，与 HUD 互不影响<br>Standalone tool; independent of the HUD |
| `wt_air_hud\start_air_hud.bat` | 仅空战 HUD / Air HUD only | 直接拉起空战覆盖层<br>Launches the air overlay directly |

命令行方式（等效于双击 vbs）/ Command line (equivalent to double-clicking the vbs)：
以下命令均在**项目根目录**下执行，路径均为相对路径。
All commands below run from the **repo root**; every path is relative.

```
.venv_wt\Scripts\pythonw.exe -u wt_hud_launcher_gui.py
```

`pythonw.exe` 无控制台；要抓 traceback 就换 `python.exe` 并把输出重定向到 `wt_gui_error.log`。
`pythonw.exe` has no console; use `python.exe` with output redirected to `wt_gui_error.log` to capture tracebacks.

---

## 目录结构 / Project Layout

```
<项目根目录> / <repo root>
├── wt_air_hud\              空战 HUD（主项目）/ Air-battle HUD (main project)
│   ├── main.py              入口 / Entry point
│   ├── hud_overlay.py       覆盖层渲染（面板/箭头/警报）/ Overlay rendering (panels/arrows/alerts)
│   ├── data_fetcher.py      8111 数据抓取 + 目标聚类 + Ps 计算 / Fetching + target clustering + Ps
│   ├── hud_layout_air.example.json    空战布局模板 / Air layout template
│   ├── hud_layout_ground.example.json 陆战布局模板 / Ground layout template
│   └── start_air_hud.bat
├── wt_hud_v2.py             陆战 HUD / Ground-battle HUD
├── wt_hud_launcher.py       守护启动器（命令行）/ Daemon launcher (CLI)
├── wt_hud_launcher_gui.py   图形启动器 / GUI launcher
├── wt_common.py             共享模块：目标聚类去重 / 颜色判定 / 箭头布局
│                            Shared: target clustering / color classification / arrow layout
├── wt_deps.py               依赖自举：确保 venv + PyQt5 / Bootstrap: ensure venv + PyQt5
├── wt_foreground.py         前台检测（游戏进程 aces.exe）/ Foreground detection (aces.exe)
├── wt_power_curve.py        动力曲线记录器（独立工具）/ Power-curve recorder (standalone)
├── _local_tests\            本地离线测试区（脚本 + 产物，git 忽略）/ Local tests (git-ignored)
└── start_*.bat / *.vbs      各类启动脚本 / Launcher scripts
```

---

## 空战 HUD / Air-Battle HUD

### 游戏内实拍 / In-game screenshot

![空战 HUD 实拍：左上角 ENGINE/CLIMB 长条、右下 TARGET、屏幕边缘方向箭头](assets/hud-air.jpg)

> 上图为真实游戏画面（1920×1080，窗口化模式）叠加 HUD 覆盖层。左上角深色长条即
> ENGINE/CLIMB（THR / CLIMB / Ps 三栏，右上角 `EST` 表示姿态为估算）；右下角为
> TARGET 面板；蓝色三角是屏幕边缘的目标方向箭头。游戏自带读数仍在，覆盖层只补
> 8111 能拿到、游戏未直接显示的信息。
> Screenshot: real in-game capture (1920x1080, windowed) with the overlay: the dark
> top-left bar is ENGINE/CLIMB (THR / CLIMB / Ps, `EST` = estimated attitude),
> TARGET sits bottom-right, blue triangles are off-screen bearing arrows.

### 当前面板布局（默认配置）/ Current panel layout (defaults)

| 位置 / Position | 面板 / Panel | 内容 / Contents |
|---|---|---|
| 左上（默认）/ Top-left (default) | ENGINE / CLIMB | **横向长条 720×84**，三栏并排：推力/功率、爬升率 Vy、**Ps 比能量**（绿=攒能量 / 红=烧能量）<br>**Wide bar 720x84**, three columns: thrust/power, climb rate Vy, **specific excess power Ps** (green = gaining, red = burning energy) |
| 右下（左移 300px）/ Bottom-right (shifted 300px left) | TARGET | 最近空中目标：距离 / 速度 / 接近率；**跳过机头 ±25°（12 点）内目标**<br>Nearest air target: range / speed / closure; **skips targets within ±25° of the nose (12 o'clock)** |
| 屏幕四边缘 / Screen edges | 方向箭头 / Direction arrows | 仅空中目标的方位指示<br>Bearing cues for air targets only |
| 左下 / Bottom-left | **BOMB ZONE** 面板 | 最近可轰炸目标（敌军机场 / 敌方地面单位）的距离 + 方位；**仅 RB/SB 自动显示**<br>Nearest bombable target (enemy airfield / enemy ground unit) range + bearing; **auto-shown in RB/SB only** |
| 屏幕四边缘 / Screen edges | 轰炸箭头 / Bomb arrows | 洋红三角 + `B` 标签，指向 BOMB 目标（与空战箭头颜色区分）<br>Magenta triangle + `B` label pointing at BOMB targets (distinct color from air arrows) |
| 右上 / 左上 / Top-right / Top-left | — | 留空给游戏自带小地图和界面<br>Left empty for the game's own minimap and UI |

威胁列表、地面目标、详细飞行数据默认全关——设计原则是**极简，不重复游戏内已有读数**。
Threat list, ground targets, and detailed flight data are all off by default — the design principle is **minimalism: never duplicate readouts the game already shows**.

### 布局配置 `wt_air_hud\hud_layout_air.json` / `hud_layout_ground.json` / Layout config

> **陆战注意**：游戏自带小地图实测在**右下角**，所以 `hud_layout_ground.json` 把
> 「战场态势」(`target`) 放在**左上**、与「载具状态」上下堆叠（`pos.target=[15,190]`）。
> 不要改回 `BR`，否则面板会正好压住小地图（2026-11-08 修）。
> Ground battles: the game minimap sits bottom-right, so the TARGET panel stacks
> under the vehicle panel at top-left. Do not move it back to `BR`.

> **本地设置，不进版本库 / Local-only settings**：版本库只跟踪
> `hud_layout_air.example.json` / `hud_layout_ground.example.json` 两个模板；首次启动（GUI 或两个 HUD）
> 会自动把模板复制成同名的本地 `.json`。GUI「保存布局」改写的是本地文件，已被 `.gitignore` 忽略，
> 因此调整窗口位置不会再产生 git 改动、也不会被 push 带上去。删掉本地文件即可恢复默认布局。
> Only the templates are versioned; first run copies them to local `.json` files, which are git-ignored.

> **改面板大小 / Panel size**：两种模式的 TARGET 面板（空战「目标 TARGET」/ 陆战「战场态势」）
> 在启动器 GUI 里都有**宽 / 高（px）**两个输入框，写进布局文件的 `panel_size.target`。
> 陆战把高度调大后，「战场态势」列表会自动多显示几行目标（不再固定 5 行）。
> 旁边的「缩放」是另一件事——QPainter 等比变换，尺寸和文字一起放大；两者可叠加，
> 最终显示尺寸 = 宽高 × 缩放。改完点「保存布局设置」→「应用并重启」生效。
> Width/height set the panel box in pixels; scale enlarges box and text uniformly.

### 8111 端口 / Telemetry port

游戏内「War Thunder 接口 / 允许远程访问」默认端口是 8111。若改过端口，在启动器「开关」区里的
**8111 端口**输入框填新值，点「应用并重启」即可让守护和两个 HUD 一起生效。配置保存在本地
`wt_8111_config.json`（已忽略），环境变量 `WT_HUD_PORT` 可临时覆盖。所有请求固定走
`127.0.0.1`，并显式禁用系统代理与重定向——本机设置的代理不会拦截遥测。
时序计算（目标速度、姿态平滑、面板超时）统一用单调时钟，系统校时或休眠唤醒不会让读数跳变。

The port is configurable in the launcher (default 8111); saved locally in `wt_8111_config.json`,
overridable via `WT_HUD_PORT`. All requests go to `127.0.0.1` with proxy/redirect disabled,
and all timing uses a monotonic clock.

### 提交 / 推送卫生 / Push hygiene

运行产物（日志、PID/心跳、缓存、数据库、截图、`.venv_wt`、`.workbuddy`）全部在
`.gitignore` 中；离线测试脚本及其产物集中在 `_local_tests/`，整个目录不入库。提交时只 add
源码、启动脚本与 `*.example.json` 模板，**不要用 `git add -A`**；推送前用
`git status --short` 确认没有本地设置或调试产物混进来。
Runtime artifacts, the local test area `_local_tests/`, and personal layout files are never pushed.

```jsonc
{
  "flight": "BL",            // TL/TR/BL/BR/OFF
  "target": "BR",
  "combat": "OFF",           // 已并入 flight，别单独开（内容会重复）
                             // Merged into "flight"; enabling it duplicates content
  "threat": "OFF",
  "bomb": "BL",              // 轰炸战区 BOMB 面板角落（仅 RB/SB 自动显示）
                             // Bomb-zone (BOMB) panel corner (auto-shown in RB/SB only)
  "offset": { "target": [-300, 0] },   // 像素微调：负 dx 左移、负 dy 上移
                                       // Pixel nudge: negative dx = left, negative dy = up
  "ui": { "scale": 0.8, "font": "Microsoft YaHei" }
}
```

改完重启 HUD 生效。**推荐直接在启动器 GUI 里改**，不用碰 json。
Changes take effect after a HUD restart. **Editing via the launcher GUI is recommended** — no need to touch the JSON.

### 常用环境变量开关 / Environment-variable switches

| 变量 / Variable | 作用 / Effect | 默认 / Default |
|---|---|---|
| `WT_HUD_GROUND` | 地面目标**采集**（AB=1，RB/SB=0）<br>Ground-target **collection** | 按模式 / by mode |
| `WT_HUD_GROUND_TARGETS` | 地面目标**显示**<br>Ground-target **display** | 0（地面单位太多会刷屏 / too many units, floods the screen） |
| `WT_HUD_NOSE_SKIP` | 12 点跳过逻辑<br>Skip 12-o'clock logic | 1。**用 C 键自由视角时设 0**（8111 拿不到视角朝向，跳过逻辑会误把你正看着的目标跳掉）<br>**Set 0 when using C free-look** (8111 exposes no camera heading; the skip logic would wrongly drop the target you're looking at) |
| `WT_HUD_FULL` | 详细版飞行面板 / Detailed flight panel | 0 |
| `WT_HUD_HIDE_ON_BLUR` | 失焦时隐藏 / Hide on focus loss | **1（默认开启：切出游戏隐藏、切回恢复）**；设 `0` 才常驻显示<br>**1 (default: hide when game loses focus, restore on return)**; set `0` to keep it always shown |
| `WT_HUD_STANDBY` | 非战斗状态显示提示框<br>Show standby notice out of battle | 0（默认整屏留空 / screen stays empty） |
| `WT_ARROW_DEBUG` | 忽略箭头距离阈值（调试）/ Ignore arrow range threshold (debug) | 0 |
| `WT_HUD_SCALE` / `WT_HUD_FONT` | 覆盖 json 里的缩放/字体<br>Override JSON scale/font | — |

优先级：环境变量 > json > 默认值。
Precedence: environment variables > JSON > built-in defaults.

### EST 姿态估算 / EST attitude estimation

游戏 2.59.0 之后，MiG-35 / JF-17 / Z-10A 等机型不再通过 `/indicators` 提供
`aviahorizon_pitch` / `aviahorizon_roll`。此时 HUD 用 `/state` 估算俯仰：
`pitch = asin(Vy / (TAS/3.6)) + AoA`，指数平滑 τ=0.25s 且单帧增益上限 0.45；
`TAS < 30 km/h` 时 `AoA` / 航迹角是垃圾值，直接归零。坡度只给**方向**
（`LEFT` / `RIGHT`，不画数值、不画指针）：有罗盘时用 1.6s 航向趋势算协调转弯
`atan(V·dψ/dt/g)`；无罗盘机型（如 Rafale C）或直飞时改为积分 `/state` 的
`Wx, deg/s`，并在 `|Wx| < 2°/s` 时按 4s 时间常数衰减回平飞，防止积分漂移。
`|Ny-1| > 4` 的高机动下估算不可信，标识降级为 `EST?`；无仪表数据时先保持上一帧
2 秒，之后标 `NO ATT`，不编造姿态。

字段口径以官方内置页 `GET /` 的 `state_columns` / `indicator_columns` 为准：
**`aviahorizon_roll` 才是真坡度**（符号需取反），`bank` 只是 ±8° 小量程转弯指示器，
既不是坡度、也不能单独当作「有真实姿态仪」（否则会把俯仰写成 0 并丢掉 EST）。
另外**不用 `acos(1/Ny)` 反推坡度**——它只在稳定水平转弯成立，筋斗/急拉时会算出
80°+ 的假坡度。`radio_altitude` 单位是英尺，别当米用。

- 默认极简面板（无标题长条）只在右上角显示 `EST` / `EST?` / `NO ATT` 来源标识，不重复游戏内姿态仪读数。
- `WT_HUD_FULL=1` 的详细面板额外显示 `PITCH +x.xd` 与 `BANK LEFT/RIGHT`。
- 真实仪表可用时自动切回实测值，不标 EST；逻辑集中在 `wt_common.AttitudeEstimator`，
  可离线回归测试。

After game 2.59.0 some airframes no longer expose `aviahorizon_*` fields. The HUD then
estimates pitch from `/state` (flight-path angle + AoA, low-pass filtered), marks the value
`EST` / `EST?` on the panel, and only ever shows a bank **direction** hint — never a
fabricated bank angle or pointer. Bank direction comes from a 1.6 s coordinated-turn fit,
with `Wx` (roll-rate) integration as fallback for airframes with no compass. Field names
are taken from the game's built-in `GET /` column tables; `bank` is a small turn indicator,
not a bank angle. Algorithm credits: see 「致谢 / Acknowledgements」.

### 轰炸战区 BOMB 层 / Bomb-zone (BOMB) layer

轰炸机 / 对地支援在 **全真(RB)/模拟(SB)** 模式下的痛点：普通目标列表与边缘箭头只在
`track_ground_targets()` 开启时显示地面单位，而 RB/SB 里该开关是关的——**看不到该炸哪**。
BOMB 层就是专门补这块的：从普通目标列表**独立**出来，单独采集「**敌军机场**」（永远是轰炸目标）
和「**敌方地面单位**」（坦克 / 防空炮 / SPAA / 城镇 / 工厂 / 碉堡 / 舰船…），用**洋红**渲染，
和空战目标的红/蓝明显区分。

Bomb-layer quirks in **RB/SB**: ground units are filtered out of the normal target list, so
bombers have nothing to aim at. The BOMB layer collects enemy airfields (always a valid target)
and enemy ground units independently and renders them in **magenta**, clearly distinct from the
red/blue air-target colors.

**默认行为 / Default behavior**：
- `auto`：仅 RB/SB 启用；AB(街机) 不启用（避免和已显示的地面目标重复）。
- 友方机场自动跳过（不标）。
- 用独立的 `bomb_mgr` 聚类去重，且**同步真实空战地图跨度 65536**（误用默认 4096 会把远处机场/地面单位并成一个）。
- 地图对象里**没有**专门的「轰炸战区」type：城镇/基地/工厂等可轰炸目标都是 `ground_model`，靠 `icon` 区分，颜色按红=敌 / 蓝=友。

**开关 / Switch**：启动器「开关」区有 **BOMB ZONE** 三态下拉（自动 / 始终显示 / 关闭），
默认「自动」保持原行为；选「关闭」后不采集也不显示 BOMB 目标与箭头。改完点「应用并重启」。
The launcher's Options section has a **BOMB ZONE** drop-down (auto / always on / off),
defaulting to auto; "off" disables collection, panel and arrows. Apply & restart to take effect.

**环境变量 / Environment variables**：

| 变量 / Variable | 作用 / Effect | 默认 / Default |
|---|---|---|
| `WT_HUD_BOMB_ZONE` | BOMB 层总开关（GUI 下拉显式写此值）<br>Master switch (the GUI drop-down writes this explicitly) | `auto`（仅 RB/SB）；`1`=全模式开；`0`=关 |
| `WT_HUD_BOMB_GROUND` | BOMB 层是否含**敌方地面单位**（机场永远包含）<br>Whether the BOMB layer includes enemy ground units (airfields always included) | `1`；设 `0` 只留机场 |
| `WT_HUD_BOMB` | BOMB ZONE 面板角落<br>BOMB ZONE panel corner | `BL`；`OFF`=不画面板（仍画箭头） |

面板位置也能在 `wt_air_hud/hud_layout_air.json` 里用 `bomb`（角落）与 `pos.bomb` / `panel_scale.bomb` 精调；
环境变量优先级最高。改完重启 HUD 生效。
Panel position is also tunable in `wt_air_hud/hud_layout_air.json` via `bomb` (corner) and
`pos.bomb` / `panel_scale.bomb`; env vars win. Restart the HUD to apply.

---

## 动力曲线 / Power Curve `wt_power_curve.py`

独立窗口，**实测**记录推力/功率曲线（与 wtapc.org 拆包飞行模型算的**理论**曲线互补）。
A standalone window that records **measured** thrust/power curves (complementary to the **theoretical** curves wtapc.org computes from datamined flight models).

- 每 200ms 采样 `/state`：`thrust N, kgs`（喷气，多发送机求和）/ `power N, hp`（螺旋桨），配 `H, m`、`IAS`、`TAS`、油门
  Samples `/state` every 200 ms: `thrust N, kgs` (jets, summed across engines) / `power N, hp` (props), with `H, m`, `IAS`, `TAS`, throttle
- X 轴可切：高度 / IAS / TAS — X-axis toggle: altitude / IAS / TAS
- **橙点** = 满油门（≥99%）样本，**红点** = 当前状态
  **Orange dots** = full-throttle (≥99%) samples, **red dot** = current state
- 分箱取平均平滑成曲线；可导出 CSV（文件名里的载具名已做合法性清洗）
  Binned-averaged smoothing; CSV export (vehicle name is sanitized for the filename)
- 与 HUD 互不干扰：点"停止 HUD"不会关掉它，反之亦然
  Fully independent of the HUD: "Stop HUD" won't kill it, and vice versa

取样方法：进战斗后**满油门爬升**测最大推力曲线，或**平飞满油**测某高度定点值。
How to sample: **full-throttle climb** for the max-thrust curve, or **level flight at full throttle** for a fixed-altitude data point.

离线冒烟测试（不需要游戏）/ Offline smoke test (no game required):

```
.venv_wt\Scripts\python.exe _local_tests/test_power_curve.py
```

5 组检查：窗口 show 不崩、坐标 int、四种数据形态重绘、X 轴循环、CSV 导出。
Five checks: window show() stability, int coordinates, four data-shape repaints, X-axis cycling, CSV export.

---

## 8111 接口：已知能力与限制 / The 8111 API: capabilities & limits

**能拿到 / Available**: `/indicators`（71 字段，本机 / own vehicle, 71 fields）、`/state`（32 字段，本机 / own vehicle, 32 fields）、`/map_obj.json`（小地图目标 / map objects）、`/map_info.json`（地图边界 / map bounds）。

**拿不到 / Not available**（全部 404 或无字段 / all 404 or absent）: 目标高度 target altitude、雷达锁定数据 radar-lock data（`/radar.json` `/lockon.json` `/targets.json`）、自由视角朝向 free-look camera heading。因此 / Therefore:

- 目标速度只能靠**位置差分**估算 — Target speed is estimated by **position differencing** only
- "选中目标"用「机头 ±45° 锥角内最近目标」模拟 — "Selected target" is simulated as the nearest target inside a ±45° nose cone
- 12 点判定只能相对机头，不能相对视角 — 12-o'clock is computed relative to the nose, not the camera

**坐标换算（最容易踩的坑）/ Coordinate math (the biggest trap)**:
归一化 0~1 覆盖 `map_min`~`map_max` 整段，真实跨度 = `map_max − map_min`（空战 65536，陆战典型 4096）。**绝不能用 `map_max[0]`**，用错距离/速度差 16 倍。改了换算必须同步 `target_mgr.map_span`。
Normalized 0–1 spans the full `map_min`~`map_max` range; the real span is `map_max − map_min` (65536 in air battles, typically 4096 on the ground). **Never use `map_max[0]` alone** — getting this wrong skews range/speed by 16×. If you change the span, sync `target_mgr.map_span` too.

**同一目标会拆成多条记录 / One target, many records**:
一个防空阵地 = 3 炮 + 1 SPAA，相距 3~30m。必须按位置聚类去重，否则箭头重叠成"残影"。
One AA position = 3 guns + 1 SPAA within 3–30 m. Cluster by position and dedupe, or the edge arrows overlap into "ghosting".

---

## 自动区分空战 / 陆战 / Auto mode detection

守护进程每 1.5 秒读一次 `/indicators`，按 `type` 前缀和 `army` 字段判断载具，
连续 3 次一致才切换（去抖，避免载入过程中乱切）。
The daemon polls `/indicators` every 1.5 s and classifies by `type` prefix and `army`,
switching only after 3 consistent reads (debounce against the loading screen).

| 载具 / Vehicle | `type` 前缀 / prefix | 结果 / Result |
|---|---|---|
| 坦克 / Tank | `tankModels/`、`army=tank` | 陆战 HUD |
| 飞机 / Aircraft | `aircraftModels/`、`planeModels/` | 空战 HUD |
| 直升机 / Helicopter | `helicopterModels/` | 空战 HUD |
| 舰船 / Ship | `shipModels/` | 陆战 HUD（无专用海战 HUD，同样基于 `map_obj`） |
| 载入中 / Loading | `?` 或空 | **保持现状，不切换** |
| 机库 / Hangar | `valid=false` | 收起所有 HUD |

> ⚠ 旧逻辑是「不含 tank 就当空战」，会把舰船、直升机和载入中的 `?` 全误判成空战。
> 现在认不出类型一律返回 `unknown` 并保持当前 HUD。
> The old "anything not `tank` is air" rule misclassified ships, helicopters and a
> half-loaded `?` as air. Unrecognized types now yield `unknown` and keep the current HUD.

开启方式：启动器 GUI 里点「启动 HUD（自动识别载具）」，或命令行
`python wt_hud_launcher.py --watch`。
Enable via the launcher's "Start HUD (auto-detect)" button, or
`python wt_hud_launcher.py --watch`.

**游戏退出自动收起 / Auto-close when the game exits**
守护每轮还会检查 `aces.exe` 是否还在（Toolhelp32 快照，进程级、不管前台）。
一旦游戏进程消失，立刻收起全部 HUD，**包括不是它自己拉起的**（避免留下孤儿透明窗口）。
检测失败时按"游戏还在"处理——宁可不关，也不误关。
The daemon also checks whether `aces.exe` is still alive (Toolhelp32 snapshot, process-level).
If the game is gone it clears every HUD, **including ones it did not spawn**.
On detection failure it assumes the game is running — never close by mistake.

---

## 启动器 GUI / Launcher GUI

状态区（游戏检测 / 模式 / HUD 进程）+ 按钮（空战 / 陆战 / 停止 / 重启 / 动力曲线）+ 开关 + 布局设置（角落 / 偏移 / 缩放 / 字体）+ 日志。
Status area (game detection / mode / HUD process) + buttons (air / ground / stop / restart / power curve) + toggles + layout settings (corner / offset / scale / font) + log.

- 改动布局后点「保存布局设置」再「应用并重启」
  After layout edits: "Save layout settings", then "Apply & restart"
- 停止 HUD 走 wmic → PowerShell CIM 两级进程查找（Win11 24H2 移除了 wmic 也能工作）
  "Stop HUD" uses a two-tier wmic → PowerShell CIM process lookup (still works on Win11 24H2+ where wmic was removed)

---

## 已知坑（PyQt5 相关）/ Known pitfalls (PyQt5)

1. **坐标必须 int / Coordinates must be int**: `drawLine`/`drawText`/`drawEllipse` 不接受 float，混用会**无 traceback 直接崩进程**。所有坐标变换最后都要 `int()`。
   Floats crash the process **silently, with no traceback**. Always end coordinate transforms with `int()`.
2. **不要猴子补丁 `paintEvent` / Never monkey-patch `paintEvent`**: `widget.paintEvent = fn` 会崩，必须子类化 QWidget 重写。
   `widget.paintEvent = fn` crashes; subclass QWidget and override instead.
3. 透明层 / Layered windows: 不能调 `SetLayeredWindowAttributes`（与 Qt 冲突刷屏报错）；paintEvent 需 `CompositionMode_Clear` 显式清屏防残影。
   Don't call `SetLayeredWindowAttributes` (conflicts with Qt, error spam); paintEvent must explicitly clear with `CompositionMode_Clear` to prevent ghosting.
4. 敌人颜色有变体（`#f00C00` / `#fa0C00` / `#e10B00`），判定用 RGB 色系，别硬编码白名单。
   Enemy colors come in variants (`#f00C00` / `#fa0C00` / `#e10B00`); classify by RGB family, not a hardcoded whitelist.
5. 陆战角度是**数学角**（0=东，逆时针）；空战是**罗盘角**（0=北，顺时针）。
   Ground battles use **math angles** (0 = east, counter-clockwise); air battles use **compass bearings** (0 = north, clockwise).

---

## 测试 / Tests

> 离线测试脚本统一放在本地目录 `_local_tests/`（`test_detect_mode.py`、
> `test_map_unavailable.py`、`test_est_attitude.py`、`test_power_curve.py`），该目录已被 `.gitignore` 忽略、
> **不随仓库分发**，clone 后没有这些脚本属正常现象；测试生成的 CSV 落在 `_local_tests/out/`。
> Offline tests live in the git-ignored `_local_tests/` folder and are not distributed with the repo.

| 命令 / Command | 覆盖 / Coverage |
|---|---|
| `python _local_tests/test_power_curve.py` | 动力曲线（offscreen，无需游戏），5 组检查<br>Power curve (offscreen, no game), 5 checks |

---

## 致谢 / Acknowledgements

本项目只读取游戏自带的 `localhost:8111` 遥测，能少走很多弯路，离不开下面这些公开分享的资料与实现。在此一并致谢；若署名或说明有遗漏，欢迎提 issue 补充。
This project stands on publicly shared work. All credit goes to the authors below; corrections and additions are welcome via issues.

| 对象 / Who | 感谢的原因 / What we learned |
|---|---|
| **Gaijin Entertainment / War Thunder** | 游戏内置的本地 WebUI 遥测接口（`/state`、`/indicators`、`/map_obj.json`、`/map_info.json`、`map.img` 等）——本项目**唯一的数据来源**。本项目只做 HTTP GET，不读内存、不注入、不拆包、不修改游戏文件。<br>The built-in local WebUI telemetry, this project's sole data source. Plain HTTP GET only. |
| **[`unknown-obj/wt-map`](https://github.com/unknown-obj/wt-map)**（MIT） | 2026-11 合并的 **EST 姿态估算**主要参考其公开代码与技术文档：`Vy / TAS` 求航迹倾角再叠加 `AoA`、指数平滑、高过载下置信度降级（`EST?`）、用航向变化率只给坡度方向提示、无数据保持上一帧、断联状态机、`map_info` 坐标自适应等思路。<br>Source of the EST attitude algorithm, smoothing, confidence degradation, bank-direction-only hint and disconnect handling. |
| **`A-common-Chinese/WarThunder-8111-HUD`**（作者「缩写 ACC」，AGPL-3.0） | EST 估算思路的**原始出处**，由 `wt-map` 明确致谢。其 `docs/est-mode.md` 与 `TelemetryClient.cs` 还给了 0.45 低通、1.6s 航向趋势窗口、无罗盘机型改用 `Wx` 滚转率积分并回平衰减、**弃用 `acos(1/Ny)` 算坡度**的原因，以及 8111 是单线程 HTTP server、回环需 `NoDelay=true` 等工程经验；本项目 2026-11-27 据此补齐。<br>Origin of the EST method; its public docs also informed low-pass/window tuning, `Wx` integration, and the single-threaded 8111 server caveat. |
| `wtapc.org` | 基于拆包飞行模型的理论推力/功率曲线，是动力曲线工具「实测 vs 理论」对照的参照系。<br>Theoretical flight-model curves referenced by the measured power-curve tool. |
| **Python / Qt for Python (PyQt5)** 与 8111 开源社区 | 透明覆盖层、离屏渲染，以及 WTRTI、`FURRO404/WT_KNOWLEDGE_DOCS`（`docs/04-localhost-8111-api.md`）、DagorEngine 开源 webui 源码与官方论坛里公开的接口字段、坐标换算、端点可用性经验；游戏内置页 `GET /` 的 `state_columns` / `indicator_columns` 是本项目字段口径的最终依据。<br>Qt/PyQt5 and the wider 8111 community for documented fields, coordinate conventions and endpoint behaviour; the in-game `GET /` column tables are our authoritative field reference. |

**定位说明 / Scope**：上述参考项目多为「平板 / 第二屏」工具，且各自对使用边界有自己的判断。本项目的屏幕覆盖层实现、面板设计、守护进程与布局配置均为独立编写，参考范围仅限**公开的算法思路与接口事实**；两者定位不同，此处不作合规定性。
Most referenced projects are second-screen tools with their own scope decisions. This repo's overlay, panels, daemon and layout code are written independently; only publicly documented algorithms and API facts were referenced.
