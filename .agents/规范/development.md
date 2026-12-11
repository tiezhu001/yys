# 开发规范

> 状态：草案 ｜ 范围：联合 ｜ 最后核对：2026-12-11 ｜ 依据：根 AGENTS 和现有项目规则

## 开工前

1. 读根 `AGENTS.md`。
2. 读 [docs/README.md](../../docs/README.md) 和目标文档。
3. 读本文和 [.agents/README.md](../README.md)。
4. 用 `rg` 确认引用点，读目标代码和至少一个真实调用方。
5. 说明目标、现状依据、修改范围、关键处理和验证方式；需求不清时先问。

## 改动边界

- 任务行为、OCR、点击坐标、调度器：优先在 `oas` 完成。
- 页面布局、按钮、客户端缓存、登录流程：在 `oasx` 完成。
- 配置字段：同时核对 `oas/module/config/` 和 OASX 参数页。
- 接口字段：同时核对 `oas/module/server/` 和 `oasx/lib/api/`、`oasx/lib/model/`。
- 只改当前任务相关文件，不做无关重构，不顺手格式化大文件。
- 不手改 `oas/requirements.txt`；它是 pip-compile 产物。

## 新增或修改任务

至少检查三处登记：

- `oas/module/config/config_model.py`
- `oas/module/config/config_menu.py`
- `oas/tasks/<Name>/page.py`

修改任务 JSON 后运行：

```powershell
cd D:\script-dev\yys-script-dev\oas
.\.venv\Scripts\python.exe dev_tools\assets_extract.py
```

## 验证

```powershell
cd D:\script-dev\yys-script-dev\oas
$py = ".\.venv\Scripts\python.exe"
& $py -c "import script; print('ok')"
& $py -m pytest tests -q --ignore=tests/tasks/Component/GeneralBattle/test_battle_wait.py
```

- 未运行验证时，结果中必须写“未运行”及原因。
- 不用历史验证结果冒充本次验证；引用旧结果时说明来源。
- 报问题时给 `文件:行号`，并说明触发条件和影响范围。

## 文档更新

按 [文档生命周期与更新门禁](../../docs/文档治理/03-文档生命周期与更新门禁.md) 更新对应正文：

- 启动、端口、环境：`项目总览与开发入口`、`运行与排障`。
- 任务：`任务与功能索引`、`OAS开发指南`。
- 配置：`专题/配置系统`。
- 接口：`接口与协议`、`OASX开发指南`。
- 架构、依赖、技术债：`当前事实与风险`、`决策记录/`。

## 临时材料

分析、评审、验证和交接材料放 `.ai-work/` 对应子目录，不放进 `docs/` 根目录。需要长期保留的结论晋升到 `docs/`，并在 [文档治理任务清单](../../docs/文档治理/00-任务清单与当前进度.md) 登记。

## 回答格式

- 先给结果，再给关键依据。
- 列出实际改动、验证证据和未验证项。
- 不伪造命令输出、测试结果或运行状态。
