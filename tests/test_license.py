from __future__ import annotations

import unittest

from one_click.L0_models import LicenseArtifact
from one_click.L1_license import LicenseBuilder, LicenseError


class LicenseBuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.builder = LicenseBuilder()

    def test_build_and_verify_round_trip(self) -> None:
        artifact = self.builder.build(
            name="ROLE_A",
            workgroup="WORKGROUP",
            machine_id="ABCD-01234567-89ABCDEF",
        )
        parsed = self.builder.verify(artifact)
        self.assertEqual("ROLE_A", parsed["nam"])
        self.assertEqual("WORKGROUP", parsed["dom"])
        self.assertEqual(1, parsed["hwi"]["platform"])
        self.assertEqual("ABCD-01234567-89ABCDEF", parsed["hwi"]["machineid"])

    def test_tampered_check_character_is_rejected(self) -> None:
        artifact = self.builder.build("ROLE_A", "WORKGROUP", "ABCD-01234567-89ABCDEF")
        bad_char = "A" if artifact.code[1] != "A" else "B"
        tampered = LicenseArtifact(
            artifact.code[0] + bad_char + artifact.code[2:],
            artifact.name,
            artifact.workgroup,
            artifact.machine_id,
            artifact.payload,
        )
        with self.assertRaises(LicenseError):
            self.builder.verify(tampered)

    def test_empty_name_is_rejected(self) -> None:
        with self.assertRaises(LicenseError):
            self.builder.build("", "WORKGROUP", "ABCD-01234567-89ABCDEF")


if __name__ == "__main__":
    unittest.main()
