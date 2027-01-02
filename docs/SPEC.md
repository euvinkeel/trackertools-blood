# trackertools in Blood: spec, draft 3 (2026-12-31)

A complete rewrite, not a port. Steps 1 to 6 of section 14 are built. This draft says what was built, where that differs from draft 2, and what was measured. Section 15 lists what your notes changed.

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
| CoTracker | Our program for it is Blood (`track/brain`). The network itself runs on Microsoft's ONNX Runtime and DirectML, two DLLs. The older one, in Python with PyTorch, is still there. | A separate program behind one small protocol, the same for both. |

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
- **Long videos keep what matters.** The proxy is in parts of about 256 MB. First come the frames around the playhead, then In to Out, the named ranges and whatever is tracked, then the rest. When the disk room for proxies is used up, the part that matters least and wasn't seen for the longest makes way. A frame that isn't there is made from the original when you go to it.

**Settings**

| Setting | Choices | Default |
|---|---|---|
| Proxy size | Auto, 720p, 1080p, Original | Auto: times this computer on a real frame, then picks the largest size that keeps up |
| Disk for proxies | 10, 20, 50 or 100 GB for all videos together | 20 GB |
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
┌──────────────────────────────────────────────────────────────────┐
│ ▣ Open │ Select Sketch Paint Pattern Manual Media │ a hint      ▣ │
├────────────┬──────────────────────────────────────┬──────────────┤
│ Objects    │                                      │ Details      │
│ Video      │               video                  │ Sketch 1     │
│ ├ Sketch 1 │     (objects drawn on top)           │ Delay    ──●─│
│ │ └ Hand   │                                      │ Steady   ─●──│
│ └ Logo     │                                      │ Motion       │
├────────────┤                                      │              │
│ Subjects + ├──────────────────────────────────────┤              │
│ The plane  │ 0:04.30   |◀ ◀ ▶ ▶ ▶|  − 100% +  Auto │              │
├────────────┴─┬────────────────────────────────────┴──────────────┤
│ Timeline     │ |....|....|..▼.|....|....|....|....|....|....|    │
│ Video        │ bunny.mp4                                         │
│ Sound  ♪ ──● │ ▁▂▅▇▅▂▁▁▂▃▅▇▇▅▃▂▁▁▁▂▅▇▅▂▁▁▂▃▅▇▇▅▃▂▁               │
│ ▾ Sketch 1   │     ███████████████████                           │
│   └ Hand     │        ██████████                                 │
├──────────────┴───────────────────────────────────────────────────┤
│ Saved Sketch 1   [Show in folder]                Cached at 1080p │
└──────────────────────────────────────────────────────────────────┘
```

The picture is always in the middle, with **playing** under it. The **tools** are along the top, with their keys. The **status line** along the bottom says what just happened, what is being tracked and what the cache does. Everything else is a pane:

- **Objects**: everything, under what it is inside of, with lines that show it. Click selects, double click goes inside, F2 renames. Drag a row onto another to put it inside, between rows to move it, onto "Video" to take it out. An eye hides something on the picture, a lock keeps the mouse off it.
- **Subjects**: what agents are to track. Drag an object onto one to put it in.
- **Details**: for what is selected, else for the tool in hand and the video. Sliders; one drag is one undo; a double click puts the default back.
- **Timeline**: a track for the video, the sound and every object, with its name in front. A tracked bar glows where the thing moves fast, against its own fastest moments. How much is Contrast, in the video's settings. Dark, on a red foot, is lost. Folding in the list folds here too.
- **Settings**: all settings and keys. Closed at first; opens loose, in the middle.

### Panes

- **Move** one by its name: to the left, the right or the bottom, between others, or onto another's name to share its place as a tab. A blue area shows exactly what it would get. Let go over the picture, it stays loose on top. Escape puts it back. The free part of the head takes all its tabs along.
- **Pull** the lines between panes, and the sides and corners of a loose one. A double click on a line puts it back.
- **Fold** with a double click on the name, and **close** with the cross that appears there. Ctrl+K has "Show or hide" for each pane, and "Put all panes back". F leaves only the picture and what is at the bottom, and F again brings exactly the rest back. The two buttons in the toolbar do that for one side.
- Alone at the bottom, the timeline has no head: its name is in the corner beside the ruler. Until somebody pulls its line, it is as high as its tracks need.
- In a small window the picture keeps at least 360 points. The sides get narrower, then only one is left: the one that was asked for last.
- When the picture gets more or less room, what you see stays exactly where it is. Only a picture that is shown whole is fitted again.

The package `panes` works all of this out with plain numbers; `app/panes.blood` draws it and has the mouse. One more pane takes a number, a line in `PANES`, its place in `usual_panes`, and what draws it in `inside_pane`. Where everything stands is one readable line in `panes.txt`.

The thin bright line at the top of the timeline is the cache: grey is not ready, blue is ready, white is in memory.

| Input | Does |
|---|---|
| Drag anywhere on the ruler | Scrub |
| Wheel on the timeline / Shift+wheel / Ctrl+wheel | Zoom at the pointer / pan / scroll the tracks |
| Wheel on the video / middle drag | Zoom / pan, also far past the edges, onto a dotted background. A double click there fits it again |
| Space, or J K L | Play, or shuttle |
| Q / E, or , and . | Slower and faster, also while following something |
| Left / Right, with Shift | Step a frame, or ten |
| S / P / T / G / D / M | Sketch / Paint / Pattern / Jev / Manual / Media |
| [ and ], or Ctrl+wheel | Brush size |
| F2 | Rename the selected object or range |
| Tab, Enter, or a double click | Go inside the object |
| Shift+Tab, or Shift+Enter | Out one level |
| Escape | Leaves the tool, then the selection, then one level |
| I / O / X | In point / out point / clear both |
| R | Keep In to Out as a named range |
| Up / Down | The range before / the next one |
| Ctrl+Z / Ctrl+Y | Undo / redo |
| Ctrl+E, or a right click and Export a video | The Export pane |
| Ctrl+C | Copy the selected object's motion for Blender |
| Ctrl+S / Ctrl+Shift+S | Save the project file / save as another one |
| Delete | Delete the selected object or range |
| A video or project file dropped on the window | A project opens. A video starts a project, or goes into the open one if that has none. The window lights up and says so while the file is held over it. On the setup screen it waits for Start |
| A picture dropped on the window | Puts it on the open video, as Media does |
| Ctrl+K or F1 | Find anything: every command and setting, by any word for it |
| Ctrl+, | The settings, and all the keys |
| F | Only the picture and the timeline, and all of it back |
| A click on the version at the top right | What's new |

What's new comes from `CHANGELOG.md`. `tools/news` puts it into the app, and its newest version into the exe.

---

## 5. Objects on the timeline

Everything on the timeline is an object: a bar with a start, an end, and a position on every frame.

| Kind | What it is | Where its position comes from |
|---|---|---|
| **Sketch** | Something you followed with your mouse | Your hand |
| **Paint** | Something you painted over | CoTracker |
| **Pattern** | Something that looks the same each time, like a cursor or a logo | Matching its pixels |
| **Jev** | Something you showed on a few frames | Jev, an AI model, looking where your sketch says |
| **Manual** | A dot you place by hand | Your keys, smoothly joined |
| **Media** | An image, GIF or video | Placed by hand, or follows another object |

- Press M to add Media. (Blood can't take files dropped on a window on Windows yet.) Drag a bar to move it, drag an end to trim it. Ends snap to the playhead and to other bars.
- **Any object can follow any other.** Drag a logo's bar onto "Car" and the logo sticks to the car. This one rule replaces the Rust app's subjects, members, layers and nested views.
- **You can always correct by hand.** Drag any object on the video to pin it on that frame. The path of a Manual dot or an image bends to pass through the pin. On a tracker only that frame changes: drag the thing, or any dot of its path, and the wheel brings neighbours along. What goes by hand is a bright strip on its bar. Drag an end of the strip and everything inside goes by hand, smoothly from pin to pin. A sketch is pulled instead (section 6).

```
Project { video, objects, in, out }
Object  { id, name, color, follows: Option<Id>, guide: Option<Id>, first, last, pins, nudges, kind }
Kind    = Sketch { strokes } | Paint { strokes } | Pattern { looks } | Point | Media { file, size }
```

**Inside.** One relation puts an object inside another: drop its bar on the other's, or make it while you are inside (section 6). It is set in under it on the timeline.
- A point or an image inside something moves, turns and grows with it (`follows`).
- A sketch, paint or pattern inside something keeps its own place in the video, because it was measured there (`guide`). If the outer one was sketched or placed, it also says roughly where to look, which keeps a tracker off look-alikes.
- So trimming, redoing or deleting the outer one never moves something you tracked. What was inside goes up one level.

One function answers "where is this object on this frame?" The viewport, timeline and export all use it.

**Undo** keeps the earlier project values. What someone else changes is worked into all of them, so undo only moves your own work. **Saving** happens by itself: at once in the app's own folder, and a few seconds later in the project's file.

**A project is a file**, `Name.trackertools`, with everything in it: the project, its takes and its tracks, but not the video or added images. The video is only something the project has: a project can have none yet, or be opened while its video is missing, and the video can be changed. Dropping a video on the start screen makes a file for it in `Documents/Trackertools`, called after the video; one that nobody has used yet is taken again, so they don't pile up. New project makes one without a video, and "New project with this video" an empty one on the open video. The name in the toolbar is the file's name. Typing another one there renames the file. Beside it stands whether the work is in the file: Saved, Saving, Not saved.

The file has a folder of its own in `%LOCALAPPDATA%\trackertools-blood\projects`, where work is saved at once; the file follows a few seconds later, on Ctrl+S and on closing. A renamed file keeps its folder, so agents at work notice nothing. If the file was changed elsewhere, the file wins and the work here is kept beside it. A file that was changed or removed while open is only written again after Ctrl+S. If the video isn't at its old place, it is looked for beside the file. A file from a newer version is refused and left alone. The start screen shows the last 12, with a picture. Tracking results are large, so they live in separate parts that can be recomputed.

Before 0.29 a project could be kept with its video only, without a file. When one of those is opened, it is brought into a file with its name. The old folder stays as it was.

An agent opens a project by its file. Given a video, it gets the project on it that was worked on last, or a new one.

**Everything in one zip.** "Pack to send, with the video" (the project's menu, the right-click menu, Ctrl+K) makes `Name.zip`: the project file, the original video and the added pictures, as they are. Nothing in it says where things were on your computer. Someone drops the zip on trackertools, and it is unpacked to `Documents/Trackertools/Name` and opened as you left it. Unzipped by hand it works too: the project file finds its video and pictures beside it, and the video plays without trackertools. The same zip opened again is the same project, unless it was changed since; then it gets a folder of its own, so nothing is written over. Pictures that can't be found are left out, and it says so. Zips may be larger than 4 GB **[measured: 4.4 GB packed in 4 seconds, and opened again]**.

**Ranges.** A long recording has a few good moments. Set In and Out, press R, and that is a range, with a name: "Clip 1", until you call it something else. Ranges are thin bars right under the ruler, and take no room while there are none.

- A click makes a range the current one: In and Out are set to it, and the playhead goes to its start. So new paint and patterns are tracked on it, and an export has its frames. A double click also fits the timeline to it.
- Its ends can be dragged. If it is the current one, In and Out go along.
- With nothing selected, the details list all ranges. Going from one to the next is one step of undo, however many there were.
- Agents are told the ranges, as what matters in the video, and can add one if you ask for it.
- Ranges that overlap lie under each other, in as many rows as it takes.
- A range can belong to a subject or a note: "Only in" says so, and it can name several. An agent is then told to work on those frames and nowhere else. They stand out on the timeline while that subject or note is open.
- "Each range" in an export means those of the subject or note it is about. Without any, it means the ranges that belong to nobody, and if there are none of these either, all of them.

---

## 6. Motion sketch

Hold the mouse on something and follow it while the video plays. This carries over from the Rust app with its behaviour intact:

- **The size is measured, not set.** The box grows where your hand jiggles or races.
- **Your hand's delay is removed**, and the path is smoothed without adding any.
- **Pause and hold** to redo one frame. Sketch again over a stretch to replace it.
- **What is beside it comes along.** The frames up to *Reach* seconds away (0.4 at first) are pulled too, less and less, as with proportional editing in Blender. With the Select tool, drag the point, the box or any dot of the path. The wheel changes the reach while you drag, and a hill on the timeline shows it. At 0 only that frame changes.
- **A pull moves the hand, not the path.** The mouse's own movement is shifted, and the path, the smoothing and the box are worked out from it again. The recording itself never changes: pulls are a list in the project.
- **Auto speed**: playback slows down before a hard part and speeds up slowly after it. It knows what is coming from the thing you are inside of, or from the last time you followed the same thing: how sharply it swerves in the next second, and where the box grew. Slowest, fastest and sensitivity are settings. The sound slows along. Your own speed (Q and E) multiplies what it picks, so at 150% everything is half as fast again. A first sketch plays at normal speed: reacting to the hand alone was worse than simply playing slower.
- **The raw hand movement is kept**, so every setting can be changed afterwards.

The mouse is read once per screen refresh. Tests showed that is enough even at 60 Hz.

**Sketches inside sketches.** Follow something roughly, then press Tab to go inside. The picture now rides along with it and zooms in, so the thing stands nearly still and your hand only has to follow what is left. Sketch again in there for the fine part, as deep as you like.

- Only its own box is shown, not those of what it is inside of itself. With nothing selected, the details have its settings. `Video › Runner › Hand` at the top left shows where you are, and each name is a way back.
- Going in and out glides for 0.3 seconds. The zoom stays the same while you are inside: a zoom that breathes would change what your hand means.
- Every tool works in there, and what you make belongs there.
- A hand movement counts by its size on screen, so the settings feel the same at every depth.
- The app never goes in or out by itself.

**[measured]** In a simulation, the same shaky hand was off by 6.7 pixels outside and 2.5 inside. The Rust app measured about three times better too. With auto speed inside, a simulated hand was off by 9.3 pixels instead of 24.0, and 21 seconds of video took 27. The design follows Figma, Unity's prefab mode, Mocha's stabilised view and Resolve's path bar. No study was found that compares tracing by hand in a riding picture with tracing in a still one.

---

## 7. Pattern tracking

The plain template tracker, including the cursor tracker, as one tool in pure Blood with no AI model.

1. Press T and drag a box round the thing.
2. Every frame is searched on its own for the likeliest places. Then the likeliest path through them all is chosen, near the guide if there is one.
3. If the thing changes shape (an arrow becomes a hand), show it the new look. One tracker can hold several.
4. Where nothing matches well, it says so and holds its position instead of guessing.

**Done when** it matches the Rust app on your hand-tracked cursor clips.

**[measured]** Within 3 pixels of your hand-made tracks: 96.4% of frames on the long clip with two looks, and 85.3% on the first clip with four. The Rust app's recorded numbers are 87 to 88% and 59%, but with one look, so that isn't a like-for-like race. With one look, this one gets about 70 to 78% on the long clip. It searches 110 to 240 frames a second.

---

## 8. Paint tracking

1. Press P and brush over the thing. The brush lays down dots.
2. Choose which way to track it: Back, Both or Forward, in the paint's settings, as in Resolve. The bar fills in as results arrive. Stop keeps what there is, and asking again goes on from there. While a paint is asked to be tracked, paint added to it is tracked too. Nothing is tracked by itself, and never just because a video was opened. CoTracker's setup, its state and its errors are in the same place.
3. If it drifts, go to that frame and paint again. Only the affected stretch is redone.

**Many dots, one motion.** Hundreds of dots vote on how the object moved, turned and scaled. Dots that disagree with the rest are ignored. Between two paints, only dots that travel from the first to the second count. This logic works well in the Rust app and is worth carrying over.

**What was built.** CoTracker3, with Meta's own weights, in about 400 lines of Python that are ours (`track/model.py`, `track/worker.py`). It needs only PyTorch, so none of the packages below are installed. Each painted thing gets a close-up that moves, turns and zooms with it, and if it is lost, the whole picture is searched for its look.

**Without Python.** `track/brain` is the same worker in Blood. Its graphs (`track/brain/*.onnx`, made by `make.py` from `track/model.py`) hold no weights: they say where each lies in Meta's own file, which is downloaded and left as it is. A graph is Meta's network in another form, so it carries CoTracker's licence, CC BY-NC 4.0: not for commercial use. Many dots are solved in groups, as big as the free memory of the card allows.

**[measured]** On clips with known motion, 4K at 23.976 and 1080p at 30 and 60 frames a second, painted in the middle and tracked both ways: half of the frames within 0.12 pixels (counted at 1080p), the worst 0.31. After being hidden completely, it is found again within 2 to 5 frames. About 73 frames a second with 200 dots and 17 with 1,000, because it holds back on purpose.

**It leaves the graphics card to you.** It rests after every step, so it takes about 60% of the card, and everything else goes first. Before, searching for a lost thing could hold the card for 187 ms at a time, and the whole computer stuttered. Now nothing else waits longer than about 2 ms. After two minutes without work it closes and frees the card's memory.

What follows is the research from before that decision.

**The model.** I found no CoTracker newer than CoTracker3. The newest useful version of it is [fastforks/cotracker](https://huggingface.co/fastforks/cotracker): the same model, tidied up to run faster.
- **Use its plain mode only.** That mode is ordinary Python you can read, with no precompiled files. The author's figures make it about 1.8 times faster than the original for the online version, with almost the same accuracy. I haven't run it here.
- **Skip its "kernels" mode.** It adds precompiled files, including a Windows DLL, which can't be checked the way source can. The page claims 4 times faster, but the author's own Windows test (22 November, an earlier version) shows no gain over plain mode.
- **Safety, checked 2026-12-30:** I read the parts that download and load files and found nothing harmful. The package on PyPI matches the public source, and the model weights are Meta's originals, checked by fingerprint. It's still a two-month-old project by one person, so pin version 0.5.1, keep it in its own Python environment, and turn off its network access after setup (`FASTFORKS_OFFLINE=1`).
- It needs PyTorch 2.8 or newer and NVIDIA driver 580 or newer. You have 621.
- The licence is still non-commercial.
- CoWTracker2 scores higher on paper, but it's heavy, needs a separate pass for every repaint, and has a stricter licence. Not now.

**What makes it fast.** The slow part is the model looking at each frame. Extra dots on the same frame cost far less. The Rust app makes the model look again for every tracker. Here, all painted objects share one look per frame.

**The risk** is small things, because the model shrinks the whole frame to 512 × 384. If that isn't accurate enough, a second pass follows the first result with a close-up crop. Decide by measuring on your own clips.

**Not reached:** 2,000 dots at 60 frames a second. A calm computer matters more.

---

## 9. AI models

### Jev (a prototype)

Jev is TypeSafe's model. It gets pictures and answers with a box. It doesn't follow anything: each frame is a question of its own, so it can't drift, and it finds a thing again after it was hidden.

1. Sketch roughly where the thing goes. The sketch only says where to look. It doesn't have to sit on the thing.
2. Press G, pick that sketch, and drag a box round the thing on one to five frames. Three is good.
3. Set the start, the end and how often to ask: every 1, 2, 3, 4 frames, or a number of your own.
4. Press "Find it with Jev". The cost is shown first.

**What is sent.** For each frame, a crop round the sketch, as big as the sketch's box and its padding say, and the crops you took, with the thing outlined. Never the whole frame, unless the sketch's box is that big. If the thing is small in the crop, Jev looks a second time, closer, and also gets the same place 0.05 and 0.1 seconds before and after: a small thing stands out by how it moves.

**Hidden or not.** A box always comes back, also for a thing that isn't there. So Jev is also asked how much of the thing can be seen, and that decides. Confidence sets how sure it must be. It can be changed afterwards without asking again. Between the frames Jev knows, the thing moves the way your sketch does.

**Guess the hidden ones** asks where the thing must be on frames where it can't be seen, with pictures from before and after. It is never done by itself.

**All over at once.** No question needs the answer to another. The video is read in six places, and 24 questions are on their way at the same time, so the answers come in all along the timeline.

**[measured]** On your bunny clip, 29 frames with the bunny in sight and 20 without, three looks, a limit of 50%:

| Sketch | What goes along | Right | Wrong | Hidden frames recognised |
|---|---|---|---|---|
| Rough | nothing | 25 | 1 | 18 |
| Rough | moments before and after | 29 | 0 | 17 |
| Very rough, two thirds wider again | nothing | 18 | 2 | 19 |
| Very rough | moments before and after | 27 | 0 | 19 |
| Close | nothing (it isn't needed) | 28 | 0 | 20 |

A picture of the differences, and one with the moments in red, green and blue, did worse than the plain frames. Taking out the camera's movement made no clear difference, but the camera hardly moves in this clip.

Your friend's finished video gives a place for the bunny on frames 3 to 130. Against it, half of Jev's boxes are within 1.6 pixels. It also showed that Jev took a pink ball for the bunny on three hidden frames, 52 to 57% sure. So the limit is now 60%. With that, no box was wrong, also on 41 frames that weren't used to choose it.

At $0.042 for a million tokens, 100 frames cost about 6 cents with a rough sketch and 1 cent with a close one. 43 frames with a rough sketch took 2.1 seconds.

Guessing was not clearly better than following the sketch. With the thing painted out, guesses were 8 to 10 pixels off with the close sketch, and the sketch's own motion 5. In the real gaps the guesses were nearer. That is why it is a button of its own.

**The key.** It is pasted once in Jev's settings, and lies in the app's data folder. It is never in a project, in a message or on a command line.

### Letting a model drive

A model that can see may do most of the work. We don't design that now. Rule 2 already makes room for it, because everything the app can do is a command:

```
tt look  clip.ttp --frame 240            a picture of the frame, with objects drawn on it
tt pin   clip.ttp --object car --frame 240 --at 812,440
tt track clip.ttp --object car
```

**What was built.** `tt-mcp` offers the same work as 21 tools to any AI agent, over MCP. It works on the same project as the window, at the same time.

**Working together.** You and several agents can be in one project. Everything here goes through the project's folder, there is no server.

- **Who is here.** Each agent writes what it is at into `with/` in the project's folder. The window shows it at the top, on the picture and on the timeline. An agent that is ended is gone at once: it holds a lock on a file as long as it lives.
- **Several on one connection.** Subagents often share the connection of the agent that started them. Another name in `open_video` is then another agent: `agent/crew` keeps who it is, its subject and its undo. From then on each call says with `me` whose it is, and one that doesn't is refused and told how. They all work on the same project.
- **Claims.** An agent claims a thing with a box round it, on the frame where it shows best: a note in a subject it takes (`agent/claim`). The box is held against everything followed there and every other box, half a second before and after. If they have a quarter of their area in common, the claim is refused with who has it, and `apart` says that it is another thing all the same. The box is in the agent's colour in the window, and in the pictures other agents look at. It also tells how large the thing is, and so how far apart two paths may be and still be the same.
- **Nothing is done twice, or lost.** `merge` makes one of two objects on the same thing: what the first lacks or only guessed comes over, moved by the distance between the two spots. `subject` with `give` hands a subject over, with what was made for it.
- **Where to look.** Without a free subject `next` gives each agent a stretch of its own: the whole, from the middle on, from a quarter on, and so on. Nobody's start moves when another one comes. `covered` tells who has what where, and which frames nobody looked at closely.
- **For all the time it is there.** The first `done` also shows up to three frames before the path begins and after it ends, round where the thing would be if it went on (`agent/whole`), and names tracks of others that stop or begin there. Nothing outside the owner's time frame is asked for. `look` without frames, and an agent's first `next`, show 16 whole frames from all over. Cuts aren't looked for: on a dark video with many changes of view, FFmpeg's measure for that found almost none of them **[measured]**.
- **Seeing more.** `look` can change the picture it gives as a photo program does (`agent/adjust`): levels, brightness, contrast, gamma, saturation, one channel, invert, blur, sharpen, outlines. The video and all places stay as they are.
- **Nobody is stuck for the others.** Who holds a subject with nothing of theirs in it, and has changed nothing for five minutes, can be relieved: `next` gives such a subject out last, and the one before is told.
- **When a thing can be seen.** An object can say for any frames that it is partly covered, hidden, outside the picture or not there, and why (`core/spell`). Where it isn't there it has no place, where it is hidden its place counts as a guess. What nobody said anything about counts as seen; a hole without a reason is allowed, and told as that. The timeline cuts out, dots or halves the bar there. A subject's details show all its objects together as one line. Two people's or agents' words about the same object are merged, like everything else.
- **Is it the same thing?** Two subjects can be linked as the same, different or maybe, with reasons (`link`). The same: they become one. Different: nobody is asked about these two again. Maybe: an open question, listed in `status` and by `next` until an agent or the owner settles it; each one's reasons stay with it. `compare` shows what speaks for it (`agent/compare`): both enlarged at the same scale, and both paths on one picture, carried straight on across the time between, with their speeds, how far apart they end up, and how others moved meanwhile. It decides nothing. Things with a look of their own are told apart by that; lights that all look alike only by their path and their order.
- **Exact places.** `measure` takes a rough place and finds what stands out there from the rim of a small piece round it (`agent/measure`). It knows nothing about things, and says when nothing stands out.
- **Watching them.** `app/team` draws it. An agent's file says its model, since when it is here, and which parts of which frames it looked at last; a small copy of that picture lies beside it. The timeline has a line for each, the picture shows the part as a finder, a click on a name goes along, and the pane Agents has all of it. Nothing waits for that: pins come in as fast as they are made.
- **Who does what.** The app keeps the order, so the agents needn't talk about it. `next` hands out the free subject closest to where the agent is, under the project's lock. The first `done` shows the thing in the middle of up to 16 tiles, from the longest ways between two pins; the second finishes it. Something made on top of another one's, on more than half of the frames they share, is told once. `say` passes on a short message: a file in `with/said`, for half an hour. `subject` with `back` sends a finished one back.
- **Changes meet.** Each one's changes are merged into what the others saved, object by object, pin by pin. If two change the same pin, the later one counts.
- **Everyone's own undo.** Undo takes back your own last change. What others did in the meantime stays. To take back something an agent did, use Take back on its card.
- **Subjects and their annotations.** A subject is what is being tracked, whatever it is: "End of the binoculars", "Player". It has a name and no place of its own. Its annotation is all that is known about it: notes (a box on a frame, with words), and references to anything in the project, such as a rough sketch that says about where it is. While a subject is open, what you make joins it. "Copy prompt" gives a text to paste into any chat. It is short, because the agent reads the annotation itself, as it is at that moment, pictures included. An agent takes on a whole subject, puts what it makes into it, and marks it done with one sentence.
- **The whole project.** With nothing selected, the details show "About this project": words that go for all of it. Every agent reads them when it opens the project, whichever subject it does, and is told when they change. "Copy Project Prompt" in the toolbar is the same for every agent: where trackertools is and how to get its guide, the video, those words, the subjects with their state, and how they work together. Nobody leads. It begins with what a root agent does that is told to spawn others: it gives each the same whole prompt. Those that track follow the rest. An order for many things belongs to all of them: whoever finds one that nobody has claims it and tracks it. The prompt names no kind of thing and no harness.
- **Text boxes.** Every field is the app's own box (`app/pen`), because the package's field is one line and can't be selected by dragging. What is said about a subject or in a note breaks into lines and grows, up to half the details, then scrolls by lines. Dragging, double and triple clicks, Shift, Ctrl with the arrows, Home, End, Backspace and A, C, X, V, Z, Y do what they do everywhere. Enter starts a line in the long ones; Escape, or a click elsewhere, is done. In the card of a new note Enter keeps it, and Shift+Enter starts a line. The @ names have the colour of what they mean, and Ctrl+click goes there. A box that was typed in has its own undo; otherwise Ctrl+Z is the app's.
- **Names with an @.** Everything in a project has a short name of its own: `@eye`, `@intro`, `@note7`. It comes from its name, in small letters and without spaces, with a number if two would be the same. Type @ in a note or in what a subject says, and a list offers them. The text stays plain text. If you rename a thing, the texts change along, in the same step of undo. Agents read what each one is, and can use these names with every tool.
- **Guesses.** A pin can be marked as a guess, for where the thing can't be seen. Guessed stretches look different on the picture and the timeline. The exports have them, because somebody worked them out; what they leave out is where a tracker itself was unsure.

**Connecting one.** The setup screen lists Codex, Antigravity, Cursor and OpenCode if they are on the computer, each with a Connect button. It adds one entry to that program's own list of servers, changes nothing else there, and keeps a copy of the file from before. For any other agent, "Copy instructions" gives a text to paste into a chat: it says how to connect, and where the guide is (`docs/AGENTS-GUIDE.md`, which every copy of the app brings along). An agent that has only the file can start it, or `tt-mcp.exe`, with `--help`: it prints the same text and the guide, without a window. `--connect NAME` is the Connect button. What agents are here for is sent when they connect, and again with the first project they open, because not every program shows its agent the first (`kit/words.blood`).

The likely split: the model says **what and roughly where** on a few frames, and CoTracker says **exactly where** on every frame between them. To be tested, not assumed.

---

## 10. Getting the motion out

- **Copy for Blender** (Ctrl+C), in the format your Blender add-on already reads. Frames where the thing wasn't seen are left out, and Blender goes straight between their neighbours.
- **Save for Premiere** writes `clip - Name for Premiere.json` beside the video, in the format the friends' panel in Premiere loads (`cotrack.tracks`, version 3, the first trackertools' own). Frames where the thing wasn't seen are left out. See `docs/PREMIERE.md`.
- **Save JSON** puts every frame in a file beside the video, with what was seen and what was guessed. It never writes over a file.

**Which frames.** Where In and Out are set, or there are ranges, a small choice above these buttons says what goes out: In to Out, everything, or each range. For each range, Save for Premiere and Save JSON write a file of its own, `clip - Name - Clip 1.json`. The clipboard holds only one thing, so Copy for Blender takes In to Out then. The formats are the same for a part: frame numbers and times count from the start of the video, and the video's length is that of all of it. If the thing isn't there on those frames, nothing is written, and it says so.

**[measured]** A tracked cursor was copied from the window, pasted with your add-on in Blender 5.3, and stood in the middle of the picture in all four frames that were rendered.

After Effects and Resolve come later, if you miss them.

### Exporting a video

The Export pane (Ctrl+E, a right click on anything, or Export in the toolbar) makes a finished video. While it is open, the picture shows the result itself, frame by frame, with the choices above it: Result or Video. Nothing in the pane is a guess about how it will look.

**Demo of the tracking** (the switch at the top of that pane, or the palette) makes the whole video with everything that was tracked drawn over it, to show others. Each subject has its own colour and its name; a tick list says who is in it, and things in no subject can be added. `render.Flair` is its look: what is drawn around each thing, its name, the way it came, guesses, arrows to things outside, close-ups that hold a thing still, a list of names, a timeline, and how dark the rest is. Six looks are ready-made (`render.FLAIRS`). `render/show.blood` draws it all, for the file and for the window, so they can't differ. Each close-up has one place for as long as it is there. When its thing is lost it waits `Flair.linger` seconds with the last good picture, and only then fades (`render/close.blood`). All of that is worked out for the whole video beforehand, so it looks the same wherever one starts to watch. Its letters are baked in from Inter (`tools/font.py`), so a video looks the same on every computer. In and Out don't count for a demo unless that is chosen.

- **Camera.** What is selected stays in the middle, or in its place as on one frame, or nothing is held. Smoothing lets slow movement through. Turning and growing can be taken out too. Where the thing wasn't seen, the camera goes straight on to where it is next.
- **Picture.** As the video, smaller, tall for phones, square, or any size. Zoom and place with the sliders, or right on the picture with the mouse and the wheel. Past the video's edge: black, zoomed in until nothing is empty, or the camera stops at the edge.
- **On it.** A dot, ring, cross, box or target on the thing, and the pictures that were put on the video. Behind them: the video, black, or nothing (see-through, in formats that can).
- **File.** H.264, H.265, ProRes 422, DNxHR HQX, ProRes 4444, WebM, GIF, or a folder of PNGs. Quality, frames a second, sound, and the graphics card's encoder. It lands beside the video with a name of its own, or where you say. It never writes over a file by itself.
- **Frames.** In to Out, everything, or a file for each range.

Exports wait in line and run while you work on, also when you open another video. Each can be stopped, and a stopped one leaves nothing behind. Closing the window while one runs asks first.

The package `render` reads the original video with FFmpeg, draws each frame on the processor, and writes with FFmpeg. `app/wish.blood` holds the choices (saved as one line in `settings.txt`), `app/preview.blood` draws the result with the same numbers, `app/deliver.blood` has the line of exports on a thread of its own. Windows can't draw turned pictures in Blood yet, so the preview turns the frame on the processor first.

**[measured]** 297 frames at 1920 x 1080 took about 2 seconds. Finished frames and the preview were compared by eye in two shapes, turned and zoomed: the same picture. An hour at 60 frames a second can be chosen, smoothed and stopped; each step of the smoothing slider takes about 0.1 seconds there.

**Right click** on the picture, the objects or the timeline opens a short menu with what can be done to that thing.

---

## 11. Setup, and giving it to someone

**One file.** `trackertools.exe` is all there is to send, about 8 MB. The other programs, CoTracker's graphs and the guide for agents are packed at its end. It puts them into the app's data folder when it starts, and again when a newer one is started.

**One button.** If FFmpeg is missing, the setup screen comes up by itself. "Do everything for me" gets FFmpeg (119 MB) and CoTracker (129 MB: Microsoft's ONNX Runtime and C++ runtime, and Meta's weights), each from where its makers put it. FFmpeg comes first, and you can start as soon as it is there. The screen is also behind Setup on the start screen.

- Every file has a fixed version, and is only used if its SHA-256 is the one written in `kit/files.blood`.
- A download that stops goes on from there the next time, also after the app was closed.
- Nothing is installed in Windows: no Python, no administrator rights.
- An agent can do the same with the tool `setup`.

**[measured]** With an empty data folder, no FFmpeg and a made-up user folder on the owner's PC, everything was there 9 seconds after the press. CoTracker then followed something with what had just been downloaded. Not tried: a second computer, Windows 10, an AMD or Intel graphics card, and the agents' own programs.

The file isn't signed, so Windows may warn about it the first time.

---

## 12. What gets left behind

Nested views, TAPNext, the Inspector, the updater, and all of the Python editor.

The Rust app stays installed and keeps working. Nothing in its data folder is touched. The new app uses its own.

---

## Commands, settings and keys

One list (`app/commands.blood`, `app/options.blood`) has every command and setting: its name, other words for it, one to three tags, and its keys. The palette, the settings, the keys and the hints on buttons all read that list, so nothing can be missing from one of them.

- **Palette** (Ctrl+K): type, Enter. It lists what was done lately first, and says why something can't be done right now.
- **Settings** (Ctrl+,): a pane with one search for settings and keys. The window's keys go on working beside it, except while something is typed there or a key is being given. Without a search, everything stands under its first tag. The tags on the left count what is left. "Changed" shows what differs from how the app came.
- **Searching** forgives typing slips, knows other words ("shortcuts", "opacity"), first letters, and keys ("ctrl+s"). Results stand in the order of how well they fit, never in groups.
- **Keys** are changed right in the row. If another command has the key, it says which one, and you take it, swap, or leave it. Two commands never share a key.
- **Changes work at once.** There is no Apply. Every changed row has a button that puts it back. Only the differences are saved, in `settings.txt` and `keys.txt`.

## 13. Code layout

| Folder | Holds | Touches the outside world? |
|---|---|---|
| `core` | Project, commands, undo, timing, sketch, pattern matching, dot voting | No. Pure and fully testable |
| `video` | Proxy, FFmpeg, decoding | Yes |
| `win` | Calls Windows: sound, file picker, free disk space. Decides nothing | Yes |
| `track` | Talks to the CoTracker program, searches for patterns, works out paths | Yes |
| `jev` | Cuts the crops, asks Jev, and keeps the key | Yes |
| `kit` | Downloads and installs what the app needs, unpacks the one file, connects AI agents | Yes |
| `render` | Makes finished videos: where the picture lies on each frame, the marks, the formats | Yes |
| `store` | The project's folder and the project file, shared by the window and AI agents | Yes |
| `panes` | Where the panes stand: docks, tabs, loose ones, lines, and all of it as one line of text | No |
| `find` | Searching the list of commands and settings, and who has which key | No |
| `app` | The window and the timeline. Also runs without a window | Yes |
| `agent` | The MCP server | Yes |
| `bench` | Measures the workers on a real clip | Yes |

**Without a window.** `trackertools CLIP --headless` is the whole app with no window and no sound, driven by lines of text: `down 300 200`, `key Enter`, `state`, `shot picture.png`. `state` also tells where every pane is. Everything is tested that way, so tests don't take over the screen, the mouse or the speakers.

**Long videos.** Everything the window does between two refreshes stays under 1 ms for an hour at 60 frames a second with 20 objects **[measured without the graphics card]**. Longer work, such as a paint's path, has threads of its own.

Blood is pre-alpha and had three releases in the last three days, so the project pins 0.0.28 and upgrades on purpose. Windows support is marked experimental.

---

## 14. Order of work

Each step is something you can use, and the next one doesn't start until it's done.

| Step | You can | Done when |
|---|---|---|
| **1. Video** | Open, play, step and scrub, with sound | Every target in section 3 is met, and you say the scrubbing feels right |
| **2. Timeline** | Add points and media, move, trim, follow, pin, undo, save | You can stick an image to a hand-placed point, close the app, and find it all there again |
| **3. Sketch** | Follow something by hand | It feels like the Rust app or better |
| **4. Paint** | Paint something and get its motion | It matches or beats the Rust app on your own clips |
| **5. Pattern** | Track a cursor or logo | It matches the Rust app on your cursor clips |
| **6. Out** | Copy to Blender, export JSON | A real shot lines up in Blender |
| **7. AI** | Let a model drive | The door is open: the MCP server. The rest is planned with real results in hand |

Steps 1 to 6 are built.

---

## 15. What your notes changed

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
| Scattered buttons; a list like an explorer, settings on the side, tools on top, real tracks, a volume slider, auto speed | Section 4, and auto speed in section 6 |
| Q and E for the speed, relative; Tab in, Shift+Tab out; pan far past the edges; proportional editing of the hand under a sketch; recent projects | Sections 4, 5 and 6 |
| A Jev tool: a rough sketch says where, a few crops say what, and Jev draws the boxes | Section 9 |
