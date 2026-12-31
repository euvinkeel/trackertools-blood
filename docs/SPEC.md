# trackertools in Blood: spec, draft 2 (2026-12-31)

A complete rewrite, not a port. Draft 2 works in your spoken notes on draft 1; section 14 lists what changed.

**[measured]** means I ran it on your PC. **[estimate]** is a judgement.

---

## 1. What it is

Open a video. Scrub it and it feels instant. Put objects on a timeline. Follow a thing with your mouse, or paint over it, and it gets tracked. Copy the motion out.

Three rules keep it simple:

1. **One project value.** Everything you make is in one plain struct. The screen is drawn from it.
2. **One way to change it.** Every edit is a command. The mouse, the keyboard, a script and an AI model all send the same commands.
3. **No native code of our own.** No Rust, no C. Blood's own packages draw the window and decode the pictures. Sound and fast mouse readings call Windows directly from Blood.

The Rust app is 52,600 lines **[measured]**. The target is under 11,000 lines of Blood for everything in this spec **[estimate]**.

**Why one project value instead of ECS?** In the Rust app, one tracker is spread over many components. Undo, saving, crash recovery and recomputing each need their own code to gather them up again: about 1,800 lines in `history`, `op`, `persist` and `recover` **[measured]**. With one value:
- undo is the previous value;
- saving is writing the value out;
- a test compares two values.

ECS pays off with many thousands of objects changing every frame. You have tens. The one thing that does come in thousands, tracking dots, lives outside the project as plain arrays. If that ever stops being true, only `core` has to change.

### What isn't Blood

| Piece | Why | How it's contained |
|---|---|---|
| FFmpeg | Reads every video format. The Rust app uses it too. | A separate program. Blood starts it and reads its output. |
| CoTracker | The model runs on PyTorch. I found no version that runs without Python. | A separate program behind one small protocol, so it can be swapped later. |

---

## 2. Does Blood hold up? Yes

Step 1 is built. All figures are **[measured]** on 2026-12-31 with Blood 0.0.28 on your i9-13900K, RTX 4090 and 174 Hz screen, using 30 to 40 second test clips with the frame number painted into every picture.

**In a visible window, 1280 × 800**

| | 1080p60 | 4K60, Auto (1440p proxy) | 4K60, Original |
|---|---|---|---|
| Playing 8 s: frames skipped | 0 | 0 (4 in a run started just after the proxy was built) | 0 |
| Refreshes later than 25 ms | 0 | 1 of 1,389 | 1 of 1,349 |
| Sweeping the whole clip in 3 s: how far the picture trails | 2.4 frames, about 3 ms | 3.3 frames, about 6 ms | 11.5 frames, about 19 ms |

**Without a window**

| | 1080p60 | 4K60, Auto |
|---|---|---|
| Open to first picture | 0.14 s | **0.69 s, misses 0.5 s** |
| Jump to a part not built yet | 0.2 s | 0.6 s |
| Building the proxy | 1,310 frames a second | 296 frames a second |
| Sharp picture after stopping, average / worst | 0.15 / 0.20 s | 0.68 / **1.0 s, misses 0.7 s** |
| Wrong pictures in 300 jumps | 0 | 0 |

- FFmpeg alone needs about 0.43 s for a first 4K frame, so the first-picture target is tight. The sharp picture takes long because FFmpeg starts again each time.
- "Every frame" can't keep up with a fast sweep, by design: the picture trailed by about 450 frames at 4K Original.
- **Not tested yet:** five minutes of playback, real camera footage in the window, and the sound by ear.

---

## 3. Video, sound and scrubbing

This is the part that has to feel great, so it comes first. DaVinci Resolve is the reference, with 4K footage as the target.

**How it works.** When you open a video, FFmpeg makes a proxy: every frame as its own JPEG, plus a list of where each one starts. Any frame is then one read and one decode away, forwards or backwards. Normal video can't do that, because most frames depend on earlier ones.

**Rules**
- **The playhead follows the mouse** on every screen refresh.
- **What's drawn always matches the picture.** Tracks and objects are drawn for the frame on screen, never for the playhead, so a late picture can't make a good track look wrong.
- **Sharp when you stop.** The original frame replaces the proxy shortly after you stop moving.
- **Usable immediately.** You can scrub whatever is built so far. If you jump ahead, FFmpeg starts building from there.
- **Frame numbers are exact.** Frame 1,000 in the proxy is frame 1,000 in the original.
- **Tracking never uses the proxy.** It reads the original pixels.

**Settings**

| Setting | Choices | Default |
|---|---|---|
| Proxy size | Auto, 720p, 1080p, Original | Auto: times this computer on a real frame, then picks the largest size that keeps up |
| When pictures can't keep up | **Fast:** skip to the newest. **Every frame:** show each one in order, and let the playhead wait | Fast |
| Sound while scrubbing | On, Off | On |

"Every frame" is for checking a track, where seeing each position matters more than speed.

**Sound**
- The waveform sits on the timeline under the ruler.
- Scrubbing plays a short slice at each new position, as Resolve does. Stepping plays one frame's worth.
- While playing, the picture follows the sound, so they can't drift apart.
- Blood's new `audio` package makes and processes sound but doesn't play it. The app plays through Windows directly.

**Targets**

| Action | Target |
|---|---|
| Scrub to any built frame | on screen within 2 refreshes at 60 Hz |
| Step one frame, either way | next refresh |
| Play 4K60 footage | no dropped frames over 5 minutes |
| Picture against sound | within 1 frame |
| Open a video to first picture | under 0.5 s |
| Sharp frame after stopping | under 0.4 s at 1080p, under 0.7 s at 4K |

**The cost is disk space.** Proxies are capped at 20 GB in total, oldest deleted first, and building stops before the drive drops under 10 GB free. They can always be rebuilt.

---

## 4. The window

```
┌──────────────────────────────────────────────────────┐
│                                                      │
│                       video                          │
│             (objects drawn on top)                   │
│                                                      │
├──────────────────────────────────────────────────────┤
│ ▶  00:12:04  frame 724        Sketch Paint Pattern + │
├────────────┬─────────────────────────────────────────┤
│ ruler      │ |....|....|..▼.|....|....|....|....|    │
│ sound      │ ▁▂▅▇▅▂▁▁▂▃▅▇▇▅▃▂▁▁▁▂▅▇▅▂▁▁▂▃▅▇▇▅▃▂▁    │
│ Car        │     ███████████████████                 │
│  └ logo.png│        ██████████                       │
│ Hand       │  ███████████████████████████            │
└────────────┴─────────────────────────────────────────┘
```

One video, one timeline, one small toolbar. No panels to arrange. An object's few settings appear beside it when it's selected.

| Input | Does |
|---|---|
| Drag anywhere on the ruler | Scrub |
| Wheel on the timeline / Shift+wheel | Zoom at the pointer / pan |
| Wheel on the video / middle drag | Zoom / pan |
| Space, or J K L | Play, or shuttle |
| Left / Right | Step a frame |
| S / P / T | Sketch / Paint / Pattern |
| I / O | In and out points |
| Ctrl+Z / Ctrl+Shift+Z | Undo / redo |
| Delete | Delete the selected object |

---

## 5. Objects on the timeline

Everything on the timeline is an object: a bar with a start, an end, and a position on every frame.

| Kind | What it is | Where its position comes from |
|---|---|---|
| **Sketch** | Something you followed with your mouse | Your hand |
| **Paint** | Something you painted over | CoTracker |
| **Pattern** | Something that looks the same each time, like a cursor or a logo | Matching its pixels |
| **Point** | A dot you place by hand | Your keys, smoothly joined |
| **Media** | An image, GIF or video | Placed by hand, or follows another object |

- Drop a file on the window to add it as Media. Drag a bar to move it, drag an end to trim it. Ends snap to the playhead and to other bars.
- **Any object can follow any other.** Drag a logo's bar onto "Car" and the logo sticks to the car. This one rule replaces the Rust app's subjects, members, layers and nested views.
- **You can always correct by hand.** Drag any object on the video to pin it on that frame. The path bends to pass through the pin.

```
Project { video, objects, in, out }
Object  { id, name, color, follows: Option<Id>, guide: Option<Id>, first, last, pins, kind }
Kind    = Sketch { strokes } | Paint { strokes } | Pattern { looks } | Point | Media { file, size }
```

**A sketch can guide any tracker.** `guide` names the sketch that says roughly where to look. That keeps a tracker off look-alikes elsewhere in the picture.

One function answers "where is this object on this frame?" The viewport, timeline and export all use it.

**Undo** keeps the earlier project values. **Saving** writes the project as one readable JSON file, automatically. Tracking results are large, so they live in separate files that can be recomputed.

---

## 6. Motion sketch

Hold the mouse on something and follow it while the video plays. This carries over from the Rust app with its behaviour intact:

- **The size is measured, not set.** The box grows where your hand jiggles or races.
- **Your hand's delay is removed**, and the path is smoothed without adding any.
- **Pause and hold** to redo one frame. Sketch again over a stretch to replace it.
- **Playback slows down by itself** before a hard part.
- **The raw hand movement is kept**, so every setting can be changed afterwards.

The mouse is read about 1,000 times a second from Blood itself. Draft 1 said that would need native code; it doesn't.

---

## 7. Pattern tracking

The plain template tracker, including the cursor tracker, as one tool in pure Blood with no AI model.

1. Press T and drag a box or brush over the thing.
2. It finds the best match on every frame, near the guide if there is one.
3. If the thing changes shape (an arrow becomes a hand), show it the new look. One tracker can hold several.
4. Where nothing matches well, it says so and holds its position instead of guessing.

**Done when** it matches the Rust app on your hand-tracked cursor clips.

---

## 8. Paint tracking

1. Press P and brush over the thing. The brush lays down dots.
2. Tracking starts from there in both directions. The bar fills in as results arrive.
3. If it drifts, go to that frame and paint again. Only the affected stretch is redone.

**Many dots, one motion.** Hundreds of dots vote on how the object moved, turned and scaled. Dots that disagree with the rest are ignored. Between two paints, only dots that travel from the first to the second count. This logic works well in the Rust app and is worth carrying over.

**The model.** I found no CoTracker newer than CoTracker3. The newest useful version of it is [fastforks/cotracker](https://huggingface.co/fastforks/cotracker): the same model, tidied up to run faster.
- **Use its plain mode only.** That mode is ordinary Python you can read, with no precompiled files. The author's figures make it about 1.8 times faster than the original for the online version, with almost the same accuracy. I haven't run it here.
- **Skip its "kernels" mode.** It adds precompiled files, including a Windows DLL, which can't be checked the way source can. The page claims 4 times faster, but the author's own Windows test (22 November, an earlier version) shows no gain over plain mode.
- **Safety, checked 2026-12-30:** I read the parts that download and load files and found nothing harmful. The package on PyPI matches the public source, and the model weights are Meta's originals, checked by fingerprint. It's still a two-month-old project by one person, so pin version 0.5.1, keep it in its own Python environment, and turn off its network access after setup (`FASTFORKS_OFFLINE=1`).
- It needs PyTorch 2.8 or newer and NVIDIA driver 580 or newer. You have 621.
- The licence is still non-commercial.
- CoWTracker2 scores higher on paper, but it's heavy, needs a separate pass for every repaint, and has a stricter licence. Not now.

**What makes it fast.** The slow part is the model looking at each frame. Extra dots on the same frame cost far less. The Rust app makes the model look again for every tracker. Here, all painted objects share one look per frame.

**The risk** is small things, because the model shrinks the whole frame to 512 × 384. If that isn't accurate enough, a second pass follows the first result with a close-up crop. Decide by measuring on your own clips.

**Target:** 2,000 dots across all objects, at 60 frames a second or better **[estimate, to be measured first]**.

---

## 9. AI models (later, but the door is built in)

A model that can see may do most of the work. We don't design that now. Rule 2 already makes room for it, because everything the app can do is a command:

```
tt look  clip.ttp --frame 240            a picture of the frame, with objects drawn on it
tt pin   clip.ttp --object car --frame 240 --at 812,440
tt track clip.ttp --object car
```

The same commands can be offered as tools to any AI model through Blood's `mcp` package.

The likely split: the model says **what and roughly where** on a few frames, and CoTracker says **exactly where** on every frame between them. To be tested, not assumed.

---

## 10. Getting the motion out

- **Copy for Blender**, in the format your Blender add-on already reads.
- **JSON**, for everything else.

After Effects, Resolve and rendered video with media burned in come later, if you miss them.

---

## 11. What gets left behind

Nested views, Jev, TAPNext, the Inspector, the setup wizard, the updater, and all of the Python editor.

The Rust app stays installed and keeps working. Nothing in its data folder is touched. The new app uses its own.

---

## 12. Code layout

| Folder | Holds | Touches the outside world? |
|---|---|---|
| `core` | Project, commands, undo, timing, sketch, pattern matching, dot voting | No. Pure and fully testable |
| `video` | Proxy, FFmpeg, decoding | Yes |
| `win` | Calls Windows: sound, mouse, file picker, free disk space. Decides nothing | Yes |
| `track` | Talks to the CoTracker program | Yes |
| `app` | Window, timeline, `tt` commands | Yes |

Blood is pre-alpha and had three releases in the last three days, so the project pins 0.0.28 and upgrades on purpose. Windows support is marked experimental.

---

## 13. Order of work

Each step is something you can use, and the next one doesn't start until it's done.

| Step | You can | Done when |
|---|---|---|
| **1. Video** | Open, play, step and scrub, with sound | Every target in section 3 is met, and you say the scrubbing feels right |
| **2. Timeline** | Add points and media, move, trim, follow, pin, undo, save | You can stick an image to a hand-placed point, close the app, and find it all there again |
| **3. Sketch** | Follow something by hand | It feels like the Rust app or better |
| **4. Paint** | Paint something and get its motion | It matches or beats the Rust app on your own clips |
| **5. Pattern** | Track a cursor or logo | It matches the Rust app on your cursor clips |
| **6. Out** | Copy to Blender, export JSON | A real shot lines up in Blender |
| **7. AI** | Let a model drive | Planned after step 4, with real results in hand |

---

## 14. What your notes changed

| You said | Now |
|---|---|
| Drop ECS, but what's the reasoning? | Dropped. Reasoning in section 1 |
| Hear the sound and scrub through it, like Resolve | Sound is part of step 1 |
| Quality should scale with the computer | Proxy size, with Auto as the default |
| Skipping frames should be a setting | "Fast" or "Every frame" |
| Accuracy against speed | Tracks are always drawn for the picture on screen, in both settings |
| Resolve is the reference, 4K the target | Targets raised to 4K60 |
| Keep motion sketch, it can help other trackers | Section 6, and `guide` in section 5 |
| Keep the dumb template tracker (you circled the cursor tracker) | One Pattern tool covers both, section 7 |
| New private repo | `trackertools-blood` |
