# Feature 008: Three-Pillar Sovereign AI (`:3590`/`:3591` Brain, `:3588` Switchyard Router & Control Plane)

## Overview

EluvixOS orchestrates sovereign personal, executive, and infrastructure AI across three isolated runtime pillars governed declaratively from `DesiredState` (`state.eluvix`):

1. **Pillar 1 — Eluvix Sovereign Brain (`Eluvixos/eluvix`, `:3590` HTTPS Cockpit/API + `:3591` WatchTalk WSS)**: Multi-tenant agentic memory, envelope-encrypted SQLite WAL vault, WebAuthn passkey hardware approval gates, sub-agent delegation, and encrypted WatchTalk Wear OS / mobile voice & complication streaming (`/v1/voice`).
2. **Pillar 2 — Eluvix Switchyard Router & DLP (`Eluvixos/router`, `:3588` TLS Demux + `:8080` Switchyard)**: Multi-tier inference gateway (`eluvix/fast-local`, `eluvix/code-specialist`, `eluvix/heavy-reasoning`, `eluvix/frontier-verified`) enforcing `PrefixRadixTree` KV-cache prefix pinning, PromptGuard injection downgrade, PrivacyGuard PII scrubbing before cloud egress, OpenLDAP/FreeIPA RBAC, and a 24-route reverse-proxy bridge to Pillar 1.
3. **Pillar 3 — EluvixOS Appliance Control Plane & OCI Helm Chart (`Eluvixos/eluvixos` + `Eluvixos/charts` `eluvix-brain`)**: Pure `@eluvixos/lib` config/firewall compilation paired with `EluvixManager` in `eluvixd` (`0600` secret persistence, systemd unit reconciliation, and `ValidateK3sManifestFile`-verified K3s `HelmChart` deployment).

## Functional Requirements

- **FR-001 (Pillar 1 Transport, Multi-Tenancy & Hardware Approval Gates)**:
  - `Eluvixos/eluvix` (`apps/web/server.mjs`) inspects the leading byte (`0x16` TLS ClientHello) on `:3590` (`ELUVIX_BRAIN_PORT`): plaintext HTTP requests to `/api/v1/*` MUST return HTTP `426 Upgrade Required`, plaintext `GET /api/health` MUST return HTTP `200` for Kubernetes liveness/readiness probes, and plaintext browser navigation routes return HTTP `308` HTTPS redirects.
  - `:3591` (`ELUVIX_REALTIME_PORT`) serves the encrypted WatchTalk WSS multiplexer (`/v1/voice`), enforcing `ELUVIX_WATCHTALK_GATEWAY_SECRET`, tenant-clamped voice scopes, `/ws` profile isolation, and FIFO pending-approval notifications.
  - High-consequence `/decide` mutations require SQLite-bound WebAuthn passkey challenge verification (`ELUVIX_REQUIRE_WEBAUTHN=1`) bound to exact purpose and principal identity.
- **FR-002 (Pillar 2 Switchyard DLP & 24-Route Brain Proxy)**:
  - `Eluvixos/router` (`:3588`) proxies all 24 executive routes under `/api/v1/{secretary,delegate,briefing,approvals,calendar,reminders}/*` to `ELUVIX_BRAIN_URL` (verifying `ELUVIX_BRAIN_CA_CERT_PATH` and rejecting `x-eluvix-hops >= 2` recursion loops), returning HTTP `503` (`{"error":"eluvix_brain_moved_to_3590"}`) when `ELUVIX_BRAIN_URL` is unset.
  - Cloud-routed inference prompts run through PrivacyGuard PII scrubbing and PromptGuard injection detection; detected prompt injections block cloud egress and downgrade execution to `eluvix/fast-local`.
- **FR-003 (Pure `@eluvixos/lib` Compilation & Bundle Hygiene)**:
  - `EluvixConfigSchema` and `EluvixBrainConfigSchema` (`packages/eluvixos_lib/src/schemas/index.ts`) validate ports (`3588`, `3590`, `3591`), non-system Kubernetes namespaces, and `ReadWriteOnce` StorageClasses.
  - `compileEluvixBundle` and `eluvixHook` (`emitHookFiles('eluvix')` in `compileNftables`) deterministically emit `/etc/eluvixos/eluvix/eluvix.json`, `/etc/eluvixos/eluvix/eluvix-brain.json`, `/etc/eluvixos/ldap-plugins/eluvix.json`, `/etc/eluvixos/managed/eluvix_config.json`, and scoped LAN/mesh `nftables` rules while emitting zero raw `/etc/systemd/system/*` paths into configuration bundles.
- **FR-004 (`EluvixManager` `0600` Secret Lifecycle & Systemd/K3s Reconciliation)**:
  - `apps/eluvixd/engine/eluvix.go` generates 32-byte random hex secrets (`ELUVIX_VAULT_MASTER_KEY`, `ELUVIX_SESSION_SECRET`, `ELUVIX_WATCHTALK_GATEWAY_SECRET`, `ELUVIX_ROUTER_API_KEY`) once and persists them atomically at `/var/lib/eluvixos/secrets/eluvix/secrets.json` (`0600`) so restarts and upgrades never rotate vault encryption keys.
  - In `systemd` mode, `EluvixManager` renders hardened `eluvix.service` and `eluvix-brain.service` units (`ProtectSystem=strict`, `NoNewPrivileges=true`) and allowlists `eluvix-brain` across `service_ctl.go` and `threat_harvester.go`.
- **FR-005 (OCI `HelmChart` Pinning & Single-Writer RWO SQLite WAL Fence)**:
  - In `k3s-helm` mode, `EluvixManager` provisions Secret `eluvix-brain-secrets` and writes `/var/lib/rancher/k3s/server/manifests/axonwall-eluvix-brain.yaml` validated by `ValidateK3sManifestFile` (`bundle_validate.go`): `spec.chart` MUST equal `oci://ghcr.io/eluvixos/charts/eluvix-brain` with no `spec.repo`, `metadata.namespace: kube-system`, non-system `spec.targetNamespace`, pinned `spec.version` (`0.1.1`), and zero `helmForbiddenValueSegments` keys in `spec.valuesContent`.
  - `charts/eluvix-brain` (`values.schema.json` and templates) enforces `replicaCount: 1` (`Recreate` strategy), `ReadWriteOnce` `axonwall-zfs-local` persistence, and `"helm.sh/resource-policy": keep` on the stateful PVC.

## Worked Input/Output Examples

### Example 1: Verify Three-Pillar Compiler, Forbidden-Segment & Daemon Suites
**Input / Command:**
```bash
pnpm --filter @eluvixos/lib test -- src/compile/eluvix/eluvix.test.ts && (cd apps/eluvixd && CGO_ENABLED=0 go test -v ./engine -run TestEluvix)
```
**Expected Output:**
```text
✓ src/compile/eluvix/eluvix.test.ts
=== RUN   TestEluvixManagerPersistsSecretsAndValidatesHelmManifest
--- PASS: TestEluvixManagerPersistsSecretsAndValidatesHelmManifest
```
Exit code: `0`.

### Example 2: Brain `:3590` Rejects Plaintext API Calls (`426`) While Serving K8s Health Probe (`200`)
**Input / Command:**
```bash
curl -s -o /dev/null -w "%{http_code}
" http://127.0.0.1:3590/api/v1/briefing && curl -s -o /dev/null -w "%{http_code}
" http://127.0.0.1:3590/api/health
```
**Expected Output:**
```text
426
200
```
Exit code: `0`.

### Example 3: Router `:3588` Enforces `x-eluvix-hops` Loop Guard on Proxied Brain Routes
**Input / Command:**
```bash
curl -sk -H "x-eluvix-hops: 2" https://127.0.0.1:3588/api/v1/secretary/status
```
**Expected Output:**
HTTP `400` / `508` loop-guard rejection JSON without forwarding upstream (or HTTP `503` `{"error":"eluvix_brain_moved_to_3590"}` when `ELUVIX_BRAIN_URL` is disabled).

## Edge & Error Cases

- Configuring `persistence.storageClass` with `rwx` or `nfs` substrings (e.g., `axonwall-zfs-rwx`) or setting `replicaCount > 1` with SQLite persistence enabled MUST fail closed in `EluvixBrainConfigSchema`, `values.schema.json`, and `helm template` to prevent multi-writer SQLite WAL corruption.
- Any `HelmChart` `spec.valuesContent` containing keys in `helmForbiddenValueSegments` (`image`, `command`, `args`, `privileged`, `hostPath`, `hostNetwork`, `volumes`, `volumeMounts`, `serviceAccount`) or an unpinned `spec.version` is rejected by `ValidateK3sManifestFile` before touching `/var/lib/rancher/k3s/server/manifests/`.
- Disabling `state.eluvix.brain.enabled` removes `axonwall-eluvix-brain.yaml` or stops `eluvix-brain.service` while preserving `/var/lib/eluvixos/secrets/eluvix/secrets.json` (`0600`) and the `"helm.sh/resource-policy": keep` PVC so encrypted user memories are never destroyed.
- Missing or replayed WebAuthn `/decide` approval tokens or mismatched WatchTalk tenant voice scopes fail closed with HTTP `401`/`403`.

## Anti-Erosion & Module Boundaries

- **Pure Schemas & Bundle Compilation**: `packages/eluvixos_lib/src/{schemas/index.ts,compile/eluvix/index.ts,compile/nft/plugin-hooks.ts}` remain side-effect-free (`<= 80` lines per helper).
- **Privileged Secret & Runtime Reconciliation**: `apps/eluvixd/engine/{eluvix.go,bundle_validate.go}` own `0600` secret persistence, systemd unit writes, and fail-closed `HelmChart` manifest validation over `/run/eluvixos/agent-api.sock`.
- **Cross-Repository Seam**: `Eluvixos/eluvix` (`:3590`/`:3591`), `Eluvixos/router` (`:3588`), and `Eluvixos/charts` (`charts/eluvix-brain`) communicate strictly over versioned HTTPS/WSS contracts and schema-validated OCI Helm values.
