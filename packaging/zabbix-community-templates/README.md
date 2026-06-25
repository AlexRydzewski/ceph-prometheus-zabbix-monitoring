# Zabbix community-templates submission package

Ready-to-copy layout for a pull request to [zabbix/community-templates](https://github.com/zabbix/community-templates).

## Contents

```
Storage_Devices/Ceph/
├── template_ceph_squid_by_prometheus/7.4/
├── template_ceph_tentacle_by_prometheus/7.4/
└── template_ceph_cache_tier_sender/7.4/
    └── files/          # collector + systemd units + install.sh
```

Each `7.4/` folder has one YAML export and a self-contained `README.md` per [community template guidelines](https://www.zabbix.com/documentation/guidelines/en/thosts/community_templates).

## Submit a PR

1. Fork https://github.com/zabbix/community-templates
2. Clone your fork and create a branch:

   ```bash
   git clone https://github.com/<you>/community-templates.git
   cd community-templates
   git checkout -b add-ceph-prometheus-templates
   ```

3. Copy this tree into the repo:

   ```bash
   cp -a /path/to/ceph-prometheus-zabbix-monitoring/packaging/zabbix-community-templates/Storage_Devices/Ceph \
         Storage_Devices/
   ```

4. Validate YAML imports on a **fresh Zabbix 7.4** instance (all three templates).
5. Commit and push:

   ```bash
   git add Storage_Devices/Ceph/
   git commit -m "Add Ceph mgr Prometheus and cache-tier sender templates for Zabbix 7.4"
   git push -u origin add-ceph-prometheus-templates
   ```

6. Open a PR against `zabbix/community-templates:main`.

### Suggested PR body

**Summary**

- Add three MIT-licensed Ceph templates for Zabbix 7.4
- Squid (19.x) and Tentacle (20.x) templates scrape mgr Prometheus over HTTP — one Zabbix host per cluster
- Cache-tier sender template complements Prometheus with per-OSD trapper metrics; collector bundled under `files/`

**Test plan**

- [ ] Import all three YAML files on Zabbix 7.4 without errors
- [ ] Link Squid or Tentacle template to a cluster host; set `{$CEPH.PROMETHEUS.URL}`; confirm master items update
- [ ] Install `files/install.sh` on an OSD node; link cache-tier template; confirm discovery and perf-pick items
- [ ] Open built-in template dashboards on mgr and OSD hosts

## Regenerate from source repo

When templates change in the main project, refresh this package:

```bash
# from repo root — re-run packaging (manual copy + README review)
cp zabbix/template_ceph_squid_prometheus.yaml \
   packaging/zabbix-community-templates/Storage_Devices/Ceph/template_ceph_squid_by_prometheus/7.4/template_ceph_squid_by_prometheus.yaml
cp zabbix/template_ceph_tentacle_prometheus.yaml \
   packaging/zabbix-community-templates/Storage_Devices/Ceph/template_ceph_tentacle_by_prometheus/7.4/template_ceph_tentacle_by_prometheus.yaml
cp zabbix/template_ceph_cache_tier_sender.yaml \
   packaging/zabbix-community-templates/Storage_Devices/Ceph/template_ceph_cache_tier_sender/7.4/template_ceph_cache_tier_sender.yaml
cp collector/ceph-osd-perf-zabbix deploy/systemd/* \
   packaging/zabbix-community-templates/Storage_Devices/Ceph/template_ceph_cache_tier_sender/7.4/files/
```

Then re-apply description sanitization in the packaged YAML files (replace internal `docs/` / `grafana/` paths with public GitHub URLs).

## Source project

https://github.com/AlexRydzewski/ceph-prometheus-zabbix-monitoring
