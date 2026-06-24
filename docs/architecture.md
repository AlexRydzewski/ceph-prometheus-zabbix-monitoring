# Ceph Cache-Tier Monitoring — Architecture

Author: Alexander Rydzewski

This document describes how the monitoring stack fits together. For step-by-step setup, see [installation.md](installation.md).

---

## Problem statement

### Monitoring model

**Zabbix agent 2 Ceph** requires direct cluster access (`ceph`, sockets, keys) on the host running checks — monitoring logic is effectively **single-host**. This stack instead scrapes the mgr **Prometheus HTTP endpoint** from one Zabbix host per cluster, typically via **HAProxy** (or any LB): a stable URL, backends on every mgr `:9283`, health-check `GET /metrics` for `ceph_health_status`. HAProxy can live wherever Zabbix can reach it. See [README.md](../README.md) for the pattern and example config.

The Ceph mgr **Prometheus module** is the primary metrics path, but it does not expose cache-tier internals. On Ceph 19.2 Squid, the Prometheus module exposes only these at OSD granularity:

- `ceph_osd_metadata`, `ceph_osd_weight`, `ceph_osd_up`, `ceph_osd_in`
- `ceph_osd_apply_latency_ms`, `ceph_osd_commit_latency_ms`

Recovery activity is only available at **pool** granularity. There is no per-OSD recovery, op-latency, BlueStore, or throttle data, and **no cache-tier data at all** in Prometheus.

This stack collects cache-tier counters locally per OSD via admin sockets and ships them to Zabbix with `zabbix_sender`, without sudo or UserParameter scripts.

---

## Architecture

```
Ceph OSD admin socket (ceph daemon osd.N perf dump)
        │
        ▼
ceph-osd-perf-zabbix   (bash, runs as root)
        │
        ▼
zabbix_sender          (trapper protocol)
        │
        ▼
Zabbix 7.4             (LLD discovery + trapper/dependent items)
        │
        ▼
Grafana                (cluster overview + cache-tier panels)
```

This runs **alongside** the Prometheus-endpoint templates:

- `Template App Ceph Squid by Prometheus endpoint` (Ceph 19.x)
- `Template App Ceph Tentacle by Prometheus endpoint` (Ceph 20.x)

Those templates cover cluster/pool/PG state, OSD up/in/weight, and apply/commit latency. The cache-tier stack is strictly additive.

---

## Design: pick vs raw

| Path | Scope | Frequency | Mechanism | Duplicates Prometheus? |
|------|-------|-----------|-----------|------------------------|
| **pick** | Cache-tier metrics only (9 keys) | ~15s | Direct trapper send per metric per OSD | No |
| **raw** | Full `perf dump` JSON per OSD | ≥60s | One TEXT item; fields extracted by dependent items | May overlap — optional |

The **pick** path is the operational requirement. The **raw** path is optional and disabled in Zabbix by default.

---

## Collector — `ceph-osd-perf-zabbix`

**Install path:** `/usr/local/sbin/ceph-osd-perf-zabbix`  
**Runs as:** root (reads admin sockets directly)

### OSD discovery

OSDs are discovered by globbing admin sockets:

```
/var/run/ceph/*osd.*.asok
/run/ceph/*osd.*.asok
```

Each OSD yields `{#OSD_ID}`, `{#CEPH_DAEMON}` (e.g. `osd.4`), and `{#ASOK}`.

### Flags

| Flag | Behavior |
|------|----------|
| `-d`, `--discovery` | Send OSD list to **both** discovery keys (recommended for timer) |
| `--discovery-pick` | Cache-tier discovery key only |
| `--discovery-raw` | Raw discovery key only |
| `--perf-pick` | Nine cache-tier metrics per OSD (~15s) |
| `--perf-raw` | Full perf dump JSON per OSD (≥60s) |
| `-a`, `--all` | discovery + perf-raw + perf-pick |
| `--show` / `--dry` | Debug without sending |

### Picked (cache-tier) keys

| Zabbix key | Source perf-dump field | Type |
|------------|------------------------|------|
| `ceph.cache.local.promote.count` | `osd.tier_promote` | counter |
| `ceph.cache.local.flush.count` | `osd.agent_flush` | counter |
| `ceph.cache.local.evict.count` | `osd.agent_evict` | counter |
| `ceph.cache.local.proxy.read.count` | `osd.tier_proxy_read` | counter |
| `ceph.cache.local.proxy.write.count` | `osd.tier_proxy_write` | counter |
| `ceph.cache.local.dirty.objects` | `osd.tier_dirty` | gauge |
| `ceph.cache.local.flush.latency` | `osd.osd_tier_flush_lat.avgtime` | seconds |
| `ceph.cache.local.promote.latency` | `osd.osd_tier_promote_lat.avgtime` | seconds |
| `ceph.cache.local.read.latency` | `osd.osd_tier_r_lat.avgtime` | seconds |

**Flush and evict counters:** the collector reads `agent_flush` and `agent_evict`, not `tier_flush` / `tier_evict`. On modern Ceph, the legacy `tier_*` flush/evict counters do not report the data required for operational cache-tier monitoring; the cache-agent counters do.

Rate metrics use `CHANGE_PER_SECOND` preprocessing in the Zabbix template.

### Raw branch (optional)

Extracted via JSONPath from `ceph.osd.local.perf[{#OSD_ID}]`: op latency, BlueStore latencies, recovery ops/bytes, throttle failures. See the template export for the full list.

---

## Zabbix template — cache tier

**File:** `zabbix/template_ceph_cache_tier_sender.yaml`

- Discovery rule #1 (enabled): cache-tier trapper items, fed by `--perf-pick`
- Discovery rule #2 (disabled): raw perf dump + dependent items, fed by `--perf-raw`
- Nodata triggers on discovery and per-OSD perf-pick

### Enabling the raw branch

1. Run `--perf-raw` on a timer (≥60s) and ensure `--discovery` runs every 10m.
2. Enable **Ceph raw local OSD discovery** in Zabbix.
3. Items appear on the next discovery cycle.

---

## Deployment (systemd)

| Timer | Service instance | Interval |
|-------|------------------|----------|
| `ceph-osd-perf-zabbix-discovery.timer` | `@discovery` | 10 min |
| `ceph-osd-perf-zabbix-perf-pick.timer` | `@perf-pick` | 15 sec |
| `ceph-osd-perf-zabbix-perf-raw.timer` | `@perf-raw` | 60 sec (optional) |

Install with `sudo collector/install.sh` (add `--enable-raw` for the optional timer).

---

## Relationship to official Zabbix Ceph template

[Zabbix Ceph by agent 2](https://www.zabbix.com/integrations/ceph) uses the native msgr2 plugin and **direct Ceph access** on the agent host — checks are tied to cluster credentials and typically run from one admin/monitoring node. This project uses **HTTP scrape of mgr Prometheus** (often fronted by HAProxy for mgr failover) plus an **optional per-OSD sender** only where Prometheus lacks cache-tier data. The two approaches can coexist (e.g. agent 2 on an admin node and Prometheus templates on a Zabbix server) but solve different deployment constraints.

---

## File inventory

| Path | Purpose |
|------|---------|
| `collector/ceph-osd-perf-zabbix` | Collector script |
| `collector/install.sh` | Install script + systemd timers |
| `deploy/systemd/` | Unit and timer files |
| `zabbix/template_ceph_cache_tier_sender.yaml` | Cache-tier template |
| `zabbix/template_ceph_squid_prometheus.yaml` | Squid Prometheus template |
| `zabbix/template_ceph_tentacle_prometheus.yaml` | Tentacle Prometheus template |
| `zabbix/apply_template_dashboards.py` | Graph prototypes + template dashboards (YAML helper) |
| `grafana/ceph-cluster-overview.json` | Grafana dashboard |
| `docs/zabbix-dashboards.md` | Built-in Zabbix template dashboards |
