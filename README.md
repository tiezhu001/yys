# OAS 开发目录

本项目已收敛为单仓库架构，原 `oasx/`（Flutter 客户端）已移除，由 `oas/` 内置的新版 Vue 3 + WebView2 桌面端与一键安装程序替代。

- `oas/`：OAS Python 服务端、任务脚本、内置 Vue 3 前端（`oas/frontend/`）、桌面壳（`oas/desktop_app.py`）与 Windows 安装包流水线（`oas/packaging/`）
- `docs/`：人员长期文档正本，入口是 [docs/README.md](docs/README.md)
- `.agents/`：Agent 代码地图、事实和规则，入口是 [.agents/README.md](.agents/README.md)

## 文档

- 人员文档导航：[docs/README.md](docs/README.md)
- 项目总览与启动：[docs/项目总览与开发入口.md](docs/项目总览与开发入口.md)
- OAS 二次开发：[docs/OAS开发指南.md](docs/OAS开发指南.md)
- 构建与打包：[docs/专题/构建与发布.md](docs/专题/构建与发布.md)
- Agent 文档导航：[.agents/README.md](.agents/README.md)

## 开发启动

一体化桌面端（内置 FastAPI + OCR + WebView2 原生窗口与系统托盘）：

```powershell
cd D:\script-dev\yys-script-dev\oas
.\.venv\Scripts\python.exe desktop_app.py
```

仅启动服务端（配合前端热重载或浏览器访问）：

```powershell
cd D:\script-dev\yys-script-dev\oas
.\.venv\Scripts\python.exe server.py --host 127.0.0.1 --port 22267
```

前端开发热重载（需先启动上方服务端）：

```powershell
cd D:\script-dev\yys-script-dev\oas\frontend
npm install
npm run dev
```

## 一键打包安装包（`OAS-Setup.exe`）

```powershell
cd D:\script-dev\yys-script-dev\oas
powershell -ExecutionPolicy Bypass -File .\packaging\build_dist.ps1 -Version 1.0.0
```

产出位于 `oas/dist/OAS/OAS.exe`（便携版）与 `oas/dist/OAS-Setup-1.0.0.exe`（Inno Setup 安装程序）。

## 注意

- OAS 的工作目录必须是 `oas` 根目录（安装版通过 `OAS_WORK_DIR` 指定安装目录）。
- `.venv`、`frontend/node_modules`、`dist/`、日志和构建缓存不纳入 Git。
