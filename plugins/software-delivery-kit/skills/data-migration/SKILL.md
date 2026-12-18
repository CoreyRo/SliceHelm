---
name: data-migration
description: Verify persistence and schema migration without risking user data.
---

# Data migration

1. Map supported schema versions, invariants, save boundaries, rollback compatibility and recovery objectives. Use isolated fixtures and a verified restorable backup. Obtain separate permission for real data access.
2. Exercise create, save, restart and reload. Migrate each supported prior version twice. Compare identifiers, counts, relationships, permissions and user settings. Interrupt writes and simulate corruption or low storage in isolation.
3. Prove rollback or a documented forward recovery on the fixture. Report unrecoverable paths and block rollout on unexplained loss. Never migrate a live store by implication.
