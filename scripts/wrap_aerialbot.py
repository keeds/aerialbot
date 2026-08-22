#!/usr/bin/env python3
"""
Wrapper to call aerialbot.py for each coordinate in a CSV file.

CSV expected to contain rows with Y,X (latitude,longitude) in the first two columns.
For each row the script calls aerialbot.py with: -p <Y,X> -w <width> -h <height> --image_width <image_width> --folder <folder> --name <NNN>
--name is zero-padded to the number of digits specified (default 3 -> 000, 001, ...).

Usage example:
  ./scripts/wrap_aerialbot.py coords.csv --folder outdir -w 1024 -H 1024 --image_width 2048

The script uses the same Python interpreter that's running it to invoke aerialbot.py.
"""

import csv
import subprocess
import sys
import os
import argparse


def parse_args():
    p = argparse.ArgumentParser(description="Call aerialbot.py for each Y,X coordinate in a CSV file")
    p.add_argument("csvfile", help="Path to CSV file containing Y,X coordinates (lat,lon) per row")
    p.add_argument("--folder", required=True, help="Folder to pass to aerialbot.py via --folder")
    p.add_argument("-w", "--width", required=True, help="Width to pass to aerialbot.py via -w")
    p.add_argument("-H", "--height", required=True, help="Height to pass to aerialbot.py via -H")
    p.add_argument("--image_width", required=True, help="Image width to pass to aerialbot.py via --image_width")
    p.add_argument("--aerialbot", default="aerialbot.py", help="Path to aerialbot.py (default: aerialbot.py)")
    p.add_argument("--start", type=int, default=1, help="Start index for naming (default: 0)")
    p.add_argument("--step", type=int, default=1, help="Step between indices (default: 1)")
    p.add_argument("--digits", type=int, default=3, help="Number of digits for zero-padding name (default: 3 -> 000)")
    p.add_argument("--dry-run", action="store_true", help="Print commands instead of executing them")
    p.add_argument("--continue-on-error", action="store_true", help="Continue to next row if aerialbot.py returns non-zero")
    return p.parse_args()


def read_coords(csvpath):
    coords = []
    with open(csvpath, newline="") as fh:
        reader = csv.reader(fh)
        for row in reader:
            if not row:
                continue
            # skip comments
            if row[0].strip().startswith("#"):
                continue
            # take first two columns
            if len(row) < 2:
                # try splitting on whitespace if single column contains both
                parts = row[0].split()
                if len(parts) >= 2:
                    y = parts[0]
                    x = parts[1]
                else:
                    print(f"Skipping malformed row: {row}")
                    continue
            else:
                y = row[0].strip()
                x = row[1].strip()
            # allow quoted values with comma separators like "12.34,56.78"
            # if either contains a comma, split accordingly
            if "," in y and not (y.count(",") == 1 and x == ""):
                # if first field contains both, split
                parts = [p.strip() for p in y.split(",") if p.strip()]
                if len(parts) >= 2:
                    y, x = parts[0], parts[1]
            coords.append((y, x))
    return coords


def main():
    args = parse_args()

    csvfile = args.csvfile
    if not os.path.isfile(csvfile):
        print(f"CSV file not found: {csvfile}")
        sys.exit(2)

    coords = read_coords(csvfile)
    if not coords:
        print("No coordinates found in CSV")
        return

    # build base command options
    py = sys.executable or "python3"
    aerialbot_path = args.aerialbot
    # if aerialbot_path is not absolute, make it relative to current working dir
    if not os.path.isabs(aerialbot_path):
        aerialbot_path = os.path.join(os.getcwd(), aerialbot_path)

    if not os.path.exists(aerialbot_path):
        print(f"aerialbot.py not found at: {aerialbot_path}")
        sys.exit(3)

    idx = args.start
    for (y, x) in coords:
        name = str(idx).zfill(args.digits)
        # build command
        # -p expects Y,X (lat,lon) - keep as Y,X
        cmd = [py, aerialbot_path, "-p", f"{y},{x}", "-w", str(args.width), "-h", str(args.height), "--image_width", str(args.image_width), "--folder", args.folder, "--name", name]

        print("\nRunning:", " ".join(cmd))
        if args.dry_run:
            idx += args.step
            continue

        try:
            res = subprocess.run(cmd, check=False)
            if res.returncode != 0:
                print(f"aerialbot.py exited with return code {res.returncode} for name={name}")
                if not args.continue_on_error:
                    sys.exit(res.returncode)
        except FileNotFoundError as e:
            print(f"Failed to execute aerialbot.py: {e}")
            sys.exit(4)

        idx += args.step


if __name__ == "__main__":
    main()
