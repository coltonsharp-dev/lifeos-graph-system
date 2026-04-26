#!/usr/bin/env python3

from __future__ import annotations

from datetime import date
from pathlib import Path


ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")

FILES = {
    "content/people/user-colton-sharp.md": """---
id: user-colton-sharp
type: person
title: "Colton Sharp"
status: active
created: 2026-04-25
updated: 2026-04-25
tags:
  - person
  - user
  - owner
---

# Colton Sharp

> [!core]
> ## System Role
> Primary LifeOS user identity node.

> [!links]
> ## Graph Links
> - [[system-graph-engine]]::owned_by
""",

    "content/devices/device-radio-comm.md": """---
id: device-radio-comm
type: device
title: "Radio Comm"
status: active
created: 2026-04-25
updated: 2026-04-25
tags:
  - device
  - iphone
  - capture
---

# Radio Comm

> [!core]
> ## System Role
> Primary iPhone capture device used for LifeOS telemetry intake.

> [!identity]
> ## Device Identity
> - Device Name: Radio Comm
> - Hostname: Radio-Comm
> - Device Class: iPhone

> [!links]
> ## Graph Links
> - [[user-colton-sharp]]::owned_by
""",

    "content/devices/device-iphone.md": """---
id: device-iphone
type: device
title: "iPhone"
status: active
created: 2026-04-25
updated: 2026-04-25
tags:
  - device
  - iphone
---

# iPhone

> [!core]
> ## System Role
> Generic iPhone device node used when intake records do not resolve to a more specific device name.

> [!links]
> ## Graph Links
> - [[user-colton-sharp]]::owned_by
""",

    "content/locations/location-personal.md": """---
id: location-personal
type: location
title: "Personal"
status: active
created: 2026-04-25
updated: 2026-04-25
tags:
  - location
  - personal
---

# Personal

> [!core]
> ## System Role
> Personal-location context node for LifeOS intake captures.

> [!links]
> ## Graph Links
> - [[user-colton-sharp]]::related_to
""",

    "content/locations/location-work.md": """---
id: location-work
type: location
title: "Work"
status: active
created: 2026-04-25
updated: 2026-04-25
tags:
  - location
  - work
---

# Work

> [!core]
> ## System Role
> Work-location context node for LifeOS intake captures.

> [!links]
> ## Graph Links
> - [[user-colton-sharp]]::related_to
""",

    "content/locations/location-unknown-location.md": """---
id: location-unknown-location
type: location
title: "Unknown Location"
status: active
created: 2026-04-25
updated: 2026-04-25
tags:
  - location
  - unresolved-context
---

# Unknown Location

> [!core]
> ## System Role
> Fallback location node for intake records with missing or incomplete location labels.

> [!links]
> ## Graph Links
> - [[user-colton-sharp]]::related_to
""",

    "journal/2026/2026-04-24.md": """---
id: daily-2026-04-24
type: daily
title: "2026-04-24 Daily Note"
status: active
created: 2026-04-24
updated: 2026-04-25
tags:
  - daily
  - journal
---

# 2026-04-24 Daily Note

> [!core]
> ## System Role
> Daily anchor node for LifeOS graph activity on 2026-04-24.

> [!links]
> ## Graph Links
> - [[user-colton-sharp]]::owned_by
""",

    "journal/2026/2026-04-25.md": """---
id: daily-2026-04-25
type: daily
title: "2026-04-25 Daily Note"
status: active
created: 2026-04-25
updated: 2026-04-25
tags:
  - daily
  - journal
---

# 2026-04-25 Daily Note

> [!core]
> ## System Role
> Daily anchor node for LifeOS graph activity on 2026-04-25.

> [!links]
> ## Graph Links
> - [[user-colton-sharp]]::owned_by
""",
}


def main() -> int:
    print()
    print("=" * 72)
    print("BUILDING LIFEOS SUPPORT NODES")
    print("=" * 72)

    for relative_path, content in FILES.items():
        path = ROOT / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)

        if path.exists():
            print(f"SKIP existing: {path}")
            continue

        path.write_text(content, encoding="utf-8")
        print(f"WROTE: {path}")

    print()
    print("Support nodes complete.")
    print()
    print("Next command:")
    print("python3 LifeOS/life_os_graph_starter/run_graph_system.py")
    print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())