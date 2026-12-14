# Touhou Gensou Eclipse (東方幻想エクリプス) Extracted Art & VFX Assets

本仓库整理自日服《東方幻想エクリプス》（`jp.co.cave.touhou`，Unity `6000.3.15f1`）全量资源包，包含按角色归类的立绘/Spine/图标/特效贴图与 Unity 特效 Prefab，以及全量去重后的纯图片美术与特效素材库。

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
  - `README_Assets.txt`：角色变体、资产数量与引用的公共特效贴图清单

### 2. `Images/` — 全量去重纯图片美术与特效库（10,047 张）
- 已自动去除 16,817 张跨包重复副本，详见 [`Images/index.csv`](Images/index.csv)。
- `01_ByOriginalPath/`：保留原工程目录结构（含想起卡 `Card/`、角色、Spine、剧情背景、技能/道具图标、关卡地面、流光贴图等）
- `02_VFX_Effects/`：特效、粒子、魔法阵、光效、烟雾、冲击波贴图
- `03_Bullets_Danmaku/`：弹幕、Boss 子弹、自机火力与激光贴图
- `04_Characters_Art_Cards/`：角色 Cut-In、漫符表情
- `05_Backgrounds_Stages/`：关卡背景、场景、地图、Cubemap
- `06_UI_Misc/`：UI 控件、边框、字体图集及杂项

### 3. `tools/` — 自动化整理脚本
- `organize_images.py`：去重并分类生成 `Images/`
- `organize_by_character.py`：基于 Unity GUID 依赖追踪与命名规则按角色归类生成 `ByCharacter/`
