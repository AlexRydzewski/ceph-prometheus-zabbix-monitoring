#!/usr/bin/env python3
"""Build grafana/ceph-pg-states-dedup-test.json — pie chart with PG token deduction logic."""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ceph-pg-states-dedup-test.json"
DS = {"type": "alexanderzobnin-zabbix-datasource", "uid": "${DS_ZABBIX}"}

AGG = {
    "category": "Aggregate",
    "defaultParams": ["1m", "avg"],
    "name": "aggregateBy",
    "params": [
        {"name": "interval", "type": "string"},
        {
            "name": "function",
            "options": ["avg", "min", "max", "sum", "count", "median", "first", "last"],
            "type": "string",
        },
    ],
}
SUM_SERIES = {
    "category": "Aggregate",
    "defaultParams": [],
    "name": "sumSeries",
    "params": [],
}
ALIAS = {
    "category": "Alias",
    "defaultParams": [],
    "name": "setAlias",
    "params": [{"name": "alias", "type": "string"}],
}

# refId, setAlias (Title case, like overview PG pie), item filter
TOKENS = [
    ("active", "Active", r"/Pool .*: PG active/"),
    ("peering", "Peering", r"/Pool .*: PG peering/"),
    ("down", "Down", r"/Pool .*: PG down/"),
    ("incomplete", "Incomplete", r"/Pool .*: PG incomplete/"),
    ("creating", "Creating", r"/Pool .*: PG creating/"),
    ("clean", "Clean", r"/Pool .*: PG \(clean\)/"),
    ("scrubbing", "Scrubbing", r"/Pool .*: PG scrubbing/"),
    ("deep", "Deep", r"/Pool .*: PG deep/"),
    ("snaptrim", "Snaptrim", r"/Pool .*: PG snaptrim/"),
    ("snaptrim_wait", "Snaptrim_wait", r"/Pool .*: PG snaptrim_wait/"),
    ("recovering", "Recovering", r"/Pool .*: PG recovering/"),
    ("backfilling", "Backfilling", r"/Pool .*: PG backfilling/"),
    ("degraded", "Degraded", r"/Pool .*: PG degraded/"),
    ("undersized", "Undersized", r"/Pool .*: PG undersized/"),
]

PIE_BUCKETS = [
    "pure_idle_clean",
    "light_scrub",
    "deep_scrub",
    "snaptrim_busy",
    "recovering",
    "backfilling",
    "stuck_degraded",
    "undersized_only",
    "peering",
    "down",
    "incomplete",
    "creating",
    "remainder",
]

BUCKET_COLORS = {
    "pure_idle_clean": "#37872D",
    "light_scrub": "#8AB8FF",
    "deep_scrub": "#5794F2",
    "snaptrim_busy": "#96D98D",
    "recovering": "#FADE2A",
    "backfilling": "#B877D9",
    "stuck_degraded": "#F2495C",
    "undersized_only": "#FF7383",
    "peering": "#FF9830",
    "down": "#C4162A",
    "incomplete": "#8F3BB8",
    "creating": "#CA95E5",
    "remainder": "#8E8E8E",
}

LABEL_TO_KEY = {label: key for key, label, _ in TOKENS}


def fn(def_obj, params, text=None):
    return {
        "added": True,
        "def": def_obj,
        "params": params,
        "text": text or (def_obj["name"] + "()" if not params else def_obj["name"] + "()"),
    }


def zabbix_target(key: str, label: str, item_filter: str) -> dict:
    """Overview-style query + sumSeries() so all pools collapse to one named series."""
    return {
        "application": {"filter": ""},
        "countTriggersBy": "",
        "datasource": deepcopy(DS),
        "evaltype": "0",
        "functions": [
            fn(AGG, ["$interval", "sum"], "aggregateBy($interval, sum)"),
            fn(SUM_SERIES, [], "sumSeries()"),
            fn(ALIAS, [label], "setAlias()"),
        ],
        "group": {"filter": "$hostgroup"},
        "host": {"filter": "$ceph_host"},
        "item": {"filter": item_filter},
        "itemTag": {"filter": ""},
        "macro": {"filter": ""},
        "options": {
            "count": False,
            "disableDataAlignment": False,
            "showDisabledItems": False,
            "skipEmptyValues": False,
            "useTrends": "default",
            "useZabbixValueMapping": False,
        },
        "proxy": {"filter": ""},
        "queryType": "0",
        "refId": key,
        "resultFormat": "time_series",
        "schema": 12,
        "table": {"skipEmptyValues": False},
        "tags": {"filter": ""},
        "textFilter": "",
        "trigger": {"filter": ""},
    }


def calc_binary(alias: str, left: str, op: str, right: str) -> dict:
    return {
        "id": "calculateField",
        "options": {
            "alias": alias,
            "binary": {"left": left, "operator": op, "right": right},
            "mode": "binary",
        },
    }


def calc_reduce_row(alias: str, fields: list[str], reducer: str = "sum") -> dict:
    return {
        "id": "calculateField",
        "options": {
            "alias": alias,
            "mode": "reduceRow",
            "reduce": {"include": fields, "reducer": reducer},
            "replaceFields": False,
        },
    }


def transformations() -> list[dict]:
    # One series per query (sumSeries) → pivot to wide row → deduction math → pie buckets.
    return [
        {"id": "seriesToRows", "options": {}},
        {
            "id": "groupBy",
            "options": {
                "fields": {
                    "Metric": {"aggregations": [], "operation": "groupby"},
                    "Value": {"aggregations": ["lastNotNull"], "operation": "aggregate"},
                },
            },
        },
        {
            "id": "rowsToFields",
            "options": {
                "mappings": [{"fieldName": "Metric", "handlerKey": "field.name"}],
            },
        },
        {
            "id": "organize",
            "options": {
                "excludeByName": {},
                "includeByName": {},
                "indexByName": {},
                "renameByName": LABEL_TO_KEY,
            },
        },
        calc_reduce_row(
            "n_total",
            ["active", "peering", "down", "incomplete", "creating"],
        ),
        calc_binary("light_scrub", "scrubbing", "-", "deep"),
        calc_binary("snaptrim_busy", "snaptrim", "+", "snaptrim_wait"),
        calc_binary("_stuck1", "degraded", "-", "recovering"),
        calc_binary("stuck_degraded", "_stuck1", "-", "backfilling"),
        calc_binary("undersized_only", "undersized", "-", "degraded"),
        {
            "id": "organize",
            "options": {
                "excludeByName": {},
                "includeByName": {},
                "indexByName": {},
                "renameByName": {"deep": "deep_scrub"},
            },
        },
        calc_binary("_idle1", "clean", "-", "light_scrub"),
        calc_binary("_idle2", "_idle1", "-", "deep_scrub"),
        calc_binary("pure_idle_clean", "_idle2", "-", "snaptrim_busy"),
        calc_reduce_row(
            "_bucket_sum",
            [
                "pure_idle_clean",
                "light_scrub",
                "deep_scrub",
                "snaptrim_busy",
                "recovering",
                "backfilling",
                "stuck_degraded",
                "undersized_only",
                "peering",
                "down",
                "incomplete",
                "creating",
            ],
        ),
        calc_binary("remainder", "n_total", "-", "_bucket_sum"),
        {
            "id": "organize",
            "options": {
                "excludeByName": {
                    "active": True,
                    "clean": True,
                    "scrubbing": True,
                    "snaptrim": True,
                    "snaptrim_wait": True,
                    "degraded": True,
                    "undersized": True,
                    "n_total": True,
                    "_bucket_sum": True,
                    "_idle1": True,
                    "_idle2": True,
                    "_stuck1": True,
                },
                "includeByName": {name: True for name in PIE_BUCKETS},
                "indexByName": {name: i for i, name in enumerate(PIE_BUCKETS)},
                "renameByName": {},
            },
        },
    ]


def field_overrides() -> list[dict]:
    overrides = []
    for name, color in BUCKET_COLORS.items():
        overrides.append(
            {
                "matcher": {"id": "byName", "options": name},
                "properties": [
                    {"id": "color", "value": {"fixedColor": color, "mode": "fixed"}},
                    {"id": "unit", "value": "short"},
                    {"id": "displayName", "value": name},
                ],
            }
        )
    return overrides


def dashboard() -> dict:
    return {
        "annotations": {"list": []},
        "description": (
            "TEST dashboard: PG-state pie using token-count deduction (non-overlapping buckets). "
            "14 Zabbix queries with sumSeries() + Grafana transforms. Not for production alerting."
        ),
        "editable": True,
        "fiscalYearStartMonth": 0,
        "graphTooltip": 0,
        "links": [],
        "panels": [
            {
                "datasource": deepcopy(DS),
                "description": (
                    "Token deduction (cluster-wide pool sums via sumSeries):\n"
                    "• n_total = active + peering + down + incomplete + creating\n"
                    "• pure_idle_clean = clean − light_scrub − deep_scrub − snaptrim_busy\n"
                    "• light_scrub = scrubbing − deep; deep_scrub = deep\n"
                    "• snaptrim_busy = snaptrim + snaptrim_wait\n"
                    "• stuck_degraded = degraded − recovering − backfilling\n"
                    "• undersized_only = undersized − degraded\n"
                    "• remainder = n_total − sum(buckets)\n"
                    "Inspect → Data: after Organize rename, backfilling column must be non-zero."
                ),
                "fieldConfig": {
                    "defaults": {
                        "color": {"mode": "palette-classic"},
                        "custom": {
                            "hideFrom": {"legend": False, "tooltip": False, "viz": False}
                        },
                        "decimals": 1,
                        "mappings": [],
                        "unit": "short",
                    },
                    "overrides": field_overrides(),
                },
                "gridPos": {"h": 16, "w": 24, "x": 0, "y": 0},
                "id": 1,
                "options": {
                    "displayLabels": ["percent"],
                    "legend": {
                        "displayMode": "table",
                        "placement": "right",
                        "showLegend": True,
                        "values": ["value", "percent"],
                    },
                    "pieType": "donut",
                    "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": True},
                    "tooltip": {"hideZeros": False, "mode": "single", "sort": "none"},
                },
                "pluginVersion": "12.1.1",
                "targets": [zabbix_target(k, label, f) for k, label, f in TOKENS],
                "title": "PG states (deduplicated token math — TEST)",
                "transformations": transformations(),
                "type": "piechart",
            }
        ],
        "preload": False,
        "refresh": "30s",
        "schemaVersion": 41,
        "tags": ["ceph", "zabbix", "pg-states", "test"],
        "templating": {
            "list": [
                {
                    "current": {"selected": False, "text": "", "value": ""},
                    "datasource": deepcopy(DS),
                    "label": "Hostgroup",
                    "name": "hostgroup",
                    "query": "*",
                    "refresh": 1,
                    "sort": 1,
                    "type": "query",
                },
                {
                    "current": {"selected": False, "text": "", "value": ""},
                    "datasource": deepcopy(DS),
                    "label": "Host",
                    "name": "ceph_host",
                    "query": "$hostgroup.*",
                    "refresh": 1,
                    "sort": 1,
                    "type": "query",
                },
                {
                    "current": {"text": "3m", "value": "3m"},
                    "label": "Interval",
                    "name": "interval",
                    "options": [
                        {"selected": False, "text": "1m", "value": "1m"},
                        {"selected": True, "text": "3m", "value": "3m"},
                        {"selected": False, "text": "5m", "value": "5m"},
                        {"selected": False, "text": "15m", "value": "15m"},
                        {"selected": False, "text": "1h", "value": "1h"},
                    ],
                    "query": "1m,3m,5m,15m,1h",
                    "type": "custom",
                },
            ]
        },
        "time": {"from": "now-6h", "to": "now"},
        "timepicker": {},
        "timezone": "browser",
        "title": "Ceph PG states dedup (TEST)",
        "uid": "ceph-zbx-pg-dedup-test",
        "version": 15,
        "__inputs": [
            {
                "name": "DS_ZABBIX",
                "label": "Zabbix",
                "description": "Zabbix datasource (alexanderzobnin-zabbix-datasource plugin)",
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


def main() -> None:
    OUT.write_text(json.dumps(dashboard(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
