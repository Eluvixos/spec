# EluvixOS Specification Repository (`Eluvixos/spec`)

This repository is the tamper-isolated **RepoSpec** specification repository for [Eluvixos/eluvixos](https://github.com/Eluvixos/eluvixos). It is mounted as a Git submodule at `.spec-repo` inside `Eluvixos/eluvixos` and symlinked into the workspace root via Spec Kit (`SPEC.md`, `specs/`, and `.specify/memory/constitution.md`).

## Layout

```text
.
├── CODEOWNERS                                  # Independent maintainer review authority
├── GOVERNANCE.md                               # Branch protection & tamper-lock policy
├── constitution.md                             # Non-negotiable engineering & security invariants
├── SPEC.md                                     # Top-level EluvixOS system specification
└── specs/
    ├── 001-baseline/spec.md                    # DesiredState, YAML sync & eluvixctl contract
    ├── 002-firewall-dataplane/spec.md          # Deterministic nftables, NAT, anti-lockout & eBPF
    ├── 003-hosted-edge-uki-fleet/spec.md       # Zero-Shell Hosted Edge UKI, mTLS & signed kexec
    ├── 004-identity-ha-k3s-storage/spec.md     # OpenLDAP, HA authority & OpenEBS ZFS RWO/RWX
    ├── 005-uki-threat-harvester/spec.md        # Opt-in Edge UKI eBPF Threat Harvester plugin
    ├── 006-axonwall-uki-api-and-studio/spec.md   # UKI API, v0.30.1 pin & Studio contract
    ├── 007-vault-proxmox-backup/spec.md          # Dual-protocol PBS & S3 vault contract
    └── 008-three-pillar-sovereign-ai/spec.md     # Three-Pillar Brain (:3590/:3591) & Router (:3588)
```

## Evolution Workflow (Spec Mode → Code Mode)

In **Code Mode** (the default), `.spec-repo` files are locked read-only (`0o444`/`0o555`) and verified against SHA-256 digests in `.repospec.lock.json`.

To legitimately update specifications:

```bash
# 1. Unlock Spec Mode on a feature branch
repospec mode spec --branch spec/<feature> --feature <NNN-feature>

# 2. Author or refine the spec, then lint strictly
repospec lint SPEC.md specs/<NNN-feature>/spec.md --strict

# 3. Commit inside .spec-repo and re-lock Code Mode
repospec mode code --commit -m "spec: describe contract update"
git -C .spec-repo push -u origin spec/<feature>

# 4. Verify integrity and executable examples in the parent code repo
repospec verify --check-remote origin/main --run-examples
```
