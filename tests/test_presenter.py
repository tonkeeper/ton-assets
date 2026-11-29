import csv
import tempfile
import unittest
from pathlib import Path

from to_review.models import AssetData
from to_review.presenter import add_blacklist, generate_to_review_html


class PresenterTests(unittest.TestCase):
    def test_html_escapes_untrusted_fields_and_uses_safe_website_links(self):
        asset = AssetData(
            "EQDCH6vT0MvVp0bBYNjoONpkgb51NMPNOJXFQWG54XoIAs5Y",
            'https://tonviewer.com/address?x="quoted"',
            '<script>alert("name")</script>',
            'category"><img src=x>',
            "javascript:alert(1)",
            '<svg onload="alert(1)">',
        )
        with tempfile.TemporaryDirectory() as temporary_dir:
            page_path = Path(temporary_dir) / "review.html"
            generate_to_review_html([asset], page_path)
            page = page_path.read_text(encoding="utf-8")

        self.assertIn("&lt;script&gt;alert(&quot;name&quot;)&lt;/script&gt;", page)
        self.assertIn("category&quot;&gt;&lt;img src=x&gt;", page)
        self.assertIn("&lt;svg onload=&quot;alert(1)&quot;&gt;", page)
        self.assertNotIn('href="javascript:', page)
        self.assertIn("javascript:alert(1)", page)  # shown as text, not linked
        self.assertNotIn('onload="alert(1)"', page)

    def test_http_website_is_linked_and_escaped(self):
        asset = AssetData(
            "address",
            "https://tonviewer.com/address",
            "name",
            "category",
            'https://example.org/?q="unsafe"',
            "description",
        )
        with tempfile.TemporaryDirectory() as temporary_dir:
            page_path = Path(temporary_dir) / "review.html"
            generate_to_review_html([asset], page_path)
            page = page_path.read_text(encoding="utf-8")

        self.assertIn('href="https://example.org/?q=&quot;unsafe&quot;"', page)
        self.assertIn('rel="noopener noreferrer"', page)

    def test_blacklist_append_is_unique_and_preserves_existing_rows(self):
        address_a = "EQDCH6vT0MvVp0bBYNjoONpkgb51NMPNOJXFQWG54XoIAs5Y"
        address_b = "EQDiyZMUXvdnRYFUk3_R5uPdsR2ROI9mes_1S-jL1tIQDhDK"
        asset_a = AssetData(address_a, "", "", "", "", "")
        asset_b = AssetData(address_b, "", "", "", "", "")

        with tempfile.TemporaryDirectory() as temporary_dir:
            path = Path(temporary_dir) / "blacklist.csv"
            path.write_text(f"{address_a}\n\n", encoding="utf-8")
            add_blacklist([asset_a, asset_b, asset_b], path)
            with path.open(encoding="utf-8", newline="") as source:
                rows = list(csv.reader(source))

        self.assertEqual(rows, [[address_a], [address_b]])


if __name__ == "__main__":
    unittest.main()
