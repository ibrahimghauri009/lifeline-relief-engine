# LIFELINE Phase 1 | Approach note
Group 42 | DS-A | Seed 42

## 1. From story to numbers

| Case study | Story cue and generator choice |
|---|---|
| Delta Flood | Raised roads connect villages and disappear in waves. A connected backbone with a few shortcuts gives moderate road density. Flood penalties affect at least 40% of locations, at least three waves close roads, and at least 60% of crates are reserved for food or water. |
| Mountain Earthquake | A valley has few alternatives and aftershocks bring urgent calls. The generator adds few shortcuts to a chain, assigns at least half of the crates to medicine or tools, and favors priorities 7 to 10 while keeping low-priority calls. |
| Coastal Cyclone | Storm surge creates short overlapping rescue windows and noisy radio traffic. The generator adds shelters and at least three closure waves. Short windows come in overlapping clusters and the log starts with all 38 symbols in a seeded shuffle. |
| Urban Flash Flood | City traffic can reroute, calls pile up, and rare equipment is available. There are roughly four roads incident per location on average, medium and large alarm rates target 1.53 to 1.76 per tick, and at least 15% of crates are rare. |
| Landslide Corridor | A gorge follows a single highway, and a collapse can isolate communities. The graph is mostly a chain. A closure wave removes the last bridge, cutting off the remote target. |
| Outbreak Camp | Medicine and water are central, supplies spoil, and beacons repeat. At least 60% of crates are assigned to medicine or water, at least 60% expire by hour 300, and one symbol dominates a repeated beacon block. |

Tier sizes are sampled within the prescribed ranges. The generator favors modest sizes in the small tier so exhaustive checks are practical, with larger graphs and logs in later tiers. Crate weights and values use bounded draws, window rewards are varied, and capacity usually takes 20% to 55% of total weight. Matrix dimensions, sensor links, and ration values use seeded variation. The medium and large safety densities are set to 3, 4, or 5 rules per switch to guarantee the required spread.

## 2. Planted objects and claims

The tour visits each distinct site once, starts at HQ site 0, and closes with a Manhattan leg back to site 0. Its order comes from nearest neighbor with ties settled by the lower site ID. Every sensor edge touches a preselected cover node. Every safety clause includes a literal made true by a preselected switch assignment. The ration target is the sum of the preselected items.

Reports are changed by replacing characters with a symbol absent from the source. Each replacement adds one such symbol, so at least that many edits are required and the replacements achieve the bound. Log counts include overlapping matches. For small cases, the generator enumerates feasible crate and window subsets, drum partitions, site permutations and sensor subsets. The validator computes all six optima again with separate methods.

---

## 3. The traps

| Case | Construction and check |
|---|---|
| 42-46 | Sort weight, value, expiry and serial independently while keeping crate IDs in order. Already ordered fields stress sort implementations with a poor pivot policy. V8 found four monotone fields. |
| 42-47 | A 1 kg crate looks best per kg and blocks the 20 kg crate that would fill the truck. The other crates have low density. V8 measured 22 for greedy and 100 for the optimum. |
| 42-48 | Extend a long road chain, then give target 1 an expensive direct road and a cheap two-road route. V8 found a point 1,653 roads from HQ and costs of 66 for the fewest-road route versus 12 for the cheapest route. |
| 42-49 | Fill about 94% of the log with the same one-symbol block. Four phrases extend a matching prefix by an absent final symbol, so a naive scan often compares almost the entire pattern. V8 found all six prefixes met the threshold. |

The validator also checked all six story signatures, the small-case counterexamples, and the spread of safety-rule densities. The run found 13 small cases where greedy cargo lost and 11 where fewest roads cost more. The medium and large safety density groups contained 6 low, 12 middle, and 8 high cases.

## 4. What will be hard

| Case study | Two difficult relief decisions and why |
|---|---|
| Delta Flood | **Routes:** closures and destination penalties change which detour is cheapest. **Cargo:** truck capacity forces trade-offs among many food and water crates. |
| Mountain Earthquake | **Routes:** few alternative roads make a closure more disruptive. **Alarm queue:** many high-priority alarms arrive close together and compete for service. |
| Coastal Cyclone | **Scheduling:** short overlapping windows force a choice between count and reward. **Radio search:** many symbols and longer logs raise the cost of checking every position. |
| Urban Flash Flood | **Cable planning:** denser road networks give more candidate edges. **Alarm queue:** arrivals above one per tick leave a growing backlog. |
| Landslide Corridor | **Routes:** removing a bridge can make a target unreachable. **Cable planning:** the cable tree must cover the remaining HQ component after closures. |
| Outbreak Camp | **Cargo:** a tight capacity limits how much medicine and water can be loaded. **Radio compression:** strong symbol imbalance calls for variable-length prefix codes. |
