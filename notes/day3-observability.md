Temporarily capped host-native `objstore.service` to 10% CPU without editing the unit file:

## Day 5: Restore Verification, Podman Recovery & Final Audit
- **PostgreSQL restore:** Streamed `objstore-2026-12-23.dump` via stdin into `objstore_restore_test` (avoiding `postgres` user home-dir traversal issues) and verified table parity before dropping the scratch DB.
- **Database cleanup:** Removed old lab databases and orphaned roles, leaving only `objstore`, `postgres`, `template0`, and `template1`.
- **Podman continuity:** Forced a container crash with `podman kill objstore` and confirmed automatic recovery via rootless `systemd` Quadlet with `NRestarts` incrementing cleanly.
- **Edge & unit audit:** Confirmed zero leftover `override.conf` drop-ins on `objstore.service`, valid Nginx TLS/mTLS config (`nginx -t`), and `ok` health checks on both `/` and `/podman/` tracks.
