---
name: dev-shutdown
description: Safely shut down project development servers, build jobs, test runners, workers, applications, containers, VMs and services when authorized; preserve work and verify results.
---

# Development shutdown

1. Identify the project, worktrees, machines and authorized shutdown scope. Apply only assignment-specific exceptions, including dependencies of exempt activity. Respect shared resources and the controlling session. A pause, skill edit or coding completion alone grants no termination authority.
2. Stop affected launches and coordinate a safe stop with job owners. Preserve saved and unsaved work, logs and resumable state through [pause and resume](../pause-resume/SKILL.md). Keep changes in place.
3. Inventory processes/supervisors (PID, parent, creation time, executable and command line), listeners, active containers, guests and project services using native read-only tools. On Windows use Get-CimInstance Win32_Process and Get-NetTCPConnection or netstat -ano. Use equivalent native tools elsewhere. Avoid waking idle runtimes and printing secrets or full command lines. Report unavailable checks.
4. Match ownership by project path, launch record, process ancestry, labels or VM identity. A name or port alone is insufficient. Leave ambiguous or unrelated candidates running and report the gap.
5. Confirm scope and prefer graceful stops through the owning tool. Stop relaunchers before children, drain active writes and close applications normally, preserving save prompts. Stop only identified containers or VMs individually. Recheck PID, creation time and ownership immediately before termination. Avoid global shutdowns, broad kills and forced power-offs. If graceful stopping fails and data may be lost, obtain specific authorization before forcing termination.
6. Repeat the inventory after a short delay. Verify exits, listeners, respawns, guest and service state and requested exceptions. Report stopped and remaining resources, reasons and unverified hosts. Leave the affected work paused and preserve unrelated work.
