## Changelog

### 2.5 WIP
- Pause videos and audio when changing page or tab (disabled by default for audio)
- New option: Pause playing audio if it goes invisible
- New option: Behave in browser like inside PWA (no elements selection, custom context menu everywhere, etc)
- Added input pseudo gallery: now there is preview gallery for uploaded audio, and in queue workflow the audio pseudo gallery is shown instead of gr.Files
- Redirect gallery drop events into the small drop button (so no precise drop is needed now)
- Scale gallery icon buttons on touch
- New hotkeys: **M** - Mute/unmute video; **T** - Toggle dark/light theme; **Up** / **Down** Change video volume
- Show volume slider on mobile
- Reworked progress in title: removed total progress, using * to denote completed segments
- Added copy button in text prompts, shown only when not empty, make work with Ctrl+C hotkey
- Added A and B labels in compare image slider
- Blur editable elements (e.g. textarea) when it become hidden, in addition to Escape hotkey
- Added SaveSVGNode support (e.g. use UnlimitedSVG model for it)

### 2.4 - Minimax H3 support update
- Fixed subgraphs in new format used in Minimax H3 I2V default workflow
- Generalize fix for the bug when gradio don't render tabs content, now categories tabs are fixed, not only media batching tabs
- Added "Resolution gallery" - width and height components with 🔃, 📋 buttons. Just click Ctrl+C on the media, and Ctrl+V on the resolution. You need to have 2 nodes with "width" and "height" in the title, the rest of the title must be equal. Read titles.md for an example
- Make input media component collapse if there are more than 1 row in the tab
- Save state of note accordions
- Implemented Recursive None nodes auto deactivation. Now you can connect how many nodes you want to unused media input, it will not cause an error, MCWW will just recursively disconnect all the nodes that accept this media as an non-optional value. Useful for optional media, if you want to resize, trim them, etc, but don't get an error if it's None
- Added example_workflows for Minimax H3
- Fixed .wav file pasting, fixed queue workflow ui when audio gallery is empty, fixed critical error when multiply audio inputs in batch media and one of them is empty, fixed workflow rendered callback and has media indicator in metadata tab, fixed avif, jxl pasting into batch gallery

### 2.3 - UI Overhaul update Part 1
- Overhauled queue page layout on mobile phone. Use horizontally scrolled two columns, similar to GirLab's issues page layout
- Denote canceled tasks in queue ui with blue color
- Added "Download" button in text outputs
- Removed never implemented "batch from directory". I think it's not possible in ComfyUI without crazy crutches
- Support batch for audio inputs
- Fixed nodes with values "fixed", "increment", "decrement", "randomize" or "image" that are not related to "control after generate"
- Added no connection indicator instead of "Backend is not available" toasted message. Added a possible reason of CPU heavy load during generation
- Put UI in broken state if we got gradio's message of death
- Added styles for scrollbars. They now look better on desktop Chromium
- Added theme flag "Thick scrollbars"
- Added "Fullscreen" button in the footer, or **Alt/Ctrl**+**F** or **F11** hotkey
- Added option "Hold Escape button to exit UI fullscreen"
- F5 and Ctrl+R hotkeys are overridden to use footer's "Reload" button (with autosave)
- Presets batch mode by default if too many presets (filter appear threshold is used)
- Added next and previous page buttons in preset datasets
- Make selected item in gallery more visible
- Force English in Gradio UI
- New option 'Show "Screen recorder" in footer if available.' Allows hiding this button now
- Use "focus-existing" option in PWA manifest for opening files. Need to reinstall PWA
- Remove item on click in presets batch

### 2.2 – Improved files open and LLMs support
- Support boolean primitive nodes (e.g. useful for "thinking" in text generation node)
- Fix for nodes with fields after dynamic field (fixes the updated text generation node with use_default_template and thinking); Fixed input video saving; Fixed subgraphs with proxy widgets
- Support for `<think></think>` inside markdown view
- Can open file on drop anywhere in the document
- Can open file (image) on Ctrl+V in the document
- Can open 3D models files, so you can use MCWW as a simple 3D models viewer. It doesn't support nodes with 3D models in workflows yet. If you installed the PWA before, you need to reinstall it (with cleaned browse's cache) to register extensions associations with these files
- Can open markdown files - use MCWW as a simple markdown viewer
- Split presets dataset in pages for performance reasons. If there are too many presets, workflow rendering takes too much time. Default page size is 50, can be changed in the settings
- Added an item in the clipboard history to open file from the system clipboard (can disable in the options)
- Can copy images into the system clipboard from the custom context menu
- Can paste files inside metadata tab
- Added Content-Security-Policy, that ensures that none of js libraries can send beacons or analytics (same as in comfy ui frontend; they didn't use to them, but this policy ensures it)
- Fixed `\(`, `\)` and other math delimiters in markdown. Added option `latexInlineDollar`
- Small improvements of PWA icon. Requires reinstallation
- Hotkeys: prevent most hotkeys in fullscreen; Q exits fullscreen
- Env. variables: `REQUESTS_TIMEOUT_NORMAL_SEC`, `REQUESTS_TIMEOUT_BIG_SEC`
- Added UI block and waiting markers on Run button click, and image editor operations
- New button "⨯" (Cancel batch soft), sets a flag to stop generation in a batch after the current generation finishes. Can undo using "⭯" button

### 2.1 – Overflow galleries & Markdown update
- Markdown view in text output component. Use `md` or `markdown` argument in the node title to turn it on by default for this particular output
- Support for "MarkdownNote" and "Note" nodes
- New option "Restart Comfy if less then specified number of GiB of RAM is available" - to avoid memory shortage OS consequences when using leaking ComfyUI version or leaking custom nodes
- New options: "noteLengthCollapseLimit", "titleInMediaSession", "protectUrlsInMarkdownOutput"
- Fixed audio IsADirectoryError; progressbar overflow
- Added overflow galleries: now if there are too many entries in galleries, they will be split. The size of this split is 50 by default, can change in a option "Limit outputs in result galleries". This fixes issue when UI hangs due to too many videos or images

## 2.0 Release
- 1.0-2.0 updates brought advanced batch support; pwa, themes, context menu, clipboard improvements; compatibility with comfy ui subgraphs

### 1.8 – Batch quality of life update
- Load and save state of selected tab, opened accordions and presets batch mode for each workflow
- Workaround gradio bug when "Batch" is not rendered
- Added Clipboard history menu: on Alt+V hotkey or in context menu you can open clipboard history and select previously copied files. New option for this "Clipboard history length". Set it to 0 to hide the context menu item. If you have conflict with a system's Alt+V hotkey - you can use Ctrl+Alt+V or Shift+Alt+V
- New option: "Preferred theme Dark/Light"
- Open context menu on 2 fingers tap

### 1.7 – Presets batch & nested subgraphs update
- Presets batch mode: if you have more than 1 preset, you can switch text prompt category into "Presets batch mode". In this mode when you select preset, in goes into "Selected presets" area. After clicking "Run" button it will execute workflow for each set of prompts in each preset. Compatible with batch media inputs, and batch count. You can also use in pair with filter
- Saved preset filters: in presets editor you can save filters. They appear under presets
- New option: "Presets filter appear threshold" (was 30 constant before)
- Support for nested subgraphs! Used in official Flux.2 Klein workflows for example
- Support for `COMFY_DYNAMICCOMBO_V3` node inputs. Used in new "TextGenerate" official node
- Added paste button to batch upload galleries; added "Pasting..." mouse alerts
- Added "open in new window" button in galleries
- Copy and Paste now work for video and audio
- PWA file open also works for video and audio. You need to clear browser's cache and reinstall PWA add to update file associations
- Added custom context menu, with all gallery buttons in it. Useful on phone where gallery buttons are too small

### 1.6 – Priority queue & UI themes update
- Added priorities in queue: added parameter "Priority" into Workflow UI. Queue runner select workflows with higher priority first. In queue page priorities are shown as separate queue. You can change maximal value of priority in the options (set 1 to hide priorities and return the old queue)
- Added hotkey 1-9 buttons to select priority in queue page
- Support for wildcards (`*`, `?`, `[seq]`, `[!seq]`) in hide workflows option
- Added options to change primary color saturation and lightness
- Added option to change theme class and neutral/secondary color
- Added tabs in Options page
- Make the default's background palette for black theme much darker

### 1.5 – Search update
- Support negatives in loras and presets filter
- Filter is insensitive to words order now
- Added Ctrl+L hotkey to focus on filter
- Improved webui state for batch inputs and outputs
- Improved pseudo gallery UX: now it feels more like a normal gallery with highlighted selected item, and persistent selected item on gallery update
- Documentation of many features
- Added changelog (no changelog file before this version)

### 1.4 – Batch update

- Batch support: "batch" tab in media prompt element is not WIP now
- Batch count parameter: if your workflow has any seed component, this parameter is available, and will automatically increase seeds by 1 for each generation in the batch
- Support for string as output node: use "Preview as Text" as output node, it will be shown in MCWW. It means now you can use workflows like Whisper, QwenVL in the minimalistic
- Added pseudo galleries for text and audio: multiply outputs is supported for audio and text in spite of gradio doesn't support them in galleries. It uses dataset component in pair of audio and textbox components. I call it pseudo because it's made of multiply gradio components instead of 1, however in Gradio's CSS, datasets themselves are considered being full-fledged galleries
- Presets filter: if there is too many presets, a filter appears
- Page mechanism overhaul: page selection moved to frontend
- Added @synchronized decorators from wrapt library
- New options: hide workflows, mirror camera

### 1.3 – Audio update
- Audio support: now you can use "Load audio"/"Save audio" nodes in MCWW. It means you can now create workflows for music generation (e.g. ace step 1.5), and others

### 1.2 – PWA update

- File name association: on desktop if app installed as PWA, it adds association with image files. RMB -> Open in -> MCWW on any image. Reinstallation required for these changes
- Improved UX and UI in PWA
- Added "Install as PWA", "Free cache and unload models" buttons in management tab
- New option: "Initial video volume in galleries"

### 1.1 – Shallow subgraphs update

- Support for workflows with subgraphs (not nested)
- A lot of fixes of bugs, UI and UX

## 1.0 Release

- Release! Thanks for early testers before this version. The features on release:
- Queue page with previews, reordering, pause/cancel buttons etc
- Queue saved on disk
- Project page with workflows dynamically rendered (main feature of MCWW), with support of tabs, custom accordions, basic nodes deactivation if no image uploaded; supported image, video, string, numbers
- Can have many projects
- Presets
- Image editor
- WebUI state is saved into browser storage
- Helpers page with tabs: Loras, Management, Metadata, Compare images,  Info, Hotkeys,  Debug
- Options page with options with basic options
- Progress bar
- Smart browser's title
- Basic PWA support
- "Has media" indicator in prompt tabs
