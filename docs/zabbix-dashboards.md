# Zabbix template dashboards

Built-in **template dashboards** ship with the Ceph Zabbix templates. They mirror the Grafana performance views but use **direct item/graph wiring only** — no subtractive PG math or transform chains.

Regenerate after editing dashboard logic:

```bash
python3 zabbix/apply_template_dashboards.py
```

---

## Where to open them

After importing templates and linking them to hosts:

**Monitoring → Hosts → \<ceph mgr host\> → Dashboards**

- Prometheus template dashboards appear on the mgr scrape host.
- Cache-tier dashboard appears on each OSD host with the sender template linked.

---

## Dashboards (Prometheus templates — Tentacle & Squid)

| Dashboard | Content |
|-----------|---------|
| **Ceph — Cluster health** | Health status, slow ops, degraded/misplaced/unfound objects, cluster used/total bytes, capacity graph, MON/OSD/MGR honeycombs |
| **Ceph — Pool performance** | Per-pool bandwidth, IOPS, and percent-used graph prototypes |
| **Ceph — OSD performance** | Per-OSD apply/commit latency and slow-ops graph prototypes |

**Not included** (use Grafana `grafana/ceph-cluster-overview.json` instead):

- PG states pie / exclusive buckets
- Pool capacity pivot table
- Cluster-wide cache-tier sums

References: [Ceph PG states](https://docs.ceph.com/en/latest/rados/operations/pg-states/), [mgr Prometheus](https://docs.ceph.com/en/latest/mgr/prometheus/).

---

## Dashboard (cache-tier sender template)

| Dashboard | Content |
|-----------|---------|
| **Ceph — Cache tier** | Per-OSD promote/flush/evict rates and read/promote/flush latencies |

Only OSDs reporting sender metrics show data (same as Grafana cache-tier rows).

---

## Graph prototypes added

| LLD rule | Graph prototypes |
|----------|------------------|
| Pool discovery | Bandwidth, IOPS, Percent used |
| OSD discovery | Apply & commit latency, Slow ops |
| Cache-tier OSD discovery | Cache tier ops/s, Cache tier latency |

Template-level graph **Ceph: Cluster capacity** (used + total bytes) is exported at `zabbix_export.graphs` root (Zabbix 7.4 schema), not inside the template object. Template-level triggers likewise live under `zabbix_export.triggers`.

`apply_template_dashboards.py` generates deterministic **UUIDv4** IDs (Zabbix rejects UUIDv5). After editing that script, re-run it only on a clean template export — it skips files that already contain the dashboard markers.
