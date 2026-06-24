# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Fixed

- Zabbix 7.4 YAML import: move template-level `graphs` and `triggers` to `zabbix_export` root; correct truncated trigger UUIDs; use UUIDv4 for generated dashboard/graph IDs.

### Changed

- Repository renamed from `ceph-zabbix-monitoring` to `ceph-prometheus-zabbix-monitoring`.
- Grafana dashboard **Ceph by Zabbix + Prometheus + Sender** (v1.0): wider Slow Ops panel, PG state color fixes, removed stray empty query, updated descriptions.
- Grafana dashboard v1.0: refreshed overview row layout, removed legacy errors panel, PG States pie rebuilt with subtractive exclusive buckets + zero/null filter (`grafana/pg_states_panel.py`). Zabbix template and docs updated with Ceph PG/Prometheus reference links. Title reflects Zabbix + mgr Prometheus + OSD sender data sources.

### Added

- `grafana/pg_states_panel.py` and `grafana/refresh-overview.py` for portable PG panel + export merge.
- `test/grafana/pg-states-pie-test.json` — standalone PG pie validation dashboard.
- Zabbix template dashboards (health, pool/OSD performance, cache tier) with graph prototypes; see `docs/zabbix-dashboards.md` and `zabbix/apply_template_dashboards.py`.

### Removed

- At-a-glance Grafana dashboard and `grafana/build-at-a-glance-dashboard.py` generator.

## [2.0.1] - 2025-06-22

### Added

- Repository structure with Zabbix 7.4 templates, Grafana dashboard, collector, and systemd units.
- `collector/install.sh` for local deployment.
- Documentation: installation, architecture, alerting, Grafana import, known limitations.
- Nodata triggers on cache-tier template (discovery + per-OSD perf-pick).
- CI workflow: bash syntax check and shellcheck.

### Changed

- Flush/evict metrics use `agent_flush` / `agent_evict` perf counters (documented; `tier_*` counters do not report usable data on modern Ceph).
- Grafana dashboard datasource UID templated as `${DS_ZABBIX}` for portable import.
- Discovery timer uses `--discovery` (feeds both LLD keys).

### Notes

- Cache-tier collector complements Prometheus-endpoint templates for Squid (19.x) and Tentacle (20.x).

[2.0.1]: https://github.com/your-org/ceph-prometheus-zabbix-monitoring/releases/tag/v2.0.1
