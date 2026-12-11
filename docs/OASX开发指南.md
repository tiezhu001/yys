# OASX 开发指南

> 状态：草案 ｜ 范围：oasx ｜ 最后核对：2026-12-11 ｜ 依据：目录、`oasx/README.md` 和根 `README.md` 核对，未逐页复核代码

## 定位

OASX 是 OAS 的 Flutter 全平台客户端，负责登录、任务菜单、参数配置、运行状态和日志展示。客户端不执行游戏任务，任务和设备控制都在 OAS 服务端。

## 目录

| 位置 | 职责 |
| --- | --- |
| `oasx/lib/main.dart` | 客户端入口 |
| `oasx/lib/views/` | 页面布局：登录、总览、参数、服务端设置等 |
| `oasx/lib/controller/` | 页面状态和用户操作控制器 |
| `oasx/lib/api/` | HTTP API 客户端，负责连接 OAS 地址 |
| `oasx/lib/service/` | 脚本状态、WebSocket 日志和网络服务 |
| `oasx/lib/model/` | 接口数据模型 |
| `oasx/lib/controller/nav_menu/` | 左侧任务菜单数据 |
| `oasx/lib/controller/server/server_controller.dart` | 客户端内置的 OAS 启动逻辑 |
| `oasx/windows/` | Windows runner |
| `oasx/.github/workflows/` | Windows、Android、MSIX、Web 发布流程 |

## 启动

```powershell
cd D:\script-dev\yys-script-dev\oasx
flutter pub get
flutter run -d windows
```

开发时先在另一个终端启动 OAS 服务端，再在 OASX 登录页连接 `127.0.0.1:22267`。

## 已知边界

- OASX 的服务端启动按钮仍按整合包 `toolkit` 结构设计；开发时先手动启动 OAS。
- Flutter 版本对接口较敏感，项目 README 记录的版本是 3.27.1。
- 页面展示依赖 OAS 返回的任务菜单、配置字段、运行状态和日志；字段变化需要两端同步。

## 待核对

- 登录、总览、参数、服务端设置各页面的实际控制器和 API 调用链。
- WebSocket 日志的消息格式、重连和错误处理。
- `server_controller.dart` 的启动逻辑与当前发布包结构是否一致。
- Windows、Android、MSIX、Web 发布流程的实际可用性。

## 相关文档

- [项目总览与开发入口](项目总览与开发入口.md)
- [接口与协议](接口与协议.md)
- [运行与排障](运行与排障.md)
