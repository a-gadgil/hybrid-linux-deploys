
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





## Stack 02: `02-caddy-rust-cpp-pg` (Distributed Telemetry & Anomaly Scoring Engine)

### Day 1 — Local Host-Native Build & Verify (2026-12-31)
- **Host:** Linux Mint (local)
- **Repos:**
  - `hybrid-linux-builds`: `02-caddy-rust-cpp-pg/{rust-ingest,cpp-scoring}`
  - `hybrid-linux-deploys`: `stacks/02-caddy-rust-cpp-pg/{caddy,db,systemd,certs}`
- **Components & Ports:**
  - **Caddy Edge (`caddy-edge.service`):** `:6001` (mTLS, `require_and_verify`, `1MB` body limit, `OOMScoreAdjust=-100`, `MemoryMax=256M`, `LimitNOFILE=65536`)
  - **Rust `ingest-api` (`ingest-api.service`):** `:6002` (Axum + Tokio + SQLx, `OOMScoreAdjust=0`, `MemoryMax=256M`, `CPUWeight=100`)
  - **C++ `scoring-api` (`scoring-api.service`):** `:6003` (`cpp-httplib` + `libpq` + `nlohmann/json`, `OOMScoreAdjust=200`, `MemoryMax=384M`, `CPUWeight=150`)
  - **PostgreSQL:** `:5432`, DB `telemetry`, tables `hosts`, `metric_samples`, `anomaly_events`
- **Least-Privilege DB Roles:**
  - `ingest_rw` (Rust): `SELECT, INSERT` on `hosts`, `INSERT` on `metric_samples`
  - `scoring_rw` (C++): `SELECT` on `hosts, metric_samples`, `SELECT, INSERT` on `anomaly_events`
- **Build / Setup Notes & Gotchas:**
  - `sudo -u postgres psql -f` hit `Permission denied` under `/home/aditya` → used stdin redirection (`< schema.sql`).
  - C++ build required `-I/usr/include/postgresql` for `libpq-fe.h` and `-lcpp-httplib` (hyphenated `.so` from `libcpp-httplib-dev`).
  - Added `**/target/` and `scoring-api` to `hybrid-linux-builds/.gitignore` and unstaged artifacts via `git rm -r --cached`.
- **Verification:**
  - 5 CPU samples (`22.5, 24.0, 23.1, 25.4, 88.9`) ingested via `curl --resolve localhost:6001:127.0.0.1` with client cert mTLS.
  - `POST /score/host/mint-local` returned `latest_cpu_pct: 88.9`, `ewma: 43.27`, `z_score: 1.9986` (`2.00` rounded, `is_anomaly: false`).
  - Confirmed row persisted in `anomaly_events`.
  - Both repos committed, pushed, and merged to `main`.