# 当期式神爬塔（ActivityShikigami）维护指南

> 状态：已核对（静态，未运行） ｜ 范围：`oas/tasks/ActivityShikigami` ｜ 最后核对：2026-12-13 ｜ 依据：当前工作区 diff、`as/pages.json`、`page.py`、`script_task.py`、`module/atom/image.py`、`dev_tools/assets_extract.py`；未启动游戏验证

本文是该任务的唯一维护正文。下次活动只换素材时，按第 5 节执行，不要重新分析整个项目。

## 1. 任务与文件分工

| 文件 | 作用 | 是否手改 |
| --- | --- | --- |
| `config.py` | 任务配置模型 | 按需 |
| `script_task.py` | 调度器入口、爬塔流程、战斗循环 | 按需 |
| `page.py` | GameUi 页面与跳转边 | 页面结构变化时 |
| `as/pages.json` | 页面识别图片、ROI、阈值 | **主要改这里** |
| `as/image.json` | 门票/体力/Boss 模式图标 | 模式图标变化时 |
| `fire/ocr.json` | 战斗页 OCR（体力、门票、挑战按钮） | OCR 区域变化时 |
| `assets.py` | 由 JSON 生成的资源类 | **禁止手改** |
| `script_test.py` | 页面导航冒烟测试 | 按需 |

生成物规则见根 `AGENTS.md`：修改 `tasks/*/**.json` 后必须运行 `python dev_tools\assets_extract.py`，不要手改 `assets.py`。

## 2. 本期改动（2026-12-13）

### 2.1 页面链

旧链路是 `page_main -> page_climb_act`，直接点击 `I_SHI` 并用 `RightActivityAssets.I_TOGGLE_BUTTON` 兜底。本期活动多了一层“活动主页”，改为：

```text
page_main（庭院）
  -- I_SHI / as_shi.png --> page_activity_home（活动主页）
  -- I_ACTIVITY_BATTLE / as_activity_battle.png --> page_climb_act（战斗准备）
  -- I_TO_BATTLE_MAIN / as_to_battle_main.png --> 战斗
```

对应代码：

- `page.py:20`：`page_activity_home = Page(asa.I_ACTIVITY_BATTLE)`。
- `page.py:25`：`page_climb_act = Page(asa.I_CHECK_BATTLE_MAIN)`，识别锚点从 `I_TO_BATTLE_MAIN` 改为 `I_CHECK_BATTLE_MAIN`。
- `page.py:30-35`：`enter_climb_act()` 点击 `I_SHI` 后，等待最多 10 秒，直到出现 `I_ACTIVITY_BATTLE`。庭院进活动有卡牌过场。
- `page.py:37-41`：`enter_activity_battle()` 点击 `I_ACTIVITY_BATTLE` 后，等待最多 8 秒，直到出现 `I_CHECK_BATTLE_MAIN`。
- `page.py:43-44`：注册 `page_main -> page_activity_home` 和 `page_activity_home -> page_climb_act` 两条跳转边。

### 2.2 素材与 ROI

本期实际改动的素材：

| `itemName` | 图片 | 尺寸 | `roiFront` | `roiBack` | 阈值 | 用途 |
| --- | --- | ---: | --- | --- | ---: | --- |
| `shi` | `as_shi.png` | 35×75 | `455,295,35,75` | `430,270,100,130` | 0.8 | 庭院活动入口（红框角色） |
| `activity_battle` | `as_activity_battle.png` | 65×150 | `210,410,65,150` | `190,390,110,190` | 0.8 | 活动主页-罪狱试炼入口 |

位置：`as/pages.json:2-19`。当前工作区的 `assets.py` 已包含新条目（应由 `assets_extract.py` 生成，不要手改）：新增 `I_ACTIVITY_BATTLE`，更新 `I_SHI`，并把 `I_TO_BATTLE_BOSS` / `I_CHECK_BATTLE_BOSS` 同步到 `pages.json` 中已有的 ROI（本期未换这两张图）。

本期未换图、但需要知道的相关锚点：

| `itemName` | 图片 | 用途 |
| --- | --- | --- |
| `to_battle_main` | `as_to_battle_main.png` | 进入默认战斗界面 |
| `check_battle_main` | `as_check_battle_main.png` | 到达默认战斗准备界面 |
| `to_battle_boss` | `as_to_battle_boss.png` | 进入 Boss 战斗界面 |
| `check_battle_boss` | `as_check_battle_boss.png` | 到达 Boss 战斗准备界面 |
| `battle_main_to_records` | `as_battle_main_to_records.png` | 从战斗页进入式神录切换御魂 |
| `back_green` / `red_exit` / `skip_button` | 同名 PNG | 退出、跳过、奖励弹窗兜底 |

`roiFront` 的含义是“模板在 1280×720 截图中的左上角 `x,y` 和模板宽高”；`roiBack` 是搜索区域。匹配实现见 `module/atom/image.py:254`（裁剪 `roiBack`）和 `:299-301`（把命中位置回写到 `roiFront`）。

### 2.3 代码调整（非素材）

- `script_task.py:163`、`:308`：两处等待循环从只认 `I_TO_BATTLE_MAIN` 改为 `I_CHECK_BATTLE_MAIN or I_TO_BATTLE_MAIN`，兼容新旧战斗准备页锚点。
- `script_task.py:406-424`：`lock_team()` 先判断是否已经在目标锁定/解锁状态；找不到按钮时记录 warning 并跳过；`ui_click(..., timeout=8)` 避免无限等待。
- `page.py` 顶部删除了未使用的 `RightActivityAssets` 导入。

### 2.4 本期文件清单

| 文件 | 变化 |
| --- | --- |
| `as/as_shi.png` | 替换为 35×75 的庭院入口模板 |
| `as/as_activity_battle.png` | 新增 65×150 的活动主页入口模板 |
| `as/pages.json` | 更新 `shi`，新增 `activity_battle` |
| `assets.py` | 当前工作区已更新；应由 `assets_extract.py` 生成，禁止手改 |
| `page.py` | 新增活动主页节点，改为两级跳转 |
| `script_task.py` | 等待循环兼容新锚点；`lock_team()` 增加状态判断和超时 |
| `README.md` | 本文档 |

## 3. 下次活动先判断改哪一层

| 变化 | 只需要改 | 不要动 |
| --- | --- | --- |
| 庭院入口角色/图标变了 | `as_shi.png` + `pages.json` 的 `shi` + 重新生成 `assets.py` | `page.py`、`script_task.py` |
| 活动主页“罪狱试炼”入口换图 | `as_activity_battle.png` + `pages.json` 的 `activity_battle` + 重新生成 | `page.py`、`script_task.py` |
| 战斗准备页锚点换图 | `as_check_battle_main.png` + `pages.json` 的 `check_battle_main` + 重新生成 | 页面链 |
| Boss 入口/确认换图 | `as_to_battle_boss.png` / `as_check_battle_boss.png` + 对应 `pages.json` | 默认战斗流程 |
| 活动多了一层页面或按钮 | `page.py` 增加 `Page` / `connect` / 等待函数；必要时改 `script_task.py` 的锚点 | 已有素材 |
| 只是过场变长/变短 | `page.py` 的 `wait_time`（当前 10 秒 / 8 秒） | 素材 |
| 模式图标变化 | `as/image.json` + 重新生成 | 页面链 |
| 战斗页 OCR 区域变化 | `fire/ocr.json` + 重新生成 | 页面链 |

## 4. 素材制作规范

1. 截图基准必须是 **1280×720**；其他分辨率直接判失败。
2. 等画面稳定再截，避开奖励弹窗、结算、过场动画和鼠标悬停高亮。
3. 模板要裁紧，只保留稳定、唯一的部分；不要带倒计时、剩余时间、伤害数字等会变化的文字。
4. `roiFront` 的 `x,y` 是模板左上角在 1280×720 截图中的坐标；`w,h` 必须等于 PNG 实际尺寸。
5. `roiBack` 必须比模板大，并完整包含目标可能出现的位置；一般四周留 10～30 像素。`roiBack` 与模板同宽高时，`matchTemplate` 结果会退化。
6. 默认 `threshold` 用 `0.8`；动画、半透明、抗锯齿明显的模板可降到 `0.65-0.75`；非常稳定的静态按钮可用 `0.85-0.9`。
7. 默认 `method` 用 `Template matching`；只有目标尺寸会变化时才考虑 `Multi-scale template matching`，它更慢。
8. 保持 `itemName` 稳定。改名会导致 `assets.py` 生成新的 `I_xxx`，必须同步改 `page.py` / `script_task.py`。
9. `as_shi.png` 要截取角色上半部分或稳定装饰，避免底部“剩余多少小时”文字；这是旧版 README 已经踩过的坑。

## 5. 标准更新流程

### 5.1 只换素材

1. 在庭院截一张 1280×720 图，裁出新的 `as_shi.png`，覆盖 `as/as_shi.png`。
2. 在活动主页截一张图，裁出新的 `as_activity_battle.png`，覆盖 `as/as_activity_battle.png`。
3. 修改 `as/pages.json` 中对应条目的 `roiFront`、`roiBack`、`threshold`、`description`。
4. 从 `oas` 目录重新生成资源：

   ```powershell
   cd D:\script-dev\yys-script-dev\oas
   $py = ".\.venv\Scripts\python.exe"
   & $py dev_tools\assets_extract.py
   ```

5. 检查 `assets.py` 的 diff 只包含预期条目：

   ```powershell
   git diff -- oas/tasks/ActivityShikigami/assets.py
   ```

6. 运行页面导航冒烟测试（需要已连接设备并停在庭院）：

   ```powershell
   & $py tasks\ActivityShikigami\script_test.py
   ```

### 5.2 页面结构也变了

1. 先按 5.1 换图、改 JSON、重新生成。
2. 在 `page.py` 增加/修改 `Page(...)`，识别锚点优先用“页面稳定元素”，不要用会消失的按钮。
3. 用 `connect(destination, action, key=...)` 注册跳转边；`key` 必须唯一。
4. 如果跳转中间有动画/过场，用函数动作 + `wait_until_appear(..., wait_time=...)`，参考 `enter_climb_act()` / `enter_activity_battle()`。
5. 如果 `script_task.py` 的等待循环还只认旧锚点，改成 `新锚点 or 旧锚点`，保持向后兼容。
6. 再跑 `script_test.py` 和实际任务冒烟。

### 5.3 只改等待时间

- 庭院进活动过场变长：调大 `page.py:34` 的 `wait_time=10`。
- 活动主页进战斗准备变长：调大 `page.py:40` 的 `wait_time=8`。
- 不要用固定 `sleep` 替代页面识别；优先等待目标锚点出现。

## 6. 验证清单

- [ ] `pages.json` 中 `roiFront` 的宽高与 PNG 实际尺寸一致。
- [ ] `roiBack` 比模板大，且完整包含目标位置。
- [ ] `assets.py` 已重新生成，`I_SHI` / `I_ACTIVITY_BATTLE` 的 ROI 与 JSON 一致。
- [ ] `page.py` 的页面链能从庭院走到战斗准备页，返回边也正常。
- [ ] `script_test.py` 的 `test_battle_main()` 通过（需要设备；未运行要明确标注）。
- [ ] 任务日志中能看到 `I_SHI`、`I_ACTIVITY_BATTLE`、`I_CHECK_BATTLE_MAIN` 的识别成功记录。
- [ ] 识别失败时优先调 `roiBack` 和阈值，不要先改流程代码。

## 7. 常见坑

1. **改了 JSON 但没有重新生成 `assets.py`**：运行时会继续用旧 ROI。必须执行 `assets_extract.py`。
2. **`roiFront` 宽高和 PNG 不一致**：`RuleImage.load_image()` 会用 PNG 实际宽高覆盖 `roiFront[2:4]`（`module/atom/image.py:96-99`），所以可能“看起来能跑”，但 JSON 是错的。下次一定把 JSON 改对。
3. **`roiBack` 太小或与模板等大**：匹配结果退化，容易误判/漏判。搜索区域要大于模板。
4. **阈值过高**：动画、半透明、抗锯齿会导致漏识别；可降到 0.65～0.75。
5. **阈值过低**：相似按钮会导致误点；优先收紧 `roiBack`，再考虑提高阈值。
6. **模板带倒计时/剩余时间**：活动末期文字变化会导致匹配失败；`as_shi.png` 不要带底部时间文字。
7. **分辨率不是 1280×720**：ROI 全部失效。先确认设备截图基准。
8. **页面结构变了但只换图**：导航会停在旧页面；这时必须改 `page.py` 的 `Page` / `connect`。
9. **`page.connect` 的 `key` 重复**：会产生冲突边；每条边用唯一 key。
10. **等待时间太短**：卡牌过场/加载没结束就识别，误判为失败；适当调大 `wait_time`。
11. **手改 `assets.py`**：下次生成会被覆盖；只改 JSON。

## 8. 已知待校正

- `pages.json` 中 `to_battle_boss` 的 `roiFront` 是 `1111,248,37,136`，但 `as_to_battle_boss.png` 实际是 96×26；`check_battle_boss` 的 `roiFront` 是 `978,636,43,31`，但 `as_check_battle_boss.png` 实际是 18×99。运行时 `RuleImage.load_image()` 会用 PNG 宽高覆盖，所以不一定报错，但 JSON 与素材不一致。下次动 Boss 素材时顺手校正为实际宽高。
- `page.py` 里有大量注释掉的旧页面（`page_climb_act_2`、`page_climb_act_pass`、`page_climb_act_boss` 等），它们不是当前生效链路；不要按注释恢复，除非当期活动确实需要。
- `script_test.py` 使用 `oas1` 配置并依赖真实设备；本次文档只做静态核对，未运行测试。

## 9. 下次活动检查表

- [ ] 记录活动名称、日期、活动主页入口名称。
- [ ] 截庭院入口，更新 `as_shi.png` 和 `shi` ROI。
- [ ] 截活动主页入口，更新 `as_activity_battle.png` 和 `activity_battle` ROI。
- [ ] 确认 `as_check_battle_main.png` 仍能识别战斗准备页。
- [ ] 如果开放 Boss 模式，检查 `as_to_battle_boss.png` / `as_check_battle_boss.png`。
- [ ] 重新生成 `assets.py` 并检查 diff。
- [ ] 跑 `script_test.py` 或实际任务冒烟。
- [ ] 更新本文的“本期改动”和“最后核对”日期。

## 10. 附：旧版参考图（外链，可能失效）

- 庭院入口：<https://runhey-img-stg1.oss-cn-chengdu.aliyuncs.com/img3/202512201030265.png>
- 默认/Boss 挑战入口：<https://runhey-img-stg1.oss-cn-chengdu.aliyuncs.com/img3/202512201035354.png>
- 战斗准备与式神录：<https://runhey-img-stg1.oss-cn-chengdu.aliyuncs.com/img3/202512201040758.png>
- GlobalGame 通用图片：<https://runhey-img-stg1.oss-cn-chengdu.aliyuncs.com/img3/202512201047907.png>
- 门票/体力/Boss 模式图标：<https://raw.githubusercontent.com/AzurTian/ImgBed/master/blog/climb_mode_pass.png>、<https://raw.githubusercontent.com/AzurTian/ImgBed/master/blog/1.png>、<https://raw.githubusercontent.com/AzurTian/ImgBed/master/blog/2.png>
- 战斗 OCR：<https://runhey-img-stg1.oss-cn-chengdu.aliyuncs.com/img3/202512201113931.png>、<https://runhey-img-stg1.oss-cn-chengdu.aliyuncs.com/img3/202512201115927.png>
