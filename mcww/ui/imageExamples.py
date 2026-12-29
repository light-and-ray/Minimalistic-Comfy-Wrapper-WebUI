from pathlib import Path, PureWindowsPath

import gradio as gr
from PIL import Image, ImageOps

from mcww import opts
from mcww.utils import isImageExtension


def loadExampleImage(path: Path, thumbnail: bool = False) -> Image.Image | None:
    try:
        # Recheck on selection in case a file or directory was replaced by a link.
        if path.resolve() != path or not path.is_file():
            return None
        with Image.open(path) as source:
            if thumbnail:
                source.thumbnail((160, 160))
            image = ImageOps.exif_transpose(source)
            if image.mode not in ("RGB", "RGBA", "L"):
                image = image.convert("RGBA")
            return image
    except (OSError, ValueError, RuntimeError, SyntaxError, Image.DecompressionBombError):
        return None


def getImageExamples(subdir: str) -> list[tuple[Path, Image.Image]]:
    # Workflow titles may come from another machine. Accept either separator,
    # but only allow subdirectories of the MCWW server's examples folder.
    relative = PureWindowsPath(subdir)
    if not relative.parts or relative.anchor or ".." in relative.parts or ":" in subdir:
        return []
    try:
        root = Path(opts.STORAGE_DIRECTORY).resolve() / "examples"
        folder = root.joinpath(*relative.parts)
        if not folder.is_relative_to(root) or folder.resolve() != folder:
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
            gr.Warning("This example is no longer available. Reload the workflow to refresh the list.")
            return gr.skip()
        return image

    dataset.select(fn=onSelect, outputs=[component], show_progress="hidden")
