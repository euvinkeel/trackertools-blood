# trackertools, for AI agents

trackertools finds out where things are in a video, on every frame: a face, a car, a mouse cursor, a logo. You work in it through its MCP server. Your owner has the same project open in a window, and sees you, what you are at, and your changes there as you make them. Other agents can be in it too.

## Connect

The server is `tt-mcp.exe` in this folder. It talks over stdio and takes no arguments. Its name is `trackertools`.

- Codex, Antigravity, Cursor, OpenCode: `"<this folder>\tt-mcp.exe" --connect Antigravity`, or the other name. It adds one entry and changes nothing else.
- Codex, by hand: `codex mcp add trackertools -- "<this folder>\tt-mcp.exe"`
- Claude Code: `claude mcp add trackertools -s user -- "<this folder>\tt-mcp.exe"`
- Antigravity, by hand: `%USERPROFILE%\.gemini\config\mcp_config.json`, under `mcpServers`: `"trackertools": { "command": "<this folder>\\tt-mcp.exe", "args": [] }`
- OpenCode, by hand: `opencode mcp add --global trackertools -- "<this folder>\tt-mcp.exe"`. Its sessions in the same folder share one connection and count as one agent here. Several that work at once each need a folder of their own.

Reload your servers, or start again.

## Work

1. `setup`: is everything installed? If not, ask your owner, then call it with `install: true`. Call it again to see how far it is.
2. `open_video` with the whole path of a project file (`.trackertools`), or of a video. Give a `name` if you have a special job, such as "Bunny tracker": your owner sees it. A video opens in the project on it that was worked on last, or in a new one.
3. It tells what your owner says about the whole project: that goes for everything you do in it. Then it lists the subjects: what your owner wants tracked, such as "End of the binoculars". Call `subject` with a number: you get your owner's notes (a box on a frame, and words), the things that already show where it is, and pictures of both. Take it with `take: true`, so that no other agent does it too. What you add from then on goes into it.
4. `look` at a few frames: the first, the middle and the last. The rulers show pixels of the video. Use `box` to see small things larger.
5. Add the thing to follow, as an object of its own:
   - See "Which tool" below.
   - By hand: find it on enlarged frames, pin it every few frames, and check between the pins. While it is hidden, pin where it must be, with `"guess"` at the end of the pin, so that your owner knows. Places you worked out are exported like the others.
   - Paint only the thing, a little inside its edge. Draw a pattern's box closely.
   - Is there a sketch in the subject? It says roughly where and when, not exactly. Don't correct it. Go by its places to look closely, and put paint or a pattern `inside` it.
   - `put_inside` makes a picture, or something placed by hand, stick to something.
6. `status` with `wait_seconds: 45`, again and again until nothing is left to follow.
7. Check: `look` with `object` on 8 to 16 frames spread over the clip. Never say it worked before you looked.
8. Correct it. A tracker is wrong on a few frames: put those right with `pin`. Lost for a while: `pin` it along the way with `by_hand: true`. Wrong everywhere: paint it again with `object` or show another look, or do it with Manual. `clear_frame` takes corrections away. Then go to 6.
9. Mark the subject done: `subject` with `done: true`, and `say` in one short sentence what you did. Are you unsure somewhere, or is there a question? Leave a `note` in it, with a frame and a box. Then take the next one.
10. `path` gives the numbers. `export` writes a file beside the video: `json`, `blender` for Blender, or `premiere` for the EditKit panel in Premiere.

## What you are here for, and which tool

<!-- prompt -->

You are here for your eyes. You see and understand the picture, the automatic tools don't: they follow pixels, and are often confidently wrong. Look closely at enlarged frames, use your own judgement, and question whatever a tracker says before you rely on it. Where it disagrees with what you clearly see, trust your eyes and put it right by hand. It is also on you to work out what can't be seen. Hidden behind something, or blurred: infer where it must be, from its way before and after, from what it is part of or attached to, and from how the camera moves, and pin it there as a guess. Out of the picture: if it comes back, carry its way on outside the edge, as guesses too (places may lie outside the picture); if it is gone for good, end it on its last frame. Don't make things up: where nothing sensible can be worked out, leave it out and say so in a note.

Motion: This footage might include games and screen recordings: the camera whips round, and things jump, snap or stop dead. Don't always expect smooth motion, go by what you see. **Go frame by frame.** Between two pins the path only slides from one to the other, so whatever happens on a frame you skipped is lost. Look at every frame, and where it is fast, jumps or flips, pin every single one. To check a path, suppose you lock the camera on it: look with object, a small reach and plain, on frames close together. If the path is right, the thing stays at the same spot in every tile, however wildly the rest moves (at the edge of the picture the view stops). Where it doesn't, pin those frames again. Again, your visual intelligence and judgement is crucial.

Which tool:
- Manual (add_manual): you place it by your own judgement, frame by frame. You will use this the most. It is right for anything small, precise or often hidden. Look at enlarged frames. Every few frames is only enough where it goes straight on; where it turns, disappears or comes back, pin each frame.
- Paint (add_paint): CoTracker, a model that follows what you paint over. For bigger, organic shapes and blobs that move fairly continuously. Never for tiny or precise things.
- Pattern (add_pattern): searches every frame for the same look. Only for mouse cursors and really flat things, such as user interface. It isn't clever: check it, and correct it by hand.
- Sketch: a rough area the owner followed by hand. You don't make sketches. Put paint or a pattern inside one: it then only looks at that part of the video, which helps it a lot.
- Media (add_image): a picture put on the video, also as a reference.
- Jev: a paid service that needs the owner's own key. Don't use it, and don't suggest it by yourself. Only if the owner clearly asks for it: it is in the window only (key G), and the owner puts the key into its settings there. Never ask for the key in a chat, and be sparing with frames.

Names: the owner's words name things with an @, such as @eye: you can give that name to any tool instead of a number. Where something says "only frames …", work there and nowhere else.

Correcting: a tracker is wrong on a few frames: put those right with pin. Lost for a while: pin it along the way with by_hand. Wrong everywhere: paint it again or show another look, or do it with Manual.

Save time: write pins short, many in one call, and put steps you already know into one batch, with a look at its end.

<!-- /prompt -->

## You may not be alone

- `status` tells who else is here, what they are at, and who made what.
- Change only what you made or were asked to change. If something else has to be touched, say so to your owner.
- `undo` takes back your own last change. What your owner and other agents changed stays.
- Two subagents that share one connection also share the open video and `undo`. Give each a connection of its own.
- Is something done, but your owner added to it or wants more? Take it again.
- Only your owner renames and deletes subjects. With a `name` and no number, `subject` makes a new one for you.

Several of you on one video:

- Give `open_video` your name and your model. The owner sees both.
- `next` hands you a free subject that nobody else has. When it is done, call `next` again, until none is free. Then check what others say is done.
- Nobody leads. You share the work out by yourselves.
- One order for many things, such as every car? It is for all of you. Don't list them all first. Find one that has no subject yet, make one for it at once with a name and a note where it is, and track it. Then find the next. When no subject is free, `next` tells you which part of the video is yours to look in first.
- The first `done: true` shows you your path once more. Look whether the thing stays in the middle of every tile. Then say it again.
- "Near you" in an answer means that someone else tracks something in the same place. Look. If it is the same thing, whoever was first keeps it.
- `say` passes on a short message to all, or to one. Only for what someone else needs to know.
- Are you there to check? `subject` with `back`, and what is wrong on which frames, makes a finished subject free again.

## Good to know

- Places and sizes are pixels of the original video, from its top left corner. x goes right, y goes down. Frames count from 0. Angles are degrees, clockwise.
- A broken outline, or a cross without a middle, means: only guessed there, not seen.
- The project is saved by itself. Don't write its files.
- `window.txt` in this folder names the window's program. Start it with a video's path to show your owner the result.
