# Touhou Gensou Eclipse (東方幻想エクリプス) Extracted Voice Assets

本目录整理自日服《東方幻想エクリプス》（`jp.co.cave.touhou`，2026-12-18 手机本地全量缓存 + `raw/game_merged` 内置 `Voice_TitleCall`）的全部语音资源。全部音轨均为未加密 CRIWARE HCA（`ciph=0`），已通过严格解析 `.acb` 内部 `CueNameTable -> CueTable -> SequenceTable -> TrackTable -> TrackEventTable -> SynthTable -> WaveformTable -> StreamAwbId` 链条完成 100% 精确命名与多格式输出。

## 目录结构

- **`01_Raw_ACB_AWB/`**（2.72 GB，已加入 `.gitignore`）：按角色/形态与剧情分类重命名保存的原始 `.acb` + `.awb`（1,673 套，MD5 校验 0 失败）。
- **`02_WAV/`**（15.96 GB，已加入 `.gitignore`）：无损 16-bit PCM `.wav`（37,517 条有效音轨，总时长 53.84 小时），每个角色目录下附有 `_Voice_Lines.csv` 台词与用途对照表。
- **`03_OGG/`**（2.26 GB，已加入 `.gitignore`）：标准 OGG Vorbis `.ogg`（37,517 条，与 `02_WAV/` 目录结构完全镜像，适合 Godot / Unity 等引擎直接使用）。
- **`_Voice_Index.csv`**：全部 37,520 条 Cue（含 37,517 条有效音轨 + 3 条官方空占位 Cue）的总索引表，关联了 `mdata` 中的语音用途（`VoiceLabel`）与日文台词文本（`TranscriptJP`）。
- **`_Character_Voice_Summary.csv`**：按 58 位可玩角色 + 5 位 NPC + 主线/教程汇总的语音包数、音轨数、总时长、体积与缺失形态清单。

## 覆盖范围与缺失说明

- **可玩角色（`chara`）**：
  - 本地已提取完整/主体语音：**54 / 58 位**（`1001`–`1054`），其中 `1001`–`1053` 基础形态齐全，`1054` 封兽鵺仅含 8 个语音包（缺 `Voice_Home` / `Lvup` / `Gacha` / `Adv` 等）。
  - `1055` 幽谷响子、`1056` 梅蒂欣、`1057` 摩多罗隐岐奈、`1058` 哆来咪：本地仅有来自 `Voice_TitleCall` 的标题呼喊语音（各 1 条），缺少正文角色语音包。
- **NPC 角色（`npc_chara`）**：全部 **5 / 5 位**（`1901`–`1905`）齐全。
- **角色形态/换装（`base_chara`）**：本地有 **79 / 124 个形态**，缺失 **45 个形态**（详见 `_Character_Voice_Summary.csv` 的 `MissingVariants` 列）。
- **主线剧情（`VoiceMainStory`）**：第 1–2 部（`0100001`–`0204003`，74 话）齐全；缺第 3 部（`030001`–`030110`）。
- **官方空占位 Cue（3 条，源 `.acb` 中无 Waveform）**：`VoiceMainStory_0101009/voice_m_0101009_056`、`VoiceScenario_1017001_5/voice_c_1017001_5_019`、`VoiceScenario_1002002_e/voice_c_1002002_e_030`。

## 重跑与增量解包

使用仓库自带隔离环境运行（默认支持断点续传，已校验完整的 WAV/OGG 会自动跳过）：

```powershell
& "F:\GensouEclipse_Extract\tools\.venv\Scripts\python.exe" "F:\GensouEclipse_Extract\tools\extract_voices.py" --workers 10
```
