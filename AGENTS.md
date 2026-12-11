# AGENTS.md

本文件是全仓规则的唯一真源。子目录的 `AGENTS.md` 只补充该范围的规则，不得与本文件冲突。回答、方案和文档正文默认使用中文；代码、命令、路径和标识符保留原文。

## 1. 阅读顺序

1. 根 `AGENTS.md`（本文件）。
2. [docs/README.md](docs/README.md)：人员文档导航。
3. [.agents/README.md](.agents/README.md)：Agent 代码地图、事实和按任务读取入口。
4. 用户指定的需求、方案或当前任务相关代码。

文档规则见 [docs/文档治理/02-目录结构与命名规范.md](docs/文档治理/02-目录结构与命名规范.md) 和 [03-文档生命周期与更新门禁.md](docs/文档治理/03-文档生命周期与更新门禁.md)。`docs/` 是人员文档正本，`.agents/` 是 Agent 知识层，`.ai-work/` 是临时工作区。

## 2. 安全规则

- 未经明确允许，不删除文件，不覆盖重要配置文件。
- 不修改数据库数据或表结构。
- 不执行危险命令，不使用 `sudo` 或管理员权限。
- 不随意读取、输出或提交密钥、Token、密码、连接串、环境变量值和生产数据。
- 配置、日志、截图和文档中的敏感信息必须脱敏。
- 非必要不访问外部网站，不下载或执行未知脚本。
- 不伪造执行结果；未执行的测试、构建和部署必须明确说明。
- 需求不清或风险较高时先询问，不静默选择。

## 3. 命令与 Git

执行以下操作前必须取得明确允许：

- 安装或升级依赖。
- Docker、数据库、部署命令。
- 长时间运行命令。
- 可能改变系统状态或覆盖用户文件的命令。

- 不自动提交代码，不强制推送，不修改 Git 历史。
- 默认在当前分支和当前工作目录修改；未经明确要求，不创建新分支或 Git worktree。
- 现有暂存、未暂存和未跟踪修改属于用户；不回退、不覆盖，除非用户明确要求。

## 4. 项目硬规则

1. **服务端工作目录必须是 `oas` 仓库根**：`module/logger.py` 在 import 时执行 `os.chdir`，配置走 `Path.cwd()/"config"`。
2. **`tasks/*/assets.py` 是生成物**：修改 `tasks/*/**.json` 后必须运行 `python dev_tools\assets_extract.py`，不要手改 `assets.py`。
3. **任务 `run()` 必须以 `raise TaskEnd` 结束**，否则调度器会认为任务未完成。
4. **识别坐标基准是 1280×720**；其他分辨率直接判失败。
5. **`oas/config/deploy.yaml` 保持 `AutoUpdate: false` 和 `KeepLocalChanges: true`**，否则启动时可能被 `git pull` 覆盖。
6. **不要升级 `setuptools`**：当前钉在兼容版本；升级到移除 `pkg_resources` 的版本会导致 `adbutils` / `uiautomator2` 崩溃。
7. **不要使用 `oas/deploy/` 下的安装器或启动器**：它们期望整合包 `toolkit` 结构和 `./toolkit/python.exe`，当前仓库不满足。

新增任务至少登记三处：

| 位置 | 作用 |
| --- | --- |
| `oas/module/config/config_model.py` | 加 import 和 `Field(default_factory=...)`，否则配置读不到 |
| `oas/module/config/config_menu.py` | 加入菜单分组，否则 GUI / 客户端看不到 |
| `oas/tasks/<Name>/page.py` | 放入后由 `PageRegistry` 自动发现，无需中央登记 |

任务索引见 [docs/任务与功能索引.md](docs/任务与功能索引.md)。

## 5. 读什么、别读什么

优先读：

- `oas/script.py`、`oas/tasks/base_task.py`
- `oas/tasks/GameUi/USAGE.md`
- `oas/module/atom/image.py`
- `oas/module/config/scheduler.py`
- `oas/tasks/Orochi/{script_task,config}.py`

不要为了理解主流程而读取以下噪音：

- `oas/module/gui/res_rc.py`、`res_rcc.py`、`qml_rc.py`、`qml_rcc.py`
- `oas/tasks/**/assets.py`
- `oas/fluentui/`
- `oas/module/config/argument/*.yaml|json`（除 `args.json` 外多为死代码）

代码旁说明保留原位：`oas/tasks/GameUi/USAGE.md` 是图导航权威说明，任务 `README.md` 是该任务的局部说明；中心文档只链接，不复制。

## 6. 修改与验证

- 代码开发前说明目标、现状依据、修改范围、关键处理和验证方式；需求不清时先问。
- 只改当前任务相关文件，保持最小变更和现有风格，不重构无关代码。
- 修改前用 `rg` 确认引用点；报问题时给 `文件:行号`。
- 不重构 `module/` 存量风格，不“顺手”格式化大文件，不手改 `requirements.txt`（pip-compile 产物）。
- 不把 `python.exe` 当万能写盘工具；受限环境下写文件用文件工具。

验证命令：

```powershell
cd D:\script-dev\yys-script-dev\oas
$py = ".\.venv\Scripts\python.exe"
& $py -c "import script; print('ok')"
& $py -m pytest tests -q --ignore=tests/tasks/Component/GeneralBattle/test_battle_wait.py
```

未运行验证时，必须在结果中写明“未运行”及原因。

## 7. 文档治理

| 目录 | 用途 |
| --- | --- |
| `docs/` | 人员长期文档正本，纳入 Git |
| `.agents/` | Agent 代码地图、事实、风险和流程，纳入 Git |
| `.ai-work/` | 临时分析、评审、验证和交接材料，不纳入 Git |

- 同一主题只维护一份正文，其他入口链接，不复制段落。
- 每份长期文档顶部写状态、范围、最后核对时间和依据。
- 分析报告、评审记录带日期；长期文档名不带日期。
- 历史报告归档到 `docs/90-历史归档/`，归档后不作为当前依据。
- 临时材料按 `.ai-work/分析规划/`、`代码评审/`、`验证记录/`、`任务交接/`、`工具运行/` 分类。
- 代码、接口、配置、任务或启动方式变化时，按 [更新门禁](docs/文档治理/03-文档生命周期与更新门禁.md) 更新文档。

## 8. 文档指针

| 需要什么 | 文件 |
| --- | --- |
| 人员文档入口 | `docs/README.md` |
| 项目总览、目录、启动、改动边界 | `docs/项目总览与开发入口.md` |
| OAS 二次开发 | `docs/OAS开发指南.md` |
| OASX 客户端开发 | `docs/OASX开发指南.md` |
| 运行、端口、日志和常见问题 | `docs/运行与排障.md` |
| HTTP / WebSocket 接口 | `docs/接口与协议.md` |
| 任务目录与菜单分组 | `docs/任务与功能索引.md` |
| 图导航权威说明 | `oas/tasks/GameUi/USAGE.md` |
| Agent 代码地图与事实 | `.agents/README.md` |
| 文档治理规则与进度 | `docs/文档治理/00-任务清单与当前进度.md` |
