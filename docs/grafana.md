# Grafana dashboards

**Plugin:** [alexanderzobnin-zabbix-datasource](https://grafana.com/grafana/plugins/alexanderzobnin-zabbix-app/)

The export uses `${DS_ZABBIX}` instead of a site-specific UID so it imports cleanly on any Grafana instance.

---

## Dashboard

| File | Title | Purpose |
|------|-------|---------|
| `grafana/ceph-cluster-overview.json` | Ceph by Zabbix + Prometheus + Sender | Full dashboard: pools, IOPS, latency, cache-tier rows, PG pie |

Preview (anonymized demo capture): [screenshots/ceph-cluster-overview-demo.png](../screenshots/ceph-cluster-overview-demo.png).

Built-in **Zabbix template dashboards** (simpler performance views, no PG pie math): see [zabbix-dashboards.md](zabbix-dashboards.md).

---

## Import

1. Configure a Zabbix datasource in Grafana (API URL, user, password).
2. **Dashboards → New → Import → Upload JSON file**
3. Select your Zabbix datasource when prompted for `DS_ZABBIX`.

To refresh the repo copy from a live Grafana export:

```bash
python3 grafana/sanitize-export.py /path/to/export.json
python3 grafana/refresh-overview.py /path/to/export.json   # sanitize + PG panel + layout
```

`refresh-overview.py` replaces the PG States pie (panel 12) with the subtractive bucket model from `grafana/pg_states_panel.py`, drops the legacy "Recent Cluster Errors" panel, and applies the current overview row layout. Running it with no arguments re-applies the PG panel to the existing repo JSON.

`sanitize-export.py` alone replaces site-specific datasource UIDs with `${DS_ZABBIX}`, clears hostgroup/host defaults, and restores `__inputs` / `__requires`.

---

## Dashboard scope

### Ceph by Zabbix + Prometheus + Sender (`ceph-cluster-overview.json`)

Combines:

- **Prometheus template data** — cluster health, MON quorum, OSD up/in, capacity, PG states, pool IOPS/bandwidth, apply/commit latency, **`ceph_health_detail` active checks**
- **Cache-tier sender data** — promote/flush/evict rates, dirty objects, tier latencies (from `ceph.cache.local.*` items)

Cache-tier panels explicitly use OSD-local sender metrics, **not** the Prometheus endpoint, because those counters are not exported there.

### PG States pie (panel 12)

The overview donut approximates **mutually exclusive** PG buckets from overlapping per-flag Zabbix counters (`Pool *: PG active`, `PG clean`, …). Grafana transforms subtract subset flags (e.g. `scrubbing` = Scrubbing − Deep) and anchor on **PG total** for a catch-all `other` slice.

**Hiding empty data:** a `filterByValue` transform drops slices ≤ 0 or null before display. If you edit the panel, keep that filter — without it, zero-count states still appear as tiny pie slices and distort percentages.

**Percentages** are relative to *visible* slices only. Use the legend **Value** column for counts; compare to `ceph pg stat` on the cluster.

References:

- [Ceph PG states](https://docs.ceph.com/en/latest/rados/operations/pg-states/) — official compound-state semantics
- [Ceph mgr Prometheus](https://docs.ceph.com/en/latest/mgr/prometheus/) — metric source for template items
- `grafana/pg_states_panel.py` — panel builder (shared with `test/grafana/pg-states-pie-test.json`)
- `docs/known-limitations.md` §3 — why this cannot match Ceph CLI grouping exactly

---

## Variables

Configure after import to match your Zabbix host groups and pool names.

| Variable | Purpose |
|----------|---------|
| Hostgroup | Scope hosts in multi-cluster setups |
| Host | Single cluster / mgr scrape host |
| Interval | Aggregation interval for Zabbix query functions |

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

- PG-state pie uses subtractive buckets + zero filter; percentages are approximate vs Ceph CLI grouping
- Cache-tier byte throughput (MiB/s) is not available — ops/sec and latencies only

---

## Screenshots

Add PNG exports to `screenshots/` for your README or community submission:

- Cluster health row
- Cache-tier rates and latencies (overview)
- Zabbix Latest data filtered by `component:cache-tier`
