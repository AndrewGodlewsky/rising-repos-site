"""Browsers and search engines can fetch each advertised size of the mark (ADR 0013)."""

from xml.etree import ElementTree

from helpers import BuildTest, read_json
from PIL import Image


class TheIcons(BuildTest):
    def test_each_icon_has_the_sizes_the_pages_and_manifest_offer_even_without_share_images(self):
        self.build_pages("--no-share-images")
        with Image.open(self.out / "favicon.ico") as icon:
            self.assertEqual(icon.ico.sizes(), {(16, 16), (32, 32), (48, 48)})
            for size in icon.ico.sizes():
                self.assertEqual(icon.ico.getimage(size).size, size)
        svg = ElementTree.parse(self.out / "favicon.svg").getroot()
        self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(svg.get("viewBox"), "0 0 32 32")
        manifest = read_json(self.out / "site.webmanifest")
        self.assertEqual(manifest["start_url"], "/")
        self.assertEqual(
            [(icon["src"], icon["sizes"], icon["type"], icon.get("purpose", "any")) for icon in manifest["icons"]],
            [
                ("/icon-192.png", "192x192", "image/png", "any"),
                ("/icon-512.png", "512x512", "image/png", "any"),
                ("/icon-maskable-512.png", "512x512", "image/png", "maskable"),
            ],
        )
        for name, size in (
            ("favicon-96x96", 96),
            ("apple-touch-icon", 180),
            ("icon-192", 192),
            ("icon-512", 512),
            ("icon-maskable-512", 512),
        ):
            with self.subTest(name), Image.open(self.out / f"{name}.png") as image:
                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.size, (size, size))
                image.load()
                if name in ("apple-touch-icon", "icon-maskable-512"):
                    self.assertEqual(image.convert("RGBA").getchannel("A").getextrema(), (255, 255))
