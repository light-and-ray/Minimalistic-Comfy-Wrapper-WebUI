from pathlib import Path, PureWindowsPath

import gradio as gr
from PIL import Image

from mcww import opts
from mcww.comfy.exampleCatalog import readImage
from mcww.comfy.exampleMirror import RemoteExample, getRemoteExamples
from mcww.utils import isImageExtension


def loadExampleImage(path: Path | RemoteExample, thumbnail: bool = False) -> Image.Image | None:
    try:
        if isinstance(path, RemoteExample):
            return path.load()
        # Recheck on selection in case a file or directory was replaced by a link.
        if path.resolve() != path or not path.is_file():
            return None
        return readImage(path, thumbnail)
    except (OSError, ValueError, RuntimeError, SyntaxError, Image.DecompressionBombError):
        return None


def getImageExamples(subdir: str) -> list[tuple[Path | RemoteExample, Image.Image]]:
    # Workflow titles may come from another machine. Accept either separator.
    relative = PureWindowsPath(subdir)
    if (not relative.parts or relative.anchor or ":" in subdir or "\0" in subdir
            or any(p.startswith(".") or p.endswith((" ", ".")) for p in relative.parts)):
        return []
    config = opts.FILE_CONFIG
    roots = [opts.STORAGE_DIRECTORY]
    if config and config.input_dir:
        roots.insert(0, config.input_dir)
    try:
        for base in roots:
            root = Path(base).resolve() / "examples"
            folder = root.joinpath(*relative.parts)
            if not folder.is_relative_to(root) or folder.resolve() != folder:
                return []
            if folder.is_dir():
                break
        else:
            if config and config.mode == opts.FilesMode.MIRROR:
                return getRemoteExamples(relative.as_posix())
            return []
        files = sorted(folder.iterdir(), key=lambda p: (p.name.casefold(), p.name))
    except (OSError, ValueError, RuntimeError):
        return []

    examples = []
    for path in files:
        if not path.name.startswith(".") and isImageExtension(path.name):
            preview = loadExampleImage(path, thumbnail=True)
            if preview is not None:
                examples.append((path, preview))
    return examples


def renderImageExamples(component: gr.Image, subdir: str):
    examples = getImageExamples(subdir)
    if not examples:
        return

    # Keep selected images lossless when Gradio writes the PIL output to its cache.
    component.format = "png"
    # Dataset works inside gr.render. Cache only thumbnails until a user selects one.
    dataset = gr.Dataset(
        components=[component], samples=[[preview] for _, preview in examples],
        label=f"{component.label} examples", samples_per_page=8,
    )

    def onSelect(event: gr.SelectData):
        if not isinstance(event.index, int) or not 0 <= event.index < len(examples):
            return gr.skip()
        image = loadExampleImage(examples[event.index][0])
        if image is None:
            gr.Warning("This example is no longer available. Refresh workflows to update the list.")
            return gr.skip()
        return image

    dataset.select(fn=onSelect, outputs=[component], show_progress="hidden")
