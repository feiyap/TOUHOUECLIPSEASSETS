# Touhou Gensou Eclipse (東方幻想エクリプス) Extracted Art, VFX & Audio Assets

本仓库整理自日服《東方幻想エクリプス》（`jp.co.cave.touhou`，Unity `6000.3.15f1`）资源包，包含按角色归类的立绘/Spine/图标/特效贴图、Unity 特效 Prefab、去重图片库、**开箱即用的 BGM/SE 音效（OGG）**，以及全量 37,517 条语音的台词索引与 GitHub Release 分卷拉取工具。

## 在新机器上快速拉齐全部素材（含全量语音 OGG）

1. **拉取 Git 仓库**：直接获得全部美术/Spine/VFX、**全部 399 条 SE 音效（OGG）与 14 首 BGM（OGG）**、以及所有台词索引 CSV：
   ```bash
   git clone https://github.com/feiyap/TOUHOUECLIPSEASSETS.git
   cd TOUHOUECLIPSEASSETS
   ```
2. **拉取全量语音本体（37,517 条 OGG，2.26 GB，托管在 GitHub Releases）**：
   ```bash
   # 公开仓库一键自动下载、SHA256 校验并解压至对应角色目录（纯 Python 标准库，无第三方依赖）
   python tools/fetch_voices_ogg.py

   # 若仓库为私有，可附加 GitHub Token：
   # python tools/fetch_voices_ogg.py --token <YOUR_GITHUB_PAT>

   # 若已手动通过浏览器下载两个分卷 zip 至本地目录：
   # python tools/fetch_voices_ogg.py --from-dir <下载目录>
   ```
   解压完成后，`Voices/_Voice_Index.csv` 与各角色 `ByCharacter/<角色>/06_Voices/_Voice_Lines.csv` 中的 `OggRel` 路径将自动 100% 就位。

## 目录结构

### 1. `ByCharacter/` — 按角色分类（共 59 位角色）
- 覆盖 `1001`–`1054`（54 位主要角色）及 `1901`–`1905`（5 位剧情 NPC），详见 [`ByCharacter/_Character_Index.csv`](ByCharacter/_Character_Index.csv)。
- `_00_Shared_Common_VFX_Textures/`：253 张被多个角色共同引用的通用特效粒子贴图。
- `_99_Unreleased_1055_1058/`：未实装占位角色图标。
- 每位角色文件夹内部结构：
  - `01_Art_Standing_Spine/`：高清动态立绘 Spine（`.png` + `.skel.bytes` + `.atlas.txt`，按皮肤变体分组）
  - `02_Battle_SD_Spine/`：战斗 SD 小人 Spine（按皮肤变体分组）
  - `03_Avatars_Icons_Titles/`：角色头像、剪影、技能图标、换装图标、专属装备图标、称号框
  - `04_VFX_Textures/`：该角色专属特效与弹幕贴图（ID/名称匹配 + Unity GUID 依赖追踪，已去重）
  - `05_VFX_Prefabs_Unity/`：符卡、Boss 弹幕、自机武器、固有技能、演出特效 `.prefab` 及关联专属材质/动画
  - `06_Voices/`：该角色全部语音（`_Voice_Lines.csv` 台词对照表入 Git；`03_OGG/` 通过 GitHub Release 分卷 + `tools/fetch_voices_ogg.py` 拉取；本机原包与 WAV 已 `.gitignore`）
  - `07_SE_SpellCard/`：该角色专属符卡音效（`_SE_SpellCard_Lines.csv` 与 **`03_OGG/` 音效本体已直接入 Git**；本机原包与 WAV 已 `.gitignore`）
  - `README_Assets.txt`：角色变体、资产/语音/符卡音效数量与引用的公共特效贴图清单

### 2. `Images/` — 全量去重纯图片美术与特效库（10,090 张）
- 已自动去除跨包重复副本（含 2026-12-18 增量同步的新角色立绘、想起卡与活动/登录 UI），详见 [`Images/index.csv`](Images/index.csv)。
- `01_ByOriginalPath/`：保留原工程目录结构（含想起卡 `Card/`、角色、Spine、剧情背景、技能/道具图标、关卡地面、流光贴图等）
- `02_VFX_Effects/`：特效、粒子、魔法阵、光效、烟雾、冲击波贴图
- `03_Bullets_Danmaku/`：弹幕、Boss 子弹、自机火力与激光贴图
- `04_Characters_Art_Cards/`：角色 Cut-In、漫符表情
- `05_Backgrounds_Stages/`：关卡背景、场景、地图、Cubemap
- `06_UI_Misc/`：UI 控件、边框、字体图集及杂项

### 3. `Voices/` — 全量语音总索引与非单角色合包（共 37,517 条 / 53.84 小时）
- 角色语音已全部按角色归档至 `ByCharacter/<角色>/06_Voices/`（未实装 4 角色的标题语音位于 `ByCharacter/_99_Unreleased_1055_1058/<id>/06_Voices/`），详见 [`Voices/README_Voices.md`](Voices/README_Voices.md)。
- 总索引 [`Voices/_Voice_Index.csv`](Voices/_Voice_Index.csv)（所有路径统一相对仓库根目录）与角色汇总 [`Voices/_Character_Voice_Summary.csv`](Voices/_Character_Voice_Summary.csv)。
- `01_Raw_ACB_AWB/`、`02_WAV/`、`03_OGG/`：保留主线剧情（`MainStory/`）与新手教程（`Tutorial/`）合包语音（本地留存，不入 Git）。

### 4. `Audio/` — 背景音乐（BGM）与系统音效（SE）库
- 详见 [`Audio/README_Audio.md`](Audio/README_Audio.md)、[`Audio/_BGM_Index.csv`](Audio/_BGM_Index.csv)、[`Audio/_BGM_FullCatalog_263.csv`](Audio/_BGM_FullCatalog_263.csv) 与 [`Audio/_SE_Index.csv`](Audio/_SE_Index.csv)。
- `BGM/`：已提取 14 首完整曲目（**`03_OGG/` 已直接入 Git，clone 即用**；原包与 WAV 仅留本机；附 `mdata.music` 全 263 首参考目录）。
- `SE/`：14 套系统/战斗/射击/UI 通用音效（244 条，**`03_OGG/` 已直接入 Git**）；53 套角色符卡专属音效（155 条，**`03_OGG/` 已直接入 Git**）位于 `ByCharacter/<角色>/07_SE_SpellCard/`。

### 5. `tools/` — 自动化整理脚本
- `organize_images.py`：去重并分类生成 `Images/`
- `organize_by_character.py`：基于 Unity GUID 依赖追踪与命名规则按角色归类生成 `ByCharacter/`
- `extract_voices.py`：基于 `PyAV` + `soundfile` 并行解包语音原包为 WAV / OGG 与台词索引 CSV（依赖隔离在 `tools/.venv/`）
- `extract_audio_bgm_se.py`：拉取并解包 BGM 与 SE 音效至 `Audio/`（原包 / WAV / OGG + 索引 CSV）
- `sync_new_art_assets.py`：将新增 AssetRipper 导出资产增量归类同步至 `UnityProject/`、`ByCharacter/` 与 `Images/`
- `organize_audio_by_character.py`：将角色语音与符卡专属音效按中文用途分类并入 `ByCharacter/<角色>/06_Voices/` 与 `07_SE_SpellCard/` 并同步全部 CSV 索引与 README
- `pack_voices_release.py`：将全部 37,517 条语音 OGG 按相对路径打包为 2 个 GitHub Release 分卷 `.zip` 与 `SHA256SUMS.txt`
- `fetch_voices_ogg.py`：零依赖跨机拉取脚本，自动从 GitHub Release（或本地目录）校验并解压语音 OGG 到仓库根目录
