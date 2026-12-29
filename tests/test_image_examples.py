import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from mcww import opts
from mcww.comfy.comfyUtils import parse_title
from mcww.comfy.workflow import Element
from mcww.ui.imageExamples import getImageExamples, loadExampleImage


class ImageExampleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        storage = patch.object(opts, "STORAGE_DIRECTORY", temp.name)
        storage.start()
        self.addCleanup(storage.stop)
        self.root = Path(temp.name)
        self.folder = self.root / "examples" / "Refs" / "Page 1"
        self.folder.mkdir(parents=True)
        self.source = self.folder / "B.PNG"
        Image.new("RGB", (800, 300), "red").save(self.source)

    def test_title_keeps_folder_case_and_allows_show_default(self):
        node = Element(**parse_title("<Photo:prompt:1> Examples=Refs/Page 1, SHOW_DEFAULT"))
        self.assertEqual(node.imageExamplesSubdir(), "Refs/Page 1")
        self.assertTrue(node.showDefault())
        legacy = Element(**parse_title("<Photo:prompt:1> show_default"))
        self.assertFalse(legacy.imageExamplesSubdir())
        self.assertTrue(legacy.showDefault())
        self.assertFalse(Element(**parse_title("<Photo:prompt:1>")).showDefault())

    def test_order_previews_and_full_resolution_selection(self):
        Image.new("RGB", (100, 50), "blue").save(self.folder / "a.jpg")
        (self.folder / "broken.png").write_bytes(b"invalid")
        (self.folder / "skip.txt").write_text("text")
        (self.folder / "nested").mkdir()
        Image.new("RGB", (50, 50)).save(self.folder / "nested" / "skip.png")

        examples = getImageExamples("Refs/Page 1")
        self.assertEqual([path.name for path, _ in examples], ["a.jpg", "B.PNG"])
        path, preview = examples[1]
        self.assertLess(preview.width, 800)
        self.assertEqual(preview.width * 3, preview.height * 8)
        self.assertEqual(loadExampleImage(path).size, (800, 300))
        self.source.unlink()
        self.assertIsNone(loadExampleImage(path))

    def test_examples_stay_inside_the_selected_subdirectory(self):
        Image.new("RGB", (10, 10)).save(self.root / "private.png")
        for name in ("", ".", "..", "Refs/../../", r"Refs\..\..", str(self.root), "missing", r"C:\absolute"):
            with self.subTest(name=name):
                self.assertEqual(getImageExamples(name), [])

    def test_preview_and_selected_image_apply_the_same_orientation(self):
        exif = Image.Exif()
        exif[274] = 6  # Rotate the camera image 90 degrees clockwise.
        Image.new("RGB", (800, 300), "green").save(self.folder / "A.jpg", exif=exif)
        path, preview = getImageExamples(r"Refs\Page 1")[0]
        self.assertGreater(preview.height, preview.width)
        self.assertEqual(loadExampleImage(path).size, (300, 800))

    def test_symlinks_do_not_expose_other_files(self):
        outside = self.root / "private.png"
        Image.new("RGB", (10, 10)).save(outside)
        try:
            (self.root / "examples" / "escape").symlink_to(self.root, target_is_directory=True)
            (self.folder / "linked.png").symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Creating symbolic links is unavailable")
        self.assertEqual(getImageExamples("escape"), [])
        self.assertEqual([p.name for p, _ in getImageExamples("Refs/Page 1")], ["B.PNG"])
        self.source.unlink()
        self.source.symlink_to(outside)
        self.assertIsNone(loadExampleImage(self.source))
