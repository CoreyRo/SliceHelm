"""Fingerprint build inputs and verify an explicitly supplied cache receipt."""

import argparse
import json
import os
import re

from evidence import file_identity, input_identity, settings
from handoff import fingerprint, read_json


def plan(root, inputs, setting_args, artifacts):
    outputs = sorted((file_identity(root, path) for path in artifacts), key=lambda row: row["path"])
    output_paths = {row["path"] for row in outputs}
    if len({os.path.normcase(path) for path in output_paths}) != len(outputs):
        raise ValueError("Artifact paths must be distinct.")
    identities = sorted((input_identity(root, path, output_paths) for path in inputs),
                        key=lambda row: row["path"])
    if len({os.path.normcase(row["path"]) for row in identities}) != len(identities):
        raise ValueError("Input paths must be distinct.")
    specification = {"version": 1, "inputs": identities, "settings": settings(setting_args)}
    return {"key": fingerprint(specification), "specification": specification, "artifacts": outputs}


def run(root, args):
    parser = argparse.ArgumentParser(prog="kit build-cache", description=__doc__)
    parser.add_argument("operation", choices=("plan", "verify"))
    parser.add_argument("--input", required=True, action="append")
    parser.add_argument("--setting", required=True, action="append")
    parser.add_argument("--artifact", default=[], action="append")
    parser.add_argument("--receipt", help="project-relative JSON from plan")
    parser.add_argument("--prebuild-key", help="input key from planning before the build")
    options = parser.parse_args(args)
    if options.operation == "verify" and (not options.receipt or not options.artifact or options.prebuild_key):
        parser.error("Verification requires --receipt and at least one --artifact without --prebuild-key.")
    if options.operation == "plan" and options.receipt:
        parser.error("--receipt is only valid for verify.")
    if options.operation == "plan" and bool(options.artifact) != bool(options.prebuild_key):
        parser.error("Artifact receipts require both --artifact and --prebuild-key.")
    if options.prebuild_key and not re.fullmatch(r"[a-f0-9]{64}", options.prebuild_key):
        parser.error("--prebuild-key must be a SHA-256 key from the prebuild plan.")
    current = plan(root, options.input, options.setting, options.artifact)
    if options.operation == "plan":
        if options.prebuild_key and options.prebuild_key != current["key"]:
            raise ValueError("Build inputs or settings changed after prebuild planning.")
        print(json.dumps(current, sort_keys=True))
    else:
        expected = read_json(root, options.receipt)
        if expected != current:
            raise ValueError("Build cache receipt differs from current inputs, settings or artifacts.")
        print(json.dumps({"key": current["key"], "verified": True}, sort_keys=True))
    return 0
