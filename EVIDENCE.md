# SliceHelm test evidence

Run your test command and save its complete report inside the target Git checkout. Capture relevant source, test data, tool versions, configuration and environment settings for the run. Use narrow project-relative input paths and keep the report and other outputs outside those input paths. Include untracked and dirty files that affect the test. Avoid secrets in settings, reports and artifacts.

```sh
python -B plugins/software-delivery-kit/runtime/kit.py evidence record EXAMPLE-01 --kind focused --format tap --report reports/test.tap --artifact build/app.zip --input src --input tests --input package-lock.json --setting node=20.20.2 --setting suite=orders --criterion export-headers
python -B plugins/software-delivery-kit/runtime/kit.py evidence verify EVIDENCE_ID
python -B plugins/software-delivery-kit/runtime/kit.py evidence reuse EVIDENCE_ID --input src --input tests --input package-lock.json --setting node=20.20.2 --setting suite=orders
```

These examples run from the SliceHelm checkout. For an installed plugin, use the absolute path to its `runtime/kit.py` and add `--root` with the absolute path to the target Git checkout. The card must exist in local kit state. Use `--format junit` for JUnit XML. Repeat `--artifact` to record binary or other output hashes and `--setting` for each applicable tool or test setting. Directories include all regular files under the selected paths. Absolute paths, traversal, redirected paths, Git metadata and kit state are rejected.

Each command prints the evidence ID, card, kind, recorded Git revision, whether current HEAD matches, and test counts. The state entry retains the parent card when available, timestamp, report and artifact SHA-256 digests, a verifier fingerprint, input digests and explicit settings. Verification reparses the report and checks current content against the recorded digests. All kinds can survive unrelated commits. The environment digest covers OS, release, architecture and Python version. Include project toolchain, configuration, scenario and fixture versions in settings and inputs. Changed, added or removed relevant input files, changed settings, incompatible verifier changes and changed evidence outputs invalidate reuse. Supply the full current input selection and settings again when checking reuse.

Use `--kind integrated`, `final`, `playtest`, or `uat` when recording a passing automated report associated with that validation. Reuse requires matching inputs, settings, environment and integrity. Legacy records without environment fingerprints cannot establish cross-revision compatibility. Reuse returns the existing record without running validation or creating a new result. Separately document actual user workflow observations and approvals when applicable.

Node TAP support expects TAP 13, completed plans, sequential test numbers and the Node totals footer. JUnit support covers unnamespaced UTF-8 `testsuite` and `testsuites` reports with explicit test cases. When present, suite counts must match observed cases and results. Both formats require at least one passing case and reject failures, malformed structure or inconsistent counts. TAP skips and TODOs and JUnit skips are counted separately. Inspect these counts against your own acceptance criteria. XML DTDs and reports over 32 MiB are rejected.

Record separate evidence for checks with distinct inputs. Repeat `--criterion` with the identifiers of the acceptance requirements exercised. New records also fingerprint the linked card's current acceptance field. A change to that field invalidates evidence for that card, independently of other cards. Older records without this field remain readable; establish their acceptance coverage from the original evidence before relying on it. On reuse, mismatched input selections and setting keys are named in error messages. Include lockfiles in inputs and resolved dependency, configuration and toolchain versions in settings. Use these diagnostics to determine the checks and downstream scenarios requiring re-verification.

The CLI records files as they exist when invoked. Capture the report and record evidence before changing inputs. The CLI cannot establish which files or environment the runner actually used, authenticate who produced a report, or infer missing dependencies. Verification uses local state as its trust boundary. Consult the [verification evidence skill](.agents/skills/verification-evidence/SKILL.md) for verification stages, acceptance, evidence reuse and approval boundaries.

## Handoff evidence and build receipts

Use [handoff preview](INTEGRATIONS.md#handoff-preview-and-reconciliation) to collect verified results for a specific scope and destination. Supply current settings for cross-revision handoffs and check all relevant input selections. Keep the original evidence revision. Completion requires verified integrated or final evidence on the scope card. Release requires the current head and all independent approvals. A focused result eligible for reuse does not fulfill that requirement.

For a portable build cache, declare the complete inputs and build settings, including toolchain, platform, architecture, configuration and any relevant files outside Git tracking. Run the first command before building and save its `key` as PREBUILD_KEY. Run the build through your trusted build process. Use fresh outputs outside the selected inputs and run the second command only after the build succeeds.

```sh
python -B kit.py build-cache plan --root PROJECT --input src --input lockfile --setting toolchain=example-v2 --setting platform=linux-x64
python -B kit.py build-cache plan --root PROJECT --input src --input lockfile --setting toolchain=example-v2 --setting platform=linux-x64 --prebuild-key PREBUILD_KEY --artifact dist/export.zip
python -B kit.py build-cache verify --root PROJECT --input src --input lockfile --setting toolchain=example-v2 --setting platform=linux-x64 --artifact dist/export.zip --receipt reports/cache.json
```

Save the second command's JSON as project-relative `reports/cache.json`. Receipt creation requires the same input key before and after the build. Verification checks the receipt against current inputs and the explicit artifact paths and bytes. A mismatch or missing file requires a new build or a matching receipt. The CLI hashes inputs and outputs present at each check. It cannot establish that the build ran, that it produced the chosen artifacts, or that the inputs stayed unchanged between checks. Keep receipts and cached artifacts in storage you trust. These receipts do not replace integrated checks.
