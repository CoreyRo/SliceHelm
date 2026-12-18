---
name: installer-verification
description: Check install, upgrade, repair and uninstall behavior in isolation.
---

# Installer verification

1. Use disposable representative targets with recorded pre-state and synthetic user data. Identify managed paths, ownership, privileges, configuration and expected retained files.
2. Exercise fresh setup, repeat, supported upgrade, conflict refusal, interruption and rollback. Compare permissions, paths, registrations, services, preferences and data. Verify a failed operation cannot overwrite unrelated content.
3. Uninstall only the disposable instance with its supported procedure. Check for orphan processes and owned residue, preserved user data and successful reinstall. Report platforms and elevation paths that remain untested.
