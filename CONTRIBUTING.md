# Contributing

Thank you for contributing to ceph-prometheus-zabbix-monitoring.

## How to contribute

1. Fork the repository and create a feature branch.
2. Make focused changes; match existing bash and YAML style.
3. Run local checks:
   ```bash
   bash -n collector/ceph-osd-perf-zabbix
   shellcheck collector/ceph-osd-perf-zabbix collector/install.sh  # if installed
   ```
4. Update [CHANGELOG.md](CHANGELOG.md) for user-visible changes.
5. Open a pull request with a clear description and test notes.

## Reporting issues

Include:

- Ceph version (`ceph version`)
- Zabbix version
- Collector output: `sudo ceph-osd-perf-zabbix --dry --show --all`
- Relevant systemd timer status

## Zabbix community templates

If submitting to [zabbix/community-templates](https://github.com/zabbix/community-templates):

- Use MIT license only
- Place under `Storage_Devices/Ceph/` with a `7.4/` version folder
- Include complete setup in README (no private links)
- Bundle `ceph-osd-perf-zabbix` under `files/`

## Code of conduct

Be respectful and constructive in issues and pull requests.
