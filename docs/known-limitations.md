# Known Limitations

This is a deliberate list of monitoring gaps we identified and chose **not** to close, because closing them would add disproportionate complexity relative to the value gained.

---

## 1. Cache-tier throughput in MiB/s is not reachable from this stack

`ceph osd pool stats` shows real per-pool throughput, including cache-tier activity in bytes/sec:

```
pool ssd-cache id 4
  client io 21 KiB/s rd, 1.5 MiB/s wr, 2 op/s rd, 102 op/s wr
  cache tier io 107 MiB/s flush
```

This cannot be obtained from either current data source:

- **Prometheus mgr module** — no `*_bytes` field for cache-tier activity.
- **OSD perf dump** — exposes promote/flush/evict as **operation counts only** (we use `agent_flush` / `agent_evict` for flush/evict ops). No byte-denominated tiering counter exists in the perf dump.

Reproducing MiB/s would require parsing `ceph osd pool stats` or a second exporter. **Decision: not pursued.**

---

## 2. `ceph_health_detail` has no per-daemon breakdown for most checks

`ceph_health_detail` is cluster-wide. For `BLUESTORE_SLOW_OP_ALERT`, per-daemon Prometheus series only expose unrelated `SLOW_OPS` types. Attribution exists in `ceph health detail` text or OSD logs, not as structured metrics. **Decision: accepted blind spot.**

---

## 3. PG-state donut cannot replicate Ceph's compound-state grouping

Grafana pie charts compute percentages from panel series only. Ceph PGs use compound states (`active+clean+scrubbing`, etc.). Our simplified independent counters may double-count or under-count versus Ceph's own grouping. **Decision: keep simplified approximation; stat panels and triggers remain accurate for alerting.**

---

## 4. Flush/evict counter naming vs documentation elsewhere

Ceph documentation and older references often cite `tier_flush` / `tier_evict`. This stack uses **`agent_flush` / `agent_evict`** because `tier_*` counters do not report usable data on modern Ceph for operational cache-tier monitoring. Zabbix item names still say "Cache flush rate" / "Cache evict rate" — they reflect agent counter semantics.

---

## 5. Cache occupancy percentage

Not a direct perf-dump field. Derive in Grafana (e.g. `tier_dirty` vs pool object counts) or add a calculated Zabbix item if alerting is required.

---

## 6. Raw branch recovery/throttle counters

`recovery_ops`, `recovery_bytes`, and `throttle.fail` are stored as cumulative values. Rates require calculated items or an extra preprocessing hop.
