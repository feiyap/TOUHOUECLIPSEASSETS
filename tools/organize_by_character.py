import os
import re
import csv
import shutil
import hashlib
from collections import defaultdict, Counter

ASSETS = r'F:\GensouEclipse_Extract\UnityProject\ExportedProject\Assets'
AB_ROOT = os.path.join(ASSETS, '_AssetBundleResources')
OUT_ROOT = r'F:\GensouEclipse_Extract\ByCharacter'

# 54 playable/boss characters + 5 story NPCs
CHARACTERS = {
    '1001': ('博丽灵梦', 'Reimu', ['reimu', 'hakureireimu']),
    '1002': ('雾雨魔理沙', 'Marisa', ['marisa', 'kirisamemarisa', 'krisamemarisa']),
    '1003': ('琪露诺', 'Cirno', ['cirno', 'chiruno']),
    '1004': ('十六夜咲夜', 'Sakuya', ['sakuya', 'izayoisakuya']),
    '1005': ('魂魄妖梦', 'Youmu', ['youmu', 'konpakuyoumu']),
    '1006': ('八云紫', 'Yukari', ['yukari', 'yakumoyukari']),
    '1007': ('铃仙', 'Reisen', ['reisen', 'udonge', 'reisenudongeininaba']),
    '1008': ('河城荷取', 'Nitori', ['nitori', 'kawashiro']),
    '1009': ('东风谷早苗', 'Sanae', ['sanae', 'kochiya']),
    '1010': ('蕾米莉亚', 'Remilia', ['remilia', 'remiria']),
    '1011': ('村纱水蜜', 'Murasa', ['murasa']),
    '1012': ('茨木华扇', 'Kasen', ['kasen', 'ibaraki']),
    '1013': ('伊吹萃香', 'Suika', ['suika', 'ibuki']),
    '1014': ('古明地觉', 'Satori', ['satori', 'komeijisatori']),
    '1015': ('物部布都', 'Futo', ['futo', 'mononobe']),
    '1016': ('射命丸文', 'Aya', ['shameimaru', 'syameimaru', 'aya']),
    '1017': ('爱丽丝', 'Alice', ['alice', 'margatroid']),
    '1018': ('多多良小伞', 'Kogasa', ['kogasa', 'tatara']),
    '1019': ('西行寺幽幽子', 'Yuyuko', ['yuyuko', 'saigyouji', 'saigyoji']),
    '1020': ('丰聪耳神子', 'Miko', ['toyosatomimi', 'miko']),
    '1021': ('芙兰朵露', 'Flandre', ['flandre', 'frandoll', 'destrofran', 'fran']),
    '1022': ('上白泽慧音', 'Keine', ['keine', 'kamisirasawa', 'kamishirasawa']),
    '1023': ('因幡帝', 'Tewi', ['tewi', 'inabatei', 'inaba']),
    '1024': ('小野冢小町', 'Komachi', ['komachi', 'komati', 'onozuka']),
    '1025': ('犬走椛', 'Momiji', ['momiji', 'inubasir', 'inubashiri']),
    '1026': ('星熊勇仪', 'Yuugi', ['yuugi', 'hosiguma', 'hoshiguma']),
    '1027': ('古明地恋', 'Koishi', ['koishi', 'koisi']),
    '1028': ('圣白莲', 'Byakuren', ['byakuren', 'hijiri']),
    '1029': ('八云蓝', 'Ran', ['yakumoran', 'ran']),
    '1030': ('八意永琳', 'Eirin', ['eirin', 'yagokoro']),
    '1031': ('蓬莱山辉夜', 'Kaguya', ['kaguya', 'houraisan']),
    '1032': ('洩矢诹访子', 'Suwako', ['suwako', 'moriya']),
    '1033': ('火焰猫燐', 'Orin', ['orin', 'kaenbyou']),
    '1034': ('苏我屠自古', 'Tojiko', ['tojiko', 'sogano']),
    '1035': ('米斯蒂娅', 'Mystia', ['mystia', 'mistia', 'lorelei']),
    '1036': ('少名针妙丸', 'Shinmyoumaru', ['shinmyoumaru', 'sinmyoumaru', 'sukuna']),
    '1037': ('灵乌路空', 'Utsuho', ['utsuho', 'utuho', 'reiuji', 'okuu']),
    '1038': ('今泉影狼', 'Kagerou', ['kagerou', 'imaizumi']),
    '1039': ('红美铃', 'Meiling', ['meiling', 'meirin', 'honmeirin']),
    '1040': ('比那名居天子', 'Tenshi', ['tenshi', 'tensi', 'hinanai', 'hinanawi']),
    '1041': ('鬼人正邪', 'Seija', ['seija', 'seijya', 'kijin']),
    '1042': ('橙', 'Chen', ['chen']),
    '1043': ('八坂神奈子', 'Kanako', ['kanako', 'yasaka']),
    '1044': ('帕秋莉', 'Patchouli', ['patchouli', 'pache']),
    '1045': ('四季映姬', 'Shikieiki', ['shikieiki', 'yamaxanadu', 'eiki']),
    '1046': ('风见幽香', 'Yuuka', ['yuuka', 'kazami']),
    '1047': ('小恶魔', 'Koakuma', ['koakuma']),
    '1048': ('藤原妹红', 'Mokou', ['mokou', 'fujiwara']),
    '1049': ('秦心', 'Kokoro', ['kokoro', 'hatano']),
    '1050': ('露米娅', 'Rumia', ['rumia']),
    '1051': ('绵月依姬', 'Yorihime', ['yorihime']),
    '1052': ('键山雏', 'Hina', ['kagiyama', 'hina']),
    '1053': ('绵月丰姬', 'Toyohime', ['toyohime']),
    '1054': ('封兽鵺', 'Nue', ['houjuu', 'nue']),
    '1901': ('森近霖之助_NPC', 'Rinnosuke', ['rinnosuke', 'morichika']),
    '1902': ('本居小铃_NPC', 'Kosuzu', ['kosuzu', 'motoori']),
    '1903': ('稗田阿求_NPC', 'Akyuu', ['akyuu', 'hieda']),
    '1904': ('奥野田美宵_NPC', 'Miyoi', ['miyoi', 'okunoda']),
    '1905': ('上白泽慧音_NPC', 'Keine_NPC', []),
}

UNRELEASED_IDS = {'1055', '1056', '1057', '1058'}

GUID_RE = re.compile(r'guid:\s*([0-9a-f]{32})')
ID7_RE = re.compile(r'(?<!\d)(10\d{2})(\d{3})(?!\d)')
ABIL7_RE = re.compile(r'(?<!\d)70(\d{2})(\d{3})(?!\d)')
GEAR8_RE = re.compile(r'(?<!\d)2(10\d{2})(\d{3})(?!\d)')
SKIN9_RE = re.compile(r'(?<!\d)(10\d{2})(\d{3})\d{2}(?!\d)')
NPC4_RE = re.compile(r'(?<!\d)(190[1-5])(?!\d)')

# Compile strict word-boundary regexes for Texture2D name matching (for unnumbered VFX like ef_inaba_magic_circle.png)
# Short/ambiguous names only match with underscore/start/end boundaries around VFX prefixes
ALIAS_PATTERNS = []
for cid, (cn, en, aliases) in CHARACTERS.items():
    for al in aliases:
        pat = re.compile(rf'(?:^|[_\-\s]){re.escape(al)}(?:$|[_\-\s\d])', re.I)
        ALIAS_PATTERNS.append((cid, al, pat))

def folder_name(cid):
    cn, en, _ = CHARACTERS[cid]
    return f'{cid}_{cn}_{en}'

def detect_char_from_path(rel):
    """Return (base4_id, variant_id_or_base4) from path/filename if numeric ID matches."""
    m = ID7_RE.search(rel)
    if m:
        b4, sub = m.group(1), m.group(2)
        if b4 in CHARACTERS or b4 in UNRELEASED_IDS:
            return b4, b4 + sub
    m = ABIL7_RE.search(rel)
    if m:
        b4 = '10' + m.group(1)
        if b4 in CHARACTERS:
            return b4, b4 + m.group(2)
    m = GEAR8_RE.search(rel)
    if m:
        b4 = m.group(1)
        if b4 in CHARACTERS or b4 in UNRELEASED_IDS:
            return b4, b4 + m.group(2)
    m = SKIN9_RE.search(rel)
    if m:
        b4 = m.group(1)
        if b4 in CHARACTERS or b4 in UNRELEASED_IDS:
            return b4, b4 + m.group(2)
    m = NPC4_RE.search(rel)
    if m:
        b4 = m.group(1)
        if b4 in CHARACTERS:
            return b4, b4
    return None, None

def build_guid_index():
    """Index GUID -> rel_path for asset types relevant to art & VFX (skips huge MonoBehaviour/Scripts/Sprite dirs)."""
    guid_to_rel = {}
    scan_dirs = [
        'Texture2D', 'Material', 'AnimationClip', 'AnimatorController',
        'Mesh', 'Shader', 'Cubemap', 'GameObject', 'Resources',
        '_AssetBundleResources', '_Main'
    ]
    for sd in scan_dirs:
        full_sd = os.path.join(ASSETS, sd)
        if not os.path.isdir(full_sd):
            continue
        for root, dirs, files in os.walk(full_sd):
            for f in files:
                if not f.endswith('.meta'):
                    continue
                mp = os.path.join(root, f)
                asset_full = mp[:-5]
                if not os.path.isfile(asset_full):
                    continue
                try:
                    with open(mp, 'r', encoding='utf-8', errors='ignore') as fp:
                        for i in range(6):
                            line = fp.readline()
                            if not line:
                                break
                            if line.startswith('guid:'):
                                guid_to_rel[line.split(':', 1)[1].strip()] = os.path.relpath(asset_full, ASSETS)
                                break
                except OSError:
                    pass
    return guid_to_rel

def extract_guids(full_path):
    try:
        with open(full_path, 'r', encoding='utf-8', errors='ignore') as fp:
            return set(GUID_RE.findall(fp.read()))
    except OSError:
        return set()

def copy_file(src_rel, dst_full, copy_meta=False):
    src_full = os.path.join(ASSETS, src_rel)
    if not os.path.isfile(src_full):
        return False
    os.makedirs(os.path.dirname(dst_full), exist_ok=True)
    shutil.copy2(src_full, dst_full)
    if copy_meta and os.path.isfile(src_full + '.meta'):
        shutil.copy2(src_full + '.meta', dst_full + '.meta')
    return True

def md5_file(full_path):
    with open(full_path, 'rb') as fp:
        return hashlib.md5(fp.read()).hexdigest()

def main():
    print('Step 1: Building targeted GUID index (Textures, Materials, Animations, Meshes, Shaders, AB)...')
    guid_to_rel = build_guid_index()
    print(f'  Indexed {len(guid_to_rel)} asset GUIDs.')

    # Discover skin variant names from Spine/AdvCharacter
    variant_labels = {}  # variant_id -> friendly skin label
    adv_spine_dir = os.path.join(AB_ROOT, 'Spine', 'AdvCharacter')
    if os.path.isdir(adv_spine_dir):
        for d in sorted(os.listdir(adv_spine_dir)):
            dp = os.path.join(adv_spine_dir, d)
            if not os.path.isdir(dp): continue
            cid, vid = detect_char_from_path(d)
            if not vid: continue
            for f in os.listdir(dp):
                if f.endswith('_Illust.png'):
                    # e.g. 1019002_SaigyoujiYuyuko_Dress_Illust.png -> Dress
                    stem = f[:-len('_Illust.png')]
                    parts = stem.split('_')
                    skin = '_'.join(parts[2:]) if len(parts) > 2 else 'Default'
                    variant_labels[vid] = skin
                    break

    # Step 2: Classify direct files under _AssetBundleResources
    char_standing = defaultdict(list)     # cid -> [(vid, rel)]
    char_sd_spine = defaultdict(list)     # cid -> [(vid, rel)]
    char_icons = defaultdict(list)        # cid -> [(vid, rel)]
    char_vfx_prefabs = defaultdict(list)  # cid -> [(subcat, vid, rel)]
    char_vfx_direct_tex = defaultdict(set)# cid -> set(rel)
    char_variants = defaultdict(set)      # cid -> set(vid)
    unreleased_files = defaultdict(list)  # cid -> [rel]

    for root, dirs, files in os.walk(AB_ROOT):
        for f in files:
            if f.endswith('.meta'): continue
            full = os.path.join(root, f)
            rel = os.path.relpath(full, ASSETS)
            ab_rel = os.path.relpath(full, AB_ROOT)
            cid, vid = detect_char_from_path(ab_rel)
            if not cid:
                continue
            if cid in UNRELEASED_IDS:
                if f.lower().endswith(('.png', '.jpg')):
                    unreleased_files[cid].append(rel)
                continue

            char_variants[cid].add(vid)
            ab_norm = ab_rel.replace('\\', '/')
            ext = os.path.splitext(f)[1].lower()

            if ab_norm.startswith('Spine/AdvCharacter/'):
                if ext in ('.png', '.bytes', '.txt'):
                    char_standing[cid].append((vid, rel))
            elif ab_norm.startswith('Spine/Character/'):
                if ext in ('.png', '.bytes', '.txt'):
                    char_sd_spine[cid].append((vid, rel))
            elif ab_norm.startswith(('Character/', 'AB_Icon_Skill/', 'AB_Icon_SkinChange/', 'AB_Icon_Gear/', 'TitleFrame/')):
                if ext in ('.png', '.jpg'):
                    char_icons[cid].append((vid, rel))
                elif ext == '.prefab':
                    char_vfx_prefabs[cid].append(('CharacterPrefab', vid, rel))
            elif ab_norm.startswith('InGame/SpellCard/'):
                if ext in ('.prefab', '.anim', '.mat', '.playable', '.png'):
                    char_vfx_prefabs[cid].append(('SpellCard', vid, rel))
                    if ext == '.png': char_vfx_direct_tex[cid].add(rel)
            elif ab_norm.startswith('InGame/Enemies/BossBullets/'):
                if ext in ('.prefab', '.anim', '.mat', '.png'):
                    char_vfx_prefabs[cid].append(('BossBullets', vid, rel))
                    if ext == '.png': char_vfx_direct_tex[cid].add(rel)
            elif ab_norm.startswith('InGame/Players/'):
                if ext in ('.prefab', '.anim', '.mat', '.png'):
                    char_vfx_prefabs[cid].append(('PlayerWeapon_Option', vid, rel))
                    if ext == '.png': char_vfx_direct_tex[cid].add(rel)
            elif ab_norm.startswith('InGame/SkillEntities/'):
                if ext in ('.prefab', '.anim', '.mat', '.png'):
                    char_vfx_prefabs[cid].append(('SkillAbility', vid, rel))
                    if ext == '.png': char_vfx_direct_tex[cid].add(rel)
            elif ab_norm.startswith('StageEvent/'):
                if ext in ('.prefab', '.anim', '.mat', '.playable', '.png'):
                    char_vfx_prefabs[cid].append(('StageEvent', vid, rel))
                    if ext == '.png': char_vfx_direct_tex[cid].add(rel)
            elif ext in ('.png', '.jpg'):
                char_icons[cid].append((vid, rel))

    # Step 3: Also scan Texture2D/ for numeric IDs or explicit character name VFX textures
    tex2d_dir = os.path.join(ASSETS, 'Texture2D')
    if os.path.isdir(tex2d_dir):
        for f in os.listdir(tex2d_dir):
            if not f.lower().endswith(('.png', '.jpg')):
                continue
            rel = os.path.join('Texture2D', f)
            cid, vid = detect_char_from_path(f)
            if cid and cid in CHARACTERS:
                char_variants[cid].add(vid)
                char_vfx_direct_tex[cid].add(rel)
                continue
            # Check explicit character name aliases in Texture2D (e.g. ef_inaba_magic_circle.png, Fig_Reimu_*)
            matched_cids = set()
            for a_cid, al, pat in ALIAS_PATTERNS:
                if pat.search(f):
                    matched_cids.add(a_cid)
            if len(matched_cids) == 1:
                only_cid = next(iter(matched_cids))
                char_vfx_direct_tex[only_cid].add(rel)

    # Step 4: Recursive GUID dependency resolution for each character's VFX prefabs!
    # Trace: Prefab -> Material / AnimationClip / Playable / Nested Prefab -> Texture2D / Mesh / Shader
    print('Step 2: Tracing GUID dependencies from character VFX prefabs -> materials/anims -> textures...')
    yaml_exts = {'.prefab', '.mat', '.anim', '.playable', '.controller'}
    guid_cache = {}
    def get_deps(rel):
        if rel not in guid_cache:
            ext = os.path.splitext(rel)[1].lower()
            if ext in yaml_exts:
                guids = extract_guids(os.path.join(ASSETS, rel))
                guid_cache[rel] = [guid_to_rel[g] for g in guids if g in guid_to_rel]
            else:
                guid_cache[rel] = []
        return guid_cache[rel]

    char_ref_textures = defaultdict(set)  # cid -> set(rel)
    char_ref_mats = defaultdict(set)      # cid -> set(rel)
    char_ref_anims = defaultdict(set)     # cid -> set(rel)
    tex_used_by_chars = defaultdict(set)  # tex_rel -> set(cid)
    mat_used_by_chars = defaultdict(set)  # mat_rel -> set(cid)

    for cid, items in char_vfx_prefabs.items():
        # BFS up to depth 4 from VFX prefabs (skip CharacterPrefab to keep VFX clean, or include SpellCard/BossBullets/PlayerWeapon/SkillAbility/StageEvent)
        queue = []
        visited = set()
        for subcat, vid, rel in items:
            if subcat == 'CharacterPrefab':
                continue
            if rel not in visited:
                visited.add(rel)
                queue.append((rel, 0))
        while queue:
            cur, depth = queue.pop(0)
            if depth >= 4:
                continue
            for dep in get_deps(cur):
                if dep in visited:
                    continue
                visited.add(dep)
                ext = os.path.splitext(dep)[1].lower()
                if ext in ('.png', '.jpg'):
                    char_ref_textures[cid].add(dep)
                    tex_used_by_chars[dep].add(cid)
                elif ext == '.mat':
                    char_ref_mats[cid].add(dep)
                    mat_used_by_chars[dep].add(cid)
                    queue.append((dep, depth + 1))
                elif ext in ('.anim', '.playable', '.controller'):
                    char_ref_anims[cid].add(dep)
                    queue.append((dep, depth + 1))
                elif ext == '.prefab':
                    queue.append((dep, depth + 1))

    # Step 5: Compute MD5 only for referenced/direct textures to deduplicate within each character and shared pool
    print('Step 3: Deduplicating textures and writing F:\\GensouEclipse_Extract\\ByCharacter ...')
    if os.path.exists(OUT_ROOT):
        shutil.rmtree(OUT_ROOT)
    os.makedirs(OUT_ROOT, exist_ok=True)

    # Identify shared VFX textures (referenced by >= 4 characters and NOT directly named with a single char ID)
    md5_cache = {}
    def get_md5(rel):
        if rel not in md5_cache:
            md5_cache[rel] = md5_file(os.path.join(ASSETS, rel))
        return md5_cache[rel]

    # Map texture MD5 -> set of cids using it via GUID
    md5_to_chars = defaultdict(set)
    md5_best_rel = {}
    for tex_rel, cids in tex_used_by_chars.items():
        h = get_md5(tex_rel)
        md5_to_chars[h].update(cids)
        # Prefer cleaner filename (shorter / no _12 suffix)
        if h not in md5_best_rel or len(os.path.basename(tex_rel)) < len(os.path.basename(md5_best_rel[h])):
            md5_best_rel[h] = tex_rel

    SHARED_THRESHOLD = 4
    shared_md5s = {h for h, cids in md5_to_chars.items() if len(cids) >= SHARED_THRESHOLD}

    # Export shared common VFX textures
    shared_dir = os.path.join(OUT_ROOT, '_00_Shared_Common_VFX_Textures')
    os.makedirs(shared_dir, exist_ok=True)
    shared_used_names = set()
    md5_to_shared_name = {}
    for h in sorted(shared_md5s):
        rel = md5_best_rel[h]
        bn = os.path.basename(rel)
        if bn.lower() in shared_used_names:
            stem, ext = os.path.splitext(bn)
            bn = f'{stem}_{h[:6]}{ext}'
        shared_used_names.add(bn.lower())
        md5_to_shared_name[h] = bn
        copy_file(rel, os.path.join(shared_dir, bn), copy_meta=False)

    print(f'  Exported {len(shared_md5s)} shared common VFX textures (used by >= {SHARED_THRESHOLD} chars).')

    # Export unreleased placeholder icons
    if unreleased_files:
        unrel_dir = os.path.join(OUT_ROOT, '_99_Unreleased_1055_1058')
        for cid, rels in sorted(unreleased_files.items()):
            for rel in rels:
                copy_file(rel, os.path.join(unrel_dir, cid, os.path.basename(rel)))

    # Export each character folder
    summary_rows = []
    total_exported_files = 0

    for cid in sorted(CHARACTERS.keys()):
        cn, en, _ = CHARACTERS[cid]
        c_dir = os.path.join(OUT_ROOT, folder_name(cid))
        os.makedirs(c_dir, exist_ok=True)

        # 01_Art_Standing_Spine
        standing_cnt = 0
        for vid, rel in char_standing[cid]:
            skin = variant_labels.get(vid, 'Default')
            sub = f'{vid}_{skin}' if vid != cid else vid
            dst = os.path.join(c_dir, '01_Art_Standing_Spine', sub, os.path.basename(rel))
            if copy_file(rel, dst):
                standing_cnt += 1

        # 02_Battle_SD_Spine
        sd_cnt = 0
        for vid, rel in char_sd_spine[cid]:
            skin = variant_labels.get(vid, 'Default')
            sub = f'{vid}_{skin}' if vid != cid else vid
            dst = os.path.join(c_dir, '02_Battle_SD_Spine', sub, os.path.basename(rel))
            if copy_file(rel, dst):
                sd_cnt += 1

        # 03_Avatars_Icons_Titles (dedup by MD5 per char)
        icon_cnt = 0
        seen_icon_md5 = set()
        seen_icon_names = set()
        for vid, rel in sorted(char_icons[cid]):
            h = get_md5(rel)
            if h in seen_icon_md5:
                continue
            seen_icon_md5.add(h)
            bn = os.path.basename(rel)
            if bn.lower() in seen_icon_names:
                stem, ext = os.path.splitext(bn)
                bn = f'{stem}_{h[:5]}{ext}'
            seen_icon_names.add(bn.lower())
            dst = os.path.join(c_dir, '03_Avatars_Icons_Titles', bn)
            if copy_file(rel, dst):
                icon_cnt += 1

        # 04_VFX_Textures (direct ID/name matched + exclusive GUID-referenced VFX textures, dedup by MD5)
        vfx_tex_cnt = 0
        seen_vfx_md5 = set()
        seen_vfx_names = set()
        shared_refs_for_char = set()

        # First: direct matched textures (always keep in character folder)
        direct_candidates = sorted(char_vfx_direct_tex[cid], key=lambda r: (len(os.path.basename(r)), r.lower()))
        for rel in direct_candidates:
            h = get_md5(rel)
            if h in seen_vfx_md5:
                continue
            seen_vfx_md5.add(h)
            bn = os.path.basename(rel)
            if bn.lower() in seen_vfx_names:
                stem, ext = os.path.splitext(bn)
                bn = f'{stem}_{h[:5]}{ext}'
            seen_vfx_names.add(bn.lower())
            dst = os.path.join(c_dir, '04_VFX_Textures', bn)
            if copy_file(rel, dst):
                vfx_tex_cnt += 1

        # Second: GUID-referenced textures (put exclusive ones in 04_VFX_Textures, record shared ones)
        ref_candidates = sorted(char_ref_textures[cid], key=lambda r: (len(os.path.basename(r)), r.lower()))
        for rel in ref_candidates:
            h = get_md5(rel)
            if h in seen_vfx_md5:
                continue
            if h in shared_md5s:
                shared_refs_for_char.add(md5_to_shared_name[h])
                continue
            seen_vfx_md5.add(h)
            bn = os.path.basename(rel)
            if bn.lower() in seen_vfx_names:
                stem, ext = os.path.splitext(bn)
                bn = f'{stem}_{h[:5]}{ext}'
            seen_vfx_names.add(bn.lower())
            dst = os.path.join(c_dir, '04_VFX_Textures', bn)
            if copy_file(rel, dst):
                vfx_tex_cnt += 1

        # 05_VFX_Prefabs_Unity (keep .meta so Unity GUID links work!)
        prefab_cnt = 0
        for subcat, vid, rel in char_vfx_prefabs[cid]:
            dst = os.path.join(c_dir, '05_VFX_Prefabs_Unity', subcat, vid, os.path.basename(rel))
            if copy_file(rel, dst, copy_meta=True):
                prefab_cnt += 1
        # Copy character-exclusive referenced Materials & Anims (< 4 chars) into 05_VFX_Prefabs_Unity
        mat_cnt = 0
        for mrel in sorted(char_ref_mats[cid]):
            if len(mat_used_by_chars[mrel]) < SHARED_THRESHOLD:
                dst = os.path.join(c_dir, '05_VFX_Prefabs_Unity', 'Referenced_Materials', os.path.basename(mrel))
                if copy_file(mrel, dst, copy_meta=True):
                    mat_cnt += 1
        anim_cnt = 0
        for arel in sorted(char_ref_anims[cid]):
            dst = os.path.join(c_dir, '05_VFX_Prefabs_Unity', 'Referenced_Anims', os.path.basename(arel))
            if copy_file(arel, dst, copy_meta=True):
                anim_cnt += 1

        # Write README_Assets.txt
        variants_str = ', '.join(
            f"{v}({variant_labels[v]})" if v in variant_labels else v
            for v in sorted(char_variants[cid])
        )
        readme_lines = [
            f'角色: {cid} {cn} ({en})',
            f'包含版本/皮肤变体: {variants_str or "(无)"}',
            f'01_Art_Standing_Spine (高清动态立绘 Spine 文件): {standing_cnt}',
            f'02_Battle_SD_Spine (战斗 SD 小人 Spine 文件): {sd_cnt}',
            f'03_Avatars_Icons_Titles (头像/图标/称号框 PNG): {icon_cnt}',
            f'04_VFX_Textures (专属特效与弹幕贴图 PNG，已去重): {vfx_tex_cnt}',
            f'05_VFX_Prefabs_Unity (符卡/技能/弹幕/演出 Prefab): {prefab_cnt} (另含专属材质 {mat_cnt}, 动画 {anim_cnt})',
            '',
            f'引用的通用公共特效贴图（共 {len(shared_refs_for_char)} 张，位于上级目录 _00_Shared_Common_VFX_Textures/）：',
        ]
        for sname in sorted(shared_refs_for_char):
            readme_lines.append(f'  - {sname}')
        with open(os.path.join(c_dir, 'README_Assets.txt'), 'w', encoding='utf-8') as fp:
            fp.write('\n'.join(readme_lines) + '\n')

        total_exported_files += standing_cnt + sd_cnt + icon_cnt + vfx_tex_cnt + prefab_cnt + mat_cnt + anim_cnt
        summary_rows.append((
            cid, cn, en, folder_name(cid), len(char_variants[cid]), variants_str,
            standing_cnt, sd_cnt, icon_cnt, vfx_tex_cnt, prefab_cnt, len(shared_refs_for_char)
        ))

    # Write _Character_Index.csv
    idx_path = os.path.join(OUT_ROOT, '_Character_Index.csv')
    with open(idx_path, 'w', newline='', encoding='utf-8-sig') as fp:
        w = csv.writer(fp)
        w.writerow([
            'CharID', 'ChineseName', 'EnglishName', 'FolderName', 'VariantCount', 'Variants',
            'StandingSpineFiles', 'BattleSDSpineFiles', 'IconsAndAvatarsPNG',
            'ExclusiveVFXTexturesPNG', 'VFXPrefabs', 'ReferencedSharedVFXTextures'
        ])
        w.writerows(summary_rows)

    print(f'DONE! Organized {len(CHARACTERS)} characters, total {total_exported_files} files exported.')
    print('=== Top 15 characters by Exclusive VFX Textures + Prefabs ===')
    top15 = sorted(summary_rows, key=lambda r: r[9] + r[10], reverse=True)[:15]
    for r in top15:
        print(f'  {r[3]}: variants={r[4]}, standing={r[6]}, sd={r[7]}, icons={r[8]}, vfx_tex={r[9]}, vfx_prefabs={r[10]}, shared_vfx={r[11]}')

if __name__ == '__main__':
    main()
