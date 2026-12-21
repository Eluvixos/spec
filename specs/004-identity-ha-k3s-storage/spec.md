# Feature 004: OpenLDAP Bind Identity, HA Authority & K3s OpenEBS ZFS Storage

## Overview

Axonwall provides centralized OpenLDAP identity, High Availability (HA) master/backup mutation authority, and integrated K3s distributed storage backed by OpenEBS ZFS LocalPV (`axonwall-zfs-local`), synchronous NVMe-oF replication (`axonwall-replicated-ha`), and dynamic `ReadWriteMany` NFS Ganesha (`axonwall-zfs-rwx`). This specification defines the credential hygiene, failover guards, and storage contracts preventing silent lockouts and multi-pod mount deadlocks.

## Functional Requirements

- **FR-001 (Privileged Runtime Bind Identity)**: `DirectoryManager.ldapCommand` binds at runtime as `cn=svc-axonwalld,ou=services,<baseDN>` using `-y /var/lib/axonwall/secrets/ldap/daemon.pw` (never `cn=admin` and never unauthenticated `ldapi` peercred fallback).
- **FR-002 (Newline-Free Secret Hygiene & Auto-Heal)**: `normalizeSecretFileNoNewline` strips trailing `\r`/`\n` bytes while preserving `0600` permissions so OpenLDAP `-y` and `slappasswd -T` never embed trailing newlines. `EnsureDaemonLDAPBind` verifies `ldapwhoami` at `axonwalld` startup and re-syncs `userPassword` via `ldapi:///` if it encounters `Invalid credentials (49)`.
- **FR-003 (HA Mutation Authority)**: Identity directory mutations (users, groups, passwords) are rejected on HA `BACKUP` nodes; single-node hosts paired with Hosted Edge UKI VRRP (`peerAddress: ""`) keep `nodeRole: master`.
- **FR-004 (OpenEBS `RWO` and `RWX` StorageClasses)**: `openEbs` schema (`packages/axonwall_lib/src/schemas/index.ts`) supports optional `rwxNfsEnabled`, `rwxStorageClassName` (default `axonwall-zfs-rwx`), and `rwxBackingSize` (default `50Gi`), exposed via the OpenEBS/ZFS Storage UI (`/k3s/storage`). Multi-pod workloads sharing a PVC (such as NetBox `web` + `worker` or OpenProject `seeder` + `web` + `worker`) MUST use `axonwall-zfs-rwx` (`ReadWriteMany`).

## Worked Input/Output Examples

### Example 1: Verify Secret Newline Normalization & Bind Credential Tests
**Input / Command:**
```bash
cd apps/axonwalld && CGO_ENABLED=0 go test -v ./engine -run 'TestNormalizeSecretFileNoNewline|Test.*DaemonBind|TestDaemonLDAP'
```
**Expected Output:**
```text
=== RUN   TestDaemonLDAPArgsBindIdentity
--- PASS: TestDaemonLDAPArgsBindIdentity
=== RUN   TestNormalizeSecretFileNoNewline
--- PASS: TestNormalizeSecretFileNoNewline
```
Exit code: `0`.

### Example 2: Verify Runtime `svc-axonwalld` Bind Identity on Appliance
**Input / Command:**
```bash
sudo ldapwhoami -x -H ldap://127.0.0.1:389 \
  -D 'cn=svc-axonwalld,ou=services,dc=axonwall,dc=local' \
  -y /var/lib/axonwall/secrets/ldap/daemon.pw
```
**Expected Output:**
```text
dn:cn=svc-axonwalld,ou=services,dc=axonwall,dc=local
```
Exit code: `0`.

## Edge & Error Cases

- Missing or short (`< 16` chars) `daemon.pw` files fail closed without falling back to `ldapi` peercred.
- Trailing `\r\n` bytes in `admin.pw` or `daemon.pw` are stripped atomically while keeping mode `0600`.
- Mounting a `zfs.csi.openebs.io` (`RWO`) PVC in two concurrent pods fails with `verifyMount: device already mounted`; migrating the PVC to `axonwall-zfs-rwx` (`RWX`) eliminates the deadlock.

## Anti-Erosion & Module Boundaries

- Bind credential handling and startup healing live in `apps/axonwalld/engine/directory_bind.go`.
- Schema fields live in `packages/axonwall_lib/src/schemas/index.ts`.
- UI configuration lives in `apps/axonwall/src/app/(console)/k3s/storage/page.tsx`.
