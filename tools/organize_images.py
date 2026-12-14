import os
import re
import csv
import shutil
import hashlib
from collections import defaultdict, Counter

SRC_BASE = r'F:\GensouEclipse_Extract\UnityProject\ExportedProject\Assets'
DST_BASE = r'F:\GensouEclipse_Extract\Images'
IMG_EXTS = {'.png', '.jpg', '.jpeg'}

RE_BULLET = re.compile(r'(bullet|figshot|figbrshot|figoption|skilllaser|figbrlaser|enelaser|laser|danmaku|^shot_)', re.I)
RE_VFX = re.compile(r'(^ef[_\s\-]|^effect|^particle|^light[_\-]|^flash|^impact|^smoke|^wave|^stormtrail|^twirl|^tex_|^onmyo|magic_?circle|aura|glow|flare|spark|slash|trail|beam|flame|fire|ice|thunder|lightning|noise|flowmap|kira|shock|ring|hit[_\-]|^grad\d|^white_chip)', re.I)
RE_CHAR = re.compile(r'(^char|^chara|^emote|^card|^illust|^portrait|^cutin|^face|^skin|^icon|^avatar|^stand|^spine|^hero|^enemy|^boss)', re.I)
RE_BG = re.compile(r'(^bg[_\-]|^bg$|bgfloor|bgbase|bgpopup|^stage|^ikai|^hakurei|^mjinjya|^koumakan|^forest|^sky|^cloud|^ground|^map|chandelier|shrine|mansion)', re.I)

def name_rank(rel_path):
    """Lower rank = preferred canonical copy."""
    parts = rel_path.split(os.sep)
    top = parts[0]
    fname = os.path.basename(rel_path)
    stem = os.path.splitext(fname)[0]
    # Prefer _AssetBundleResources and _Main first because they preserve original paths
    if top == '_AssetBundleResources':
        tier = 0
    elif top == '_Main':
        tier = 1
    elif top == 'Resources':
        tier = 2
    elif top == 'Cubemap':
        tier = 3
    elif top == 'Texture2D':
        tier = 4
    else:
        tier = 5
    # Prefer filenames without trailing _0 / _1 / _12 duplicate suffixes from AssetRipper
    has_num_suffix = 1 if re.search(r'_\d+$', stem) else 0
    return (tier, has_num_suffix, len(rel_path), rel_path.lower())

def classify_texture2d(fname):
    if RE_BULLET.search(fname):
        return '03_Bullets_Danmaku'
    if RE_VFX.search(fname):
        return '02_VFX_Effects'
    if RE_CHAR.search(fname):
        return '04_Characters_Art_Cards'
    if RE_BG.search(fname):
        return '05_Backgrounds_Stages'
    return '06_UI_Misc'

def main():
    if os.path.exists(DST_BASE):
        shutil.rmtree(DST_BASE)
    os.makedirs(DST_BASE, exist_ok=True)

    # 1. Collect all image paths and group by size first (fast pre-filter before MD5!)
    by_size = defaultdict(list)
    total_files = 0
    for root, dirs, files in os.walk(SRC_BASE):
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext not in IMG_EXTS:
                continue
            full = os.path.join(root, f)
            rel = os.path.relpath(full, SRC_BASE)
            sz = os.path.getsize(full)
            by_size[sz].append((full, rel))
            total_files += 1

    print(f'Scanned {total_files} image files across {len(by_size)} unique sizes.')

    # 2. Deduplicate: only hash files that share the same byte size!
    # For unique-size files, no hashing needed at all (super fast!).
    groups = []  # list of (canonical_full, canonical_rel, size, dup_count)
    for sz, items in by_size.items():
        if len(items) == 1:
            full, rel = items[0]
            groups.append((full, rel, sz, 1))
        else:
            by_md5 = defaultdict(list)
            for full, rel in items:
                with open(full, 'rb') as fp:
                    h = hashlib.md5(fp.read()).hexdigest()
                by_md5[h].append((full, rel))
            for h, h_items in by_md5.items():
                h_items.sort(key=lambda x: name_rank(x[1]))
                canon_full, canon_rel = h_items[0]
                groups.append((canon_full, canon_rel, sz, len(h_items)))

    print(f'Unique images to export: {len(groups)}')

    # 3. Copy into categorized destination folders
    cat_counts = Counter()
    cat_bytes = Counter()
    used_dst = set()
    index_rows = []

    for canon_full, canon_rel, sz, dup_cnt in groups:
        parts = canon_rel.split(os.sep)
        top = parts[0]
        fname = os.path.basename(canon_rel)

        if top in ('_AssetBundleResources', '_Main'):
            cat = '01_ByOriginalPath'
            dst_rel = os.path.join(cat, canon_rel)
        elif top == 'Cubemap':
            cat = '05_Backgrounds_Stages'
            dst_rel = os.path.join(cat, 'Cubemap', fname)
        elif top == 'Texture2D':
            cat = classify_texture2d(fname)
            dst_rel = os.path.join(cat, fname)
        else:
            cat = '06_UI_Misc'
            dst_rel = os.path.join(cat, top, fname)

        # Avoid filename collision inside flat category folders
        dst_path = os.path.join(DST_BASE, dst_rel)
        if dst_path.lower() in used_dst:
            stem, ext = os.path.splitext(dst_path)
            n = 1
            while f'{stem}__dup{n}{ext}'.lower() in used_dst:
                n += 1
            dst_path = f'{stem}__dup{n}{ext}'
            dst_rel = os.path.relpath(dst_path, DST_BASE)
        used_dst.add(dst_path.lower())

        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        shutil.copy2(canon_full, dst_path)

        cat_counts[cat] += 1
        cat_bytes[cat] += sz
        index_rows.append((cat, dst_rel, canon_rel, sz, dup_cnt))

    # 4. Write CSV index
    index_rows.sort(key=lambda r: (r[0], r[1].lower()))
    csv_path = os.path.join(DST_BASE, 'index.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8-sig') as fp:
        w = csv.writer(fp)
        w.writerow(['Category', 'ImageRelativePath', 'UnityProjectRelativePath', 'SizeBytes', 'DuplicateCopiesInBundles'])
        w.writerows(index_rows)

    print('=== Export Summary ===')
    total_unique_bytes = 0
    for cat in sorted(cat_counts.keys()):
        mb = cat_bytes[cat] / 1024 / 1024
        total_unique_bytes += cat_bytes[cat]
        print(f'  {cat}: {cat_counts[cat]} images ({mb:.1f} MB)')
    print(f'TOTAL UNIQUE: {sum(cat_counts.values())} images ({total_unique_bytes/1024/1024:.1f} MB)')

if __name__ == '__main__':
    main()
