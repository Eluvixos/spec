# Feature 002: Deterministic `nftables` Compiler, NAT & eBPF Dataplane

## Overview

EluvixOS compiles declarative firewall, NAT/port-forward, zone, anti-lockout, and service rules from `DesiredState` into an atomic `inet axonwall` `nftables` ruleset, augmented on supported kernels by XDP and BPF-LSM security guards inside `eluvixd`. This contract guarantees deterministic rule rendering, safe rollback on failure, and uninterrupted control-plane reachability across reboots.

## Functional Requirements

- **FR-001 (Anti-Lockout Preservation)**: Generated rulesets MUST preserve anti-lockout access on configured LAN management interfaces and ports (`22`, `80`, `443`, `2966`, `3000` by default).
- **FR-002 (Hosted Edge Port-Forward Synchronization)**: Host `/etc/eluvixos/virt.yaml` `hostedEdge.portForwards` entries (`{ proto, wanPort, targetIp, targetPort }`) compile into the paired Edge UKI's `nftables` DNAT and forward ruleset during `syncSatelliteDesiredState`.
- **FR-003 (K3s + OpenLDAP LDAPS Reachability)**: When both `k3s` and `slapd` are active, `packages/eluvixos_lib/src/compile/nft/index.ts` emits `lan-k3s-openldap-ldaps-and-headscale` (`tcp dport { 636, 8444 } accept`), and `eluvixd` runs `EnsureLdapsK3sNftRule` at startup to verify non-syncrepl `tcp/636` acceptance in `input` or `input_lan`, auto-inserting it if missing.
- **FR-004 (Diagnostic ICMP)**: Rulesets include `allow-icmpv4-diag` (`meta l4proto icmp accept`) so health checks and path MTU discovery remain functional.
- **FR-005 (Plugin Hook Rules & `/etc/eluvixos/managed` Bundle Boundary)**: `compileNftables` invokes registered `BUILTIN_NFT_PLUGIN_HOOKS` (`packages/eluvixos_lib/src/compile/nft/plugin-hooks.ts`) — including `beaver-log-ingest` (TLS syslog ingress for the `beaver` edition) and `eluvix` (scoped LAN/mesh access to Switchyard Router `:3588`, Sovereign Brain `:3590`, and WatchTalk WSS `:3591`) — emitting subsystem payloads strictly under `/etc/eluvixos/managed/*.json` while `eluvixd` `validateBundleFiles` rejects raw `/etc/systemd/system/*` bundle paths fail-closed.

## Worked Input/Output Examples

### Example 1: Verify LDAPS Rule Check Rejects Syncrepl-Only Ruleset
**Input / Command:**
```bash
cd apps/eluvixd && CGO_ENABLED=0 go test -v ./engine -run TestCheckLdapsK3sNftRuleset
```
**Expected Output:**
```text
=== RUN   TestCheckLdapsK3sNftRuleset
--- PASS: TestCheckLdapsK3sNftRuleset
```
Exit code: `0`.

### Example 2: Verify Active Host Allows K3s Pod LDAPS (`636`)
**Input / Command:**
```bash
sudo nft list chain inet axonwall input_lan
```
**Expected Output:**
Contains `tcp dport 636 accept` (either compiled or auto-healed with comment `"lan-k3s-openldap-ldaps-auto"`). Exit code: `0`.

## Edge & Error Cases

- A ruleset containing only `iifname "eth2" tcp dport 636 accept comment "ha-openldap-ldaps-syncrepl"` MUST be flagged as missing LAN/pod LDAPS access by `CheckLdapsK3sNftRuleset`.
- If `slapd` or `k3s` is inactive on an appliance, `EnsureLdapsK3sNftRule` MUST be a safe no-op and avoid opening port `636`.
- Unsanitized interface names or port strings are rejected during compilation to prevent `nft` syntax injection.

## Anti-Erosion & Module Boundaries

- Pure ruleset generation and plugin hooks live in `packages/eluvixos_lib/src/compile/nft/{index.ts,plugin-hooks.ts}`.
- Live kernel enforcement and startup auto-heal live in `apps/eluvixd/engine/ldaps_nft_check.go` and eBPF loaders in `apps/eluvixd`.
- Keep compiler helpers pure, deterministic, and unit-tested independently of root `nft` privileges.
