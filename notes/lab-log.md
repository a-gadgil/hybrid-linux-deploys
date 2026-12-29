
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
