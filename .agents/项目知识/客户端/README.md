# 客户端知识索引

> 状态：草案 ｜ 范围：oasx ｜ 最后核对：2026-12-11 ｜ 依据：`oasx/lib/` 目录和现有文档核对

本目录在任务需要时补充 OASX 机制卡，不复制人员文档。

## 当前入口

| 需要什么 | 读取 |
| --- | --- |
| 客户端开发与启动 | [OASX 开发指南](../../../docs/OASX开发指南.md) |
| OAS 与 OASX 接口 | [接口与协议](../../../docs/接口与协议.md) |
| 运行与排障 | [运行与排障](../../../docs/运行与排障.md) |
| 代码位置 | [项目代码地图](../project.md) |
| 通用事实与风险 | [当前事实与风险](../当前事实与风险.md) |

## 待补机制卡

- 页面与路由
- 控制器与状态
- API 与 WebSocket

补卡时以 `oasx/lib/main.dart`、`oasx/lib/views/`、`oasx/lib/controller/`、`oasx/lib/api/` 和 `oasx/lib/service/` 为准，并核对真实调用方。
