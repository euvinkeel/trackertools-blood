# Changelog

The version is at the top right of the window. A click on it shows this list.
The numbers go on from 0.5, the last one of the old app.

## 0.37, 2027-01-01

- The timeline shows when a thing can be seen: solid where it is seen, half as high where it is partly covered, dotted where it is hidden or outside the picture, cut out where it isn't there. Agents say why, such as "behind the pillar", and you read it on the bar.
- A subject's details show all of it over time as one line. Click on it to go there.
- Agents can say that two subjects may be the same thing, and why, instead of guessing. It stays open, with a "?" in the list, until another agent or you settle it: same, or different. The same makes one subject of the two.
- To find out, agents can compare two things: side by side and enlarged, or by their paths on one picture. The second helps with things that all look alike, such as lights.

## 0.36, 2027-01-01

- Agents can change the picture they look at, to see more in it: automatic levels, brightness, contrast, gamma, saturation, a single colour channel, invert, blur, sharpen, and only outlines. Your video stays as it is.

## 0.35, 2027-01-01

- Agents follow a thing for all the time it is in the video, not only where it is easy to see. If you give a time frame (In and Out, a range, or in words), they stay inside it.
- Before a subject is done, its agent sees what is just before the path begins and just after it ends. It is also told which other tracks may be the same thing. In the sentence for you it tells why the path begins and ends there.
- Each agent sees the whole video at a glance before its first subject.
- Two subjects that turn out to be one thing can be made one. Nothing in them is lost.
- An agent that holds a subject for minutes with nothing in it is reminded to save what it has. After five minutes others may take over.

## 0.34, 2027-01-01

- Agents claim a thing by drawing a box round it. You see the box in the agent's colour, and so do the other agents. If someone has that thing already, the agent is told who, before any work is done twice.
- Two paths on the same thing are noticed even if each is on another spot of it, and when an agent says it is done.
- Agents can merge two paths of the same thing into one, and hand over what they have to another agent.
- Each agent keeps its own part of the video to look in. It can ask who has what where, and which frames nobody has looked at closely.
- Agents can measure: they point roughly, and get the exact middle and box of what stands out there.
- A pin outside an object's frames makes it longer. Messages between agents can be three times as long.

## 0.33, 2027-01-01

- Ordinary subagents work now, also if they share one connection to trackertools. Each gives its name, and has its own subject, its own line in the window, and its own undo. Nobody needs a folder or a session of its own any more.
- "New project with this video", in the menu under the project's name: a new, empty project on the same video. The one you had open stays as it is.
- The project prompt says nothing any more about how subagents have to be started. Any kind works.

## 0.32, 2027-01-01

- The project prompt is shorter. It begins with what to do if you tell an agent to spawn others: as many as you say, without a limit of its own. Agents that do the tracking follow the rest.

## 0.31, 2027-01-01

- "Copy Project Prompt" is the same for every agent now, and nobody leads. Paste it into one agent and write below it how many to start: it starts them at once, and they share the work out by themselves. Or paste it into each.
- If you ask for many things, such as every car, no agent has to list them all first. Whoever finds one makes a subject for it and tracks it.
- An agent that finds no free subject is told which part of the video to look in, so that they don't all look at the same place.

## 0.30, 2027-01-01

- OpenCode is on the setup screen beside Codex, Antigravity and Cursor: press Connect, and its agents can work in trackertools. `--connect OpenCode` does the same.
- The project prompt says how several OpenCode agents each get a connection of their own.

## 0.29, 2027-01-01

- A project is a file of its own now, and the video is only something in it. It is called what you call it, and never after the video again.
- Drop a video on the start screen, and a project file is made for it at once, in Documents\Trackertools.
- "New project" (Ctrl+N) starts one without a video. Drop a video in, or click to choose one.
- If a project's video isn't where it was, the project opens all the same. Click to find the video, or drop it in. "Change the video" in the menu does it at any time.
- The name at the top opens a menu with everything about the file: type another name to rename it, New, Open, Save as, Pack to send, Show in folder.
- "Saved" beside the name tells that your work is in the file. It is saved by itself. Ctrl+S still does it at once.
- Projects from before that had no file get one, with their name, when you open them. The old ones stay as they were.

## 0.28, 2027-01-01

- "Copy Project Prompt" in the toolbar: paste it into a chat with one agent, and it leads the whole project. It says where trackertools is, what is to be done, what is already done, and how to share the work out among other agents.
- "About this project": words for every agent, whichever subject it does. They are in Details while nothing is selected. An agent reads them when it opens the project, and is told when you change them.

## 0.27, 2027-01-01

- Watch your agents work. Each has a line on the timeline in its own colour with its name. Put the mouse on the name to see its model, how long it works already and what it does.
- On the picture, the corners of a camera's finder show what an agent looks at. Once it has finished looking, they get darker.
- Click an agent's name to go along with it: the picture and the time go where it looks. Esc brings your own view back.
- A new pane, Agents: everyone at work with what they see, which subjects are free, taken and done, and everything that happened. Click a change to go there. Open it with the agents' names at the top right, then "Watch them work".
- Agents get their work from the list: each asks for the next free subject, so two never do the same one. "Copy prompt for more agents" has all they need.
- Before an agent can finish a subject, it sees its path once more, with the thing in the middle of every picture.
- If an agent tracks something that is already tracked, it is told at once, and whoever was first keeps it.
- Agents can send each other short messages. You see them as bubbles.
- "Copy prompt for a checker" is for an agent that only looks at what the others finished, and sends back what is wrong.
- The lines and the finders can be turned off in the settings.
- Jev's fifth example picture is shown now. Before, its place stayed empty.

## 0.26, 2027-01-01

- trackertools updates itself. When there is a newer version, the top right of the window says so: click it, then Update, then Restart. Nothing is installed before you say so, and your projects stay as they are.
- "Look for updates" in the settings turns this off. It only asks GitHub for the newest version's number, and tells it nothing about you.
- If a part of the app is missing, it says which one and what to do. Before, CoTracker was downloaded first and then didn't work.
- "Connect" mends an agent's list when trackertools was moved to another folder, and never puts a program there that doesn't exist.

## 0.25, 2027-01-01

- An AI agent that has only the file finds its own way: `trackertools.exe --help` tells it how to connect, and gives it the whole guide. No window opens.
- `--connect Antigravity`, or Codex or Cursor, puts trackertools on that program's list. Without a name it only says which are on the computer.
- Agents get your instructions with the first video they open, also in programs that don't show them when they connect.
- "Copy prompt" says what to do if the agent isn't connected yet.

## 0.24, 2027-01-01

- Close-ups in a demo keep their place. One that loses its thing for a moment no longer goes and comes back somewhere else.
- It waits instead, a bit darker, with the last good picture of the thing. Then it fades. "They wait" in the export pane sets for how long, from 0 to 5 seconds.
- If there is no room for a new one, it takes the place of the one that has waited longest.
- Trails, boxes and names no longer run across the close-ups, and arrows stay beside them.

## 0.23, 2027-01-01

- Export a demo of the tracking: the whole video with a box and the name of every subject, to show others what was tracked. In the export pane, press "Demo of the tracking".
- Choose who is in it: all subjects, or only those you tick.
- Six ready-made looks: Sharp, Boxes, Neon, Icons, Trails and Studio. You can change all of it: boxes, corners, rings, dots, crosses or the tracker's icon, their size, thickness, shine and colour, how the names are written, and the way each thing came.
- Close-ups: small pictures at the side in which each thing stands still while everything around it moves.
- A list of the names, a timeline at the bottom, arrows to things outside the picture, and a darker video around the things. Each can be on or off.
- Places that are only a guess are dashed. They can also be faint, hidden or like all others.
- What you see in the window is drawn by the same part that makes the file, so both look the same.

## 0.22, 2027-01-01

- What you write about a subject or in a note is now in a real text box. It breaks into lines, grows with the text, and scrolls when it gets long, so a whole prompt fits.
- You can select text by dragging in every field. Two clicks take a word, three take the line, and Shift goes on from there.
- Enter starts a new line in the long texts, and Escape is done. In the card on the picture, Enter still keeps the note, and Shift+Enter starts a line.
- The @ names are coloured right in the text. Ctrl+click goes to what one means.
- Undo in a text goes step by step, and puts back what was selected.
- Agents are told to go frame by frame, so that what happens between two pins is not lost.

## 0.21, 2027-01-01

- Pack to send: everything in one zip, with the original video and your pictures. It is in the project's menu, next to Save. Whoever gets it drops the zip on trackertools and sees the project as you left it.
- Everything in a project has a short name with an @, such as @eye or @intro. Type @ in a note or a subject's text and pick it from a list. If you rename the thing, the texts change along.
- A subject or a note can be limited to ranges, with "Only in". Agents are told to work on those frames and nowhere else.
- Agents can use the @ names with every tool, and are told what each name in your texts stands for.
- Ranges that overlap lie under each other on the timeline, so none is hidden.

## 0.20, 2027-01-01

- Export a finished video: right-click what you tracked, or press Ctrl+E. It stays in the middle of the picture, and you see the result before you export.
- Many choices: smoothing, turning, zoom, black edges or none, tall and square, a marker on it, see-through, eight formats, sound, and a file for each range.
- Place the picture with the mouse, right in the result.
- Exports run while you work on. You can stop them at any time.
- Every pane can be moved: drag it by its name to another side, onto another one as a tab, or let it float. Pull the lines between them. Double-click a name to fold it.
- Right-click anything for a short menu.

## 0.19, 2027-01-01

- Ctrl+K finds anything: type what you want to do in any words, and press Enter.
- Ctrl+, opens the settings: everything in one list with a search, tags, and what you changed.
- Every key can be changed there. If another command has the key, it asks whether to take it or swap.
- Hour-long videos: the app gets ready what you work on first, and never uses more of the disk than you allow (20 GB at first, in the settings).
- Ranges: mark In and Out, then press R to keep them as a range with a name. Up and Down go from one to the next.
- Exports: choose In to Out, everything, or a file for each range.
- F hides everything but the picture and the timeline, and shows it again.

## 0.18.2, 2026-12-31

- Save as starts in one folder for all your projects, Documents\Trackertools. Before, it started beside the video.

## 0.18.1, 2026-12-31

- The start screen shows the pictures of your projects right away. Before, they came only after Open.

## 0.18, 2026-12-31

- Put a tracker right, frame by frame: select it and drag any dot of its path. Only that frame changes. Turn the wheel while you drag to bring the frames around it along.
- What goes by hand is a bright strip on the tracker's bar. Drag an end of it, and everything inside goes by hand. "Back to the tracker" gives it back.
- Point is called Manual now. Nothing else about it changed.
- Agents work faster: they can send many steps in one call.
- Agents check a path as if the camera were locked on the thing, and know that games and recordings whip round.

## 0.17, 2026-12-31

- Subjects: give what you track a name, in the list under the tree. Its annotation holds your notes, sketches, trackers and pictures of it together.
- N draws a note about the open subject. What you make while a subject is open joins it.
- Copy prompt: paste it into a chat, and the agent reads the whole annotation, with pictures, and tracks the subject.
- Agents get advice for each tool. They are told to trust their own eyes, to question the trackers, and to work out where something hidden must be.
- A pin on a tracker puts right only its own frame. Before, it moved the whole path.
- Places you or an agent worked out by hand are exported too.

## 0.16, 2026-12-31

- Show in folder: a button next to "Saved ...", and in the sidebar and the project's menu. It opens the folder with the file selected.

## 0.15, 2026-12-31

- You and AI agents can work on the same project at once. At the top you see who is here. A tag on the picture and light on the timeline show what each one is doing.
- Undo only takes back your own changes. An agent's card has Take back for what it did.
- Notes for an agent: press N, draw a box, say what should be done. Copy for agent gives a text to paste into its chat.
- A video can have several projects. Click the name at the top for the others, or for a new one.
- A pin can be marked as a guess, for where the thing can't be seen.

## 0.14, 2026-12-31

- Drop a video or a project on the window to open it. A picture goes on top of the open video.

## 0.13, 2026-12-31

- Save for Premiere: a file that the EditKit Facecam Follow panel loads.

## 0.12, 2026-12-31

- The app has an icon, red and black.
- One file is all you need to send to someone. It brings its other parts along.
- A setup screen gets FFmpeg and CoTracker with one button, and shows how far it is.
- Codex, Antigravity and Cursor connect with one press. For other agents there is a text to paste.
- Setup is on the start screen.

## 0.11, 2026-12-31

- Jev sees how a small thing moves: it gets the moments before and after each frame too. In a rough sketch it finds more, and takes fewer wrong things for it.
- Jev's answers come in all along the timeline at once, 24 questions at a time.
- Jev has to be 60% sure from the start, not 50%.
- Bars glow where the thing moves fast. How much is Contrast, in the video's settings.
- F1, or a click on the version, shows what's new and all the keys.

## 0.10, 2026-12-31

- New tool: Jev (G). A rough sketch says where to look, a few boxes say what, and an AI model finds it. What it costs is shown before you ask.
- A sketch's padding can be much larger.

## 0.9, 2026-12-31

- Save and Save as: a whole project in one file.
- CoTracker runs back, forward or both, and only when you ask.
- CoTracker leaves part of the graphics card free, so the computer doesn't stutter.
- The view stays where it is when something is added.

## 0.8, 2026-12-31

- A start screen with your recent projects.
- Pull a sketch right, and the frames beside it come along.
- Q and E change the speed. Tab goes inside something, Shift+Tab out.
- The picture can be moved far past its edges.
- CoTracker without Python: 127 MB to download, not 2.8 GB.

## 0.7, 2026-12-31

- A new window: tools on top, the list on the left, settings on the right, real tracks below.
- Sketches inside sketches.
- Auto speed slows down before hard parts.
- AI agents can use the app, through MCP.
- Videos can be placed on top, and long videos open.

## 0.6, 2026-12-31

- All of it written again, in Blood.
- Video with exact frames, and sound while scrubbing.
- Motion sketch, paint, pattern and point.
- Copy for Blender, and Save JSON.
