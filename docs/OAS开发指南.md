# OAS 二次开发指南

> 状态：待复核 ｜ 范围：oas ｜ 最后核对：2026-12-11 ｜ 依据：从原 `开发指南.md` 迁移，链接已修复，内容待按当前代码复核
>
> 联合仓库的启动方式、目录分工和文档入口见 [项目总览与开发入口](项目总览与开发入口.md)。

> 面向**人类开发者**：怎么改规则、怎么加配置、怎么加一个新任务、怎么改导航、怎么调试。
> 环境已在本机配好（见 §1），本文只讲"改哪里、为什么"。
>
> - 给 AI agent 的全仓规则在 [`根 AGENTS.md`](../AGENTS.md)
> - 项目整体分析/评估归档在 [`OAS项目分析报告`](90-历史归档/2026-10-31-OAS项目分析报告.md)
> - 图导航框架的**权威说明**是 [`oas/tasks/GameUi/USAGE.md`](../oas/tasks/GameUi/USAGE.md)，本文只做摘要和衔接
>
> 行号基于上游 `dev` 分支 commit `65311c50` 的副本，当前仓库代码可能已变化，**以 grep 为准**。

---

## 0. 文档地图

| 想做的事 | 看哪 |
|---|---|
| 让 AI 助手干活 | [根 `AGENTS.md`](../AGENTS.md)（会被自动注入） |
| 了解项目全貌/技术债 | [OAS 项目分析报告（已归档）](90-历史归档/2026-10-31-OAS项目分析报告.md) |
| 写页面、连边、跑图导航 | [oas/tasks/GameUi/USAGE.md](../oas/tasks/GameUi/USAGE.md) |
| 改识别规则、加任务、改配置、调试 | **本文** |

---

## 1. 十分钟跑起来

```powershell
cd D:\script-dev\yys-script-dev\oas

.\.venv\Scripts\python.exe gui.py      # 桌面 GUI（推荐）
.\.venv\Scripts\python.exe server.py   # 只有 WebUI：http://127.0.0.1:22267
```

装包（venv 由 uv 管理，不要用 `pip` 直接装）：

```powershell
uv pip install <pkg> --python .\.venv\Scripts\python.exe
```

三条**不可违反**的环境约定：

1. **cwd 必须是仓库根**。`module/logger.py:59` 在 import 阶段就 `os.chdir(仓库根)`，`module/config/config_model.py` 用 `Path.cwd()/"config"` 读配置。从别的目录启动 = 读不到配置、日志写到奇怪的地方。
2. **`setuptools` 不要升级**（当前钉在 `80.10.2`）。84.x 移除了 `pkg_resources`，`adbutils` / `uiautomator2` 会直接 `ModuleNotFoundError`。
3. **`config/deploy.yaml` 里的 `AutoUpdate` 必须保持 `false`**，否则启动时 `git pull` 会覆盖你的改动（`KeepLocalChanges: true` 是配套项）。

环境细节（uv、Python 版本、PySide6、镜像问题）见本节和 `oas/requirements*.txt`；不可违反的规则见根 [AGENTS.md](../AGENTS.md)。

---

## 2. 分层心智模型

```
┌──────────────────────────────────────────────────────────────┐
│  tasks/<Task>/         业务层：59 个游戏任务的"怎么做"          │
│    script_task.py  assets.py  config.py  page.py  *.json      │
├──────────────────────────────────────────────────────────────┤
│  tasks/Component/      可复用积木：战斗、邀请、加成、换御魂…     │
│  tasks/GameUi/         图导航：Page / Transition / Navigator   │
│  tasks/base_task.py    BaseTask：所有任务的感知-执行基类        │
├──────────────────────────────────────────────────────────────┤
│  module/               框架层：与具体游戏无关的机制             │
│    atom/    RuleImage / RuleClick / RuleOcr / RuleSwipe …      │
│    device/  ADB / 桌面窗口 / 截图 / 控制                        │
│    config/  pydantic 配置 / 调度 / 实例守卫 / i18n              │
│    ocr/     ppocr-onnx + 独立 OCR 进程（zerorpc:22268）        │
│    server/  FastAPI 后端 + annotator 标注服务                  │
│    gui/     PySide6 + QML 前端                                 │
└──────────────────────────────────────────────────────────────┘
```

**一句话分工**：`module/` 负责"怎么截图、怎么点、怎么存配置"，`tasks/` 负责"什么时候点哪里"。
**改任务基本不用碰 `module/`**——近 90 天 305 次提交里热点全在 `tasks/Component/*` 和各任务 `script_task.py`。

---

## 3. 一次任务的完整生命周期

```
config/oas1.json                     ← 用户配置（pydantic 序列化）
      │
      ▼
ConfigModel（module/config/config_model.py）  ← 反序列化 + 默认值
      │  config.<task>.scheduler.enable / priority / next_run
      ▼
Script.loop()（script.py）                     ← 主调度循环
      │  TaskScheduler 按 FILTER/FIFO/PRIORITY 选出 pending 任务
      │  instance_guard（多开排队）→ anti_ban_guard（风控）
      ▼
Script.run(command)                            ← script.py:540
      │  load_module('script_task', './tasks/<Command>/script_task.py')
      ▼
ScriptTask(config, device).run()
      │  self.goto_page(...) / self.appear(...) / self.click(...)
      ▼
BaseTask（tasks/base_task.py） → Device（module/device/）
      │  screenshot() → cv2.matchTemplate / ppocr → click(x, y)
      ▼
1280×720 的游戏画面
      │
      ▼
set_next_run(...) + raise TaskEnd            ← 任务必须主动结束
```

异常出口（`script.py` 的 `run()`）：

| 异常 | 后果 |
|---|---|
| `TaskEnd` | 正常结束 |
| `GameNotRunningError` | 转 `Restart` 任务 |
| `GameStuckError` / `GameTooManyClickError` / `GameBugError` | 记一次失败 |
| `GamePageUnknownError` | 转 `Restart` + `device.sleep(10)` |
| `ScriptError` / `RequestHumanTakeover` / 其他 `Exception` | **`exit(1)` 杀掉整个进程** |

同一个任务连续失败 3 次 → `logger.critical` + 推送通知 + `exit(1)`。

---

## 4. 资源与规则系统：JSON → `assets.py`

这是本项目最特殊、也最容易踩坑的地方：**`assets.py` 不是手写的，是从同目录的 JSON 编译出来的**。

```
tasks/Orochi/o/image.json  ──[dev_tools/assets_extract.py]──▶  tasks/Orochi/assets.py
   (你改这里)                                                    (不要手改)
```

### 4.1 五类规则文件

一个 JSON 文件的顶层是 **list** 或 **dict**，生成器只看 `data[0]` 的字段来判断它是什么类型：

| 类型 | 顶层结构 | 判据（`dev_tools/assets_extract.py:293-359`） | 生成 |
|---|---|---|---|
| image | `list` | 含 `imageName` | `I_xxx = RuleImage(...)` |
| click | `list` | `len(item) == 4` | `C_xxx = RuleClick(...)` |
| long_click | `list` | 含 `duration` | `L_xxx = RuleLongClick(...)` |
| swipe | `list` | 含 `mode` 且 `len(item) == 5` | `S_xxx = RuleSwipe(...)` |
| ocr | `list` | 含 `keyword` | `O_xxx = RuleOcr(...)` |
| list | `dict` | dict 且含 `name` | `L_xxx = RuleList(...)` |

⚠️ **`RuleLongClick` 和 `RuleList` 共用 `L_` 前缀**（生成器 `:129` 与 `:242`），只能靠右边的类名区分。

### 4.2 字段 ↔ 生成结果

**image**（`o/image.json`）：

```json
[
  {
    "itemName": "orochi_check_10",
    "description": "御魂十层检查标志",
    "roiFront": [440, 40, 400, 100],
    "roiBack": [440, 40, 400, 100],
    "threshold": 0.8,
    "method": "Template matching",
    "imageName": "orochi_check_10.png"
  }
]
```

生成：

```python
I_OROCHI_CHECK_10 = RuleImage(roi_front=(440,40,400,100), roi_back=(440,40,400,100),
                              threshold=0.8, method="Template matching",
                              file="./tasks/Orochi/o/orochi_check_10.png")
```

- `file` 的目录 = **JSON 文件所在目录**；`imageName` 是**带扩展名的文件名**。
- 图片必须和 JSON 放在一起（或者用子目录的相对路径写进 `imageName`）。

**click**（恰好 4 个键）：

```json
[{ "itemName": "boss_detail_close", "description": "关闭首领详情",
   "roiFront": [1182, 73, 47, 43], "roiBack": [1182, 73, 47, 43] }]
```

→ `C_BOSS_DETAIL_CLOSE = RuleClick(roi_front=..., roi_back=..., name="boss_detail_close")`

**long_click**（5 个键，多 `duration`，单位秒）→ `L_xxx = RuleLongClick(..., duration=0.5, name=...)`

**swipe**（5 个键，多 `mode`，通常是 `"default"`）：

```json
[{ "itemName": "to_abyss", "description": "右侧滑到底",
   "roiFront": [1200, 400, 30, 200], "roiBack": [600, 400, 30, 200], "mode": "default" }]
```

**ocr**（7 个键）：

```json
[{ "itemName": "fire", "description": "挑战按钮",
   "roiFront": [1135, 599, 85, 49], "roiBack": [1123, 570, 106, 100],
   "mode": "Single", "method": "Default", "keyword": "挑战" }]
```

→ `O_FIRE = RuleOcr(roi=(...), area=(...), mode="Single", method="Default", keyword="挑战", name="fire")`
注意 **`roiFront → roi`、`roiBack → area`**（OCR 的形参名和图片规则不一样）。

**list**（顶层是 dict）：

```json
{
  "name": "layer_list",
  "description": "层数列表",
  "direction": "vertical",
  "type": "ocr",
  "roiBack": [126, 107, 79, 593],
  "list": [
    { "itemName": "layer_1", "roiFront": [160, 110, 60, 40] },
    { "itemName": "layer_2", "roiFront": [160, 200, 60, 40] }
  ]
}
```

生成器会用所有 `roiFront` 的**平均宽高**算 `size`，并展开出 `array=[...]`。

### 4.3 命名规则

- 变量名 = 前缀 + `itemName.upper()`（`name_transform`，`:28-40`）。
- 类名 = `<任务目录名>Assets`，例如 `tasks/Orochi/` → `class OrochiAssets`，`tasks/Component/GeneralBattle/` → `GeneralBattleAssets`。
- `RuleImage.name = Path(file).stem.upper()`，所以**图片文件名本身就是资产名**（`o_orochi.png` → `O_OROCHI` 的语义来源）。

### 4.4 重跑生成器

```powershell
cd D:\script-dev\yys-script-dev\oas
.\.venv\Scripts\python.exe dev_tools\assets_extract.py
```

行为（`AllAssetsExtractor`，`dev_tools/assets_extract.py:403-421`）：

- 遍历 `tasks/*/` 的所有目录，**剔除含 `Component` 的**，再把 `tasks/Component/*/` 加进列表；
- 对每个任务目录 `rglob('*.json')`，跳过路径里含 `temp` 的文件；
- **重写该目录下的 `assets.py`**——所以一次运行会重建**所有**任务的 `assets.py`。跑之前先 `git status` 确认工作区干净，跑完 `git diff` 看有没有意外变更。
- 某个任务目录下没有任何 JSON 时，会写出 `pass` 占位并打 error 日志。

### 4.5 标注工具（annotator）

不想手写 ROI 时用它：`module/server/tool.py`（62 KB）+ `module/server/tool_router.py`，路由前缀 **`/tool/annotator`**：

- 页面：`GET /tool/annotator`；
- 会话/截图：`/annotator/api/session`、`/annotator/api/emulator/{start|stop|status|capture}`；
- 规则：`/annotator/api/rules/{schema|load|source|test|save}`、`/annotator/api/rules/image-preview`；
- 图片：`/annotator/api/images/{upload|delete-batch|clear}`、`/annotator/api/images/crop-save`。

它直接读写 `tasks/*/` 下的 JSON 和 png，**能写源码**（`rules/source/create`、`source/delete`）。配合 `module/server/app.py:36-42` 的 `CORSMiddleware(allow_origins=["*"], allow_credentials=True)`，**只在本机用，不要把端口暴露到局域网**。

---

## 5. 最小改动：一个按钮点不到

这是日常最高频的工作（游戏 UI 一更新就要做）：

1. **抓一张当前的截图**（annotator 的 `capture`，或从 `log/error/<时间戳>/` 里找最近一帧）。
2. **找到这个按钮对应的 JSON 条目**：
   ```powershell
   # 在整个 tasks 下搜资产名
   rg -n "boss_detail_close" tasks
   ```
   搜到的通常是 `tasks/<X>/**/click.json`。
3. **在 1280×720 的坐标系里重新框 `roiFront`**（`roiBack` 一般同步改，或整体放宽一圈）。
4. **重跑生成器**：`python dev_tools\assets_extract.py`。
5. **验证**：
   ```powershell
   & .\.venv\Scripts\python.exe -c "from tasks.Orochi.assets import OrochiAssets; print(OrochiAssets.C_BOSS_DETAIL_CLOSE.roi_front)"
   ```
   然后启动 GUI 跑这个任务，看 `log/` 里对应配置名的日志。

三个常见"改了没用"的原因：

| 现象 | 原因 |
|---|---|
| 改了 JSON 还是旧行为 | 忘了跑 `assets_extract.py` |
| 手改了 `assets.py`，下次跑生成器就没了 | `assets.py` 是生成物 |
| 模拟器上能匹配，PC 客户端不能 | 桌面模式 ROI 要多 2 px padding（`module/atom/image.py` 的 `DESKTOP_ROI_MATCH_PAD = 2`） |

---

## 6. 写一个新任务

以新增一个假想任务 `NewTask` 为例。**四个文件 + 两个登记点**，缺一个就会出现"任务跑不了 / 界面里看不到 / 配置不生效"。

### 6.1 目录

```
tasks/NewTask/
├── config.py        # pydantic 配置
├── script_task.py   # 入口：class ScriptTask
├── page.py          # 可选：接入图导航
├── o/               # 模板图 + 规则 JSON（通常放这里）
│   ├── new_task_button.png
│   └── image.json / click.json / ocr.json …
└── assets.py        # 生成物，先空着，跑生成器产生
```

### 6.2 `config.py`

```python
from pydantic import Field

from tasks.Component.config_base import ConfigBase, Time
from tasks.Component.config_scheduler import Scheduler


class NewTask(ConfigBase):
    scheduler: Scheduler = Field(default_factory=Scheduler)   # 必须有：enable / next_run / priority
    limit_count: int = Field(default=10, description='limit_count_help')
    limit_time: Time = Field(default=Time(minute=30), description='limit_time_help')
    enable_buff: bool = Field(default=True, description='enable_buff_help')
```

约定：

- 一律继承 `tasks/Component/config_base.py:84` 的 `ConfigBase`；
- 每个字段都带 `description='<key>_help'`，这是 GUI 里的提示文案 key（见 §7.5）；
- 加约束用 `ge= / le=`（`ConfigBase.__init__` 对越界会**回退默认值并 warning**，不会崩，`:94-112`）。

### 6.3 登记到 `ConfigModel`（必须）

`module/config/config_model.py`：

```python
# 顶部（:4-:83 那一堆 import 里挑位置）
from tasks.NewTask.config import NewTask

# 类里（跟 orochi: Orochi = ... 并列）
new_task: NewTask = Field(default_factory=NewTask)
```

字段名用**下划线小写**，`config.new_task.limit_count` 才能取到。`ConfigModel.type('new_task')` 通过 `__annotations__` 反查类名，所以类名和字段名要对应。

### 6.4 登记到 GUI 菜单（必须）

`module/config/config_menu.py:15-46` 里把 `'NewTask'` 加到对应分组的列表：

```python
'Daily Task': ['DailyTrifles', 'AreaBoss', 'NewTask', ...],
```

不登记 = GUI 左侧菜单里没有这个任务（但调度器仍能跑）。

### 6.5 `page.py`（可选，但推荐）

```python
from tasks.GameUi.default_pages import page_exploration
from tasks.GameUi.page_definition import Page
from tasks.GlobalGame.assets import GlobalGameAssets
from tasks.NewTask.assets import NewTaskAssets

page_new_task = Page(NewTaskAssets.I_NEW_TASK_CHECK)
page_new_task.connect(page_exploration, GlobalGameAssets.I_UI_BACK_YELLOW,
                      key="page_new_task->page_exploration")
page_exploration.connect(page_new_task, NewTaskAssets.I_GOTO_NEW_TASK,
                         key="page_exploration->page_new_task")
```

只要文件放在 `tasks/NewTask/page.py`，`PageRegistry.load_all_pages()`（`tasks/GameUi/registry.py:70`）会自动 import，**不需要任何中央登记**。

### 6.6 `script_task.py`

```python
import datetime

from module.exception import TaskEnd
from module.logger import logger
from tasks.base_task import BaseTask
from tasks.Component.GeneralBattle.general_battle import GeneralBattle
from tasks.GameUi.game_ui import GameUi
from tasks.NewTask.assets import NewTaskAssets
from tasks.NewTask.config import NewTask


class ScriptTask(GeneralBattle, GameUi, NewTaskAssets):
    def run(self):
        cfg: NewTask = self.config.new_task

        # 1) 走到目标页面（图导航）
        self.goto_page(self.pages.page_new_task)

        # 2) 主循环
        count, limit = 0, cfg.limit_count
        while count < limit:
            if not self.appear(self.I_NEW_TASK_START):
                logger.warning('未找到开始按钮，退出')
                break
            self.click(self.C_NEW_TASK_START)

            # 3) 需要打一场就用战斗组件
            if not self.run_general_battle(config=None, buff=None):
                break
            count += 1

        # 4) 写回调度器
        self.set_next_run(task='NewTask', finish=True, success=True)
        raise TaskEnd
```

要点：

- **`run()` 必须以 `raise TaskEnd` 结束**，否则调度器认为任务没跑完。
- `self.config` 是整个 `ConfigModel`，取本任务配置用 `self.config.new_task`（下划线）。
- `BaseTask` 提供 `appear / appear_then_click / ocr_appear / click / swipe / list_find / wait_until_* / ui_*`；**没有 `long_click()`**，长按请 `self.click(self.L_XXX)`（`click()` 接受 `RuleClick/RuleLongClick/RuleImage/RuleOcr`）。
- 被 `@interval_timer` 包裹的方法在 `limit` 秒内重复调用**直接返回缓存值**——"明明条件变了却没反应"先怀疑这个。
- 资产的类名来自 `assets.py` 的类定义，`class ScriptTask(..., NewTaskAssets)` 之后就能 `self.I_XXX`。

### 6.7 联调

```powershell
# 生成 assets（先确保 git 干净）
.\.venv\Scripts\python.exe dev_tools\assets_extract.py

# 语法与导入
.\.venv\Scripts\python.exe -c "from tasks.NewTask.script_task import ScriptTask; print('ok')"

# 配置能否反序列化（会生成 config/*.json 的新字段）
.\.venv\Scripts\python.exe -c "from module.config.config import Config; c=Config('oas1'); print(c.new_task.limit_count)"
```

然后在 GUI 里启动，`NewTask` 出现在菜单里就说明三处登记都通了。

---

## 7. 配置系统

### 7.1 `ConfigBase` 与可用类型

`tasks/Component/config_base.py`：

| 类型 | 定义处 | GUI 控件 |
|---|---|---|
| `bool` / `int` / `float` / `str` | 原生 | 开关 / 数字框 / 输入框 |
| `Time` | `:66`，`%H:%M:%S` | 时间选择 |
| `DateTime` | `:61`，`%Y-%m-%d %H:%M:%S` | 日期时间 |
| `TimeDelta` | `:56`，`BeforeValidator(datadelta_validator)` + `format_timedelta` | 天+时分秒 |
| `MultiLine` | `:52`，`Annotated[str, WithJsonSchema({'type': 'multi_line'})]` | 多行文本 |
| `Enum(str, Enum)` | 各任务 `config.py` | 下拉框 |

**只有这些类型能被 GUI 正确渲染**：`module/server/script_router.py:124` 收到 `types` 参数后按 `integer / number / boolean / string / date_time / time_delta / time` 逐个强转，不认识的一律原样透传（`case _: pass`），非法值抛 `HTTPException(400, 'Argument type error: ...')`。

### 7.2 配置怎么变成 GUI 控件（链路）

```
GET /script/{name}/{task}/args
  → MainManager.config_cache(name).model.script_task(task)      # script_router.py:120
  → ConfigModel.gui_args(task)  → json.dumps(task_gui.schema())  # config_model.py:202-224
  → 前端按 JSON Schema 逐字段渲染
PUT /script/{name}/{task}/{group}/{argument}/value?types=...
  → 类型强转 → ConfigModel.script_set_arg(...)                   # script_router.py:124-155
```

所以**在 `tasks/<X>/config.py` 里加一个字段，GUI 会自己长出一个控件**，不用改前端、不用改 `args.json`。
唯一的特例处理：`Scheduler.success_interval / failure_interval` 的 schema `type` 被强行改成 `'string'`（`config_model.py:214-224`）。

### 7.3 保存语义（重要）

`ConfigModel.__setattr__`（`config_model.py:170-179`）：**每给配置字段赋一次值，就立刻 `logger.info('auto save config')` + `save()` 落盘**。

后果：

- 不要在循环里写 `self.config.new_task.limit_count = i`——那是 N 次磁盘写入；
- 想临时改值，用局部变量；
- `save()` 走 `write_json(self.config_name, self.model_dump())`，所以 JSON 里是**全量**的当前模型。

### 7.4 `Scheduler`（每个任务都有）

`tasks/Component/config_scheduler.py`：

```python
enable: bool = False
next_run: DateTime = DateTime.fromisoformat("2023-01-01 00:00:00")
priority: int = 5
success_interval: TimeDelta = TimeDelta(days=1)
failure_interval: TimeDelta = TimeDelta(days=1)
server_update: Time = Time(hour=9)
delay_date: int = 1          # 1-31
float_time: Time = Time(hour=0)
```

任务结束时用 `self.set_next_run(task='Xxx', finish=True, success=True, server=..., target=...)` 写回下一次运行时间，内部调用 `config.task_delay(...)`。

### 7.5 i18n（两套，别混）

| 位置 | 用途 | 怎么改 |
|---|---|---|
| `assets/i18n/zh-CN.json`、`en-US.json` | **任务/配置项文案**（`xxx_help`、任务名） | 直接编辑 JSON |
| `module/config/i18n/zh_CN.qm` / `en_US.qm`（源文件 `zh_CN.xml`） | **Qt/QML 界面翻译** | 编辑 `.ts`/`.xml`，用 Qt Linguist 编译成 `.qm`；`context` 就是对应 qml 文件名 |

改完 `zh-CN.json` 要重启 GUI 才看得到。

---

## 8. GameUi 图导航（dev 分支的重点）

完整说明见 `tasks/GameUi/USAGE.md`。这里只给"够用"的版本。

### 8.1 概念

| 概念 | 说明 |
|---|---|
| `Page(recognizer, priority=50, cost=..., category=..., key=..., name=..., register=True)` | 一个界面 = 一个 Page |
| `recognizer` | `RuleImage` / `RuleOcr` / `any_of(...)` / `all_of(...)` / `not_(...)` / 自定义 `def check(task) -> bool` |
| `page_a.connect(page_b, action, key="a->b", cost=...)` | 有向边；`action` 可以是 `RuleClick` 或 `sequence(...)` / `conditional_action(cond, action)` |
| `priority` | 1-100，**越高越先被判定**（越界自动 clamp 并 warning）；默认 50 |
| `cost` | 走这条边的代价，默认 1；用于让导航绕开又慢又不稳的路 |
| 四阶段 hook | `on_enter_success` / `on_enter_failure` / `on_leave_success` / `on_leave_failure` |
| `NavigatorSession` | **任务级**运行态（`tasks/GameUi/session.py`），跨任务不共享 |
| `PageRegistry.load_all_pages()` | `registry.py:70` 自动 import 所有 `tasks/*/page.py` |
| `goto_page(dest)` | Dijkstra 规划；每步 2 帧确认；单条边连失 3 次触发关弹窗；超时抛 `GamePageUnknownError` |

### 8.2 真实样例（`tasks/Orochi/page.py` 全文 16 行）

```python
from tasks.GameUi.default_pages import page_exploration, page_soul_zones, page_shikigami_records
from tasks.GameUi.matcher import any_of
from tasks.GameUi.page_definition import Page
from tasks.GlobalGame.assets import GlobalGameAssets
from tasks.Orochi.assets import OrochiAssets

page_orochi = Page(any_of(OrochiAssets.I_OROCHI_CHECK_10, OrochiAssets.I_OROCHI_CHECK_11,
                          OrochiAssets.I_OROCHI_CHECK_12, OrochiAssets.I_OROCHI_CHECK_13))
page_orochi.connect(page_exploration, GlobalGameAssets.I_UI_BACK_YELLOW, key="page_orochi->page_exploration")
page_soul_zones.connect(page_orochi, OrochiAssets.I_OROCHI, key="page_soul_zones->page_orochi")
page_orochi.connect(page_shikigami_records, OrochiAssets.I_SHI_RECORDS,
                    key="page_orochi->page_shikigami_records", cost=2)
page_shikigami_records.connect(page_orochi, GlobalGameAssets.I_UI_BACK_YELLOW,
                               key="page_shikigami_records->page_orochi", cost=2)
```

### 8.3 category 与构图范围

- 不传 `category` 时按**文件路径**推断；`tasks/GameUi/` 下的页面默认 `global`。
- 运行时构图用"**当前页分类 + 目标分类 + `global`**"；当前页未知时退化为"目标分类 + `global`"。
- 识别用"**本任务分类 + 目标分类 + `global`**"。
- 所以：跨任务的公共界面（主界面、探索、商店…）全部登记在 `tasks/GameUi/default_pages.py`，任务私有页面留在自己目录。

### 8.4 迁移现状（写新代码时的判断依据）

- 全仓 **只有 6 个 `page.py`**：`tasks/GameUi/page.py`(2878 B)、`tasks/ActivityShikigami/page.py`(4017)、`tasks/Exploration/page.py`(2460)、`tasks/Orochi/page.py`(1028)、`tasks/OtherWorldTwilight/page.py`(631)、`tasks/DailyTrifles/page.py`(471)。
- `Page(` 出现 110 处，`Transition(` 只有 2 处 → 新的 `connect()` API 是主流，旧 `page_x.link(...)` 在部分 `page.py` 里已被整段注释。
- **结论**：新任务建议用 `Page + connect`；改造老任务时别一次性全搬，先在 `goto_page` 里替换掉一段硬编码流程。

已废弃（见到就换）：`ui_goto` / `ui_goto_page` / `ui_get_current_page` / `try_close_unknown_page` / `run_additional`，旧字段 `ui_current` / `ui_close` / `links`。

---

## 9. 战斗复用（`tasks/Component/GeneralBattle/`）

绝大多数"打一场"的需求都走这里，不要自己写战斗循环。

| 文件 | 作用 |
|---|---|
| `general_battle.py`（29 KB） | `GeneralBattle` mixin，21 个方法 |
| `battle_wait.py`（71 KB，仓库最热的文件，近 90 天改 25 次） | 战斗中的结算/奖励/翻牌判定，最脆弱 |
| `config_general_battle.py` | `GeneralBattleConfig`：锁阵容、预设队伍、绿标、随机点击 |
| `battle.py` | 战斗相关的原子动作 |
| `gb/` `gw/` `finish_click.json` | 规则 JSON + 模板图 |

主要入口：

```python
self.run_general_battle(config=None, buff=None) -> bool
    # buff 可以是单个 BuffClass 或 list[BuffClass]（御魂加成 / 觉醒加成 / 金币经验加成）
self.battle_before(buff, config, timeout=5)
self.run_general_battle_back(config=None, exit_four=False)   # 战斗后退出到四人队界面
self.battle_wait(random_click_swipt_enable) / self.battle_wait_v2(...)
self.is_in_battle() / self.is_in_real_battle() / self.is_in_prepare()
self.green_mark(enable, mark_mode, ...) / self.green_mark_name(name)
self.switch_preset_team(enable, preset_group, preset_team)
self.exit_battle(skip_first=False)
```

`GeneralBattleConfig` 的字段（`config_general_battle.py`）：`lock_team_enable`、`preset_enable` / `preset_group`(1-7) / `preset_team`(1-5)、`green_enable` / `green_mark` / `green_mark_type` / `green_mark_name`、`random_click_swipt_enable`。

典型用法见 `tasks/Orochi/script_task.py`：先 `switch_soul` 换御魂 → 开加成 → 按 `user_status` 分派 `LEADER/MEMBER/ALONE` → 调战斗 → 关加成 → `set_next_run`。

---

## 10. 设备层（`module/device/`）

### 10.1 组合结构

```python
class Device(DesktopDevice, Platform, Screenshot, Control, AppControl)
```

- `Screenshot`（`screenshot.py:289`）支持 8 种后端：`ADB / ADB_nc / uiautomator2 / DroidCast / DroidCast_raw / scrcpy / window_background / nemu_ipc`；
- `screenshot_method: 'auto'` 时跑 `run_simple_screenshot_benchmark()` **实测选最快**的；
- 桌面模式走 `method/desktop_impl.py`（1,146 行，纯 mixin `DesktopWindow`），用 Win32 消息驱动《阴阳师》PC 客户端，窗口标题 `('阴阳师-网易游戏', '阴阳师-MuMu模拟器专版')`，可通过 `script.desktop.window_title` 覆盖。

### 10.2 加一种截图后端

1. `module/device/screenshot.py` 里 `screenshot_methods` 字典加 `'my_method': self.screenshot_my_method`；
2. 实现 `def screenshot_my_method(self) -> np.ndarray`，返回 **BGR 的 1280×720** 数组；
3. 配置里把 `script.device.screenshot_method` 设成 `my_method`（或留在 `auto` 让 benchmark 决定）。

### 10.3 分辨率硬约束

全流程固定 **1280×720**：

- `screenshot.py:241` `logger.critical('Please set emulator resolution to 1280x720')`；
- `screenshot.py:245` `return self.image.shape == (720, 1280, 3)`；
- 桌面模式 `desktop_impl.py:1007 desktop_window_set_size(width=1280, height=720)`，失败时提示"请以管理员身份运行 OAS，或手动把游戏窗口设为 1280x720"。

任何自定义截图/缩放逻辑都必须回到这个尺寸，否则所有 ROI 全部失效。

### 10.4 多开（一个配置一个实例）

- 每个 `config/<name>.json` = 一个 `ScriptProcess` = 一个模拟器/窗口 + 一个 zerorpc 端口；
- 桌面客户端多开用档案内的 `oas_instance.json` 认领窗口，PID 只存在于运行时，不写配置；
- 排队靠 `module/config/instance_guard.py`：状态文件 `log/.queue_state.json`，`STALE_TIMEOUT = 300`（心跳超 5 分钟视为崩溃），`FileLock` 保证互斥。**不要手工删这个文件**，否则多开状态错乱。

---

## 11. OCR（`module/ocr/`）

- 引擎：`ppocr-onnx 0.0.3.9` 包装成 `module/ocr/ppocr.py: TextSystem(ppocronnx.predict_system.TextSystem)`，并替换了 `sorted_boxes`（对齐 PaddleOCR 2.6 的行内排序行为）；
- 部署：`module/ocr/rpc.py` 用 `multiprocessing.Process` + zerorpc 起**独立 OCR 进程**，默认端口 `22268`（`host` 绑 `0.0.0.0`），由 `ensure_ocr_server_started()` 拉起、`shutdown_ocr_server()` 关闭；
- `RuleOcr.mode`：`Single`（是否出现某词）/ `Digit`（单数字）/ `DigitCounter`（`x/y` 形式的计数）/ `Full`（整块文本）/ `Duration`（时长）。

调试 OCR：

```powershell
& .\.venv\Scripts\python.exe -c "from module.ocr.rpc import ensure_ocr_server_started; ensure_ocr_server_started()"
```

关键词识别不准时，优先调 `roi`（识别框）而不是阈值——OCR 没有阈值，只有框和关键字。

---

## 12. 服务端与前端

### 12.1 路由全景（`module/server/`）

| 前缀 | 文件 | 内容 |
|---|---|---|
| `/home` | `home_router.py` | `/test`、`/home_menu`、`POST /notify_test`、`/kill_server`、`/update_info`、`/execute_update`、`PUT /chinese_translate`、`/additional_translate`、`/export_diagnostic` |
| `/script` | `script_router.py` | 配置 CRUD、`/{name}/{task}/args`、`PUT …/{group}/{argument}/value`、`/{name}/start|stop`、`/{name}/{task}/sync_next_run` |
| `/tool` | `tool_router.py` | `/annotator/*` 全套标注 API |

两个**未实现的 SSE 桩**：`GET /script/{name}/state` 和 `/{name}/log` 目前只 `yield "data: Hello, SSE!"` / `"data: log"`，每秒一次（`script_router.py:172-199`）。
GUI 的实时状态走的是**另一条路**：`ScriptProcess` 的 `update_queue` + `gui_update_task` 回调（`module/gui/process/script_process.py`）。

其他文件：`main_manager.py`（`mm` 单例，管所有 `ScriptProcess`）、`config_manager.py`（配置文件的新建/复制/改名/删除）、`diagnostic.py`（导出诊断包）、`updater.py`（自更新）、`annotator_rule_schema.py`（标注工具的规则 schema）。

### 12.2 加一个 HTTP 接口

1. 在对应的 `*_router.py` 里加 `@script_app.get('/xxx')`；
2. 路由对象在 `module/server/app.py` 里已经 `include_router`，不用改装配；
3. 需要长时间任务就 `async def`，注意别在事件循环里 `time.sleep`。

### 12.3 改前端

- QML：`module/gui/qml/**`，入口 `app.qml`；
- 上下文对象：`module/gui/context/{add_config, setting, process_manager, utils}.py`（`gui.py` 里注入给 QML）；
- 自定义 QML 类型：`qml_register_type(PaintImage, 'PaintImage')`、`qml_register_type(RuleFile, 'RuleFile')`（`gui.py`）；
- ⚠️ `module/gui/res_rcc.py` 与 `res_rc.py` **各 42,912 行、内容重复**，是 `pyside6-rcc` 的产物。**改 UI 一般不需要重编译**；只有新增资源（图片/字体/qml 之外的二进制）时才要重跑 rcc，且先 `grep` 确认哪个被 import（当前是 `res_rcc`）。

---

## 13. 调度 / 多开 / 风控

### 13.1 三种排队规则（`module/config/scheduler.py`，96 行）

| 规则 | 行为 |
|---|---|
| `ScheduleRule.FILTER` | 用 `Filter(regex=r"(.*)", attr=["command"])` 按 `ConfigManual.SCHEDULER_PRIORITY` 的字符串过滤/排序 |
| `ScheduleRule.FIFO` | 按 `next_run` 升序；**`Restart` 永远被插到最前**（remove + insert(0)） |
| `ScheduleRule.PRIORITY` | 按 `priority` 分组，组内 FIFO，再按组名排序合并 |

`SCHEDULER_PRIORITY` 在 `module/config/config_manual.py`，形如
`Restart > SoulsTidy > KekkaiUtilize > ... > TrueOrochi > RichMan > MetaDemon > ...`。
想调整任务顺序就改这个字符串（用 `>` 分隔），不用改调度器代码。

已知无害瑕疵：`priority()` 第 75 行的 `sorted(...)` 结果被丢弃。

### 13.2 让任务"下一次什么时候跑"

- 任务内：`self.set_next_run(task='Xxx', finish=True, success=True, server=..., target=...)`；
- 外部触发：`PUT /script/{name}/{task}/sync_next_run?target_dt=...`（内部 `config.task_delay` + `config.get_next()` + `broadcast_state`）；
- 间隔由 `scheduler.success_interval` / `failure_interval`（`TimeDelta`）决定，失败时用 `failure_interval`。

### 13.3 风控与排队

- `module/config/anti_ban.py:6 class AntiBanGuard`：休息窗口（`anti_ban_guard`，`script.py` 里在 `loop()` 中被检查）；
- `module/config/instance_guard.py`：多开 token 排队，见 §10.4。

---

## 14. 调试与排错

### 14.1 日志在哪

| 路径 | 内容 |
|---|---|
| `log/<配置名>.log` | 主日志（rich 彩色，按配置分文件） |
| `log/error/<时间戳>/` | 最近 60 帧截图 + 打码后的日志（`script.py:101 save_error_log()`） |
| `log/.queue_state.json` | 多开排队状态（别手删） |

排查"识别不到"最快的路径：去 `log/error/<最新>/` 找那一帧，量一下实际像素坐标，对比 `assets.py` 里的 `roi_front`。

### 14.2 常用自检

```powershell
cd D:\script-dev\yys-script-dev\oas
$py = ".\.venv\Scripts\python.exe"

& $py -c "import script; print('script ok')"
& $py -c "import module.config.config_model as m; print('config ok')"
& $py server.py --help
$env:QT_QPA_PLATFORM="offscreen"; & $py gui.py     # 无头跑 GUI，看 QML 报错，Ctrl+C 结束
& $py -m pytest tests -q --ignore=tests/tasks/Component/GeneralBattle/test_battle_wait.py
```

测试现状：`tests/` 7 个文件，`43 passed + 16 subtests`。`tests/tasks/Component/GeneralBattle/test_battle_wait.py` **在 dev 分支就是坏的**（`ImportError: cannot import name '_DEFAULT_PER_BATTLE'`），测试文件混用 `unittest` 与 `pytest`，`.github/workflows/` 里**没有任何测试步骤**——所以别指望 CI 帮你挡回归。

### 14.3 常见报错对照

| 报错 | 原因 / 处理 |
|---|---|
| `Please set emulator resolution to 1280x720` | 分辨率不对（§10.3） |
| `ModuleNotFoundError: No module named 'pkg_resources'` | `setuptools` 被升到 84.x，降回 `80.10.2` |
| `ImportError: cannot import name '_DEFAULT_PER_BATTLE'` | 已知坏测试，忽略该文件 |
| 识别率突然全崩 | 游戏 UI 改版 → 重抓图 + 重跑 `assets_extract.py` |
| 改了 JSON 不生效 | 忘跑生成器（§4.4） |
| 任务跑一半整个进程退出 | 撞上 `exit(1)` 分支（§3），看日志末尾的异常类型 |
| 配置读不到 / 日志路径怪 | cwd 不是仓库根（§1） |

---

## 15. 提交与协作

- 提交信息跟随仓库风格：`fix(<任务名>): <一句话>` / `feat(<任务名>): <一句话>`，例如
  `fix(MysteryShop): 蓝票按单价判断，高于 85 勾玉不买`、`fix(GameUi): 兼容商店两种招牌图片`。
- 典型 PR = 追一次游戏 UI 更新：改 `tasks/<X>/*.json` + 重跑生成器 + 少量 `script_task.py`/`battle_wait.py` 调整。注意同时**清理孤立资产**（删图、删 JSON 条目）。
- 仓库有大量 **agentic workflow**（`.github/workflows/issue-*`、`pr-*`、`weekly-report` 等）用于 issue/PR 自动化，但**没有 CI 测试门禁**。
- 上游是 `runhey/OnmyojiAutoScript`（GPLv3），二开建议 `origin` = 自己 fork、`upstream` = runhey。

---

## 16. 陷阱清单

| # | 陷阱 | 说明 |
|---|---|---|
| 1 | `assets.py` 是生成物 | 手改会被覆盖；只改 JSON 不重跑生成器则不生效 |
| 2 | 生成器会重写**所有**任务 | 跑前 `git status` 干净，跑后 `git diff` 复核 |
| 3 | `L_` 前缀撞车 | `RuleLongClick` 与 `RuleList` 共用，只能看类名 |
| 4 | `exit(1)` 遍地 | 未捕获异常杀掉整个进程，不只是当前任务 |
| 5 | 配置赋值即落盘 | 别在循环里写 `config.xxx = ...` |
| 6 | 1280×720 硬约束 | 任何分辨率换算都会让 ROI 失效 |
| 7 | 桌面模式 ROI 要 +2 | `DESKTOP_ROI_MATCH_PAD`，模拟器是 0 |
| 8 | `interval_timer` 缓存 | 同方法在 `limit` 秒内返回旧值 |
| 9 | 不要 `pip install -e .` | 没有 `pyproject.toml` / `setup.py`，不是可安装包 |
| 10 | `module/config/argument/` 大部分是死代码 | 8 个 schema 只有 `args.json` 还被引用；`menu.json`/`task.yaml`/`gui.yaml`/`override.yaml`/`default.yaml` 全仓 0 引用 |
| 11 | `ConfigUpdater.update_config()` 是 `pass` | 老配置文件不会自动迁移，新字段靠 pydantic 默认值 |
| 12 | `/tool/annotator` 能写源码 | 配合 CORS `*`，只在本机暴露 |
| 13 | 17 处裸 `except:` | 错误被静默吞掉时先 `rg "except:"` |
| 14 | 165 处 `time.sleep` | 调度是同步阻塞的，别在任务里混 asyncio |
| 15 | 别动 `requirements.txt` | 它是 `pip-compile` 产物，改 `requirements-in.txt` 后重生成 |

---

## 17. 关键文件索引

| 文件 | 行数/大小 | 什么时候看它 |
|---|---|---|
| `script.py` | 755 行 | 调度循环、异常映射、zerorpc 接口 |
| `tasks/base_task.py` | 857 行 | 所有感知/动作 API 的签名与语义 |
| `tasks/GameUi/USAGE.md` | 347 行 | 图导航的权威说明 |
| `tasks/GameUi/page_definition.py` | — | `Page` / `Transition` 的定义 |
| `tasks/GameUi/navigator.py` | 896 行 | Dijkstra、边惩罚、未知页关闭 |
| `tasks/GameUi/default_pages.py` | 376 行 | 全局页面与边（新增公共界面看这里） |
| `tasks/Component/config_base.py` | 114 行 | `ConfigBase` 与 `Time/DateTime/TimeDelta/MultiLine` |
| `tasks/Component/config_scheduler.py` | 34 行 | `Scheduler` 字段 |
| `tasks/Component/GeneralBattle/general_battle.py` | 29 KB | 战斗复用入口 |
| `module/atom/image.py` | — | `RuleImage` 匹配语义、ROI padding |
| `module/config/config_model.py` | 496 行 | 配置模型、`gui_args`、`save` |
| `module/config/config_menu.py` | 68 行 | GUI 菜单分组（新增任务要登记） |
| `module/config/scheduler.py` | 96 行 | 三种排队规则 |
| `module/device/screenshot.py` | 289 行 | 截图后端与 1280×720 校验 |
| `module/device/method/desktop_impl.py` | 1,146 行 | PC 客户端窗口控制 |
| `module/server/app.py` + `script_router.py` | 126 + 236 行 | HTTP 接口与配置读写 |
| `dev_tools/assets_extract.py` | 430 行 | JSON → `assets.py` 编译器 |
| `dev_tools/generate_requirements.py` | 1,865 B | 唯一记录 `PySide6==6.4.3` 的地方 |

---

## 附：一次完整改动的推荐节奏

```
1. 复现             跑一次任务，看 log/ 确认失败点（哪一步、哪张图）
2. 取证             从 log/error/<ts>/ 取那一帧，量像素坐标
3. 改 JSON          调 roiFront / roiBack / threshold / keyword
4. 生成             python dev_tools/assets_extract.py（先 git status 干净）
5. 自检             导入 assets 打印 roi；必要时 offscreen 跑 GUI
6. 实跑             启动 GUI 单独跑该任务，观察日志与截图
7. 提交             fix(<任务名>): 一句话；顺手删掉不再引用的图片/JSON 条目
```
