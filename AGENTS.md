# trackertools, in Blood

Track things in videos. Read `docs/SPEC.md` first: it holds the owner's decisions.

## Rules

- **One project value.** Every edit is a command that turns one value into the next. No ECS.
- **Pure first.** `core` takes time and bytes as arguments. No clock, file, process or window in it.
- **`win` only calls the system**, Windows or macOS (`win/mac.blood`), and returns what it said. No C, no Rust.
- **One app for Windows and Macs.** What they call differently is in `core/system.blood` and `win`. Ask there instead of writing `.exe`, `\` or `Ctrl` elsewhere.
- **Exact frames.** Frame `n` is entry `n` of `core.Frames`. A picture is shown only as the frame its own timestamp says it is.
- **A failure becomes a test** before the fix.
- **Say what was measured** and what was not.

## Working here

- Blood is pinned to 0.0.28 in `.toolchain/` (`tools/get-blood`). Do not use the copy on PATH.
- Going inside an object is only a view (`core/ride.blood`, `app/ride.blood`): every tracked path is in pixels of the video, always.
- **Never open the window, the speakers or the real mouse and keyboard to test.** The owner is using this PC. `trackertools CLIP --headless` is the whole app without them: it reads lines like `down 300 200` and `key Enter`, answers `state` as JSON, and saves `shot FILE` (`app/puppet.blood`). `TT_SOUND=FILE.wav` keeps what would have been heard. Always with a `TT_DATA_DIR` of your own.
- Loop: `tools/blood test core`, `test video`, `test win`, `test app`; then `tools/blood check` once at the end.
- `bench CLIP CACHE [auto|720|1080|original] [first number|gaps]` runs the video workers on a real clip without a window. Clips made by `tools/clips` have each frame's number painted in, so it checks every picture.
- `bench CLIP CACHE dots …` and `bench CLIP CACHE pattern …` run the trackers without a window. `TT_PYTHON` and `TT_WEIGHTS` point them, and the app, at a CoTracker that is already installed.
- There are two CoTrackers that do the same: `track/worker.py`, and `track/brain` in Blood, a program of its own (`tools/blood build brain.main -o build/tt-brain.exe`, beside the app). Blood's is used when it and its files are there. `TT_BRAIN=python` or `blood` forces one, and `TT_RUNTIME` is the folder with ONNX Runtime. A change to one belongs in the other too.
- What the owner would notice goes into `CHANGELOG.md`, in plain words, before a new exe is given out: a new version on top, or more lines under today's. Then run `tools/news`, which puts it into the app.
- The file for Premiere (`core.for_premiere`) is what a friend's panel reads. Ask before changing it.
- The text for Blender is agreed with the euvinvse add-on. Tell it before changing `core.for_blender`.
- `tools/pack` builds all the programs and makes the one file to give away: `build/share/trackertools.exe`, or on a Mac `build/share/trackertools.app` and a zip of it. A new file the app needs beside it goes there too.
- `TT_FFMPEG=none` makes the app see only an FFmpeg of its own, and `TT_KIT_URL=http://…` gets every download from a server of yours. With those, a `TT_DATA_DIR` and a made-up `USERPROFILE`, this PC is like a new one. On a Mac it is `HOME`. Without the made-up one, Connect would write into the owner's own Codex.
- From a Mac, `tools/blood build app.main --target x86_64-pc-windows-msvc --emit ir -o build/win-ir` shows that nothing of macOS is asked for on Windows. It can't run it. Functions for one system that are called back carry `@target(os: "macos")` or `"windows"`.
- On a Mac CoTracker needs `libonnxruntime.dylib` in `TT_RUNTIME`, and its dots are solved by `solve-mac.onnx`, which `track/brain/make.py` makes out of `solve.onnx`. What only the Mac does is in `track/brain/mac.blood`. How busy the graphics chip is, IOReport's `GPU Performance States` say. The number in `ioreg` counts short rests as work: 92% there was 58%.
- The app's data is in `%LOCALAPPDATA%\trackertools-blood`, on a Mac in `~/Library/Application Support/trackertools-blood`. It belongs to the owner: never delete or change it. Set `TT_DATA_DIR` for development runs.
- `%LOCALAPPDATA%\trackertools` belongs to the Rust app. Never touch it.
- The app is built without a terminal. To read its self-check, redirect the output: `trackertools CLIP --check SHOTS 2>&1 | cat`.
- The UI calls the Ctrl key on Windows `cmd`, and `Runner.window_handle` is not a Windows handle.
