### General nodes

In order to a node to appear as an element inside MCWW, it has to have a special title in this simple format: `<Label:category[/tab]:sortRowNumber[/sortColNumber]> other args`. Categories are: "prompt", "output", "important", "advanced" (or their plural forms), or a custom category. "prompt" and "output" are mandatory. Some other components accept additional properties after the title, for example min, max, step (for CFG in examples) is used to set a range and steps for Slider component. Examples:
- `<Prompt:prompt:1>`
- `<Image 1:prompt/Image 1:1>`
- `<Image 2:prompt/Image 2:2>`
- `<Image 3:prompt/Image 3:3>`
- `<Output:output:1>`
- `<Stitched:output:2>`
- `<CFG:advanced:2/2> 1, 10, 0.1` - will appear inside "advanced" accordion under text prompts (row 2 col 2)
- or `<CFG:advanced/General:1> 1, 10, 0.1` - will appear inside "advanced" accordion inside "General" tab. You can set any tab name here. Sort number is needed to sort components inside each category and tab. Tabs themselves are sorted by the lowest sort number among elements inside them
- or `<CFG:important:1> 1, 10, 0.1` - will be shown under outputs
- You can make a custom category. In this case they will be added at the end of page inside their own accordions (ala A1111 extensions): `<Enabled:ControlNet:1>`
- You can use any node as prompt, not only text/media. For example StyleGan (this person does not exist) accepts only seed as input, but "prompt" category is mandatory. So do this: `<Seed:prompt:1>`
- if you want to see default value in load image or video nodes inside mcww, you should add `show_default` in other args to it. E.g. `<Reference image:important:1> show_default`
- if your text prompt is in json format, you can set the other args to json, to enable json code editor instead of regular textarea, with syntax highlight and drag-n-drop. E.g. `<Json prompt:prompt:1> json`
- if your output `Preview as Text` is markdown, add `md` or `markdown` in place of other arg in any case to enable markdown view mode by default. E.g. `<Output:output:1> md`


Nodes that are tested and should work as UI components are:
- `Clip text encode`
- `Text encode Qwen Image Edit (Plus)`
- `Load Image` / `Save Image`
- `Load Video` / `Save Video`
- `Load Audio` / `Save Audio (...)`
- `String (Multiline)` / `Preview as Text`
- `SaveSVGNode`
- Primitives: `Int`, `Float`, `String`, `Boolean`, or general `Primitive` for the same types
- `Note` and `MarkdownNote`

Every possible `other args` values (case insensitive):
- `json`: for `String (Multiline)` input node
- `md` or `markdown`: for `Preview as Text` output node
- `show_default`: for `Load Image` or `Load Video` or `Load Audio`
- `examples=folder`: for `Load Image` in the project view. The folder name keeps its original case.
- `min, max, step`: for `Int` and `Float` nodes to make them appear as sliders

### Image examples

1. Put a few reference pictures in `storage/examples/Portraits/` on the MCWW server. If you set `--storage-directory`, use its `examples` subfolder. Only put images there that you want to share with users of your WebUI.
2. Rename a Load Image node to `<Reference:prompt:1> examples=Portraits`. To keep the workflow's default image too, use `<Reference:prompt:1> show_default, examples=Portraits`.
3. Open the workflow and click a thumbnail to load the full-size image into that input. You can still upload your own image.

Nested paths such as `examples=Characters/Main cast` work. The picker lists images directly in that directory, in filename order. Missing folders, unreadable files and links are skipped. Reload the workflow after changing the files.

> [!NOTE]
> When you update ComfyUI and workflows break, it can mean it requires re-saving these workflows in ComfyUI, e.g. open them in ComfyUI frontend and press Ctrl+S

To support other nodes in case they don't work via titles, just connect primitives to them. If you think some nodes should be supported, please don't hesitate to open an issue


### Recursive None nodes auto deactivation

You can connect how many nodes you want to unused media inputs, it will not cause an error that provided file is None - MCWW will just recursively disconnect all the nodes that accept this media as an non-optional value. Useful for optional media inputs, if you want to resize, trim them, etc, but don't get an error if it's None

Example use case: `LoadVideo` -> `GetVideoComponents` -> `ImageFromBatch` -> `<an optional field>`. If video in `LoadVideo`, ComfyUI will give an error that `GetVideoComponents` can't accept None. But MCWW will instead disconnect the whole chain from the input to the optional field


### Seed node

To make a seed component (i.e. random is controlled by MCWW + 🎲, ♻️ buttons in UI) the component's label should contain "seed" (in any case), and be integer with no min, max, step args

> [!NOTE]
> Seed component is important for "batch count" parameter to work properly. If seed is not controlled by MCWW, it won't increase it in batches, and results will be identical for each iteration

<img src="/docs/assets/titles/Seed.png" width=400>

### Resolution / Aspect ratio nodes gallery

To make resolution/aspect ratio buttons, you need to make 2 nodes with "width" and "height" in their titles, and the rest of the title identical. It will add 2 buttons: 🔃: swap, and 📋: paste resolution of the file in clipboard. You can copy a file from any component in the UI, paste it here, and it will paste it's resolution. I recommend use the resolution only for aspect ratio, and control resolution with megapixels. Hotkeys are working over this "Resolution gallery". Example is in the screenshots:

<img src="/docs/assets/titles/Resolution1.png" width=400>

<img src="/docs/assets/titles/Resolution2.png" width=400>

<img src="/docs/assets/titles/Resolution3.png" width=400>


### Examples

You can look at examples of workflows to see how to see a reference on how to use the titles [/example_workflows/Readme.md](/example_workflows/Readme.md)


