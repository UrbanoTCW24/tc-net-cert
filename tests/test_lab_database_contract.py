"""Regression tests for LAB database contract (v1.3.2). Stdlib only."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tc_net_cert.config import release_sync
from tc_net_cert.storage.runs import run_synced_in_cloud, validation_number
from tc_net_cert.storage.supabase_runs import (
    ONT_UPSERT_RUN_ID_PATTERN,
    SaveRunResult,
    _ont_run_ids_query,
    cloud_storage_label,
    merge_cloud_sync_into_report,
)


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
        offer = {"version": "9.9.9", "url": "https://example/w.whl", "sha256": "abc"}
        with mock.patch.object(release_sync, "_fetch_manifest_url", return_value=offer):
            with mock.patch.object(release_sync, "_fetch_from_database") as db_mock:
                out = release_sync.sync_release_offer(env_path=env, current_version="1.0.0")
        self.assertTrue(out["ok"])
        self.assertEqual(out["source"], "manifest")
        db_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()