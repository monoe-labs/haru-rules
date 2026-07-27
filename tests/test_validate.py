import unittest

from scripts import validate


class ValidatorTests(unittest.TestCase):
    def test_current_sources_are_valid(self):
        self.assertEqual(validate.main(), 0)

    def test_url_is_rejected_as_domain(self):
        errors = []
        validate.validate_domain(
            "https://example.com",
            "domain",
            "test",
            errors,
        )
        self.assertTrue(errors)

    def test_uppercase_domain_is_rejected(self):
        errors = []
        validate.validate_domain(
            "Example.COM",
            "domain",
            "test",
            errors,
        )
        self.assertTrue(errors)

    def test_ipv6_is_rejected_for_ip_cidr(self):
        errors = []
        validate.validate_cidr(
            "2001:db8::/32",
            "ip-cidr",
            "test",
            errors,
        )
        self.assertTrue(errors)

    def test_unknown_field_is_rejected(self):
        errors = []
        validate.check_fields(
            {"name": "example", "unexpected": True},
            {"name"},
            {"name"},
            "test",
            errors,
        )
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
