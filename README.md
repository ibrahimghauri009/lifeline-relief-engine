# LIFELINE | Phase 1 | Group 42

Python project for generating and validating 50 synthetic disaster-relief cases.
The project brief defines the 20-sheet schema. Both the proposal and approach
note are two-page PDFs. The approach note also has a Markdown copy because the
first page of the brief names approach.md.

## Run from the project root

    python -m pip install -r requirements.txt
    python -m generator.generate --seed 42 --output cases.xlsx
    python -m validator.validate cases.xlsx --seed 42
    python -m validator.run_tests --workbook cases.xlsx --seed 42

See generator/README.md for the data conventions and validator/README.md
for fixture and verification details. The report shows the actual run,
including the four traps and the per-case result. These are Phase 1 validation
measurements. The proposal identifies the Phase 2 solvers and baselines.

## Before submitting

1. Create a private repository named lifeline-relief-engine.
   The name uses the roll-number style in the assignment example and the
   section letter A from DS-A.
2. Add course staff as collaborators using the class announcement:
   Rida-Zubair, aymanirshad, and mariamshaiq.
3. Each group member should review, run, and contribute to their assigned
   portion, then commit their own work with a descriptive message. Keep the
   commit history and review the entire package together.
4. Replace the placeholder in repository.txt with the private repository
   URL. Confirm that the page 2 work-division entries reflect the work
   each person actually completed before submitting the proposal.
5. Recreate the ZIP after the last changes. One group member submits it
   to Google Classroom.

## Proposal references

[1] MIT OpenCourseWare, Introduction to Algorithms, lectures on shortest paths,
dynamic programming and numerics.
https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2008/pages/lecture-notes/

[2] Princeton University, Kevin Wayne's slides for Algorithm Design by
Kleinberg and Tardos, chapters on greedy methods, graphs, divide and conquer,
dynamic programming, and intractability.
https://www.cs.princeton.edu/~wayne/kleinberg-tardos/

[3] Princeton University, Algorithms, 4th edition, substring search.
https://algs4.cs.princeton.edu/code/javadoc/edu/princeton/cs/algs4/KMP.html

[4] Princeton University, Algorithm Design, Intractability III,
Held-Karp/Bellman dynamic programming for TSP.
https://www.cs.princeton.edu/~wayne/kleinberg-tardos/pdf/IntractabilityIII.pdf
