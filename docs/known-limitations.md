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

Grafana pie charts compute percentages from **visible panel series only**. Ceph PGs use compound states (`active+clean+scrubbing`, etc.) while Zabbix exposes **overlapping per-flag counters** (`ceph_pg_active`, `ceph_pg_clean`, …) that are not mutually exclusive.

The overview dashboard (`grafana/ceph-cluster-overview.json`, panel 12) approximates exclusive buckets via subtractive transforms (e.g. light scrub = Scrubbing − Deep, degraded-only = Degraded − Recovering) anchored on **PG total**, then hides zero/null slices with `filterByValue` so empty states do not appear in the chart. Slice names follow ceph pg stat style (`active+clean`, `active+remapped+backfill_wait`, …) but will not match CLI output bit-for-bit.

**Decision:** keep this approximation for at-a-glance ops visibility; use `ceph pg stat` / `ceph pg dump` for authoritative grouping. Stat panels and Zabbix triggers on individual flags remain accurate for alerting.

References: [Ceph PG states](https://docs.ceph.com/en/latest/rados/operations/pg-states/), `grafana/pg_states_panel.py`, `test/grafana/pg-states-pie-test.json`.

---

## 4. Flush/evict counter naming vs documentation elsewhere

Ceph documentation and older references often cite `tier_flush` / `tier_evict`. This stack uses **`agent_flush` / `agent_evict`** because `tier_*` counters do not report usable data on modern Ceph for operational cache-tier monitoring. Zabbix item names still say "Cache flush rate" / "Cache evict rate" — they reflect agent counter semantics.

---

## 5. Cache occupancy percentage

Not a direct perf-dump field. Derive in Grafana (e.g. `tier_dirty` vs pool object counts) or add a calculated Zabbix item if alerting is required.

---

## 6. Raw branch recovery/throttle counters

`recovery_ops`, `recovery_bytes`, and `throttle.fail` are stored as cumulative values. Rates require calculated items or an extra preprocessing hop.

---

## 7. Grafana Stat panel cannot hide or shrink individual zero/null tiles

This one isn't a Ceph/Zabbix data gap — it's a genuine, documented gap in
Grafana's **Stat** panel itself, not a deliberate design constraint we're
working around. Worth tracking separately from the rest of this list, since
it could be revisited for free if Grafana ever closes it.

What we wanted: in the Flags strip (`nobackfill`, `noout`, `noscrub`, etc.),
make tiles that are `0`/null render small and muted, or disappear entirely,
while active (`1`) flags stay normal-sized and prominent.

What's actually possible today:

- **Per-tile font size: not supported, at any layer.** Stat panel text size
  is auto-calculated from tile width/height only — there is no field
  override, value mapping, or panel option that sets font size per value
  or per field. This is a known, still-open Grafana issue
  (`grafana/grafana#23305`, filed 2020) and confirmed by multiple Grafana
  community threads — not something we're missing in configuration.
- **Per-tile visibility (hiding a tile when its value is filtered out):
  not supported either.** We tried query-level functions
  (`removeBelowValue` + `skipEmptyValues`), and a full Grafana transform
  chain (Reduce → Series to rows → Filter by value, with per-field
  conditions). Both approaches successfully removed the underlying *data*
  for a zero-valued flag, but the Stat panel still rendered an empty
  placeholder tile (`-`) for it regardless. The tile is tied to the
  field/series existing at all, not to whether it currently has a value —
  filtering values doesn't remove the tile.
- **What does work:** per-value *color* via Value mappings (grey for
  0/null, vivid for 1) — color is the one truly per-value lever Stat
  exposes via mappings/thresholds. Background color mode reads slightly
  stronger than text-color mode for this kind of "fade out the
  unimportant ones" effect.

**Decision:** stay on Stat panel for now, rely on color contrast only
(no font-size or hide-when-zero behavior). If a true "only show active
flags" or "shrink the zero ones" requirement becomes important enough to
prioritize, the fix is switching this panel to **Table** or **Bar gauge**
instead of Stat — both genuinely drop filtered-out rows rather than
leaving an empty placeholder, since they render rows as actual elements
rather than one-tile-per-field-always.

**Worth revisiting if/when Grafana ships:** a per-field font-size override
for Stat (tracked upstream in `grafana/grafana#23305`), or a "hide field if
no value" panel option. Neither exists as of the Grafana version in
current use (12.1.1) at the time of writing.