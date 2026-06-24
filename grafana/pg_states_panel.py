"""Build the PG States pie panel for ceph-cluster-overview.json (shared with test builder)."""
from __future__ import annotations

from copy import deepcopy

DS = {"type": "alexanderzobnin-zabbix-datasource", "uid": "${DS_ZABBIX}"}

PG_STATES_DESCRIPTION = (
    "Approximates mutually exclusive PG buckets from overlapping ceph_pg_* Zabbix per-flag "
    "counters (subset subtraction anchored on PG total). Zero/null slices are hidden via "
    "filterByValue so the chart shows only non-empty states. Percentages are relative to "
    "visible slices only — use the VALUE column, not percent, for counts. Compare to "
    "`ceph pg stat`; bucket names differ from Ceph compound states.\n\n"
    "References:\n"
    "- Ceph PG states: https://docs.ceph.com/en/latest/rados/operations/pg-states/\n"
    "- Ceph mgr Prometheus: https://docs.ceph.com/en/latest/mgr/prometheus/\n"
    "- Zabbix template: Template App Ceph Tentacle by Prometheus endpoint (pool PG * items)\n"
    "- Details: docs/known-limitations.md §3, test/grafana/pg-states-pie-test.json"
)

PG_QUERIES = [
    ("PG total", "/Pool .*: PG total/"),
    ("Active", "/Pool .*: PG active/"),
    ("Clean", "/Pool .*: PG clean/"),
    ("Peering", "/Pool .*: PG peering/"),
    ("Recovering", "/Pool .*: PG recovering/"),
    ("Backfilling", "/Pool .*: PG backfilling/"),
    ("Backfill wait", "/Pool .*: PG backfill wait/"),
    ("Remapped", "/Pool .*: PG remapped/"),
    ("Undersized", "/Pool .*: PG undersized/"),
    ("Degraded", "/Pool .*: PG degraded/"),
    ("Scrubbing", "/Pool .*: PG scrubbing/"),
    ("Deep", "/Pool .*: PG deep/"),
    ("Snaptrim", "/Pool .*: PG snaptrim/"),
    ("Snaptrim wait", "/Pool .*: PG snaptrim wait/"),
    ("Incomplete", "/Pool .*: PG incomplete/"),
    ("Creating", "/Pool .*: PG creating/"),
    ("Down", "/Pool .*: PG down/"),
    ("Stale", "/Pool .*: PG stale/"),
    ("Laggy", "/Pool .*: PG laggy/"),
    ("Inconsistent", "/Pool .*: PG inconsistent/"),
]


def zabbix_target(ref_id: str, alias: str, item_filter: str) -> dict:
    return {
        "refId": ref_id,
        "schema": 12,
        "queryType": "0",
        "datasource": deepcopy(DS),
        "group": {"filter": "$hostgroup"},
        "host": {"filter": "$ceph_host"},
        "application": {"filter": ""},
        "itemTag": {"filter": ""},
        "item": {"filter": item_filter},
        "macro": {"filter": ""},
        "trigger": {"filter": ""},
        "countTriggersBy": "",
        "tags": {"filter": ""},
        "proxy": {"filter": ""},
        "textFilter": "",
        "evaltype": "0",
        "hide": False,
        "mode": 0,
        "resultFormat": "time_series",
        "table": {"skipEmptyValues": False},
        "options": {
            "showDisabledItems": False,
            "skipEmptyValues": False,
            "disableDataAlignment": False,
            "useZabbixValueMapping": False,
            "useTrends": "default",
            "count": False,
        },
        "functions": [
            {
                "added": True,
                "def": {
                    "category": "Aggregate",
                    "defaultParams": [],
                    "name": "sumSeries",
                    "params": [],
                },
                "params": [],
                "text": "sumSeries()",
            },
            {
                "added": True,
                "def": {
                    "category": "Transform",
                    "defaultParams": ["1m", "avg"],
                    "name": "groupBy",
                    "params": [
                        {"name": "interval", "type": "string"},
                        {
                            "name": "function",
                            "type": "string",
                            "options": [
                                "avg", "min", "max", "sum", "count",
                                "median", "first", "last",
                            ],
                        },
                    ],
                },
                "params": ["$interval", "avg"],
                "text": "groupBy($interval, avg)",
            },
            {
                "added": True,
                "def": {
                    "category": "Alias",
                    "defaultParams": [],
                    "name": "setAlias",
                    "params": [{"name": "alias", "type": "string"}],
                },
                "params": [alias],
                "text": "setAlias()",
            },
        ],
    }


def binary_sub(alias: str, left: str, right: str) -> dict:
    return {
        "id": "calculateField",
        "options": {
            "mode": "binary",
            "alias": alias,
            "binary": {
                "operator": "-",
                "left": {"matcher": {"id": "byName", "options": left}},
                "right": {"matcher": {"id": "byName", "options": right}},
            },
        },
    }


def reduce_sum(alias: str, fields: list[str]) -> dict:
    return {
        "id": "calculateField",
        "options": {
            "mode": "reduceRow",
            "alias": alias,
            "reduce": {"reducer": "sum", "include": fields},
        },
    }


PG_STATES_TRANSFORMS = [
    {
        "id": "reduce",
        "options": {
            "reducers": ["lastNotNull"],
            "labelsToFields": False,
            "mode": "reduceFields",
            "includeTimeField": False,
        },
    },
    {
        "id": "concatenate",
        "options": {"frameNameMode": "field", "frameNameLabel": "frame"},
    },
    binary_sub("_light_scrub", "Scrubbing", "Deep"),
    binary_sub("_snaptrim_busy", "Snaptrim", "Snaptrim wait"),
    binary_sub("_snaptrim_wait", "Snaptrim wait", "Snaptrim"),
    binary_sub("_degraded_only", "Degraded", "Recovering"),
    binary_sub("_undersized_only", "Undersized", "Degraded"),
    binary_sub("_backfill_queued", "Backfill wait", "Backfilling"),
    binary_sub("_remapped_idle", "Remapped", "Backfill wait"),
    reduce_sum("_transit", ["Peering", "Incomplete", "Creating", "Down"]),
    binary_sub("_idle_step1", "Clean", "Remapped"),
    binary_sub("_idle_step2", "_idle_step1", "_backfill_queued"),
    binary_sub("_idle_step3", "_idle_step2", "Backfilling"),
    binary_sub("_idle_step4", "_idle_step3", "_light_scrub"),
    binary_sub("_idle_step5", "_idle_step4", "Deep"),
    binary_sub("_idle_step6", "_idle_step5", "_snaptrim_busy"),
    binary_sub("_idle_step7", "_idle_step6", "_snaptrim_wait"),
    binary_sub("_idle_step8", "_idle_step7", "Recovering"),
    binary_sub("_active_clean", "_idle_step8", "_degraded_only"),
    reduce_sum(
        "_assigned",
        [
            "_active_clean",
            "_remapped_idle",
            "_backfill_queued",
            "Backfilling",
            "Recovering",
            "_degraded_only",
            "_transit",
            "_light_scrub",
            "Deep",
            "_snaptrim_busy",
            "_snaptrim_wait",
            "_undersized_only",
            "Stale",
            "Laggy",
            "Inconsistent",
        ],
    ),
    binary_sub("_other", "PG total", "_assigned"),
    {
        "id": "filterByValue",
        "options": {
            "filters": [
                {"fieldName": "/.*/", "config": {"id": "lowerOrEqual", "options": {"value": 0}}},
                {"fieldName": "/.*/", "config": {"id": "isNull", "options": {}}},
            ],
            "match": "any",
            "type": "exclude",
        },
    },
    {
        "id": "organize",
        "options": {
            "includeByName": {
                "_active_clean": True,
                "_remapped_idle": True,
                "_backfill_queued": True,
                "Backfilling": True,
                "Recovering": True,
                "_degraded_only": True,
                "_transit": True,
                "_light_scrub": True,
                "Deep": True,
                "_snaptrim_busy": True,
                "_snaptrim_wait": True,
                "_undersized_only": True,
                "Stale": True,
                "Laggy": True,
                "Inconsistent": True,
                "_other": True,
            },
            "renameByName": {
                "_active_clean": "active+clean",
                "_remapped_idle": "active+remapped",
                "_backfill_queued": "active+remapped+backfill_wait",
                "Backfilling": "active+backfilling",
                "Recovering": "recovering",
                "_degraded_only": "degraded",
                "_transit": "peering/transit",
                "_light_scrub": "scrubbing",
                "Deep": "deep scrub",
                "_snaptrim_busy": "snaptrim",
                "_snaptrim_wait": "snaptrim_wait",
                "_undersized_only": "undersized",
                "Stale": "stale",
                "Laggy": "laggy",
                "Inconsistent": "inconsistent",
                "_other": "other",
            },
            "indexByName": {
                "active+clean": 0,
                "active+remapped": 1,
                "active+remapped+backfill_wait": 2,
                "active+backfilling": 3,
                "recovering": 4,
                "degraded": 5,
                "peering/transit": 6,
                "scrubbing": 7,
                "deep scrub": 8,
                "snaptrim": 9,
                "snaptrim_wait": 10,
                "undersized": 11,
                "stale": 12,
                "laggy": 13,
                "inconsistent": 14,
                "other": 15,
            },
        },
    },
]


def build_pg_states_panel(
    panel_id: int = 12,
    *,
    grid_pos: dict | None = None,
    title: str = "PG States (Current)",
    description: str | None = None,
) -> dict:
    if grid_pos is None:
        grid_pos = {"h": 5, "w": 8, "x": 16, "y": 1}
    if description is None:
        description = PG_STATES_DESCRIPTION

    return {
        "id": panel_id,
        "type": "piechart",
        "title": title,
        "description": description,
        "gridPos": grid_pos,
        "datasource": deepcopy(DS),
        "pluginVersion": "12.1.1",
        "fieldConfig": {
            "defaults": {
                "color": {"mode": "palette-classic"},
                "decimals": 0,
                "unit": "short",
                "custom": {
                    "hideFrom": {"legend": False, "tooltip": False, "viz": False},
                },
            },
            "overrides": [
                {
                    "matcher": {"id": "byName", "options": "active+clean"},
                    "properties": [
                        {"id": "color", "value": {"fixedColor": "#37872D", "mode": "fixed"}},
                    ],
                },
                {
                    "matcher": {"id": "byName", "options": "active+remapped+backfill_wait"},
                    "properties": [
                        {"id": "color", "value": {"fixedColor": "#FF9830", "mode": "fixed"}},
                    ],
                },
                {
                    "matcher": {"id": "byName", "options": "active+backfilling"},
                    "properties": [
                        {"id": "color", "value": {"fixedColor": "#FADE2A", "mode": "fixed"}},
                    ],
                },
                {
                    "matcher": {"id": "byName", "options": "degraded"},
                    "properties": [
                        {"id": "color", "value": {"fixedColor": "#F2495C", "mode": "fixed"}},
                    ],
                },
                {
                    "matcher": {"id": "byName", "options": "inconsistent"},
                    "properties": [
                        {"id": "color", "value": {"fixedColor": "#C4162A", "mode": "fixed"}},
                    ],
                },
            ],
        },
        "options": {
            "reduceOptions": {
                "values": True,
                "calcs": ["lastNotNull"],
                "fields": "/.*/",
                "limit": 30,
            },
            "pieType": "donut",
            "tooltip": {"mode": "single", "sort": "none", "hideZeros": True},
            "legend": {
                "showLegend": True,
                "displayMode": "table",
                "placement": "right",
                "values": ["value", "percent"],
            },
            "displayLabels": [],
        },
        "targets": [
            zabbix_target(f"q{i}", alias, filt)
            for i, (alias, filt) in enumerate(PG_QUERIES)
        ],
        "transformations": deepcopy(PG_STATES_TRANSFORMS),
    }
