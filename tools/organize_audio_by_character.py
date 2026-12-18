import os
import re
import csv
import shutil
import collections

EXTRACT_ROOT = r"F:\GensouEclipse_Extract"
BYCHAR_ROOT = os.path.join(EXTRACT_ROOT, "ByCharacter")
VOICES_ROOT = os.path.join(EXTRACT_ROOT, "Voices")
AUDIO_ROOT = os.path.join(EXTRACT_ROOT, "Audio")

CATEGORY_CN_MAP = {
    "Voice_Stg": "01_战斗语音_Stg",
    "Voice_StgStart": "02_出击开场_StgStart",
    "Voice_Home": "03_主页对话_Home",
    "Voice_Gacha": "04_抽卡入手_Gacha",
    "Voice_LoginBonus": "05_登录奖励_LoginBonus",
    "Voice_Lvup": "06_升级强化_Lvup",
    "Voice_Formation": "07_编队界面_Formation",
    "Voice_CharaBoard": "08_指南盘_CharaBoard",
    "Voice_SkillShop": "09_技能商店_SkillShop",
    "Voice_Main": "10_主界面系统_Main",
    "Voice_Sub": "11_副界面系统_Sub",
    "Voice_TitleCall": "12_标题呼喊_TitleCall",
    "Voice_StorySelect": "13_故事选择_StorySelect",
    "Voice_Story": "14_育成故事_Story",
    "Voice_Adv": "15_ADV剧情_Adv",
    "Voice_BossRush": "16_BossRush_BossRush",
    "Voice_Tower": "17_爬塔_Tower",
    "Voice_Terakoya": "18_寺子屋_Terakoya",
    "Voice_NPC": "01_NPC剧情与对话_NPC",
    "VoiceScenario_p": os.path.join("19_角色剧情_Scenario", "00_序章_p"),
    "VoiceScenario_1": os.path.join("19_角色剧情_Scenario", "01_第1话_1"),
    "VoiceScenario_2": os.path.join("19_角色剧情_Scenario", "02_第2话_2"),
    "VoiceScenario_3": os.path.join("19_角色剧情_Scenario", "03_第3话_3"),
    "VoiceScenario_4": os.path.join("19_角色剧情_Scenario", "04_第4话_4"),
    "VoiceScenario_5": os.path.join("19_角色剧情_Scenario", "05_第5话_5"),
    "VoiceScenario_e": os.path.join("19_角色剧情_Scenario", "06_终章_e"),
}

UNRELEASED_FOLDER_MAP = {
    "1055_幽谷响子_Kyouko": os.path.join("_99_Unreleased_1055_1058", "1055"),
    "1056_梅蒂欣_Medicine": os.path.join("_99_Unreleased_1055_1058", "1056"),
    "1057_摩多罗隐岐奈_Okina": os.path.join("_99_Unreleased_1055_1058", "1057"),
    "1058_哆来咪_Doremy": os.path.join("_99_Unreleased_1055_1058", "1058"),
}


def resolve_char_dest_dir(char_folder_name):
    """Map character folder name to destination folder under ByCharacter/."""
    if char_folder_name in UNRELEASED_FOLDER_MAP:
        return os.path.join(BYCHAR_ROOT, UNRELEASED_FOLDER_MAP[char_folder_name])
    return os.path.join(BYCHAR_ROOT, char_folder_name)


def map_category_cn(cat_name):
    if cat_name in CATEGORY_CN_MAP:
        return CATEGORY_CN_MAP[cat_name]
    if cat_name.startswith("VoiceScenario_"):
        sfx = cat_name.split("_", 1)[1]
        return os.path.join("19_角色剧情_Scenario", f"99_{sfx}")
    return cat_name


def move_dir_contents(src_dir, dst_dir):
    """Same-volume fast move of directory contents (moves whole subdirs when possible)."""
    if not os.path.isdir(src_dir):
        return 0
    os.makedirs(dst_dir, exist_ok=True)
    moved = 0
    for entry in os.listdir(src_dir):
        sp = os.path.join(src_dir, entry)
        dp = os.path.join(dst_dir, entry)
        if os.path.isdir(sp):
            if not os.path.exists(dp):
                os.replace(sp, dp)
                moved += 1
            else:
                moved += move_dir_contents(sp, dp)
                if not os.listdir(sp):
                    os.rmdir(sp)
        else:
            if os.path.exists(dp):
                os.remove(dp)
            os.replace(sp, dp)
            moved += 1
    return moved


def cleanup_empty_tree(root_dir):
    if not os.path.isdir(root_dir):
        return
    for dp, dns, fns in os.walk(root_dir, topdown=False):
        if not os.listdir(dp):
            os.rmdir(dp)


def move_voices_into_bycharacter():
    print("=== 1. Moving Voices/ByCharacter into ByCharacter/<char>/06_Voices/ ===")
    # 1a. Move 01_Raw_ACB_AWB/ByCharacter/<cf>/* -> ByCharacter/<dest>/06_Voices/01_Raw_ACB_AWB/
    raw_bychar = os.path.join(VOICES_ROOT, "01_Raw_ACB_AWB", "ByCharacter")
    raw_moved = 0
    if os.path.isdir(raw_bychar):
        for cf in sorted(os.listdir(raw_bychar)):
            sp = os.path.join(raw_bychar, cf)
            if not os.path.isdir(sp):
                continue
            dst = os.path.join(resolve_char_dest_dir(cf), "06_Voices", "01_Raw_ACB_AWB")
            raw_moved += move_dir_contents(sp, dst)
        cleanup_empty_tree(raw_bychar)
    print(f"  Moved Raw ACB/AWB variant folders: {raw_moved}")

    # 1b. Move 02_WAV & 03_OGG with Chinese category renaming
    for fmt_dir in ("02_WAV", "03_OGG"):
        src_bychar = os.path.join(VOICES_ROOT, fmt_dir, "ByCharacter")
        cat_moved = 0
        if not os.path.isdir(src_bychar):
            continue
        for cf in sorted(os.listdir(src_bychar)):
            char_src = os.path.join(src_bychar, cf)
            if not os.path.isdir(char_src):
                continue
            char_dst_v = os.path.join(resolve_char_dest_dir(cf), "06_Voices")
            # Remove old per-format _Voice_Lines.csv (we'll write a unified updated one directly in 06_Voices/)
            old_csv = os.path.join(char_src, "_Voice_Lines.csv")
            if os.path.isfile(old_csv):
                os.remove(old_csv)

            for var_name in sorted(os.listdir(char_src)):
                var_src = os.path.join(char_src, var_name)
                if not os.path.isdir(var_src):
                    continue
                for cat_name in sorted(os.listdir(var_src)):
                    cat_src = os.path.join(var_src, cat_name)
                    if not os.path.isdir(cat_src):
                        continue
                    cn_cat = map_category_cn(cat_name)
                    cat_dst = os.path.join(char_dst_v, fmt_dir, var_name, cn_cat)
                    os.makedirs(os.path.dirname(cat_dst), exist_ok=True)
                    if not os.path.exists(cat_dst):
                        os.replace(cat_src, cat_dst)
                        cat_moved += 1
                    else:
                        cat_moved += move_dir_contents(cat_src, cat_dst)
        cleanup_empty_tree(src_bychar)
        print(f"  Moved & renamed {fmt_dir} category dirs: {cat_moved}")


def move_spellcard_se_into_bycharacter():
    print("=== 2. Moving Audio/SE/SpellCard_ByCharacter into ByCharacter/<char>/07_SE_SpellCard/ ===")
    for sub in ("01_Raw_ACB", "02_WAV", "03_OGG"):
        src_sc = os.path.join(AUDIO_ROOT, "SE", sub, "SpellCard_ByCharacter")
        moved = 0
        if not os.path.isdir(src_sc):
            continue
        for cf in sorted(os.listdir(src_sc)):
            sp = os.path.join(src_sc, cf)
            if not os.path.isdir(sp):
                continue
            dst = os.path.join(resolve_char_dest_dir(cf), "07_SE_SpellCard", sub)
            moved += move_dir_contents(sp, dst)
        cleanup_empty_tree(src_sc)
        print(f"  Moved SE {sub} items: {moved}")


def rewrite_voice_path(old_rel, char_folder, category, fmt_dir):
    if not old_rel:
        return ""
    norm = old_rel.replace("/", "\\")
    # Already updated to ByCharacter\... or Voices\...
    if norm.startswith(("ByCharacter\\", "Voices\\")):
        return norm
    # Character voice: 02_WAV\ByCharacter\<cf>\<var>\<cat>\<file>
    prefix = f"{fmt_dir}\\ByCharacter\\{char_folder}\\"
    if char_folder and norm.startswith(prefix):
        rest = norm[len(prefix):]
        parts = rest.split("\\")
        if len(parts) >= 3:
            var_name, old_cat, fname = parts[0], parts[1], parts[-1]
            cn_cat = map_category_cn(old_cat)
            dest_char_rel = os.path.relpath(resolve_char_dest_dir(char_folder), EXTRACT_ROOT)
            return os.path.join(dest_char_rel, "06_Voices", fmt_dir, var_name, cn_cat, fname)
    # Non-character voice (MainStory / Tutorial) remains under Voices\
    return os.path.join("Voices", norm)


def rewrite_raw_acb_path(old_rel, char_folder):
    if not old_rel:
        return ""
    norm = old_rel.replace("/", "\\")
    if norm.startswith(("ByCharacter\\", "Voices\\")):
        return norm
    prefix = f"01_Raw_ACB_AWB\\ByCharacter\\{char_folder}\\"
    if char_folder and norm.startswith(prefix):
        rest = norm[len(prefix):]
        dest_char_rel = os.path.relpath(resolve_char_dest_dir(char_folder), EXTRACT_ROOT)
        return os.path.join(dest_char_rel, "06_Voices", "01_Raw_ACB_AWB", rest)
    return os.path.join("Voices", norm)


def update_indexes_and_readmes():
    print("=== 3. Updating Voices/_Voice_Index.csv, per-character CSVs, Audio/_SE_Index.csv & READMEs ===")

    # 3a. Update Voices/_Voice_Index.csv and write ByCharacter/<dest>/06_Voices/_Voice_Lines.csv
    v_idx_path = os.path.join(VOICES_ROOT, "_Voice_Index.csv")
    with open(v_idx_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        v_fields = list(reader.fieldnames)
        v_rows = list(reader)

    if "CategoryCN" not in v_fields:
        cat_pos = v_fields.index("Category") + 1
        v_fields.insert(cat_pos, "CategoryCN")

    by_char_voices = collections.defaultdict(list)
    missing_check = 0
    for r in v_rows:
        cf = r["CharFolder"]
        r["CategoryCN"] = map_category_cn(r["Category"]) if cf else r["Category"]
        r["WavRel"] = rewrite_voice_path(r["WavRel"], cf, r["Category"], "02_WAV")
        r["OggRel"] = rewrite_voice_path(r["OggRel"], cf, r["Category"], "03_OGG")
        r["RawAcbRel"] = rewrite_raw_acb_path(r["RawAcbRel"], cf)
        if cf:
            by_char_voices[cf].append(r)

    with open(v_idx_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=v_fields)
        w.writeheader()
        w.writerows(v_rows)

    per_v_fields = ["VariantID", "VariantTitle", "CategoryCN", "Category", "CueName", "VoiceID", "VoiceLabel", "TranscriptJP", "DurationSec", "WavRel", "OggRel"]
    for cf, rows in by_char_voices.items():
        v_dir = os.path.join(resolve_char_dest_dir(cf), "06_Voices")
        os.makedirs(v_dir, exist_ok=True)
        with open(os.path.join(v_dir, "_Voice_Lines.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=per_v_fields)
            w.writeheader()
            for r in rows:
                w.writerow({k: r[k] for k in per_v_fields})
    print(f"  Updated Voices/_Voice_Index.csv ({len(v_rows)} rows) and {len(by_char_voices)} per-character _Voice_Lines.csv")

    # 3b. Update Audio/_SE_Index.csv and write ByCharacter/<dest>/07_SE_SpellCard/_SE_SpellCard_Lines.csv
    se_idx_path = os.path.join(AUDIO_ROOT, "_SE_Index.csv")
    with open(se_idx_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        se_fields = list(reader.fieldnames)
        se_rows = list(reader)

    by_char_se = collections.defaultdict(list)
    for r in se_rows:
        cf = r["CharFolder"]
        for col, sub in (("WavRel", "02_WAV"), ("OggRel", "03_OGG")):
            old_p = r[col].replace("/", "\\")
            if old_p.startswith(("ByCharacter\\", "Audio\\")):
                continue
            sc_prefix = f"SE\\{sub}\\SpellCard_ByCharacter\\{cf}\\"
            if cf and old_p.startswith(sc_prefix):
                rest = old_p[len(sc_prefix):]
                dest_char_rel = os.path.relpath(resolve_char_dest_dir(cf), EXTRACT_ROOT)
                r[col] = os.path.join(dest_char_rel, "07_SE_SpellCard", sub, rest)
            else:
                r[col] = os.path.join("Audio", old_p)
        if cf:
            by_char_se[cf].append(r)

    with open(se_idx_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=se_fields)
        w.writeheader()
        w.writerows(se_rows)

    per_se_fields = ["VariantID", "VariantTitle", "AcbName", "CueName", "SampleRate", "Channels", "DurationSec", "WavRel", "OggRel"]
    for cf, rows in by_char_se.items():
        se_dir = os.path.join(resolve_char_dest_dir(cf), "07_SE_SpellCard")
        os.makedirs(se_dir, exist_ok=True)
        with open(os.path.join(se_dir, "_SE_SpellCard_Lines.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=per_se_fields)
            w.writeheader()
            for r in rows:
                w.writerow({k: r[k] for k in per_se_fields})
    print(f"  Updated Audio/_SE_Index.csv ({len(se_rows)} rows) and {len(by_char_se)} per-character _SE_SpellCard_Lines.csv")

    # 3c. Update ByCharacter/_Character_Index.csv and each character's README_Assets.txt
    c_idx_path = os.path.join(BYCHAR_ROOT, "_Character_Index.csv")
    with open(c_idx_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        c_fields = list(reader.fieldnames)
        c_rows = list(reader)

    for extra_col in ("VoicePacks", "VoiceTracks", "VoiceDurationMin", "SpellCardSETracks"):
        if extra_col not in c_fields:
            c_fields.append(extra_col)

    for row in c_rows:
        cf = row["FolderName"]
        v_ok = [r for r in by_char_voices.get(cf, []) if r["Status"] == "OK"]
        v_packs = len({r["AcbName"] for r in v_ok if r["AcbName"] != "Voice_TitleCall"})
        v_tracks = len(v_ok)
        v_dur_min = round(sum(float(r["DurationSec"]) for r in v_ok) / 60.0, 2)
        se_tracks = len(by_char_se.get(cf, []))

        row["VoicePacks"] = str(v_packs)
        row["VoiceTracks"] = str(v_tracks)
        row["VoiceDurationMin"] = str(v_dur_min)
        row["SpellCardSETracks"] = str(se_tracks)

        rm_path = os.path.join(BYCHAR_ROOT, cf, "README_Assets.txt")
        if os.path.isfile(rm_path):
            lines = open(rm_path, "r", encoding="utf-8").read().splitlines()
            # Remove any previous 06_Voices / 07_SE_SpellCard lines for idempotency
            lines = [ln for ln in lines if not ln.startswith(("06_Voices ", "07_SE_SpellCard "))]
            # Insert right after 05_VFX_Prefabs_Unity line
            out_lines = []
            inserted = False
            for ln in lines:
                out_lines.append(ln)
                if ln.startswith("05_VFX_Prefabs_Unity ") and not inserted:
                    out_lines.append(f"06_Voices (角色语音，原包/WAV/OGG 中文分类归档，详见 06_Voices/_Voice_Lines.csv): {v_tracks} 条 ({v_packs} 套包, {v_dur_min} 分钟)")
                    out_lines.append(f"07_SE_SpellCard (角色符卡专属音效，原包/WAV/OGG): {se_tracks} 条")
                    inserted = True
            open(rm_path, "w", encoding="utf-8").write("\n".join(out_lines) + "\n")

    with open(c_idx_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=c_fields)
        w.writeheader()
        w.writerows(c_rows)
    print(f"  Updated ByCharacter/_Character_Index.csv and {len(c_rows)} character README_Assets.txt files.")


def main():
    move_voices_into_bycharacter()
    move_spellcard_se_into_bycharacter()
    update_indexes_and_readmes()
    print("\nALL DONE!")


if __name__ == "__main__":
    main()
