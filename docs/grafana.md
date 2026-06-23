# Grafana dashboards

**Plugin:** [alexanderzobnin-zabbix-datasource](https://grafana.com/grafana/plugins/alexanderzobnin-zabbix-app/)

The export uses `${DS_ZABBIX}` instead of a site-specific UID so it imports cleanly on any Grafana instance.

---

## Dashboard

| File | Title | Purpose |
|------|-------|---------|
| `grafana/ceph-cluster-overview.json` | Ceph Cluster Overview | Full dashboard: pools, IOPS, latency, cache-tier rows |

---

## Import

1. Configure a Zabbix datasource in Grafana (API URL, user, password).
2. **Dashboards → New → Import → Upload JSON file**
3. Select your Zabbix datasource when prompted for `DS_ZABBIX`.

---

## Dashboard scope

### Ceph Cluster Overview (`ceph-cluster-overview.json`)

Combines:

- **Prometheus template data** — cluster health, MON quorum, OSD up/in, capacity, PG states, pool IOPS/bandwidth, apply/commit latency
- **Cache-tier sender data** — promote/flush/evict rates, dirty objects, tier latencies (from `ceph.cache.local.*` items)

Cache-tier panels explicitly use OSD-local sender metrics, **not** the Prometheus endpoint, because those counters are not exported there.

---

## Variables

Configure after import to match your Zabbix host groups and pool names.

| Variable | Purpose |
|----------|---------|
| Hostgroup | Scope hosts in multi-cluster setups |
| Ceph host | Single cluster / mgr scrape host |
| Pool | Filter pool-level panels |
| Cache Pool | Label for SSD/cache pool (display) |
| Base Pool | Label for backing HDD pool (display) |

---

## Cache-tier row

Panels answer:

- Is write traffic hitting cache vs base pool? (pool bandwidth panels + cache ops)
- Is the cache filling? (dirty objects trend)
- Is flush keeping up with promote? (rates panel)
- Are HDDs slow on flush? (flush latency)

**Note:** Cluster-wide OSD sums are correct for cache-tier counters because only OSDs participating in the cache tier report non-zero `tier_*` / `agent_*` values. The `$cachepool` variable is for labeling, not filtering sender queries.

---

## Known display limitations

See [known-limitations.md](known-limitations.md):

- PG-state pie chart percentages in the overview dashboard are approximate vs Ceph CLI grouping
- Cache-tier byte throughput (MiB/s) is not available — ops/sec and latencies only

---

## Screenshots

Add PNG exports to `screenshots/` for your README or community submission:

- Cluster health row
- Cache-tier rates and latencies (overview)
- Zabbix Latest data filtered by `component:cache-tier`
