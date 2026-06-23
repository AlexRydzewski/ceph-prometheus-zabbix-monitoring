# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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

[2.0.1]: https://github.com/your-org/ceph-zabbix-monitoring/releases/tag/v2.0.1
