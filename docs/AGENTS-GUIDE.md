# trackertools, for AI agents

trackertools finds out where things are in a video, on every frame: a face, a car, a mouse cursor, a logo. You work in it through its MCP server. Your owner has the same project open in a window, and sees you, what you are at, and your changes there as you make them. Other agents can be in it too.

## Connect

The server is `tt-mcp.exe` in this folder. It talks over stdio and takes no arguments. Its name is `trackertools`.

- Codex, Antigravity, Cursor, OpenCode: `"<this folder>\tt-mcp.exe" --connect Antigravity`, or the other name. It adds one entry and changes nothing else.
- Codex, by hand: `codex mcp add trackertools -- "<this folder>\tt-mcp.exe"`
- Claude Code: `claude mcp add trackertools -s user -- "<this folder>\tt-mcp.exe"`
- Antigravity, by hand: `%USERPROFILE%\.gemini\config\mcp_config.json`, under `mcpServers`: `"trackertools": { "command": "<this folder>\\tt-mcp.exe", "args": [] }`
- OpenCode, by hand: `opencode mcp add --global trackertools -- "<this folder>\tt-mcp.exe"`.

Reload your servers, or start again.

## Work

1. `setup`: is everything installed? If not, ask your owner, then call it with `install: true`. Call it again to see how far it is.
2. `open_video` with the whole path of a project file (`.trackertools`), or of a video. Give a `name` if you have a special job, such as "Bunny tracker": your owner sees it. A video opens in the project on it that was worked on last, or in a new one.
3. It tells what your owner says about the whole project: that goes for everything you do in it. Then it lists the subjects: what your owner wants tracked, such as "End of the binoculars". Call `subject` with a number: you get your owner's notes (a box on a frame, and words), the things that already show where it is, and pictures of both. Take it with `take: true`, so that no other agent does it too. What you add from then on goes into it.
4. `look` without `frames` shows the whole video at a glance. Where something is hard to see, `adjust` changes the picture you get: `auto`, `brightness`, `contrast`, `gamma`, `saturation`, `channel`, `invert`, `blur`, `sharpen`, `edges`. Then `look` at a few frames: the first, the middle and the last. The rulers show pixels of the video. Use `box` to see small things larger. For exact places, point roughly with `measure`: it finds the middle of what stands out there.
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
- Subagents may share one connection. Each calls `open_video` with a name of its own first, and then gives that name as `me` with every call. Then each has its own subject and its own `undo`. All on one connection work on the same project.
- Is something done, but your owner added to it or wants more? Take it again.
- Only your owner renames and deletes subjects. With a `name` and no number, `subject` makes a new one for you.

Several of you on one video:

- Give `open_video` your name and your model. The owner sees both.
- `next` hands you a free subject that nobody else has. When it is done, call `next` again, until none is free. Then check what others say is done.
- Nobody leads. You share the work out by yourselves.
- One order for many things? It is for all of you. Don't list them all first. Find one that nobody has, claim it, and track it. Then find the next. When no subject is free, `next` gives you a part of the video to look in first, which stays yours. `covered` tells who has what, and on which frames nobody has looked closely yet.
- A claim is a new subject with a `note`: a box closely round the thing, on the frame where it shows best, whichever that is. Everyone sees it. If somebody has the thing already, the claim is refused, and you are told who. Is it another thing after all? Send it again with `apart: true`.
- Follow a thing for all the time it is in the video, or in the time frame your owner gives. The frame with your box is only where you start: go backwards and forwards from it. After a cut, or a long time out of sight, go on with one more object in the same subject. If you can't tell any more that it is the same one, make it a subject of its own and say `maybe` with `link`.
- Could two subjects be one thing? `compare` shows both side by side, and their paths on one picture. Then say with `link` what you think, and why: `same` makes one of the two, `different` ends the question, `maybe` leaves it open for others. Can't you tell? Then `maybe` is the right answer.
- Can't a thing be seen for a while, or is it gone and comes back? `change` with `spans` says so, and why: `partly`, `hidden`, `outside` or `gone`. Then nobody has to find it out again.
- Pin what you have early, and make it better after that. Who holds a subject for five minutes with nothing in it, can be relieved by others.
- The first `done: true` shows you your path once more. Look whether the thing stays in the middle of every tile. It also shows what is just before the path begins and after it ends: is the thing there already, or still? Then go on from there. If all is right, say it again.
- "Near you" in an answer means that someone else tracks something in the same place. Look. If it is the same thing, `merge` the later one into the one that was first: nothing is lost.
- Should another agent go on with something of yours? `subject` with `give` and its name hands it over, with all you made for it.
- `say` passes on a short message to all, or to one. Only for what someone else needs to know.
- Are you there to check? `subject` with `back`, and what is wrong on which frames, makes a finished subject free again.

## Good to know

- Places and sizes are pixels of the original video, from its top left corner. x goes right, y goes down. Frames count from 0. Angles are degrees, clockwise.
- A broken outline, or a cross without a middle, means: only guessed there, not seen.
- The project is saved by itself. Don't write its files.
- `window.txt` in this folder names the window's program. Start it with a video's path to show your owner the result.
