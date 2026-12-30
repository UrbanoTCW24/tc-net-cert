import unittest

from tc_net_cert.fleet.manifest_verify import verify_offer


class TestFleetManifestVerify(unittest.TestCase):
    def test_valid_offer(self) -> None:
        offer = {
            "version": "1.3.6",
            "url": "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.6/tc_net_cert-1.3.6-py3-none-any.whl",
            "sha256": "a" * 64,
        }
        ver, url, sha = verify_offer(offer)
        self.assertEqual(ver, "1.3.6")
        self.assertIn("1.3.6", url)
        self.assertEqual(len(sha), 64)

    def test_rejects_mismatch(self) -> None:
        offer = {
            "version": "9.9.9",
            "url": "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.6/tc_net_cert-1.3.6-py3-none-any.whl",
            "sha256": "b" * 64,
        }
        with self.assertRaises(ValueError):
            verify_offer(offer)


if __name__ == "__main__":
    unittest.main()