# PG States Pie — Grafana test template

**Not part of the production dashboard.** Import only for validating exclusive PG-state math.

## File

- `pg-states-pie-test.json` — single-panel dashboard
- `build-pg-states-pie-test.py` — regenerates the JSON (imports `grafana/pg_states_panel.py`)

## Import

1. Grafana → **Dashboards → New → Import**
2. Upload `pg-states-pie-test.json`
3. Select Zabbix datasource (`DS_ZABBIX`)
4. Set **Hostgroup** and **Ceph host** (mgr Prometheus scrape host)

## Calculation order

1. **Reduce + concatenate** — one row of last values per PG flag (`ceph_pg_*` via Zabbix)
2. **Subset splits** (subtract smaller flag from larger):
   - `scrubbing` = Scrubbing − Deep
   - `snaptrim` / `snaptrim_wait` — busy vs queued
   - `degraded` = Degraded − Recovering
   - `undersized` = Undersized − Degraded
   - `backfill_wait` = Backfill wait − Backfilling
   - `remapped` = Remapped − Backfill wait
3. **Transit** — sum(Peering, Incomplete, Creating, Down)
4. **active+clean** — Clean minus remapped/backfill/scrub/snaptrim/recovery/degraded chain
5. **other** — PG total − sum(assigned buckets)
6. **Filter** — drop ≤ 0 and null
7. **Organize by name** — only final slice labels (ceph pg stat style)

## Validate

On the Ceph host:

```bash
ceph pg stat
ceph pg dump pgs_brief | cut -d' ' -f3 | sort | uniq -c | sort -rn
```

Slice values should be in the same ballpark as compound groups (not bit-identical — see `docs/known-limitations.md` §3).

## Regenerate

```bash
python3 test/grafana/build-pg-states-pie-test.py
```
