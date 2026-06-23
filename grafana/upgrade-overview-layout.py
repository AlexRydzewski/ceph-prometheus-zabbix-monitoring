#!/usr/bin/env python3
"""Apply v15 cluster-overview layout (live Grafana export) to repo dashboard JSON."""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATH = ROOT / "ceph-cluster-overview.json"
DS = {"type": "alexanderzobnin-zabbix-datasource", "uid": "${DS_ZABBIX}"}

REPLACE_ALIAS = {
    "category": "Alias",
    "defaultParams": ["/(.*)/", "$1"],
    "name": "replaceAlias",
    "params": [
        {"name": "regexp", "type": "string"},
        {"name": "newAlias", "type": "string"},
    ],
}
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


def fn(def_obj, params, text=None):
    return {
        "added": True,
        "def": def_obj,
        "params": params,
        "text": text or def_obj["name"] + "()",
    }


def zabbix_target(ref_id, item_filter, *, functions=None, group="$hostgroup", host="$ceph_host"):
    return {
        "application": {"filter": ""},
        "countTriggersBy": "",
        "datasource": deepcopy(DS),
        "evaltype": "0",
        "functions": list(functions or []),
        "group": {"filter": group},
        "host": {"filter": host},
        "item": {"filter": item_filter},
        "itemTag": {"filter": ""},
        "macro": {"filter": ""},
        "mode": 0,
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
        "refId": ref_id,
        "resultFormat": "time_series",
        "schema": 12,
        "table": {"skipEmptyValues": False},
        "tags": {"filter": ""},
        "textFilter": "",
        "trigger": {"filter": ""},
    }


def panel_by_id(panels, pid):
    for p in panels:
        if p.get("id") == pid:
            return p
    return None


def remove_panels(panels, ids):
    return [p for p in panels if p.get("id") not in ids]


def cluster_capacity_panel():
    return {
        "datasource": deepcopy(DS),
        "description": "Used vs free cluster bytes (from mgr Prometheus template).",
        "fieldConfig": {
            "defaults": {
                "color": {"mode": "palette-classic"},
                "mappings": [],
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": "green", "value": 0},
                        {"color": "red", "value": 80},
                    ],
                },
                "unit": "bytes",
            },
            "overrides": [
                {
                    "matcher": {"id": "byName", "options": "Used"},
                    "properties": [
                        {
                            "id": "color",
                            "value": {"fixedColor": "#5794F2", "mode": "fixed"},
                        }
                    ],
                },
                {
                    "matcher": {"id": "byName", "options": "Free"},
                    "properties": [
                        {
                            "id": "color",
                            "value": {"fixedColor": "#C4C9D0", "mode": "fixed"},
                        }
                    ],
                },
            ],
        },
        "gridPos": {"h": 3, "w": 3, "x": 13, "y": 1},
        "id": 111,
        "options": {
            "displayMode": "gradient",
            "legend": {
                "calcs": [],
                "displayMode": "list",
                "placement": "bottom",
                "showLegend": False,
            },
            "maxVizHeight": 300,
            "minVizHeight": 10,
            "minVizWidth": 8,
            "namePlacement": "auto",
            "orientation": "horizontal",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "showUnfilled": True,
            "sizing": "auto",
            "valueMode": "color",
        },
        "pluginVersion": "12.1.1",
        "targets": [
            zabbix_target(
                "A",
                "Ceph: Cluster used bytes",
                functions=[
                    fn(AGG, ["$interval", "last"], "aggregateBy()"),
                    fn(
                        {
                            "category": "Alias",
                            "defaultParams": [],
                            "name": "setAlias",
                            "params": [{"name": "alias", "type": "string"}],
                        },
                        ["Used"],
                    ),
                ],
            ),
            zabbix_target(
                "B",
                "Ceph: Cluster total bytes",
                functions=[
                    fn(AGG, ["$interval", "last"], "aggregateBy()"),
                    fn(
                        {
                            "category": "Alias",
                            "defaultParams": [],
                            "name": "setAlias",
                            "params": [{"name": "alias", "type": "string"}],
                        },
                        ["Total"],
                    ),
                ],
            ),
        ],
        "title": "Cluster capacity",
        "transformations": [
            {
                "id": "calculateField",
                "options": {
                    "alias": "Free",
                    "binary": {"left": "Total", "operator": "-", "right": "Used"},
                    "mode": "binary",
                },
            },
            {
                "id": "organize",
                "options": {
                    "excludeByName": {"Total": True},
                    "includeByName": {},
                    "indexByName": {},
                    "renameByName": {},
                },
            },
        ],
        "type": "bargauge",
    }


def mgr_status_panel():
    return {
        "datasource": deepcopy(DS),
        "description": "Shows active MGR daemon(s) from LLD status items.",
        "fieldConfig": {
            "defaults": {
                "color": {"mode": "thresholds"},
                "fieldMinMax": False,
                "mappings": [],
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": "semi-dark-orange", "value": 0},
                        {"color": "green", "value": 1},
                    ],
                },
            },
            "overrides": [],
        },
        "gridPos": {"h": 5, "w": 3, "x": 10, "y": 3},
        "id": 112,
        "options": {
            "colorMode": "value",
            "graphMode": "none",
            "justifyMode": "auto",
            "orientation": "horizontal",
            "percentChangeColorMode": "standard",
            "reduceOptions": {"calcs": ["last"], "fields": "", "values": False},
            "showPercentChange": False,
            "text": {},
            "textMode": "name",
            "wideLayout": True,
        },
        "pluginVersion": "12.1.1",
        "targets": [
            zabbix_target(
                "A",
                "/MGR .*: Status/",
                functions=[
                    fn(REPLACE_ALIAS, ["/.*MGR (.*): Status/", "$1"], "replaceAlias()"),
                ],
            ),
        ],
        "title": "MGR Status",
        "type": "stat",
    }


def slow_ops_table(panel):
    panel["gridPos"] = {"h": 2, "w": 2, "x": 6, "y": 1}
    panel["type"] = "table"
    panel["title"] = "Slow Ops"
    panel["options"] = {
        "cellHeight": "sm",
        "footer": {"countRows": False, "fields": "", "reducer": ["sum"], "show": False},
        "showHeader": False,
    }
    panel["fieldConfig"] = {
        "defaults": {
            "color": {"mode": "thresholds"},
            "custom": {
                "align": "left",
                "cellOptions": {"type": "auto"},
                "inspect": False,
                "minWidth": 80,
            },
            "mappings": [],
            "thresholds": {
                "mode": "absolute",
                "steps": [
                    {"color": "green", "value": 0},
                    {"color": "red", "value": 1},
                ],
            },
            "unit": "none",
        },
        "overrides": [],
    }
    panel["targets"] = [
        zabbix_target(
            "A",
            "/OSD .*: Slow ops/",
            functions=[
                fn(REPLACE_ALIAS, ["/.*OSD (.*): Slow ops/", "$1"], "replaceAlias()"),
            ],
        ),
    ]
    panel["transformations"] = [
        {
            "id": "reduce",
            "options": {
                "includeTimeField": False,
                "mode": "seriesToRows",
                "reducers": ["last"],
            },
        },
        {
            "id": "filterByValue",
            "options": {
                "filters": [
                    {
                        "config": {"id": "equal", "options": {"value": "0"}},
                        "fieldName": "Last",
                    }
                ],
                "match": "any",
                "type": "exclude",
            },
        },
    ]


def flags_table(panel):
    panel["gridPos"] = {"h": 4, "w": 3, "x": 13, "y": 4}
    panel["type"] = "table"
    panel["title"] = "Flags"
    panel["description"] = (
        "Shows only currently active OSD flags. Empty table = no flags set (normal/healthy state)."
    )
    panel["options"] = {
        "cellHeight": "sm",
        "footer": {"countRows": False, "fields": "", "reducer": ["sum"], "show": False},
        "showHeader": False,
        "sortBy": [{"desc": False, "displayName": "Active Flag"}],
    }
    panel["fieldConfig"] = {
        "defaults": {
            "color": {"fixedColor": "yellow", "mode": "fixed"},
            "custom": {
                "align": "left",
                "cellOptions": {"type": "color-text"},
                "filterable": False,
                "inspect": False,
            },
            "mappings": [],
            "thresholds": {
                "mode": "absolute",
                "steps": [{"color": "red", "value": 0}],
            },
        },
        "overrides": [
            {
                "matcher": {"id": "byName", "options": "Last"},
                "properties": [{"id": "custom.hidden", "value": True}],
            }
        ],
    }
    panel["targets"] = [
        zabbix_target(
            "A",
            "/Ceph: OSD flag .*/",
            functions=[
                fn(REPLACE_ALIAS, ["/.*flag (.*)$/", "$1"], "replaceAlias()"),
            ],
        ),
    ]
    panel["transformations"] = [
        {
            "id": "reduce",
            "options": {"mode": "seriesToRows", "reducers": ["last"]},
        },
        {
            "id": "filterByValue",
            "options": {
                "filters": [
                    {
                        "config": {"id": "greater", "options": {"value": 0}},
                        "fieldName": "Last",
                    }
                ],
                "match": "any",
                "type": "include",
            },
        },
    ]


def sanitize_templating(dashboard):
    dashboard.pop("id", None)
    for var in dashboard.get("templating", {}).get("list", []):
        if var.get("name") in ("hostgroup", "ceph_host"):
            var["current"] = {"selected": False, "text": "", "value": ""}
            var.pop("options", None)


def ensure_requires(dashboard):
    requires = dashboard.setdefault("__requires", [])
    existing = {r.get("id") for r in requires}
    for panel_id, name in (
        ("bargauge", "Bar gauge"),
        ("table", "Table"),
        ("piechart", "Pie chart"),
    ):
        if panel_id not in existing:
            requires.append({"type": "panel", "id": panel_id, "name": name, "version": ""})


def main():
    dashboard = json.loads(PATH.read_text(encoding="utf-8"))
    panels = dashboard["panels"]

    panels = remove_panels(panels, {7, 9})

    p4 = panel_by_id(panels, 4)
    if p4:
        p4["title"] = "OSD: Total | Up | In"
        p4["gridPos"] = {"h": 2, "w": 3, "x": 3, "y": 1}

    p6 = panel_by_id(panels, 6)
    if p6:
        p6["title"] = "MON: T|Q"
        p6["gridPos"] = {"h": 2, "w": 3, "x": 10, "y": 1}

    p8 = panel_by_id(panels, 8)
    if p8:
        slow_ops_table(p8)

    p10 = panel_by_id(panels, 10)
    if p10:
        flags_table(p10)

    p11 = panel_by_id(panels, 11)
    if p11:
        p11["gridPos"] = {"h": 5, "w": 10, "x": 0, "y": 3}

    p12 = panel_by_id(panels, 12)
    if p12:
        p12["title"] = "PG States (Current)"
        p12["gridPos"] = {"h": 7, "w": 8, "x": 16, "y": 1}
        p12["description"] = (
            "PG-state counts by pool (summed). Percent column is relative to all visible "
            "series in this chart only — use the VALUE column for severity."
        )
        overrides = p12.get("fieldConfig", {}).get("overrides", [])
        p12["fieldConfig"]["overrides"] = [
            o
            for o in overrides
            if o.get("matcher", {}).get("options") not in ("Used", "Free", "Total")
        ]

    if panel_by_id(panels, 111) is None:
        panels.append(cluster_capacity_panel())
    if panel_by_id(panels, 112) is None:
        panels.append(mgr_status_panel())

    dashboard["panels"] = panels
    dashboard["version"] = max(dashboard.get("version", 0), 15)
    sanitize_templating(dashboard)
    ensure_requires(dashboard)

    PATH.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Updated {PATH}")


if __name__ == "__main__":
    main()
