# What was tried while building Fullerene 1

All of this used taught tasks only, on trial screens. The kept-back tasks were not used to
choose anything, with one exception: the hand-written rule was sat on them once (10 jobs each,
trial screens) to set the bar, before the senses below were finished.

## Two faults found by looking inside the brain

**It learned to stall.** At first a failed job counted as -1, the benchmark's own number. After
37,000 moments the brain clicked well, but every typing task was at zero. It rated Submit
at about -0.9 and everything else near -0.1, and all its jobs ended by running out of steps. A
wrong Submit hurt more than doing nothing, so it never found the right order. A failed job now
counts as nothing gained (`sting` in `BrainConfig`).

**The button could not feel the boxes.** That alone was not enough: Submit was still worth the
same whether the box held the right word or a wrong one, because nothing in the senses of the
Submit act said what the boxes held. Every act now also feels what the boxes hold, what has been
done and what was done last. On twelve typing and clicking tasks, after about 12,000 moments:

| | enter-text | enter-date | choose-list | mean of 12 |
|---|---|---|---|---|
| failure counts -1 | 0.00 | 0.00 | 0.05 | 0.10 |
| failure counts 0 | 0.00 | 0.00 | 0.56 | 0.17 |
| and acts feel the boxes | 0.54 | 0.91 | 0.89 | 0.34 |

One run each, so read them as signs and not as measurements. Date boxes were also taught to take
a date typed as a person writes it between the second row and the third.

## One unfair advantage, removed

The browser body could type straight into calendar boxes that are read-only for a person. That
would have made four taught tasks and two of their twins far easier than they are. Read-only boxes
now refuse typing, and a test holds that line.

## Senses added because a task could not be won without them

Some taught tasks were impossible whatever the brain learned: the answer was never among the
things it could type, or the fact that decides the task could not be felt. These were added, each
as a general sense: easy sums, the digits for a number box, words spelled one letter to a label,
"the 2nd one", how a number ranks among its kind, the number beside a button, how many things
fit a description, which way a calendar must turn, and naming a box by its nearest words. They are
knowledge put in by hand. The brain did not learn them.

## Four designs, 40 minutes each on Kaggle's free CPU

66 taught tasks, 10 jobs each on trial screens, one run each. These ran before the leaked ids in
grid-coordinate, the trimmed text in copy-paste-2 and the late icons were fixed, so its 1.0 on
grid-coordinate does not count.

| | moments lived | jobs right |
|---|---|---|
| this design | 311,810 | 60.3% |
| without vivid dreams | 291,445 | 55.5% |
| without hindsight | 440,822 | 60.9% |
| same size, backprop and Adam | 406,764 | 62.4% |

The time was the same, not the experience. With one run each, only the loss from dropping vivid
dreams looks like more than noise, and even that is not certain. Backprop is slightly ahead.
Still at zero for all four: login-user, read-table-2, order-food, multi-layouts, the social-media
and email-forward/reply tasks, scroll-text, copy-paste-2, click-shades, book-flight, text-editor.

## Three hours instead of forty minutes

| | after 1 hour | 2 hours | 3 hours | moments lived |
|---|---|---|---|---|
| this design | 57.2% | 59.3% | 62.3% | 782,154 |
| same size, backprop and Adam | 62.4% | 62.0% | 65.5% | 1,016,860 |

66 taught tasks, 20 jobs each on trial screens, one run each. With the leaked ids gone,
grid-coordinate fell from 100% to 0 (10% for backprop), so that score had been the leak. Three times
the practice bought about five points for either one: time was not what was missing.

## Why some tasks stayed at zero

Each of eleven zero tasks was first played by a script, using only the acts Fullerene is
offered. Ten could be won. The eleventh, scroll-text, could not: the eye cut long texts at 240
characters and lost the very word the page asks for. That was fixed.

For the others the trained brain itself gave the reason. On a task it had never won, it gave every
act the same small hope (0.10 to 0.20) and only Submit an honest zero, so it wandered until its
steps ran out. It had mastered enter-password, and yet in login-user it rated the right acts no
higher than typing "login" into the username box: thousands of unpaid tries had taught it that
nothing there is worth anything. A job that needs three right acts in a row out of 35 is
almost never won by luck, and it learns nothing until it has won once.

People are shown such things. So school now has a teacher for 21 of the 66 taught tasks: plain
hand-written rules (`fullerene/teachers.py`) that do a job in front of the pupil now and then, more
often the worse the task goes. The brain never sees the rule, only a job somebody else did and
what came of it. Nothing in the brain had to change for that. No kept-back task has a teacher,
shown jobs are never counted as the pupil's own, and the backprop rival is shown the same way.

**This means Fullerene no longer learns from its own tries alone.** The runs above are what it does
without being shown anything.

Writing the teachers uncovered a fault in the classroom. Many pages share one browser, and
when one page took the keyboard, the others heard that their user had left and shut their
menus, so book-flight could not be won by anybody. Each page now keeps its own user.

## Being shown how: 90 minutes each

| Pupil | Moments lived | After 30 min | After 60 | After 90 | The 21 tasks with a teacher | The other 45 |
|---|---|---|---|---|---|---|
| Fullerene, alone | 521,910 | 58.7% | 63.5% | 64.9% | 22.9% | 84.6% |
| Fullerene, up to 120 shows a task | 380,291 | 66.2% | 73.2% | 73.4% | 57.4% | 80.9% |
| Fullerene, up to 480 shows a task | 329,047 | 69.5% | 69.2% | 71.6% | 55.7% | 79.0% |
| Backprop, up to 120 shows a task | 429,802 | 69.5% | 69.4% | 72.4% | 55.7% | 80.2% |

66 taught tasks, 20 jobs each on trial screens, one run each, equal time rather than equal moments.
Being shown lifts the shown tasks a great deal and costs the others a few points, in part because
those pupils lived fewer moments. The gaps between the three shown pupils are too small for one run
each to settle.

## Why it ran out of steps, and what cured it

Looked at from inside, the taught brain rated a pointless click almost as high as the right one
(0.72 to 0.76 for every act in odd-or-even). A wasted step made a job worth only 5% less, and the brain's
own error is larger than that. So most jobs it lost were not wrong, they ran out of steps.

Small runs on 16 tasks, 30,000 moments, 25 jobs a task on trial screens:

| Change | Start 1 | Start 2 |
|---|---|---|
| None | 41.7% | 42.7% |
| A wasted step costs 20% (`gamma` 0.8) | 51.0% | 52.8% |
| Regret 0.5 (an act is marked down for being worse than the best one open) | 39.8% | |
| Regret 0.9 | 48.0% | |
| The most surprising of 10 memories relived, not of 3 | 40.8% | |

Bars to beat on all 66 taught tasks, 20 jobs each: pure chance 14.0%, the hand-written rule 33.9%.

## Tuning on all 66 tasks: 90 minutes each, up to 600 shows a task

| Pupil | After 30 min | After 60 | After 90 | Moments lived |
|---|---|---|---|---|
| Settings as they were | 72.7% | 74.4% | 78.8% | 353,469 |
| Learning rate 0.002, not 0.001 | 71.9% | 75.5% | 77.3% | 379,668 |
| 8 memories relived for each moment, not 4 | 65.8% | 75.7% | 75.9% | 296,933 |
| 512 neurons a layer, not 256 | 74.4% | 74.5% | 75.6% | 297,529 |

20 jobs a task on trial screens, one run each, so gaps of two or three points mean little. None of
the three was worth its cost. The colour, size and number senses were also put right before this
round, so it cannot be compared line by line with the round before.

## Words left over from the last job

School counts how often a shown job came right, and for scroll-text that was 0 of 197. A box that was
typed in keeps those words, whatever the page later writes into it. So once a pupil had typed into the
text area, the page went on showing an old text while asking for a word from a new one, and nobody
could win it. Every score for scroll-text up to here is worthless. All boxes are now reset when a job starts.

All 93 pages were then played with random acts and each new job compared with the same screen freshly
opened. What still carries over is small, and carries over in the benchmark's own runner too, which does not
reload a page between jobs either: an old "no results" note, a red border, sometimes an open calendar.

## The last round of settings: 90 minutes each, all 66 tasks

| Pupil | After 30 min | After 60 | After 90 | Moments lived |
|---|---|---|---|---|
| Regret 0.9 | 74.5% | 79.8% | 84.0% | 257,714 |
| `gamma` 0.8 | 77.2% | 80.3% | 83.0% | 313,330 |
| `gamma` 0.8 and 512 neurons a layer | 77.8% | 83.8% | 81.5% | 235,850 |
| Backprop, `gamma` 0.8 | 79.8% | 82.3% | 83.1% | 351,548 |

Regret alone got somewhere with the long jobs: book-flight from 0 to 0.6, social-media-all from 0.1 to 0.6.
A `gamma` of 0.8 makes the reward of a job ten steps long nearly invisible from its start.

Every pupil lost the same 3 of 20 trial screens of find-word. In those the word asked for also stood
somewhere else, and a box holding it felt as if it held that other one. Mended, the same brain wins 20
of 20 without learning anything new. The scores above are from before that.

Two limits stay. In click-menu a submenu opens only when the mouse rests on it, and Fullerene can click but
not point. In find-greatest the cards show one at a time, and Fullerene has no memory of what it saw a
moment ago.

## On a real Windows window

The regret 0.9 brain from the last round was given twelve small jobs in the practice window
(`examples/`), a form with two text boxes, two tick boxes, two radio buttons and three buttons. It did
4 of 12. Its first acts were nearly always right, but then it would not press Submit. The brain chosen for
the final settings (regret 0.9, `gamma` 0.8, 90 minutes of school) did 3 of 12.

The reason was measured on one screen, "ada" typed and Submit not yet pressed, by changing one thing
at a time and asking three brains what Submit was worth:

| Screen | Regret 0.9 | and `gamma` 0.9 | and `gamma` 0.8 |
|---|---|---|---|
| As it is | 0.35 | 0.11 | -0.07 |
| Without the City box, which the job never mentions | 0.80 | 0.78 | 0.71 |
| With the City box filled in | 0.71 | 0.19 | -0.26 |
| Without tick boxes and radio buttons | 0.40 | 0.36 | 0.03 |

So it is a spare box being there that stops it, empty or not. In school almost every box on a page is part of
the job, and it never learned to leave one alone. Nothing was changed to suit this window.

## Settling the final settings: 90 minutes each, all 66 tasks

Boxes are now emptied between jobs, and the rival may use regret too.

| Pupil | After 30 min | After 60 | After 90 | Moments lived |
|---|---|---|---|---|
| Regret 0.9, `gamma` 0.95 | 76.4% | 79.4% | 83.3% | 221,276 |
| Regret 0.9, `gamma` 0.9 | 80.8% | 83.3% | 86.4% | 218,782 |
| **Regret 0.9, `gamma` 0.8** | 81.1% | 84.7% | **87.1%** | 176,357 |
| Backprop, regret 0.9, `gamma` 0.95 | 79.4% | 81.8% | 85.6% | 220,672 |
| **Backprop, regret 0.9, `gamma` 0.8** (run on 2026-12-29) | 86.3% | 88.0% | **88.5%** | 195,863 |

One run each, so a point or two is within luck. The order held at all three exams, though, and the best
Fullerene had lived the fewest moments. Regret helped the rival as well: it had 83.1% without.

The last rival ran on the frozen code, which senses repeated words rightly (find-word: 1.0 against 0.8);
the four above it ran just before that fix, worth about 0.3 points here. Even so, with equal settings
the backprop rival is level with Fullerene or slightly ahead on these trials, and it learned faster early on.

## The final, as fixed on 2026-12-29 before any exam screen was opened

- Fullerene: regret 0.9, `gamma` 0.8, everything else as it stands in `BrainConfig`.
- Backprop: the better of `gamma` 0.95 and 0.8 at regret 0.9 on trial screens. The second had not
  been tried when this was written and got the same 90 minutes. **Chosen on 2026-12-29 at 18:05, before
  any final score was looked at: `gamma` 0.8** (88.5% against 85.6%).
- Seeds 0, 1 and 2 for each, 800,000 moments of school, 600 shown jobs for each task that has a teacher,
  50 jobs per task in the exam. The hand-written rule and chance sit the same exam once.
- 800,000 rather than a million, so that school, exams and learning on the job fit into the 12 hours one
  free Kaggle session lasts.
- A run that dies is run again from the start with the same seed, and its partial file is thrown away
  whole. No other run is repeated.

### Changed on 2026-12-29 at 20:40, still before any exam score was looked at

The first long runs died in school after about 90 minutes, both learners alike: "Target crashed", the browser
tab with the pages. Some of the benchmark's own pages never let go of old screens (`click-menu` keeps about
50 page elements a job, 75 KB of the tab's memory). The trials had been spared because each exam in between
opened a new browser. None of these runs had reached an exam.

- A page is now loaded afresh after 200 jobs, so what it piled up goes. On the worst page, loaded
  afresh every 20 jobs as a test, the tab's memory stayed level (about 200 MB) where it had doubled in a minute. An exam gives 50 jobs a task, so
  no page is ever loaded afresh while its jobs are being counted.
- If a tab dies all the same, a new one takes over: the open jobs begin again on the same screens, teach
  nothing, and the crash is counted in the log. Three in a row end the run.
- **500,000 moments of school instead of 800,000**, for both learners. A pupil that gets better rests more, so
  it lives fewer moments a minute as it goes on; 800,000 would not have fitted safely into 12 hours.
- All six learning runs start again with the same seeds on this code. The hand-written rule and chance learn
  nothing and keep the one exam they have sat.

## What the final gave (opened on 2026-12-30)

All six runs finished, with no browser crash in school. Mean of three runs, with the standard deviation:

| Tasks | Fullerene | Backprop |
|---|---|---|
| Taught (66) | 88.9 ± 0.9 | 89.6 ± 0.2 |
| Kept back (16) | 65.4 ± 0.3 | 66.8 ± 4.0 |
| Kept back, after 64,000 moments on the job | 91.8 ± 3.6 | 92.6 ± 2.6 |
| Kept back, newborn, after 4,000 moments | 47.2 ± 6.9 | 26.2 ± 3.1 |
| Kept back, newborn, after 64,000 moments | 78.8 ± 4.3 | 79.7 ± 6.8 |

So it is level with backprop, not ahead. The newborn's early lead held in every pair of runs up to 16,000
moments, and nobody has looked into why. The hand-written rule had 61.3 on the kept-back tasks, close to both.

On the practice window the three brains did 7, 8 and 10 of 12 jobs (`reports/final/window.txt`), against 3 and 4
for the 90-minute brains. Run 0 typed stray words into other boxes in 4 of its 7. The window's own check looks at
what was asked for and does not always notice this, so stray acts were counted from the list of acts.
