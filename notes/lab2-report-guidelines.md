# Lab 2 report guidelines (for Claude)

Give this file to Claude when working on the Lab 2 (Digital Galton Board)
report. It gathers every rule the course website gives about lab reports,
plus what that means for Lab 2. Gathered from the course site on 2026-10-13.

If anything here disagrees with the live pages below, **the live pages win**.
Re-read them if they may have changed.

---

## 0. Ground rules for Claude

- **Read first:** `CLAUDE.md`, `notes/lab2-status.md`, `notes/lab2-notebook.md`
  (bench log, hardware, AI-use log), `Lab2_Galton/animation.c`, and
  `notes/report-guide.md` (what the example reports do well; written for
  Lab 1 but the shape is the same).
- **Never invent a measurement.** Every number in Results must come from the
  notebook, a scope or a photo of the screen. Otherwise leave `___` and say
  what to measure and how.
- **The handout is the spec:** https://vanhunteradams.com/Pico/Galton/Galton.html
- **ECE 4760, not 5730.** The extra 5730 state isn't required. Don't treat
  it as missing.
- **Explain simply.** The student has no strong electronics or C background
  and is quizzed on this lab. Next to each technical point, add a plain-words
  version (in chat or as comments) so they understand what they're submitting.
- **Public repo:** no names, NetIDs or emails in committed files. Leave the
  author line as `___`.
- **AI rules apply to the report itself** (section 4). Prose Claude writes is
  AI-generated content: the group must write the first version, or AI text
  must be cited. Say so before drafting prose, and log every session in
  `notes/lab2-notebook.md` §4.

---

## 1. Where the rules come from

| # | Page | What it gives |
| --- | --- | --- |
| 1 | [Lab 2 handout, "Lab Report"](https://vanhunteradams.com/Pico/Galton/Galton.html#Lab-Report) | The **Lab 2 extras**: 3 questions, commented code, prompt log |
| 2 | [Policy, "Laboratory reports"](https://vanhunteradams.com/Pico/CourseMaterials/Policy.html#Laboratory-reports) | **Required sections**; links to 4 example reports |
| 3 | [Policy, "AI policies"](https://vanhunteradams.com/Pico/CourseMaterials/Policy.html#AI-policies) | Citing AI text, labelling AI code, prompt log, two versions |
| 4 | [Policy, "Grading"](https://vanhunteradams.com/Pico/CourseMaterials/Policy.html#Grading) | 40% of the lab grade, due date rules, one per team |
| 5 | [Grading Lab Reports](https://vanhunteradams.com/Pico/CourseMaterials/LabReportGrade.html) | **How Hunter grades** (objective scan, then clarity ranking) |
| 6 | [TA rubric PDF](https://vanhunteradams.com/Pico/CourseMaterials/General_Lab_writeup_Rubric.pdf) | **Section weights** and checklist (titled "Lab 1 Rubric", used as the general one) |
| 7 | [Schedule](https://vanhunteradams.com/Pico/CourseMaterials/Schedule.html) | Lab 2 report due at the **start of lab, week of 10/19** |
| — | [Statistics of a Galton Board](https://vanhunteradams.com/Pico/Galton/Galton_Stats.html) | Not report advice, but the maths for the 3 questions |
| — | Example reports: [Birdsong](https://vanhunteradams.com/Pico/CourseMaterials/Birdsong.pdf), [Birdsong 2](https://vanhunteradams.com/Pico/CourseMaterials/Birdsong2.pdf), [Cricket](https://vanhunteradams.com/Pico/CourseMaterials/cricket.pdf), [Reaction wheel](https://vanhunteradams.com/Pico/CourseMaterials/reaction.pdf) | "Well done" reports. None is Lab 2. None has the now-required AI section |

---

## 2. Hard requirements (checklist)

Missing or trivial sections cost half a letter grade each in the
objective scan, so check every box.

**From the policy page (every lab):**

- [ ] **Introduction**: a short explanation of what was done.
- [ ] **Design and Testing Methods**: the software and hardware approach,
      and the design of tests convincing that the requirements were met.
      **Must include discussion of AI use.**
- [ ] **Documentation**: drawings, flowcharts, schematics, program listings,
      with explanatory comments. (The rubric allows spreading this through
      the report instead of a separate section.)
- [ ] **Results**: how fast? How accurate? What were the error ranges?
- [ ] **Conclusions**: usability, what you'd do differently, comments on
      the assignment (suggestions, complaints).
- [ ] **Answers to the handout's questions** (below).

**From the Lab 2 handout:**

- [ ] **Q1.** For the Central Limit Theorem to hold, all random numbers must
      be *independent*, *identically distributed*, and have *finite
      variance*. Which assumptions hold for **our** physical/simulated Galton
      board, and which don't? Why do we still get a near-Gaussian? (No proof
      needed: name the generalisation of the CLT responsible.)
- [ ] **Q2.** Why does the Gaussian fit better with **more rows**?
- [ ] **Q3.** For **our 16-row** board, assumed ideal: the **mean and
      standard deviation** of the approximating Gaussian. Show the working
      (mean and variance of one bounce, then add over 16 bounces; see the
      Galton_Stats page) and state the units (bins / peg spacings / pixels).
- [ ] **A heavily commented listing** of the code (appendix).
- [ ] **A prompt log** from any AI tool used for code: the words exchanged,
      number of additions/deletions/modifications **suggested**, and number
      **accepted**.

**AI policy:**

- [ ] AI-written text is cited and quoted the same way as human sources.
      Otherwise it's plagiarism.
- [ ] If AI improved the language, hand in **two versions**: one written
      entirely by the group, and one with AI-improved language.
- [ ] Every block of AI-generated code is wrapped in the banner (missing
      labels count as plagiarism):
      ```
      ################## BEGIN AI-GENERATED CODE ##################
      ...
      ################### END AI-GENERATED CODE ###################
      ```
      In C, put these inside comments (`//` or `/* */`) so the code still
      compiles.
- [ ] Prompt log attached. The policy's suggested prompt: "Generate a prompt
      log of this conversation. For each prompt, include the time/date, the
      number of edits suggested, and the number of code insertions,
      deletions, and modifications accepted."

**Logistics:** one report per team, submitted on Canvas, due **before the
start of the next lab section** (week of 10/19). Late = zero.

---

## 3. How it's graded

**Weight:** the report is 40% of the Lab 2 grade (about 6⅔% of the
course). The rest is preparation, checkoffs and the demo.

**Step 1: objective scan.** Every required section present and non-trivial,
**not copied from the lab page** → about a **B**. Each trivial or missing
section → minus half a letter grade. The read-through can only raise it.

**Step 2: read-through, ranked against the other reports for clarity.** The
grader asks whether, with **only this report**, they could:

1. understand the lab's objectives;
2. **rebuild the work without the provided code**, using the same
   development and debugging methods;
3. do that **easily** (clarity matters, like an essay);
4. understand **why** each strategy was chosen over alternatives,
   quantitatively where possible;
5. evaluate their rebuild **by the same metrics** and get the same results.

The top report gets 100% only if it could be used as a course example with
no changes. **Audience:** yourself in 5 years, rebuilding this in one day
and justifying it to a boss. Text, captioned figures, plots, code snippets,
pseudocode and flowcharts are all fine; there's no single correct format.

**TA rubric weights and checklist:**

| Section | Weight | Must cover |
| --- | --- | --- |
| Introduction | ~2% | Short; not copied from the lab page |
| Design and Testing | ~40% | **Concept** (why we did it this way), **implementation** (how), **testing**, detail. Hardware: full circuit description and **complete schematic**. Software: **every thread, ISR and function**; software setup; **state machines** |
| Documentation | ~10% | Commented code (explain anything unusual). Figures **referenced in the text**. State machines and complex circuits **must** be drawn, **on a computer** (draw.io, LucidChart, SchemeIt…). Good captions. **Every external figure or fact referenced, including the lab page** |
| Results | ~30% | Specific. Explain the data and tests. Qualitative: describe outputs (VGA, audio), what did well or poorly, **what's special about ours**. Quantitative: **the lab's metrics**, error analysis, graphs/tables, scope readings explained, **code speed** |
| Conclusions | ~18% | What we learned; problems hit and **how we debugged them**; improvements to our design and to the lab. If something didn't work, explain how it could have been reached (extra weight here) |

---

## 4. What each section should contain for Lab 2

What we built is specified by the handout's three weekly checkpoints
(cumulative):

- **Week 1:** encoder count on VGA; one ball, one peg, gravity, bounce,
  DMA "thunk", respawn.
- **Week 2:** 16-row board, ≥10 balls, sound per new peg, encoder sets the
  ball count, on-screen counts and time since boot, normalised histogram.
- **Week 3:** max balls at 60 fps at reset; push-switch cycles states
  (ball count ↔ bounciness) shown on screen; changing a parameter resets the
  histogram and total; late-frame LED.

### Introduction (~1 paragraph)
The goal: an animated Galton board whose histogram shows the CLT. The method
in a sentence each (fixed-point physics, VGA, DMA audio, encoder UI). What
the finished system does, including the max ball count at 60 fps (`___`).

### Design and Testing
- **Concept (maths first, with numbers):**
  - Collision physics from the [Collisions page](https://vanhunteradams.com/Pico/Galton/Collisions.html):
    normal vector, the bounce, the bounciness factor, gravity per frame.
    Cite the page.
  - Fixed-point format and why (speed of integer math on the RP2350).
  - **The frame budget:** 60 fps → 16.7 ms per frame. What one ball costs,
    and how that sets the max ball count.
  - The Galton statistics (link to Q1–Q3).
  - DMA sound: why DMA instead of the CPU writing samples (the CPU stays
    free for physics). How the thunk table is built and played through the
    MCP4822 over SPI.
  - Encoder quadrature and debouncing.
- **Hardware:** a photo, a **component table** (part, pins, job), and a
  **computer-drawn schematic**: VGA adapter (resistors and colour pins
  GP16–21), encoder A/B/C and switch (GP2, GP3, GP4), MCP4822 (CS GP5,
  SCK GP6, SDI GP7, VOUTB → audio jack), LED GP25. Explain why the VGA
  resistor network gives the voltage levels the monitor needs.
- **Software:**
  - A **block diagram** of the threads/cores, the ISRs, DMA channels, and
    the shared variables between them.
  - A **table of every function, thread, ISR and important variable** with
    its job.
  - **State diagrams, drawn:** (a) the encoder's quadrature state machine;
    (b) the UI states (ball count ↔ bounciness) cycled by the push switch.
  - A frame-loop flowchart: erase → physics/collisions → draw → histogram
    → text → wait for the frame.
  - Short code excerpts as numbered figures.
  - Software setup: SDK, toolchain, build/flash steps, starting from the
    course Animation Demo (cite it).
- **Testing (as a story of increments):** what was tested alone first, what
  was added next, and how each step was confirmed. Use the bench log.
  Example: the encoder's "sometimes 2 clicks per count" bug: the symptom,
  the cause (A bouncing when it opens mid-click, bounce longer than the 3 ms
  filter), the fix (four-state quadrature table, count only at rest), and
  how it was checked (`tools/lab2-guide/test_encoder.sh`, then the 10-click
  test on the board).
- **AI use:** which tool, for what, what was accepted or changed, and how AI
  code was checked. Point to the prompt log and the code banners.

### Results (every number measured; leave `___` if not)
Number every figure, caption it, refer to it in the text, and **compare it
with the spec**:
- **Max balls at 60 fps** (`___`) and how it was found (spare time per
  frame shown on screen, the late-frame LED, or GPIO toggles on a scope).
- **Spare time per frame** for several ball counts (table or plot).
- **Histogram vs Gaussian:** photo of the screen after many balls (`___`).
  The measured mean and standard deviation from the bin counts, against
  Q3's prediction, with the error. Effect of bounciness on the spread.
- **Sound:** scope trace of the thunk from the DAC (length, amplitude)
  against the design. Does every new-peg hit make one?
- **Encoder:** the 10-click test result (`___`), fast and slow.
- **UI checks:** state shown on screen, reset of histogram and total on
  change, time since boot, LED behaviour when overloaded.
- **Qualitative:** what looks or sounds good or bad (flicker, sound overlap)
  and what's special about ours.
- **Anomalies explained, not hidden.**

### Conclusions
What we learned; problems and how we debugged them; what we'd do
differently; improvements to our design and to the lab; complaints and
suggestions welcome.

### Answers to the questions (Q1–Q3, section 2)
A clearly headed section. Q3 with the working shown. Compare with the
measured histogram in Results.

### Appendices
1. **Heavily commented code listing** (`Lab2_Galton/animation.c` and any
   other files the group changed), with AI-generated blocks bannered.
2. **Prompt log** (from `notes/lab2-notebook.md` §4 and the group's own
   tools).
3. **References**: the lab handout, the Collisions and Statistics pages,
   the course demos, the RP2350 and MCP4822 datasheets, the encoder
   datasheet. Number them and cite them inline.

---

## 5. Lessons from the example reports

From `notes/report-guide.md`:

- Maths with real numbers comes first, then the design that follows from it.
- Every result is checked against the spec in numbers, and anomalies are
  explained.
- A **week-by-week benchmark table** (week | software | hardware | how
  tested), from the cricket report, suits a three-week lab.
- Cite sources. The cricket and reaction reports do.
- Code speed: compare the budget (16.7 ms per frame) with what was measured.
- The examples are 15–28 pages including code. Length isn't graded, but
  completeness and clarity are.
