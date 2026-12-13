# 服务端接口与 WebSocket 机制卡

> 状态：已核对（含单测与便携运行时 HTTP/WS 冒烟） ｜ 范围：oas ｜ 最后核对：2026-12-13 ｜ 依据：`home_router.py`、`script_router.py`、`app.py`、`desktop_app.py` 与 `oas/frontend/src/api/client.ts`、`src/stores/appState.ts` 核对

## 路由归属

- `home_router.py`：健康检查、合并翻译字典 `/home/i18n`、环境信息 `/home/server_info`、本地目录打开 `/home/open_path`、推送测试、更新、关闭服务和诊断导出。
- `script_router.py`：菜单、配置文件管理、跨配置复制任务/分组、任务参数读写、调度同步 `sync_next_run`、脚本启停、占位 SSE 和脚本 WebSocket `/ws/{script_name}`。
- `tool_router.py`：标注器开发工具、规则编辑、模拟器帧流。
- `app.py`：挂载三个 router、CORS、全局 500 异常响应、新版前端静态目录（`/`、`/assets` → `module/server/web/ui/`）和标注器静态目录，并在 `on_shutdown` 统一停止全部脚本与 OCR 服务。
- `desktop_app.py`（仅桌面模式挂载）：`/home/focus_window`（单实例唤起窗口）、`/home/quit_desktop`（优雅退出）。

## 主协议

- 桌面模式与浏览模式下前端与后端同源通信，无需手动输入地址；开发期由 Vite 代理转发到 `127.0.0.1:22267`。
- 前端主要调用 `/test`、`/home/i18n`、`/home/server_info`、`/script_menu`、`/config_list`、`/config_all`、`/config_copy`、`/config`、任务 args 和参数写入接口。
- 脚本状态与实时日志统一使用 `/ws/{script_name}`，不是占位 SSE 路由。

## WebSocket 消息

连接后服务端发送 JSON：

```json
{"state": 0}
{"schedule": {"running": {}, "pending": [], "waiting": []}}
```

客户端发送纯文本 `start`、`stop`、`get_state`、`get_schedule`。前端 `WsPool`（`oas/frontend/src/stores/appState.ts`）将含 `state`/`schedule` 的 JSON 映射到 `ScriptRuntime`，非 JSON 文本作为实时日志解析展示。

## 不要误用的接口

- `/{script_name}/state` 和 `/{script_name}/log` 当前仍是占位 SSE，不是已完成的生产状态协议。
- 默认 CORS 为 `*`，服务端默认无密码，不应把调试服务暴露到公网。

完整的路径、参数和返回说明见 [人员接口与协议](../../../docs/接口与协议.md)。接口改动时必须同时核对 `oas/frontend/src/api/client.ts`、`oas/frontend/src/stores/appState.ts`、`oas/frontend/src/types.ts` 与对应组件。
