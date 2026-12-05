# Lab 2 report in plain words (study sheet for the quiz)

Short, everyday versions of the technical points in the report.

- **Frame budget.** The monitor shows a new picture about 60 times a second, so
  every ball has to be moved and drawn in about 16.7 ms, like finishing a whole
  worksheet before the bell. Our board measured 16.77 ms between pictures.
- **Why 21,700 balls.** Each ball needs 20 bytes of memory (its position, speed
  and last peg). 21,700 balls plus the two screen pictures fill the Pico's
  512 KB. It's also almost exactly the most the chip can move in one frame.
- **Two colors.** Storing each pixel as 1 on/off bit instead of 4 bits made each
  screen picture 4 times smaller, which freed room for about 11,500 more balls.
- **Double buffering.** Two whiteboards: the monitor shows one while we draw on
  the other, then they swap, so you never see a half-drawn picture.
- **Fixed point.** Store 1.5 pixels as 1.5 x 32768 = 49152, a whole number,
  like counting money in cents so you never need decimals.
- **Alpha max plus beta min.** A quick guess at a distance without a square
  root: 0.96 x (the bigger side) + 0.40 x (the smaller side). It's within 4%.
- **Only checking nearby pegs.** A ball can only touch the 1 or 2 rows it is
  between, and in each row only the closest peg, so we check 2-3 pegs, not 136.
- **Two cores.** Two workers split the balls in half. Core 0 says "go" through
  a mailbox (the FIFO), both work, and core 1 says "done".
- **Spinlock.** A "talking stick": only the core holding it may change the
  histogram, so two cores can't both add to the same bin and lose a count.
- **DMA sound.** A conveyor belt that carries the sound samples to the speaker
  chip by itself, so the processor doesn't stop to do it.
- **Why the thunk is probably silent with lots of balls.** At full load a ball
  hits a new peg about 74,000 times a second, but the speaker chip only plays
  52,643 samples a second, so the sound restarts before it gets anywhere.
  Fix: only start a new thunk when the last one finished.
- **Encoder.** Two switches inside the knob click in a set order. When A
  switches, B tells you which way the knob turned (doorbell = interrupt).
- **Bounciness 0.20.** At 0.20 a ball slows down enough at each peg to land on
  exactly one peg in the next row, like the ideal 50/50 board, so the histogram
  matches the ideal bell curve (mean 8, spread 2 bins). At 0.5 balls skip rows
  and reach the walls.
- **Q3 answer.** Each row moves the ball half a bin left or right (50/50).
  Average move 0, spread per row 1/4. 16 rows: average 8 (the middle),
  variance 16 x 1/4 = 4, so standard deviation 2 bins = 76 pixels.
- **Q1 answer.** Finite variance holds (balls can't leave the board). Identical
  and independent don't (each bounce depends on the last one, and balls speed
  up). It's still nearly a bell curve because of stronger versions of the CLT
  (Lindeberg-Feller for different distributions, mixing CLTs for steps that
  depend on each other a little).
