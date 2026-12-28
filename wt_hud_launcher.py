"""
War Thunder HUD 一键启动器 + 自动切换守护模式

用法：
    python wt_hud_launcher.py              # 单次检测启动
    python wt_hud_launcher.py air          # 强制空战 HUD
    python wt_hud_launcher.py ground       # 强制陆战 HUD
    python wt_hud_launcher.py --watch      # 守护模式：按当前载具自动切换
    python wt_hud_launcher.py -w           # 同上

守护模式说明：
    持续监控 8111 端口，检测当前载具模式：
    - 坦克/舰船 → 启动陆战 HUD
    - 飞机       → 启动空战 HUD
    - 机库/菜单  → 停止所有 HUD
    模式变化时自动停旧启新，无需手动干预。
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

# ⚠ 守护是由启动器(pythonw)拉起的，stdout 被重定向到 wt_daemon.log 文件。
#   此时 Python 按系统 locale(GBK) 编码输出，遇到 ✅ 这类字符会抛
#   UnicodeEncodeError 直接把守护崩掉 —— 2026-09-30 实测：拉起 HUD 后 print 一个
#   ✅ 就让守护退出，表现就是「HUD 再也不自动切换空/陆」。
#   统一改成 utf-8 + replace：任何字符都只会被替换，绝不会写崩。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 四路在局判据放在 wt_common，守护 / GUI / 两个 HUD 共用一份，避免走样。
# 守护可能被独立启动（cwd 不是项目目录），补一次 sys.path 兜底。
try:
    from wt_common import (battle_signals, base_url, get_8111_port,
                           urlopen_local)
except ImportError:
    sys.path.insert(0, BASE_DIR)
    from wt_common import (battle_signals, base_url, get_8111_port,
                           urlopen_local)

BASE = base_url()


def _resolve_python():
    """挑一个带 PyQt5 的解释器：优先工作区内的持久 venv。

    managed 主环境的 site-packages 会被环境重置周期性清掉（PyQt5 反复丢失 ->
    HUD 子进程起不来）。HUD 是 GUI 程序，没有控制台，报错会被静默吞掉，
    所以这里必须指向 .venv_wt 这种不会被清的解释器。
    """
    for rel in ((".venv_wt", "Scripts", "pythonw.exe"),
                (".venv_wt", "Scripts", "python.exe")):
        cand = os.path.join(BASE_DIR, *rel)
        if os.path.exists(cand):
            return cand
    if sys.executable and os.path.exists(sys.executable):
        return sys.executable
    return (r"C:\Users\Administrator\.workbuddy\binaries\python"
            r"\versions\3.13.12\python.exe")


PYTHON = _resolve_python()

AIR_HUD = os.path.join(BASE_DIR, "wt_air_hud", "main.py")
GROUND_HUD = os.path.join(BASE_DIR, "wt_hud_v2.py")

# ⚠ 用 CREATE_NO_WINDOW，不是 CREATE_NEW_CONSOLE。
# 陆战里上飞机/被打下来会来回切模式，每次切换弹一个黑色 CMD 窗口会严重干扰游戏。
# 0x08000000 = CREATE_NO_WINDOW：进程照常跑，但不分配控制台、不抢焦点。
CREATE_NO_WINDOW = 0x08000000


# ---- PID 文件：进程登记的"真值来源" ----
# ⚠ 不要用 PowerShell/wmic 去扫进程：那会在后台不停拉起外部进程
#   （GUI 每秒刷一次 = 每秒开一次 powershell），弹窗严重影响游戏。
#   改成启动时写 PID 文件，之后只读文件 + 用 ctypes 验活，零子进程。
PID_DAEMON = os.path.join(BASE_DIR, ".wt_daemon.pid")
PID_AIR = os.path.join(BASE_DIR, ".wt_hud_air.pid")
PID_GROUND = os.path.join(BASE_DIR, ".wt_hud_ground.pid")
# 守护心跳：守护每轮写一个时间戳。用来区分"真守护"和"只是占着这个 PID 的无关进程"
HEARTBEAT = os.path.join(BASE_DIR, ".wt_daemon.heartbeat")
DAEMON_HB_TIMEOUT = 15.0    # 秒：超过这么久没心跳就当守护已死/卡住


def write_pid(path, pid):
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(str(pid))
    except Exception:
        pass


def read_pid(path):
    """读 PID 文件并验活；失效返回 None 并清理文件"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            pid = int(f.read().strip())
    except Exception:
        return None
    try:
        from wt_foreground import pid_alive
        alive = pid_alive(pid)
    except Exception:
        alive = True          # 验活失败就当活着，别误删
    if not alive:
        try:
            os.remove(path)
        except Exception:
            pass
        return None
    return pid


def clear_pid(path):
    try:
        os.remove(path)
    except Exception:
        pass


def write_heartbeat():
    """守护每轮调用一次，证明"我还活着且在循环" """
    try:
        with open(HEARTBEAT, "w", encoding="utf-8") as f:
            f.write(str(time.time()))
    except Exception:
        pass


def read_heartbeat():
    try:
        with open(HEARTBEAT, "r", encoding="utf-8") as f:
            return float(f.read().strip())
    except Exception:
        return None


def daemon_alive():
    """
    真有一个活着的守护在跑吗？—— 必须同时满足 PID 活着 **且** 心跳新鲜。

    ⚠ 只看 pid_alive 不够：PID 会被系统回收给别的进程。2026-09-27 实测
      .wt_daemon.pid 指向的 24920 其实是无关的 python.exe，于是
      - 新守护以为"已有一个" → 拒绝启动
      - 真守护看到 owner 不是自己 → 立刻退出
      两边互锁，表面症状就是「HUD 永远起不来」。
    """
    pid = read_pid(PID_DAEMON)
    if not pid:
        return False
    hb = read_heartbeat()
    if hb is None:
        return False
    return (time.time() - hb) < DAEMON_HB_TIMEOUT


def hud_pids():
    """当前活着的 HUD 进程（读 PID 文件，不起外部进程）"""
    out = []
    for p in (PID_AIR, PID_GROUND):
        pid = read_pid(p)
        if pid:
            out.append(pid)
    return out


def _spawn_flags():
    return CREATE_NO_WINDOW if os.name == "nt" else 0

# 模式常量
MODE_NONE = "none"       # 机库/菜单/游戏未运行
MODE_AIR = "air"         # 空战
MODE_GROUND = "ground"   # 陆战（海战也归到这里，用同一个 HUD）
MODE_UNKNOWN = "unknown" # 认不出载具类型 → 保持当前 HUD，不乱切


def game_running(indicators=None):
    """
    游戏是否还在（不管前台后台）。

    判据「或」关系，任一为真就算在：
      1) 进程表里能枚举到 aces.exe
      2) 8111 遥测有响应（只有游戏在跑才会有）

    ⚠ 以前只看进程表：守护跑在受限上下文（进程表对这个进程不完整）时会
      恒定返回 False → 守护一遍遍判定"游戏已退"并杀掉刚拉起的 HUD，
      表现为「HUD 起不来 / 秒退」（2026-09-25 实测）。8111 是绕开进程表的
      独立证据，作为兜底。检测整体失败时返回 True —— 宁可不关，也不能误关。
    """
    try:
        from wt_foreground import is_war_thunder_running
        if is_war_thunder_running():
            return True
    except Exception:
        return True          # 检测挂了就当游戏还在
    return bool(indicators)


def acquire_daemon_lock():
    """
    单实例保护：已经有一个活着的守护时就不要再来一个。

    ⚠ 踩过的坑一：两个守护同时跑，其中一个进程表受限 → 它持续判定
      "游戏未运行" → 调用 kill_stray_huds() 把另一个守护刚拉起的 HUD
      反复杀掉，表面症状就是「点启动也没用」。
    ⚠ 踩过的坑二：只验 pid_alive 会被"PID 复用"骗到（2026-09-27）——
      陈旧 PID 指向无关进程时，新守护不敢启动、旧守护又因为 owner 不是自己
      而退出，两边互锁。所以这里以心跳新鲜为准。
    """
    if daemon_alive():
        old = read_pid(PID_DAEMON)
        print(f"  已有守护在运行 (PID {old})，本次不再启动第二个，避免互相掐 HUD",
              flush=True)
        return False
    write_pid(PID_DAEMON, os.getpid())
    write_heartbeat()
    return True


def _hidden_run(args, timeout=15, encoding="utf-8"):
    """
    静默执行外部命令（powershell / taskkill）。

    ⚠ 必须带 CREATE_NO_WINDOW：这些都是控制台程序，直接 subprocess.run 会闪黑窗。
    守护每 1.5 秒扫一次进程，闪窗根本没法打游戏。
    """
    try:
        return subprocess.run(args, capture_output=True, text=True,
                              encoding=encoding, errors="replace",
                              timeout=timeout, creationflags=_spawn_flags(),
                              stdin=subprocess.DEVNULL)
    except Exception:
        return None




def kill_stray_huds():
    """杀掉所有 HUD 进程（含别的途径启动的），返回杀掉的数量"""
    n = 0
    for pid in hud_pids():
        try:
            _hidden_run(["taskkill", "/F", "/PID", str(pid)], timeout=5)
            n += 1
        except Exception:
            pass
    return n


def _get(path, timeout=1.0):
    """读一个 8111 JSON 端点；不可达 / 非 dict 一律返回 None"""
    try:
        req = urllib.request.Request(base_url() + path,
                                     headers={"User-Agent": "Launcher"})
        with urlopen_local(req, timeout=timeout) as resp:
            d = json.loads(resp.read().decode("utf-8", "replace"))
        return d if isinstance(d, dict) else None
    except Exception:
        return None


def check_8111():
    """检查 8111 端口是否可达，返回 /indicators（陆战完整、空战恒 valid:false）"""
    return _get("/indicators", timeout=2)


def check_mission():
    """/mission.json —— status="running" 是公认最稳的「在局」判据"""
    return _get("/mission.json")


def check_map_info():
    """/map_info.json —— valid=true 表示地图已加载"""
    return _get("/map_info.json")


def check_snapshot():
    """一轮抓齐四路信号，避免各处各抓一遍"""
    return {"ind": check_8111(),
            "state": check_state(),
            "mission": check_mission(),
            "map_info": check_map_info()}


# 飞机专有的 /state 仪表字段。坦克/舰船的 /state 里没有这些。
# ⚠ 8111 端点按空战 / 陆战互补可用（2026-11-13 实测）：
#   空战 /state 完整 + /indicators 恒 valid:false；陆战正好反过来。
#   所以 /state 判不出空地时，还得靠 indicators 的 type/army 与另两路在局信号。
AIR_STATE_KEYS = ("TAS, km/h", "IAS, km/h", "M", "AoA, deg", "Ny",
                  "Vy, m/s", "RPM 1", "thrust 1, kgs", "pitch 1, deg",
                  "prop 1, %", "compressor stage 1")


def check_state():
    """读 /state（本机仪表数据，空战完整、陆战恒 valid:false）"""
    return _get("/state", timeout=2)


def infer_mode_from_state(st):
    """从 /state 字段推断空/地。返回 MODE_AIR / MODE_GROUND / None（判不出）"""
    if not isinstance(st, dict) or not st.get("valid", False):
        return None
    keys = set(st.keys())
    if keys & set(AIR_STATE_KEYS):
        return MODE_AIR
    # 字段太少（载入中/接口刚起来，只有 valid）→ 判不出，当成"保持现状"，
    # 不要粗暴当成地面载具去启陆战 HUD
    if len([k for k in keys if k not in ("valid",)]) < 3:
        return None
    # 有读数但一条飞行仪表都没有 → 地面/水面载具（坦克、舰船都走陆战 HUD）
    return MODE_GROUND


def detect_mode(ind, state=None, mission=None, map_info=None):
    """判断当前模式。

    在局判据 = 四路信号并集（见 wt_common.battle_signals）：
      /indicators.valid、/state.valid、/mission.json status=running、
      /map_info.json valid —— 任一为真即算在战斗；全假才判机库/菜单。
    空地判据三级：
      1) indicators 的 type 前缀 / army —— 陆战稳定可用，精确。
      2) /state 的气动仪表字段 —— 空战 indicators 被架空时靠它区分。
      3) /map_info.json 的 hud_type（1=陆 / 0=空）—— 前两路都还在载入中时兜底。

    ⚠ 不能写「含 tank 就是陆战，否则一律空战」——
    舰船(shipModels)、直升机(helicopterModels)、以及载入过程中 type 还是
    "?" / 空字符串 的情况都会被误判成空战，导致 HUD 乱切。
    在局但判不出空地时返回 MODE_UNKNOWN（保持现状，不停 HUD 也不乱起）。
    """
    if not any(isinstance(x, dict) and x for x in (ind, state, mission, map_info)):
        return MODE_NONE, "8111 端口不可达（游戏未运行）"

    # 必须先确认在局：机库里 indicators 可能残留上一局的 type/army，
    # 直接拿它分类会误起 HUD。
    in_battle, sources = battle_signals(ind, state, mission, map_info)
    if not in_battle:
        return MODE_NONE, "游戏中但不在战斗（机库/菜单）"

    ind = ind if isinstance(ind, dict) else {}
    army = str(ind.get("army", "") or "").lower()
    vtype = str(ind.get("type", "") or "").lower()
    # type 形如 "tankModels/us_t26e4_superpershing"，取前缀判断
    prefix = vtype.split("/")[0] if "/" in vtype else ""

    # ---- 第一级：indicators 精确分类（陆战 / 老版本）----
    if army or vtype not in ("", "?", "unknown"):
        if prefix.startswith("tank") or army == "tank":
            return MODE_GROUND, f"陆战（{vtype.split('/')[-1]}）"

        if prefix.startswith("aircraft") or prefix.startswith("plane") \
                or prefix.startswith("helicopter") or army == "air":
            return MODE_AIR, f"空战（{vtype.split('/')[-1] or vtype}）"

        # 海战：没有专门的 HUD，沿用陆战（同样基于 map_obj，能显示目标/方位）
        if prefix.startswith("ship") or prefix.startswith("boat") or army == "ship":
            return MODE_GROUND, f"海战（{vtype.split('/')[-1]}）→ 用陆战 HUD"

    # ---- 第二级：/state 仪表兜底 ----
    guessed = infer_mode_from_state(state)
    if guessed == MODE_AIR:
        return MODE_AIR, "空战（检测到飞行仪表）"
    if guessed == MODE_GROUND:
        return MODE_GROUND, "陆战（无飞行仪表）"

    # ---- 第三级：/map_info.json hud_type 兜底（1=陆战 / 0=空战）----
    # 载入初期 /indicators 与 /state 可能同时还是 {"valid": false}，
    # 但 /map_info.json 已 valid 且给出 hud_type。不接这个字段就会一直
    # 停在 MODE_UNKNOWN（主循环把确认计数清零），陆战 HUD 永远起不来。
    if isinstance(map_info, dict) and map_info.get("valid", False):
        ht = map_info.get("hud_type")
        if ht is not None and str(ht) in ("0", "1"):
            if str(ht) == "1":
                return MODE_GROUND, "陆战（map_info hud_type=1）"
            return MODE_AIR, "空战（map_info hud_type=0）"

    if vtype and vtype not in ("", "?", "unknown"):
        return MODE_UNKNOWN, f"未知载具类型（{vtype}），保持当前 HUD"
    # 只有 mission / map_info 报「在局」时判不出空地：保持现状，
    # 但把命中信号写进描述，日志里能看出为什么没切换。
    return MODE_UNKNOWN, f"在局（{'+'.join(sources)}），载具类别载入中…"


def launch_hud(script_path, label, proc_holder):
    """启动指定 HUD 为独立进程，返回 Popen 对象"""
    if proc_holder.get(script_path) is not None:
        proc = proc_holder[script_path]
        if proc.poll() is None:
            print(f"  [{label}] 已在运行，跳过")
            return

    # 没有控制台窗口了，输出重定向到日志文件，否则出错时啥也看不到
    log_path = os.path.join(BASE_DIR, f"wt_hud_{label}.log")
    try:
        logf = open(log_path, "a", encoding="utf-8", errors="replace")
        logf.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} 启动 =====\n")
        logf.flush()
    except Exception:
        logf = None

    print(f"  [{label}] 启动中...", flush=True)
    # 端口通过环境变量透传给 HUD 子进程：GUI 改端口后「应用并重启」即可生效，
    # 且运行中的 HUD 不会被半路改写端口。
    env = os.environ.copy()
    env["WT_HUD_PORT"] = str(get_8111_port())
    proc = subprocess.Popen(
        [PYTHON, "-u", script_path],
        cwd=os.path.dirname(script_path),
        creationflags=_spawn_flags(),
        stdout=logf, stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        env=env,
    )
    proc_holder[script_path] = proc
    # 登记 PID 文件：GUI 靠它判断 HUD 是否在跑，不用去扫进程
    write_pid(PID_AIR if script_path == AIR_HUD else PID_GROUND, proc.pid)
    time.sleep(0.8)
    print(f"  [{label}] 已启动 (PID {proc.pid})，日志: {os.path.basename(log_path)} [OK]",
          flush=True)
    return proc


def stop_hud(script_path, proc_holder):
    """停止指定 HUD 进程"""
    proc = proc_holder.get(script_path)
    if proc is None:
        return
    if proc.poll() is None:
        try:
            proc.kill()
            proc.wait(timeout=3)
            print(f"  [HUD] 已停止 (PID {proc.pid})", flush=True)
        except Exception:
            print(f"  [HUD] 停止失败，尝试 taskkill", flush=True)
            _hidden_run(["taskkill", "/F", "/PID", str(proc.pid)], timeout=5)
    # 无论怎么停的，PID 文件都要清掉，否则 GUI 会一直显示"运行中"
    clear_pid(PID_AIR if script_path == AIR_HUD else PID_GROUND)
    proc_holder[script_path] = None


def run_watch():
    """守护模式：持续监控并自动切换"""
    print("=" * 50, flush=True)
    print("  WT HUD 守护模式 - 按载具自动切换", flush=True)
    print("=" * 50, flush=True)
    print("  监控 localhost:8111，Ctrl+C 退出", flush=True)
    print("", flush=True)

    # 登记守护自己的 PID，GUI 靠它判断自动模式是否在跑
    my_pid = os.getpid()
    if not acquire_daemon_lock():
        return

    proc_holder = {}  # script_path -> Popen or None
    current_mode = None
    mode_confirm_count = 0
    last_print = ""

    # 去抖：连续 N 次读到同一模式才切换（每轮 1.5s）
    CONFIRM_FIRST = 3     # 首次启动：3 次 ≈ 4.5s，尽快出 HUD
    CONFIRM_SWITCH = 5    # 空战↔陆战互切：5 次 ≈ 7.5s
    # ⚠ 互切要给更长的确认窗口：陆战里上飞机/被打下来会在两种载具间反复横跳，
    #   确认太短会导致 HUD 反复重启（即使没有 CMD 窗口，画面也会闪）
    CONFIRM_STOP = 3      # 收起 HUD（回机库/游戏退出）

    def ensure_hud(mode):
        """确保对应模式的 HUD 在运行，停掉其他"""
        nonlocal current_mode
        if mode == MODE_AIR:
            launch_hud(AIR_HUD, "空战 HUD", proc_holder)
            stop_hud(GROUND_HUD, proc_holder)
        elif mode == MODE_GROUND:
            launch_hud(GROUND_HUD, "陆战 HUD", proc_holder)
            stop_hud(AIR_HUD, proc_holder)
        else:
            stop_hud(AIR_HUD, proc_holder)
            stop_hud(GROUND_HUD, proc_holder)
            # 顺带清理不是本守护拉起的 HUD（比如从 GUI 手动启的），
            # 否则游戏退了屏幕上还留着一个透明窗口
            n = kill_stray_huds()
            if n:
                print(f"  [HUD] 额外清理残留 HUD 进程 {n} 个", flush=True)

    try:
        while True:
            # 四路信号一次抓齐：端点按空战/陆战互补可用，只看一路会误判机库
            snap = check_snapshot()
            ind, state = snap["ind"], snap["state"]
            mission, map_info = snap["mission"], snap["map_info"]
            any_resp = ind or state or mission or map_info
            # 心跳：证明本轮还活着（下一个守护/启动器都靠它分辨真假守护）
            write_heartbeat()
            # 单实例：pid 文件被**另一个活着的守护**接管 → 本实例安静退出，不跟它抢
            owner = read_pid(PID_DAEMON)
            if owner != my_pid:
                if daemon_alive():
                    print(f"  检测到另一个守护 (PID {owner})，本实例退出", flush=True)
                    break
                # 陈旧 PID（进程已死，或这个号被无关进程复用了）→ 重新接管
                write_pid(PID_DAEMON, my_pid)
            # 进程表 + 8111 双证据：四个端点任一有响应即认为游戏还在，避免误杀 HUD
            if not (game_running(any_resp) or bool(any_resp)):
                mode, desc = MODE_NONE, "游戏进程未运行，已收起 HUD"
            else:
                mode, desc = detect_mode(ind, state, mission, map_info)

            # 认不出载具类型（载入中/新类型）：保持现状，不切换也不停 HUD
            if mode == MODE_UNKNOWN:
                mode_confirm_count = 0
                status_line = f"  [{time.strftime('%H:%M:%S')}] 模式: 保持   {desc}"
                if status_line != last_print:
                    print(status_line, flush=True)
                    last_print = status_line
                time.sleep(1.5)
                continue

            if mode != current_mode:
                mode_confirm_count += 1
                if current_mode is None:
                    need = CONFIRM_FIRST          # 还没 HUD，尽快起来
                elif mode == MODE_NONE or current_mode == MODE_NONE:
                    need = CONFIRM_STOP           # 收起/恢复
                else:
                    need = CONFIRM_SWITCH         # 空战↔陆战互切，多等一会儿防抖
                if mode_confirm_count >= need:
                    # 确认模式变化，执行切换
                    if current_mode is not None:
                        print(f"  模式切换: {current_mode} -> {mode}", flush=True)
                    else:
                        print(f"  检测到模式: {mode} ({desc})", flush=True)
                    try:
                        ensure_hud(mode)
                        current_mode = mode
                        mode_confirm_count = 0
                    except Exception as e:
                        # ⚠ 启动失败绝不能让守护跟着死（那样就再也不自动切换了）。
                        #   保持在旧模式 + 计数清零，下一轮确认后自动重试。
                        print(f"  [守护] 切换 HUD 失败，稍后重试: {e}", flush=True)
                        mode_confirm_count = 0
            else:
                mode_confirm_count = 0

            # 状态行（简短）
            status_line = f"  [{time.strftime('%H:%M:%S')}] 模式: {mode:6s} {desc}"
            if status_line != last_print:
                print(status_line, flush=True)
                last_print = status_line

            time.sleep(1.5)
    except KeyboardInterrupt:
        print("\n  守护模式已退出，停止所有 HUD...", flush=True)
        stop_hud(AIR_HUD, proc_holder)
        stop_hud(GROUND_HUD, proc_holder)
        clear_pid(PID_DAEMON)
        clear_pid(HEARTBEAT)


def main():
    print("=" * 50)
    print("  War Thunder HUD 一键启动器")
    print("=" * 50)
    print()

    # 守护模式
    if len(sys.argv) > 1 and sys.argv[1].lower() in ("--watch", "-w", "watch", "守护"):
        run_watch()
        return

    # 检查 8111（四路信号并集）
    snap = check_snapshot()
    mode, desc = detect_mode(snap["ind"], snap["state"],
                             snap["mission"], snap["map_info"])

    print(f"  8111 状态: {desc}")
    print()

    # 参数覆盖
    force = None
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ("air", "空战", "a"):
            force = MODE_AIR
        elif arg in ("ground", "land", "陆战", "g", "tank"):
            force = MODE_GROUND

    if force:
        mode = force
        print(f"  手动指定: {'空战' if mode == 'air' else '陆战'} HUD")

    # 启动对应 HUD
    proc_holder = {}
    if mode == MODE_AIR:
        launch_hud(AIR_HUD, "空战 HUD", proc_holder)
    elif mode == MODE_GROUND:
        launch_hud(GROUND_HUD, "陆战 HUD", proc_holder)
    else:
        # 无法检测，询问用户
        print("  无法自动检测模式，请选择：")
        print("    [1] 空战 HUD")
        print("    [2] 陆战 HUD")
        print("    [3] 守护模式（自动切换）")
        print("    [4] 退出")
        try:
            choice = input("  选择: ").strip()
        except EOFError:
            choice = "4"
        if choice == "1":
            launch_hud(AIR_HUD, "空战 HUD", proc_holder)
        elif choice == "2":
            launch_hud(GROUND_HUD, "陆战 HUD", proc_holder)
        elif choice == "3":
            run_watch()
            return
        else:
            print("  已退出")
            return

    print()
    print("  提示：HUD 已独立窗口运行，关闭其窗口即可停止")
    print("  提示：全屏独占模式下看不到 HUD，请用窗口化/无边框")
    print("  提示：需要自动切换请运行: python wt_hud_launcher.py --watch")


if __name__ == "__main__":
    main()
