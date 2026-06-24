# Screenshots

Demo and documentation captures for the Grafana dashboard and Zabbix UI.

## Grafana — cluster overview (demo)

![Ceph cluster overview demo](ceph-cluster-overview-demo.png)

**File:** `ceph-cluster-overview-demo.png` — your capture from `screenshots/source/overview-full.png`, saved as PNG (no edits).

**Regenerate** (source is gitignored):

```bash
# screenshots/source/overview-full.png
python3 screenshots/build_demo_overview.py
```

## Optional captures

- `grafana-cache-tier.png` — cache-tier rates and latencies
- `zabbix-latest-data-cache-tier.png` — Latest data filtered by tag `component:cache-tier`
