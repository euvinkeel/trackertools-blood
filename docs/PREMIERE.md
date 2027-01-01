# Adobe Premiere: how plugins work, and what we can do

Research from 2026-12-31. Nothing here was tried in Premiere: there is none on this PC.

How sure each statement is:
**[doc]** Adobe's documentation. **[staff]** an Adobe employee on a forum. **[code]** seen in a working open-source tool. **[forum]** only somebody's claim. **[guess]** mine.

## How it works, in one minute
- Every clip on Premiere's timeline has a built-in effect called **Motion**: Position, Scale, Rotation, Anchor Point. Each can have **keyframes**: "at this time, this value". Making a clip follow the bunny means writing many keyframes there. Nothing else is needed.
- A **plugin** can be a **panel**: a small window inside Premiere, made like a web page (HTML and JavaScript). Its buttons can read the timeline and write keyframes. Adobe's current system for this is **UXP**.
- A panel is a folder with a page, a script and a `manifest.json` (its name, and what it is allowed to do). While you build it, Adobe's free **UXP Developer Tool** loads the folder. When it is done, the same tool packs it into one **.ccx** file. Your friend double-clicks that file and it is installed. No review, no fee and no signing. [doc]
- So the tracking stays in our app. The panel only carries the numbers over. That is a small script, not a big program.
- Your friends' "EditKit Facecam Follow" looks like exactly such a panel, half finished.

## The recommendation
**Make one small UXP panel, "trackertools", that pastes our motion onto the selected clip.**

| Step | What | Our app | Panel |
|---|---|---|---|
| **1. Smallest useful thing** | Ctrl+C in trackertools, select the clip in Premiere, press **Follow** | **no change** | about 200 lines |
| **2. Nice** | "Track this clip" in Premiere opens it in our app; "Send to Premiere" brings it back | about 150 lines | about 300 more |
| **3. Maybe later** | Stick a picture onto the bunny, live update, an XML file for old Premieres | 50 to 150 lines each | 100 to 200 each |

Sizes are estimates. **[guess]** Step 1 needs no change because "Copy for Blender" already puts everything needed on the clipboard as text: x and y per frame, frame rate, video size and path. A panel may read the clipboard. [doc]

If the friends already have a panel that works, don't make a second one. Give them the code below and our format, and let theirs read it.

### Step 1: what the friend does
1. In trackertools: track the bunny, press Ctrl+C.
2. In Premiere: click the clip on the timeline.
3. In the panel (**Window > UXP Plugins > trackertools**): set **Zoom** (say 200%), leave **No black edges** on, press **Follow**.
4. The panel says "1,043 keyframes written". One Ctrl+Z takes them all away again.

### Step 2: what it could become
1. Select a clip, press **Track this clip**. Our app opens that video at the part used on the timeline.
2. Track. Press **Send to Premiere**.
3. The panel shows "Bunny, 1,043 frames, 3 gaps". Choose **Follow** or **Stick the selected graphic to it**, set zoom and smoothing, press **Apply**.
4. Track better later: **Send** again, **Apply** again. The old keyframes are replaced.

For that, our app needs: a start command with a time range, a `trackertools:` link registered in Windows, and "Send", which writes the motion to a folder the panel looks at once a second.

## The sum
`W, H` size of the video. `SW, SH` size of the sequence. `x, y` the bunny in pixels of the video, from the top left. `s` zoom (2 = 200%). `T` where the bunny should be on screen, normally the middle `(SW/2, SH/2)`.

```
Px = Tx - s * (x - W/2)          Position X in Premiere = Px / SW
Py = Ty - s * (y - H/2)          Position Y in Premiere = Py / SH
Scale = 100 * s
```

**No black edges:** keep `Px` between `SW - s*W/2` and `s*W/2`, and `Py` the same with `SH` and `H`. This needs `s` of at least `max(SW/W, SH/H)`. Near the edge of the video the bunny then leaves the middle.

*Example:* video and sequence 1920 × 1080, zoom 2, bunny at (1500, 300). P = (-120, 1020), which is (-0.0625, 0.9444). Without black edges, Px becomes 0.

**A better way to try: move the Anchor Point instead.** Anchor Point = `(x/W, y/H)` per frame, Position fixed at `(0.5, 0.5)`. The bunny then stays in the middle *whatever the zoom is*, so the friend can change or animate Scale by hand afterwards. That the anchor is a fraction of the *clip's* size is **[code]**, not documented. Test it first (check 4 below). If it works, make it the normal way.

**To stick a graphic onto the bunny:** its Position is where the bunny is on screen, `P + s * ((x,y) - (W/2,H/2))`, with P and s read from the video clip's own Motion.

These sums hold when the anchor is in the clip's middle, rotation is 0, and **Scale to Frame Size** is off.

## The core of the panel
Built from Adobe's reference and sample. **Never run in Premiere.** With a stand-in for Premiere, it gives the numbers of the example above.

```js
const ppro = require("premierepro");

async function follow(zoom, noEdges) {
  const text = (await navigator.clipboard.getContent())["text/plain"];
  const m = JSON.parse(text);
  if (m.format !== "trackertools-motion" || m.version !== 1) throw Error("No trackertools motion on the clipboard");

  const project = await ppro.Project.getActiveProject();
  const seq = await project.getActiveSequence();
  const items = await (await seq.getSelection()).getTrackItems();
  const clips = items.filter(i => i instanceof ppro.VideoClipTrackItem);   // the sound is selected too
  if (clips.length !== 1) throw Error("Select one video clip");
  const clip = clips[0];
  if (await clip.getSpeed() !== 1 || await clip.isSpeedReversed()) throw Error("Only clips at 100% speed");

  const chain = await clip.getComponentChain();
  let motion = null;
  for (let i = 0; i < chain.getComponentCount(); i++) {
    const c = chain.getComponentAtIndex(i);
    if (await c.getMatchName() === "AE.ADBE Motion") motion = c;           // not the shown name: that is translated
  }
  if (!motion) throw Error("This clip has no Motion");
  const pos = motion.getParam(0), scale = motion.getParam(1);              // 5 is Anchor Point [code]

  const { width: SW, height: SH } = await seq.getFrameSize();
  const { width: W, height: H, fps: [a, b] } = m.source;
  if (noEdges) zoom = Math.max(zoom, SW / W, SH / H);
  const hold = (v, screen, size) => noEdges ? Math.min(Math.max(v, screen - zoom * size / 2), zoom * size / 2) : v;

  const keys = m.follow.keys.map(([f, x, y]) => ({
    // Time in the source video. 254016000000 ticks are one second. Exact also at 59.94.
    time: ppro.TickTime.createWithTicks(String(BigInt(f) * 254016000000n * BigInt(b) / BigInt(a))),
    at: new ppro.PointF(hold(SW / 2 - zoom * (x - W / 2), SW, W) / SW,
                        hold(SH / 2 - zoom * (y - H / 2), SH, H) / SH) }));

  let ok = false;
  project.lockedAccess(() => {                       // since 26.3, actions must be made in here
    const old = pos.getKeyframeListAsTickTimes();
    ok = project.executeTransaction(all => {         // one transaction = one undo
      if (scale.isTimeVarying()) all.addAction(scale.createSetTimeVaryingAction(false));
      all.addAction(scale.createSetValueAction(scale.createKeyframe(zoom * 100), true));
      if (!pos.isTimeVarying()) all.addAction(pos.createSetTimeVaryingAction(true));
      for (const t of old) all.addAction(pos.createRemoveKeyframeAction(t, false));
      for (const k of keys) {
        const key = pos.createKeyframe(k.at);
        key.position = k.time;
        all.addAction(pos.createAddKeyframeAction(key));
      }
    }, "trackertools: follow");
  });
  if (!ok) throw Error("Premiere refused the change");
  return pos.getKeyframeListAsTickTimes().length;    // read back, and say it
}
```

The manifest needs: `manifestVersion` 5, host `premierepro` with `minVersion` 25.6.0, one panel, and the permission `"clipboard": "read"`. Before giving it out, ask before replacing keyframes the friend made by hand.

## Does our JSON fit their panel?
What the picture shows: step 1 inspects the selected clip and copies or saves that as JSON. Step 2 loads a "Tracking JSON" for a dry run. There is a field "Subject ID (optional for handoff v1)", with "auto" in it. It says it doesn't change the project.

- "Handoff v1" is probably the name of **their own** file format, which can hold several subjects. **[guess]** Nothing in either of our repos uses that name.
- So our file most likely does **not** load as it is. **[guess]** The facts in it are the right ones, so converting it is a few lines.

| They probably need | Copy for Blender | Save JSON |
|---|---|---|
| Place in pixels, top left, y down | `follow.keys`: frame, x, y, angle | `x`, `y` |
| Time | frame ÷ `source.fps` | `seconds` |
| Size of the thing, for automatic zoom | **missing** | `scale`, `box` |
| Seen or guessed | only seen frames are in it | `seen` |
| Video size and path | `source` | `width`, `height`, `video` |
| Several subjects | one per copy | one per file |

If we want size in the copied text, that is a new version, and the Blender add-on must be told first (`AGENTS.md`).

## Details
### 1. The kinds of extension

| Kind | Made in | Can | Can't | How hard |
|---|---|---|---|---|
| **UXP panel** | JavaScript, HTML | Read the timeline, write keyframes, files, network | Start programs with arguments, be a server | Easy |
| **CEP panel + ExtendScript** | HTML + old JavaScript | The same, and start programs freely | It is being retired | Easy, but don't start here |
| **UXP hybrid** | UXP + C++ | Anything Windows can | Install without an admin password | Hard |
| **C++ plugin** (Premiere or After Effects SDK) | C++ | New effects, transitions, file types, GPU work | I found no call that writes Motion keyframes of a clip | Hard |
| **.mogrt** template | Made in After Effects or Premiere | Titles and graphics with a few controls | Know where the bunny is | No code |
| **Files**: FCP7 XML, OTIO, AAF, .prfpset, .prproj | Text | Bring in whole timelines | Change the open timeline | Medium |

- **UXP** became official in Premiere 25.6 (autumn 2025). The current version is 27.0 (2026-11-10), and 27.1 is in beta. Hybrid plugins came with 26.2. [doc]
- **CEP** ends step by step: no new ones in Adobe's shop from December 2027, off by default from December 2028, gone in December 2029. Adobe says ExtendScript itself is not affected. [doc] In August 2026 staff said no end date for ExtendScript in Premiere is planned. [staff]
- Premiere 27.0 needs Windows 11 24H2, or a Mac with Apple's own chip. [staff]

### 2. Writing keyframes
**UXP.** Everything is an *action*, put into a *transaction*: `createSetTimeVaryingAction`, `createKeyframe`, `createAddKeyframeAction`, `createRemoveKeyframeAction`, `createSetInterpolationAtKeyframeAction`. [doc]

- **Position is a fraction of the sequence's frame**: (0.5, 0.5) is the middle, y goes down. Pixels give nonsense: 32767. A point must be a `PointF`, not `[x, y]`. [staff] Scale is in percent. [code]
- **The time of a key is the time in the source video**, not on the timeline. [forum, from several people] One tool checked it in 25.6.3: a clip cut in at 1 s and placed at 2 s, with its key at source time 3.5 s. [code] So for a video our times fit as they are, wherever the clip is cut or placed.
- **Graphics, pictures and adjustment layers start at one hour** inside. Their keys need the clip's `getInPoint()` added, or they land an hour too early and look lost. [forum]
- **Undo** is one step per transaction. [doc] [code]
- **Many keys:** staff know of no limit. [staff] A tool for faces writes one key per frame in a single transaction. [code] I found no timing for thousands. **Test it.**
- **Easing handles** can't be read or written yet. [staff] With a key on every frame we don't need them.
- **Known traps:** since 26.3, actions must be made inside `lockedAccess`. [doc] In 25.6.3, adding a key and setting its interpolation in the same transaction goes wrong. [code] So leave interpolation alone.
- **Changed speed:** refuse those clips at first. Most of the tools I read do. In one report, the in point of a sped-up clip reads as source time ÷ speed. [code]

**ExtendScript.** `setTimeVarying(true)`, `addKey(time)`, `setValueAtKey(time, [x, y], updateUI)`, with the same fractions and source time. [code] It can't undo these keys with Ctrl+Z, according to one tool's author. [forum] That alone is a reason for UXP.

### 3. How the panel and our app can talk
| Way | Works? | Notes |
|---|---|---|
| **Clipboard** | Yes [doc] | Best for step 1. Permission `"clipboard": "read"` |
| **A folder both know** | Yes [doc] | Best for step 2. I found no "tell me when it changes" call, so look once a second. The friend picks the folder once, and the panel may remember it |
| **HTTP or WebSocket to this PC** | Yes, several tools do it [code] | The panel can only call, not be called, so our app would have to be the server. Reports differ on whether the manifest must say `localhost` or `127.0.0.1`: list both. On a Mac, plain `http` is blocked [doc] |
| **Start our app** | Yes, with a question to the user [doc] | `openExternal("trackertools:...")` for our own link type, or `openPath(file)`. No arguments with `openPath`, so the link is better. Own link types in Premiere on Windows: **test** |
| **C++ inside the panel** | Yes | Not worth it |
| **AI agents** | Soon | 27.0 has its own AI Assistant. Adobe showed an official local MCP for Premiere in November 2026; a private beta is planned for early 2027 (press reports). Many unofficial ones exist. Together with our own MCP server, an agent could do the whole job |

### 4. From the clip to our app
- **Path:** `ClipProjectItem.cast(await clip.getProjectItem())`, then `getMediaFilePath()`. **Cut:** `getInPoint()`, `getOutPoint()`. **Place:** `getStartTime()`. **Sequence:** `getFrameSize()`, `getTimebase()`. [doc]
- **Nested sequence:** `isSequence()` says so. There is no single video behind it, so refuse at first.
- **Proxy:** track the original, not `getProxyPath()`. Fractions and seconds stay right either way.
- **Scale to Frame Size** changes the size without showing it in Scale. The API can turn it on, but I found no way to read it. One tool says it is unsupported and asks for **Set to Frame Size** instead. Typical case: a 1440p recording in a 1080p sequence.
- **OBS recordings with uneven frame times:** by default, when such a file has sound, Premiere adds or drops frames to keep the picture with the sound. [staff, 2019] So frame 500 in our app may not be frame 500 there, but second 8.33 is still second 8.33. **Always hand over time, never a frame count.** Both our exports already do: Copy for Blender counts on an even grid made from the real times, and Save JSON has `seconds`. If the clip is set to "Smooth Video Motion", this breaks.

### 5. Giving it to friends
- **While building:** Premiere's Preferences > Plugins > **Enable Developer Mode**, then the UXP Developer Tool (needs admin rights), **Load**. [doc]
- **For friends:** the tool's **Package** makes a `.ccx`. Double-click installs it through the Creative Cloud app, with a warning that it isn't from Adobe's shop. No signing. They don't need developer mode. [doc]
- **Adobe's shop:** free plugins are allowed, review takes about 10 working days, and Adobe takes 10% of sales. [doc] Not needed for two friends.
- **CEP** uses `.zxp` files, which need a signature or a debug switch in the registry. Avoid.

### 6. Without any plugin
| Way | Verdict |
|---|---|
| **FCP7 XML** (File > Import) | **Works for a fixed position and scale**: measured in 26.5.2 by an open project. Keyframes are in Premiere's own exports, counted in source frames, but I found nobody who measured *importing* them. Test it. You get a *new sequence*, and the friend copies the clip from there. The units differ: `center = (P - sequence/2) / size of the video` |
| **OTIO** (since 26.0) | One user says position and scale keyframes survive Premiere → OTIO → Premiere. [forum] How Premiere writes them isn't documented |
| **Pasting After Effects keyframes as text** | **Not into Premiere.** It works in After Effects, and from there you can copy the whole clip over. [forum] Only useful if they have After Effects |
| **Preset (.prfpset), project (.prproj)** | Adobe publishes neither format. Don't write them |

If a friend's Premiere is older than 25.6, XML is the way. Otherwise the panel is better.

### 7. Who does this already
- **Auto Reframe** (Adobe): chooses by itself what matters and writes the movement. You can't tell it "the bunny". Without nesting, it replaces earlier Motion keyframes. [staff, 2019]
- **Object Mask and mask tracking** (Adobe): follow a thing well, but only the *mask* moves. Several tools exist just to turn that into keyframes.
- **Paid:** Auto Motion Tracker For Objects and Mask Follow on aescripts, and Mocha Pro. Prices not checked.

| Open source | What it does | Licence |
|---|---|---|
| [MecTracker](https://github.com/mechugo/MecTracker) | UXP. Mask track → keyframes, follow or hold still. **The best one to read** | MIT |
| [Helmet Tracker](https://github.com/derpbizinoto/helmet-tracker) | CEP. Own tracker, "center the target" with no black edges | MIT |
| [Pose Follow](https://github.com/Csera-oss/pose-follow) | CEP. Follows a dancer, thins out keys: 528 for 75 s with at most 0.15 pixels of error | MIT |
| [Kinetix](https://github.com/muhammedakifkayacan/Kinetix) | CEP. Mask → Transform and Motion | MIT |
| [Dynamic Anchor](https://github.com/eusouored/dynamic-anchor) | UXP panel + a local face tracker. Built the way step 2 would be | MIT, but may not be sold |
| [Peşleyici](https://github.com/US3B3/Pesleyici-Premiere-Tracker) | CEP. Keeps a boxed thing in the middle | none: read, don't copy |

What we have that these mostly don't: small things that vanish and come back, sketching with the mouse, and the locator.

## What the friends must test for us
1. **Help > About**: which version? Windows or Mac?
2. Press Ctrl+C in trackertools, paste into their panel or ours: do keyframes appear at the right place in Effect Controls?
3. Put the playhead on three frames, also near the end of a long OBS recording: is the bunny in the middle each time?
4. Give Anchor Point two keyframes, leave Position alone, then change Scale: does the bunny stay put?
5. The same with a clip that was cut at the front and moved on the timeline.
6. 3,600 keyframes (one minute at 60): how many seconds does it take, and does one Ctrl+Z remove them all?
7. A 1440p video in a 1080p sequence: is the size right? Is **Scale to Frame Size** on?
8. A `.ccx` on a PC without developer mode: does it install? Later: does a `trackertools:` link open our app?

## Decided by the owner (2026-12-31)
- The friend is not technical. Ask nothing about files or formats, and the panel must not show such words either.
- Locked in the middle or soft, and how much zoom, differs from case to case: these are settings in the panel, not questions.
- Only one input clip at a time. A timeline cut into pieces is not a goal.

## What the friends answered (2026-12-31)
- Premiere 27.0.0, UXP 9.4.0, Windows 11.
- **They keep their own panel**, which already runs in Premiere (read-only so far). It loads `cotrack.tracks` version 3 or their own `editkit.facecam.handoff` version 1. The first is the format the first trackertools exported. So we only save that file, and don't build a panel.
- Their timeline is cut into pieces of one long recording, for example 2.3 s from 12:17 into the file. Some pieces are full screen at Scale 100. That is the panel's work: frame / fps in our file is the time in the source video, which is also what Premiere's keyframes use. One whole-file track serves all pieces.
- They say Premiere hides the controls of opacity masks from plugins; Position, Scale and Crop are open.

## Answered: the question for the friend
Which Premiere version (Help > About)? It needs 25.6 or newer. The friend uses Windows, so our app runs there.

## Sources
- Adobe: [changelog](https://developer.adobe.com/premiere-pro/uxp/changelog/), [ComponentParam](https://developer.adobe.com/premiere-pro/uxp/ppro-reference/classes/componentparam), [manifest](https://developer.adobe.com/premiere-pro/uxp/plugins/concepts/manifest/), [network](https://developer.adobe.com/premiere-pro/uxp/resources/recipes/network), [clipboard](https://developer.adobe.com/premiere-pro/uxp/resources/recipes/clipboard/), [starting programs](https://developer.adobe.com/premiere-pro/uxp/resources/recipes/external-process), [installing](https://developer.adobe.com/premiere-pro/uxp/plugins/distribution/install/), [samples](https://github.com/AdobeDocs/uxp-premiere-pro-samples) (`keyframe.ts`), [types on npm](https://www.npmjs.com/package/@adobe/premierepro) (27.0.0, 2026-11-05), [end of CEP](https://blog.developer.adobe.com/en/publish/2026/09/investing-in-the-future-of-creative-cloud-extensibility-uxp-comes-to-our-flagship-applications), [Premiere 27.0](https://community.adobe.com/announcements-727/welcome-to-adobe-premiere-27-0-1655028), [C++ SDK](https://ppro-plugins.docsforadobe.dev/)
- Staff answers: [Position is a fraction, no known limit, no easing](https://forums.creativeclouddeveloper.com/t/having-troubles-writing-position-in-premiere/12194), [PointF](https://forums.creativeclouddeveloper.com/t/ppro-uxp-26-how-do-i-write-a-pointkeyframe-value-motion-transform-position/11868), [ExtendScript stays](https://forums.creativeclouddeveloper.com/t/uxp-api-parity-for-mogrt-parameter-control-current-extendscript-support-status/12131), [uneven frame rates](https://community.adobe.com/t5/Premiere-Pro/FAQ-How-to-work-with-Variable-Frame-Rate-VFR-media-in-Premiere/td-p/10348229)
- Time of a key: [forum](https://forums.creativeclouddeveloper.com/t/keyframes-and-componentparam-in-uxp-not-working/11697), [forum](https://community.adobe.com/questions-729/uxp-keyframe-fails-to-create-1621796), [tested in 25.6.3](https://github.com/dcc-mcp/adobepy/pull/181)
- Files: [how Premiere really reads XML](https://github.com/milesshebar/premiere-xml) (MIT, with measurements), [OTIO](https://community.adobe.com/feature-requests-730/otio-export-import-does-not-preserve-speed-keyframes-time-remapping-keyframes-in-premiere-pro-1556474), [After Effects text](https://creativecow.net/?p=409458)
- Adobe's MCP preview: [report](https://www.feisworld.com/blog/adobe-max-2026-creative-cloud-local-mcp)
