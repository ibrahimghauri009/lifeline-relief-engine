"""Builds report.pdf from the results folder.

Run from the project root after the experiments:
    python docs/build_report.py

Needs reportlab (pip install reportlab). Only used to lay out the report;
every number in it is read from results/ or quoted from prediction_log.md.
"""

import csv
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"

for name, file in (("Body", "DejaVuSans.ttf"), ("Bold", "DejaVuSans-Bold.ttf")):
    for folder in ("/usr/share/fonts/truetype/dejavu", "C:/Windows/Fonts", "/Library/Fonts"):
        path = Path(folder) / file
        if path.exists():
            pdfmetrics.registerFont(TTFont(name, str(path)))
            break
FONT = "Body" if "Body" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
BOLD = "Bold" if "Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"

INK = colors.HexColor("#191919")
MUTED = colors.HexColor("#666666")
RULE = colors.HexColor("#d9d9d9")
HEAD = colors.HexColor("#1f3b57")

body = ParagraphStyle("body", fontName=FONT, fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=6, alignment=TA_LEFT)
small = ParagraphStyle("small", parent=body, fontSize=8, leading=10.5, textColor=MUTED)
cell = ParagraphStyle("cell", parent=body, fontSize=7.6, leading=9.6, spaceAfter=0)
cellb = ParagraphStyle("cellb", parent=cell, fontName=BOLD)
h1 = ParagraphStyle("h1", parent=body, fontName=BOLD, fontSize=13, leading=17, spaceBefore=10, spaceAfter=6, textColor=HEAD)
h2 = ParagraphStyle("h2", parent=body, fontName=BOLD, fontSize=10.5, leading=14, spaceBefore=6, spaceAfter=4, textColor=HEAD)
title = ParagraphStyle("title", parent=body, fontName=BOLD, fontSize=20, leading=25, spaceAfter=4, textColor=HEAD)


def P(text, style=body):
    return Paragraph(text, style)


def table(rows, widths, header=True):
    data = [[P(str(c), cellb if (header and i == 0) else cell) for c in row] for i, row in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LINEBELOW", (0, 0), (-1, 0), 0.8, HEAD),
             ("LINEBELOW", (0, 1), (-1, -1), 0.3, RULE),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
             ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    t.setStyle(TableStyle(style))
    return t


def figure(name, caption, width=17.0):
    path = RES / "plots" / name
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    return KeepTogether([Image(str(path), width=width * cm, height=width * cm * h / w), P(caption, small), Spacer(1, 6)])


def read(name):
    return list(csv.DictReader(open(RES / name)))


def slopes():
    return {(r["experiment"], r["algorithm"]): r for r in read("slopes.csv")}


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(2 * cm, 1.2 * cm, "LIFELINE Phase 2 | Group 42 | DS-A")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    s = slopes()
    story = []
    story += [P("LIFELINE", title),
              P("Algorithmic Relief-Command Engine | Phase 2 final report", h2),
              P("Design and Analysis of Algorithms, FAST-NUCES Islamabad | Group 42, section DS-A, seed 42", small),
              P("Ibrahim Ghauri, Ali Haroon, Measam", small),
              Spacer(1, 8)]

    story += [P("1. What we built", h1),
              P("Phase 1 gave us 50 synthetic disaster cases in <i>cases.xlsx</i>, made by our own generator and checked by "
                "our own validator. In Phase 2 we wrote the engine that answers them. It has four layers: a <b>data loader</b> "
                "that turns the 20 sheets into one object per case; a <b>validation layer</b> that reruns the Phase 1 checks "
                "and guards every case before it is solved; nine <b>decision modules</b> (A to I), each with a primary "
                "algorithm and a baseline; and a <b>campaign coordinator</b> that plays every case day by day."),
              P("The coordinator treats day 0 as the morning before any closure. On day d the roads of waves 1 to d are "
                "closed. Each day it loads the truck (A) with the crates still fresh at hour 24·d, routes from HQ to the "
                "three targets on that day's map (B), and lays cable over the part of the network still reachable from "
                "HQ (F). The other questions (C, D, E, G, H, I) are answered once per case. All 50 cases run in about "
                "20 seconds on one machine."),
              P("Everything that does real algorithmic work is our own code: the binary heap, union-find, the merge "
                "sort inside Kruskal, big-number multiplication and every solver. openpyxl only reads the workbook, "
                "matplotlib only draws plots, and Python's built-in big integers are only used in tests to check our "
                "multiplication.")]

    story += [P("2. Problems and algorithms", h1),
              P("Variables follow the proposal: n items, m clauses or pattern length, V locations, E roads, W capacity, "
                "R ration target, L drum length, d digits."),
              table([["Module", "Decision", "Primary (time)", "Baseline (time)"],
                     ["A Relief inventory", "Crates of total weight ≤ W with maximum value (0/1 knapsack)", "DP over capacities, O(nW)", "Greedy by value per kg, O(n log n)"],
                     ["B Route planning", "Cheapest route and cost, reachable set, fewest-roads route on today's map", "Dijkstra (own heap) O((V+E) log V); BFS O(V+E)", "Bellman-Ford O(VE); frontier scans O(VE)"],
                     ["C Rescue scheduling", "Compatible windows (touching allowed) with most windows or most value", "Earliest finish O(n log n); weighted-interval DP O(n log n)", "Brute force O(n·2ⁿ); earliest finish for value"],
                     ["D Emergency queue", "One alarm per tick, most urgent present, then drain", "Ten FIFO buckets O(n+T)", "Binary heap O(n log n+T)"],
                     ["E Radio logs", "All phrase positions; edit distance with script; minimum prefix-free code", "KMP O(N+m); edit DP O(ab); Huffman O(N+s log s)", "Naive scan O(Nm); grid Dijkstra; fixed 6-bit code"],
                     ["F Network planning", "Minimum-cable tree over the HQ component", "Kruskal + union-find O(E log E)", "Dense Prim O(V²)"],
                     ["G Chains and cuts", "Fewest scalar multiplications; best drum price", "Interval DP O(n³); rod DP O(L²)", "Cheapest-pair greedy; price-per-metre greedy"],
                     ["H Hard planning", "3-SAT; subset sum; shortest closed tour; vertex cover ≤ k", "DPLL; DP O(nR); Held-Karp O(n²2ⁿ) to 16 sites, else NN + 2-opt with MST bound; bounded search O(2ᵏ(V+E))", "Enumeration O(m2ᵛ); meet in the middle; nearest neighbour; subsets by size"],
                     ["I Sites and checksums", "Closest pair; product of two long numbers from the serials", "Divide and conquer O(n log n); Karatsuba O(d^1.585)", "All pairs O(n²); schoolbook O(d²)"]],
                    [2.6, 4.9, 5.2, 4.3]),
              Spacer(1, 4),
              P("For I we had to choose how to build the two numbers. In crate order, the first half of the serials joined "
                "together form X and the second half form Y. Each serial has 8 digits, so the largest case multiplies two "
                "6,384-digit numbers.", small)]

    story += [P("3. Is it correct? Testing", h1),
              P("We have 218 automated tests (<i>python -m pytest tests</i>), in four groups:"),
              table([["Kind", "Count", "What it checks"],
                     ["Unit", "29", "Each algorithm on hand-worked inputs (textbook knapsack, KITTEN to SITTING, CLRS matrix chain, a triangle with no 1-node cover, a disconnected map), plus random cross-checks between primary and baseline."],
                     ["Reference", "148", "Our answers against values we did not compute here: the six tier-S claims, all 300 pattern counts, every edit bound, every planted ration set, assignment and cover, and the behaviour each trap was built to cause."],
                     ["Integration", "9", "The full engine: one day per wave, things only get worse as roads close, the landslide cuts off a target, the cable tree spans exactly the reachable part, and the command line writes the results."],
                     ["Fault injection", "32", "The 12 broken Phase 1 workbooks are rejected and the 2 valid ones accepted; 13 kinds of corrupted case (negative penalty, road to nowhere, road closed twice, bad radio symbol, ticks going backwards, priority 11 and more) are each caught with a message that names the problem; modules refuse unsafe inputs; the cover search stops at its budget."]],
                    [2.6, 1.3, 13.1]),
              Spacer(1, 4),
              P("The tests found one real bug while we were building. The sensor-cover search could apply its two reduction "
                "rules back to back and return one node more than allowed (a triangle with k = 1 came back with 2 nodes). "
                "We now check the budget before accepting a result, and the unit test stays in the suite.")]

    story += [P("4. How we measured", h1),
              P("We wrote all 21 predictions in <i>prediction_log.md</i> before running any timing (both parts of the log reached "
                "the repository in one commit, so the history does not show that order). Then "
                "<i>experiments/run_experiments.py</i> ran each primary and baseline on the same inputs: the 50 cases, plus "
                "prefixes of the 1,597 crates of case 42-46 for A and seeded random site sets (1,000 to 8,000 points) for I. "
                "Time is the median of up to five runs with <i>time.perf_counter</i>. Peak memory is measured in a separate run "
                "with <i>tracemalloc</i>. Growth is the least-squares slope of log(time) against log(size), ignoring points "
                "under 0.05 ms where the timer is mostly noise. Slope 1 means linear, 2 quadratic. Exponential baselines are "
                "only run on small inputs (for example, windows up to 22 and switches up to 15)."),
              P("Every figure plots both axes on a log scale. Dots are measurements; lines are the fitted slopes. Figures 1 to "
                "17 are in <i>results/plots</i>; the eight most important are below.", small)]

    story.append(PageBreak())
    story += [P("5. Results", h1),
              figure("01_A_knapsack.png", "Figure 1. Knapsack DP against greedy on growing prefixes of case 42-46 (capacity 40% of the "
                     "weight). The DP grows with slope 2.71 and is 540 times slower at 1,597 crates (0.65 s against 1.2 ms), but it "
                     "is always optimal; greedy was not optimal in 33 of 50 cases."),
              figure("02_B_cheapest.png", "Figure 2. Cheapest route on the day-0 map. In natural edge order Bellman-Ford keeps up with "
                     "Dijkstra, because our locations are numbered outward from HQ and one pass relaxes the whole chain. With the "
                     "same edges shuffled it is 232 times slower on the 1,650-road chain of trap 42-48.")]
    story += [figure("03_B_fewest.png", "Figure 3. Fewest roads: BFS stays linear; frontier scans need one full edge pass per level and are "
                     "481 times slower on 42-48, which has about 1,650 levels."),
              figure("06_E_search.png", "Figure 4. Phrase search. On ordinary logs naive scanning is almost as fast as KMP because it stops "
                     "at the first mismatch. On the near-miss trap 42-49 it re-reads most of each phrase and is 6.7 times slower. "
                     "Memory jumps on logs with many matches because the answer lists are counted.")]
    story += [figure("10_G_chain.png", "Figure 5. Matrix chain. The DP is cubic (slope 2.74) and takes 113 ms at 181 matrices; the greedy "
                     "is quadratic but its bracketings cost 2.7 times the optimum in the median and 21.9 times in the worst case."),
              figure("14_H_tour.png", "Figure 6. Tours. Held-Karp is exact but explodes (0.42 s and 19 MB at 16 sites). Above 16 sites we use "
                     "nearest neighbour plus 2-opt, which shortens the tour by 11% to 16% and ends within 1.26 times the MST lower bound.")]
    story += [figure("17_I_multiply.png", "Figure 7. Long multiplication. Karatsuba grows with slope 1.68 against 2.10 for schoolbook. Below "
                     "128 digits both run the same schoolbook code; Karatsuba pulls ahead from about 500 digits and is 5.2 times faster "
                     "at 6,384 digits."),
              figure("18_quality.png", "Figure 8. How far each cheap baseline is from the best answer, one dot per case. The worst cases are "
                     "greedy cargo on 42-47 (0.22), earliest finish for value (0.37), greedy matrix bracketing (21.9) and the "
                     "fewest-roads route on 42-48 (6.6 times the cheapest cost).", width=15.5)]

    story += [P("Growth and speed at a glance", h2)]
    pick = [("A_knapsack", "knapsack DP", "greedy by value/kg"), ("B_cheapest", "Dijkstra (own heap)", "Bellman-Ford, edges shuffled"),
            ("B_fewest", "BFS", "frontier scans"), ("C_windows", "weighted DP (value)", "brute force (count + value)"),
            ("D_alarms", "bucket queue", "binary heap"), ("E_search", "KMP", "naive scan"),
            ("E_edit", "edit-distance DP + script", "grid Dijkstra"), ("F_cable", "Kruskal (own union-find)", "dense Prim"),
            ("G_chain", "interval DP", "cheapest-pair greedy"), ("G_rod", "rod-cutting DP", "best price-per-metre greedy"),
            ("H_sat", "DPLL", "enumerate all 2^v"), ("H_rations", "subset-sum DP", "meet in the middle"),
            ("H_tour", "Held-Karp (exact)", "nearest neighbour"), ("H_cover", "bounded search (k from case)", "all subsets by size"),
            ("I_closest", "divide and conquer", "all pairs"), ("I_multiply", "Karatsuba", "schoolbook")]
    rows = [["Comparison", "Primary", "slope", "ms at largest", "Baseline", "slope", "ms at largest"]]
    for exp, a, b in pick:
        pa, pb = s[(exp, a)], s[(exp, b)]
        rows.append([exp, a, pa["fitted_slope"], f"{float(pa['time_at_largest_ms']):.3g} (n={pa['largest_size']})",
                     b, pb["fitted_slope"], f"{float(pb['time_at_largest_ms']):.3g} (n={pb['largest_size']})"])
    story += [table(rows, [2.3, 3.4, 1.1, 2.5, 3.6, 1.1, 2.5]),
              P("Slopes for exponential methods (brute force, enumeration, Held-Karp) are only fitted over the small sizes "
                "where they were run, so they mostly show that the curve is very steep. Full tables are in "
                "results/comparison_tables.md.", small)]

    story += [P("6. Predictions against measurements", h1),
              P("Of 21 predictions, 11 held, 9 held in direction but not in size, and 1 was wrong. Each gap is explained in "
                "<i>prediction_log.md</i>. The three lessons:"),
              P("<b>Python's constant factors are large.</b> Wherever the better algorithm does more bookkeeping (KMP, divide "
                "and conquer, Karatsuba, the rations DP) it loses on small inputs and only wins above a few hundred elements. "
                "Meet in the middle beat the subset-sum DP below about 24 items; all pairs beat divide and conquer up to 15 sites."),
              P("<b>Worst-case bounds are about the worst case.</b> We predicted Bellman-Ford would be about 40 times slower "
                "than Dijkstra on 42-48. It was not, because our generator numbers locations outward from HQ, so one pass "
                "in natural order does most of the work. We only saw the predicted behaviour after shuffling the edges. Grid "
                "Dijkstra for edit distance was also faster than expected: the reports differ by a few replacements, so the "
                "search stays near the diagonal."),
              P("<b>Greedy is usually close and sometimes terrible.</b> The medians of the greedy baselines sit near 1, "
                "but the worst cases are 0.22 (cargo), 0.37 (window value) and 21.9 (matrix chain). For a relief operation "
                "the worst case is the one that matters, which is why the deployed choices are exact.")]

    story += [P("7. What the campaign shows", h1),
              P("Case 42-04 (Landslide Corridor) shows the engine doing its job across days:"),
              table([["Day", "Roads closed", "Reachable", "Cable cost", "Target 1", "Target 3", "Target 10"],
                     ["0", "0", "11", "413", "12", "19", "137"],
                     ["1", "2", "8", "373", "12", "19", "cut off"],
                     ["2", "4", "3", "129", "64", "cut off", "cut off"],
                     ["5", "7", "2", "91", "cut off", "cut off", "cut off"]],
                    [1.2, 2.2, 2.0, 2.0, 2.8, 2.8, 2.8]),
              Spacer(1, 4),
              P("Each wave shrinks the part of the valley HQ can reach. On day 2 the cheap road to target 1 is gone and the "
                "detour costs 64 instead of 12. By the last day every target is cut off, and the cable plan only spans the "
                "two locations still linked to HQ. On trap 42-48 one wave cuts the network from 1,655 reachable locations to 23 "
                "while the two near targets keep their routes. The full day-by-day table for all 50 cases is "
                "results/campaign_summary.csv, and complete answers for five cases are in results/sample_outputs.")]

    story += [P("8. Recommendations", h1),
              table([["Problem", "Deploy", "Switch only if"],
                     ["A", "Knapsack DP", "Capacity reaches hundreds of thousands; then greedy, knowing it can lose 78%"],
                     ["B", "Dijkstra for cost, BFS for reachability and fewest roads", "Never use fewest roads as the cost route (5.5 times dearer on 42-48)"],
                     ["C", "Earliest finish for count, weighted DP for value", "Never use earliest finish for value"],
                     ["D", "Ten-bucket queue", "Priorities become unbounded; then the heap"],
                     ["E", "KMP, edit DP with script, Huffman", "None at our sizes"],
                     ["F", "Kruskal", "The network becomes nearly complete; then dense Prim"],
                     ["G", "Chain DP and rod DP", "Drums of tens of thousands of metres; greedy was within 0.3%"],
                     ["H", "DPLL; subset-sum DP; Held-Karp to 16 sites then 2-opt with lower bound; bounded cover search", "Fewer than about 24 ration items, where meet in the middle is quicker"],
                     ["I", "Divide and conquer above about 15 sites; Karatsuba above a few hundred digits", "Inputs are tiny; then the simple method is faster"]],
                    [1.6, 8.0, 7.4])]

    story += [P("9. Known limitations", h1),
              P("Large tours (over 16 sites) are good but not proven optimal; we always print the lower bound next to them. "
                "The cover search has a budget of 2 million search nodes and reports when it gives up (it never needed to). "
                "The day model and the checksum numbers are our readings of an open brief. Times come from one machine in "
                "pure Python, so only slopes and winners should be compared across machines. tracemalloc counts Python "
                "allocations, including answer lists, and not interpreter overhead.")]

    story += [P("10. Work, tools and sources", h1),
              P("Phase 1 work is recorded in proposal.pdf. In Phase 2 all three members decided the design together and "
                "reviewed and ran the results. The code and documents were written with Claude (Anthropic) under our "
                "direction, and every number in this report comes from running the code in the repository. Commits are "
                "shared: Ali Haroon pushed the base and the modules, Ibrahim Ghauri the coordinator, tests and prediction "
                "log, and Measam the experiments, results, README and report."),
              P("Sources: Cormen, Leiserson, Rivest and Stein, <i>Introduction to Algorithms</i> (3rd ed.); Kleinberg and "
                "Tardos, <i>Algorithm Design</i>, with Kevin Wayne's Princeton slides; Knuth, Morris and Pratt (1977); Held "
                "and Karp (1962); Davis, Logemann and Loveland (1962); Karatsuba and Ofman (1962); MIT OpenCourseWare 6.006. "
                "Full references are in README.md.", small)]

    doc = SimpleDocTemplate(str(ROOT / "report.pdf"), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title="LIFELINE Phase 2 report | Group 42", author="Group 42, DS-A")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    build()
