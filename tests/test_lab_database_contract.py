"""Regression tests for LAB database contract (v1.3.3). Stdlib only."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tc_net_cert.config import release_sync
from tc_net_cert.config.release_sync import validate_wheel_artifact
from tc_net_cert.storage.runs import run_synced_in_cloud, validation_number
from tc_net_cert.storage.ont_erp_contract import (
    ONT_MEASUREMENT_KEY,
    prepare_report_json_for_erp,
    report_json_has_certificate_sheet,
    resolve_erp_kind,
    should_keep_existing_report_json,
)
from tc_net_cert.storage.supabase_runs import (
    ONT_UPSERT_RUN_ID_PATTERN,
    SaveRunResult,
    _ONT_REPORT_JSON_UPDATE,
    _ont_run_ids_query,
    cloud_storage_label,
    merge_cloud_sync_into_report,
)


class TestErpOntContract(unittest.TestCase):
    def test_measurement_key_latest(self) -> None:
        self.assertEqual(ONT_MEASUREMENT_KEY, "latest")

    def test_resolve_kind_emta_from_model(self) -> None:
        self.assertEqual(resolve_erp_kind({"model": "CG-2200", "device_type": ""}), "emta")

    def test_resolve_kind_explicit(self) -> None:
        self.assertEqual(resolve_erp_kind({"kind": "ont"}), "ont")

    def test_prepare_report_json_enriches_ids(self) -> None:
        payload = prepare_report_json_for_erp(
            {"dut": {"serial": "X"}},
            validation_number="LAB-002-0001",
            local_run_id="TC-0001",
            station="LAB-002",
        )
        self.assertIsNotNone(payload)
        assert payload is not None
        self.assertEqual(payload["validation_number"], "LAB-002-0001")
        self.assertEqual(payload["run_id"], "TC-0001")
        self.assertEqual(payload["station"], "LAB-002")

    def test_stub_does_not_replace_rich_report(self) -> None:
        rich = {"certificate_sheet": {"rows": [{"name": "a"}]}, "dut": {"serial": "1"}}
        stub = {"dut": {"serial": "1"}}
        self.assertTrue(should_keep_existing_report_json(existing=rich, incoming=stub))
        self.assertFalse(should_keep_existing_report_json(existing=stub, incoming=rich))

    def test_sql_guard_certificate_sheet(self) -> None:
        self.assertIn("certificate_sheet", _ONT_REPORT_JSON_UPDATE)
        self.assertTrue(report_json_has_certificate_sheet({"certificate_sheet": {}}))


class TestOntUpsertContract(unittest.TestCase):
    def test_on_conflict_predicate_matches_documented_index(self) -> None:
        self.assertEqual(ONT_UPSERT_RUN_ID_PATTERN, "^LAB-[0-9]{3}-[0-9]{4}$")
        self.assertRegex("LAB-002-1406", ONT_UPSERT_RUN_ID_PATTERN)
        self.assertIsNone(re.fullmatch(ONT_UPSERT_RUN_ID_PATTERN, "TC-1406"))

    def test_validation_number_builder(self) -> None:
        self.assertEqual(validation_number("LAB-002", "TC-1406"), "LAB-002-1406")


class TestRunSyncedIdempotency(unittest.TestCase):
    def test_provisioned_station_ignores_foreign_tc_id(self) -> None:
        report = {"station": "LAB-002", "run_id": "TC-1612"}
        stored = {"TC-1612", "LAB-005-TC-1612"}
        self.assertFalse(run_synced_in_cloud("TC-1612", report, stored, station="LAB-002"))

    def test_provisioned_station_matches_lab_validation_id(self) -> None:
        report = {"station": "LAB-002", "run_id": "TC-1612"}
        stored = {"LAB-002-1612"}
        self.assertTrue(run_synced_in_cloud("TC-1612", report, stored, station="LAB-002"))

    def test_two_stations_same_local_tc_number(self) -> None:
        report_a = {"station": "LAB-002", "run_id": "TC-0099"}
        report_b = {"station": "LAB-005", "run_id": "TC-0099"}
        stored = {"LAB-002-0099", "LAB-005-0099"}
        self.assertTrue(run_synced_in_cloud("TC-0099", report_a, stored))
        self.assertTrue(run_synced_in_cloud("TC-0099", report_b, stored))


class TestFilteredRunIdQueries(unittest.TestCase):
    def test_station_scoped_sql(self) -> None:
        sql, params = _ont_run_ids_query("LAB-002")
        self.assertIn("lab_pattern", params)
        self.assertEqual(params["lab_pattern"], "^LAB-002-[0-9]{4}$")
        self.assertIn("%(station)s", sql)

    def test_bounded_default_sql(self) -> None:
        sql, params = _ont_run_ids_query("")
        self.assertEqual(params, {})
        self.assertIn("^LAB-[0-9]{3}-[0-9]{4}$", sql)
        self.assertIn("^TC-[0-9]{4,}$", sql)


class TestCloudStorageLabels(unittest.TestCase):
    def test_never_claim_erp_when_skipped(self) -> None:
        label = cloud_storage_label(
            ont_synced=True,
            cloud_sync={"ont_runs": True, "lab_cert_skipped": True},
        )
        self.assertEqual(label, "ont_runs")
        self.assertNotIn("ERP", label)

    def test_erp_only_when_lab_cert_synced(self) -> None:
        label = cloud_storage_label(
            ont_synced=True,
            cloud_sync={"lab_certification_runs": True},
        )
        self.assertEqual(label, "ONT+ERP")


class TestSaveRunResult(unittest.TestCase):
    def test_ok_requires_ont_not_erp(self) -> None:
        self.assertTrue(SaveRunResult(ont_synced=True, lab_cert_skipped=True).ok)
        self.assertFalse(SaveRunResult(error="fail", ont_synced=True).ok)


class TestMergeCloudSync(unittest.TestCase):
    def test_writes_cloud_sync_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_text(json.dumps({"run_id": "TC-0001"}) + "\n", encoding="utf-8")
            merge_cloud_sync_into_report(
                path,
                SaveRunResult(ont_synced=True, lab_cert_skipped=True),
                validation_number="LAB-002-0001",
            )
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(payload["cloud_sync"]["ont_runs"])
            self.assertFalse(payload["cloud_sync"]["lab_certification_runs"])
            self.assertTrue(payload["cloud_sync"]["lab_cert_skipped"])
            self.assertTrue(payload["cloud_sync"]["erp_report_json"])


class TestWheelArtifactValidation(unittest.TestCase):
    def test_accepts_canonical_github_url(self) -> None:
        url = "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.3/tc_net_cert-1.3.3-py3-none-any.whl"
        self.assertEqual(validate_wheel_artifact(url=url, version="1.3.3"), "")

    def test_rejects_mismatched_basename(self) -> None:
        url = "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.3/tc_net_cert-1.3.2-py3-none-any.whl"
        self.assertNotEqual(validate_wheel_artifact(url=url, version="1.3.3"), "")


class TestReleaseSync42P01(unittest.TestCase):
    def test_skips_database_when_schema_cached_absent(self) -> None:
        release_sync._lab_releases_available = False
        with mock.patch("psycopg.connect") as connect_mock:
            result = release_sync._fetch_from_database(Path("x"), "lab")
        self.assertEqual(result, {})
        connect_mock.assert_not_called()

    def test_manifest_wins_before_database(self) -> None:
        env = Path(tempfile.mkdtemp()) / "supabase.env"
        env.write_text("password=x\npooler_host=h\npooler_user=u\n", encoding="utf-8")
        offer = {
            "version": "9.9.9",
            "url": "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v9.9.9/tc_net_cert-9.9.9-py3-none-any.whl",
            "sha256": "abc",
        }
        with mock.patch.object(release_sync, "_fetch_manifest_url", return_value=offer):
            with mock.patch.object(release_sync, "_fetch_from_database") as db_mock:
                with mock.patch.object(release_sync, "write_cached_offer"):
                    out = release_sync.sync_release_offer(env_path=env, current_version="1.0.0")
        self.assertTrue(out["ok"])
        self.assertEqual(out["source"], "manifest")
        db_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()