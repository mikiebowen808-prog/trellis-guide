import sys
import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from collections import defaultdict

now = datetime.now(timezone.utc)

path = sys.argv[1]

root = ET.parse(path).getroot()

expected = {
    c.get("xmltv_id")
    for c in ET.parse(
        "honolulu.channels.xml"
    ).getroot().iter("channel")
}

rows = defaultdict(list)

for p in root.iter("programme"):

    cid = p.get("channel")

    if cid not in expected:
        continue

    try:
        start = datetime.strptime(
            p.get("start"),
            "%Y%m%d%H%M%S %z"
        )

        stop = datetime.strptime(
            p.get("stop"),
            "%Y%m%d%H%M%S %z"
        )

    except (ValueError, TypeError):
        continue

    if stop > start:
        rows[cid].append((start, stop))

passed = 0

for cid in sorted(expected):

    cursor = now

    for start, stop in sorted(rows[cid]):

        if stop <= cursor:
            continue

        if start > cursor:
            break

        cursor = max(cursor, stop)

    hours = (cursor - now).total_seconds() / 3600

    success = hours >= 24

    if success:
        passed += 1

    print(
        "PASS" if success else "FAIL",
        cid,
        f"{hours:.1f} hours continuous coverage"
    )

print(
    f"Honolulu coverage: {passed}/{len(expected)}"
)

if passed != len(expected):
    raise SystemExit(1)
