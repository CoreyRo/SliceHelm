# SliceHelm test evidence

Run your test command and save its complete report inside the target Git checkout. Capture relevant source, test data, tool versions, configuration and environment settings for the run. Use narrow project-relative input paths and keep the report and other outputs outside those input paths. Include untracked and dirty files that affect the test. Avoid secrets in settings, reports and artifacts.

```sh
python -B plugins/software-delivery-kit/runtime/kit.py evidence record EXAMPLE-01 --kind focused --format tap --report reports/test.tap --artifact build/app.zip --input src --input tests --input package-lock.json --setting node=20.20.2 --setting suite=orders
python -B plugins/software-delivery-kit/runtime/kit.py evidence verify EVIDENCE_ID
python -B plugins/software-delivery-kit/runtime/kit.py evidence reuse EVIDENCE_ID --input src --input tests --input package-lock.json --setting node=20.20.2 --setting suite=orders
```

These examples run from the SliceHelm checkout. For an installed plugin, use the absolute path to its `runtime/kit.py` and add `--root` with the absolute path to the target Git checkout. The card must exist in local kit state. Use `--format junit` for JUnit XML. Repeat `--artifact` to record binary or other output hashes and `--setting` for each applicable tool or test setting. Directories include all regular files under the selected paths. Absolute paths, traversal, redirected paths, Git metadata and kit state are rejected.

Each command prints the evidence ID, card, kind, recorded Git revision, whether current HEAD matches, and test counts. The state entry retains the parent card when available, timestamp, report and artifact SHA-256 digests, a verifier fingerprint, input digests and explicit settings. Verification reparses the report and checks current content against the recorded digests. A focused result can remain reusable after an unrelated commit. Changed, added or removed relevant input files, changed settings, changed verifier code and changed evidence outputs invalidate reuse. Supply the full current input selection and settings again when checking reuse.

Use `--kind integrated`, `final`, `playtest`, or `uat` when recording a passing automated report associated with that validation. Reuse refuses all four kinds. Run the required fresh checks and record each new result. Separately document actual user workflow observations and approvals when applicable.

Node TAP support expects TAP 13, completed plans, sequential test numbers and the Node totals footer. JUnit support covers unnamespaced UTF-8 `testsuite` and `testsuites` reports with explicit test cases. When present, suite counts must match observed cases and results. Both formats require at least one passing case and reject failures, malformed structure or inconsistent counts. TAP skips and TODOs and JUnit skips are counted separately. Inspect these counts against your own acceptance criteria. XML DTDs and reports over 32 MiB are rejected.

The CLI records files as they exist when invoked. Capture the report and record evidence before changing inputs. The CLI cannot establish which files or environment the runner actually used, authenticate who produced a report, or infer missing dependencies. Verification uses local state as its trust boundary.
