# hybrid-linux-deploys

Dual-track Linux runtime deployment repository comparing **host-native `systemd` (cgroups v2 / hardening)** against **rootless OCI (Podman Quadlets)**, with ephemeral cloud promotion on **GCP Spot VMs** (Pulumi + Ansible).

## Structure
- `systemd/` — Host-native unit files, cgroups v2 limits, and sandboxing directives
- `containers/` — Rootless Podman Quadlet (`.container`) counterparts
- `nginx/` — Shared reverse proxy and Unix socket routing
- `db/` — State layout, schemas, and permissions
- `env/` — Environment config templates (`.env.example` only; real secrets gitignored)
- `infra/` — Pulumi + Ansible for Day 5 GCP Spot VM promotion & preemption testing
- `notes/` — Side-by-side runtime delta logs (memory, cold-start, cgroup placement, syscall surface)
