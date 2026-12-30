import unittest

from tc_net_cert.fleet.agent_register import normalize_release_manifest_url

PILOT = (
    "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/"
    "release/1.3.3/release/fleet-manifest.pilot.json"
)


class TestFleetManifestNormalize(unittest.TestCase):
    def test_empty_uses_pilot(self) -> None:
        url, changed = normalize_release_manifest_url("")
        self.assertEqual(url, PILOT)
        self.assertTrue(changed)

    def test_legacy_pinned_134(self) -> None:
        old = (
            "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/"
            "release/1.3.3/release/fleet-manifest.pilot-1.3.4.json"
        )
        url, changed = normalize_release_manifest_url(old)
        self.assertEqual(url, PILOT)
        self.assertTrue(changed)

    def test_permanent_unchanged(self) -> None:
        url, changed = normalize_release_manifest_url(PILOT)
        self.assertEqual(url, PILOT)
        self.assertFalse(changed)


if __name__ == "__main__":
    unittest.main()