# EluvixOS — System Specification

> **Governance Notice:** This specification lives in the tamper-isolated [`Eluvixos/spec`](https://github.com/Eluvixos/spec) repository mounted at `.spec-repo`. In Code Mode, AI coding agents MUST treat this file as an immutable contract. To propose changes, switch to Spec Mode (`repospec mode spec --branch spec/<feature>`).

## 1. System Overview & Monorepo Architecture

EluvixOS is a declarative Linux Next-Generation Firewall (NGFW), virtualization, identity, K3s distributed storage, and fleet orchestration appliance built around a single typed `DesiredState` contract synchronized bidirectionally between `/etc/eluvixos/*.yaml`, the Web Operations Console, the Ink TUI, `eluvixctl`, and privileged Go/Node daemons.

| Package / App | Responsibility |
| :--- | :--- |
| `packages/eluvixos_lib` (`@eluvixos/lib`) | Pure Zod schemas (`DesiredState`), plugin registry, and deterministic compilers (`nftables`, Eluvix Three-Pillar AI, Beaver log-ingest, K3s, HA, OpenEBS, FRR, DNS/DHCP). |
| `apps/eluvixos-controller` | Fleet Hub mTLS/WebSocket server (`:2966`), `/run/eluvixos/agent-api.sock` client, `eluvixctl` CLI, `eluvixos-tui` Ink TUI, MCP server, and UKI `kexec` image proxy. |
| `apps/eluvixos` (`eluvixos-ui`) | Next.js web console, RBAC/OIDC auth gateway, Three-Pillar Sovereign AI configurator (`/ai/eluvix`), Headscale invites, and OpenEBS ZFS RWO/RWX storage management. |
| `apps/eluvixd` | Privileged Go daemon (`/run/eluvixos/agent-api.sock`) managing netlink/nftables, eBPF/BPF-LSM guards, `EluvixManager`, OpenLDAP (`cn=svc-eluvixd`), HA, and K3s/LDAPS auto-heal. |
| `axonwall-satellite` (`AXONWALL_UKI_VERSION` `0.30.1`) | Standalone Zero-Shell Hosted Edge UKI Proper agent implementing mTLS `SYNC_NFTABLES`, OpenAPI v1 `/api/v1/*`, A/B ESP slots, and signed `kexec_file_load` updates. |
| `apps/eluvixos-console` | Terminal/appliance console UI and installer TUI for headless provisioning across all 5 editions. |
| `packaging/*` | Debian 13/Alpine ISOs, 5 `.deb` editions (`eluvixos`, `eluvixos-beaver`, `eluvixos-minimal`, `eluvixos-vault`, `eluvixos-k3s-storage`), cloud QCOW2 images, and `/etc/eluvixos/uki-version` (`0.30.1`) UKI pinning. |

## 2. Core Contracts & Invariants

1. **Declarative Configuration (`specs/001-baseline/spec.md`)**: Every mutation validates against `@eluvixos/lib` Zod schemas before persisting to `/etc/eluvixos/*.yaml` or applying live runtime state.
2. **Firewall & Dataplane (`specs/002-firewall-dataplane/spec.md`)**: Deterministic `nftables` compilation preserves anti-lockout rules, compiles WAN/LAN/DNAT/port-forward policies, and enforces `tcp/636` LDAPS reachability when `slapd` and `k3s` are active.
3. **Hosted Edge UKI Fleet (`specs/003-hosted-edge-uki-fleet/spec.md`)**: Zero-Shell Edge UKIs receive compiled `DesiredState` and `nftables` over mTLS from the host controller (`POST /api/v1/fleet/sync`), fetch cached `.efi` images via `GET /api/v1/fleet/kexec/image?sha256=<hex>`, and verify both `.efi.sig` and PE/COFF Authenticode signatures before `kexec_file_load`.
4. **Identity, HA & K3s Storage (`specs/004-identity-ha-k3s-storage/spec.md`)**: Runtime OpenLDAP CRUD binds as `cn=svc-eluvixd,ou=services,<baseDN>` using newline-free `0600` `daemon.pw`, HA standby nodes remain read-only for directory mutations, and K3s supports `axonwall-zfs-local` (`RWO`), `axonwall-replicated-ha`, and `axonwall-zfs-rwx` (`RWX` NFS Ganesha).
5. **Opt-In Edge UKI Threat Harvester (`specs/005-uki-threat-harvester/spec.md`)**: `ebpf-threat-harvester` is a first-class opt-in UKI plugin (`-tags threat_harvester`, `--with-plugin ebpf-threat-harvester`) capturing bounded-RAM Ring-0 TCX events on the UKI and streaming `HARVESTER_EVENTS` over mTLS to the host `eluvixd` correlator and storage engine.
6. **Standalone UKI API & Studio (`specs/006-axonwall-uki-api-and-studio/spec.md`)**: Decouples Zero-Shell Edge UKI Proper (`AXONWALL_UKI_VERSION` `0.30.1` at `/etc/eluvixos/uki-version`) from the Ecosystem OS configurator (`v0.34.2+`) via a dual-mode mTLS OpenAPI 3.1.0 contract.
7. **Dual-Protocol Proxmox Backup Vault (`specs/007-vault-proxmox-backup/spec.md`)**: `eluvixos-vault` combines `:8007` append-only native PBS, `--pbs-bucket` `:8333` unversioned S3 alongside Object-Locked WORM S3, and kernel-enforced `eluvixos_worm` ZFS snapshot holds.
8. **Three-Pillar Sovereign AI (`specs/008-three-pillar-sovereign-ai/spec.md`)**: Pairs Sovereign Brain (`:3590` HTTPS Cockpit/API + `:3591` WatchTalk WSS) and Switchyard Router (`:3588` tokenomics + PromptGuard/PrivacyGuard DLP + 24-route Brain proxy) with `EluvixManager` (`0600` vault secrets, systemd reconciliation, and `0.1.1` RWO OCI `HelmChart` validation).

## 3. Worked Input/Output Examples

```repospec-example
id: ci-preflight-static
title: EluvixOS CI and packaging preflight passes static syntax and parity checks
command: bash
args: ["scripts/ci-preflight.sh"]
expectedExitCode: 0
expectedStdoutContains: "All CI & Packaging Preflight checks passed!"
```

```repospec-example
id: ci-preflight-reject-unknown-flag
title: EluvixOS CI preflight rejects unknown flags fail-closed with exit code 2
command: bash
args: ["scripts/ci-preflight.sh", "--unknown-flag"]
expectedExitCode: 2
```

### Example 1: Static CI & Packaging Preflight
**Input / Command:**
```bash
bash scripts/ci-preflight.sh
```
**Expected Output:**
```text
=== EluvixOS CI & Packaging Preflight ===
...
[✓] All CI & Packaging Preflight checks passed!
```
Exit code: `0`.

### Example 2: Unknown Flag Rejection in Preflight Script
**Input / Command:**
```bash
bash scripts/ci-preflight.sh --unknown-flag
```
**Expected Output:**
```text
Unknown argument: --unknown-flag
```
Exit code: `2` (non-zero).

### Example 3: Hosted Edge UKI Subordinate Health Check
**Input / Command:**
```bash
curl -sk --cert /etc/eluvixos/certs/ui-client.crt \
  --key /etc/eluvixos/certs/ui-client.key \
  -H "Authorization: Bearer $AXONWALL_FLEET_ADMIN_TOKEN" \
  "https://127.0.0.1:2966/api/v1/fleet/subordinate/diagnose?satelliteId=edge-01"
```
**Expected Output:**
```json
{
  "success": true,
  "connected": true,
  "satelliteId": "edge-01",
  "mtlsVerified": true,
  "lastNftSyncError": null,
  "diagnostics": { "nftActive": true, "nftConfirmed": true, "healthy": true }
}
```
HTTP status `200`.

## 4. Edge & Error Cases

- Missing or invalid `DesiredState` fields (for example non-UUID `rules[0].id` or invalid ports) fail closed in `eluvixctl validate` and `save-json` without mutating live `nftables` or `/etc/eluvixos/*.yaml`.
- Unauthenticated or missing-mTLS requests to `/api/v1/fleet/*` return HTTP `401` (`Unauthorized`).
- `kexec_file_load` rejects unsigned `.efi` images under `CONFIG_KEXEC_SIG_FORCE=y` with `-ENODATA` (`no data available`), and `axonwall-satellite` rejects missing or mismatched `.efi.sig` signatures fail-closed.
- `eluvixos-ui` ignores `X-Forwarded-Host` on `/api/auth/gateway` unless `AXONWALL_TRUST_PROXY` is `1` or `true`.
- `eluvixctl migrate-from-axonwall` aborts pre-flight without mutating `/var/lib/*` when `/var/lib/axonwall` or `/var/lib/eluvixos` is backed by ZFS or a separate mountpoint, and `.deb` `postinst` fails closed on unknown `/etc/eluvixos/edition` values outside `axonwall|beaver|minimal|vault|k3s-storage`.
- K3s `HelmChart` manifests in `eluvixd` fail closed if `spec.chart` is unallowlisted, `spec.version` mismatches `pinnedHelmChartVersions`, `spec.valuesContent` contains any `helmForbiddenValueSegments` key, or `eluvix-brain` uses a non-RWO (`rwx`/`nfs`) SQLite StorageClass.

## 5. Anti-Erosion & Module Boundaries

- **Pure Schemas & Compilers (`packages/eluvixos_lib`)**: Side-effect-free validation and config compilation (`DesiredState`, `compileNftables`, `compileEluvixBundle`); no privileged syscalls, raw `/etc/systemd/system/*` bundle writes, or shell execution.
- **Control Plane (`apps/eluvixos-controller`, `apps/eluvixos`)**: Authenticated HTTP/WebSocket/UI/TUI adapters communicating with `eluvixd` over `/run/eluvixos/agent-api.sock`.
- **Privileged Dataplane (`apps/eluvixd`, standalone `axonwall-satellite` `v0.30.1`)**: Enforce fail-closed startup guards (`EnsureLdapsK3sNftRule`, `EnsureDaemonLDAPBind`, `ValidateK3sManifestFile`) and keep helper functions cohesive (target `<= 80` lines per new/refactored function).
