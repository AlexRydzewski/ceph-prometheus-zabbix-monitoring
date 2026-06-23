#!/usr/bin/env python3
"""Generate grafana/ceph-cluster-at-a-glance.json (v2 overview dashboard)."""
import json
from copy import deepcopy

DS = {"type": "alexanderzobnin-zabbix-datasource", "uid": "${DS_ZABBIX}"}

# Zabbix item query function helpers (matches alexanderzobnin plugin export shape)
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
GRP = {
    "category": "Transform",
    "defaultParams": ["1m", "avg"],
    "name": "groupBy",
    "params": [
        {"name": "interval", "type": "string"},
        {
            "name": "function",
            "options": ["avg", "min", "max", "sum", "count", "median", "first", "last"],
            "type": "string",
        },
    ],
}
ALIAS = {
    "category": "Alias",
    "defaultParams": [],
    "name": "setAlias",
    "params": [{"name": "alias", "type": "string"}],
}


def fn(def_obj, params):
    return {"added": True, "def": def_obj, "params": params, "text": def_obj["name"] + "()"}


def zabbix_target(
    ref_id,
    item_filter,
    *,
    group="$hostgroup",
    host="$ceph_host",
    functions=None,
    alias=None,
    hide=False,
    query_type="0",
    result_format="time_series",
    mode=0,
    use_mapping=False,
):
    funcs = list(functions or [])
    if alias:
        funcs.append(fn(ALIAS, [alias]))
    t = {
        "application": {"filter": ""},
        "countTriggersBy": "",
        "datasource": deepcopy(DS),
        "evaltype": "0",
        "functions": funcs,
        "group": {"filter": group},
        "host": {"filter": host},
        "item": {"filter": item_filter},
        "itemTag": {"filter": ""},
        "macro": {"filter": ""},
        "mode": mode,
        "options": {
            "count": False,
            "disableDataAlignment": False,
            "showDisabledItems": False,
            "skipEmptyValues": False,
            "useTrends": "default",
            "useZabbixValueMapping": use_mapping,
        },
        "proxy": {"filter": ""},
        "queryType": query_type,
        "refId": ref_id,
        "resultFormat": result_format,
        "schema": 12,
        "table": {"skipEmptyValues": False},
        "tags": {"filter": ""},
        "textFilter": "",
        "trigger": {"filter": ""},
    }
    if hide:
        t["hide"] = True
    return t


def osd_count_target(ref_id, item_filter, alias, agg="count"):
    return zabbix_target(
        ref_id,
        item_filter,
        functions=[
            fn(GRP, ["$interval", "last"]),
            fn(AGG, ["$interval", agg]),
        ],
        alias=alias,
    )


def osd_sum_target(ref_id, item_filter, alias):
    return osd_count_target(ref_id, item_filter, alias, agg="sum")


def pg_sum_target(ref_id, item_filter, alias):
    return zabbix_target(
        ref_id,
        item_filter,
        functions=[
            fn(AGG, ["$interval", "sum"]),
            fn(ALIAS, [alias]),
        ],
    )


def row_panel(title, y, panel_id):
    return {
        "collapsed": False,
        "gridPos": {"h": 1, "w": 24, "x": 0, "y": y},
        "id": panel_id,
        "panels": [],
        "title": title,
        "type": "row",
    }


def ds_panel(**kwargs):
    kwargs.setdefault("datasource", deepcopy(DS))
    return kwargs


panels = []
pid = 100
y = 0

panels.append(row_panel("Cluster at a glance", y, pid))
pid += 1
y += 1

# Health
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="Cluster health",
        description="0=HEALTH_OK, 1=HEALTH_WARN, 2=HEALTH_ERR from Ceph mgr Prometheus template.",
        gridPos={"h": 4, "w": 3, "x": 0, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "mappings": [
                    {
                        "options": {
                            "0": {"color": "green", "text": "HEALTH_OK"},
                            "1": {"color": "yellow", "text": "HEALTH_WARN"},
                            "2": {"color": "red", "text": "HEALTH_ERR"},
                        },
                        "type": "value",
                    }
                ],
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": "green", "value": None},
                        {"color": "yellow", "value": 1},
                        {"color": "red", "value": 2},
                    ],
                },
                "unit": "none",
            },
            "overrides": [],
        },
        options={
            "colorMode": "background",
            "graphMode": "none",
            "justifyMode": "center",
            "orientation": "auto",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "value",
            "wideLayout": True,
        },
        targets=[
            zabbix_target(
                "A",
                "Ceph: Health status",
                functions=[fn(AGG, ["$interval", "last"])],
                use_mapping=True,
            )
        ],
    )
)
pid += 1

# OSD availability (raw counts — reliable without ratio transforms)
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="OSD availability",
        description="Up = OSD process running. In = OSD in CRUSH map. Compare Up and In to Total.",
        gridPos={"h": 4, "w": 6, "x": 3, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": [{"color": "green", "value": None}],
                },
                "unit": "none",
            },
            "overrides": [
                {
                    "matcher": {"id": "byName", "options": "Up"},
                    "properties": [
                        {
                            "id": "thresholds",
                            "value": {
                                "mode": "absolute",
                                "steps": [
                                    {"color": "red", "value": None},
                                    {"color": "green", "value": 1},
                                ],
                            },
                        }
                    ],
                },
                {
                    "matcher": {"id": "byName", "options": "In"},
                    "properties": [
                        {
                            "id": "thresholds",
                            "value": {
                                "mode": "absolute",
                                "steps": [
                                    {"color": "red", "value": None},
                                    {"color": "green", "value": 1},
                                ],
                            },
                        }
                    ],
                },
            ],
        },
        options={
            "colorMode": "value",
            "graphMode": "none",
            "justifyMode": "auto",
            "orientation": "horizontal",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "value_and_name",
            "wideLayout": True,
        },
        targets=[
            osd_count_target("A", "/OSD .*: Up/", "Total"),
            osd_sum_target("B", "/OSD .*: Up/", "Up"),
            osd_sum_target("C", "/OSD .*: In/", "In"),
        ],
    )
)
pid += 1

# OSD down / out (derived from totals)
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="OSD down / out",
        description="Down = Total − Up. Out = Total − In.",
        gridPos={"h": 4, "w": 3, "x": 9, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": "green", "value": None},
                        {"color": "red", "value": 1},
                    ],
                },
                "unit": "none",
            },
            "overrides": [],
        },
        options={
            "colorMode": "background",
            "graphMode": "none",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "value_and_name",
            "wideLayout": True,
        },
        transformations=[
            {
                "id": "calculateField",
                "options": {
                    "alias": "Down",
                    "binary": {"left": "Total", "operator": "-", "right": "Up"},
                    "mode": "binary",
                },
            },
            {
                "id": "calculateField",
                "options": {
                    "alias": "Out",
                    "binary": {"left": "Total", "operator": "-", "right": "In"},
                    "mode": "binary",
                },
            },
            {
                "id": "organize",
                "options": {
                    "excludeByName": {"In": True, "Total": True, "Up": True},
                    "includeByName": {},
                    "indexByName": {},
                    "renameByName": {},
                },
            },
        ],
        targets=[
            osd_count_target("A", "/OSD .*: Up/", "Total"),
            osd_sum_target("B", "/OSD .*: Up/", "Up"),
            osd_sum_target("C", "/OSD .*: In/", "In"),
        ],
    )
)
pid += 1

# MON quorum
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="MON quorum",
        description="MON daemons in quorum vs total discovered MONs.",
        gridPos={"h": 4, "w": 3, "x": 12, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": "red", "value": None},
                        {"color": "green", "value": 1},
                    ],
                },
                "unit": "none",
            },
            "overrides": [],
        },
        options={
            "colorMode": "value",
            "graphMode": "none",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "value_and_name",
            "wideLayout": True,
        },
        targets=[
            zabbix_target(
                "A",
                "/MON .*: In quorum/",
                functions=[
                    fn(GRP, ["$interval", "last"]),
                    fn(AGG, ["$interval", "count"]),
                    fn(ALIAS, ["Total"]),
                ],
            ),
            zabbix_target(
                "B",
                "/MON .*: In quorum/",
                functions=[
                    fn(GRP, ["$interval", "last"]),
                    fn(AGG, ["$interval", "sum"]),
                    fn(ALIAS, ["In quorum"]),
                ],
            ),
        ],
    )
)
pid += 1

# Active MGR
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="Active MGR",
        gridPos={"h": 4, "w": 3, "x": 15, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "mappings": [
                    {
                        "options": {
                            "0": {"text": "standby"},
                            "1": {"text": "active"},
                        },
                        "type": "value",
                    }
                ],
                "thresholds": {
                    "mode": "absolute",
                    "steps": [{"color": "blue", "value": None}],
                },
            },
            "overrides": [],
        },
        options={
            "colorMode": "value",
            "graphMode": "none",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "name",
            "wideLayout": True,
        },
        targets=[zabbix_target("A", "MGR *: Status", use_mapping=True)],
    )
)
pid += 1

# Slow ops
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="Slow ops",
        gridPos={"h": 4, "w": 2, "x": 18, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": "green", "value": None},
                        {"color": "red", "value": 1},
                    ],
                },
            },
            "overrides": [],
        },
        options={
            "colorMode": "background",
            "graphMode": "area",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "auto",
        },
        targets=[zabbix_target("A", "Ceph: Slow ops")],
    )
)
pid += 1

# Recovery bandwidth sum
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="Recovery",
        description="Sum of pool recovering bandwidth across all pools.",
        gridPos={"h": 4, "w": 2, "x": 20, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": [{"color": "green", "value": None}],
                },
                "unit": "Bps",
            },
            "overrides": [],
        },
        options={
            "colorMode": "value",
            "graphMode": "area",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "auto",
        },
        targets=[
            zabbix_target(
                "A",
                "Pool *: Recovering bandwidth",
                functions=[fn(AGG, ["$interval", "sum"]), fn(ALIAS, ["Recovering B/s"])],
            )
        ],
    )
)
pid += 1

# Active flags count
flag_items = [
    "Ceph: OSD flag noout",
    "Ceph: OSD flag noscrub",
    "Ceph: OSD flag nodeep-scrub",
    "Ceph: OSD flag norecover",
    "Ceph: OSD flag nobackfill",
    "Ceph: OSD flag norebalance",
]
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="OSD flags active",
        description="Count of cluster-wide OSD flags currently set (non-zero).",
        gridPos={"h": 4, "w": 2, "x": 22, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": "green", "value": None},
                        {"color": "orange", "value": 1},
                    ],
                },
                "unit": "none",
            },
            "overrides": [],
        },
        options={
            "colorMode": "background",
            "graphMode": "none",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "auto",
        },
        transformations=[
            {
                "id": "reduce",
                "options": {"reducers": ["sum"], "includeTimeField": False},
            }
        ],
        targets=[
            zabbix_target(
                chr(65 + i),
                item,
                functions=[fn(AGG, ["$interval", "last"])],
            )
            for i, item in enumerate(flag_items)
        ],
    )
)
pid += 1
y += 4

panels.append(row_panel("Capacity & PG placement", y, pid))
pid += 1
y += 1

# Capacity percent + bar gauge
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="Capacity used",
        gridPos={"h": 5, "w": 4, "x": 0, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "max": 100,
                "min": 0,
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": "green", "value": None},
                        {"color": "yellow", "value": 75},
                        {"color": "red", "value": 90},
                    ],
                },
                "unit": "percent",
            },
            "overrides": [],
        },
        options={
            "colorMode": "background",
            "graphMode": "none",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "auto",
            "wideLayout": True,
        },
        transformations=[
            {
                "id": "calculateField",
                "options": {
                    "alias": "Used %",
                    "binary": {"left": "Used", "operator": "/", "right": "Total"},
                    "mode": "binary",
                    "replaceFields": True,
                },
            },
            {
                "id": "calculateField",
                "options": {
                    "alias": "Used %",
                    "binary": {"left": "Used %", "operator": "*", "right": "100"},
                    "mode": "binary",
                    "replaceFields": True,
                },
            },
        ],
        targets=[
            zabbix_target("A", "Ceph: Cluster used bytes", functions=[fn(AGG, ["$interval", "last"]), fn(ALIAS, ["Used"])]),
            zabbix_target("B", "Ceph: Cluster total bytes", functions=[fn(AGG, ["$interval", "last"]), fn(ALIAS, ["Total"])]),
        ],
    )
)
pid += 1

panels.append(
    ds_panel(
        type="bargauge",
        id=pid,
        title="Cluster capacity",
        description="Used vs free cluster bytes (from mgr Prometheus template).",
        gridPos={"h": 5, "w": 8, "x": 4, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "palette-classic"},
                "unit": "bytes",
            },
            "overrides": [
                {
                    "matcher": {"id": "byName", "options": "Used"},
                    "properties": [{"id": "color", "value": {"fixedColor": "#5794F2", "mode": "fixed"}}],
                },
                {
                    "matcher": {"id": "byName", "options": "Free"},
                    "properties": [{"id": "color", "value": {"fixedColor": "#C4C9D0", "mode": "fixed"}}],
                },
            ],
        },
        options={
            "displayMode": "gradient",
            "minVizHeight": 10,
            "orientation": "horizontal",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "showUnfilled": True,
            "valueMode": "color",
        },
        transformations=[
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
        targets=[
            zabbix_target("A", "Ceph: Cluster used bytes", functions=[fn(AGG, ["$interval", "last"]), fn(ALIAS, ["Used"])]),
            zabbix_target("B", "Ceph: Cluster total bytes", functions=[fn(AGG, ["$interval", "last"]), fn(ALIAS, ["Total"])]),
        ],
    )
)
pid += 1

# PG abnormal stat
pg_abnormal = [
    ("peering", "/Pool .*: PG peering/"),
    ("recovering", "/Pool .*: PG recovering/"),
    ("backfilling", "/Pool .*: PG backfilling/"),
    ("degraded", "/Pool .*: PG degraded/"),
    ("inconsistent", "/Pool .*: PG inconsistent/"),
    ("undersized", "/Pool .*: PG undersized/"),
    ("down", "/Pool .*: PG down/"),
]
panels.append(
    ds_panel(
        type="stat",
        id=pid,
        title="PGs non-clean",
        description="Sum of PGs in non-healthy states (excludes active+clean and scrubbing-only).",
        gridPos={"h": 5, "w": 4, "x": 12, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": "green", "value": None},
                        {"color": "yellow", "value": 1},
                        {"color": "red", "value": 10},
                    ],
                },
                "unit": "none",
            },
            "overrides": [],
        },
        options={
            "colorMode": "background",
            "graphMode": "none",
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "textMode": "auto",
        },
        transformations=[
            {"id": "reduce", "options": {"reducers": ["sum"], "includeTimeField": False}}
        ],
        targets=[pg_sum_target(f"pg{i}", filt, name) for i, (name, filt) in enumerate(pg_abnormal)],
    )
)
pid += 1

# PG states bar chart
pg_states = [
    ("Clean", "/Pool .*: PG (clean)/"),
    ("Active", "/Pool .*: PG active/"),
    ("Peering", "/Pool .*: PG peering/"),
    ("Recovering", "/Pool .*: PG recovering/"),
    ("Backfilling", "/Pool .*: PG backfilling/"),
    ("Degraded", "/Pool .*: PG degraded/"),
    ("Undersized", "/Pool .*: PG undersized/"),
    ("Scrubbing", "/Pool .*: PG scrubbing/"),
    ("Inconsistent", "/Pool .*: PG inconsistent/"),
    ("Stale", "/Pool .*: PG stale/"),
    ("Laggy", "/Pool .*: PG laggy/"),
]
panels.append(
    ds_panel(
        type="barchart",
        id=pid,
        title="PG states (counts)",
        description="Summed PG counts across all pools. Counts only — not comparable to Ceph compound-state percentages.",
        gridPos={"h": 5, "w": 8, "x": 16, "y": y},
        fieldConfig={
            "defaults": {
                "color": {"mode": "palette-classic"},
                "custom": {
                    "axisCenteredZero": False,
                    "axisPlacement": "auto",
                    "fillOpacity": 80,
                    "gradientMode": "none",
                    "hideFrom": {"legend": False, "tooltip": False, "viz": False},
                    "lineWidth": 1,
                    "scaleDistribution": {"type": "linear"},
                    "thresholdsStyle": {"mode": "off"},
                },
                "unit": "short",
            },
            "overrides": [],
        },
        options={
            "barRadius": 0.1,
            "barWidth": 0.8,
            "fullHighlight": False,
            "groupWidth": 0.7,
            "legend": {"calcs": [], "displayMode": "list", "placement": "bottom", "showLegend": False},
            "orientation": "horizontal",
            "showValue": "always",
            "stacking": "none",
            "tooltip": {"mode": "single", "sort": "none"},
            "xTickLabelRotation": 0,
            "xTickLabelSpacing": 0,
        },
        transformations=[
            {"id": "reduce", "options": {"reducers": ["lastNotNull"], "includeTimeField": False}},
            {
                "id": "filterFieldsByValue",
                "options": {"filters": [{"config": {"id": "greater", "options": {"value": 0}}, "fieldName": ""}], "match": "any", "type": "include"},
            },
        ],
        targets=[pg_sum_target(name.replace(" ", ""), filt, name) for name, filt in pg_states],
    )
)
pid += 1
y += 5

# Problems table
panels.append(
    ds_panel(
        type="table",
        id=pid,
        title="Recent cluster problems",
        description="Zabbix problems for the selected Ceph host.",
        gridPos={"h": 6, "w": 24, "x": 0, "y": y},
        fieldConfig={
            "defaults": {
                "custom": {"align": "auto", "cellOptions": {"type": "auto"}, "inspect": False},
            },
            "overrides": [],
        },
        options={
            "cellHeight": "sm",
            "footer": {"countRows": False, "fields": "", "reducer": ["sum"], "show": False},
            "showHeader": True,
        },
        targets=[
            {
                "datasource": deepcopy(DS),
                "group": {"filter": "$hostgroup"},
                "host": {"filter": "$ceph_host"},
                "mode": 5,
                "options": {"limit": 15, "showAcknowledged": True, "sortProblems": "lastchange"},
                "queryType": "5",
                "refId": "A",
                "resultFormat": "table",
            }
        ],
    )
)
pid += 1
y += 6

panels.append(row_panel("OSD detail", y, pid))
pid += 1
y += 1

# OSDs with slow ops (per-OSD table, non-zero only)
panels.append(
    ds_panel(
        type="table",
        id=pid,
        title="OSDs with slow ops",
        description="Per-OSD slow op count from the cluster Prometheus host. Down/out counts are in the stats row above.",
        gridPos={"h": 6, "w": 24, "x": 0, "y": y},
        fieldConfig={"defaults": {}, "overrides": []},
        options={"cellHeight": "sm", "showHeader": True},
        transformations=[
            {"id": "reduce", "options": {"reducers": ["lastNotNull"], "includeTimeField": False}},
            {"id": "seriesToRows", "options": {}},
            {
                "id": "filterByValue",
                "options": {
                    "filters": [
                        {"config": {"id": "greater", "options": {"value": 0}}, "fieldName": "Value"},
                    ],
                    "match": "any",
                    "type": "include",
                },
            },
        ],
        targets=[zabbix_target("A", "/OSD .*: Slow ops/")],
    )
)
pid += 1

dashboard = {
    "annotations": {"list": []},
    "description": "Improved Ceph cluster overview for Zabbix (v2 test dashboard). Split capacity/PG views, fraction OSD/MON stats, portable variables. Does not replace ceph-cluster-overview.json.",
    "editable": True,
    "fiscalYearStartMonth": 0,
    "graphTooltip": 1,
    "links": [
        {
            "asDropdown": False,
            "icon": "external link",
            "includeVars": True,
            "keepTime": True,
            "tags": [],
            "targetBlank": True,
            "title": "Full performance dashboard",
            "tooltip": "Original detailed dashboard with pools, cache tier, latency",
            "type": "link",
            "url": "/d/ceph-zbx-perf-overview-v25",
        }
    ],
    "panels": panels,
    "refresh": "30s",
    "schemaVersion": 39,
    "tags": ["ceph", "zabbix", "overview", "v2"],
    "templating": {
        "list": [
            {
                "current": {},
                "datasource": deepcopy(DS),
                "hide": 0,
                "includeAll": False,
                "label": "Hostgroup",
                "multi": False,
                "name": "hostgroup",
                "options": [],
                "query": "*",
                "refresh": 1,
                "regex": "",
                "skipUrlSync": False,
                "sort": 1,
                "type": "query",
            },
            {
                "current": {},
                "datasource": deepcopy(DS),
                "hide": 0,
                "includeAll": False,
                "label": "Ceph host",
                "multi": False,
                "name": "ceph_host",
                "options": [],
                "query": "$hostgroup.*",
                "refresh": 1,
                "regex": "",
                "skipUrlSync": False,
                "sort": 1,
                "type": "query",
            },
            {
                "current": {"selected": True, "text": "3m", "value": "3m"},
                "hide": 0,
                "includeAll": False,
                "label": "Interval",
                "multi": False,
                "name": "interval",
                "options": [
                    {"selected": False, "text": "1m", "value": "1m"},
                    {"selected": True, "text": "3m", "value": "3m"},
                    {"selected": False, "text": "5m", "value": "5m"},
                    {"selected": False, "text": "15m", "value": "15m"},
                    {"selected": False, "text": "1h", "value": "1h"},
                ],
                "query": "1m,3m,5m,15m,1h",
                "skipUrlSync": False,
                "type": "custom",
            },
            {
                "current": {"selected": True, "text": "$hostgroup/osd", "value": "$hostgroup/osd"},
                "description": "Host group for OSD nodes running cache-tier sender (adjust if your layout differs).",
                "hide": 0,
                "label": "OSD hostgroup",
                "name": "osd_hostgroup",
                "options": [{"selected": True, "text": "$hostgroup/osd", "value": "$hostgroup/osd"}],
                "query": "$hostgroup/osd",
                "skipUrlSync": False,
                "type": "textbox",
            },
        ]
    },
    "time": {"from": "now-6h", "to": "now"},
    "timepicker": {},
    "timezone": "browser",
    "title": "Ceph by Zabbix - Cluster at a glance (v2)",
    "uid": "ceph-zbx-at-a-glance-v2",
    "version": 1,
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
        {"type": "datasource", "id": "alexanderzobnin-zabbix-datasource", "name": "Zabbix", "version": "4.0.0"},
        {"type": "panel", "id": "stat", "name": "Stat", "version": ""},
        {"type": "panel", "id": "bargauge", "name": "Bar gauge", "version": ""},
        {"type": "panel", "id": "barchart", "name": "Bar chart", "version": ""},
        {"type": "panel", "id": "table", "name": "Table", "version": ""},
    ],
}

out = "/home/tough/develop/ceph-zabbix-monitoring/grafana/ceph-cluster-at-a-glance.json"
with open(out, "w") as f:
    json.dump(dashboard, f, indent=2)
    f.write("\n")
print(f"Wrote {out} ({len(panels)} panels)")
