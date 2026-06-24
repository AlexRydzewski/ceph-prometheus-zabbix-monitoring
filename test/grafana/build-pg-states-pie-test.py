#!/usr/bin/env python3
"""Generate test/grafana/pg-states-pie-test.json — exclusive PG-state pie (test only)."""
from __future__ import annotations

import importlib.util
import json
import sys
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GRAFANA = ROOT / "grafana"
OUT = Path(__file__).resolve().parent / "pg-states-pie-test.json"

spec = importlib.util.spec_from_file_location("pg_states_panel", GRAFANA / "pg_states_panel.py")
_pg = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(_pg)

DS = {"type": "alexanderzobnin-zabbix-datasource", "uid": "${DS_ZABBIX}"}


def main() -> None:
    panel = _pg.build_pg_states_panel(
        panel_id=1,
        grid_pos={"h": 12, "w": 12, "x": 0, "y": 0},
        title="PG States (exclusive buckets)",
        description=(
            "TEST TEMPLATE — approximates mutually exclusive PG buckets from overlapping "
            "ceph_pg_* Zabbix counters. Anchor: PG total. Subtractions follow Ceph state "
            "hierarchy (subset flags removed first). Zero/null slices hidden via filterByValue. "
            "Compare slice sums to `ceph pg stat`.\n\n"
            "References:\n"
            "- https://docs.ceph.com/en/latest/rados/operations/pg-states/\n"
            "- grafana/pg_states_panel.py (source of transforms)"
        ),
    )

    dashboard = {
        "annotations": {"list": []},
        "editable": True,
        "fiscalYearStartMonth": 0,
        "graphTooltip": 0,
        "links": [],
        "panels": [panel],
        "preload": False,
        "refresh": "30s",
        "schemaVersion": 41,
        "tags": ["ceph", "zabbix", "pg-states", "test"],
        "templating": {
            "list": [
                {
                    "name": "hostgroup",
                    "label": "Hostgroup",
                    "type": "query",
                    "datasource": deepcopy(DS),
                    "query": "*",
                    "refresh": 1,
                    "sort": 1,
                    "current": {"text": "", "value": ""},
                    "options": [],
                },
                {
                    "name": "ceph_host",
                    "label": "Ceph host",
                    "type": "query",
                    "datasource": deepcopy(DS),
                    "query": "$hostgroup.*",
                    "refresh": 1,
                    "sort": 1,
                    "current": {"text": "", "value": ""},
                    "options": [],
                },
                {
                    "name": "interval",
                    "label": "Interval",
                    "type": "custom",
                    "query": "1m,3m,5m,15m,1h",
                    "current": {"text": "3m", "value": "3m"},
                    "options": [
                        {"text": "1m", "value": "1m", "selected": False},
                        {"text": "3m", "value": "3m", "selected": True},
                        {"text": "5m", "value": "5m", "selected": False},
                        {"text": "15m", "value": "15m", "selected": False},
                        {"text": "1h", "value": "1h", "selected": False},
                    ],
                },
            ]
        },
        "time": {"from": "now-6h", "to": "now"},
        "timepicker": {},
        "timezone": "browser",
        "title": "Ceph PG States Pie (test)",
        "uid": "ceph-pg-pie-test",
        "version": 1,
        "__inputs": [
            {
                "name": "DS_ZABBIX",
                "label": "Zabbix",
                "description": "alexanderzobnin-zabbix-datasource",
                "type": "datasource",
                "pluginId": "alexanderzobnin-zabbix-datasource",
                "pluginName": "Zabbix",
            }
        ],
        "__requires": [
            {"type": "grafana", "id": "grafana", "name": "Grafana", "version": "10.0.0"},
            {
                "type": "datasource",
                "id": "alexanderzobnin-zabbix-datasource",
                "name": "Zabbix",
                "version": "4.0.0",
            },
            {"type": "panel", "id": "piechart", "name": "Pie chart", "version": ""},
        ],
    }

    OUT.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
