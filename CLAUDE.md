# Pop Goes Science: handoff

A free, guided science course for children aged 8 to 10. Pop, a small octopus, teaches each chapter aloud like a one-on-one teacher.

- Live site: https://popgoesscience.com/
- The site was called Pip's science lab, starring Pip, until the end of 2026. `pip` in code names, file names and `localStorage` keys is the same octopus. Never rename the `localStorage` keys.
- `pipssciencelab.com` is the old address. Tickets families saved point there, so keep paying for it. The lab is closed there. A landing page sends people here, and offers a ticket for chapters finished there, so that page has its own copy of `ORDER`. A saved ticket link goes straight here.
- Hosting: GitHub Pages, from the root of `main`. A push to `main` goes live in a minute or two. There is no build step. If it takes much longer, look at the "pages build and deployment" run under Actions. A run can stay queued after a GitHub outage, and a restarted one can get stuck too. The next push starts a fresh run.
- This repository is public. Never commit passwords, keys, account details or paid content.

## Working with the owner

The owner is a designer, not a developer. Write short, plain replies with numbered steps. Describe what changed on screen, not the code. Show a visual change before pushing it when it alters the look of the whole page.

## Files

| Path | What it is |
|---|---|
| `index.html` | The whole site: styles, page, chapters, lesson engine. Plain HTML, CSS and JavaScript, no framework |
| `voice/<chapter>-<n>.mp3` | Recorded lines. One file holds many lines |
| `fonts/` | Fredoka and Nunito with their licenses. The page loads nothing from other sites |
| `apple-touch-icon.png`, `icon.svg` | Pop's icon for the phone Home Screen (180 px, square corners, because the phone rounds them) and for the browser tab |
| `manifest.json`, `home-screen/` | What a phone or computer needs to install Pop: the name, the yellow color and three PNG icons made from `icon.svg` |
| `ticket/` | Two open-source helpers for the progress ticket, loaded only when needed: `make-code.js` draws a QR code (MIT), `read-code.js` reads one from a picture (Apache 2.0) |
| `tools/add_voice.py` | Cuts a new recording into lines and connects it to the page |
| `tools/counter/worker.js` | The visitor counter and its results page. It runs on Cloudflare, not on the site |
| `tools/test_course.py` | Plays every chapter in a hidden browser. Run it before each push |

## How the course works

- `COURSE` lists the subjects and the chapter order. In each subject, `ids` are the chapters children see and `soon` are chapters waiting for the owner's approval. Waiting chapters show only with `?preview`, marked "new".
- 72 chapters are public. Intro: meet. Physics: gravity, circuit, sound, magnet, friction, float, lever, color, static, heat, and coaster in Level 2. Chemistry: powder, sugar, unmix, fizz, weigh, cabbage, undo, rust, crystal, oil. Earth and life: matter, shadow, plant, rain, moon, food, heart, dig, erode, quake. Space: spin, year, season, launch, star, far, sign, eclipse, lineup, crater. Your body: breath, arm, eye, tummy, germs, ear, react, bones, sweat, teeth. Animals: hide, beak, warm, grow, fly, herd, pups, homes, bat, bees. Machines: bridge, gears, pulley, wind, chute, ramp, solar, wheel, screw, fling. Nothing is waiting. The Chemistry drawings are under "the chemistry kitchen" in `index.html`. The owner wants every chapter to have its voice before it goes public. The owner wants 10 Level 1 chapters in every subject, and every subject has them now.
- **Intro** is the first category in the menu and holds one chapter, `meet`, Pop's own made-up story. It runs like any other chapter, and its last button leads to the first unfinished chapter, Physics for a new child. A new visitor starts there. `nextUp()` never sends a child back to it, so a child who started before it existed is not interrupted.
- In `meet`, the pictures follow the voice, as in the first YouTube short: `z.t` is the time into the line being said, and hearts, numbered arms, the wave and the lab appear at set seconds. If one of its lines is recorded again, set those seconds again. Moving the goggles skips the hello.
- **Level 2** teaches new topics from US school standards, never a Level 1 idea again. `two` in a subject lists which of its chapters are Level 2. They show under their own heading in the menu and open when every Level 1 chapter of that subject is finished. Level 2 is optional: the end of Level 1 offers both Level 2 and the next subject. Once a child has started Level 2, a Level 1 chapter added later does not lock it again. The test part `level2` checks this with the waiting chapters released.
- To release a waiting chapter, move its id from `soon` to `ids`, and update the number of chapters in the page description and `README.md`. The test finds it by itself. A subject with no `ids` stays hidden from children.
- Each chapter runs: introduction, challenge 1, challenge 2, quiz, recap. All three steps are required to open the next chapter in that subject. Chapter 1 of each subject is always open, and finished chapters can be replayed.
- The Chapters button opens a menu that slides in from the right. One subject is open at a time, starting with the current one.
- Progress is in `localStorage` under `pip-lab`, as `{chapterId: [1,1,1]}`, plus `last` (chapter), `day` (last played) and `tries` (quiz tries per chapter). Keep this format and the chapter ids, or returning children lose progress.
- Players: `pip-players` holds `{list: [{id, name, hue}], on, asked}`, up to 6. Player 0 uses `pip-lab`, so progress from before there were players goes to the first player. Others use `pip-lab-<id>`. Nothing leaves the device.
- "Who is playing?" shows on a first visit, and on every visit when there are two or more players. The player button at the top opens it any time. "Play without a name" is always possible. `brand()` puts Pop, the site name and a welcome at the top. A new visitor also reads one line on what the site is. The owner wants that line there, and no Our mission button.
- **Progress ticket:** "Get my ticket" in the Chapters menu makes a picture with a QR code and a typed code. "Use a ticket" is on that page and on "Who is playing?". A ticket holds only which chapters are finished: no name, no quiz tries, no half-finished chapters. The link is `popgoesscience.com/#t-CODE`, and the part after # never reaches the web host. A ticket adds chapters to a player and never removes any.
- `ORDER` in `index.html` is part of every ticket already printed. Add each new chapter id at its end, and never move or remove one. The test checks this.
- On an iPhone, a picture reaches Photos only through the share sheet ("Save Image"). A scanned link opens in Safari, which does not share progress with the Home Screen app, so the app needs "Use a ticket".
- **Home Screen button:** "Put Pop on my Home Screen" ("on my computer" there) sits under the ticket in the Chapters menu. `putPip()` opens the browser's own install box where there is one: the `beforeinstallprompt` event, or `navigator.install()`. Everywhere else `guide()` shows picture steps from `STEPS`, chosen by `gadget()`. Safari does not say which layout it has, so the guide goes by version (iOS 27: three lines, iOS 26: three dots, older: the Share square) and names the other button below the steps. Chrome on an iPhone and Safari on iOS 26 are drawn from the owner's screenshots; the others are not confirmed on a real device. The pictures in `GP` copy the real buttons and the address bar with the site name in it. A yellow ring marks the button to tap. Check these when a new iOS comes out. The button is hidden inside the installed app.
- The owner wants the full name, Pop Goes Science, already filled in when a phone adds the icon. It comes from `short_name` in `manifest.json` and from `apple-mobile-web-app-title`; keep both the same. A phone may shorten it under the icon.
- On an iPhone, an iPad and in Safari on a Mac, the installed Pop keeps its own progress, so the guide asks for a ticket first. In Chrome and Edge the progress is shared.
- **Our mission** is the page that explains the site to parents and teachers. It opens from the button at the top (below the lesson on a phone) and from `popgoesscience.com/#mission`. `WHY` in `index.html` is the owner's own reason for starting, in the owner's words: never make one up. While it is empty, that part shows only in the preview. "Contact us" leads to the adult question. Keep its promises true when the site changes.
- The progress page for parents opens from "For grown-ups" or from "Who is playing?". It asks the multiplication question every time. Rename, clear and remove are only there.
- Visitor counter: our own, chosen by the owner on 2027-01-01. `tools/counter/worker.js` runs on Cloudflare's free plan, apart from the site, and also serves the owner's results page behind a password. `COUNTER` in `index.html` is its address. Empty means off. The page sends one word at a time: `visit`, `gravity/started` or `gravity/finished`. The counter saves totals only, by day, plus the country for visits. Never send nicknames or anything about a player, and never save an internet address. The note for parents (`cnote`) appears by itself when it is on, and must always match what is collected. It does not count in preview, on a local copy, for robots, or when the browser asks not to be tracked. To set it up, paste `worker.js` into a Worker, connect a D1 database as `DB`, add the password as a secret named `KEY`, and switch the Worker's logs off, because they include internet addresses. GitHub does not update the Worker: after changing `worker.js`, paste it in again. New chapters need nothing: they are counted by their id, and the results page reads their titles from the live site. So keep ids to 2 to 16 small letters or digits, and keep `id`, `name` and `title` first and in that order in `M`. The test checks both.
- Adding `?preview` to the address opens every chapter for checking, with a "Finish this step" button above the lesson. It does not read or save progress.
- `phase` is `ready`, `task`, `quiz` or `done`. `step` is 0, 1 or 2. `between` is true while Pop explains a success.

## Adding a chapter

1. Add an object to `M`:
   - `id`, `name`, `title`, `ic` (icon as SVG shapes on a 40 by 40 grid)
   - `goals` (2), `point` (2 control ids that glow), `intro`, `say` (2), `hint` (2), `done` (2), `wrong`, `recap`
   - `q`, `o` (3 answers), `a` (index of the right one), `why`, `home` (safe experiment), `gu` (note for grown-ups)
   - `ctl()` returns the controls' HTML, `init()` resets the experiment, `step(n)` is optional and runs when challenge 1 or 2 begins (n is 0 or 1)
   - `draw(dt)` draws each frame on an 800 by 500 canvas
2. Inside a chapter use:
   - `win(0)` or `win(1)` when a challenge is met, or `hold(i, condition, dt)` for a state that must last a moment
   - `say(text)` inside `draw` for a comment on the current state, and `tell(text)` for a comment on one action
   - `read(text)` for the live value beside the experiment
   - Keep running state in the shared object `z`, reset in `init()`. Put the comments in `cm` so all recorded wording is in one place
   - Drawing helpers: `rect dot oval line shape text sky cloud stars arrow pip thing fossil`, and `ease(key, target, rate, dt)` to move a value in `z` smoothly
   - Canvas text never gets smaller than 13 px on screen, so on a phone it takes more room. Check labels at 360 px
3. Give every control a picture in `LOOK`, under the chapter id. See "Controls that look like the real thing".
4. Add the id to `soon` in `COURSE`, and to the end of `ORDER`. A new subject also needs the line "You finished every NAME chapter! Pick another subject next." recorded as a `shared` voice. A subject's first Level 2 chapter needs "You finished Level 1 of NAME! Level 2 is open now. You can try it, or pick another subject." and, once for all subjects, "Level 2 opens when you finish every Level 1 chapter."
5. Record the voice lines once the owner approves the wording. The test lets a waiting chapter pass without them, but not a public one. Then add the chapter's steps and quiz answer to `PLAY` in `tools/test_course.py`. `python3 tools/test_course.py ID` plays just that chapter.

## Controls that look like the real thing

The owner's rule: every control looks like the thing it stands for, and where it makes sense, children can move that thing in the experiment itself.

- `LOOK` in `index.html` holds this for each chapter, by control id. `ctl()` stays plain, and `dress()` adds the pictures. The test fails if a control has no picture.
- A `pick()` takes one drawing per button, around 0,0 in a box of 100 by 64. A button takes a drawing in a box of 44 by 44.
- A slider takes `bar(track, face, options)`, a track with a round knob that carries a picture, or `row(item, options)`, things to count or choose from. The real range input stays underneath for the keyboard and screen readers.
- `drag()` lists the things that can be moved in the experiment. A yellow handle marks each one. `tap()` lists the things that can be pressed. Both set the same sliders and buttons with `put(id, value)` or `click()`, so a chapter works the same either way.
- Use one drawing for the button and the experiment, as with `stuff`, `moth`, `life`, `critter` and `pipDo`.

## Phones

- On a phone the goal, the experiment, Pop's words and every control fit one screen. The styles are in the last `<style>` block of `index.html`. The laptop layout is separate.
- The bar at the top and the experiment stay in view when a smaller phone still has to scroll. `ui()` brings the goal back into view when a step changes. Support Pop sits below the lesson.
- On a short screen, such as Safari with its bars, an action button sits beside its slider or choices.
- The test checks that every chapter fits at 414 by 848, an iPhone 11 from the Home Screen. Keep new controls few enough to pass, and look at 390 by 664 too.

## Voice

- ElevenLabs, model `eleven_v4`, library voice "Teddy Twinkle - Cute Cartoon Boy", id `XjGYkUkzth8BPs29fmcV`. One take per recording.
- Start the script with `[warmly]`. Put each line in its own paragraph, ending with `[pause]`. Aim for about 9 to 25 lines per recording.
- A line plays only if its text in `index.html` matches a key in `CLIPS` exactly. If the wording changes, record it again. Text with no recording, such as exact numbers, shows on screen only.
- The quiz question key is `quiz:<chapterId>`. Its recording reads the question and all three answers.
- Then run: `python3 tools/add_voice.py <chapterId> recording.mp3 lines.txt`. A later file replaces the same line in an earlier one. Never overwrite an existing mp3, because browsers may keep the old copy.
- iPhones: `route()` lets voice play in silent mode. `beat()` and `tapped()` wake sound that has frozen, a known iPhone bug. `?preview` shows a "Sound check" line, which the owner can send as a screenshot.
- The site only plays recordings. It never calls ElevenLabs, so playing costs nothing.

## Rules to keep

- **Children first:** no ads, accounts or cookies, and nothing about a child leaves the device. Only the owner-approved counter, with totals. The page tells parents this. Accounts need a lawyer's check first.
- **Adult question first:** the PayPal link and contact email stay behind the multiplication question in "For grown-ups". Never ask for money inside a lesson.
- **Donation wording:** a personal project, not a charity. Gifts are not tax-deductible.
- **GitHub Pages is not for selling.** Donation links are fine. Paid chapters or a store need another host.
- **Accurate science:** real values where possible, and say when a model is simplified. Home experiments must be safe: no wall sockets, no looking at the Sun.
- **Kind feedback:** no timers, and wrong answers cost nothing.
- **Original art only:** Pop is an original character. Use no known characters or brands.
- **Look:** yellow and plum, Fredoka and Nunito, big touch targets, readable at 360 px wide, light and dark themes, reduced motion respected. Avoid emoji icons and decorative punctuation in text. US spelling and meters.

## Ideas discussed, not started

1. Parent accounts, so progress follows a child to other devices. Needs a database, parental permission and a lawyer's check of children's privacy law.
2. A printable pack: worksheets, home experiments and certificates. Sell it on another site and keep the files out of this repository.
3. A Korean version.
