# Touhou Gensou Eclipse (東方幻想エクリプス) Extracted Voice Assets

本目录保存日服《東方幻想エクリプス》（`jp.co.cave.touhou`，2026-12-18）全量语音的**总索引**以及**主线剧情 / 新手教程**合包语音；全部 63 位角色（54 位可玩 + 5 位 NPC + 4 位未实装角色标题语音）的单角色语音已统一按角色归档至 `ByCharacter/` 下。

## 归档位置与目录结构

### 1. 按角色归档：`ByCharacter/<角色>/06_Voices/`
- 59 位常规角色位于 `ByCharacter/<角色>/06_Voices/`；4 位仅有标题语音的角色位于 `ByCharacter/_99_Unreleased_1055_1058/<id>/06_Voices/`。
- 每个角色 `06_Voices/` 内包含：
  - `_Voice_Lines.csv`：该角色全部语音与日文台词/用途对照表（已入 Git）。
  - `01_Raw_ACB_AWB/`：按形态归类的原始 `.acb` + `.awb`（本地留存，已 `.gitignore`）。
  - `02_WAV/<形态>/<中文分类>/`：无损 16-bit PCM `.wav`（本地留存，已 `.gitignore`）。
  - `03_OGG/<形态>/<中文分类>/`：标准 OGG Vorbis `.ogg`（与 `02_WAV/` 完全镜像，已 `.gitignore`）。
- 中文分类命名：`01_战斗语音_Stg`、`02_出击开场_StgStart`、`03_主页对话_Home`、`04_抽卡入手_Gacha`、`05_登录奖励_LoginBonus`、`06_升级强化_Lvup`、`07_编队界面_Formation`、`08_指南盘_CharaBoard`、`09_技能商店_SkillShop`、`10_主界面系统_Main`、`11_副界面系统_Sub`、`12_标题呼喊_TitleCall`、`13_故事选择_StorySelect`、`14_育成故事_Story`、`15_ADV剧情_Adv`、`16_BossRush_BossRush`、`17_爬塔_Tower`、`18_寺子屋_Terakoya`、`19_角色剧情_Scenario/{00_序章_p..06_终章_e}`、NPC 角色为 `01_NPC剧情与对话_NPC`。

### 2. 总索引与非单角色合包：`Voices/`
- `_Voice_Index.csv`：全部 37,520 条 Cue（37,517 条有效音轨 + 3 条官方空占位 Cue，总时长 53.84 小时）总索引，路径相对仓库根目录，含 `CategoryCN`、`VoiceLabel` 与 `TranscriptJP`。
- `_Character_Voice_Summary.csv`：按 58 位可玩角色 + 5 位 NPC + 主线/教程汇总的语音包数、音轨数、时长、体积与缺失形态。
- `01_Raw_ACB_AWB/{MainStory, Tutorial, TitleCall}/`、`02_WAV/{MainStory, Tutorial}/`、`03_OGG/{MainStory, Tutorial}/`：主线剧情（第 1–2 部共 74 话）与新手教程合包语音（已 `.gitignore`）。

## 跨机器获取语音本体（OGG，2.26 GB）

由于全量语音 OGG 体积为 2.26 GB（WAV 15.96 GB），不直接提交进 Git 历史，而是拆分打包为 2 个标准 `.zip` 托管在仓库 **GitHub Releases**（`Part1_1001-1023.zip` 1.15 GiB + `Part2_1024-NPC_MainStory.zip` 1.11 GiB）：

```bash
# 在仓库根目录执行，自动下载、校验 SHA256 并按目录结构解压就位：
python tools/fetch_voices_ogg.py

# 手动下载 zip 后离线解压校验：
python tools/fetch_voices_ogg.py --from-dir <zip所在目录>
```

## 覆盖范围与缺失说明

- **可玩角色**：54/58 位已有主体语音（`1001`–`1053` 基础形态齐全，`1054` 封兽鵺含 8 套包）；`1055`–`1058` 仅有 `12_标题呼喊_TitleCall`。
- **角色形态**：79/124 个形态已提取，缺失 45 个形态（详见 `_Character_Voice_Summary.csv` 的 `MissingVariants` 列）。
- **NPC 角色**：5/5 位（`1901`–`1905`）齐全。
- **主线剧情**：第 1–2 部（`0100001`–`0204003`）齐全，缺第 3 部（`030001`–`030110`）。
