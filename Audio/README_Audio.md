# Touhou Gensou Eclipse (東方幻想エクリプス) Extracted BGM & SE Audio Assets

本目录保存日服《東方幻想エクリプス》（`jp.co.cave.touhou`，2026-12-18）的 **BGM 背景音乐**、**系统通用 SE 音效** 以及全量索引表；53 套角色专属符卡音效已统一按角色归档至 `ByCharacter/<角色>/07_SE_SpellCard/`。

## 目录结构

### 1. `BGM/` — 背景音乐（本地已提取 14 首完整曲目）
- **`03_OGG/`（28.5 MB）已直接提交进 Git 仓库，`git pull` 开箱即用**；`01_Raw_ACB_AWB/` 与 `02_WAV/` 仅留本机（已加入 `.gitignore`）。
- 索引表：[`_BGM_Index.csv`](_BGM_Index.csv)（本地 14 首完整曲目明细 + 1 首缺失记录）与 [`_BGM_FullCatalog_263.csv`](_BGM_FullCatalog_263.csv)（`mdata.music` 全 263 首参考总目录）。

### 2. `SE/` — 系统级通用音效（14 套 / 244 条）与全量索引（共 67 套 / 399 条）
- `SE/03_OGG/System/`（**已直接入 Git**）：14 套系统/战斗/射击/技能/抽卡/剧情/UI 通用音效（含 `SE_Common`, `SE_Stg`, `SE_Shot`, `SE_Skill`, `SE_SpellCard`, `SE_Adv`, `SE_Gacha`, `SE_Result`, `SE_Shop`, `SE_BossRush`, `SE_CharaBoard`, `SE_CharacterList`, `SE_CardList`, `SE_Title`）；`01_Raw_ACB/` 与 `02_WAV/` 仅留本机。
- **角色符卡专属音效（53 套 / 155 条）**：已按角色归档至 `ByCharacter/<角色>/07_SE_SpellCard/`（`_SE_SpellCard_Lines.csv` 与 **`03_OGG/` 均已直接入 Git**；`01_Raw_ACB/` 与 `02_WAV/` 仅留本机）。
- 总索引表：[`_SE_Index.csv`](_SE_Index.csv)（路径统一相对仓库根目录）。
