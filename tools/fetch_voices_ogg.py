#!/usr/bin/env python3
r"""
Fetch and extract Gensou Eclipse Voice OGG Release packages into this repository root.
Uses Python standard library only (zero external dependencies).

Usage:
  # 1. Auto-download from latest GitHub Release and extract:
  python tools/fetch_voices_ogg.py

  # 2. Specify a release tag (or pass a token for private repos):
  python tools/fetch_voices_ogg.py --tag v2026.12.18-voices-ogg --token ghp_xxx

  # 3. Extract from already-downloaded local zip folder (e.g. browser download / USB / cloud drive):
  python tools/fetch_voices_ogg.py --from-dir D:\Downloads
"""

import os
import sys
import csv
import json
import time
import shutil
import hashlib
import zipfile
import argparse
import urllib.request
import urllib.error

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_REPO = "feiyap/TOUHOUECLIPSEASSETS"
DEFAULT_CACHE_DIR = os.path.join(REPO_ROOT, "release_packages")
VOICE_INDEX = os.path.join(REPO_ROOT, "Voices", "_Voice_Index.csv")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def parse_sha256sums(path):
    sums = {}
    if not os.path.isfile(path):
        return sums
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                sums[parts[-1].lstrip("*")] = parts[0].lower()
    return sums


def api_headers(token=None, accept="application/vnd.github+json"):
    hdrs = {"User-Agent": "GensouEclipse-VoiceFetcher/1.0", "Accept": accept}
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    return hdrs


def fetch_release_metadata(repo, tag, token):
    if tag:
        url = f"https://api.github.com/repos/{repo}/releases/tags/{tag}"
    else:
        url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(url, headers=api_headers(token))
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print(
                f"[ERROR] Release not found at {url} (HTTP 404).\n"
                "  - If the repo is private, pass --token <PAT> or set GITHUB_TOKEN.\n"
                "  - Make sure you have created and published the GitHub Release with the two zip assets.\n"
                "  - Or download the zips manually and run: python tools/fetch_voices_ogg.py --from-dir <folder>"
            )
        raise


def download_asset(asset, dest_path, token):
    expected_size = asset["size"]
    if os.path.isfile(dest_path) and os.path.getsize(dest_path) == expected_size:
        print(f"  [skip download] {os.path.basename(dest_path)} already exists ({expected_size/1024/1024:.1f} MB)")
        return

    # Use API asset URL with octet-stream when token is provided (required for private repos)
    if token:
        url = asset["url"]
        headers = api_headers(token, accept="application/octet-stream")
    else:
        url = asset["browser_download_url"]
        headers = api_headers(None, accept="*/*")

    tmp_path = dest_path + ".part"
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    req = urllib.request.Request(url, headers=headers)
    t0 = time.perf_counter()
    downloaded = 0
    with urllib.request.urlopen(req, timeout=60) as resp, open(tmp_path, "wb") as out:
        while True:
            chunk = resp.read(2 * 1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
            downloaded += len(chunk)
            if expected_size > 10 * 1024 * 1024 and (downloaded % (50 * 1024 * 1024) < len(chunk) or downloaded == expected_size):
                dt = max(time.perf_counter() - t0, 0.01)
                pct = downloaded * 100.0 / expected_size
                print(f"  Downloading {os.path.basename(dest_path)}: {pct:5.1f}% ({downloaded/1024/1024:.1f}/{expected_size/1024/1024:.1f} MB, {downloaded/1024/1024/dt:.1f} MB/s)", flush=True)
    os.replace(tmp_path, dest_path)


def extract_zip_safe(zip_path, dest_root):
    t0 = time.perf_counter()
    root_abs = os.path.abspath(dest_root)
    extracted = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = zf.infolist()
        for i, info in enumerate(infos, 1):
            if info.is_dir():
                continue
            target = os.path.abspath(os.path.join(root_abs, *info.filename.split("/")))
            if not target.startswith(root_abs + os.sep):
                raise RuntimeError(f"Unsafe zip entry blocked: {info.filename}")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with zf.open(info, "r") as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
            extracted += 1
            if i % 5000 == 0 or i == len(infos):
                dt = time.perf_counter() - t0
                print(f"  Extracting {os.path.basename(zip_path)}: {extracted}/{len(infos)} files ({dt:.1f}s)", flush=True)
    return extracted


def verify_voice_index():
    if not os.path.isfile(VOICE_INDEX):
        return
    total = 0
    present = 0
    with open(VOICE_INDEX, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["Status"] != "OK":
                continue
            total += 1
            if os.path.isfile(os.path.join(REPO_ROOT, r["OggRel"].replace("\\", os.sep))):
                present += 1
    print(f"\n[Verify] Voices/_Voice_Index.csv OGG check: {present}/{total} files present on disk.")


def main():
    parser = argparse.ArgumentParser(description="Download & extract Gensou Eclipse Voice OGG Release zips.")
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"GitHub owner/repo (default: {DEFAULT_REPO})")
    parser.add_argument("--tag", default=None, help="Release tag name (default: latest release)")
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN"), help="GitHub PAT (needed if repo is private)")
    parser.add_argument("--from-dir", default=None, help="Skip download and extract zips from this local directory")
    parser.add_argument("--clean", action="store_true", help="Remove downloaded zip files after successful extraction")
    args = parser.parse_args()

    work_dir = os.path.abspath(args.from_dir) if args.from_dir else DEFAULT_CACHE_DIR
    os.makedirs(work_dir, exist_ok=True)

    if not args.from_dir:
        print(f"Fetching release info from GitHub ({args.repo}, tag={args.tag or 'latest'})...")
        rel = fetch_release_metadata(args.repo, args.tag, args.token)
        print(f"Found release: {rel.get('tag_name')} - {rel.get('name')}")
        assets = rel.get("assets", [])
        target_assets = [a for a in assets if a["name"].startswith("GensouEclipse_Voices_OGG_") and a["name"].endswith(".zip")]
        sums_asset = next((a for a in assets if a["name"] == "SHA256SUMS.txt"), None)
        if not target_assets:
            print("[ERROR] No GensouEclipse_Voices_OGG_*.zip assets found in this release.")
            sys.exit(1)
        if sums_asset:
            download_asset(sums_asset, os.path.join(work_dir, "SHA256SUMS.txt"), args.token)
        for a in sorted(target_assets, key=lambda x: x["name"]):
            download_asset(a, os.path.join(work_dir, a["name"]), args.token)

    zips = sorted(
        os.path.join(work_dir, f)
        for f in os.listdir(work_dir)
        if f.startswith("GensouEclipse_Voices_OGG_") and f.endswith(".zip")
    )
    if not zips:
        print(f"[ERROR] No GensouEclipse_Voices_OGG_*.zip found in {work_dir}")
        sys.exit(1)

    sums = parse_sha256sums(os.path.join(work_dir, "SHA256SUMS.txt"))
    for zp in zips:
        bn = os.path.basename(zp)
        if bn in sums:
            print(f"Verifying SHA256 for {bn}...", flush=True)
            got = sha256_file(zp)
            if got != sums[bn]:
                print(f"[ERROR] SHA256 mismatch for {bn}: got {got}, expected {sums[bn]}")
                sys.exit(1)
            print(f"  SHA256 OK ({got[:16]}...)")

    total_extracted = 0
    for zp in zips:
        total_extracted += extract_zip_safe(zp, REPO_ROOT)

    print(f"\nExtraction finished! Total files extracted: {total_extracted}")
    verify_voice_index()

    if args.clean and not args.from_dir:
        for zp in zips:
            os.remove(zp)
            print(f"Removed temporary zip: {zp}")


if __name__ == "__main__":
    main()
