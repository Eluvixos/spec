# EluvixOS — Engineering & Spec Governance Constitution

## 1. Immutable Specification Principle

1. Specifications (`SPEC.md`, `specs/`, and `constitution.md`) are governed in the separate `Eluvixos/spec` Git repository mounted at `.spec-repo`.
2. Coding agents operating in **Code Mode** MUST NOT modify, delete, `chmod`, or unlink specification files or Spec Kit symlinks, and MUST NOT weaken worked input/output examples to make failing tests pass.
3. If an agent encounters an impossibility, contradiction, or missing requirement in a locked specification, it MUST halt implementation and escalate the discrepancy for an explicit Spec Mode update.

## 2. Non-Negotiable EluvixOS Security & Operational Invariants

1. **Zero-Shell Hosted Edge UKI Architecture**:
   - Hosted Edge UKIs (e.g., `edge-01`, `edge-02`) have no SSH shell and are NEVER configured directly.
   - All firewall, NAT, port-forward, and routing changes MUST be applied on the pairing **EluvixOS Host** (`/etc/eluvixos/virt.yaml` `hostedEdge.portForwards` and `/etc/eluvixos/firewall.yaml`, followed by `eluvixctl validate && eluvixctl apply`).
   - On single-node EluvixOS Hosts with Hosted Edge UKI failover (`peerAddress: ""`), host `nodeRole` MUST remain `master` so OpenLDAP and config writes remain authoritative.
2. **Fail-Closed Cryptography & Atomic OTA Updates**:
   - Release artifacts and `.efi` UKIs MUST verify SHA-256 checksums and pinned release signatures (`.efi.sig` verified directly over `.efi` bytes by `axonwall-satellite`).
   - `kexec_file_load` updates MUST satisfy `CONFIG_KEXEC_SIG_FORCE=y` via `sbsign` PE/COFF Authenticode signing using `AXONWALL_UKI_SIGNING_CERT` / `AXONWALL_UKI_SIGNING_KEY` embedded in `CONFIG_SYSTEM_TRUSTED_KEYS`.
   - Decoupled Zero-Shell Edge UKI downloads MUST resolve against single-source `AXONWALL_UKI_VERSION` (`0.30.1` packaged at `/etc/eluvixos/uki-version` and excluded from Debian `conffiles`), never the EluvixOS host SemVer (`v0.34.2+`).
   - Full-appliance updates use atomic ZFSBootMenu Boot Environments (`--zbm`) or Btrfs + Snapper snapshots (`--btrfs`), enforce mutual exclusion across all five Debian editions (`eluvixos`, `eluvixos-beaver`, `eluvixos-minimal`, `eluvixos-vault`, `eluvixos-k3s-storage`) via `/etc/eluvixos/edition`, heal stale IPC socket paths in `/etc/eluvixos/axonwall.env` atomically to `/run/eluvixos/agent-api.sock` without following symlinks, and block `eluvixctl migrate-from-axonwall` pre-flight when `/var/lib/axonwall` or `/var/lib/eluvixos` is backed by ZFS or a separate mountpoint.
3. **OpenLDAP Privileged Bind & HA Authority**:
   - Runtime CRUD in `eluvixd` binds as `cn=svc-eluvixd,ou=services,<baseDN>` using `/var/lib/eluvixos/secrets/ldap/daemon.pw` (mode `0600`, no trailing CR/LF newlines).
   - `EnsureDaemonLDAPBind` normalizes trailing newlines and auto-heals `userPassword` drift on `Invalid credentials (49)` at startup.
   - `EnsureLdapsK3sNftRule` ensures `inet axonwall input_lan` allows `tcp dport 636` whenever both `slapd` and `k3s` are active.
   - Standby HA nodes MUST refuse identity directory mutations across API and UI routes.
4. **Injection-Sink & Reverse-Proxy Hardening**:
   - External commands execute via `execFile` / array argv (`shell: false`), never unquoted shell string interpolation.
   - `X-Forwarded-Host` on `/api/auth/gateway` is trusted ONLY when `AXONWALL_TRUST_PROXY` is explicitly enabled (`1` or `true`).
5. **Releases & Website Sync**:
   - Always release tags using `./scripts/release-tagger.sh <patch|minor|major|X.Y.Z> --push` so `eluvix.com/src/data/releases.json` stays synchronized with the parent gitlink.
6. **Three-Pillar Sovereign AI Isolation & Hardware Approval**:
   - Sovereign Brain (`:3590` HTTPS Cockpit/API and `:3591` WatchTalk WSS) MUST enforce single-writer `ReadWriteOnce` SQLite WAL storage (`axonwall-zfs-local`), mode `0600` one-time secrets under `/var/lib/eluvixos/secrets/eluvix/secrets.json`, and WebAuthn passkey hardware approval gates (`ELUVIX_REQUIRE_WEBAUTHN=1`), routing cloud inference egress through Switchyard Router (`:3588`) PromptGuard and PrivacyGuard DLP.

## 3. Anti-Erosion & Verification Gates

- Keep new and refactored functions focused and modular (target `<= 80` lines where practical, separating pure `@eluvixos/lib` schemas/compilers from privileged daemons).
- Every change must pass `pnpm turbo run test typecheck`, `bash scripts/ci-preflight.sh`, and the Go test suites across `apps/eluvixd` and `apps/eluvixos-console` (plus `axonwall-satellite` in the standalone Edge UKI repository pinned by `AXONWALL_UKI_VERSION`).
