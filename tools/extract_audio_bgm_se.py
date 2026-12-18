import os
import re
import io
import csv
import sys
import time
import shutil
import struct
import hashlib
import tarfile
import subprocess
import collections

import av
import numpy as np
import soundfile as sf

TOOLS_DIR = r"F:\GensouEclipse_Extract\tools"
sys.path.insert(0, TOOLS_DIR)
from extract_voices import (
    EXTRACT_ROOT,
    MDATA_PATH,
    CHAR_INDEX_CSV,
    EXTRA_CHAR_FOLDERS,
    load_mdata_tables,
    parse_utf,
    parse_afs2,
    resolve_acb_cues,
    decode_hca_to_memory,
    sanitize,
)

AUDIO_ROOT = os.path.join(EXTRACT_ROOT, "Audio")
BGM_ROOT = os.path.join(AUDIO_ROOT, "BGM")
SE_ROOT = os.path.join(AUDIO_ROOT, "SE")
SCRATCH = r"C:\Users\Administrator\.gemini\antigravity\brain\0982f941-07a4-4cca-9512-5d2c21365a31\scratch\genec"
ADB = os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe")


def load_char_folders():
    cf = dict(EXTRA_CHAR_FOLDERS)
    if os.path.exists(CHAR_INDEX_CSV):
        with open(CHAR_INDEX_CSV, "r", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                cf[int(row["CharID"])] = row["FolderName"]
    return cf


def stage_raw_bgm_and_se(char_folders, base_chara_titles):
    """Collect all BGM & SE ACB/AWB files from phone (via all_utf.tar + adb pull) and raw/."""
    bgm_raw = os.path.join(BGM_ROOT, "01_Raw_ACB_AWB")
    se_raw_sys = os.path.join(SE_ROOT, "01_Raw_ACB", "System")
    se_raw_sc = os.path.join(SE_ROOT, "01_Raw_ACB", "SpellCard_ByCharacter")
    os.makedirs(bgm_raw, exist_ok=True)
    os.makedirs(se_raw_sys, exist_ok=True)
    os.makedirs(se_raw_sc, exist_ok=True)

    # Index phone AWB md5 -> relpath
    awb_by_md5 = {}
    md5_txt = os.path.join(SCRATCH, "afs2_md5.txt")
    if os.path.exists(md5_txt):
        for line in open(md5_txt, "r", encoding="utf-8", errors="ignore"):
            parts = line.strip().split()
            if len(parts) >= 2:
                awb_by_md5[parts[0].lower()] = parts[1]

    # Pull all BGM/SE ACBs from all_utf.tar
    bgm_awb_pulls = [] # (phone_rel, dest_path, expected_md5)
    utf_tar = os.path.join(SCRATCH, "all_utf.tar")
    if os.path.exists(utf_tar):
        with tarfile.open(utf_tar, "r") as tf:
            for m in tf.getmembers():
                if not m.isfile():
                    continue
                data = tf.extractfile(m).read()
                tname, rows = parse_utf(data)
                if tname != "Header" or not rows:
                    continue
                r0 = rows[0]
                nm = r0.get("Name", "")
                if nm.startswith("BGM"):
                    acb_dest = os.path.join(bgm_raw, nm + ".acb")
                    with open(acb_dest, "wb") as f:
                        f.write(data)
                    if r0.get("StreamAwbHash"):
                        _, shr = parse_utf(r0["StreamAwbHash"])
                        for sr in shr:
                            h = sr.get("Hash")
                            if isinstance(h, (bytes, bytearray)) and len(h) == 16:
                                hh = h.hex()
                                if hh in awb_by_md5:
                                    bgm_awb_pulls.append((awb_by_md5[hh], os.path.join(bgm_raw, nm + ".awb"), hh))
                elif nm.startswith("SE"):
                    m7 = re.match(r"^SE_SpellCard_(\d{7})$", nm)
                    if m7:
                        bid = int(m7.group(1))
                        cid = bid // 1000
                        cdir = os.path.join(se_raw_sc, char_folders.get(cid, f"{cid}_Unknown"))
                        os.makedirs(cdir, exist_ok=True)
                        acb_dest = os.path.join(cdir, nm + ".acb")
                    else:
                        acb_dest = os.path.join(se_raw_sys, nm + ".acb")
                    with open(acb_dest, "wb") as f:
                        f.write(data)

    # Pull BGM AWBs from phone
    if bgm_awb_pulls:
        subprocess.run([ADB, "start-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for rel, dest, exp_md5 in bgm_awb_pulls:
            if os.path.exists(dest) and hashlib.md5(open(dest, "rb").read()).hexdigest() == exp_md5:
                continue
            rpath = "/sdcard/Android/data/jp.co.cave.touhou/files/Android/" + rel.lstrip("./")
            subprocess.run([ADB, "pull", rpath, dest], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            got = hashlib.md5(open(dest, "rb").read()).hexdigest()
            assert got == exp_md5, f"MD5 mismatch for {dest}: {got} != {exp_md5}"

    # Merge raw-only BGM_10001, BGM_40024, SE_Common
    raw_extras = [
        (os.path.join(EXTRACT_ROOT, "raw", "game_merged", "assets", "aa", "Android", "8a3c991e75076b035b531571df7e2da8"),
         os.path.join(bgm_raw, "BGM_10001.acb")),
        (os.path.join(EXTRACT_ROOT, "raw", "game_merged", "assets", "aa", "Android", "e28db875ebf6a84cd83c16147bbf51c8"),
         os.path.join(bgm_raw, "BGM_10001.awb")),
        (os.path.join(EXTRACT_ROOT, "raw", "other_criware", "0b", "0b489a1745d0fa48e0852cd1f6c29dd9"),
         os.path.join(bgm_raw, "BGM_40024.acb")),
        (os.path.join(EXTRACT_ROOT, "raw", "other_criware", "15", "1556d43a3d1f816d6aff05e4d3521b81"),
         os.path.join(bgm_raw, "BGM_40024.awb")),
        (os.path.join(EXTRACT_ROOT, "raw", "game_merged", "assets", "aa", "Android", "66e38302334d187489b95df9d517b835"),
         os.path.join(se_raw_sys, "SE_Common.acb")),
    ]
    for src, dst in raw_extras:
        if os.path.exists(src):
            shutil.copy2(src, dst)


def decode_all_bgm(music_by_id):
    bgm_raw = os.path.join(BGM_ROOT, "01_Raw_ACB_AWB")
    bgm_wav = os.path.join(BGM_ROOT, "02_WAV")
    bgm_ogg = os.path.join(BGM_ROOT, "03_OGG")
    os.makedirs(bgm_wav, exist_ok=True)
    os.makedirs(bgm_ogg, exist_ok=True)

    rows = []
    for fn in sorted(os.listdir(bgm_raw)):
        if not fn.endswith(".acb"):
            continue
        acb_path = os.path.join(bgm_raw, fn)
        awb_path = acb_path[:-4] + ".awb"
        acb_name, mem_awb, cues = resolve_acb_cues(open(acb_path, "rb").read())
        m_id = re.search(r"(\d+)$", acb_name)
        mid = int(m_id.group(1)) if m_id else 0
        minfo = music_by_id.get(mid)
        title = minfo[1] if minfo else ""
        scene = minfo[4] if minfo and len(minfo) > 4 else ""
        orig1 = minfo[5] if minfo and len(minfo) > 5 else ""
        orig2 = minfo[7] if minfo and len(minfo) > 7 else ""
        arranger = minfo[11] if minfo and len(minfo) > 11 else ""

        if not os.path.exists(awb_path) and not mem_awb:
            rows.append({
                "MusicID": mid, "AcbName": acb_name, "CueName": cues[0][0] if cues else "",
                "Title": title, "Scene": scene, "OriginalTrack1": orig1, "OriginalTrack2": orig2, "Arranger": arranger,
                "Status": "MISSING_AWB_ON_DEVICE", "SampleRate": 0, "Channels": 0, "DurationSec": 0.0,
                "WavMB": 0.0, "OggMB": 0.0, "WavRel": "", "OggRel": "",
            })
            continue

        stream_awb = open(awb_path, "rb").read() if os.path.exists(awb_path) else b""
        smap = parse_afs2(stream_awb)
        mmap = parse_afs2(mem_awb)

        for cue_name, _, wfs in cues:
            if not wfs:
                continue
            is_stream, awb_id, _, _, _ = wfs[0]
            amap = smap if is_stream else mmap
            abuf = stream_awb if is_stream else mem_awb
            st, en = amap[awb_id]
            sr, ch, dur, wav_b, ogg_b = decode_hca_to_memory(abuf[st:en])
            label_suffix = f"_{sanitize(title)}" if title else ""
            out_stem = f"{sanitize(cue_name)}{label_suffix}"
            wp = os.path.join(bgm_wav, out_stem + ".wav")
            op = os.path.join(bgm_ogg, out_stem + ".ogg")
            with open(wp, "wb") as f:
                f.write(wav_b)
            with open(op, "wb") as f:
                f.write(ogg_b)
            rows.append({
                "MusicID": mid, "AcbName": acb_name, "CueName": cue_name,
                "Title": title, "Scene": scene, "OriginalTrack1": orig1, "OriginalTrack2": orig2, "Arranger": arranger,
                "Status": "OK", "SampleRate": sr, "Channels": ch, "DurationSec": round(dur, 3),
                "WavMB": round(len(wav_b) / 1024 / 1024, 2), "OggMB": round(len(ogg_b) / 1024 / 1024, 2),
                "WavRel": os.path.relpath(wp, AUDIO_ROOT), "OggRel": os.path.relpath(op, AUDIO_ROOT),
            })

    idx_path = os.path.join(AUDIO_ROOT, "_BGM_Index.csv")
    with open(idx_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


def decode_all_se(char_folders, base_chara_titles):
    se_raw = os.path.join(SE_ROOT, "01_Raw_ACB")
    se_wav = os.path.join(SE_ROOT, "02_WAV")
    se_ogg = os.path.join(SE_ROOT, "03_OGG")

    rows = []
    for dp, _, fns in os.walk(se_raw):
        for fn in sorted(fns):
            if not fn.endswith(".acb"):
                continue
            acb_path = os.path.join(dp, fn)
            rel_dir = os.path.relpath(dp, se_raw)
            acb_name, mem_awb, cues = resolve_acb_cues(open(acb_path, "rb").read())
            mmap = parse_afs2(mem_awb)
            awb_path = acb_path[:-4] + ".awb"
            stream_awb = open(awb_path, "rb").read() if os.path.exists(awb_path) else b""
            smap = parse_afs2(stream_awb)

            m7 = re.match(r"^SE_SpellCard_(\d{7})$", acb_name)
            if m7:
                bid = int(m7.group(1))
                cid = bid // 1000
                cf = char_folders.get(cid, f"{cid}_Unknown")
                vtitle = sanitize(base_chara_titles.get(bid, "Default"))
                sub_rel = os.path.join("SpellCard_ByCharacter", cf, f"{bid}_{vtitle}")
                group_cat = "SpellCard"
            else:
                bid, cid, cf, vtitle = "", "", "", ""
                sub_rel = os.path.join("System", acb_name)
                group_cat = "System"

            wdir = os.path.join(se_wav, sub_rel)
            odir = os.path.join(se_ogg, sub_rel)
            os.makedirs(wdir, exist_ok=True)
            os.makedirs(odir, exist_ok=True)

            for cue_name, _, wfs in cues:
                if not wfs:
                    continue
                is_stream, awb_id, _, _, _ = wfs[0]
                amap = smap if is_stream else mmap
                abuf = stream_awb if is_stream else mem_awb
                st, en = amap[awb_id]
                sr, ch, dur, wav_b, ogg_b = decode_hca_to_memory(abuf[st:en])
                stem = sanitize(cue_name)
                wp = os.path.join(wdir, stem + ".wav")
                op = os.path.join(odir, stem + ".ogg")
                with open(wp, "wb") as f:
                    f.write(wav_b)
                with open(op, "wb") as f:
                    f.write(ogg_b)
                rows.append({
                    "Group": group_cat, "CharID": cid, "CharFolder": cf, "VariantID": bid, "VariantTitle": vtitle,
                    "AcbName": acb_name, "CueName": cue_name,
                    "SampleRate": sr, "Channels": ch, "DurationSec": round(dur, 3),
                    "WavKB": round(len(wav_b) / 1024, 1), "OggKB": round(len(ogg_b) / 1024, 1),
                    "WavRel": os.path.relpath(wp, AUDIO_ROOT), "OggRel": os.path.relpath(op, AUDIO_ROOT),
                })

    idx_path = os.path.join(AUDIO_ROOT, "_SE_Index.csv")
    with open(idx_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


def main():
    t0 = time.perf_counter()
    char_folders = load_char_folders()
    get_tbl = load_mdata_tables(MDATA_PATH)
    base_chara_titles = {r[0]: r[2] for r in get_tbl("base_chara")}
    music_tbl = get_tbl("music")
    music_by_id = {r[0]: r for r in music_tbl}

    print("Staging raw BGM & SE packs...")
    stage_raw_bgm_and_se(char_folders, base_chara_titles)

    print("Decoding BGM...")
    bgm_rows = decode_all_bgm(music_by_id)
    bgm_ok = [r for r in bgm_rows if r["Status"] == "OK"]
    print(f"  BGM decoded: {len(bgm_ok)} OK, {len(bgm_rows)-len(bgm_ok)} missing AWB (mdata.music total={len(music_tbl)})")

    print("Decoding SE...")
    se_rows = decode_all_se(char_folders, base_chara_titles)
    print(f"  SE decoded: {len(se_rows)} tracks across {len({r['AcbName'] for r in se_rows})} packs")

    # Export full 263-track mdata.music catalog for reference
    bgm_ok_ids = {r["MusicID"] for r in bgm_ok}
    cat_path = os.path.join(AUDIO_ROOT, "_BGM_FullCatalog_263.csv")
    with open(cat_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["MusicID", "Title", "CueKey", "Scene", "OriginalTrack1", "OriginalTrack2", "Arranger", "ExtractedLocally"])
        for r in music_tbl:
            w.writerow([
                r[0], r[1], r[3] if len(r) > 3 else "", r[4] if len(r) > 4 else "",
                r[5] if len(r) > 5 else "", r[7] if len(r) > 7 else "", r[11] if len(r) > 11 else "",
                r[0] in bgm_ok_ids,
            ])

    dt = time.perf_counter() - t0
    wav_mb = sum(r["WavMB"] for r in bgm_ok) + sum(r["WavKB"] for r in se_rows) / 1024
    ogg_mb = sum(r["OggMB"] for r in bgm_ok) + sum(r["OggKB"] for r in se_rows) / 1024
    print(f"\nDONE BGM + SE in {dt:.1f}s! Total WAV={wav_mb:.1f} MB, OGG={ogg_mb:.1f} MB")


if __name__ == "__main__":
    main()
