# trackertools, in Blood

Track things in videos. Read `docs/SPEC.md` first: it holds the owner's decisions.

## Rules

- **One project value.** Every edit is a command that turns one value into the next. No ECS.
- **Pure first.** `core` takes time and bytes as arguments. No clock, file, process or window in it.
- **`win` only calls Windows** and returns what it said. No C, no Rust.
- **Exact frames.** Frame `n` is entry `n` of `core.Frames`. A picture is shown only as the frame its own timestamp says it is.
- **A failure becomes a test** before the fix.
- **Say what was measured** and what was not.

## Working here

- Blood is pinned to 0.0.28 in `.toolchain/` (`tools/get-blood`). Do not use the copy on PATH.
- Loop: `tools/blood test core`, `test video`, `test win`, `test app`; then `tools/blood check` once at the end.
- `bench CLIP CACHE [auto|720|1080|original] [first number|gaps]` runs the video workers on a real clip without a window. Clips made by `tools/clips` have each frame's number painted in, so it checks every picture.
- The app's data is in `%LOCALAPPDATA%\trackertools-blood`. It belongs to the owner: never delete or change it. Set `TT_DATA_DIR` for development runs.
- `%LOCALAPPDATA%\trackertools` belongs to the Rust app. Never touch it.
- The app is built without a terminal. To read its self-check, redirect the output: `trackertools CLIP --check SHOTS 2>&1 | cat`.
- On Windows, the UI calls the Ctrl key `cmd`, and `Runner.window_handle` is not a Windows handle.
