"""Verify sectioned human production sheets and gray independent images through the packager."""
import json
import struct
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageCms, ImageDraw, PngImagePlugin

from human_fixture import create_human_job, simulate_release, tool


class PresentationTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.path = create_human_job(self.root, "performance", "Essential")
        self.plan = tool.read_json(self.path)

    def prepare(self):
        self.path.write_bytes(tool.encoded(self.plan))
        return tool.prepare(self.path, self.root/"proof")

    def test_performance_levels_routed_to_separate_reviewed_files(self):
        groups = {"Full Body Turnaround", "Expression Sheet", "Pose Sheet", "Hand Gestures",
                  "Wardrobe and Accessories"}
        guide_path = Path(tool.__file__).resolve().parents[1]/"assets"/"performance-levels.svg"
        guide = ET.parse(guide_path)
        previous = set()
        for tier, count in (("Essential", 8), ("Standard", 19), ("Master", 28)):
            path = create_human_job(self.root/tier, "performance", tier)
            plan = tool.read_json(path)
            plan["presentation"]["layout"] = "landscape"
            path.write_bytes(tool.encoded(plan))
            proof = simulate_release(tool.prepare(path, self.root/tier/"proof"))
            with ZipFile(tool.pack(path, proof, self.root/tier/"export")) as archive:
                manifest = json.loads(archive.read("manifest.json"))
                views = manifest["views"]
                self.assertEqual(len(views), count)
                self.assertLess(previous, set(manifest["approved_views"]))
                column = guide.find(f".//{{*}}g[@data-level='{tier}']")
                listed = {n.get("data-view") for n in column.findall("{*}text[@data-view]")}
                self.assertEqual(listed, set(manifest["approved_views"])-previous)
                self.assertEqual(int(column.get("data-count")), count)
                previous = set(manifest["approved_views"])
                board = ET.fromstring(archive.read(manifest["sheet"]))
                images = {n.get("data-view"): n.get("data-section") for n in board.findall(".//{*}image")}
                self.assertEqual(images, {r["id"]:r["section"] for r in views})
                self.assertEqual(set(images.values()), groups if tier == "Essential" else groups | {"Head Details"})
                self.assertEqual(len(archive.namelist()), count+2)
                self.assertGreater(int(board.get("width")), int(board.get("height")))
                table = board.find(".//{*}g[@data-panel='specifications']")
                self.assertIn("Locked Character Identity", [n.text for n in table.findall("{*}text")])
                for row in views:
                    tile = board.find(f".//{{*}}g[@data-view-id='{row['id']}']")
                    self.assertEqual(tile.get("data-file"), row["file"])
                    self.assertIn(Path(row["file"]).name, tile.find("{*}title").text)
                self.assertEqual(manifest["locked_identity"]["variant"], "sitting-a")
                self.assertEqual(sum(r["section"] == "Pose Sheet" for r in views),
                                 {"Essential": 1, "Standard": 2, "Master": 3}[tier])
                self.assertEqual(sum(r["section"] == "Expression Sheet" for r in views),
                                 {"Essential": 2, "Standard": 5, "Master": 5}[tier])
                if tier == "Master":
                    self.assertEqual(list(images.values()).count("Full Body Turnaround"), 8)
                    for section in ("Head Details", "Hand Gestures", "Wardrobe and Accessories"):
                        self.assertEqual(list(images.values()).count(section), 4)

    def test_specialist_views_remain_available_and_older_proofs_pack(self):
        basic = tool.required_views("performance", "Master", [])
        extended = tool.required_views("performance", "Master", [], include_optional=True)
        extras = extended.keys()-basic.keys()
        self.assertEqual(len(extras), 14)
        self.assertEqual(sum(code.startswith("hp-micro-") for code in extras), 8)
        full_body = tool.required_views("full-body", "Master", [])
        self.assertEqual(len(full_body), 13)
        self.assertEqual(len(full_body.keys() & extras), 2)
        path = create_human_job(self.root/"earlier", "performance", "Master", include_optional=True)
        proof = simulate_release(tool.prepare(path, self.root/"earlier-proof"))
        with ZipFile(tool.pack(path, proof, self.root/"earlier-package")) as archive:
            data = json.loads(archive.read("manifest.json"))
            self.assertEqual(set(data["approved_views"]), set(extended))
            self.assertEqual(len(data["views"]), 42)

    def test_landscape_groups_cover_every_recorded_specification(self):
        style = self.plan["presentation"]
        style["layout"] = "landscape"
        row = {"label": "Wardrobe and appearance", "value": "Native test targets", "fields": ["color"]}
        style["specification_groups"] = [{"basis": "Recorded fixture", "rows": [row]}]
        with self.assertRaisesRegex(ValueError, "Cover all non-pixel"):
            self.prepare()
        with self.assertRaisesRegex(ValueError, "approved specification"):
            row["fields"] = sorted(set(self.plan["specifications"])-{"master-pixels"})
            self.prepare()
        style["specification_groups"][0]["rows"] = [
            {"label": k.capitalize(), "fields": [k]} for k in row["fields"]]
        row = style["specification_groups"][0]["rows"][0]
        style["captions"] = {"hp-pose-relaxed": "Relaxed pose"}
        proof = self.prepare()
        board = ET.parse(next(proof.parent.glob("*.svg")))
        values = board.findall(".//{*}g[@data-panel='specifications']/{*}text")
        self.assertTrue(any(x.text == "Test sitting A" and int(x.get("font-size")) >= 22 for x in values))
        plate = board.find(".//{*}g[@data-view-id='hp-pose-relaxed']")
        self.assertIn("Relaxed pose", [x.text for x in plate.findall("{*}text")])
        row["fields"].append("color")
        with self.assertRaisesRegex(ValueError, "Map each specification field once"):
            self.prepare()

    def test_gray_required_in_independent_master_and_approved_by_owner(self):
        presentation = self.plan["presentation"]
        presentation["reply"] = ""
        with self.assertRaisesRegex(ValueError, "Confirm the neutral gray"):
            self.prepare()
        presentation["reply"] = "Fixture approves this gray."
        presentation["background"] = "#D6D6C1"
        with self.assertRaisesRegex(ValueError, "neutral gray"):
            self.prepare()
        presentation["background"] = "#D6D6D6"
        view = self.plan["views"]["rb-standing-front"]
        source = self.root/view["master"]
        with Image.open(source) as im:
            subject = im.crop((34, 34, 108, 108))
        changed = Image.new("RGB", (144, 144), "ivory")
        changed.paste(subject, (34, 34))
        changed.save(source)
        with self.assertRaisesRegex(ValueError, "agreed neutral gray: rb-standing-front"):
            self.prepare()
        changed = Image.new("RGBA", (144, 144), (214, 214, 214, 255))
        ImageDraw.Draw(changed).point((75, 76), fill=(40, 50, 60, 0))
        changed.save(source)
        with self.assertRaisesRegex(ValueError, "Flatten transparency"):
            self.prepare()

    def test_locked_human_render_rejects_rewording_wrong_costume_and_stale_review(self):
        key = "hp-expression-happy"
        lock_path = self.root/"identity.json"
        lock = tool.read_json(lock_path)
        view = self.plan["views"][key]
        view.update(origin="generated", evidence="approved-estimate", decision="expression-study",
                    direction="Raise both mouth corners.", submitted_prompt="sent.txt")
        self.plan["purpose"] = "concept-preview"
        choice = {"status": "approved-proposal", "value": "Illustrative happy expression",
                  "reason": "No matching capture.", "reply": "Simulated approval.", "covers": [key]}
        self.plan["specifications"]["expression-study"] = choice
        prompt = tool.human_view_prompt(self.plan, lock, key)
        sent = self.root/"sent.txt"
        sent.write_text(prompt, encoding="utf-8")
        proof = simulate_release(self.prepare())
        sent.write_text(prompt.replace("rectangular", "rounded"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "verbatim"):
            self.prepare()
        sent.write_text(prompt+"\nRevised framing.", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "verbatim"):
            self.prepare()
        sent.write_text(prompt+"\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Stale review"):
            tool.pack(self.path, proof, self.root/"export")
        self.plan["variant"] = "second-costume"
        with self.assertRaisesRegex(ValueError, "different subject or wardrobe"):
            self.prepare()
        self.plan["variant"] = lock["variant"]
        choice["covers"] = ["hp-pose-relaxed"]
        with self.assertRaisesRegex(ValueError, "must cover"):
            self.prepare()

    def test_edited_documentary_identity_invalidates_proof_and_missing_lock_blocks(self):
        proof = simulate_release(self.prepare())
        path = self.root/"identity.json"
        lock = tool.read_json(path)
        lock["appearance"] += " A changed description."
        path.write_bytes(tool.encoded(lock))
        with self.assertRaisesRegex(ValueError, "Stale review"):
            tool.pack(self.path, proof, self.root/"release")
        del self.plan["identity_lock"]
        with self.assertRaisesRegex(ValueError, "identity lock"):
            self.prepare()

    def test_color_chips_match_actual_file_and_approvals_do_not_leak(self):
        s = self.plan["presentation"]
        code = "rb-standing-front"
        s["palette"] = [dict(label="Studio target", hex="#121E00", basis="image sample", view=code, xy=[70, 70])]
        with self.assertRaisesRegex(ValueError, "Swatch differs"):
            self.prepare()
        with Image.open(self.root/self.plan["views"][code]["master"]) as im:
            s["palette"][0]["hex"] = "#"+bytes(im.getpixel((70, 70))).hex()
        s["palette"].append(dict(label="Specified accent", hex="#AD3225", basis="specified color", reply="private test approval"))
        with ZipFile(tool.pack(self.path, simulate_release(self.prepare()), self.root/"release")) as archive:
            manifest = archive.read("manifest.json")
            self.assertNotIn(b"private test approval", manifest)
            board = archive.read(next(n for n in archive.namelist() if n.endswith(".svg")))
            labels = [node.text for node in ET.fromstring(board).findall(".//{*}text")]
            self.assertIn("Color palette", labels)
            self.assertIn("#AD3225", labels)
            self.assertIn("specified color", labels)
        del s["palette"][1]["reply"]
        with self.assertRaisesRegex(ValueError, "source or owner's answer"):
            self.prepare()

    def test_matched_background_requires_exact_pixels_in_clean_patches(self):
        source = self.root/self.plan["views"]["rb-standing-front"]["master"]
        with Image.open(source) as original:
            changed = original.copy()
        painter = ImageDraw.Draw(changed)
        for x in (3, 139):
            for y in (3, 139):
                painter.rectangle((x-2, y-2, x+2, y+2), fill="#D1D1D1")
        changed.save(source)
        self.assertTrue(self.prepare().is_file())
        self.plan["presentation"]["background_mode"] = "matched"
        with self.assertRaisesRegex(ValueError, "agreed neutral gray: rb-standing-front"):
            self.prepare()
        for x in (3, 139):
            for y in (3, 139):
                painter.rectangle((x-2, y-2, x+2, y+2), fill="#D6D6D6")
        changed.save(source)
        self.assertTrue(self.prepare().is_file())

    def test_native_inset_rejects_retouch_and_wrong_margin(self):
        v = self.plan["views"]["hp-upper-fabric"]
        native = self.root/v["native_source"]
        source = Image.new("RGB", (92, 63), (196, 126, 67))
        ImageDraw.Draw(source).line((5, 5, 70, 40), fill="#556677", width=3)
        source.save(native)
        canvas = Image.new("RGB", (144, 144), "#D6D6D6")
        canvas.paste(source, (24, 40))
        v.update(master="mounted.png", content_box=[24, 40, 92, 63])
        canvas.save(self.root/"mounted.png")
        self.assertTrue(self.prepare().is_file())
        for xy in ((45, 50), (100, 4)):
            wrong = canvas.copy()
            wrong.putpixel(xy, (216, 218, 210))
            wrong.save(self.root/"mounted.png")
            with self.assertRaisesRegex(ValueError, "Native inset or gray surround differs"):
                self.prepare()

    def test_srgb_profile_and_png_transfer_curve(self):
        source = self.root/self.plan["views"]["rb-standing-front"]["master"]
        with Image.open(source) as opened:
            pixels = opened.convert("RGB")
        srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        pixels.save(source, icc_profile=srgb)
        self.assertTrue(self.prepare().is_file())
        # Preserve the sRGB name and primaries, replace each tone curve with a linear curve.
        linear = bytearray(srgb)
        tag_count, = struct.unpack_from(">I", linear, 128)
        curve = struct.pack(">4s4xIH", b"curv", 1, 256)
        for i in range(tag_count):
            entry = 132+12*i
            tag, offset, _ = struct.unpack_from(">4sII", linear, entry)
            if tag in (b"rTRC", b"gTRC", b"bTRC"):
                linear[offset:offset+len(curve)] = curve
                struct.pack_into(">I", linear, entry+8, len(curve))
        pixels.save(source, icc_profile=bytes(linear))
        with self.assertRaisesRegex(ValueError, "Convert the working image to sRGB"):
            self.prepare()
        metadata = PngImagePlugin.PngInfo()
        metadata.add(b"gAMA", struct.pack(">I", 100000))
        pixels.save(source, pnginfo=metadata)
        with self.assertRaisesRegex(ValueError, "Convert the working image to sRGB"):
            self.prepare()

    def test_unavailable_performance_source_and_changed_gray_do_not_inherit_signoff(self):
        review = simulate_release(self.prepare())
        s = self.plan["presentation"]
        s["overview"] += " Revised."
        self.path.write_bytes(tool.encoded(self.plan))
        with self.assertRaisesRegex(ValueError, "Stale review"):
            tool.pack(self.path, review, self.root/"export")
        with self.assertRaisesRegex(ValueError, "shows this view"):
            view = self.plan["views"]["hp-expression-happy"]
            ref = view["references"][0]
            self.plan["photo_checks"][ref]["shows"] = ["rb-face-front"]
            self.prepare()
