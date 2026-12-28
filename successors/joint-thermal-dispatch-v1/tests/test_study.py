from contextlib import redirect_stderr
from copy import deepcopy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import optimizer as model
import study
from test_admission_gate import manufactured_gate


class StudyTests(unittest.TestCase):
    def test_source_seal_is_exclusive_and_rechecks_the_same_inventory(self):
        with tempfile.TemporaryDirectory(prefix="joint-source-seal-unit-") as directory:
            with patch.object(study, "HERE", Path(directory)), patch.object(study, "inventory", return_value={"authored-unit": "no source copied"}):
                study.freeze()
                before = (Path(directory) / "freeze.json").read_bytes()
                study.freeze_check()
                with self.assertRaises(FileExistsError):
                    study.freeze()
                self.assertEqual((Path(directory) / "freeze.json").read_bytes(), before)
                with patch.object(study, "inventory", return_value={"authored-unit": "changed"}), self.assertRaisesRegex(ValueError, "frozen"):
                    study.freeze_check()

    def test_cli_requires_explicit_logical_clock_before_selection(self):
        with tempfile.TemporaryDirectory(prefix="joint-cli-unit-") as directory:
            root = Path(directory)
            raw = root / "manufactured.json"
            raw.write_bytes(b"{}")
            output = root / "not-created.json"
            argv = ["study.py", "run", "--admission", str(raw), "--seal", str(root / "seal.json"),
                    "--seal-sha256", "0" * 64, "--out", str(output)]
            with patch.object(study, "freeze_check"), patch("sys.argv", argv), redirect_stderr(io.StringIO()), \
                    patch.object(model, "evaluate_registered", side_effect=AssertionError("selection must not run")):
                with self.assertRaises(SystemExit) as result:
                    study.main()
            self.assertEqual(result.exception.code, 2)
            self.assertFalse(output.exists())

    def test_unexpected_physics_input_failure_retains_all_rows_and_callback_is_inert(self):
        # The test-only contract/data deliberately lack physical plant fields;
        # no registered producer graph or transition matrix is evaluated here.
        contract, value = manufactured_gate()
        raw = model.canonical(value) + b"\n"
        protocol = {"schema": model.VERSION, "input_contract_sha256": model.INPUT_CONTRACT_SHA256,
                    "registered_scenarios": contract["producer_contract"]["case_order"],
                    "grid_limits_kw": [4., 2.], "arms": ["coordinate_one_sweep", "joint"]}
        with patch.object(model, "input_contract", return_value=contract):
            seal = model.register_input(raw)
            result = model.evaluate_registered(raw, seal, model.digest(seal), "2026-01-01T00:00:00Z", protocol)
            def broken_report(message):
                raise RuntimeError("unavailable reporting")
            repeated = model.evaluate_registered(raw, seal, model.digest(seal), "2026-01-01T00:00:00Z", protocol, progress=broken_report)
        self.assertEqual(result, repeated)
        self.assertEqual(result["processed_rows"], 12)
        self.assertEqual(result["error_conditions"], 6)
        self.assertEqual(result["executed_dispatch_slots"], 0)
        self.assertTrue(all(row["score"] is None and not row["integrated_service_valid"] for row in result["rows"]))
        self.assertTrue(all(not pair["eligible"] and pair["import_reduction_kwh"] is None for pair in result["paired_comparisons"]))

    def test_replay_checks_domain_and_evidence_identity_not_only_payload_hash(self):
        with tempfile.TemporaryDirectory(prefix="joint-envelope-unit-") as directory:
            path = Path(directory) / "authored-unit.json"
            path.write_bytes(b'{"authored_unit":true}\n')
            value = {"run_id": "0" * 64, "admission_id": "1" * 64}
            artifact = study.envelope(path, value)
            study.validate_envelope(artifact, path, value)
            for key in ("artifact_id", "project_id", "payload_path", "payload_schema", "evidence_class"):
                changed = deepcopy(artifact)
                changed[key] = "wrong"
                with self.assertRaisesRegex(ValueError, "identity"):
                    study.validate_envelope(changed, path, value)


if __name__ == "__main__":
    unittest.main()
