# Security

## Reporting vulnerabilities

If you discover a security issue, please report it responsibly:

- Open a **private** security advisory on GitHub, or
- Email the maintainer: rydzewski.al@gmail.com

Do not open public issues for undisclosed security vulnerabilities.

## Scope

This project consists of:

- A root-run bash collector reading local Ceph admin sockets
- Zabbix trapper items (no remote code execution in templates)
- Static YAML/JSON exports

The collector runs as root by design to read `/var/run/ceph/*.asok` without sudo. Deploy only on trusted OSD nodes. It does not listen on network ports.

## Hardening recommendations

- Restrict who can modify `/usr/local/sbin/ceph-osd-perf-zabbix` and systemd units
- Use Zabbix trapper permission controls if exposed via proxy
- Keep Ceph and Zabbix updated
