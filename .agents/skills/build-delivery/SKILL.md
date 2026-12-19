---
name: build-delivery
description: Prepare a milestone artifact and controlled handoff.
---

# Build delivery

Use this procedure only when `release` is enabled. Leave disabled work to the owner.

1. At milestone completion or on explicit earlier request, verify the approved source, toolchain, target, configuration, signing authority and clean-build policy. Reuse eligible build receipts following verification-evidence.
2. Package only approved files. Check manifests, versions, dependencies, license notices, secret exclusions and target checksums. Inspect the resulting archive and exercise the packaged entry point in isolation when authorized.
3. Record digest, provenance, rollback artifact, known issues and destination. Obtain separate approval for signing, publication or deployment as applicable. Reconcile unclear destination receipts before retrying.
