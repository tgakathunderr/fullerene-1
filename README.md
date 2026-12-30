# Fullerene 1

An AI that works a computer. It looks at what is on a screen, weighs everything it could click
or type, does the best one, and looks again. It learned that by trying, told only whether each job
came out right, and by being shown some of the harder jobs.

Its brain is made of BIB-3's parts (`fullerene/bib3`), so it learns with local rules and no backpropagation.
Fullerene is carbon closed into a ball, the sister form of schwarzite.

The trained model and its card are on [Hugging Face](https://huggingface.co/UnikAILab/fullerene-1).

## Results

The final exam: [MiniWoB++](https://github.com/Farama-Foundation/miniwob-plusplus), 50 jobs a task on
screens never drawn before, opened once. Share of jobs done wholly right, in percent. Fullerene and the
backprop rival are three runs each (mean ± standard deviation between runs), the other two one run.

| Tasks | Fullerene | Backprop rival | Hand-written rule | Random clicking |
|---|---|---|---|---|
| Taught (66) | **88.9 ± 0.9** | 89.6 ± 0.2 | 34.3 | 13.3 |
| Kept back, close to a taught one (8) | **86.3 ± 1.6** | 85.4 ± 2.3 | 74.2 | 12.2 |
| Kept back, a new kind of job (8) | **44.5 ± 2.1** | 48.1 ± 9.5 | 48.2 | 16.5 |
| Whole benchmark (130), tasks out of reach counted as failed | **59.3 ± 0.4** | 59.8 ± 0.5 | 27.8 | 9.6 |

The rival has the same senses, memory, school and shown jobs, and learns by backpropagation.

**What this says**

- **Without backpropagation it does as well as with it.** The differences on first sight are within the luck
  of three runs. It does not beat backprop.
- **On a new kind of job it is no better than a simple hand-written rule.** What it learned carries over to
  tasks close to the taught ones, not to new kinds.
- **It goes on learning on the job.** Given 64,000 moments of the 16 kept-back tasks it went from 65.4 to
  91.8 ± 3.6, and still did 88.5 ± 0.7 on the taught ones. So did the rival (92.6 ± 2.6 and 90.2 ± 0.4).
- **Newborn on those 16 tasks, it learned faster at first than the rival:** 47.2 ± 6.9 against 26.2 ± 3.1 after
  4,000 moments, 68.8 ± 3.8 against 49.8 ± 6.2 after 16,000. By 64,000 they were level (78.8 and 79.7). The
  cause has not been looked into, and in the 66-task trials it was the rival that was ahead early.

**It is not the best there is.** Published systems report more on this benchmark: about 96% for
[Pix2Act](https://arxiv.org/pdf/2306.00245) over 59 tasks and for
[CC-Net](https://arxiv.org/pdf/2305.11854), with about 94% for people. Their task lists differ from this one, so
the figures cannot be set side by side exactly. They are also far larger or learned from far more recordings
of people; CC-Net used 2.4 million.

Every task and run is in `reports/final.md`. `weights/fullerene-1.npz` is run 0, taken because it is the first;
the other two runs lie beside it on Hugging Face.

## Where it fails

- **Spare boxes on a form.** On a small real Windows form the three trained brains did 7, 8 and 10 of
  12 jobs. The one in `weights/fullerene-1.npz` did 7, and in 4 of those it also typed stray words into boxes
  the job never mentioned (the other two never did in the jobs they got right). School pages rarely have
  boxes to leave alone. Check a form before you let it be sent.
- **Menus that open when hovered over** (`click-menu` 28%, `click-menu-2` 48%): it cannot hover.
- **Remembering what it saw** once it is gone (`find-greatest` 61%): it has no short-term memory.
- **Synonyms** (`click-checkboxes-soft` 3%), and **reading a table and then acting on it** (`read-table` 1%,
  `phone-book` 22%).
- **Selecting part of a text** (`text-editor` 0%) and **warmer-colder searching** (`hot-cold` 0%).
- 37 of the 130 tasks need dragging, drawing, quick reactions or other things it has no way to do.

## What it is, and what it is not

It is small: about 220,000 synapses, a 2 MB file, and it runs on an ordinary processor. It
started from nothing: no pretrained weights and no recordings of people.

**It was shown some jobs.** Left to itself it never once won tasks that need several right acts in a
row, so it learned nothing from them. For 21 of the 66 taught tasks, short hand-written rules
(`fullerene/teachers.py`) now and then did a job in front of it. It remembers such a job like one of
its own. No kept-back task was ever shown, and shown jobs are never counted in its scores.

It is **not** a language model. It does not understand what words mean. It knows a word by a hash
of its letters, by where it stands in the job, and by whether the screen shows it too. So it can do
"type "ada" into the username box and press Login", and it cannot do "sort out my inbox".
Large models that control computers can follow open requests, and this cannot.

**Its senses were made by hand.** They are most of why it learns so fast, and the brain did not
learn them. They tell it, for every possible act:

- what the thing is, where it is, what it says and whether the job says that too;
- what stands beside it and above it, and what has been done so far;
- easy facts about numbers, order, colours, shapes and dates: "this price is the lowest", "that
  is the 2nd box", "the answer to that sum is 15", "this number is odd, as the job asks".

They name no task and never say what to do (a test holds that line), but they were designed by
looking at the taught tasks. The kept-back tasks are the fair measure of what carries over.

## How it works

1. **Look.** The screen becomes a list of things. Every act that is open (click this, type that
   there) becomes one row of senses.
2. **Weigh.** Each row goes through the same cortex, which says what doing that act now would be
   worth. The acts compete and the best one wins. While it learns, an act that was not the best one there
   is marked down further (regret), so that good and nearly good acts stay apart.
3. **Live and remember.** A finished job goes into memory with what came of it.
4. **Sleep.** Every 2,000 moments it relives old ones, the most surprising more often, and judges
   them as the self that fell asleep. Quick synapses change at once and settled ones follow slowly.
   Awake, it listens to the settled ones.

Errors come down through separate feedback synapses that learn to mirror the forward ones. No
error is ever carried back through a forward weight, and a test holds that line too.

## Try it on a real Windows program

```powershell
git clone https://github.com/tgakathunderr/fullerene-1
cd fullerene-1
pip install -e ".[windows]"
curl.exe -L --create-dirs -o weights/fullerene-1.npz https://huggingface.co/UnikAILab/fullerene-1/resolve/main/weights/fullerene-1.npz
fullerene use --window "Fullerene practice" 'Enter the username "ada" and press Submit.'
```

That only says what it would do first. Add `--go` to let it act. The limits are outside the brain,
and nothing it learns can change them:

- it works on the one window you name, through that window's own controls, and does not take over
  your mouse or keyboard;
- it asks before it presses any button, link or menu item, unless you named that button with
  `--trust "Submit"`;
- it asks before it writes over anything, or copies words from the screen;
- it never touches a box for passwords, card numbers or other secrets;
- it refuses terminals, the registry, system settings, File Explorer and password managers.

Treat it as research. It learned on small practice pages, and it can be wrong with confidence.

## Make it again

```powershell
pip install -e ".[school]"
python scripts/make_model.py --out runs/mine --minutes 60     # teach it, with trial exams
python scripts/final_exam.py --out runs/final --seed 0        # school, then the final exam
python -m pytest                                              # the tests
```

`TRIALS.md` records what was tried, what failed, and the unfair advantages found and removed.

## Thanks

The practice pages are [MiniWoB++](https://github.com/Farama-Foundation/miniwob-plusplus) (Shi et al.
2017, Liu et al. 2018).

## Licence

Copyright 2026 UnikAI Lab. Apache-2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE).
