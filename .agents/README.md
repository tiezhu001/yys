# 按需求定位代码

> 状态：已核对（含构建与单测验证） ｜ 范围：oas ｜ 最后核对：2026-12-13 ｜ 依据：任务加载、配置模型、路由、新版桌面端 `desktop_app.py` 与 Vue 前端核对

遵守[根规则](../AGENTS.md)。选最贴近问题的一行，从左往右查。已有明确入口可直接看代码，右栏仅在需要时查对应段落。

| 需求 | 先查源码 | 何时补读 |
| --- | --- | --- |
| 改已有任务 | `oas/tasks/<Name>/script_task.py` 搜 `def run`，沿调用查同目录或 `tasks/Component/` | 任务有特殊约束时看局部 README |
| 新增可调度任务 | 找一个流程相近的任务，查 `oas/module/config/config_model.py` 中的类名和字段 | [登记清单](../docs/任务与功能索引.md#新增任务登记)，完整示例见 OAS 开发指南 §6 |
| 页面跳转、点不到 | 先查目标任务引用的规则和源 JSON。涉及图导航再查 `page.py` | 图的注册、连边查 [GameUi 用法](../oas/tasks/GameUi/USAGE.md) |
| 任务没运行、反复执行 | `oas/module/config/config.py` 的 `get_next` 或任务的 `set_next_run` | [调度与任务生命周期](项目知识/服务端/调度与任务生命周期.md) |
| 增加字段、保存后丢失 | 任务 `config.py` 定义字段，`ConfigModel.script_set_arg` 处理 HTTP 写入 | [配置与保存语义](项目知识/服务端/配置与保存语义.md) |
| 桌面 GUI 页面、控件或托盘 | `oas/frontend/src/components/` 与 `oas/desktop_app.py` | [页面与调用链](项目知识/客户端/页面与调用链.md) |
| 新增接口、消息不同步 | 在 `oas/module/server/` 与 `oas/frontend/src/` 搜同一路径或消息名 | 追实现查 [接口与 WebSocket](项目知识/服务端/接口与WebSocket.md)，改契约查[协议对应段](../docs/接口与协议.md) |
| 打包安装程序（`OAS-Setup.exe`） | `oas/packaging/build_dist.ps1`、`installer.iss`、`OASLauncher.cs` | 打包细节查 [构建与发布](../docs/专题/构建与发布.md) |
| 设备、旧 GUI 或跨模块问题 | [代码地图](项目知识/project.md) 按关键词查符号 | 启动与环境查[运行与排障](../docs/运行与排障.md) |

## 从中文名称反查任务

在仓库根执行，示例中的名称可替换。翻译结果可能有重名或旧键，用配置模型和源码交叉确认。

```powershell
rg -n -F '当期式神爬塔' oas/module/config/i18n/zh_CN.xml
rg -n 'ActivityShikigami|activity_shikigami' oas/module/config/config_model.py oas/module/config/config_menu.py
rg -n 'def run|set_next_run' oas/tasks/ActivityShikigami/script_task.py
```

长文先用 `rg -n '^## ' docs/OAS开发指南.md` 找标题，再截取需要的段落。查工程限制用[当前事实与风险](项目知识/当前事实与风险.md)，查验证流程用[开发规范](规范/development.md)。
