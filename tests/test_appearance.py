"""Exercise photo-driven human scopes and the revised sheet using synthetic captures."""
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from human_fixture import create_human_job, simulate_release, tool


class AppearanceTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.path = create_human_job(self.root, "performance", "Master",
                                     ["nails:left-hand", "wearable:left-ear-hoop", "garment:outer-wrap"])
        self.plan = tool.read_json(self.path)
        self.plan["presentation"].update(layout="landscape", layout_version=3)
        self.plan["credit"] = "Example source credit for this synthetic fixture."
        self.records = self.plan["appearance_details"] = {}
        self.names = {
            "hp-upper-fabric": "Dress bodice texture", "hp-lower-fabric": "Dress skirt texture",
            "hp-hair-detail": "Center hair part", "hp-footwear-detail": "Black flats",
            "hp-garment-fit": "Dress silhouette", "add-nail-detail-left-hand": "Plum manicure",
            "add-wearable-detail-left-ear-hoop": "Left ear hoop", "add-garment-detail-outer-wrap": "Outer wrap"}
        for code, title in self.names.items():
            spec = "look-"+code
            view = self.plan["views"][code]
            ref = view["references"][0]
            view["title"] = title
            self.plan["specifications"][spec] = {"status": "documented", "value": title,
                                                 "reference": ref, "region": "Marker"}
            self.records[code] = {"action": "include", "title": title, "specification": spec,
                                  "reference": ref, "region": "Marked region in synthetic target."}

    def prepare(self):
        self.path.write_bytes(tool.encoded(self.plan))
        return tool.prepare(self.path, self.root/"proof")

    def drop_view(self, code):
        self.plan["approved_views"].remove(code)
        del self.plan["views"][code]

    def test_dress_with_manicure_and_hoop_packages_exact_conditional_files(self):
        lower, upper = "hp-lower-fabric", "hp-upper-fabric"
        self.drop_view(lower)
        self.records[lower].update(action="covered", reference=self.records[upper]["reference"])
        self.plan["photo_checks"][self.records[upper]["reference"]]["shows"].append(lower)
        self.plan["covered_by"] = {lower: {"view": upper, "reason": "Continuous fabric in this fixture.",
                                          "reply": "Simulated approval of one resolved dress texture."}}
        shoe = "hp-footwear-detail"
        self.drop_view(shoe)
        del self.plan["specifications"]["look-"+shoe]
        self.records[shoe] = {"action": "not-applicable", "reason": "The fixture uses a barefoot look.",
                              "reply": "Private simulated confirmation of bare feet."}
        proof = simulate_release(self.prepare())
        with ZipFile(tool.pack(self.path, proof, self.root/"release")) as archive:
            data = json.loads(archive.read("manifest.json"))
            board = ET.fromstring(archive.read(data["sheet"]))
            self.assertEqual(len(data["views"]), 29)
            self.assertEqual(data["level_name"], "Master")
            self.assertEqual(set(data["approved_views"]), set(self.plan["views"]))
            self.assertEqual(data["covered_by"][lower], upper)
            self.assertEqual(data["appearance_details"][shoe], {"action": "not-applicable"})
            self.assertNotIn(b"Private simulated", archive.read("manifest.json"))
            meta = json.loads(board.find("{*}metadata").text)
            self.assertEqual(meta["credit"], self.plan["credit"])
            self.assertFalse(any(t.text == self.plan["credit"] for t in board.findall(".//{*}text")))
            self.assertIsNone(board.find(".//{*}g[@data-panel='production-notes']"))
            self.assertEqual({r["file"] for r in meta["views"]}, {r["file"] for r in data["views"]})
            for row in data["views"]:
                code = row["id"]
                tile = board.find(f".//{{*}}g[@data-view-id='{code}']")
                self.assertIn(row["title"], tile.find("{*}title").text)
                self.assertEqual(archive.read(row["file"]), (self.root/self.plan["views"][code]["master"]).read_bytes())
                if code in self.names:
                    self.assertEqual(row["title"], self.names[code])
                    self.assertEqual(data["appearance_details"][code]["title"], row["title"])
            nail = next(r for r in data["views"] if r["id"] == "add-nail-detail-left-hand")
            self.assertEqual(nail["section"], "Appearance Details")
            self.assertEqual(data["specifications"]["look-"+nail["id"]]["value"], "Plum manicure")
            self.assertTrue(nail["file"].endswith("__add-nail-detail-left-hand__v01.png"))

    def test_no_scope_can_guess_hidden_nails_or_drop_a_core_angle_as_inapplicable(self):
        code = "add-nail-detail-left-hand"
        record = self.records.pop(code)
        with self.assertRaisesRegex(ValueError, "Resolve the appearance details"):
            self.prepare()
        self.records[code] = record
        ref = record.pop("reference")
        with self.assertRaisesRegex(ValueError, "photograph or actual owner answer"):
            self.prepare()
        record["reference"] = ref
        self.plan["photo_checks"][ref]["status"] = "retake"
        with self.assertRaisesRegex(ValueError, "usable reference"):
            self.prepare()
        self.plan["photo_checks"][ref]["status"] = "usable"
        self.records["rb-standing-back"] = {"action": "not-applicable", "reply": "Simulated reply"}
        self.drop_view("rb-standing-back")
        with self.assertRaisesRegex(ValueError, "Resolve the appearance details"):
            self.prepare()
        del self.records["rb-standing-back"]
        with self.assertRaisesRegex(ValueError, "Missing required views"):
            self.prepare()

    def test_absence_and_shared_texture_require_their_own_evidence(self):
        shoe = "hp-footwear-detail"
        first = self.records[shoe]
        self.records[shoe] = {"action": "not-applicable", "reason": "Feet outside the supplied photo."}
        with self.assertRaisesRegex(ValueError, "photograph or actual owner answer"):
            self.prepare()
        self.records[shoe] = first
        lower, upper = "hp-lower-fabric", "hp-upper-fabric"
        self.drop_view(lower)
        self.records[lower]["action"] = "covered"
        self.plan["covered_by"] = {lower: {"view": upper, "reason": "Proposed dress crop.", "reply": "Simulated approval."}}
        with self.assertRaisesRegex(ValueError, "shows this view"):
            self.prepare()

    def test_narrower_panel_retains_readable_type_and_older_proof(self):
        self.plan["presentation"].update(layout_version=1, layout_reply="Compare both layouts.")
        old = ET.parse(next(self.prepare().parent.glob("*.svg")))
        self.plan["presentation"]["layout_version"] = 2
        new = ET.parse(next(self.prepare().parent.glob("*.svg")))
        def fraction(doc):
            page_width = int(doc.getroot().get("viewBox").split()[2])
            rect = doc.find(".//{*}g[@data-panel='specifications']/{*}rect")
            return int(rect.get("width"))/(page_width-64)
        self.assertAlmostEqual(fraction(new)/fraction(old), .8, delta=.003)
        self.assertIsNotNone(old.find(".//{*}g[@data-panel='production-notes']"))
        self.assertIsNone(new.find(".//{*}g[@data-panel='production-notes']"))
        values = new.findall(".//{*}g[@data-panel='specifications']/{*}text[@data-field]")
        self.assertTrue(any(int(x.get("font-size")) == 22 for x in values))
