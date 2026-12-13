# 项目结构与代码地图

> 状态：已核对（含构建与单测） ｜ 范围：oas ｜ 最后核对：2026-12-13 ｜ 依据：OAS 任务、设备、进程、路由、新版桌面端 `desktop_app.py`、`frontend/` 与 `packaging/` 核对

按问题查一行。表中路径相对于各节标明的目录，符号可用 `rg -n` 在对应文件内定位。

## OAS 任务与设备（`oas/`）

| 问题 | 入口 | 继续追踪 |
| --- | --- | --- |
| 谁选了这个任务 | `script.py` 的 `Script.get_next_task` | `module/config/config.py` 的 `Config.get_next`、`update_scheduler` 负责分队列，`scheduler.py` 的 `TaskScheduler.schedule` 排已到期任务 |
| 运行哪个类 | `script.py` 的 `Script.run` | 动态加载 `tasks/<Name>/script_task.py` 并调用 `ScriptTask.run`。找不到静态 import 时查 `load_module` |
| 谁改了下次时间 | 搜任务中的 `set_next_run` | `tasks/base_task.py` → `module/config/config.py` 的 `Config.task_delay` |
| 页面未识别、走错路径 | 任务 `page.py`、`tasks/GameUi/default_pages.py` | `tasks/GameUi/registry.py` 的 `load_all_pages` 注册页面，`navigator.py` 的 `match_page_once`、`_build_path` 匹配和寻路 |
| 单个按钮或模板 | `tasks/base_task.py` 的 `appear`、`appear_then_click` | 用规则名查任务源 JSON 和 PNG。共用匹配逻辑在 `module/atom/image.py` 的 `RuleImage`，OCR 引擎在 `module/ocr/` |
| 战斗与结算 | `tasks/Component/GeneralBattle/battle.py`、`battle_wait.py` | 对照任务传参和 `tests/tasks/Component/GeneralBattle/` |
| 截图与点击落点不同 | `module/device/screenshot.py` 和 `control.py` 分别选择后端 | 使用 ADB 时在 `method/adb.py` 分别查 `_resolve_screencap_display_id`、`_resolve_input_display_id`。ADB 路径查 `connection_attr.py` 的 `adb_binary` |

## OAS 进程、服务与打包（`oas/`）

| 入口 | 追踪位置 |
| --- | --- |
| 新版桌面端（主入口） | `desktop_app.py`：单实例互斥、自动选端口、拉起 OCR 与 Uvicorn、`pywebview`（WebView2）窗口、`pystray` 托盘与退出全量停机 |
| HTTP 服务 | `server.py` → `module/server/app.py` 的 `include_router` 与静态 UI 挂载（`/` → `module/server/web/ui/`）。`home_router.py` 挂载 `/home`，`script_router.py` 无统一前缀，`tool_router.py` 挂载 `/tool` |
| 脚本启动、消息广播 | `module/server/script_router.py` → `main_manager.py` 管理实例（含 `stop_all`/`stop_all_sync`），`script_process.py` 的 `ScriptProcess.start` 启动子进程。连接管理查 `script_websocket.py` |
| 参数读取与写入 | `module/server/script_router.py` 中按 `/args` 或 `/value` 搜索。查 `module/config/config_model.py` 的 `script_task`、`script_set_arg` |
| 标注器 | `module/server/tool_router.py` 对照 `module/server/web/annotator/static/js/`，规则结构查 `annotator_rule_schema.py` |
| 安装包打包流水线 | `packaging/build_dist.ps1`、`packaging/installer.iss`、`packaging/launcher/OASLauncher.cs`、`packaging/deploy.release.yaml` |
| 历史 Qt/QML GUI（遗留） | `gui.py` → `module/gui/fluent_app.py`、`module/gui/qml/`（非主入口） |

## 新版前端客户端（`oas/frontend/src/`）

| 问题 | 入口与调用方 |
| --- | --- |
| 整体布局、视图切换 | `App.vue` 组合 `TopBar.vue`（顶部实例切换与工具快捷入口）+ `TaskSidebar.vue`（单左侧常驻启停控制卡与任务树）+ 主舞台分派 `HomeView` / `OverviewView` / `ArgsView` |
| 全局状态与 WS 连接池 | `stores/appState.ts`：`WsPool` 管理每实例 `/ws/{script_name}` 连接与自动重连、日志缓冲与翻译字典 `t()` |
| HTTP 接口调用 | `api/client.ts`：统一封装 `/home/*`、`/script_menu`、`/config*`、`/{script}/{task}/args`、`value`、`sync_next_run` |
| 总览与日志终端 | `components/OverviewView.vue`：顶部 Bento 状态卡、可折叠调度抽屉、结构化着色日志终端与级别过滤 |
| 动态参数表单 | `components/ArgsView.vue`：支持 9 类控件（含 `date_time`、`time_delta`、`time`、`enum`、`multi_line`）、页内筛选与跨配置复制 |
| 主页、诊断与标注器 | `components/HomeView.vue`：环境状态、打开本地目录、诊断导出、推送测试、内嵌 `/tool/annotator` iframe、更新检查 |
