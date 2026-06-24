# Installation

Requirements:

- **Zabbix** 7.4 or newer
- **Ceph** 19.x (Squid) or 20.x (Tentacle) with mgr Prometheus module enabled
- **OSD nodes:** `ceph`, `zabbix_sender`, root access for systemd
- **Grafana** (optional): [alexanderzobnin-zabbix-datasource](https://grafana.com/grafana/plugins/alexanderzobnin-zabbix-app/) plugin

---

## 1. Import Zabbix templates

In Zabbix: **Data collection → Templates → Import**

Import from `zabbix/`:

| File | Template name | Use on |
|------|---------------|--------|
| `template_ceph_squid_prometheus.yaml` | Template App Ceph Squid by Prometheus endpoint | Host scraping Squid mgr metrics |
| `template_ceph_tentacle_prometheus.yaml` | Template App Ceph Tentacle by Prometheus endpoint | Host scraping Tentacle mgr metrics |
| `template_ceph_cache_tier_sender.yaml` | Template App Ceph Cache Tier per OSD by sender | **Each OSD node** running the collector |

Use one Prometheus template per Ceph major release, not both.

---

## 2. Configure Prometheus template host

Create **one Zabbix host per Ceph cluster**. Zabbix only needs a stable HTTP URL to mgr Prometheus — usually via **HAProxy** (or similar) with every mgr as a backend and failover between them. HAProxy can run on the Zabbix server, a proxy, a dedicated LB host, or elsewhere; co-locating on `127.0.0.1` is common but not required.

Example HAProxy listen block (one per cluster; use a distinct local port per cluster):

```haproxy
listen ceph_mycluster_mgr_prometheus
    bind        127.0.0.1:19283
    mode        http
    option      httpchk GET /metrics
    http-check  expect string ceph_health_status
    default-server inter 5s fall 2 rise 1
    server mgr1 10.0.0.11:9283 check
    server mgr2 10.0.0.12:9283 check
```

Set host macros (template level or host level):

| Macro | Example | Description |
|-------|---------|-------------|
| `{$CEPH.PROMETHEUS.URL}` | `http://127.0.0.1:19283/metrics` | URL Zabbix scrapes (HAProxy frontend or direct mgr) |
| `{$CEPH.POOL.PUSED.WARN}` | `80` | Pool capacity warning threshold (%) |

Direct mgr access (no HAProxy) is fine for lab setups: `http://<mgr-host>:9283/metrics`.

Enable the mgr prometheus module if not already:

```bash
ceph mgr module enable prometheus
ceph config set mgr mgr/prometheus/server_port 9283
```

Link the Squid or Tentacle template to this host.

---

## 3. Install collector on OSD nodes

On **every node that runs Ceph OSDs** (and should report cache-tier metrics):

```bash
git clone https://github.com/your-org/ceph-prometheus-zabbix-monitoring.git
cd ceph-prometheus-zabbix-monitoring
sudo collector/install.sh
```

Optional raw perf branch:

```bash
sudo ENABLE_RAW=1 collector/install.sh
# or: sudo collector/install.sh --enable-raw
```

### Zabbix agent / sender config

The collector reads `/etc/zabbix/zabbix_agent2.conf` or `zabbix_agentd.conf` for Server and Hostname. Ensure:

- `Server` or `ServerActive` points to your Zabbix server/proxy
- `Hostname` matches the Zabbix host name exactly (or omit it — the script falls back to `hostname`)

Verify without sending:

```bash
sudo /usr/local/sbin/ceph-osd-perf-zabbix --dry --show --discovery --perf-pick
```

Send once manually:

```bash
sudo /usr/local/sbin/ceph-osd-perf-zabbix --discovery --perf-pick
```

---

## 4. Link cache-tier template to OSD hosts

For each OSD node:

1. Create a Zabbix host (name must match `Hostname` in agent config).
2. Link **Template App Ceph Cache Tier per OSD by sender**.
3. Wait for discovery (~10 min) or run `--discovery` manually.
4. Confirm items under **Monitoring → Latest data** (filter tag `component:cache-tier`).

### Optional: enable raw branch

1. Enable timer: `sudo systemctl enable --now ceph-osd-perf-zabbix-perf-raw.timer`
2. In Zabbix, enable discovery rule **Ceph raw local OSD discovery** on the template (or host).

---

## 5. Import Grafana dashboard

1. Install the Zabbix Grafana plugin.
2. Configure a Zabbix datasource pointing at your Zabbix API.
3. **Dashboards → Import → Upload** `grafana/ceph-cluster-overview.json`
4. Select your Zabbix datasource when prompted (`DS_ZABBIX`).

Set dashboard variables (hostgroup, host) to match your environment.

See [grafana.md](grafana.md) for panel and variable details.

---

## 6. Zabbix template dashboards

Re-import the Prometheus and cache-tier YAML templates to install built-in dashboards:

- **Ceph — Cluster health**, **Pool performance**, **OSD performance** (on the mgr scrape host)
- **Ceph — Cache tier** (on OSD hosts with the sender template)

Open via **Monitoring → Hosts → \<host\> → Dashboards**. See [zabbix-dashboards.md](zabbix-dashboards.md).

---

## 7. Verify end-to-end

| Check | Expected |
|-------|----------|
| `systemctl list-timers 'ceph-osd-perf-zabbix-*'` | discovery + perf-pick active |
| Latest data: `ceph.cache.local.discovery` | JSON with OSD list |
| Latest data: `ceph.cache.local.promote.count[N]` | Numeric values updating |
| Prometheus template host | `ceph19.prometheus.metrics` or `ceph20.prometheus.metrics` updating |
| Grafana cache-tier row | Non-zero promote/flush rates on active cache OSDs |
| Zabbix host dashboards | Pool/OSD graph prototypes populate after LLD |

---

## Host layout options

**Recommended:**

- One **cluster** host → Prometheus template (single mgr scrape point)
- One **OSD node** host per machine → cache-tier template + collector

You may also scrape Prometheus from multiple mgr standbys; use one primary host for alerting to avoid duplicates.

---

## Uninstall

```bash
sudo systemctl disable --now ceph-osd-perf-zabbix-discovery.timer \
                         ceph-osd-perf-zabbix-perf-pick.timer \
                         ceph-osd-perf-zabbix-perf-raw.timer 2>/dev/null || true
sudo rm -f /usr/local/sbin/ceph-osd-perf-zabbix \
          /etc/systemd/system/ceph-osd-perf-zabbix@.service \
          /etc/systemd/system/ceph-osd-perf-zabbix-*.timer
sudo systemctl daemon-reload
```

Remove templates and hosts from Zabbix manually.
