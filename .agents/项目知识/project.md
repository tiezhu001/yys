# 项目结构与代码地图

> 状态：待复核 ｜ 范围：联合 ｜ 最后核对：2026-12-11 ｜ 依据：目录、现有结构文档和入口文件核对，未逐模块复核

本文只回答“代码在哪里、主链路怎么走”。业务流程见人员文档，通用风险和未验证范围见 [当前事实与风险](当前事实与风险.md)。

## 主链路

```text
OASX 页面 / 控制器
  -> oasx/lib/api/ + oasx/lib/service/
  -> oas/module/server/                 HTTP / WebSocket
  -> oas/script.py                      主循环和调度
  -> oas/module/config/scheduler.py     任务排队
  -> oas/tasks/<Name>/script_task.py    任务执行
  -> oas/module/device/ + oas/module/atom/ + oas/module/ocr/
```

## OAS 服务端

| 位置 | 职责 |
| --- | --- |
| `oas/server.py` | HTTP / WebSocket 服务入口 |
| `oas/gui.py` | 桌面 GUI 入口 |
| `oas/script.py` | 脚本主循环和任务调度入口 |
| `oas/module/server/` | HTTP、WebSocket、配置、脚本进程和诊断接口 |
| `oas/module/device/` | 设备连接、截图、点击和滑动 |
| `oas/module/atom/` | 图像匹配、OCR、点击规则等基础动作 |
| `oas/module/ocr/` | OCR 能力 |
| `oas/module/config/` | 配置模型、菜单和调度器 |
| `oas/module/map/` | 地图相关能力 |
| `oas/module/handler/`、`oas/module/daemon/` | 处理器和后台能力 |
| `oas/tasks/` | 具体游戏任务 |
| `oas/tasks/Component/` | 可复用任务组件 |
| `oas/tasks/GameUi/` | 图导航框架和页面定义 |
| `oas/config/` | 运行配置，重点看 `deploy.yaml` 和任务配置 |
| `oas/dev_tools/` | 资源提取等开发工具 |
| `oas/tests/` | Python 测试 |

## OASX 客户端

| 位置 | 职责 |
| --- | --- |
| `oasx/lib/main.dart` | 客户端入口 |
| `oasx/lib/views/` | 页面布局：登录、总览、参数、服务端设置等 |
| `oasx/lib/controller/` | 页面状态和用户操作控制器 |
| `oasx/lib/api/api_client.dart` | HTTP API 客户端 |
| `oasx/lib/service/` | 脚本状态、WebSocket 日志和网络服务 |
| `oasx/lib/model/` | 接口数据模型 |
| `oasx/lib/controller/nav_menu/` | 左侧任务菜单数据 |
| `oasx/lib/controller/server/server_controller.dart` | 客户端内置的 OAS 启动逻辑 |
| `oasx/windows/` | Windows runner |
| `oasx/.github/workflows/` | Windows、Android、MSIX、Web 发布流程 |

## 任务目录

`oas/tasks/` 下有 61 个目录，分类和菜单分组见 [任务与功能索引](../../docs/任务与功能索引.md)。新增任务至少登记：

- `oas/module/config/config_model.py`
- `oas/module/config/config_menu.py`
- `oas/tasks/<Name>/page.py`

## 定位顺序

1. 先按用户说法查 [任务与功能索引](../../docs/任务与功能索引.md)。
2. 需要代码路径时查本文。
3. 涉及识别、配置、调度、设备或接口时，补读 `docs/专题/` 和对应代码。
4. 涉及 OASX 时，补读 [OASX 开发指南](../../docs/OASX开发指南.md) 和 [接口与协议](../../docs/接口与协议.md)。
