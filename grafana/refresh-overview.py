#!/usr/bin/env python3
"""Sanitize a live Grafana export and apply repo PG-state panel + layout."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / "ceph-cluster-overview.json"

# Refreshed cluster-overview row layout (panel id -> gridPos).
LAYOUT: dict[int, dict] = {
    3: {"h": 2, "w": 2, "x": 0, "y": 1},
    4: {"h": 2, "w": 3, "x": 2, "y": 1},
    8: {"h": 2, "w": 2, "x": 5, "y": 1},
    6: {"h": 2, "w": 3, "x": 7, "y": 1},
    112: {"h": 5, "w": 3, "x": 10, "y": 1},
    111: {"h": 3, "w": 3, "x": 13, "y": 1},
    12: {"h": 5, "w": 8, "x": 16, "y": 1},
    113: {"h": 3, "w": 10, "x": 0, "y": 3},
    10: {"h": 2, "w": 3, "x": 13, "y": 4},
    13: {"h": 6, "w": 24, "x": 0, "y": 6},
    14: {"h": 5, "w": 24, "x": 0, "y": 12},
    15: {"h": 5, "w": 24, "x": 0, "y": 17},
    22: {"h": 5, "w": 12, "x": 0, "y": 22},
    23: {"h": 5, "w": 12, "x": 12, "y": 22},
    20: {"h": 8, "w": 24, "x": 0, "y": 27},
}

DASHBOARD_DESCRIPTION = (
    "Ceph cluster performance overview sourced from Zabbix (Prometheus mgr endpoint + local "
    "OSD perf-dump sender). Covers cluster health, OSD up/in, MON quorum, capacity & PG-state "
    "breakdown, OSD apply/commit latency, pool bandwidth/IOPS, cache-tier activity "
    "(promote/flush/evict/latency, OSD-local), and per-pool capacity. Use Hostgroup/Host "
    "variables to scope views.\n\n"
    "PG state pie: exclusive buckets from overlapping ceph_pg_* counters; zero/null slices "
    "hidden. See panel description and "
    "https://docs.ceph.com/en/latest/rados/operations/pg-states/"
)


def _load_sanitize():
    spec = importlib.util.spec_from_file_location("sanitize_export", ROOT / "sanitize-export.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod.sanitize


def _load_pg_panel():
    spec = importlib.util.spec_from_file_location("pg_states_panel", ROOT / "pg_states_panel.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod.build_pg_states_panel


def refresh(dashboard: dict, build_pg_panel) -> dict:
    dashboard["panels"] = [p for p in dashboard["panels"] if p.get("id") != 11]

    pg_panel = build_pg_panel(panel_id=12, grid_pos=LAYOUT[12])
    panels: list[dict] = []
    for panel in dashboard["panels"]:
        pid = panel.get("id")
        if pid == 12:
            panels.append(pg_panel)
        elif pid in LAYOUT:
            updated = dict(panel)
            updated["gridPos"] = LAYOUT[pid]
            panels.append(updated)
        else:
            panels.append(panel)

    dashboard["panels"] = panels
    dashboard["title"] = "Ceph by Zabbix + Prometheus + Sender"
    dashboard["uid"] = "ceph-by-zabbix-prometheus-sender"
    dashboard["description"] = DASHBOARD_DESCRIPTION
    dashboard["version"] = 1
    return dashboard


def main() -> None:
    sanitize = _load_sanitize()
    build_pg_panel = _load_pg_panel()

    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUT

    data = src.read_text(encoding="utf-8")
    dashboard = json.loads(data)
    if src != out or "${DS_ZABBIX}" not in data:
        dashboard = sanitize(dashboard)
    dashboard = refresh(dashboard, build_pg_panel)

    out.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out} ({len(dashboard['panels'])} panels)")


if __name__ == "__main__":
    main()
