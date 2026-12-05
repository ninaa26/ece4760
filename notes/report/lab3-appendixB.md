Counts come from the saved Claude Code session transcripts and from git. "Words" counts the words we typed and the words Claude wrote in its replies, not code or tool output. "Code edits suggested" counts Claude's edits to our group's code and test firmware; "accepted" is what we committed, counting code files only (.c, .h, .py, CMakeLists.txt) and leaving out the course's VGA and protothreads files. Edits that were not committed were tried on the bench and dropped. Work on CAD models of the rig is not included.

| # | Date and start time (UTC) | What we asked for | Prompts | Words (us / Claude) | Code edits suggested | Accepted: commit, lines +/− |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 23 Oct 17:40 | Make a step-by-step Lab 3 guide like the ones for Labs 1 and 2 | 1 | 25 / 884 | 0 | None (study guide, not submitted code) |
| 2 | 23 Oct 18:20 | Where the week 1 changes go; work out the IMU axes while we held the arm at 6, 3 and 12 o'clock; push week 1 | 12 | 122 / 3,451 | 1 | b9e7e6f: +9 / −2 |
| 3 | 23 Oct 19:03 | Push the calibration changes (week 2 steps 2.1–2.3) to the group repo | 1 | 22 / 248 | 1 | 7260bc9: +58 / −0 |
| 4 | 23 Oct 19:08 | Explain the PWM changes; check that week 1 follows the handout | 4 | 44 / 1,923 | 0 | None |
| 5 | 23 Oct 19:18 | Set up the Pico VS Code extension; why the VGA screen was blank | 18 | 111 / 3,024 | 0 | None (VS Code settings only) |
| 6 | 23 Oct 19:40 | Find the duty that holds 0°; a serial tool to set the duty and print the angle | 11 | 109 / 3,027 | 3 | Committed later in f9b2515 (row 11) |
| 7 | 23 Oct 20:00 | Finish week 2 step by step: VGA plots, PID, gains over serial | 1 | 14 / 60 | 1 | 34c5247, 93ee0a6, 35c6add: +130 / −38 |
| 8 | 23 Oct 20:01 | Flash week 2 and read the output while we test; why the arm swings | 6 | 602 / 2,012 | 2 | None |
| 9 | 23 Oct 20:14 | A script to sweep P, I and D automatically; run the sweeps | 11 | 107 / 4,631 | 3 | None (tuning tool, not submitted) |
| 10 | 23 Oct 21:09 | Barrel jack for the motor; Claude runs the tuning trials one at a time; cap the motor at 4500 | 2 | 79 / 1,064 | 2 | df25f1a: +7 / −2 |
| 11 | 23 Oct 21:22 | What else needs tuning; commit the hover-test tool and serial script | 2 | 519 / 1,116 | 2 | f9b2515: +555 / −0 |
| 12 | 23 Oct 21:25 | Plan the overshoot fix; write a handover for the next session | 2 | 44 / 1,271 | 1 | None |
| 13 | 23 Oct 21:38 | Fix the upward overshoot: try a target ramp, an integral band and feedforward | 8 | 2,212 / 4,056 | 5 | None. Rejected: target ramp and integral band. Feedforward was kept (row 17) |
| 14 | 23 Oct 22:37 | Rewiring after a cable came loose: wire colours and photo checks | 10 | 94 / 4,007 | 0 | None |
| 15 | 24 Oct 00:28 | Fan stays on with the kill switch off: find why the MOSFET failed, swap in an IRF520, retest | 15 | 102 / 5,051 | 0 | None |
| 16 | 24 Oct 02:13 | Commit; make the week 2 code ready for checkoff with the IRF520 | 6 | 82 / 1,574 | 2 | 5814315: +17 / −7 |
| 17 | 30 Oct 17:54 | Make the week 3 demo code as finished as possible | 1 | 16 / 508 | 3 | c7480e7: +349 / −56 |
| 18 | 4 Nov 19:59 | Run the teammate's week 2 build and read the IMU through the Debug Probe | 6 | 72 / 1,752 | 3 | None |
| 19 | 4 Nov 20:15 | Multimeter checks of the motor board, then the first flights with the IRF520 | 29 | 701 / 5,285 | 3 | 4098528: +46 / −30 |
| 20 | 4 Nov 21:28 | Flights after re-hanging the hinge; sweep the motor cap; reach +30° | 32 | 2,820 / 8,864 | 4 | None |
| 21 | 4 Nov 22:58 | Recalibrate the IMU and find the missing low-pass filter | 4 | 11 / 994 | 3 | 13f3b9a: +12 / −7 |
| 22 | 4 Nov 23:04 | Run the demo sequence; fix the +30° overshoot with anti-windup; "tune and test more till it's perfect"; commit | 8 | 138 / 2,273 | 7 | 6562879: +19 / −9 |
| 23 | 4 Nov 23:44 | Arm jumps when the kill switch comes back on; merge to main; which parts are AI-written | 8 | 271 / 1,971 | 1 | None. Rejected: a "no lift" stop, reverted after one test |
| Total | | | 196 | 8,317 / 67,267 | 47 | +1,202 / −151 |

Table 13. Claude Code prompts that led to code in our submission, one row per request, oldest first. Rows 1–12 are session 1, rows 13–17 session 2 and rows 18–23 session 3. The teammate's "Week 2 checkoff" commit (d92fcad, +24 / −8: IMU power-cycle, I²C on GPIO 12/13, serial prompt line endings) has no AI co-author. The report text was drafted with Claude in a later session (see Use of AI).
