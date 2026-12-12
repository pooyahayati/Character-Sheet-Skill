"""Exercise the production entry points with a new subject after a different delivery."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from PIL import Image, ImageDraw

from human_fixture import create_human_job, simulate_release, tool


class ProductionGateTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.path = create_human_job(self.root, "full-body", "Essential")
        self.plan = tool.read_json(self.path)
        self.out = self.root / "output"
        self.key = "rb-standing-front"
        self.plan["views"][self.key]["direction"] = "Hold the agreed neutral stance."

    def cli(self, *args):
        self.path.write_bytes(tool.encoded(self.plan))
        return subprocess.run([sys.executable, "-B", tool.__file__, *map(str, args)], cwd=self.root,
                              env=dict(os.environ, PYTHONIOENCODING="utf-8"), capture_output=True, encoding="utf-8")

    def test_new_subject_without_choice_never_reaches_a_production_output(self):
        listing = self.cli("list-levels", "full-body")
        self.assertEqual(listing.returncode, 0, listing.stderr)
        for tier, count in (("Essential", 4), ("Standard", 7), ("Master", 13)):
            self.assertIn(f"{tier}\t{count}\t0", listing.stdout)
        for reply in ("", "Prepare the next film character sheet too.", "Which level is Essential?",
                      "Standard", "I don't want Essential", "Make a sheet for the film The Essential"):
            self.plan["level_reply"] = reply
            with self.subTest(reply=reply):
                result = self.cli("prepare", self.path, "--out", self.out)
                self.assertEqual(result.returncode, 1)
                self.assertIn("user's choice", result.stderr)
        del self.plan["level"]
        for args in (("view-prompt", self.path, self.key), ("pack", self.path, "old-review.json", "--out", self.out)):
            result = self.cli(*args)
            self.assertEqual(result.returncode, 1)
            self.assertFalse(result.stdout)
            self.assertIn("Choose Essential", result.stderr)
        self.assertFalse(self.out.exists())

    def test_missing_back_view_cannot_be_prompted_as_a_capture_or_unapproved_reconstruction(self):
        key = "rb-standing-back"
        view = self.plan["views"][key]
        view["direction"] = "Hold the neutral standing pose with the back facing the camera."
        photo = self.plan["photo_checks"][view["references"][0]]
        photo["shows"] = [self.key]
        result = self.cli("view-prompt", self.path, key)
        self.assertIn("No assessed reference shows this view", result.stderr)
        self.assertFalse(result.stdout)
        self.plan["purpose"] = "concept-preview"
        view.update(evidence="approved-estimate", origin="generated")
        result = self.cli("view-prompt", self.path, key)
        self.assertIn("needs explicit approval", result.stderr)
        self.assertFalse(result.stdout)

    def test_resolved_identity_and_current_owner_choice_unlock_the_studio_prompt(self):
        self.plan["subject_conflict"] = {"requested": "Film appearance in 2011", "sourced": "Film appearance in 2001",
                                         "selected": "Film appearance in 2001", "reply": ""}
        self.plan.update(level_reply="۱", level_options={"Essential": "۱", "Standard": "۲", "Master": "۳"})
        for action in (("view-prompt", self.path, self.key), ("prepare", self.path, "--out", self.out)):
            result = self.cli(*action)
            self.assertIn("Resolve the subject conflict", result.stderr)
            self.assertFalse(result.stdout)
        self.assertFalse(self.out.exists())
        self.plan["subject_conflict"].update(reply="Use Film appearance in 2001.", field="appearance-epoch")
        self.plan["specifications"]["appearance-epoch"]["value"] = "Film appearance in 2001"
        original_options = self.plan["level_options"]
        self.plan.update(level_reply="Master", level_options={"Essential": "Master", "Standard": "Standard", "Master": "Essential"})
        self.assertIn("labels must match", self.cli("view-prompt", self.path, self.key).stderr)
        self.plan["level_options"] = original_options
        self.plan["level_reply"] = "۳"
        self.assertIn("user's choice", self.cli("view-prompt", self.path, self.key).stderr)
        self.plan["level_reply"] = "۱"
        result = self.cli("view-prompt", self.path, self.key)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Hold the agreed neutral stance.", result.stdout)
        self.assertIn("#D6D6D6", result.stdout)
        self.assertFalse(self.out.exists())

    def test_explicit_multilevel_or_persian_choice_belongs_to_the_selected_tier(self):
        for tier in ("Essential", "Standard", "Master"):
            for reply in ("در سه سطح خروجی‌ها را نشان بده", "All three levels: Essential, Standard and Master"):
                with self.subTest(tier=tier, reply=reply):
                    tool.check_intake(dict(level=tier, level_reply=reply))
        tool.check_intake(dict(level="Master", level_reply="سطح جامع و پیشرفته"))
        with self.assertRaisesRegex(ValueError, "user's choice"):
            tool.check_intake(dict(level="Master", level_reply="سطح کامل"))

    def test_corner_patches_gray_frame_and_gray_floor_do_not_certify_the_scene(self):
        view = self.plan["views"][self.key]
        path = self.root / view["master"]
        for defect in ("corners", "frame", "wide frame", "floor"):
            with self.subTest(defect=defect):
                im = Image.new("RGB", (144, 144), "#392D26")
                pen = ImageDraw.Draw(im)
                if defect == "corners":
                    for x in (3, 139):
                        for y in (3, 139):
                            pen.rectangle((x-3, y-3, x+3, y+3), fill="#D6D6D6")
                elif defect in {"frame", "wide frame"}:
                    pen.rectangle((0, 0, 143, 143), outline="#D6D6D6", width=30 if defect == "wide frame" else 6)
                else:
                    pen.rectangle((0, 72, 143, 143), fill="#D6D6D6")
                im.save(path)
                self.assertIn("agreed neutral gray: " + self.key, self.cli("prepare", self.path, "--out", self.out).stderr)
                self.assertFalse(self.out.exists())
                if defect == "wide frame":
                    view["background_points"] = [[12, 12], [12, 80], [125, 61], [125, 125]]
                    self.assertIn("agreed neutral gray: " + self.key, self.cli("prepare", self.path, "--out", self.out).stderr)
                    del view["background_points"]

    def test_tightly_framed_subject_can_use_verified_gaps_without_widening_the_canvas(self):
        view = self.plan["views"][self.key]
        # A rounded silhouette leaves narrow visible side gaps and has no rectangular source corners.
        original = Image.new("RGB", (144, 144), "#D6D6D6")
        ImageDraw.Draw(original).rounded_rectangle((5, 5, 138, 138), radius=8, fill="#29313a")
        original.save(self.root / view["master"])
        view["background_points"] = [[2, 15], [2, 75], [141, 65], [141, 126]]
        result = self.cli("prepare", self.path, "--out", self.out)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_entire_dark_body_or_face_in_a_native_gray_mount_fails_inside_the_mount(self):
        for key in (self.key, "rb-face-front"):
            with self.subTest(key=key):
                view = self.plan["views"][key]
                native = self.root / view["native_source"]
                original = native.read_bytes()
                subject = Image.new("RGB", (110, 110), "#161316")
                subject.save(native)
                mounted = Image.new("RGB", (144, 144), "#D6D6D6")
                mounted.paste(subject, (17, 17))
                mounted.save(self.root / "mounted.png")
                view.update(master="mounted.png", content_box=[17, 17, 110, 110])
                self.assertIn("agreed neutral gray: " + key, self.cli("prepare", self.path, "--out", self.out).stderr)
                self.assertFalse(self.out.exists())
                native.write_bytes(original)
                view["master"] = view["native_source"]
                del view["content_box"]

    def test_reviewed_proof_precedes_owner_approval_and_verified_zip(self):
        result = self.cli("prepare", self.path, "--out", self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        review = Path(result.stdout.strip())
        self.assertIn("Unfinished or failed master review", self.cli("reviewed-proof", self.path, review).stderr)
        simulate_release(review)
        record = tool.read_json(review)
        owner = record.pop("owner")
        entry = record["views"][self.key]["board"]
        entry["status"] = "pending"
        review.write_bytes(tool.encoded(record))
        self.assertIn("Unfinished or failed board review", self.cli("reviewed-proof", self.path, review).stderr)
        entry["status"] = "pass"
        review.write_bytes(tool.encoded(record))
        result = self.cli("reviewed-proof", self.path, review)
        self.assertEqual(result.returncode, 0, result.stderr)
        board = Path(result.stdout.strip()).read_bytes()
        result = self.cli("pack", self.path, review, "--out", self.root / "delivery")
        self.assertIn("owner's approval", result.stderr)
        self.assertFalse((self.root / "delivery").exists())
        record["owner"] = owner
        review.write_bytes(tool.encoded(record))
        result = self.cli("pack", self.path, review, "--out", self.root / "delivery")
        self.assertEqual(result.returncode, 0, result.stderr)
        with ZipFile(result.stdout.strip()) as archive:
            self.assertEqual(archive.read(next(n for n in archive.namelist() if n.startswith("sheet/"))), board)
            self.assertEqual(len([n for n in archive.namelist() if n.startswith("views/")]), 4)
