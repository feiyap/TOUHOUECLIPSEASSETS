import os
import csv
import time
import hashlib
import zipfile

EXTRACT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(EXTRACT_ROOT, "release_packages")
VOICE_INDEX = os.path.join(EXTRACT_ROOT, "Voices", "_Voice_Index.csv")

PART1_NAME = "GensouEclipse_Voices_OGG_Part1_1001-1023.zip"
PART2_NAME = "GensouEclipse_Voices_OGG_Part2_1024-NPC_MainStory.zip"


def is_part1(ogg_rel):
    parts = ogg_rel.replace("/", "\\").split("\\")
    if len(parts) >= 2 and parts[0] == "ByCharacter":
        folder = parts[1]
        if folder[:4].isdigit() and 1001 <= int(folder[:4]) <= 1023:
            return True
    return False


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def build_zip(zip_path, rel_list):
    t0 = time.perf_counter()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
        for i, rel in enumerate(rel_list, 1):
            full = os.path.join(EXTRACT_ROOT, rel)
            arcname = rel.replace("\\", "/")
            zf.write(full, arcname=arcname)
            if i % 5000 == 0 or i == len(rel_list):
                dt = time.perf_counter() - t0
                print(f"  [{os.path.basename(zip_path)}] {i}/{len(rel_list)} files ({dt:.1f}s)", flush=True)
    sz = os.path.getsize(zip_path)
    digest = sha256_file(zip_path)
    dt = time.perf_counter() - t0
    print(f"  DONE {os.path.basename(zip_path)}: {len(rel_list)} files, {sz/1024/1024:.1f} MB ({sz/1024/1024/1024:.3f} GiB), sha256={digest[:16]}... ({dt:.1f}s)", flush=True)
    return sz, digest


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    part1, part2 = [], []
    with open(VOICE_INDEX, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["Status"] != "OK":
                continue
            rel = r["OggRel"]
            if is_part1(rel):
                part1.append(rel)
            else:
                part2.append(rel)

    part1.sort()
    part2.sort()
    print(f"Packing {len(part1) + len(part2)} voice OGG files into 2 Release archives in {OUT_DIR}...", flush=True)

    p1_path = os.path.join(OUT_DIR, PART1_NAME)
    p2_path = os.path.join(OUT_DIR, PART2_NAME)
    _, h1 = build_zip(p1_path, part1)
    _, h2 = build_zip(p2_path, part2)

    sums_path = os.path.join(OUT_DIR, "SHA256SUMS.txt")
    with open(sums_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{h1}  {PART1_NAME}\n")
        f.write(f"{h2}  {PART2_NAME}\n")
    print(f"Wrote {sums_path}")


if __name__ == "__main__":
    main()
