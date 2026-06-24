# Alerting

This stack ships triggers on the **Prometheus templates** (cluster health, OSD down, pool capacity, etc.) and **nodata triggers** on the cache-tier template. Tune macros and severities for your environment.

---

## Cache-tier template (`template_ceph_cache_tier_sender.yaml`)

### Built-in triggers

| Trigger | Condition | Default severity |
|---------|-----------|------------------|
| Ceph cache-tier: no OSD discovery data | No data on `ceph.cache.local.discovery` for `{$CEPH.CACHE.DISCOVERY.NODATA}` | Warning |
| OSD {#CEPH_DAEMON}: no raw perf dump data | No data on `ceph.osd.local.perf[{#OSD_ID}]` for `{$CEPH.CACHE.RAW.NODATA}` (raw LLD enabled) | Warning |

### Macros

| Macro | Default | Purpose |
|-------|---------|---------|
| `{$CEPH.CACHE.DISCOVERY.NODATA}` | `15m` | Discovery heartbeat timeout |
| `{$CEPH.CACHE.RAW.NODATA}` | `10m` | Per-OSD raw perf-dump timeout (raw branch only) |

### Runbook: discovery nodata

1. On the OSD host: `systemctl status ceph-osd-perf-zabbix-discovery.timer`
2. Run: `sudo /usr/local/sbin/ceph-osd-perf-zabbix --show --discovery`
3. Check `zabbix_sender` reachability and `Hostname` in agent config vs Zabbix host name
4. Confirm template is linked and trapper items exist

### Runbook: per-OSD raw nodata

1. Confirm raw LLD rule is enabled in Zabbix
2. Check perf-raw timer: `systemctl status ceph-osd-perf-zabbix-perf-raw.timer`
3. Manual send: `sudo /usr/local/sbin/ceph-osd-perf-zabbix --perf-raw --show`

### Optional alerts to add

Consider host- or template-level triggers for your SLOs:

- Sustained high `ceph.cache.local.flush.latency` (HDD bottleneck)
- Rising `ceph.cache.local.dirty.objects` with flat flush rate (cache not keeping up)
- High evict rate with low promote rate (thrashing)

These are not included by default because thresholds vary widely by pool size and workload.

---

## Prometheus templates (Squid / Tentacle)

Both templates include triggers for:

- Cluster health WARN/ERR
- **Per-check `ceph_health_detail` items** (LLD from Prometheus scrape; fires when value `=1`)
- OSD down / out
- MON quorum loss
- Degraded / misplaced / unfound objects
- Pool capacity (`{$CEPH.POOL.PUSED.WARN}`)
- Slow ops, scrub flags, Prometheus scrape nodata (6s, 1m, and 3m master items)

Review imported triggers under **Alerts** after template import and adjust priorities for your on-call policy.

---

## Alert routing

Tag-based routing works out of the box:

- `component:cache-tier` — cache-tier items
- `component:discovery` — discovery heartbeat
- `osd:osd.N` — per-OSD scope
- `class:storage`, `target:ceph` / `target:ceph-cache-tier` — template level

Configure Zabbix media types and actions to route by tag or host group.
