# Guide: exams, homework and lecture notes

## Exam

`exam` template (`exam` class + `meowtex-exam`). Solutions are written next
to each question and only appear in the answer key.

### Before writing

What defines the exam is the number of questions, the total points, the
duration and the question types (multiple choice, true/false, short answer,
problems with parts, code). If the request leaves some of them open, choose
values that fit the level and the duration, and say which ones you chose when
you deliver. Always make the answer key.

### Question types

```latex
\question[2] Multiple-choice question.
\begin{choices}
  \choice Wrong
  \CorrectChoice Right
\end{choices}

\question[1] The capital of France is \fillin[Paris][3cm].

\question Problem with parts.
\begin{parts}
  \part[2] First part.
  \begin{solutionorlines}[3cm]
    Full solution, with the steps.
  \end{solutionorlines}
\end{parts}
```

- Points are whole or half: `\question[1.5]` (also `[0.5]`, `[1,5]`). Other
  decimals stop the build: scale the exam instead (10 points → 100).
- Give points to a question or to its parts, never both: they are added up.
- `\bonusquestion[1]`: extra points, shown apart in `\scoretable`.
- Short options on one line: `oneparchoices` (or `oneparcheckboxes`).
- Several right answers: `checkboxes` instead of `choices`.
- `solutionorlines[height]`: lines to answer on (student) or the solution
  (teacher). `solution[height]` leaves blank space; `solutionorbox`, a box.
- The space left must be realistic for the expected answer.

### Header

`\studentfields` prints name, ID and group. Other fields:
`\studentfields[name, Student number, group, date]` (known keys are
translated, anything else is printed as written). `\scoretable` adds the
grading table and wraps it when there are many questions.

### Quality

- Options of similar length; the right one not always in the same position.
- Plausible distractors (typical mistakes), never absurd ones.
- One concept per question; wording without ambiguity or double negatives.
- Points in proportion to the time each question takes.

### Compile both versions

```bash
python3 <skill>/scripts/compile.py exam/main.tex --name exam
python3 <skill>/scripts/compile.py exam/main.tex --define solutions --name exam-solutions
```

Run `review.py` first: it reports points counted twice and choices with no
`\CorrectChoice`. Check in the header that the total matches what was asked
for and that the answer key shows "SOLUTIONS" and every answer.

## Homework

`homework` template: `\compactheader` with title, course, author and date;
exercises with `exercise` and `solution` (numbered 1, 2, 3). Copy the
statement as it is and write the solution with the steps you would expect
from a student.

## Lecture notes

`notes` template (`marginnotes` option): wide margin for `\margintext{…}`
with short clarifications. Alternate definitions, examples, diagrams and
`note[Summary]` boxes at the end of each topic.
