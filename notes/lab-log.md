
## 2026-12-28 — `hybrid-linux-deploys` (Podman Parity, Permissions, Caddy mTLS)
- **Host:** Linux Mint (`aditya-Latitude-7480`)
- **Stack:** Caddy (mTLS `:8443`), Go API (`job-api-podman` `:8081`), C++ worker (`job-worker-podman` / `worker-podman-1`), host Postgres (`jobs`), host Redis (`192.168.1.6:6379`, stream `jobs:stream`, group `workers`), blobs in `/var/lib/jobs/blobs`.
- **Rootless Podman write fix:**
  - Updated `/var/lib/jobs/blobs` permissions (`chgrp aditya` + `chmod 775` -> `drwxrwxr-x jobs aditya`).
  - Discovered `job-worker-podman` ran as `uid=999(appuser)`, which mapped to a subordinate UID lacking group write access.
  - Added `user: "0:0"` to `job-worker` in `podman/compose.yml` so writes map directly to `aditya:aditya` on the host.
  - Verified `.result.txt` creation (`e2983635-179d-44ac-973f-f0e04838bf1d.result.txt`, owned by `aditya:aditya`).
- **Lifecycle & recovery:**
  - Confirmed `SIGTERM` graceful shutdown (`shutdown signal received, job-worker (worker-podman-1) stopped cleanly`) and `SIGKILL` hard exit (`137`).
  - Confirmed `POST /jobs` requires `{"type":"echo","payload":"..."}` and Redis PEL drains cleanly (`XPENDING jobs:stream workers` = `0`).
- **Port `:8081` conflict fix:**
  - Identified `objstore` container respawning on `127.0.0.1:8081` via Podman Quadlet (`~/.config/containers/systemd/objstore.container`).
  - Stopped `objstore.service`, renamed `objstore.container` to `objstore.container.disabled`, and ran `systemctl --user daemon-reload`.
- **Caddy mTLS verification:**
  - Updated `/etc/caddy/Caddyfile` line 14 from `reverse_proxy 127.0.0.1:8080` to `reverse_proxy 127.0.0.1:8081` (backup at `/etc/caddy/Caddyfile.pre-podman`).
  - Started Caddy on `https://localhost:8443` and verified end-to-end mTLS using `~/hybrid-linux-deploys/certs/{ca.crt,client.crt,client.key}`.
- **Status:** Lab closed and verified end-to-end.

## 2026-12-29 — Stack 01: Go + PostgreSQL + Nginx (Day 1 Local Complete)
- **Repo Split:** Go source/build in `~/hybrid-linux-builds/stacks/01-go-pg-nginx/app/`; systemd units, Nginx mTLS config, and gitignored certs in `~/hybrid-linux-deploys/stacks/01-go-pg-nginx/`.
- **Blocker Resolved:** `hybrid-api.service` crashed with `bind: address already in use` on `127.0.0.1:8080` due to leftover enabled system unit `/etc/systemd/system/objstore.service` (PID 1470). Disabled, removed unit/binary, reloaded systemd, and cleared restart counter.
- **Verified:**
  - cgroups v2: `memory.max` = `134217728` (128M), `cpu.max` = `50000 100000` (50% quota).
  - mTLS end-to-end: `curl` with client cert to `https://127.0.0.1:8443/` returned `hybrid-api host-native response`.
- **Next:** Run remaining signal/hardening checks if desired, then scaffold Day 2 AWS 3-node fleet (Pulumi infra + Ansible OS/systemd config, end with `pulumi destroy`).

## 2026-12-29 — Stack 01: Go + PostgreSQL + Nginx (Day 1 Local Wrap)
- **Repo Split:** Go source/build in `~/hybrid-linux-builds/stacks/01-go-pg-nginx/app/`; systemd units, Nginx mTLS config, and gitignored certs in `~/hybrid-linux-deploys/stacks/01-go-pg-nginx/`.
- **Resolved:** Removed leftover enabled system unit `/etc/systemd/system/objstore.service` (PID 1470) holding `127.0.0.1:8080`. Reset `hybrid-api` restart counter and brought it up cleanly.
- **Verified:**
  - cgroups v2: `memory.max` = `134217728` (128M), `cpu.max` = `50000 100000` (50% quota).
  - mTLS end-to-end: `curl` with client cert to `https://127.0.0.1:8443/` returned `hybrid-api host-native response`.
  - PostgreSQL: `OOMScoreAdjust=0` (default on wrapper/host); queued `-900` drop-in on the instance unit for Day 2.
- **Next (Day 2):** Scaffold 3-node AWS fleet with Pulumi (VPC, subnets, SGs, EC2) + Ansible (OS, systemd, Nginx mTLS, Go API, PostgreSQL with `OOMScoreAdjust=-900`), ending with `pulumi destroy`.

## 2026-12-30 — Stack 01: Go + PostgreSQL + Nginx (Day 2 Multi-Node GCP Complete)
- **Pivot:** AWS EC2 blocked by Organizations SCP (`p-4e0x7xrp` denying `ec2:*` on member account `476603351776`). Pivoted Day 2 to **GCP** (`host-native-deploy`, `asia-south1-a`, 3x Ubuntu 24.04 `e2-micro` nodes).
- **Provisioning:** Pulumi created VPC (`s01-vpc`), subnet (`10.10.1.0/24`), least-privilege tier-to-tier firewall rules (`:8443` edge, `:8080` edge→app, `:5432` app→db), and 3 VMs with SSH key metadata.
- **Configuration:** Ansible `site.yml` ran cleanly across `node1-edge` (`ok=10`), `node2-app` (`ok=6`), and `node3-db` (`ok=4`, idempotent).
- **Verified:** End-to-end mTLS via `curl --resolve localhost:8443:${EDGE_PUB}` returned `hybrid-api host-native response` from `node2-app` through `node1-edge`.
- **Teardown:** Ran `pulumi destroy --yes`.

### Day 2 — Multi-Node GCP Deploy & Verify (2027-01-01)
- **Cloud / Region / Zone:** GCP `host-native-deploy` (`asia-south1` / `asia-south1-a`), Ubuntu 24.04 LTS `e2-micro` nodes
- **Topology & IPs (Pulumi):**
  - `s02-node1-edge` (Caddy mTLS `:6001`): `34.47.142.95` (public)
  - `s02-node2-app` (Rust `:6002` + C++ `:6003`): `8.234.89.223` (public), `10.160.0.10` (private)
  - `s02-node3-db` (PostgreSQL `:5432`): `34.93.232.58` (public), `10.160.0.12` (private)
- **Firewall Rules:**
  - `s02-allow-edge`: TCP `6001` from `0.0.0.0/0` to `s02-edge`
  - `s02-allow-internal`: TCP `6002, 6003, 5432` internal VPC between `s02-edge`, `s02-app`, `s02-db`
- **Hardening & Tuning:**
  - Re-issued mTLS server cert with `SAN=DNS:localhost,IP:127.0.0.1,IP:34.47.142.95`
  - PostgreSQL drop-in `/etc/systemd/system/postgresql@16-main.service.d/oom.conf` (`OOMScoreAdjust=-900`)
  - App/Edge `systemd` units deployed with cgroups v2 memory limits and `OOMScoreAdjust` hierarchy (`db -900`, `edge -100`, `ingest 0`, `scoring +200`)
- **Ansible Gotchas & Fixes:**
  - Regenerated missing `ca.*`, `server.csr`, and `client.*` certs under `certs/` before signing with edge IP SAN.
  - Added explicit `file` task (`state: directory`) for `/etc/systemd/system/postgresql@16-main.service.d` before `copy` drop-in.
  - Recreated missing `stacks/02-caddy-rust-cpp-pg/db/schema.sql` with least-privilege `ingest_rw` / `scoring_rw` roles.
  - Playbook completed cleanly (`ok=8/7/10`, `failed=0`, `unreachable=0`).
- **Verification & Cleanup:**
  - End-to-end mTLS `curl --resolve localhost:6001:34.47.142.95` ingest & anomaly scoring verified against GCP fleet.
  - Confirmed `anomaly_events` row landed on `s02-node3-db`.
  - Fleet torn down via `pulumi destroy --yes`.

## 2027-01-02 — Stack 03 (`03-caddy-go-nats-cpp-pg`) Day 1 (Local — Linux Mint)
- **Stack:** Caddy (reverse proxy) + Go (`lab-api`, `pgx` + `nats.go`) + NATS JetStream (`nats-server`) + C++20 (`lab-worker`, `nats.c` + `libpqxx`) + PostgreSQL (`labdb`).
- **Builds (`~/hybrid-linux-builds`):** Compiled `bin/lab-api` (17M) and `bin/lab-worker` (31K, linked against `libpqxx-7.8.so` and `libnats.so.3.7`).
- **Hardening & cgroups v2:** Dedicated nologin users (`nats`, `labapi`, `labworker`), `ProtectSystem=strict`, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `MemoryMax=128M`, `CPUQuota=50%`, `OOMScoreAdjust` (`nats`=-200, `lab-api`=100, `lab-worker`=500).
- **DB:** Least-privilege roles (`lab_migrator`, `lab_api` SELECT/INSERT, `lab_worker` SELECT/UPDATE on status, result, processed_at).
- **Fix:** Updated `nats-server.service` `ExecStart` to `/usr/sbin/nats-server` (distro package path).
- **Verification:** `GET /healthz` → `200 OK` (via Caddy). `POST /events` → `GET /events/4f7651ac-70f7-4acb-9328-d4e804a67806` returned `status: processed`, `result: {"worker":"cpp20","byte_len":25}` in ~87 ms.
