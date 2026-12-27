# Spec 007: Dual-Protocol Proxmox Backup Vault (`:8007` Embedded PBS + `--pbs-bucket` `:8333` S3 + ZFS Kernel Holds)

## 1. Purpose & Scope

EluvixOS Vault Edition (`eluvixos-vault`) acts as a hardened, single-purpose backup appliance replacing standalone Proxmox Backup Server (PBS) hosts for both **Proxmox VE (`pve`) clusters** and **EluvixOS KVM/LXC hosts** while preserving strict ransomware immutability.

Three coordinated capabilities deliver this contract:

1. **Embedded Native PBS Engine (`:8007`, `axonwall-vault-pbs`)**:
   - Opt-in (`VAULT_PBS_ENABLED=1`), installed on-demand via `axonwall-vault-pbs --install-packages` from the signed Debian 13 (Trixie) Proxmox no-subscription repository so the base `eluvixos-vault` `.deb` remains lean and dependency-clean.
   - Creates a dedicated `vaultdata/pbs` OpenZFS dataset (`compression=lz4`, `atime=off`, `xattr=sa`, `acltype=posixacl`, `recordsize=1M`) mounted at `/var/lib/eluvixos/vault-pbs` when the `vaultdata` pool exists.
   - Synchronizes `/etc/eluvixos/certs/hub.{crt,key}` into `/etc/proxmox-backup/proxy.{pem,key}` (`0640`, `root:backup`), computes the SHA-256 certificate fingerprint, and refreshes `/etc/proxmox-backup/proxy.*` on hub certificate renewal.
   - Provisions an append-only client identity `pve-writer@pbs` and API token `pve-writer@pbs!ingest` granted **only** `DatastoreBackup` on `/datastore/<store>` (`--verify` fails closed if `Datastore.Prune`, `Datastore.Modify`, or `Sys.` privileges appear).
   - Stores client credentials atomically (`0600`) in `/etc/eluvixos/vault-pbs-client.env` without ever printing `VAULT_PBS_TOKEN_SECRET`.
   - Schedules Vault-local prune (`--keep-daily <VAULT_RETENTION_DAYS>`), garbage collection (`daily`), and verification (`daily`).
   - Gates TCP `8007` dynamically behind the named nftables set `inet vault_filter pbs_ports` (empty/closed by default until PBS is enabled).

2. **Dedicated Unversioned PBS 4.2+ S3 Bucket (`--pbs-bucket`, `:8333`)**:
   - `axonwall-vault-provision --ensure --pbs-bucket <name>` (or `VAULT_PBS_S3_BUCKET=<name>` in `/etc/eluvixos/vault.env`) provisions an unversioned, **non-Object-Locked** SeaweedFS S3 bucket for stateless PBS 4.2+ gateways whose Garbage Collector requires immediate chunk deletion.
   - The PBS bucket name must be a valid S3 bucket name (`^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$`) and **must differ from `VAULT_BUCKET`** (exit `2` on collision).
   - Generates a separate `pbs-s3-writer` identity (`VAULT_PBS_S3_ACCESS_KEY`, `VAULT_PBS_S3_SECRET_KEY`, mode `0600` in `/etc/eluvixos/vault-pbs-s3.env`) scoped strictly to `arn:aws:s3:::<pbs-bucket>` and `arn:aws:s3:::<pbs-bucket>/*`.
   - Proves live `PUT`, `GET`, and `DELETE` on the PBS bucket and proves `HTTP 403` cross-bucket isolation against the primary WORM `VAULT_BUCKET`.

3. **Kernel-Enforced ZFS WORM Snapshot Holds (`axonwall-vault-zfs-hold`)**:
   - Runs daily via `axonwall-vault-zfs-hold.timer` (`Persistent=true`).
   - Creates recursive daily snapshot `<pool>@vault-worm-YYYYMMDD` and applies `zfs hold -r eluvixos_worm`.
   - Releases and destroys snapshots only once their creation timestamp exceeds `VAULT_RETENTION_DAYS * 86400` seconds.
   - Exits `0` cleanly when the ZFS pool is absent (root-filesystem try-out deployments).

## 2. Security & Packaging Invariants

- All scripts under `packaging/vault/` must remain POSIX `#!/bin/sh` (`sh -n` clean) with no `mktemp` suffixes after `XXXXXX`.
- `packaging/debian/build-deb.sh` and `packaging/debian/postinst` gate installation via `/etc/eluvixos/edition` across all five mutually exclusive `.deb` editions (`eluvixos`, `eluvixos-beaver` centralized TLS syslog/Loki/S3 log server, `eluvixos-minimal`, `eluvixos-vault`, and `eluvixos-k3s-storage`) and must not add `proxmox-backup-server` to `PKG_DEPENDS`.
- `packaging/iso/config/includes.chroot/usr/local/bin/axonwall-install` and `packaging/alpine/overlay/usr/local/bin/axonwall-install` must remain byte-for-byte identical.
- `packaging/vault/preseed-vault.cfg` and `packaging/vault/preseed-vault-binary.cfg` must maintain identical package and enabled-service lists.
- `axonwall-vault-status` reports all active planes (`backups` WORM bucket, optional `pbs-chunks` bucket, optional `:8007` PBS auth ID & fingerprint, ZFS hold count) without printing any secret key.

## 3. Worked Input/Output Examples

### Example 1: Reject PBS Bucket Colliding With WORM Bucket
**Input / Command:**
```bash
VAULT_BUCKET=backups axonwall-vault-provision --ensure --pbs-bucket backups
```
**Expected Output:**
```text
VAULT_PBS_S3_BUCKET ('backups') must differ from WORM VAULT_BUCKET ('backups')
```
Exit code: `2`.

### Example 2: Provision Dual S3 Buckets With Cross-Bucket Isolation
**Input / Command:**
```bash
axonwall-vault-provision --ensure --pbs-bucket pbs-chunks
```
**Expected Output:**
- Creates `backups` with `ObjectLockEnabled=Enabled` (`COMPLIANCE`, `30d`) and `pbs-chunks` without Object Lock.
- Verifies writer WORM probes `1–4`, PBS bucket probes `P1–P3` (`PUT`/`GET`/`DELETE`), and cross-bucket isolation probe `P4` (`HTTP 403` against `backups`).
- Atomically writes `/etc/eluvixos/vault-pbs-s3.env` (`0600`). Exit code: `0`.

### Example 3: Embedded PBS Verify Fails Closed on Over-Privileged Token
**Input / Command:**
```bash
axonwall-vault-pbs --verify
```
**Expected Output:**
When `proxmox-backup-manager user permissions 'pve-writer@pbs!ingest' --path /datastore/vault` contains `Datastore.Prune`:
```text
pbs token pve-writer@pbs!ingest is over-privileged (contains forbidden Datastore.Prune/Modify or Sys.*)
```
Exit code: `1`.

### Example 4: ZFS WORM Hold Retention Enforcement
**Input / Command:**
```bash
VAULT_RETENTION_DAYS=30 axonwall-vault-zfs-hold --run
```
**Expected Output:**
Creates today's recursive snapshot `vaultdata@vault-worm-YYYYMMDD` with hold `eluvixos_worm`, retains snapshots within 30 days, and releases `eluvixos_worm` before destroying expired snapshots (`> 30` days). Exit code: `0`.

## 4. Edge & Error Cases

- **Invalid bucket or datastore names**: Reject any `VAULT_PBS_S3_BUCKET` failing `^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$` or matching `VAULT_BUCKET` with exit code `2`. Reject any `VAULT_PBS_DATASTORE` failing `^[a-zA-Z0-9][a-zA-Z0-9_-]{0,31}$` with exit code `2`.
- **Object-Locked PBS bucket refusal**: If `--pbs-bucket` points at an existing bucket reporting `<ObjectLockEnabled>Enabled</ObjectLockEnabled>`, `ensure_pbs_bucket()` must abort with a non-zero exit code rather than letting PBS Garbage Collection silently fail.
- **Missing PBS binary**: Running `axonwall-vault-pbs --ensure` without `proxmox-backup-manager` installed exits non-zero with clear guidance to run `axonwall-vault-pbs --install-packages`.
- **Over-privileged PBS API token**: `axonwall-vault-pbs --verify` fails closed (`exit 1`) if `pve-writer@pbs!ingest` holds `Datastore.Prune`, `Datastore.Modify`, or any `Sys.` privilege.
- **Firewall gate closed on verify**: If `nft` is present and `VAULT_SKIP_NFT_VERIFY` is not `1`, `axonwall-vault-pbs --verify` exits `1` when port `8007` is missing from `inet vault_filter pbs_ports`.
- **Missing ZFS pool**: `axonwall-vault-zfs-hold --run` logs a message and exits `0` when the configured pool is absent (root-filesystem try-out vaults).
- **Torn or partial credential files**: Any empty or incomplete `vault-pbs-s3.env` or `vault-pbs-client.env` failing `env_defines` is discarded and atomically regenerated (`0600`).

## 5. Anti-Erosion & Module Boundaries

- **Script Cohesion (POSIX `sh`, `<= 80` lines per function)**: Keep each helper (`write_config`, `ensure_pbs_bucket`, `verify_pbs_bucket_posture`, `sync_pbs_tls`, `ensure_pbs_identity`, `enforce_zfs_holds`) focused on a single responsibility.
- **Strict Separation of Planes**:
  - `axonwall-vault-provision` owns SeaweedFS S3 buckets, IAM identities, and live HTTP posture/isolation probes (`:8333`).
  - `axonwall-vault-pbs` owns the Proxmox Backup Server daemon, datastore, TLS sync, append-only token/ACL, and dynamic `@pbs_ports` (`:8007`) nftables gate.
  - `axonwall-vault-zfs-hold` owns kernel-enforced ZFS snapshots and `eluvixos_worm` holds.
  - `axonwall-vault-status` is strictly read-only and never prints secret values.
