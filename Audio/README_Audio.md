# Touhou Gensou Eclipse (東方幻想エクリプス) Extracted BGM & SE Audio Assets

本目录整理自日服《東方幻想エクリプス》（`jp.co.cave.touhou`，2026-12-18 手机本地缓存 + `raw/` 既有内置资源）的全部 BGM 背景音乐与 SE 音效。全部音轨均为未加密 CRIWARE HCA（`ciph=0`），已同步输出归类原包、16-bit PCM WAV 与标准 OGG Vorbis。

## 目录结构

### 1. `BGM/` — 背景音乐（本地已提取 14 首完整曲目）
- `01_Raw_ACB_AWB/`：原始 `.acb` + `.awb`（14 套完整 + 1 个无 AWB 的 `BGM_40003.acb`，已加入 `.gitignore`）。
- `02_WAV/`：无损 16-bit PCM `.wav`（文件名包含曲号、CueKey 与官方曲名，已加入 `.gitignore`）。
- `03_OGG/`：标准 OGG Vorbis `.ogg`（与 `02_WAV/` 镜像，已加入 `.gitignore`）。
- 索引表：
  - [`_BGM_Index.csv`](_BGM_Index.csv)：本地已提取曲目明细（曲名、使用场景、东方原曲、编曲者、采样率、时长）。
  - [`_BGM_FullCatalog_263.csv`](_BGM_FullCatalog_263.csv)：`mdata.music` 全 263 首曲目总目录（标注本地是否已缓存提取）。

### 2. `SE/` — 系统音效与角色符卡专属音效（共 67 套 / 399 条）
- `01_Raw_ACB/`：原始 `.acb`（内置内存 AWB，分 `System/` 14 套与 `SpellCard_ByCharacter/` 53 套，已加入 `.gitignore`）。
- `02_WAV/` & `03_OGG/`：
  - `System/`：14 套通用/战斗/射击/技能/抽卡/剧情/UI 音效（含 `SE_Common`, `SE_Stg`, `SE_Shot`, `SE_Skill`, `SE_SpellCard`, `SE_Adv`, `SE_Gacha`, `SE_Result`, `SE_Shop`, `SE_BossRush`, `SE_CharaBoard`, `SE_CharacterList`, `SE_CardList`, `SE_Title` 共 244 条）。
  - `SpellCard_ByCharacter/`：53 套角色专属符卡音效（155 条，按与 `ByCharacter/` 一致的角色目录与形态归类）。
- 索引表：[`_SE_Index.csv`](_SE_Index.csv)。

## 重跑解包

```powershell
& "F:\GensouEclipse_Extract\tools\.venv\Scripts\python.exe" "F:\GensouEclipse_Extract\tools\extract_audio_bgm_se.py"
```
