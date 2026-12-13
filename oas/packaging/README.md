# OAS 桌面端与安装包构建说明

## 1. 开发模式运行

1. 后端 + 原生桌面窗口（加载已构建的 `module/server/web/ui/`）：
   ```powershell
   cd oas
   .\.venv\Scripts\python.exe desktop_app.py
   ```
2. 前端热重载开发（另开一个终端先运行 `.\.venv\Scripts\python.exe server.py`）：
   ```powershell
   cd oas\frontend
   npm run dev
   ```

## 2. 一键构建便携版与安装包（`OAS-Setup.exe`）

在 `oas` 目录下执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\packaging\build_dist.ps1 -Version 1.0.0
```

产出位置：
- 便携运行目录：`oas\dist\OAS\OAS.exe`（不依赖系统 Python / Node.js）
- Windows 安装包：`oas\dist\OAS-Setup-1.0.0.exe`（Inno Setup 6 生成，默认安装到 `%LOCALAPPDATA%\OAS`，覆盖升级保留用户配置）

常用参数：
- `-SkipFrontend`：跳过前端 `npm run build`
- `-SkipInstaller`：仅生成便携目录 `dist\OAS\`，不编译安装器
