# trackertools, for AI agents

trackertools finds out where things are in a video, on every frame: a face, a car, a mouse cursor, a logo. You work in it through its MCP server. Your owner has the same project open in a window, and sees you, what you are at, and your changes there as you make them. Other agents can be in it too.

## Connect

The server is `tt-mcp.exe` in this folder. It talks over stdio and takes no arguments. Its name is `trackertools`.

- Codex: `codex mcp add trackertools -- "<this folder>\tt-mcp.exe"`
- Claude Code: `claude mcp add trackertools -s user -- "<this folder>\tt-mcp.exe"`
- Antigravity: `%USERPROFILE%\.gemini\config\mcp_config.json`, under `mcpServers`: `"trackertools": { "command": "<this folder>\\tt-mcp.exe", "args": [] }`

Reload your servers, or start again.

## Work

1. `setup`: is everything installed? If not, ask your owner, then call it with `install: true`. Call it again to see how far it is.
2. `open_video` with the whole path of a video, or of a project file (`.trackertools`). Give a `name` if you have a special job, such as "Bunny tracker": your owner sees it. A video can have many projects; without `project` you get the one your owner had open last.
3. Read the notes it lists. A note is a box on a frame and what your owner wants done there. Take one with `note` and `take: true`, so that no other agent does it too.
4. `look` at a few frames: the first, the middle and the last. The rulers show pixels of the video. Use `box` to see small things larger.
5. Add the thing to follow:
   - `add_paint` for something with texture that moves, turns or grows, and is larger than about 15 pixels. Paint only the thing, a little inside its edge.
   - `add_pattern` for something small that always looks the same, such as a cursor or an icon. Draw the box closely.
   - `add_point` to track by hand. It goes smoothly between the frames you pin. Best for something tiny, or often hidden: find it on enlarged frames, pin it every few frames, and check between the pins. While it is hidden, pin where it must be, with `guess: true`, so that your owner and the exports know.
   - `add_image` to put a picture on the video. `put_inside` makes it stick to something.
6. `status` with `wait_seconds: 45`, again and again until nothing is left to follow.
7. Check: `look` with `object` on 8 to 16 frames spread over the clip. Never say it worked before you looked.
8. Where it is wrong, correct that frame: paint it again with `object`, show another look, or `pin` it. Then go to 6.
9. Was it a note? Mark it done: `note` with `done: true`, and `say` in one short sentence what you did. Then take the next one.
10. `path` gives the numbers. `export` writes a file beside the video: `json`, `blender` for Blender, or `premiere` for the EditKit panel in Premiere.

## You may not be alone

- `status` tells who else is here, what they are at, and who made what.
- Change only what you made or were asked to change. If something else has to be touched, say so to your owner.
- `undo` takes back your own last change. What your owner and other agents changed stays.
- Two subagents that share one connection also share the open video and `undo`. Give each a connection of its own.
- Only your owner adds and deletes notes.

## Good to know

- Places and sizes are pixels of the original video, from its top left corner. x goes right, y goes down. Frames count from 0. Angles are degrees, clockwise.
- A broken outline, or a cross without a middle, means: only guessed there, not seen.
- The project is saved by itself. Don't write its files.
- `window.txt` in this folder names the window's program. Start it with a video's path to show your owner the result.
- Jev, a tool that asks a paid service, is only in the window. Your owner uses it.
