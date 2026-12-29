import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests
from PIL import Image

from mcww import opts
from mcww.comfy.comfyUtils import parse_title
from mcww.comfy.exampleCatalog import CATALOG, buildCatalog, writeCatalog
from mcww.comfy.exampleMirror import getRemoteExamples
from mcww.comfy.workflow import Element
from mcww.ui.imageExamples import getImageExamples, loadExampleImage


class ImageExampleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        storage = patch.object(opts, "STORAGE_DIRECTORY", temp.name)
        storage.start()
        self.addCleanup(storage.stop)
        config = patch.object(opts, "FILE_CONFIG", None)
        config.start()
        self.addCleanup(config.stop)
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

    def test_same_server_prefers_actual_comfy_input_and_never_fetches(self):
        source = self.root / "custom input"
        examples = source / "examples" / "Refs" / "Page 1"
        examples.mkdir(parents=True)
        Image.new("RGB", (50, 25)).save(examples / "comfy.png")
        opts.FILE_CONFIG = opts._FileConfig(opts.FilesMode.SAME_SERVER, str(source))
        with patch("requests.get") as fetch:
            self.assertEqual(getImageExamples("Refs/Page 1")[0][0], examples / "comfy.png")
            self.assertEqual(getImageExamples("missing"), [])
            opts.FILE_CONFIG = opts._FileConfig(opts.FilesMode.MIRROR, str(source))
            self.assertEqual(getImageExamples("Refs/Page 1")[0][0], examples / "comfy.png")
            opts.FILE_CONFIG = opts._FileConfig(opts.FilesMode.DIRECT_LINKS)
            self.assertEqual(getImageExamples("Refs/Page 1")[0][0], self.source)
            fetch.assert_not_called()


class MirrorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.comfy = Path(temp.name).resolve() / "input" / "examples" / "People" / "Page 1"
        self.comfy.mkdir(parents=True)
        self.file = self.comfy / "Alice & Bob.png"
        Image.new("RGBA", (400, 350), (10, 20, 30, 120)).save(self.file)
        storage = str(Path(temp.name) / "mcww")
        config = opts._FileConfig(opts.FilesMode.MIRROR, str(Path(storage) / "input"))
        settings = patch.multiple(opts, STORAGE_DIRECTORY=storage, FILE_CONFIG=config)
        settings.start()
        self.addCleanup(settings.stop)
        self.addCleanup(getRemoteExamples.cache_clear)

    @patch("requests.get")
    def test_mirror_only_fetches_original_on_selection_and_checks_for_changes(self, fetch):
        writeCatalog(self.comfy)
        catalog = self.comfy / CATALOG
        response = fetch.return_value.__enter__.return_value
        response.status_code = 200
        response.iter_content.side_effect = [
            [catalog.read_bytes()], [self.file.read_bytes()], [b"changed"], [b'{"mcww":1,"images":[]}'],
        ]
        examples = getImageExamples(r"People\Page 1")
        self.assertEqual(examples, getImageExamples("People/Page 1"))
        fetch.assert_called_once()
        self.assertEqual(fetch.call_args.kwargs["params"], {
            "type": "input", "subfolder": "examples/People/Page 1", "filename": CATALOG,
        })
        self.assertFalse(fetch.call_args.kwargs["allow_redirects"])
        remote, preview = examples[0]
        self.assertEqual(preview.size, (160, 140))
        full = loadExampleImage(remote)
        self.assertEqual(fetch.call_args.kwargs["params"]["filename"], self.file.name)
        self.assertEqual(full.size, (400, 350))
        self.assertEqual(full.getpixel((0, 0)), (10, 20, 30, 120))
        self.assertIsNone(loadExampleImage(remote))
        getRemoteExamples.cache_clear()
        self.assertEqual(getImageExamples("People/Page 1"), [])

    @patch("requests.get")
    def test_unavailable_or_invalid_catalog_is_optional(self, fetch):
        for invalid in ("", ".", "../other", r"People\..\other", "C:/private", "//host/folder", ".hidden"):
            self.assertEqual(getImageExamples(invalid), [])
        fetch.assert_not_called()
        response = fetch.return_value.__enter__.return_value
        response.status_code = 404
        self.assertEqual(getImageExamples("missing"), [])
        response.status_code = 200
        response.iter_content.side_effect = [[b"<html>"], [b'{"images":[]}'], requests.Timeout()]
        for folder in ("bad", "unknown", "timeout"):
            self.assertEqual(getImageExamples(folder), [])

    @patch("requests.get")
    def test_bad_remote_filenames_and_previews_are_ignored(self, fetch):
        catalog = json.loads(buildCatalog(self.comfy))
        valid = catalog["images"][0]
        catalog["images"] += [
            dict(valid, name=name) for name in ("../outside.png", r"..\outside.png", "x:y.png", ".secret.jpg")
        ]
        catalog["images"].extend([None, {}, dict(valid, preview="bad image")])
        response = fetch.return_value.__enter__.return_value
        response.status_code = 200
        response.iter_content.return_value = [json.dumps(catalog).encode()]
        self.assertEqual([item.name for item, _ in getImageExamples("People/Page 1")], [self.file.name])
        fetch.assert_called_once()

    def test_publishing_does_not_overwrite_an_unrelated_file(self):
        target = self.comfy / CATALOG
        target.write_text('{"custom":true}', encoding="utf-8")
        with self.assertRaises(ValueError):
            writeCatalog(self.comfy)
        self.assertEqual(json.loads(target.read_bytes()), {"custom": True})

    @patch("requests.get")
    def test_limits_apply_to_streamed_content_and_failed_republishing(self, fetch):
        writeCatalog(self.comfy)
        original = (self.comfy / CATALOG).read_bytes()
        with patch("mcww.comfy.exampleCatalog.MAX_CATALOG", len(original) - 1):
            with self.assertRaises(ValueError):
                writeCatalog(self.comfy)
        self.assertEqual((self.comfy / CATALOG).read_bytes(), original)
        response = fetch.return_value.__enter__.return_value
        response.status_code = 200
        response.iter_content.side_effect = [[original[:-1], original[-1:]], [original], [self.file.read_bytes()]]
        with patch("mcww.comfy.exampleMirror.MAX_CATALOG", len(original) - 1):
            self.assertEqual(getImageExamples("too-large"), [])
        remote, _ = getImageExamples("People/Page 1")[0]
        with patch("mcww.comfy.exampleMirror.MAX_IMAGE", 10):
            self.assertIsNone(loadExampleImage(remote))
