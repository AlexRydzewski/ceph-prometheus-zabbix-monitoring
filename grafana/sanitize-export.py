#!/usr/bin/env python3
"""Normalize a live Grafana export for repo import (portable datasource + variables)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / "ceph-cluster-overview.json"
DS_UID = "${DS_ZABBIX}"

__INPUTS = [
    {
        "name": "DS_ZABBIX",
        "label": "Zabbix",
        "description": "Zabbix datasource (alexanderzobnin-zabbix-datasource plugin)",
        "type": "datasource",
        "pluginId": "alexanderzobnin-zabbix-datasource",
        "pluginName": "Zabbix",
    }
]

__REQUIRES = [
    {"type": "grafana", "id": "grafana", "name": "Grafana", "version": "10.0.0"},
    {
        "type": "datasource",
        "id": "alexanderzobnin-zabbix-datasource",
        "name": "Zabbix",
        "version": "4.0.0",
    },
    {"type": "panel", "id": "timeseries", "name": "Time series", "version": ""},
    {"type": "panel", "id": "stat", "name": "Stat", "version": ""},
    {"type": "panel", "id": "piechart", "name": "Pie chart", "version": ""},
    {"type": "panel", "id": "bargauge", "name": "Bar gauge", "version": ""},
    {"type": "panel", "id": "table", "name": "Table", "version": ""},
]


def _replace_ds(obj: Any, in_datasource: bool = False) -> Any:
    if isinstance(obj, dict):
        is_ds = in_datasource or obj.get("type") == "alexanderzobnin-zabbix-datasource"
        out = {}
        for k, v in obj.items():
            child_in_ds = is_ds or k == "datasource"
            if k == "uid" and is_ds and isinstance(v, str) and v not in ("-- Grafana --", DS_UID):
                out[k] = DS_UID
            else:
                out[k] = _replace_ds(v, child_in_ds)
        return out
    if isinstance(obj, list):
        return [_replace_ds(v, in_datasource) for v in obj]
    return obj


def sanitize(dashboard: dict) -> dict:
    dashboard = _replace_ds(dashboard)
    dashboard.pop("id", None)

    for var in dashboard.get("templating", {}).get("list", []):
        if var.get("name") in ("hostgroup", "ceph_host"):
            var["current"] = {"selected": False, "text": "", "value": ""}
            var.pop("options", None)

    dashboard["__inputs"] = __INPUTS
    existing = {r.get("id") for r in dashboard.get("__requires", [])}
    requires = list(dashboard.get("__requires", []))
    for req in __REQUIRES:
        if req["id"] not in existing:
            requires.append(req)
    dashboard["__requires"] = requires
    return dashboard


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUT
    if src is None:
        data = sys.stdin.read()
    else:
        data = src.read_text(encoding="utf-8")
    dashboard = sanitize(json.loads(data))
    out.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
