#!/usr/bin/env python3
"""Add Ceph performance graph prototypes and template dashboards (surgical YAML insert)."""
from __future__ import annotations

import uuid
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
NS = uuid.UUID("6f3c8b2a-9e4d-4c1a-b7e2-8d5f0a3c9e71")


def stable_id(*parts: str) -> str:
    """Deterministic UUID suitable for Zabbix YAML (must be UUIDv4 format)."""
    u = uuid.uuid5(NS, "/".join(parts))
    b = bytearray(u.bytes)
    b[6] = (b[6] & 0x0f) | 0x40
    b[8] = (b[8] & 0x3f) | 0x80
    return uuid.UUID(bytes=bytes(b)).hex


def indent_block(text: str, spaces: int) -> str:
    pad = " " * spaces
    return "\n".join(pad + line if line.strip() else "" for line in text.splitlines())


def graph_proto_block(name: str, host: str, series: list[tuple[str, str]], sid: str) -> str:
    colors = ("1A7C11", "F63100", "2774A4", "FF9830", "8F3BB8")
    host_yaml = f"'{host}'"
    lines = [
        f"            - uuid: {stable_id(sid)}",
        f"              name: '{name}'",
        "              graph_items:",
    ]
    for i, (_, key) in enumerate(series):
        lines.append(f"                - color: {colors[i % len(colors)]}")
        lines.append("                  item:")
        lines.append(f"                    host: {host_yaml}")
        lines.append(f"                    key: '{key}'")
        if i > 0:
            lines.append(f"                  sortorder: '{i}'")
    return "\n".join(lines)


def insert_before(text: str, anchor: str, block: str, *, marker: str) -> str:
    if marker in text:
        return text
    if anchor not in text:
        raise SystemExit(f"Anchor not found for {marker!r}")
    return text.replace(anchor, block + anchor, 1)


def _item_widget(title: str, host: str, key: str, x: int, y: int, w: int, ref: str) -> dict:
    return {
        "type": "item",
        "name": title,
        "x": str(x),
        "y": str(y),
        "width": str(w),
        "height": "3",
        "fields": [
            {"type": "ITEM", "name": "itemid.0", "value": {"host": host, "key": key}},
            {"type": "INTEGER", "name": "show.0", "value": "1"},
            {"type": "INTEGER", "name": "show.1", "value": "2"},
            {"type": "STRING", "name": "reference", "value": ref},
        ],
    }


def _honey(title: str, pattern: str, x: int, y: int, ref: str, binary: bool = True) -> dict:
    fields: list[dict] = [
        {"type": "STRING", "name": "items.0", "value": pattern},
        {"type": "STRING", "name": "primary_label", "value": '{{ITEM.NAME}.regsub(".*: (.*)", \\1)}'},
        {"type": "STRING", "name": "reference", "value": ref},
    ]
    if binary:
        fields += [
            {"type": "STRING", "name": "thresholds.0.threshold", "value": "0"},
            {"type": "STRING", "name": "thresholds.0.color", "value": "FF465C"},
            {"type": "STRING", "name": "thresholds.1.threshold", "value": "1"},
            {"type": "STRING", "name": "thresholds.1.color", "value": "80FF00"},
        ]
    return {
        "type": "honeycomb",
        "name": title,
        "x": str(x),
        "y": str(y),
        "width": "24",
        "height": "6",
        "fields": fields,
    }


def _graph_widget(name: str, host: str, x: int, y: int, w: int, h: int, ref: str) -> dict:
    return {
        "type": "graph",
        "name": name,
        "x": str(x),
        "y": str(y),
        "width": str(w),
        "height": str(h),
        "fields": [
            {"type": "GRAPH", "name": "graphid.0", "value": {"host": host, "name": name}},
            {"type": "STRING", "name": "reference", "value": ref},
        ],
    }


def _gproto_widget(gname: str, host: str, y: int, h: int, cols: int, ref: str) -> dict:
    return {
        "type": "graphprototype",
        "y": str(y),
        "width": "72",
        "height": str(h),
        "fields": [
            {"type": "INTEGER", "name": "columns", "value": str(cols)},
            {"type": "GRAPH_PROTOTYPE", "name": "graphid.0", "value": {"host": host, "name": gname}},
            {"type": "STRING", "name": "reference", "value": ref},
        ],
    }


def prometheus_snippets(host: str, prefix: str) -> dict[str, str]:
    p = prefix
    osd_graphs = "          graph_prototypes:\n" + "\n".join(
        [
            graph_proto_block(
                "OSD {#CEPH_DAEMON}: Apply and commit latency",
                host,
                [
                    ("a", f"{p}.osd.apply_latency_ms[{{#CEPH_DAEMON}}]"),
                    ("b", f"{p}.osd.commit_latency_ms[{{#CEPH_DAEMON}}]"),
                ],
                f"{host}/osd-latency-graph",
            ),
            graph_proto_block(
                "OSD {#CEPH_DAEMON}: Slow ops",
                host,
                [("s", f"{p}.daemon.slow_ops[{{#CEPH_DAEMON}}]")],
                f"{host}/osd-slow-graph",
            ),
        ]
    )

    pool_graphs = "          graph_prototypes:\n" + "\n".join(
        [
            graph_proto_block(
                "Pool {#POOL_NAME}: Bandwidth",
                host,
                [
                    ("r", f"{p}.pool.rd.bytes.rate[{{#POOL_ID}}]"),
                    ("w", f"{p}.pool.wr.bytes.rate[{{#POOL_ID}}]"),
                ],
                f"{host}/pool-bw-graph",
            ),
            graph_proto_block(
                "Pool {#POOL_NAME}: IOPS",
                host,
                [
                    ("r", f"{p}.pool.rd.ops.rate[{{#POOL_ID}}]"),
                    ("w", f"{p}.pool.wr.ops.rate[{{#POOL_ID}}]"),
                ],
                f"{host}/pool-iops-graph",
            ),
            graph_proto_block(
                "Pool {#POOL_NAME}: Percent used",
                host,
                [("pct", f"{p}.pool.percent.used[{{#POOL_ID}}]")],
                f"{host}/pool-pct-graph",
            ),
        ]
    )

    graphs_yaml = indent_block(
        yaml.dump(
            [
                {
                    "uuid": stable_id(f"{host}/cluster-cap-graph"),
                    "name": "Ceph: Cluster capacity",
                    "graph_items": [
                        {
                            "color": "5794F2",
                            "item": {"host": host, "key": f"{p}.cluster.used_bytes"},
                        },
                        {
                            "sortorder": "1",
                            "color": "C4C9D0",
                            "item": {"host": host, "key": f"{p}.cluster.total_bytes"},
                        },
                    ],
                }
            ],
            default_flow_style=False,
            allow_unicode=True,
            sort_keys=False,
        ).rstrip(),
        8,
    )

    dashboards_yaml = indent_block(
        yaml.dump(
            [
                {
                    "uuid": stable_id(f"{host}/dash-health"),
                    "name": "Ceph — Cluster health",
                    "pages": [
                        {
                            "name": "Overview",
                            "widgets": [
                                _item_widget("Health", host, f"{p}.health.status", 0, 0, 12, "CEH01"),
                                _item_widget("Slow ops", host, f"{p}.healthcheck.slow_ops", 12, 0, 12, "CEH02"),
                                _item_widget("Objects degraded", host, f"{p}.objects.degraded", 24, 0, 12, "CEH03"),
                                _item_widget("Objects misplaced", host, f"{p}.objects.misplaced", 36, 0, 12, "CEH04"),
                                _item_widget("Objects unfound", host, f"{p}.objects.unfound", 48, 0, 12, "CEH05"),
                                _item_widget("Cluster used", host, f"{p}.cluster.used_bytes", 0, 3, 18, "CEH06"),
                                _item_widget("Cluster total", host, f"{p}.cluster.total_bytes", 18, 3, 18, "CEH07"),
                                _graph_widget("Ceph: Cluster capacity", host, 36, 3, 36, 5, "CEH08"),
                                _honey("MON quorum", "MON *: In quorum", 0, 8, "CEH09"),
                                _honey("OSD up", "OSD *: Up", 24, 8, "CEH10"),
                                _honey("MGR status", "MGR *: Status", 48, 8, "CEH11", binary=False),
                            ],
                        }
                    ],
                },
                {
                    "uuid": stable_id(f"{host}/dash-pool"),
                    "name": "Ceph — Pool performance",
                    "pages": [
                        {
                            "name": "Pools",
                            "widgets": [
                                _gproto_widget("Pool {#POOL_NAME}: Bandwidth", host, 0, 10, 2, "CEP01"),
                                _gproto_widget("Pool {#POOL_NAME}: IOPS", host, 10, 10, 2, "CEP02"),
                                _gproto_widget("Pool {#POOL_NAME}: Percent used", host, 20, 8, 2, "CEP03"),
                            ],
                        }
                    ],
                },
                {
                    "uuid": stable_id(f"{host}/dash-osd"),
                    "name": "Ceph — OSD performance",
                    "pages": [
                        {
                            "name": "OSDs",
                            "widgets": [
                                _gproto_widget(
                                    "OSD {#CEPH_DAEMON}: Apply and commit latency",
                                    host,
                                    0,
                                    12,
                                    3,
                                    "CEO01",
                                ),
                                _gproto_widget("OSD {#CEPH_DAEMON}: Slow ops", host, 12, 8, 3, "CEO02"),
                            ],
                        }
                    ],
                },
            ],
            default_flow_style=False,
            allow_unicode=True,
            sort_keys=False,
        ).rstrip(),
        8,
    )

    return {
        "osd_graphs": osd_graphs,
        "pool_graphs": pool_graphs,
        "graphs_root": f"  graphs:\n{graphs_yaml}\n",
        "dashboards": f"      dashboards:\n{dashboards_yaml}\n",
        "marker_health": "Ceph — Cluster health",
        "marker_graph": "Ceph: Cluster capacity",
    }


def cache_snippets(host: str) -> dict[str, str]:
    cache_graphs = "          graph_prototypes:\n" + "\n".join(
        [
            graph_proto_block(
                "OSD {#CEPH_DAEMON}: Cache tier ops/s",
                host,
                [
                    ("p", "ceph.cache.local.promote.count[{#OSD_ID}]"),
                    ("f", "ceph.cache.local.flush.count[{#OSD_ID}]"),
                    ("e", "ceph.cache.local.evict.count[{#OSD_ID}]"),
                ],
                f"{host}/cache-ops-graph",
            ),
            graph_proto_block(
                "OSD {#CEPH_DAEMON}: Cache tier latency",
                host,
                [
                    ("r", "ceph.cache.local.read.latency[{#OSD_ID}]"),
                    ("p", "ceph.cache.local.promote.latency[{#OSD_ID}]"),
                    ("f", "ceph.cache.local.flush.latency[{#OSD_ID}]"),
                ],
                f"{host}/cache-lat-graph",
            ),
        ]
    )

    dashboards_yaml = indent_block(
        yaml.dump(
            [
                {
                    "uuid": stable_id(f"{host}/dash-cache"),
                    "name": "Ceph — Cache tier",
                    "pages": [
                        {
                            "name": "Cache tier",
                            "widgets": [
                                _gproto_widget("OSD {#CEPH_DAEMON}: Cache tier ops/s", host, 0, 10, 2, "CEC01"),
                                _gproto_widget("OSD {#CEPH_DAEMON}: Cache tier latency", host, 10, 10, 2, "CEC02"),
                            ],
                        }
                    ],
                }
            ],
            default_flow_style=False,
            allow_unicode=True,
            sort_keys=False,
        ).rstrip(),
        8,
    )

    return {
        "cache_graphs": cache_graphs,
        "dashboards": f"      dashboards:\n{dashboards_yaml}\n",
        "marker": "Ceph — Cache tier",
    }


def apply_prometheus(path: Path, prefix: str) -> None:
    host = yaml.safe_load(path.read_text(encoding="utf-8"))["zabbix_export"]["templates"][0]["template"]
    snip = prometheus_snippets(host, prefix)
    text = path.read_text(encoding="utf-8")
    if snip["marker_health"] in text:
        print(f"Skip {path.name} (already applied)")
        return

    osd_anchor = (
        "          master_item:\n"
        f"            key: {prefix}.prometheus.metrics.1m\n"
        "          preprocessing:\n"
        "            - type: JAVASCRIPT\n"
        "              parameters:\n"
        "                - |\n"
        "                  \n"
        "                  var lines = value.split(/\\r?\\n/);\n"
        "                  var data = [];\n"
        "                  var seen = {};\n"
        "                  function parseLabels(s) {\n"
        "                      var labels = {};\n"
        "                      var re = /([A-Za-z_][A-Za-z0-9_]*)=\"((?:\\\\.|[^\"\\\\])*)\"/g;\n"
        "                      var m;\n"
        "                      while ((m = re.exec(s)) !== null) {\n"
        "                          labels[m[1]] = m[2].replace(/\\\\\"/g, '\"').replace(/\\\\\\\\/g, '\\\\');\n"
        "                      }\n"
        "                      return labels;\n"
        "                  }\n"
        "                  for (var i = 0; i < lines.length; i++) {\n"
        "                      var line = lines[i];\n"
        "                      if (!line || line.charAt(0) === '#') continue;\n"
        "                      var m = line.match(/^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\\{([^}]*)\\})?\\s+[-+]?([0-9]*\\.?[0-9]+|NaN|Inf|-Inf)/);\n"
        "                      if (!m) continue;\n"
        "                      var metric = m[1];\n"
        "                      if (metric !== \"ceph_osd_metadata\") continue;\n"
    )
    text = insert_before(
        text,
        osd_anchor,
        snip["osd_graphs"] + "\n",
        marker="OSD {#CEPH_DAEMON}: Apply and commit latency",
    )

    pool_anchor = (
        "          master_item:\n"
        f"            key: {prefix}.prometheus.metrics.3m\n"
        "          preprocessing:\n"
        "            - type: JAVASCRIPT\n"
        "              parameters:\n"
        "                - |\n"
        "                  \n"
        "                  var lines = value.split(/\\r?\\n/);\n"
        "                  var data = [];\n"
        "                  var seen = {};\n"
        "                  function parseLabels(s) {\n"
        "                      var labels = {};\n"
        "                      var re = /([A-Za-z_][A-Za-z0-9_]*)=\"((?:\\\\.|[^\"\\\\])*)\"/g;\n"
        "                      var m;\n"
        "                      while ((m = re.exec(s)) !== null) {\n"
        "                          labels[m[1]] = m[2].replace(/\\\\\"/g, '\"').replace(/\\\\\\\\/g, '\\\\');\n"
        "                      }\n"
        "                      return labels;\n"
        "                  }\n"
        "                  for (var i = 0; i < lines.length; i++) {\n"
        "                      var line = lines[i];\n"
        "                      if (!line || line.charAt(0) === '#') continue;\n"
        "                      var m = line.match(/^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\\{([^}]*)\\})?\\s+[-+]?([0-9]*\\.?[0-9]+|NaN|Inf|-Inf)/);\n"
        "                      if (!m) continue;\n"
        "                      var metric = m[1];\n"
        "                      if (metric !== \"ceph_pool_metadata\") continue;\n"
    )
    text = insert_before(
        text,
        pool_anchor,
        snip["pool_graphs"] + "\n",
        marker="Pool {#POOL_NAME}: Bandwidth",
    )

    text = insert_before(
        text,
        "      macros:\n        - macro: '{$CEPH.POOL.PUSED.WARN}'\n",
        snip["dashboards"],
        marker=snip["marker_health"],
    )

    if snip["marker_graph"] not in text:
        text = text.rstrip() + "\n" + snip["graphs_root"]

    path.write_text(text, encoding="utf-8")
    print(f"Updated {path.name}")


def apply_cache(path: Path) -> None:
    host = yaml.safe_load(path.read_text(encoding="utf-8"))["zabbix_export"]["templates"][0]["template"]
    snip = cache_snippets(host)
    text = path.read_text(encoding="utf-8")
    if snip["marker"] in text:
        print(f"Skip {path.name} (already applied)")
        return

    anchor = (
        "          master_item:\n"
        "            key: ceph.cache.local.discovery\n"
        "          preprocessing:\n"
        "            - type: JSONPATH\n"
        "              parameters:\n"
        "                - $.data\n"
    )
    text = insert_before(
        text,
        anchor,
        snip["cache_graphs"] + "\n",
        marker="OSD {#CEPH_DAEMON}: Cache tier ops/s",
    )
    text = insert_before(text, "      macros:\n", snip["dashboards"], marker=snip["marker"])
    path.write_text(text, encoding="utf-8")
    print(f"Updated {path.name}")


def main() -> None:
    apply_prometheus(ROOT / "template_ceph_tentacle_prometheus.yaml", "ceph20")
    apply_prometheus(ROOT / "template_ceph_squid_prometheus.yaml", "ceph19")
    apply_cache(ROOT / "template_ceph_cache_tier_sender.yaml")


if __name__ == "__main__":
    main()
