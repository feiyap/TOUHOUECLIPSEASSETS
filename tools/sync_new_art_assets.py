import os
import re
import csv
import sys
import shutil
import hashlib
from collections import defaultdict

EXTRACT_ROOT = r"F:\GensouEclipse_Extract"
RIPPED_ASSETS = os.path.join(EXTRACT_ROOT, "raw", "ripped_new_20261218", "ExportedProject", "Assets")
UNITY_ASSETS = os.path.join(EXTRACT_ROOT, "UnityProject", "ExportedProject", "Assets")
BYCHAR_ROOT = os.path.join(EXTRACT_ROOT, "ByCharacter")
IMAGES_ROOT = os.path.join(EXTRACT_ROOT, "Images")
TOOLS_DIR = os.path.join(EXTRACT_ROOT, "tools")

sys.path.insert(0, TOOLS_DIR)
import organize_images as oi
import organize_by_character as obc


def md5_file(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def copy_if_missing(src, dst, copy_meta=False):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    added = False
    if not os.path.exists(dst):
        shutil.copy2(src, dst)
        added = True
    if copy_meta and os.path.exists(src + ".meta") and not os.path.exists(dst + ".meta"):
        shutil.copy2(src + ".meta", dst + ".meta")
    return added


def sync_unity_project():
    src_ab = os.path.join(RIPPED_ASSETS, "_AssetBundleResources")
    dst_ab = os.path.join(UNITY_ASSETS, "_AssetBundleResources")
    added = 0
    for dp, _, fns in os.walk(src_ab):
        for f in fns:
            src = os.path.join(dp, f)
            rel = os.path.relpath(src, src_ab)
            dst = os.path.join(dst_ab, rel)
            if copy_if_missing(src, dst):
                added += 1
    print(f"Synced UnityProject/_AssetBundleResources: +{added} files")


def sync_by_character():
    src_ab = os.path.join(RIPPED_ASSETS, "_AssetBundleResources")
    # Discover skin labels from new Spine/AdvCharacter
    variant_labels = {}
    adv_dir = os.path.join(src_ab, "Spine", "AdvCharacter")
    if os.path.isdir(adv_dir):
        for d in sorted(os.listdir(adv_dir)):
            dp = os.path.join(adv_dir, d)
            if not os.path.isdir(dp):
                continue
            cid, vid = obc.detect_char_from_path(d)
            if not vid:
                continue
            for f in os.listdir(dp):
                if f.endswith("_Illust.png"):
                    stem = f[:-len("_Illust.png")]
                    parts = stem.split("_")
                    variant_labels[vid] = "_".join(parts[2:]) if len(parts) > 2 else "Default"
                    break

    touched_cids = defaultdict(lambda: defaultdict(int))
    touched_variants = defaultdict(set)

    for dp, _, fns in os.walk(src_ab):
        for f in sorted(fns):
            if f.endswith(".meta"):
                continue
            full = os.path.join(dp, f)
            ab_rel = os.path.relpath(full, src_ab)
            cid, vid = obc.detect_char_from_path(ab_rel)
            if not cid or cid not in obc.CHARACTERS:
                continue
            c_dir = os.path.join(BYCHAR_ROOT, obc.folder_name(cid))
            ab_norm = ab_rel.replace("\\", "/")
            ext = os.path.splitext(f)[1].lower()
            skin = variant_labels.get(vid, "Default")
            sub = f"{vid}_{skin}" if vid != cid else vid

            if ab_norm.startswith("Spine/AdvCharacter/"):
                if ext in (".png", ".bytes", ".txt"):
                    dst = os.path.join(c_dir, "01_Art_Standing_Spine", sub, f)
                    if copy_if_missing(full, dst):
                        touched_cids[cid]["standing"] += 1
                        touched_variants[cid].add(vid)
                elif ext == ".mat":
                    dst = os.path.join(c_dir, "05_VFX_Prefabs_Unity", "Referenced_Materials", f)
                    if copy_if_missing(full, dst, copy_meta=True):
                        touched_cids[cid]["mat"] += 1
            elif ab_norm.startswith("Spine/Character/"):
                if ext in (".png", ".bytes", ".txt"):
                    dst = os.path.join(c_dir, "02_Battle_SD_Spine", sub, f)
                    if copy_if_missing(full, dst):
                        touched_cids[cid]["sd"] += 1
                        touched_variants[cid].add(vid)
                elif ext == ".mat":
                    dst = os.path.join(c_dir, "05_VFX_Prefabs_Unity", "Referenced_Materials", f)
                    if copy_if_missing(full, dst, copy_meta=True):
                        touched_cids[cid]["mat"] += 1
            elif ab_norm.startswith("Character/"):
                if ext in (".png", ".jpg"):
                    # Dedup by MD5 against existing icons in 03_Avatars_Icons_Titles
                    icon_dir = os.path.join(c_dir, "03_Avatars_Icons_Titles")
                    existing_md5s = {md5_file(os.path.join(icon_dir, x)) for x in os.listdir(icon_dir) if os.path.isfile(os.path.join(icon_dir, x))} if os.path.isdir(icon_dir) else set()
                    h = md5_file(full)
                    if h not in existing_md5s:
                        dst = os.path.join(icon_dir, f)
                        if copy_if_missing(full, dst):
                            touched_cids[cid]["icons"] += 1
                            touched_variants[cid].add(vid)
                elif ext == ".prefab":
                    dst = os.path.join(c_dir, "05_VFX_Prefabs_Unity", "CharacterPrefab", vid, f)
                    if copy_if_missing(full, dst, copy_meta=True):
                        touched_cids[cid]["prefab"] += 1
                        touched_variants[cid].add(vid)

    # Update README_Assets.txt and _Character_Index.csv for touched characters
    idx_path = os.path.join(BYCHAR_ROOT, "_Character_Index.csv")
    with open(idx_path, "r", encoding="utf-8-sig", newline="") as f:
        idx_rows = list(csv.DictReader(f))
        idx_fields = list(idx_rows[0].keys())

    for cid, stats in sorted(touched_cids.items()):
        c_dir = os.path.join(BYCHAR_ROOT, obc.folder_name(cid))
        print(f"ByCharacter updated {obc.folder_name(cid)}: {dict(stats)}")
        # Recount actual files on disk for this character
        def count_files(sub_rel, exts=None, skip_meta=True):
            p = os.path.join(c_dir, sub_rel)
            if not os.path.isdir(p):
                return 0
            c = 0
            for d, _, fs in os.walk(p):
                for fn in fs:
                    if skip_meta and fn.endswith(".meta"):
                        continue
                    if exts and os.path.splitext(fn)[1].lower() not in exts:
                        continue
                    c += 1
            return c

        standing_cnt = count_files("01_Art_Standing_Spine")
        sd_cnt = count_files("02_Battle_SD_Spine")
        icon_cnt = count_files("03_Avatars_Icons_Titles", {".png", ".jpg"})
        vfx_tex_cnt = count_files("04_VFX_Textures", {".png", ".jpg"})
        # Prefabs exclude Referenced_Materials & Referenced_Anims
        prefab_cnt = 0
        p_root = os.path.join(c_dir, "05_VFX_Prefabs_Unity")
        if os.path.isdir(p_root):
            for sub in os.listdir(p_root):
                if sub in ("Referenced_Materials", "Referenced_Anims"):
                    continue
                prefab_cnt += count_files(os.path.join("05_VFX_Prefabs_Unity", sub))
        mat_cnt = count_files(os.path.join("05_VFX_Prefabs_Unity", "Referenced_Materials"))
        anim_cnt = count_files(os.path.join("05_VFX_Prefabs_Unity", "Referenced_Anims"))

        # Update row in _Character_Index.csv
        for row in idx_rows:
            if row["CharID"] == cid:
                # Merge variant labels into Variants string
                cur_vars = [v.strip() for v in row["Variants"].split(",") if v.strip()]
                var_map = {}
                for v in cur_vars:
                    m = re.match(r"^(\d+)(?:\((.*)\))?$", v)
                    if m:
                        var_map[m.group(1)] = m.group(2) or ""
                for vid in touched_variants[cid]:
                    lbl = variant_labels.get(vid, "")
                    if vid not in var_map or (lbl and not var_map[vid]):
                        var_map[vid] = lbl
                new_vars_str = ", ".join(f"{k}({v})" if v else k for k, v in sorted(var_map.items()))
                row["VariantCount"] = str(len(var_map))
                row["Variants"] = new_vars_str
                row["StandingSpineFiles"] = str(standing_cnt)
                row["BattleSDSpineFiles"] = str(sd_cnt)
                row["IconsAndAvatarsPNG"] = str(icon_cnt)
                row["ExclusiveVFXTexturesPNG"] = str(vfx_tex_cnt)
                row["VFXPrefabs"] = str(prefab_cnt)

                # Update README_Assets.txt counts & variant line preserving shared VFX list
                rm_path = os.path.join(c_dir, "README_Assets.txt")
                if os.path.exists(rm_path):
                    lines = open(rm_path, "r", encoding="utf-8").read().splitlines()
                    out_lines = []
                    for ln in lines:
                        if ln.startswith("包含版本/皮肤变体:"):
                            out_lines.append(f"包含版本/皮肤变体: {new_vars_str}")
                        elif ln.startswith("01_Art_Standing_Spine "):
                            out_lines.append(f"01_Art_Standing_Spine (高清动态立绘 Spine 文件): {standing_cnt}")
                        elif ln.startswith("02_Battle_SD_Spine "):
                            out_lines.append(f"02_Battle_SD_Spine (战斗 SD 小人 Spine 文件): {sd_cnt}")
                        elif ln.startswith("03_Avatars_Icons_Titles "):
                            out_lines.append(f"03_Avatars_Icons_Titles (头像/图标/称号框 PNG): {icon_cnt}")
                        elif ln.startswith("04_VFX_Textures "):
                            out_lines.append(f"04_VFX_Textures (专属特效与弹幕贴图 PNG，已去重): {vfx_tex_cnt}")
                        elif ln.startswith("05_VFX_Prefabs_Unity "):
                            out_lines.append(f"05_VFX_Prefabs_Unity (符卡/技能/弹幕/演出 Prefab): {prefab_cnt} (另含专属材质 {mat_cnt}, 动画 {anim_cnt})")
                        else:
                            out_lines.append(ln)
                    open(rm_path, "w", encoding="utf-8").write("\n".join(out_lines) + "\n")

    with open(idx_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=idx_fields)
        w.writeheader()
        w.writerows(idx_rows)


def sync_images():
    # Index all existing images in Images/ by file size first, then MD5 lazily
    existing_by_size = defaultdict(list)
    existing_rel_set = set()
    for dp, _, fns in os.walk(IMAGES_ROOT):
        for f in fns:
            if os.path.splitext(f)[1].lower() in oi.IMG_EXTS:
                full = os.path.join(dp, f)
                rel = os.path.relpath(full, IMAGES_ROOT)
                existing_rel_set.add(rel.lower())
                existing_by_size[os.path.getsize(full)].append(full)

    md5_cache = {}
    def get_md5(p):
        if p not in md5_cache:
            md5_cache[p] = md5_file(p)
        return md5_cache[p]

    # Collect candidate images from RIPPED_ASSETS, prioritizing _AssetBundleResources before Texture2D
    candidates = []
    for dp, _, fns in os.walk(RIPPED_ASSETS):
        for f in fns:
            if os.path.splitext(f)[1].lower() in oi.IMG_EXTS:
                full = os.path.join(dp, f)
                rel = os.path.relpath(full, RIPPED_ASSETS)
                candidates.append((oi.name_rank(rel), full, rel, os.path.getsize(full)))
    candidates.sort(key=lambda x: x[0])

    # Deduplicate candidates internally & against existing Images/
    new_added = []
    seen_new_md5 = set()
    for _, full, rel, sz in candidates:
        h = md5_file(full)
        if h in seen_new_md5:
            continue
        # Check against existing Images/ of same size
        dup_existing = False
        if sz in existing_by_size:
            for ep in existing_by_size[sz]:
                if get_md5(ep) == h:
                    dup_existing = True
                    break
        if dup_existing:
            continue
        seen_new_md5.add(h)

        parts = rel.split(os.sep)
        top = parts[0]
        fname = os.path.basename(rel)
        if top in ("_AssetBundleResources", "_Main", "Resources", "Cubemap"):
            cat = "01_ByOriginalPath"
            dst_rel = os.path.join(cat, rel)
        else:
            cat = oi.classify_texture2d(fname)
            dst_rel = os.path.join(cat, fname)
            if dst_rel.lower() in existing_rel_set:
                stem, ext = os.path.splitext(fname)
                dst_rel = os.path.join(cat, f"{stem}_{h[:6]}{ext}")

        dst_full = os.path.join(IMAGES_ROOT, dst_rel)
        os.makedirs(os.path.dirname(dst_full), exist_ok=True)
        shutil.copy2(full, dst_full)
        existing_rel_set.add(dst_rel.lower())
        existing_by_size[sz].append(dst_full)
        md5_cache[dst_full] = h
        new_added.append((cat, dst_rel, rel, sz, 1))

    # Append new rows to Images/index.csv
    idx_csv = os.path.join(IMAGES_ROOT, "index.csv")
    if new_added and os.path.exists(idx_csv):
        with open(idx_csv, "r", encoding="utf-8-sig", newline="") as f:
            header = next(csv.reader(f))
        with open(idx_csv, "a", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            for row in new_added:
                w.writerow(row[:len(header)])

    print(f"Synced Images/: +{len(new_added)} unique new PNGs")
    for cat, dst_rel, src_rel, sz, _ in new_added:
        print(f"  + [{cat}] {dst_rel} ({sz/1024:.1f} KB)")


def main():
    sync_unity_project()
    sync_by_character()
    sync_images()


if __name__ == "__main__":
    main()
