import os, random, re, json, types
from datetime import datetime
from dataclasses import asdict
import gradio as gr
from PIL import Image, ImageColor, ImageDraw
from mcww import opts
from mcww.utils import (AUDIO_EXTENSIONS, AttrDict, read_string_from_file, saveLogError, getJsStorageKey,
    IMAGE_EXTENSIONS, VIDEO_EXTENSIONS, MODEL_3D_EXTENSIONS,
)


MCWW_WEB_DIR = os.path.normpath(os.path.join(opts.MCWW_DIRECTORY, '..', 'mcww_web'))


def _concat_files(directory):
    # Process JS files: first from root, then from js/ subdir
    js_files = []
    # Look for JS files in the root directory
    for file in os.listdir(directory):
        if file.endswith('.js'):
            js_files.append(os.path.join(directory, file))
    # Look for JS files in the js/ subdirectory
    js_subdir = os.path.join(directory, 'js')
    if os.path.exists(js_subdir):
        for root, _, files in os.walk(js_subdir):
            for file in files:
                if file.endswith('.js'):
                    js_files.append(os.path.join(root, file))
    ifaceJS = "\n".join(read_string_from_file(f) for f in js_files)

    # Process CSS files: first from root, then from css/ subdir
    css_files = []
    # Look for CSS files in the root directory
    for file in os.listdir(directory):
        if file.endswith('.css'):
            css_files.append(os.path.join(directory, file))
    # Look for CSS files in the css/ subdirectory
    css_subdir = os.path.join(directory, 'css')
    if os.path.exists(css_subdir):
        for root, _, files in os.walk(css_subdir):
            for file in files:
                if file.endswith('.css'):
                    css_files.append(os.path.join(root, file))
    ifaceCSS = "\n".join(read_string_from_file(f) for f in css_files)

    return ifaceJS, ifaceCSS

ifaceJS, ifaceCSS = _concat_files(MCWW_WEB_DIR)

WOLF_3D_URL = os.getenv("WOLF_3D_URL", "https://git.nihilogic.dk/wolf3d/")

def getIfaceCustomHead():
    schema = "https" if opts.COMFY_TLS else "http"
    frontendComfyLink = os.environ.get("MCWW_COMFY_BUTTON_URL_OVERRIDE")
    if not frontendComfyLink:
        frontendComfyLink = f'"{schema}://{opts.COMFY_ADDRESS}"'
        try:
            if ':' in opts.COMFY_ADDRESS and len(opts.COMFY_ADDRESS.split(':')) == 2:
                comfyHost, comfyPort = opts.COMFY_ADDRESS.split(':')
                if comfyHost in ["0.0.0.0", "127.0.0.1", "localhost"]:
                    frontendComfyLink = f"buildLocalLink({comfyPort})"
        except Exception as e:
            saveLogError(e, "Unexpected error while preparing comfy frontend link")
    else:
        frontendComfyLink = f'"{frontendComfyLink}"'

    if opts.FILE_CONFIG.mode != opts.FilesMode.DIRECT_LINKS:
        ContentSecurityPolicy = (
            '<meta http-equiv="Content-Security-Policy" content="'
                "default-src 'self' data: blob: 'unsafe-eval' 'unsafe-inline'; "
                f"frame-src 'self' {WOLF_3D_URL}; "
            '">'
        )
    else:
        ContentSecurityPolicy = ''

    MCWW = AttrDict()
    MCWW.SVG = {}
    for svgName in ('queue', 'link', 'pip', 'copy', 'clipboard', 'clipboardHistory', 'noConnection', 'arrowLongLeft', 'arrowLongRight'):
        MCWW.SVG[svgName] = read_string_from_file(os.path.join(MCWW_WEB_DIR, 'assets', f'{svgName}.svg'))
    MCWW.STORAGE_KEY = getJsStorageKey()
    MCWW.IMAGE_EXTENSIONS = IMAGE_EXTENSIONS
    MCWW.VIDEO_EXTENSIONS = VIDEO_EXTENSIONS
    MCWW.AUDIO_EXTENSIONS = AUDIO_EXTENSIONS
    MCWW.MODEL_3D_EXTENSIONS = MODEL_3D_EXTENSIONS

    ifaceCustomHead = (
        '<link rel="stylesheet" href="/fonts/SourceSansPro.css">'
        '<link rel="stylesheet" href="/fonts/NotoSansSymbols2.css">'
        '<meta name="viewport" content="width=device-width, initial-scale=1, interactive-widget=resizes-content">' # for floated run button reacting on virtual keyboard
        f'{ContentSecurityPolicy}' # don't allow any non-local connections
        '<meta name="referrer" content="no-referrer">'
        '<meta http-equiv="content-language" content="en"/>'
        "<script>"
            f"const COMFY_ADDRESS = {frontendComfyLink};\n\n"
            f"const MCWW = {json.dumps(MCWW)};\n\n"
            f"const OPTIONS = {json.dumps(asdict(opts.options))};\n\n"
            f"{ifaceJS}\n\n"
        "</script>"
    )
    return ifaceCustomHead
logoPath = os.path.join(MCWW_WEB_DIR, 'logo.svg')
logoHtml = read_string_from_file(logoPath)


def getMcwwLoaderHTML(classes=[]):
    offset = random.uniform(0.1, 0.25)
    frameA = random.uniform(0.0, 0.6)
    frameB = frameA + offset
    frameC = frameB + offset
    return f'''
        <div class="mcww-loader-container {' '.join(classes)}">
            <div class="mcww-wobble-circles">
                <div class="mcww-circle" style="animation-delay: -{frameA}s;"></div>
                <div class="mcww-circle" style="animation-delay: -{frameB}s;"></div>
                <div class="mcww-circle" style="animation-delay: -{frameC}s;"></div>
            </div>
            <div class="mcww-loader-text">Loading...</div>
        </div>
    '''

def renderHolidaySpecial():
    try:
        today = datetime.now()
        if (today.month == 4 and today.day == 1):
            gr.Markdown("# Dead Internet Practice!", elem_classes=["mcww-visible", "horizontally-centred"])
        if (today.month == 12 and today.day == 25) or (today.month == 1 and today.day == 1):
            html = ""
            emojis = (['❄️']*90) + (['🌟']*3) + (['✨']*2) + (['🎄']*4) + (['🦌']*3)
            for emoji in emojis:
                left = random.randint(0, 100)
                top = random.randint(0, 100)
                size = random.randint(18, 20)
                html += f'<span style="left: {left}%; top: {top}%; font-size: {size}px;">{emoji}</span>'
            gr.HTML(html, elem_classes=["christmas-background"])
    except Exception as e:
        saveLogError(e, "error on renderHolidaySpecial")

easterEggWolf3dIframe = f'''
    <iframe
        src="{WOLF_3D_URL}"
        width="640"
        height="480"
        frameborder="0"
        allowfullscreen
        sandbox="allow-scripts allow-same-origin allow-forms"
        referrerpolicy="no-referrer"
    ></iframe>
'''

MAIN_UI_PAGES = ["init", "queue", "project", "helpers", "options", "compare", "presets", "image_editor", "fileOpen", "wolf3d"]


def showRenderingErrorGradio(e, prefix: str = ""):
    textCopy = saveLogError(e, prefix)
    gr.Markdown(f"Critical error on rendering, report it on github\n\n```\n{textCopy}\n```\n",
            elem_classes=["mcww-visible", "allow-pwa-select"])


def extractMetadata(filepath: str):
    if not filepath:
        return None, None, None
    prompt = None
    workflow = None
    other = None
    if filepath.lower().endswith(".png"):
        image = Image.open(filepath)
        try:
            prompt = json.loads(image.info.get("prompt", "null"))
            workflow = json.loads(image.info.get("workflow", "null"))
        except json.JSONDecodeError:
            pass
        if not prompt and not workflow:
            other = image.info.get("parameters")
    if not prompt and not workflow:
        with open(filepath, 'rb') as f:
            data = f.read()
        pattern = rb'\{([\x20-\x7E\t\r\n]{100,})\}'
        strings = re.findall(pattern, data)
        strings = [s.decode('ascii') for s in strings]
        strings = sorted(strings, key=lambda s: len(s), reverse=True)
        for string in strings:
            try:
                string = '{' + string + '}'
                metadata = json.loads(string)
                if "nodes" in metadata:
                    workflow = metadata
                elif "prompt" in metadata:
                    prompt = metadata["prompt"]
                else:
                    prompt = metadata
            except json.JSONDecodeError:
                pass
    return prompt, workflow, other


class ButtonWithConfirm:
    def __init__(self, label, confirm_label="Confirm", cancel_label="Cancel", **kwargs):
        with gr.Row(elem_classes=["button-with-confirm-row"]):
            self.main_button = gr.Button(label, **kwargs)
            self.confirm_button = gr.Button(confirm_label, visible=False, variant="stop", **kwargs)
            kwargs["elem_classes"] = ["click-on-escape"] + kwargs.get("elem_classes", [])
            self.cancel_button = gr.Button(cancel_label, visible=False, **kwargs)

    def click(self, **kwargs):
        self.main_button.click(
            fn=lambda: [gr.update(visible=x) for x in [False, True, True]],
            outputs=[self.main_button, self.confirm_button, self.cancel_button],
        )
        result = self.confirm_button.click(
            fn=lambda: [gr.update(visible=x) for x in [True, False, False]],
            outputs=[self.main_button, self.confirm_button, self.cancel_button],
        ).then(
            **kwargs
        )
        self.cancel_button.click(
            fn=lambda: [gr.update(visible=x) for x in [True, False, False]],
            outputs=[self.main_button, self.confirm_button, self.cancel_button],
        )
        return result


def JsonTextbox(**kwargs):
    kwargs.setdefault('language', 'json')
    kwargs.setdefault('wrap_lines', True)
    kwargs.setdefault('max_lines', 30)
    kwargs.setdefault('elem_classes', [])
    if 'info' in kwargs:
        kwargs['label'] = f"{kwargs.get('label', '')} ({kwargs['info']})".strip()
        del kwargs['info']
        kwargs['show_label'] = True
    if 'show_copy_button' in kwargs:
        del kwargs['show_copy_button']
    kwargs["elem_classes"].append("mcww-json-textbox")
    return gr.Code(**kwargs)


def create_color_palette_image(colors):
    total_width = 2000
    total_height = 400
    # Create a new RGB image
    palette_img = Image.new("RGB", (total_width, total_height))
    if not colors:
        return palette_img
    strip_width = total_width / len(colors)
    for i, color_str in enumerate(colors):
        rgb_color = ImageColor.getrgb(color_str)
        start_x = int(i * strip_width)
        end_x = int((i + 1) * strip_width) if i < len(colors) - 1 else total_width
        strip = Image.new("RGB", (end_x - start_x, total_height), rgb_color)
        palette_img.paste(strip, (start_x, 0))

    return palette_img


def _markdownHandleThinkTag(markdownText: str):
    markdownText = markdownText.replace("<think>", "<details><summary>Thinking</summary>")
    markdownText = markdownText.replace("</think>", "\n\nEnd of thinking\n\n----------\n\n</details>\n\n")
    return markdownText


def MCWWMarkdown(**kwargs):
    if opts.options.latexInlineDollar:
        latexDelimiters = [
            {"left": "$$", "right": "$$", "display": True},
            {"left": "$", "right": "$", "display": False}
        ]
    else:
        latexDelimiters = [
            {"left": "\n$$", "right": "$$\n", "display": True},
        ]
    latexDelimiters += [
        {"left": "\\(", "right": "\\)", "display": False},
        {"left": "\\begin{equation}", "right": "\\end{equation}", "display": True},
        {"left": "\\begin{align}", "right": "\\end{align}", "display": True},
        {"left": "\\begin{alignat}", "right": "\\end{alignat}", "display": True},
        {"left": "\\begin{gather}", "right": "\\end{gather}", "display": True},
        {"left": "\\begin{CD}", "right": "\\end{CD}", "display": True},
        {"left": "\\[", "right": "\\]", "display": True}
    ]
    if not kwargs.get("latex_delimiters"):
        kwargs["latex_delimiters"] = latexDelimiters
    if "elem_classes" not in kwargs:
        kwargs["elem_classes"] = []
    if "mcww-visible" not in kwargs["elem_classes"]:
        kwargs["elem_classes"].append("mcww-visible")
    if "markdown-view" not in kwargs["elem_classes"]:
        kwargs["elem_classes"].append("markdown-view")

    obj = gr.Markdown(**kwargs)
    oldPostprocess = obj.postprocess
    def newPostprocess(self, payload: str | None):
        if payload:
            payload = _markdownHandleThinkTag(payload)
        return oldPostprocess(payload)
    obj.postprocess = types.MethodType(newPostprocess, obj)
    obj.value = newPostprocess(obj, obj.value)
    return obj


def _sanitize_for_id(name: str) -> str:
    name = str(name).strip()
    sanitized = re.sub(r'[^a-zA-Z0-9\-_]', '_', name)
    return sanitized if sanitized else "default_key"

def getFixTabsElementIdSource(name: str) -> str:
    return f"fixTabsSourceDiv-{_sanitize_for_id(name)}"

def getFixTabsElementIdTarget(name: str) -> str:
    return f"fixTabsTargetTab-{_sanitize_for_id(name)}"


def getARPreview(width: float, height: float) -> Image.Image:
    canvas_size = 200
    # Create canvas with transparent background
    img = Image.new("RGBA", (canvas_size, canvas_size), (255, 255, 255, 0))

    if not width or not height or width <= 0 or height <= 0:
        return img

    draw = ImageDraw.Draw(img)

    # Scale aspect ratio box to fit within 200x200 canvas with a small margin
    margin = 4
    max_dim = canvas_size - (2 * margin)
    scale = min(max_dim / width, max_dim / height)

    box_w = width * scale
    box_h = height * scale

    # Centered box coordinates
    x0 = (canvas_size - box_w) / 2
    y0 = (canvas_size - box_h) / 2
    x1 = x0 + box_w
    y1 = y0 + box_h

    def draw_dashed_line(start, end, fill=(0, 102, 255, 255), line_width=3, dash_len=6, gap_len=4):
        x1_l, y1_l = start
        x2_l, y2_l = end
        dist = ((x2_l - x1_l) ** 2 + (y2_l - y1_l) ** 2) ** 0.5

        if dist == 0:
            return

        dx = (x2_l - x1_l) / dist
        dy = (y2_l - y1_l) / dist

        curr = 0
        drawing = True
        while curr < dist:
            step = dash_len if drawing else gap_len
            next_curr = min(curr + step, dist)
            if drawing:
                p1 = (x1_l + dx * curr, y1_l + dy * curr)
                p2 = (x1_l + dx * next_curr, y1_l + dy * next_curr)
                draw.line([p1, p2], fill=fill, width=line_width)
            curr = next_curr
            drawing = not drawing

    # Four sides of the bounding box
    edges = [
        ((x0, y0), (x1, y0)),  # Top
        ((x1, y0), (x1, y1)),  # Right
        ((x1, y1), (x0, y1)),  # Bottom
        ((x0, y1), (x0, y0))   # Left
    ]

    for start, end in edges:
        draw_dashed_line(start, end)

    return img

