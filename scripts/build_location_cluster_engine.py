#!/usr/bin/env python3

from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime


ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")

ENRICHED_DIR = ROOT / "intake" / "enriched" / "iphone"
CLUSTER_DIR = ROOT / "intake" / "location_clusters"
CLUSTER_FILE = CLUSTER_DIR / "location_clusters.json"

LOCATION_NODE_DIR = ROOT / "content" / "locations"


ROUND_DIGITS = 3  # ~100m precision (good balance)


def round_coord(value):
    try:
        return round(float(value), ROUND_DIGITS)
    except:
        return None


def load_existing_clusters():
    if CLUSTER_FILE.exists():
        return json.loads(CLUSTER_FILE.read_text(encoding="utf-8"))
    return {"clusters": {}, "meta": {"created": now()}}


def now():
    return datetime.now().isoformat(timespec="seconds")


def discover_enriched_records():
    if not ENRICHED_DIR.exists():
        return []

    return list(ENRICHED_DIR.rglob("*.json"))


def build_cluster_key(lat, lon):
    return f"{lat},{lon}"


def create_cluster_id(index):
    return f"location-cluster-{index:03d}"


def process():
    CLUSTER_DIR.mkdir(parents=True, exist_ok=True)
    LOCATION_NODE_DIR.mkdir(parents=True, exist_ok=True)

    clusters = load_existing_clusters()
    cluster_map = clusters["clusters"]

    cluster_index = len(cluster_map) + 1

    records = discover_enriched_records()

    for path in records:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except:
            continue

        location = record.get("location", {})
        lat = round_coord(location.get("latitude"))
        lon = round_coord(location.get("longitude"))

        if lat is None or lon is None:
            continue

        key = build_cluster_key(lat, lon)

        if key not in cluster_map:
            cluster_id = create_cluster_id(cluster_index)
            cluster_index += 1

            cluster_map[key] = {
                "cluster_id": cluster_id,
                "latitude": lat,
                "longitude": lon,
                "label": "Unlabeled",
                "visits": 0,
                "created": now(),
                "updated": now(),
            }

        cluster_map[key]["visits"] += 1
        cluster_map[key]["updated"] = now()

        # attach cluster_id to enriched record
        record.setdefault("context", {})
        record["context"]["location_cluster"] = cluster_map[key]["cluster_id"]

        path.write_text(json.dumps(record, indent=2), encoding="utf-8")

    clusters["meta"]["updated"] = now()
    CLUSTER_FILE.write_text(json.dumps(clusters, indent=2), encoding="utf-8")

    build_location_nodes(cluster_map)

    print()
    print("=" * 72)
    print("LOCATION CLUSTER ENGINE COMPLETE")
    print("=" * 72)
    print(f"Clusters: {len(cluster_map)}")
    print(f"Output: {CLUSTER_FILE}")
    print()


def build_location_nodes(cluster_map):
    for key, data in cluster_map.items():
        cluster_id = data["cluster_id"]
        path = LOCATION_NODE_DIR / f"{cluster_id}.md"

        if path.exists():
            continue

        content = f"""---
id: {cluster_id}
type: location
title: "{cluster_id}"
status: active
created: {data["created"]}
updated: {data["updated"]}
tags:
  - location
  - cluster
---

# {cluster_id}

> [!core]
> ## Coordinates
> - Latitude: {data["latitude"]}
> - Longitude: {data["longitude"]}

> [!meta]
> ## Usage
> - Visits: {data["visits"]}

> [!label]
> ## Label
> {data["label"]}

"""

        path.write_text(content, encoding="utf-8")


def main():
    process()


if __name__ == "__main__":
    main()