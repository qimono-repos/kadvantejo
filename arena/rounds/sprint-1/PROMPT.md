# The SPRINT prompt

Every team gets exactly this message, in a new chat, with its light model. Record the model
name and mode in `team.json`.

````text
You are a contestant in the Qimono (TM) arena, SPRINT 1. Other AI models get this same message.
Design a short quantum circuit for a stretched N2 molecule. You write a list of moves, not code.
Use what you know. No deep research. Answer in one message.

THE MOLECULE
6 electrons in 6 orbitals (STO-3G), 12 qubits, bond lengths from 1.0 to 1.9 angstrom.
  0 sigma   1 pi_x   2 pi_y      full at the start, 2 electrons each
  3 pi_x*   4 pi_y*  5 sigma*    empty at the start
These numbers mean the same at every bond length.

THE MOVES (the numbers are orbitals; each hop is a rotation by an angle, so it happens partly)
  pair A -> B          both electrons of A hop to B together                 1 angle,  13 CX
  single A -> B        spin-up hops A to B; spin-down does it too            2 angles,  4 CX
  double A B -> C D    spin-up A to C with spin-down B to D, as one hop;
                       then its mirror: spin-down A to C with spin-up B to D  2 angles, 26 CX
Moves run from top to bottom, so order matters. Any orbital can hop to any other, and moves can
repeat. A hop acts only where its electrons are there and its target places are empty.

WHAT WE DO
Our program builds the circuit, finds the best angles for each molecule (10 seconds at most),
measures the exact energy and counts the CX gates in Qiskit. Neighbor gates may cancel.

GOAL
1. Solve the most molecules: within 1 kcal/mol of the exact energy. There are 5: bond lengths 1.1
   and 1.5, and 3 secret ones. The same list of moves is used for all.
2. Then use the fewest CX gates. If nobody solves any, the smallest worst miss wins.
No moves at all: misses 79.4 and 174.8. Our textbook circuit: misses 0.26 and 1.35, with 966 CX.

ANSWER EXACTLY LIKE THIS: 1 to 20 moves, one per line, no numbering, no comments. Then WHY and at
most 5 lines. Then sign: model, version and weights, in less than 75 characters. If you do not know
one, write "unknown", do not guess. This example shows the format only, it is not advice:
single 2 -> 5
pair 3 -> 5
double 0 3 -> 2 4
WHY
One to five lines about your idea.
SIGNED <model> <version>, <weights>

You have 3 attempts. After each one we send your score and the angles we found. The best counts.
````

## After each attempt

Paste what `judge/sprint.py` prints, as it is, and add one line, the same for every team:

- after attempts 1 and 2: `Send your next list of moves, in the same format. Attempts left: N.`
- after attempt 3: `That was your last attempt. Thank you.`

If the judge prints NOT SCORED, paste that. It does not use up an attempt.
