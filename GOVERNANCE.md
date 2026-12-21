# Specification Repository Governance for Axonwall

This repository holds the authoritative specifications for **Axonwall** (`axonwall/axonwall`). Separating specifications from implementation code prevents AI reward-hacking (weakening `SPEC.md`, worked examples, or invariants to make failing code pass).

## Access Controls & Branch Protection

1. **Branch Protection on `main`**:
   - Require pull request reviews before merging.
   - Require `CODEOWNERS` approval (`@joshuacox` is configured in `CODEOWNERS`).
   - Block force-pushes and branch deletions.
2. **Least-Privilege Agent Credentials**:
   - Autonomous coding agents running in Code Mode MUST receive **read-only** access to this repository.
   - Only human maintainers and explicit Spec Mode workflows push commits to `axonwall/spec`.
3. **Submodule & CI Enforcement**:
   - `axonwall/axonwall` mounts this repository at `.spec-repo` via HTTPS (`https://github.com/axonwall/spec.git`) so CI runners can check out recursively without private deploy keys.
   - Maintainers push over SSH (`git -C .spec-repo remote set-url --push origin git@github.com:axonwall/spec.git`).
   - `.github/workflows/repospec-verify.yml` builds `axonwall/repospec` from source (`GIT_DEFAULT_HASH=sha256`), verifies locked SHA-256 digests and symlinks, checks remote ancestry against `origin/main`, executes `repospec-example` blocks, and enforces `repospec lint --strict`.

## Spec Evolution Workflow

1. Unlock locally: `repospec mode spec --branch spec/<change>`.
2. Edit specs using Spec Kit (`/speckit.specify` → `/speckit.clarify` → `/speckit.plan`).
3. Validate quality: `repospec lint SPEC.md specs/*/spec.md --strict`.
4. Commit and re-lock: `repospec mode code --commit -m "spec: <summary>"` before running `/speckit.implement`.
5. Never modify `.repospec.lock.json` directly to hide unauthorized edits.
