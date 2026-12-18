import os
import re
import io
import csv
import sys
import time
import struct
import argparse
import collections
from concurrent.futures import ProcessPoolExecutor, as_completed

import av
import numpy as np
import soundfile as sf

EXTRACT_ROOT = r"F:\GensouEclipse_Extract"
VOICES_ROOT = os.path.join(EXTRACT_ROOT, "Voices")
RAW_DIR = os.path.join(VOICES_ROOT, "01_Raw_ACB_AWB")
WAV_DIR = os.path.join(VOICES_ROOT, "02_WAV")
OGG_DIR = os.path.join(VOICES_ROOT, "03_OGG")
MDATA_PATH = os.path.join(EXTRACT_ROOT, "raw", "mdata_20261218")
CHAR_INDEX_CSV = os.path.join(EXTRACT_ROOT, "ByCharacter", "_Character_Index.csv")

EXTRA_CHAR_FOLDERS = {
    1055: "1055_幽谷响子_Kyouko",
    1056: "1056_梅蒂欣_Medicine",
    1057: "1057_摩多罗隐岐奈_Okina",
    1058: "1058_哆来咪_Doremy",
}


# ---------- Minimal LZ4 & MsgPack (for MasterMemory mdata) ----------
def lz4_decompress_block(src):
    out = bytearray()
    i = 0
    n = len(src)
    while i < n:
        token = src[i]; i += 1
        lit_len = token >> 4
        if lit_len == 15:
            while i < n:
                b = src[i]; i += 1
                lit_len += b
                if b != 255:
                    break
        out.extend(src[i:i + lit_len])
        i += lit_len
        if i >= n:
            break
        off = src[i] | (src[i + 1] << 8)
        i += 2
        match_len = (token & 0x0F) + 4
        if (token & 0x0F) == 15:
            while i < n:
                b = src[i]; i += 1
                match_len += b
                if b != 255:
                    break
        start = len(out) - off
        if off >= match_len:
            out.extend(out[start:start + match_len])
        else:
            for k in range(match_len):
                out.append(out[start + k])
    return bytes(out)


def msgpack_unpack(buf, pos=0):
    b = buf[pos]; pos += 1
    if b <= 0x7F: return b, pos
    if b >= 0xE0: return b - 256, pos
    if 0x80 <= b <= 0x8F:
        n = b & 0x0F; d = {}
        for _ in range(n):
            k, pos = msgpack_unpack(buf, pos); v, pos = msgpack_unpack(buf, pos); d[k] = v
        return d, pos
    if 0x90 <= b <= 0x9F:
        n = b & 0x0F; arr = []
        for _ in range(n):
            v, pos = msgpack_unpack(buf, pos); arr.append(v)
        return arr, pos
    if 0xA0 <= b <= 0xBF:
        n = b & 0x1F; return buf[pos:pos + n].decode("utf-8", errors="replace"), pos + n
    if b == 0xC0: return None, pos
    if b == 0xC2: return False, pos
    if b == 0xC3: return True, pos
    if b == 0xC4: n = buf[pos]; pos += 1; return buf[pos:pos + n], pos + n
    if b == 0xC5: n, = struct.unpack_from(">H", buf, pos); pos += 2; return buf[pos:pos + n], pos + n
    if b == 0xC6: n, = struct.unpack_from(">I", buf, pos); pos += 4; return buf[pos:pos + n], pos + n
    if b == 0xC7: n = buf[pos]; t = struct.unpack_from(">b", buf, pos + 1)[0]; pos += 2; return ("EXT", t, buf[pos:pos + n]), pos + n
    if b == 0xC8: n, = struct.unpack_from(">H", buf, pos); t = struct.unpack_from(">b", buf, pos + 2)[0]; pos += 3; return ("EXT", t, buf[pos:pos + n]), pos + n
    if b == 0xC9: n, = struct.unpack_from(">I", buf, pos); t = struct.unpack_from(">b", buf, pos + 4)[0]; pos += 5; return ("EXT", t, buf[pos:pos + n]), pos + n
    if b == 0xCA: v, = struct.unpack_from(">f", buf, pos); return v, pos + 4
    if b == 0xCB: v, = struct.unpack_from(">d", buf, pos); return v, pos + 8
    if b == 0xCC: return buf[pos], pos + 1
    if b == 0xCD: v, = struct.unpack_from(">H", buf, pos); return v, pos + 2
    if b == 0xCE: v, = struct.unpack_from(">I", buf, pos); return v, pos + 4
    if b == 0xCF: v, = struct.unpack_from(">Q", buf, pos); return v, pos + 8
    if b == 0xD0: v, = struct.unpack_from(">b", buf, pos); return v, pos + 1
    if b == 0xD1: v, = struct.unpack_from(">h", buf, pos); return v, pos + 2
    if b == 0xD2: v, = struct.unpack_from(">i", buf, pos); return v, pos + 4
    if b == 0xD3: v, = struct.unpack_from(">q", buf, pos); return v, pos + 8
    if b == 0xD4: return ("EXT", struct.unpack_from(">b", buf, pos)[0], buf[pos + 1:pos + 2]), pos + 2
    if b == 0xD5: return ("EXT", struct.unpack_from(">b", buf, pos)[0], buf[pos + 1:pos + 3]), pos + 3
    if b == 0xD6: return ("EXT", struct.unpack_from(">b", buf, pos)[0], buf[pos + 1:pos + 5]), pos + 5
    if b == 0xD7: return ("EXT", struct.unpack_from(">b", buf, pos)[0], buf[pos + 1:pos + 9]), pos + 9
    if b == 0xD8: return ("EXT", struct.unpack_from(">b", buf, pos)[0], buf[pos + 1:pos + 17]), pos + 17
    if b == 0xD9: n = buf[pos]; pos += 1; return buf[pos:pos + n].decode("utf-8", errors="replace"), pos + n
    if b == 0xDA: n, = struct.unpack_from(">H", buf, pos); pos += 2; return buf[pos:pos + n].decode("utf-8", errors="replace"), pos + n
    if b == 0xDB: n, = struct.unpack_from(">I", buf, pos); pos += 4; return buf[pos:pos + n].decode("utf-8", errors="replace"), pos + n
    if b == 0xDC:
        n, = struct.unpack_from(">H", buf, pos); pos += 2; arr = []
        for _ in range(n): v, pos = msgpack_unpack(buf, pos); arr.append(v)
        return arr, pos
    if b == 0xDD:
        n, = struct.unpack_from(">I", buf, pos); pos += 4; arr = []
        for _ in range(n): v, pos = msgpack_unpack(buf, pos); arr.append(v)
        return arr, pos
    if b == 0xDE:
        n, = struct.unpack_from(">H", buf, pos); pos += 2; d = {}
        for _ in range(n): k, pos = msgpack_unpack(buf, pos); v, pos = msgpack_unpack(buf, pos); d[k] = v
        return d, pos
    if b == 0xDF:
        n, = struct.unpack_from(">I", buf, pos); pos += 4; d = {}
        for _ in range(n): k, pos = msgpack_unpack(buf, pos); v, pos = msgpack_unpack(buf, pos); d[k] = v
        return d, pos
    raise ValueError(f"Unsupported msgpack byte 0x{b:02x}")


def load_mdata_tables(path):
    raw = open(path, "rb").read()
    mpos = raw.find(b"\xde\x01\x23")
    if mpos == -1:
        # fallback: byte 44
        mpos = 44
    header_map, data_start = msgpack_unpack(raw, mpos)

    def get_table(name):
        if name not in header_map:
            return []
        off, ln = header_map[name]
        chunk = raw[data_start + off:data_start + off + ln]
        val, _ = msgpack_unpack(chunk, 0)
        if isinstance(val, tuple) and val[0] == "EXT":
            ext_type, payload = val[1], val[2]
            if ext_type == 99:
                _, p = msgpack_unpack(payload, 0)
                val, _ = msgpack_unpack(lz4_decompress_block(payload[p:]), 0)
            elif ext_type == 98:
                lens, p = msgpack_unpack(payload, 0)
                out = bytearray()
                for _ in lens:
                    blk, p = msgpack_unpack(payload, p)
                    out.extend(lz4_decompress_block(blk))
                val, _ = msgpack_unpack(bytes(out), 0)
        return val

    return get_table


# ---------- CRI @UTF & AFS2 parsers ----------
def parse_utf(data, offset=0):
    if not data or len(data) < offset + 32 or data[offset:offset + 4] != b"@UTF":
        return None, []
    base = offset + 8
    unk, rows_off, strings_off, data_off, name_off, num_cols, row_stride, num_rows = struct.unpack_from(">HHIIIHHI", data, base)

    def read_str(off):
        s = base + strings_off + off
        e = data.find(b"\x00", s)
        return data[s:e].decode("utf-8", errors="replace") if e != -1 else ""

    table_name = read_str(name_off)
    pos = base + 24
    cols = []

    def read_val(t, p):
        if t == 0: return struct.unpack_from(">B", data, p)[0], p + 1
        if t == 1: return struct.unpack_from(">b", data, p)[0], p + 1
        if t == 2: return struct.unpack_from(">H", data, p)[0], p + 2
        if t == 3: return struct.unpack_from(">h", data, p)[0], p + 2
        if t == 4: return struct.unpack_from(">I", data, p)[0], p + 4
        if t == 5: return struct.unpack_from(">i", data, p)[0], p + 4
        if t == 6: return struct.unpack_from(">Q", data, p)[0], p + 8
        if t == 7: return struct.unpack_from(">q", data, p)[0], p + 8
        if t == 8: return struct.unpack_from(">f", data, p)[0], p + 4
        if t == 9: return struct.unpack_from(">d", data, p)[0], p + 8
        if t == 10:
            so, = struct.unpack_from(">I", data, p)
            return read_str(so), p + 4
        if t == 11:
            do, dl = struct.unpack_from(">II", data, p)
            return data[base + data_off + do:base + data_off + do + dl], p + 8
        raise ValueError(f"Unknown UTF col type {t}")

    for _ in range(num_cols):
        flag = data[pos]; pos += 1
        ctype = flag & 0x0F; storage = flag & 0xF0
        cname = ""
        if storage & 0x10:
            co, = struct.unpack_from(">I", data, pos); pos += 4
            cname = read_str(co)
        const_val = None
        if (storage & 0x20) and not (storage & 0x40):
            const_val, pos = read_val(ctype, pos)
        cols.append((cname, ctype, storage, const_val))

    rows = []
    for r in range(num_rows):
        rp = base + rows_off + r * row_stride
        row = {}
        for cname, ctype, storage, const_val in cols:
            if storage & 0x40:
                v, rp = read_val(ctype, rp)
                row[cname] = v
            elif storage & 0x20:
                row[cname] = const_val
            else:
                row[cname] = None
        rows.append(row)
    return table_name, rows


def parse_afs2(data):
    """Return dict: subfile_id -> (start_offset, end_offset)."""
    if not data or len(data) < 16 or data[:4] != b"AFS2":
        return {}
    ver, off_sz, id_sz, pad = struct.unpack_from("<BBBB", data, 4)
    count, align, subkey = struct.unpack_from("<IHH", data, 8)
    id_fmt = "<H" if id_sz == 2 else ("<I" if id_sz == 4 else "<B")
    off_fmt = "<H" if off_sz == 2 else "<I"
    ids_off = 16
    offs_off = ids_off + count * id_sz
    ids = [struct.unpack_from(id_fmt, data, ids_off + i * id_sz)[0] for i in range(count)]
    offs = [struct.unpack_from(off_fmt, data, offs_off + i * off_sz)[0] for i in range(count + 1)]
    out = {}
    for i, sid in enumerate(ids):
        st = ((offs[i] + align - 1) // align) * align if align else offs[i]
        en = offs[i + 1]
        out[sid] = (st, en)
    return out


def resolve_acb_cues(data):
    """Return (acb_name, mem_awb_bytes, list of (cue_name, cue_idx, [(is_stream, awb_id, sr, ch, num_samples)]))."""
    _, hdr_rows = parse_utf(data)
    r0 = hdr_rows[0]

    def sub_tbl(key):
        b = r0.get(key)
        if not b:
            return []
        _, rr = parse_utf(b)
        return rr

    cue_names = sub_tbl("CueNameTable")
    cues = sub_tbl("CueTable")
    seqs = sub_tbl("SequenceTable")
    tracks = sub_tbl("TrackTable")
    cmds = sub_tbl("TrackEventTable")
    synths = sub_tbl("SynthTable")
    wfs = sub_tbl("WaveformTable")

    def resolve_synth(sidx):
        if sidx >= len(synths):
            return []
        ref_items = synths[sidx].get("ReferenceItems") or b""
        out = []
        for off in range(0, len(ref_items) - 3, 4):
            rtype, ridx = struct.unpack_from(">HH", ref_items, off)
            if rtype == 1:
                out.append(ridx)
            elif rtype == 2:
                out.extend(resolve_synth(ridx))
        return out

    def resolve_cue_idx(cidx):
        if cidx >= len(cues):
            return []
        c = cues[cidx]
        rtype = c.get("ReferenceType")
        ridx = c.get("ReferenceIndex")
        if rtype == 1:
            return [ridx]
        elif rtype == 2:
            return resolve_synth(ridx)
        elif rtype == 3:
            if ridx >= len(seqs):
                return []
            tidx_bytes = seqs[ridx].get("TrackIndex") or b""
            out = []
            for off in range(0, len(tidx_bytes) - 1, 2):
                tidx, = struct.unpack_from(">H", tidx_bytes, off)
                if tidx < len(tracks):
                    ev_idx = tracks[tidx].get("EventIndex")
                    if ev_idx is not None and ev_idx < len(cmds):
                        cb = cmds[ev_idx].get("Command") or b""
                        p = 0
                        while p + 3 <= len(cb):
                            op, sz = struct.unpack_from(">HB", cb, p); p += 3
                            if op in (2000, 2003) and sz >= 4:
                                nt, ni = struct.unpack_from(">HH", cb, p)
                                if nt == 2:
                                    out.extend(resolve_synth(ni))
                                elif nt == 1:
                                    out.append(ni)
                            p += sz
            return out
        return []

    results = []
    for cn in cue_names:
        name = cn.get("CueName", "")
        cidx = cn.get("CueIndex", 0)
        wf_idxs = resolve_cue_idx(cidx)
        wf_info = []
        for wi in wf_idxs:
            if wi < len(wfs):
                w = wfs[wi]
                is_stream = bool(w.get("Streaming"))
                awb_id = w.get("StreamAwbId") if is_stream else w.get("MemoryAwbId")
                wf_info.append((is_stream, awb_id, w.get("SamplingRate", 44100), w.get("NumChannels", 1), w.get("NumSamples", 0)))
        results.append((name, cidx, wf_info))
    return r0.get("Name", ""), r0.get("AwbFile") or b"", results


def sanitize(s):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(s)).strip().strip(".")
    return s or "Unknown"


def get_category_folder(acb_name):
    if acb_name.startswith("VoiceMainStory_"):
        return acb_name.split("_", 1)[1]
    if acb_name.startswith("VoiceTutorial_"):
        return acb_name.split("_", 1)[1]
    if acb_name == "Voice_TitleCall":
        return "Voice_TitleCall"
    # e.g. VoiceScenario_1021001_1 -> VoiceScenario_1
    m_sc = re.match(r"^VoiceScenario_\d{7}_(.+)$", acb_name)
    if m_sc:
        return f"VoiceScenario_{m_sc.group(1)}"
    # e.g. Voice_Stg_1021001 -> Voice_Stg
    m_v = re.match(r"^([A-Za-z_]+)_\d{7}$", acb_name)
    if m_v:
        return m_v.group(1)
    # e.g. Voice_1901 -> Voice_NPC
    if re.match(r"^Voice_\d{4}$", acb_name):
        return "Voice_NPC"
    return acb_name


def fast_check_existing(wav_path, ogg_path):
    """Fast header-only integrity check for resume; returns (sr, ch, dur, wav_sz, ogg_sz) or None."""
    try:
        wsz = os.path.getsize(wav_path)
        osz = os.path.getsize(ogg_path)
        if wsz <= 44 or osz <= 64:
            return None
        with open(wav_path, "rb") as wf:
            hdr = wf.read(44)
        if hdr[:4] != b"RIFF" or hdr[8:12] != b"WAVE":
            return None
        riff_sz, = struct.unpack_from("<I", hdr, 4)
        if riff_sz + 8 != wsz:
            return None
        ch, sr, _, _, bps = struct.unpack_from("<HHIIH", hdr, 22)
        if ch <= 0 or sr <= 0 or bps <= 0:
            return None
        with open(ogg_path, "rb") as of:
            ohdr = of.read(4)
        if ohdr != b"OggS":
            return None
        # Find data chunk size (usually at offset 40 for PCM_16 written by libsndfile)
        data_sz = wsz - 44
        if hdr[36:40] == b"data":
            data_sz, = struct.unpack_from("<I", hdr, 40)
        dur = data_sz / float(sr * ch * (bps // 8))
        return sr, ch, dur, wsz, osz
    except OSError:
        return None


def decode_hca_to_memory(hca_bytes):
    """Decode HCA bytes once in pure RAM and return (sr, ch, dur_sec, wav_bytes, ogg_bytes)."""
    with av.open(io.BytesIO(hca_bytes), format="hca") as ic:
        astream = ic.streams.audio[0]
        cctx = astream.codec_context
        sr = cctx.sample_rate
        ch = cctx.channels
        layout = cctx.layout.name
        resampler = av.AudioResampler(format="s16", layout=layout, rate=sr)
        chunks = []
        for frame in ic.decode(astream):
            for rf in resampler.resample(frame):
                chunks.append(rf.to_ndarray())
        if chunks:
            arr = np.concatenate(chunks, axis=1)
            pcm_2d = arr.reshape(-1, ch) if (arr.ndim == 2 and arr.shape[0] == 1 and ch > 1) else arr.T
        else:
            pcm_2d = np.zeros((0, ch), dtype=np.int16)

    wb = io.BytesIO()
    sf.write(wb, pcm_2d, sr, format="WAV", subtype="PCM_16")
    wav_bytes = wb.getvalue()

    ob = io.BytesIO()
    with sf.SoundFile(ob, mode="w", samplerate=sr, channels=ch, format="OGG", subtype="VORBIS") as osf:
        chunk_frames = 65536
        for start in range(0, len(pcm_2d), chunk_frames):
            osf.write(pcm_2d[start:start + chunk_frames])
    ogg_bytes = ob.getvalue()

    dur = pcm_2d.shape[0] / float(sr) if sr else 0.0
    return sr, ch, dur, wav_bytes, ogg_bytes


def decode_pack_worker(job):
    """Pure CPU/RAM worker: takes (acb_name, track_jobs) where track_jobs=[(idx, hca_bytes)], returns decoded payloads."""
    acb_name, track_jobs = job
    out = []
    errors = []
    for idx, cue_name, hca_bytes in track_jobs:
        try:
            sr, ch, dur, wav_bytes, ogg_bytes = decode_hca_to_memory(hca_bytes)
            out.append((idx, sr, ch, dur, wav_bytes, ogg_bytes))
        except Exception as e:
            errors.append(f"{acb_name}/{cue_name}: {e}")
    return acb_name, out, errors


def prepare_acb_job(acb_path, rel_raw_dir, char_folders, base_chara_titles, force):
    """Runs sequentially in main process: reads ACB/AWB, checks existing outputs, builds CPU job for missing tracks."""
    awb_path = acb_path[:-4] + ".awb"
    acb_data = open(acb_path, "rb").read()
    acb_name, mem_awb_bytes, cues = resolve_acb_cues(acb_data)

    cat_folder = get_category_folder(acb_name)
    is_title_call = (acb_name == "Voice_TitleCall")

    track_plans = []
    need_awb = False
    for cue_name, cue_idx, wf_list in cues:
        safe_cue = sanitize(cue_name)
        if is_title_call:
            m7 = re.search(r"(\d{7})", cue_name)
            m4 = re.search(r"_(190\d)_", cue_name)
            if m7:
                bid = int(m7.group(1))
                cid = bid // 1000
                cf = char_folders.get(cid, EXTRA_CHAR_FOLDERS.get(cid, f"{cid}_Unknown"))
                vtitle = sanitize(base_chara_titles.get(bid, "Default"))
                sub_rel = os.path.join("ByCharacter", cf, f"{bid}_{vtitle}", "Voice_TitleCall")
                rec_cid, rec_cf, rec_bid = cid, cf, bid
            elif m4:
                cid = int(m4.group(1))
                cf = char_folders.get(cid, f"{cid}_NPC")
                sub_rel = os.path.join("ByCharacter", cf, f"{cid}_NPC", "Voice_TitleCall")
                rec_cid, rec_cf, rec_bid = cid, cf, cid
            else:
                sub_rel = "TitleCall"
                rec_cid, rec_cf, rec_bid = 0, "", 0
        else:
            sub_rel = os.path.join(rel_raw_dir, cat_folder)
            if acb_name.startswith(("VoiceMainStory_", "VoiceTutorial_")):
                rec_cid, rec_cf, rec_bid = 0, "", 0
            else:
                m7 = re.search(r"_(\d{7})(?:_|$)", acb_name)
                m4 = re.search(r"_(190\d)$", acb_name)
                if m7:
                    rec_bid = int(m7.group(1))
                    rec_cid = rec_bid // 1000
                    rec_cf = char_folders.get(rec_cid, EXTRA_CHAR_FOLDERS.get(rec_cid, f"{rec_cid}_Unknown"))
                elif m4:
                    rec_bid = int(m4.group(1))
                    rec_cid = rec_bid
                    rec_cf = char_folders.get(rec_cid, f"{rec_cid}_NPC")
                else:
                    rec_cid, rec_cf, rec_bid = 0, "", 0

        wav_path = os.path.join(WAV_DIR, sub_rel, safe_cue + ".wav")
        ogg_path = os.path.join(OGG_DIR, sub_rel, safe_cue + ".ogg")
        existing = None if (force or not wf_list) else fast_check_existing(wav_path, ogg_path)
        if wf_list and existing is None:
            need_awb = True
        track_plans.append((cue_name, wf_list, rec_cid, rec_cf, rec_bid, wav_path, ogg_path, existing))

    stream_awb_bytes = open(awb_path, "rb").read() if (need_awb and os.path.exists(awb_path)) else b""
    stream_map = parse_afs2(stream_awb_bytes) if stream_awb_bytes else {}
    mem_map = parse_afs2(mem_awb_bytes) if (need_awb and mem_awb_bytes) else {}

    raw_acb_rel = os.path.relpath(acb_path, VOICES_ROOT)
    records = []
    errors = []
    cpu_items = [] # (record_idx, cue_name, hca_bytes)
    write_targets = {} # record_idx -> (wav_path, ogg_path)

    for cue_name, wf_list, rec_cid, rec_cf, rec_bid, wav_path, ogg_path, existing in track_plans:
        base_rec = {
            "CharID": rec_cid or "",
            "CharFolder": rec_cf,
            "VariantID": rec_bid or "",
            "AcbName": acb_name,
            "Category": cat_folder,
            "CueName": cue_name,
            "Status": "EMPTY_CUE" if not wf_list else "OK",
            "SampleRate": 0,
            "Channels": 0,
            "DurationSec": 0.0,
            "WavBytes": 0,
            "OggBytes": 0,
            "WavRel": "",
            "OggRel": "",
            "RawAcbRel": raw_acb_rel,
        }
        if not wf_list:
            records.append(base_rec)
            continue
        if existing is not None:
            sr, ch, dur, wsz, osz = existing
            base_rec.update({
                "SampleRate": sr,
                "Channels": ch,
                "DurationSec": round(dur, 3),
                "WavBytes": wsz,
                "OggBytes": osz,
                "WavRel": os.path.relpath(wav_path, VOICES_ROOT),
                "OggRel": os.path.relpath(ogg_path, VOICES_ROOT),
            })
            records.append(base_rec)
            continue

        is_stream, awb_id, _, _, _ = wf_list[0]
        amap = stream_map if is_stream else mem_map
        abuf = stream_awb_bytes if is_stream else mem_awb_bytes
        if awb_id not in amap:
            errors.append(f"{acb_name}/{cue_name}: missing awb_id={awb_id}")
            continue
        st, en = amap[awb_id]
        rec_idx = len(records)
        base_rec["WavRel"] = os.path.relpath(wav_path, VOICES_ROOT)
        base_rec["OggRel"] = os.path.relpath(ogg_path, VOICES_ROOT)
        records.append(base_rec)
        cpu_items.append((rec_idx, cue_name, abuf[st:en]))
        write_targets[rec_idx] = (wav_path, ogg_path)

    return acb_name, records, errors, cpu_items, write_targets


def build_metadata_lookups():
    char_folders = dict(EXTRA_CHAR_FOLDERS)
    if os.path.exists(CHAR_INDEX_CSV):
        with open(CHAR_INDEX_CSV, "r", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                char_folders[int(row["CharID"])] = row["FolderName"]

    get_tbl = load_mdata_tables(MDATA_PATH)
    charas = get_tbl("chara")
    base_charas = get_tbl("base_chara")
    npc_charas = get_tbl("npc_chara")
    voices_tbl = get_tbl("voice")
    hft_tbl = get_tbl("home_flavor_text")
    login_tbl = get_tbl("login_bonus_serif")
    main_ep_tbl = get_tbl("main_story_episode")

    chara_names = {r[0]: r[1] for r in charas}
    for r in npc_charas:
        chara_names[r[0]] = r[1]
    base_chara_titles = {r[0]: r[2] for r in base_charas}
    voice_labels = {r[0]: r[3] for r in voices_tbl}

    # Transcripts keyed by (base_chara_id_or_chara_id, voice_id) -> JP text
    hft_text = {}
    for r in hft_tbl:
        bc_id, vid, txt = r[0], r[1], str(r[2]).replace("\n", " ")
        hft_text[(bc_id, vid)] = txt
        if len(r) > 3 and isinstance(r[3], int):
            hft_text[(bc_id, r[3])] = txt

    login_text = {}
    for r in login_tbl:
        cid, txt, vid = r[1], str(r[2]).replace("\n", " "), r[3]
        login_text[(cid, vid)] = txt

    gacha_text = {}
    for r in base_charas:
        if len(r) > 24 and r[24]:
            gacha_text[r[0]] = str(r[24]).replace("\n", " ")

    main_ep_titles = {}
    for r in main_ep_tbl:
        # r: [chapter_id, ep_no, ep_str, title, adv_name] e.g. [100, 1, '第一話', '最期の祈り', 'Adv_Main_010001']
        m = re.search(r"(\d{2})(\d{2})(\d{2})$", str(r[4]))
        if m:
            key = f"{m.group(1)}{m.group(2)}0{m.group(3)}"
            main_ep_titles[key] = f"Ch{r[0]} {r[2]} {r[3]}"

    return {
        "char_folders": char_folders,
        "chara_names": chara_names,
        "base_charas": base_charas,
        "base_chara_titles": base_chara_titles,
        "voice_labels": voice_labels,
        "hft_text": hft_text,
        "login_text": login_text,
        "gacha_text": gacha_text,
        "main_ep_titles": main_ep_titles,
    }


def enrich_record(rec, meta):
    cue = rec["CueName"]
    bid = int(rec["VariantID"]) if rec["VariantID"] else 0
    cid = int(rec["CharID"]) if rec["CharID"] else 0
    rec["VariantTitle"] = meta["base_chara_titles"].get(bid, "NPC" if 1900 <= cid <= 1999 else "")

    vid = ""
    vlabel = ""
    transcript = ""
    if rec["AcbName"].startswith("VoiceMainStory_"):
        ep_key = rec["Category"]
        vlabel = meta["main_ep_titles"].get(ep_key, f"MainStory {ep_key}")
    elif rec["AcbName"].startswith("VoiceTutorial_"):
        vlabel = f"Tutorial {rec['Category']}"
    elif rec["AcbName"].startswith("VoiceScenario_"):
        vlabel = f"CharaScenario {rec['Category']}"
    else:
        m_num = re.search(r"_(\d+)$", cue)
        if m_num:
            n = int(m_num.group(1))
            vid = n
            if cid >= 1900:
                transcript = meta["hft_text"].get((cid, n), "")
                vlabel = "NPC Voice"
            else:
                vlabel = meta["voice_labels"].get(n, "")
                if (bid, n) in meta["hft_text"]:
                    transcript = meta["hft_text"][(bid, n)]
                elif (cid, n) in meta["login_text"] and n in (72, 73):
                    transcript = meta["login_text"][(cid, n)]
                elif n == 124 and bid in meta["gacha_text"]:
                    transcript = meta["gacha_text"][bid]
    rec["VoiceID"] = vid
    rec["VoiceLabel"] = vlabel
    rec["TranscriptJP"] = transcript
    return rec


def main():
    parser = argparse.ArgumentParser(description="Extract Gensou Eclipse voices to WAV + OGG + CSV indexes.")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    from concurrent.futures import wait, FIRST_COMPLETED

    meta = build_metadata_lookups()
    tasks = []
    for dp, _, fns in os.walk(RAW_DIR):
        for fn in sorted(fns):
            if fn.lower().endswith(".acb"):
                acb_path = os.path.join(dp, fn)
                rel_raw_dir = os.path.relpath(dp, RAW_DIR)
                if rel_raw_dir == ".":
                    rel_raw_dir = ""
                tasks.append((acb_path, rel_raw_dir))

    print(f"Found {len(tasks)} ACB packs in {RAW_DIR}. Starting HDD-optimized decode (workers={args.workers}, sequential disk I/O)...", flush=True)
    t0 = time.perf_counter()
    all_records = []
    all_errors = []
    done = 0
    decoded_new = 0
    skipped_ok = 0
    created_dirs = set()

    def ensure_dir(d):
        if d not in created_dirs:
            os.makedirs(d, exist_ok=True)
            created_dirs.add(d)

    def flush_completed(fut, inflight_meta):
        nonlocal done, decoded_new
        records, write_targets = inflight_meta.pop(fut)
        acb_name, decoded_list, errs = fut.result()
        all_errors.extend(errs)
        # Sequential write: all WAVs first, then all OGGs (minimizes HDD head seeking!)
        for idx, sr, ch, dur, wav_bytes, ogg_bytes in decoded_list:
            wav_path, _ = write_targets[idx]
            ensure_dir(os.path.dirname(wav_path))
            with open(wav_path, "wb") as wf:
                wf.write(wav_bytes)
        for idx, sr, ch, dur, wav_bytes, ogg_bytes in decoded_list:
            _, ogg_path = write_targets[idx]
            ensure_dir(os.path.dirname(ogg_path))
            with open(ogg_path, "wb") as of:
                of.write(ogg_bytes)
            records[idx].update({
                "SampleRate": sr,
                "Channels": ch,
                "DurationSec": round(dur, 3),
                "WavBytes": len(wav_bytes),
                "OggBytes": len(ogg_bytes),
            })
            decoded_new += 1
        all_records.extend(records)
        done += 1
        if done % 100 == 0 or done == len(tasks):
            dt = time.perf_counter() - t0
            print(f"  [{done}/{len(tasks)}] new={decoded_new}, resumed={skipped_ok}, rate={decoded_new/max(dt,0.01):.1f} new/s, elapsed={dt:.1f}s, errors={len(all_errors)}", flush=True)

    max_inflight = max(4, args.workers * 2)
    inflight = {}

    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for acb_path, rel_raw_dir in tasks:
            acb_name, records, errs, cpu_items, write_targets = prepare_acb_job(
                acb_path, rel_raw_dir, meta["char_folders"], meta["base_chara_titles"], args.force
            )
            all_errors.extend(errs)
            skipped_ok += sum(1 for r in records if r["Status"] == "OK") - len(cpu_items)
            if not cpu_items:
                all_records.extend(records)
                done += 1
                if done % 100 == 0 or done == len(tasks):
                    dt = time.perf_counter() - t0
                    print(f"  [{done}/{len(tasks)}] new={decoded_new}, resumed={skipped_ok}, rate={decoded_new/max(dt,0.01):.1f} new/s, elapsed={dt:.1f}s, errors={len(all_errors)}", flush=True)
                continue

            # Backpressure: drain completed futures before submitting more
            while len(inflight) >= max_inflight:
                finished, _ = wait(list(inflight.keys()), return_when=FIRST_COMPLETED)
                for fut in finished:
                    flush_completed(fut, inflight)

            fut = ex.submit(decode_pack_worker, (acb_name, cpu_items))
            inflight[fut] = (records, write_targets)

        # Drain remaining
        while inflight:
            finished, _ = wait(list(inflight.keys()), return_when=FIRST_COMPLETED)
            for fut in finished:
                flush_completed(fut, inflight)

    # Enrich with mdata labels/transcripts & sort cleanly
    for r in all_records:
        enrich_record(r, meta)
    all_records.sort(key=lambda r: (str(r["CharID"] or "9999"), str(r["VariantID"] or ""), r["AcbName"], r["CueName"]))

    # Write master index CSV
    fieldnames = [
        "CharID", "CharFolder", "VariantID", "VariantTitle", "AcbName", "Category",
        "CueName", "VoiceID", "VoiceLabel", "TranscriptJP", "Status",
        "SampleRate", "Channels", "DurationSec", "WavBytes", "OggBytes",
        "WavRel", "OggRel", "RawAcbRel",
    ]
    idx_path = os.path.join(VOICES_ROOT, "_Voice_Index.csv")
    with open(idx_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(all_records)

    # Write per-character _Voice_Lines.csv inside both 02_WAV/ByCharacter/<cf> and 03_OGG/ByCharacter/<cf>
    by_cf = collections.defaultdict(list)
    for r in all_records:
        if r["CharFolder"]:
            by_cf[r["CharFolder"]].append(r)

    per_fields = ["VariantID", "VariantTitle", "Category", "CueName", "VoiceID", "VoiceLabel", "TranscriptJP", "DurationSec", "WavRel", "OggRel"]
    for cf, rows in by_cf.items():
        for base_out in (os.path.join(WAV_DIR, "ByCharacter", cf), os.path.join(OGG_DIR, "ByCharacter", cf)):
            os.makedirs(base_out, exist_ok=True)
            with open(os.path.join(base_out, "_Voice_Lines.csv"), "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=per_fields)
                w.writeheader()
                for r in rows:
                    w.writerow({k: r[k] for k in per_fields})

    # Write character summary CSV
    all_bcs_by_cid = collections.defaultdict(list)
    for bc in meta["base_charas"]:
        all_bcs_by_cid[bc[1]].append((bc[0], bc[2]))

    sum_rows = []
    # Playable 58 + NPC 5
    all_cids = sorted(set(list(all_bcs_by_cid.keys()) + [1901, 1902, 1903, 1904, 1905]))
    for cid in all_cids:
        cf = meta["char_folders"].get(cid, f"{cid}_Unknown")
        rows = [r for r in by_cf.get(cf, []) if r["Status"] == "OK"]
        present_vids = sorted({int(r["VariantID"]) for r in rows if r["VariantID"] and r["AcbName"] != "Voice_TitleCall"})
        all_vids = [b[0] for b in all_bcs_by_cid.get(cid, [])]
        missing_vids = [v for v in all_vids if v not in present_vids]
        has_tc = any(r["AcbName"] == "Voice_TitleCall" for r in rows)
        acbs = sorted({r["AcbName"] for r in rows if r["AcbName"] != "Voice_TitleCall"})
        sum_rows.append({
            "CharID": cid,
            "CharFolder": cf,
            "JPName": meta["chara_names"].get(cid, ""),
            "TotalVariantsInMdata": len(all_vids) if cid < 1900 else 1,
            "ExtractedVariants": len(present_vids) if cid < 1900 else (1 if rows else 0),
            "MissingVariants": ", ".join(f"{v}({meta['base_chara_titles'].get(v,'')})" for v in missing_vids),
            "HasTitleCall": has_tc,
            "AcbPacks": len(acbs),
            "TracksOK": len(rows),
            "TotalDurationMin": round(sum(r["DurationSec"] for r in rows) / 60.0, 2),
            "WavMB": round(sum(r["WavBytes"] for r in rows) / 1024 / 1024, 2),
            "OggMB": round(sum(r["OggBytes"] for r in rows) / 1024 / 1024, 2),
        })

    # Add MainStory & Tutorial rows
    for label, prefix in [("MainStory", "VoiceMainStory_"), ("Tutorial", "VoiceTutorial_")]:
        rows = [r for r in all_records if r["AcbName"].startswith(prefix) and r["Status"] == "OK"]
        acbs = {r["AcbName"] for r in rows}
        sum_rows.append({
            "CharID": label,
            "CharFolder": label,
            "JPName": label,
            "TotalVariantsInMdata": "",
            "ExtractedVariants": "",
            "MissingVariants": "Part 3 (030001~030110)" if label == "MainStory" else "",
            "HasTitleCall": False,
            "AcbPacks": len(acbs),
            "TracksOK": len(rows),
            "TotalDurationMin": round(sum(r["DurationSec"] for r in rows) / 60.0, 2),
            "WavMB": round(sum(r["WavBytes"] for r in rows) / 1024 / 1024, 2),
            "OggMB": round(sum(r["OggBytes"] for r in rows) / 1024 / 1024, 2),
        })

    sum_path = os.path.join(VOICES_ROOT, "_Character_Voice_Summary.csv")
    with open(sum_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sum_rows[0].keys()))
        w.writeheader()
        w.writerows(sum_rows)

    dt = time.perf_counter() - t0
    ok_total = sum(1 for r in all_records if r["Status"] == "OK")
    empty_total = sum(1 for r in all_records if r["Status"] == "EMPTY_CUE")
    wav_gb = sum(r["WavBytes"] for r in all_records) / 1024 / 1024 / 1024
    ogg_gb = sum(r["OggBytes"] for r in all_records) / 1024 / 1024 / 1024
    dur_h = sum(r["DurationSec"] for r in all_records) / 3600.0
    print(f"\n=== EXTRACTION COMPLETE in {dt:.1f}s ===")
    print(f"  OK tracks   : {ok_total}")
    print(f"  Empty cues  : {empty_total}")
    print(f"  Errors      : {len(all_errors)}")
    print(f"  Total audio : {dur_h:.2f} hours")
    print(f"  WAV total   : {wav_gb:.2f} GB")
    print(f"  OGG total   : {ogg_gb:.2f} GB")
    print(f"  Index CSV   : {idx_path}")
    print(f"  Summary CSV : {sum_path}")
    if all_errors:
        print("  First 10 errors:")
        for e in all_errors[:10]:
            print("   ", e)


if __name__ == "__main__":
    main()
