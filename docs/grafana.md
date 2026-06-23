# Grafana dashboards

**Plugin:** [alexanderzobnin-zabbix-datasource](https://grafana.com/grafana/plugins/alexanderzobnin-zabbix-app/)

Both exports use `${DS_ZABBIX}` instead of a site-specific UID so they import cleanly on any Grafana instance.

---

## Dashboards

| File | Title | Purpose |
|------|-------|---------|
| `grafana/ceph-cluster-overview.json` | Ceph - Cluster Overview | Full dashboard: pools, IOPS, latency, cache-tier rows |
| `grafana/ceph-cluster-at-a-glance.json` | Ceph by Zabbix - Cluster at a glance (v2) | **Test dashboard** — health, capacity, PG counts, problems; no pool/cache detail |

The v2 dashboard links to the original (`/d/ceph-zbx-perf-overview-v25`). It does **not** replace the overview JSON — import and test it separately first.

**Regenerate v2:** `python3 grafana/build-at-a-glance-dashboard.py`

---

## Import

1. Configure a Zabbix datasource in Grafana (API URL, user, password).
2. **Dashboards → New → Import → Upload JSON file**
3. Select your Zabbix datasource when prompted for `DS_ZABBIX`.

---

## Dashboard scope

### Cluster overview (`ceph-cluster-overview.json`)

Combines:

- **Prometheus template data** — cluster health, MON quorum, OSD up/in, capacity, PG states, pool IOPS/bandwidth, apply/commit latency
- **Cache-tier sender data** — promote/flush/evict rates, dirty objects, tier latencies (from `ceph.cache.local.*` items)

Cache-tier panels explicitly use OSD-local sender metrics, **not** the Prometheus endpoint, because those counters are not exported there.

### Cluster at a glance v2 (`ceph-cluster-at-a-glance.json`)

Focused on operational status:

- Cluster health, OSD up/in/down/out, MON quorum, active MGR, slow ops, recovery bandwidth, OSD flags
- Capacity used % and used/free bar gauge
- PG non-clean count and PG state bar chart (counts only — no mixed pie)
- Zabbix problems table
- Table of OSDs with slow ops > 0

Does **not** include pool IOPS, cache-tier, or latency panels — use the full overview for those.

---

## Variables

Configure after import to match your Zabbix host groups and pool names.

### Overview dashboard

| Variable | Purpose |
|----------|---------|
| Hostgroup | Scope hosts in multi-cluster setups |
| Host | Single cluster / mgr scrape host |
| Pool | Filter pool-level panels |
| Cache Pool | Label for SSD/cache pool (display) |
| Base Pool | Label for backing HDD pool (display) |

### At-a-glance v2

| Variable | Purpose |
|----------|---------|
| Hostgroup | Zabbix host group for the cluster |
| Ceph host | Host with mgr Prometheus template (cluster metrics) |
| Interval | Aggregation interval for Zabbix functions |
| OSD hostgroup | Textbox default `$hostgroup/osd` — reserved for future cache-tier panels; adjust if your layout differs |

No site-specific defaults — pick hostgroup and ceph host after import.

---

## Cache-tier row (overview only)

Panels answer:

- Is write traffic hitting cache vs base pool? (pool bandwidth panels + cache ops)
- Is the cache filling? (dirty objects trend)
- Is flush keeping up with promote? (rates panel)
- Are HDDs slow on flush? (flush latency)

**Note:** Cluster-wide OSD sums are correct for cache-tier counters because only OSDs participating in the cache tier report non-zero `tier_*` / `agent_*` values. The `$cachepool` variable is for labeling, not filtering sender queries.

---

## Known display limitations

See [known-limitations.md](known-limitations.md):

- PG-state pie chart percentages in the **overview** dashboard are approximate vs Ceph CLI grouping
- Cache-tier byte throughput (MiB/s) is not available — ops/sec and latencies only
- v2 PG bar chart shows summed counts per state, not compound-state percentages

---

## Screenshots

Add PNG exports to `screenshots/` for your README or community submission:

- Cluster health row
- Cache-tier rates and latencies (overview)
- At-a-glance v2 capacity / PG row
- Zabbix Latest data filtered by `component:cache-tier`
