---
license: apache-2.0
library_name: fullerene
pipeline_tag: reinforcement-learning
tags: [reinforcement-learning, computer-use, gui-agent, web-agent, miniwob, continual-learning, no-backprop]
---

# Fullerene 1

**A very small AI that works a computer, trained without backpropagation.** It looks at what is on a screen,
weighs everything it could click or type, does the best one, and looks again.

- **Small.** About 220,000 synapses in a 2 MB file. It runs on an ordinary processor and needs only numpy.
- **No backprop, no pretrained weights, no recordings of people.** It learned by trying, and from short
  hand-written demonstrations of 21 tasks.
- **It goes on learning.** Given new tasks, it picks them up and keeps nearly all of what it knew.

It is built from BIB-3's parts, by [UnikAI Lab](https://www.unikai.in). The source is on
[GitHub](https://github.com/tgakathunderr/fullerene-1), and this page holds the same code with the trained model.

> **Research model.** It learned on small practice web pages. It is **not** a language model and cannot follow
> open requests such as "sort out my inbox". On a real form it makes mistakes: check before anything is sent.

## How good it is

[MiniWoB++](https://github.com/Farama-Foundation/miniwob-plusplus), 50 jobs a task on screens never drawn
before, in an exam opened once. Percent of jobs done wholly right. Fullerene and the backprop rival are the mean of
three runs (± standard deviation); the other two are one run.

| Tasks | Fullerene 1 | Same, with backprop | Hand-written rule | Random clicking |
|---|---|---|---|---|
| Taught (66) | **88.9 ± 0.9** | 89.6 ± 0.2 | 34.3 | 13.3 |
| Never taught, close to a taught one (8) | **86.3 ± 1.6** | 85.4 ± 2.3 | 74.2 | 12.2 |
| Never taught, a new kind of job (8) | **44.5 ± 2.1** | 48.1 ± 9.5 | 48.2 | 16.5 |
| Whole benchmark (130) | **59.3 ± 0.4** | 59.8 ± 0.5 | 27.8 | 9.6 |

37 of the 130 tasks need things it cannot do, such as dragging and drawing. They count as failed.

- **It is level with backprop, not better.** The gaps are within the luck of three runs.
- **On new kinds of job it is no better than a simple rule.**
- **It is not the state of the art.** Published systems report about 96%
  ([Pix2Act](https://arxiv.org/pdf/2306.00245), [CC-Net](https://arxiv.org/pdf/2305.11854)) and people about 94%, on
  task lists that differ from this one. Those systems are far larger or learned from far more recordings of people.

### Learning on the job

The 16 never-taught tasks, after living with them for a while. A moment is one act.

| Moments | Fullerene, schooled | Backprop, schooled | Fullerene, newborn | Backprop, newborn |
|---|---|---|---|---|
| 0 | 65.4 ± 0.3 | 66.8 ± 4.0 | – | – |
| 4,000 | 71.2 ± 2.3 | 67.4 ± 5.2 | **47.2 ± 6.9** | 26.2 ± 3.1 |
| 16,000 | 84.7 ± 6.0 | 83.0 ± 5.5 | **68.8 ± 3.8** | 49.8 ± 6.2 |
| 64,000 | 91.8 ± 3.6 | 92.6 ± 2.6 | 78.8 ± 4.3 | 79.7 ± 6.8 |

After all 64,000 it still did 88.5 ± 0.7 on the taught tasks. Starting from nothing it was quicker than backprop at
first; why has not been looked into, and in trials on the 66 taught tasks it was backprop that led early.

### On a real Windows program

Twelve small jobs on one practice form. The three trained brains did 7, 8 and 10. **The one that ships did 7**, and in
4 of those it also typed stray words into boxes the job never mentioned. It ships because it is the first run, not
the best; the other two are `fullerene-1-run1.npz` and `fullerene-1-run2.npz`.

## Start

It needs Python 3.12 or newer. On Windows:

```powershell
pip install -U huggingface_hub
hf download UnikAILab/fullerene-1 --local-dir fullerene-1
cd fullerene-1
pip install -e ".[windows]"
fullerene use --window "part of the window's title" 'Enter the username "ada" and press Submit.'
```

This only says what it would do first. Add `--go` to let it act. Put the exact words to type in double quotes.

These limits sit outside the brain, and nothing it learns can change them:

- it works only on the window you name, and does not take over your mouse or keyboard;
- it asks before it presses a button, link or menu item (unless you named it with `--trust "Submit"`), writes over
  something, or copies words from the screen;
- it never touches boxes for passwords, card numbers or other secrets;
- it refuses terminals, the registry, system settings, File Explorer and password managers.

## What it is for

**Good for:** research on learning without backprop, on continual learning, and on small agents that use a screen;
short, exactly worded jobs on simple forms, with somebody watching.

**Not for:** unattended work, anything that spends money, sends messages or deletes things, or open-ended requests.

## How it was made

- **Taught** on 66 MiniWoB++ tasks for 500,000 moments, 5 to 6.5 hours a run on a free Kaggle CPU.
- **Shown** 21 of those tasks by hand-written rules, up to 600 times each. No never-taught task was ever shown.
- **Hand-made senses.** 616 numbers describe the screen and each possible act: what a thing is, what it says, whether
  the job says it too, and easy facts about numbers, order, colours and dates. People designed these by looking at
  the taught tasks, and they are most of why it learns so fast. The backprop rival has the same ones.
- **The brain** scores every possible act, two hidden layers of 256. Errors travel down separate feedback synapses with
  local learning rules. It relives its memories in sleep, the surprising ones more often.

## Limits

- **Spare boxes on a form** can confuse it, as above.
- **It cannot hover** (`click-menu` 28%), drag or draw, or select part of a text (`text-editor` 0%).
- **It has no short-term memory** of what has left the screen (`find-greatest` 61%).
- **It knows words by their letters, not their meaning** (`click-checkboxes-soft`, synonyms, 3%).
- **It cannot look something up in a table and use it** (`read-table` 1%, `phone-book` 22%).
- **English only,** and tested on one benchmark and one Windows form.

## Files

| File | What it is |
|---|---|
| `weights/fullerene-1.npz` | the model (run 0) |
| `weights/fullerene-1-run1.npz`, `-run2.npz` | the other two runs |
| [`reports/final.md`](reports/final.md) | every score, task by task |
| [`TRIALS.md`](TRIALS.md) | what was tried, what failed, and what was fixed before the exam |

## Licence

Copyright 2026 UnikAI Lab. Apache-2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). The practice pages are MiniWoB++ (Shi et al. 2017,
Liu et al. 2018) and are not included.
