# Ceph monitoring for Zabbix 7.4

Monitor Ceph clusters from **one Zabbix host per cluster** by scraping the mgr **Prometheus endpoint**, with optional **per-OSD cache-tier collection** where Prometheus metrics are not enough.

Author: Alexander Rydzewski · License: [MIT](LICENSE)

---

## Why this project?

### Zabbix agent 2 Ceph integration: direct access, one monitoring host

The official [Zabbix Ceph by agent 2](https://www.zabbix.com/integrations/ceph) integration talks to Ceph **directly** — `ceph` CLI, daemon sockets, and cluster credentials on the machine where the agent runs. That model only works if monitoring logic is **concentrated on a host that has real cluster access** (typically an admin/mgr node, or a dedicated monitoring box with Ceph client config and keys). You cannot meaningfully split “half the checks on OSD1, half on OSD2” without duplicating credentials and cluster coupling everywhere.

This project targets a different constraint: **keep cluster-level monitoring on one Zabbix host**, but reach the mgr **over the network** instead of embedding full Ceph client access in Zabbix agent checks.

### Prometheus mgr scrape + HAProxy: smart distributed access

Each Ceph mgr exposes a Prometheus module on port **9283**. In production, several mgr daemons run on different nodes; any of them can serve `/metrics`, but individual nodes fail during maintenance or outages.

**HAProxy can sit anywhere** that Zabbix (or a Zabbix proxy) can reach — the Zabbix server itself, a proxy host, a small LB VM, or an admin node. What matters is the **access pattern**, not the machine role:

- One **stable URL** for Zabbix (`{$CEPH.PROMETHEUS.URL}`) — not a single mgr IP that breaks when that node is down.
- **Backend pool:** every mgr node’s `:9283`.
- **HTTP health check:** `GET /metrics` and expect `ceph_health_status` in the body.
- Automatic **failover** among mgrs; one frontend can front one cluster, multiple clusters use distinct ports or hostnames.

A common layout binds HAProxy on `127.0.0.1:19283` on the same box as the Zabbix poller so the macro is `http://127.0.0.1:19283/metrics`. Equally valid: HAProxy on a dedicated host and `{$CEPH.PROMETHEUS.URL}` pointing at that service. No Ceph admin key or `ceph` binary is required on the Zabbix side for the Prometheus templates.

Example (sanitized — replace addresses with your mgr nodes):

```haproxy
listen ceph_cluster_a_mgr_prometheus
    bind        127.0.0.1:19283
    mode        http
    option      httpchk GET /metrics
    http-check  expect string ceph_health_status
    default-server inter 5s fall 2 rise 1
    server mgr1 10.0.0.11:9283 check
    server mgr2 10.0.0.12:9283 check
    server mgr3 10.0.0.13:9283 check

listen ceph_cluster_b_mgr_prometheus
    bind        127.0.0.1:19284
    mode        http
    option      httpchk GET /metrics
    http-check  expect string ceph_health_status
    default-server inter 5s fall 2 rise 1
    server mgr1 10.1.0.11:9283 check
    server mgr2 10.1.0.12:9283 check
```

See [docs/installation.md](docs/installation.md) for template linking and macro setup.

### Prometheus is not enough → cache-tier collector

Even with a healthy mgr Prometheus scrape, **cache-tier internals are missing** from Prometheus (promote/flush/evict rates, tier latencies, dirty objects, proxy read/write). Pool-level recovery exists; per-OSD recovery, BlueStore detail, and throttle data are limited or absent.

This repo adds:

| Component | Role |
|-----------|------|
| **`ceph-osd-perf-zabbix`** | Bash collector on **OSD nodes** — reads admin sockets, sends via `zabbix_sender` (no sudo UserParameters) |
| **Cache-tier Zabbix template** | LLD + trapper items for per-OSD cache metrics |
| **Prometheus templates** | Squid (19.x) and Tentacle (20.x) — cluster, pool, PG, OSD latency from mgr `/metrics` |
| **Grafana dashboard** | Ceph by Zabbix + Prometheus + Sender |

Prometheus templates run on the **central Zabbix host** (via HAProxy). The cache-tier collector runs **locally on each OSD node** — the only part that still needs on-node Ceph access, and only for metrics Prometheus cannot provide.

---

## Architecture

```
  mgr :9283 ──┐
  mgr :9283 ──┼──► HAProxy (any reachable host) ──► Zabbix Prometheus templates ──► Grafana
  mgr :9283 ──┘              ▲
                             │ {$CEPH.PROMETHEUS.URL}
                    one Zabbix host per cluster

  OSD admin socket ──► ceph-osd-perf-zabbix ──► zabbix_sender ──► cache-tier template ──► Grafana
        (each OSD node; additive, not a replacement for mgr scrape)
```

Details: [docs/architecture.md](docs/architecture.md)

---

## Quick start

### 1. HAProxy + Prometheus template host

Set up HAProxy (or any HTTP LB with mgr health checks) wherever Zabbix can reach it — see example above. Create a Zabbix host per cluster and set:

| Macro | Example |
|-------|---------|
| `{$CEPH.PROMETHEUS.URL}` | `http://127.0.0.1:19283/metrics` |

Import and link **one** Prometheus template for your Ceph release:

| File | Ceph |
|------|------|
| [zabbix/template_ceph_squid_prometheus.yaml](zabbix/template_ceph_squid_prometheus.yaml) | 19.x Squid |
| [zabbix/template_ceph_tentacle_prometheus.yaml](zabbix/template_ceph_tentacle_prometheus.yaml) | 20.x Tentacle |

### 2. Cache-tier template on OSD nodes

```bash
sudo collector/install.sh
```

Import [zabbix/template_ceph_cache_tier_sender.yaml](zabbix/template_ceph_cache_tier_sender.yaml) and link it to **each OSD node**. Agent `Hostname` must match the Zabbix host name.

### 3. Grafana

Import [grafana/ceph-cluster-overview.json](grafana/ceph-cluster-overview.json) and select datasource `DS_ZABBIX`. Built-in **Zabbix template dashboards** (health, pool/OSD, cache tier) ship in the YAML templates — see [docs/zabbix-dashboards.md](docs/zabbix-dashboards.md). See [docs/grafana.md](docs/grafana.md).

Full guide: [docs/installation.md](docs/installation.md)

---

## Repository layout

```
collector/          ceph-osd-perf-zabbix + install.sh
deploy/systemd/     systemd units and timers
zabbix/             Zabbix 7.4 template exports
grafana/            Ceph by Zabbix + Prometheus + Sender dashboard
screenshots/        Demo dashboard capture (see ceph-cluster-overview-demo.png)
docs/               Installation, architecture, alerting, limitations
```

---

## Cache-tier counter note

Flush and evict rates use **`agent_flush` / `agent_evict`** perf counters. Legacy `tier_flush` / `tier_evict` counters do not report usable data on modern Ceph for this use case. See [docs/known-limitations.md](docs/known-limitations.md).

---

## Requirements

- Zabbix 7.4+
- Ceph 19.2+ (Squid) or 20.2+ (Tentacle) with mgr `prometheus` module enabled
- **Monitoring path:** HTTP reachability to mgr `:9283` (directly or via HAProxy/LB with mgr failover); HAProxy placement is flexible
- **OSD nodes (cache tier only):** `zabbix_sender`, `ceph`, root for admin-socket access
- Grafana + [alexanderzobnin-zabbix-datasource](https://grafana.com/grafana/plugins/alexanderzobnin-zabbix-app/) (optional)

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Contributions welcome, including upstreaming the cache-tier template to [zabbix/community-templates](https://github.com/zabbix/community-templates).

---

## Changelog

See [CHANGELOG.md](CHANGELOG.md).
