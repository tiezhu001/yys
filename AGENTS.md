# AGENTS.md

本文件是全仓规则的唯一真源。子目录的 `AGENTS.md` 只补充该范围的规则，不得与本文件冲突。回答、方案和文档正文默认使用中文；代码、命令、路径和标识符保留原文。

## 1. 按需定位

1. 遵守本文件和目标目录适用的 `AGENTS.md`，已注入的规则无需重读。优先看用户指定材料。
2. 已知文件、报错或功能名时，直接用 `rg -n` 查实现、调用方和相关测试。新增功能先找同模块的相似实现及注册点。
3. 不清楚模块时，查 [.agents/README.md](.agents/README.md) 对应行。仅当调用链跨模块或约束不明时，按关键词补读相关小节。能说明改动位置、影响范围和验证方式就停止扩读。
4. 不要批量加载 `docs/`、`.agents/` 或沿链接逐篇阅读。文档描述与实现有出入时，核对当前源码并指出差异。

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
6. **不要未经验证升级 `setuptools`**：`requirements.txt` 将其列为不安全依赖，项目还提供 `module/device/pkg_resources/` 兼容替身；任何 setuptools 变更都必须先做设备依赖导入和截图验证，不要把外部版本推断成已验证结论。
7. **不要使用 `oas/deploy/` 下的安装器或启动器**：它们期望整合包 `toolkit` 结构和 `./toolkit/python.exe`，当前仓库不满足。

## 5. 常用源码入口

- OAS 任务从 `oas/tasks/<Name>/script_task.py` 的 `ScriptTask.run` 进入。配置看同目录 `config.py`。只有图导航涉及 `page.py`。新增可调度任务查 [新增任务登记](docs/任务与功能索引.md#新增任务登记)。
- OAS 服务端接口查 `oas/module/server/*_router.py`，新版桌面壳查 `oas/desktop_app.py`，新版前端页面查 `oas/frontend/src/`（构建产物输出到 `oas/module/server/web/ui/`），打包流水线查 `oas/packaging/`。旧版 Qt/QML GUI 位于 `oas/module/gui/`（历史遗留，非主入口）。原 `oasx/` Flutter 客户端已移除。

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
- 交付前按 [更新门禁](docs/文档治理/03-文档生命周期与更新门禁.md#更新门禁) 核对本次变化对应的行，只更新受影响的内容。人员文档入口见 [docs/README.md](docs/README.md)。
