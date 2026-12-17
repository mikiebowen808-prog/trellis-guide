import sys
import gzip
import copy
import os
import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from collections import defaultdict
from bisect import bisect_left

now = datetime.now(timezone.utc)

channels = {}
programs = defaultdict(list)
starts = defaultdict(list)
counts = defaultdict(int)

def parse_time(value):
    try:
        return datetime.strptime(
            value, "%Y%m%d%H%M%S %z"
        )
    except (ValueError, TypeError):
        return None

def read_xml(path):
    if path.endswith(".gz"):
        with gzip.open(path, "rb") as f:
            return ET.parse(f).getroot()

    return ET.parse(path).getroot()

def merge(path, label, required=False):

    if not os.path.exists(path):
        if required:
            raise FileNotFoundError(path)

        print("Optional guide unavailable:", path)
        return

    try:
        root = read_xml(path)
    except (OSError, ET.ParseError):
        if required:
            raise

        print("Optional guide unreadable:", path)
        return

    for channel in root.iter("channel"):
        cid = channel.get("id")

        if cid and cid not in channels:
            channels[cid] = copy.deepcopy(channel)

    for p in root.iter("programme"):

        cid = p.get("channel")
        start = parse_time(p.get("start"))
        stop = parse_time(p.get("stop"))

        if not cid or not start or not stop:
            continue

        if stop <= start or stop <= now:
            continue

        index = bisect_left(starts[cid], start)

        before = (
            programs[cid][index - 1]
            if index > 0 else None
        )

        after = (
            programs[cid][index]
            if index < len(programs[cid])
            else None
        )

        if before and before[1] > start:
            continue

        if after and after[0] < stop:
            continue

        starts[cid].insert(index, start)

        programs[cid].insert(
            index,
            (start, stop, copy.deepcopy(p))
        )

        counts[label] += 1

    print(label, "programmes accepted:", counts[label])

merge("honolulu.xml", "Honolulu", required=True)
merge("remaining.xml", "Remaining", required=True)

def write_guide(path):

    root = ET.Element("tv")

    for cid in sorted(channels):
        root.append(copy.deepcopy(channels[cid]))

    for cid in sorted(programs):
        for start, stop, p in programs[cid]:
            root.append(copy.deepcopy(p))

    ET.ElementTree(root).write(
        path,
        encoding="utf-8",
        xml_declaration=True
    )

write_guide("fresh.xml")

merge("previous.xml.gz", "Previous")

write_guide("guide.xml")

with open("guide.xml", "rb") as source:
    with gzip.open("guide.xml.gz", "wb") as target:
        target.write(source.read())

print("Total channels:", len(channels))

print(
    "Channels with programmes:",
    sum(bool(rows) for rows in programs.values())
)

print(
    "Total programmes:",
    sum(len(rows) for rows in programs.values())
)

print("PASS: Combined guide generated")
