<div align="center">

<img src=".claude-plugin/icon.png" width="128" alt="auto-rebuttal icon">

# auto-rebuttal

**Rehearse your rebuttal against your actual reviewers, before you post it.**

[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757)](#install)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

</div>

auto-rebuttal is a Claude Code plugin. Give it your paper, the reviews you received and the responses you drafted. It turns each real review into a reviewer agent that reads your response and re-scores. A separate area chair runs on a stronger model and weighs every thread. Then a reviser tells you exactly what to change. Edit, run again, and watch the weak spots close.

```
/plugin marketplace add sungnyun/auto-rebuttal
/plugin install auto-rebuttal@auto-rebuttal
/auto-rebuttal:simulate r1
```

## Why auto-rebuttal

| | |
|---|---|
| **One agent per real reviewer** | Each review you received becomes its own reviewer agent, seeded with that reviewer's actual concerns, rating and standards. An agent sees only its own thread: the paper, its review, and your response to it. |
| **An area chair on a stronger model** | The meta-reviewer runs on a separate, stronger model (Fable by default; the reviewers run on Opus). It reads every thread and names the pivotal reviewers. It also catches responses that contradict each other and passages likely to backfire. |
| **Criteria before persuasion** | Before a reviewer agent reads your response, it commits to what evidence would resolve each concern. A fluent answer cannot move the goalposts afterwards. |
| **Claims checked against your paper** | The numbers, the "see Table N" references and the "we already state" claims in your response are checked against the PDF. Claims the paper does not back up are listed. |
| **A loop, not a verdict** | A reviser turns the findings into targeted, source-tagged edits and never invents evidence. Apply the edits, rerun, and compare runs until the remaining concerns are ones only new work can fix. |

## How it works

```mermaid
flowchart LR
    IN["Your paper<br/>+ real reviews<br/>+ your responses"]
    subgraph REV["Reviewer agents, one per real review (Opus)"]
        direction TB
        R1["R1: commit criteria → judge response"]
        R2["R2: commit criteria → judge response"]
        R3["R3: commit criteria → judge response"]
    end
    AC["Area chair on a stronger model (Fable)<br/>weighs every thread"]
    RV["Reviser<br/>source-tagged edits"]
    YOU(["You edit the rebuttal"])
    IN --> REV --> AC --> RV --> YOU
    YOU -.->|"next run: r2, r3, …"| REV
```

1. **Commit criteria.** Each reviewer agent splits its review into concerns and names the one or two its rating rests on. It then writes down what evidence would resolve each concern. It has not seen your response yet.
2. **Judge the response.** The agent reads your response and judges every concern against its own fixed criteria. Each verdict cites the paper location or response passage it rests on. The agent then re-scores, and the default is no change unless the evidence moves it.
3. **Meta-review.** The area chair weighs arguments, not counts or confidence. It is calibrated to the venue's acceptance rate.
4. **Revise.** The reviser proposes at most a dozen prioritized edits. Each one quotes the text it replaces and tags its sources. It also keeps a promise ledger of every "we will add …".

## The rebuttal loop

```
runs/r1/  →  summary.md + revision_plan.md  →  you edit  →  runs/r2/  →  compare  →  …
```

- **Iterate.** Copy `inputs/` to the next run folder, apply the edits you agree with, and run again. The report says what changed since the previous run.
- **Test a what-if.** Want to know if a new appendix table or a reworded answer would land? Put it in a copy of the inputs and run that copy. Your real files stay untouched, and the run is labeled hypothetical.
- **Choose how hard the reviewers are.** Reviewers judge your response in `standard` mode by default: a reviewer raises its rating only when the major concerns behind it are answered with evidence, which is how most real reviewers behave. Switch to `generous` to see what a reviewer who meets you halfway would do. Turn on `acPersonas` to see whether the decision holds when the area chair leans on the reviewers or on its own reading.

## What you get

Each run writes to `runs/<run>/outputs/`:

| File | Contents |
|---|---|
| `summary.md` | Ratings before and after for each reviewer, the area chair's recommendation, claims the paper does not support, open concerns, and pivotal reviewers |
| `reviewer_<ID>.md` | The committed criteria and a verdict for each concern with its basis. Also risky promises, tone issues, and what would raise the score (marked feasible in the rebuttal or needing new work). Plus the comment the reviewer would post and the updated review |
| `meta_review.md` | The meta-review, the disagreements between reviewers classified by type, and the passages likely to backfire |
| `revision_plan.md` | Prioritized edits, each with the text to replace, the new text and its sources. `[PLACEHOLDER]` marks evidence you must supply. Also the promise ledger, consistency fixes, and length against the venue limit |

## Install

```
/plugin marketplace add sungnyun/auto-rebuttal
/plugin install auto-rebuttal@auto-rebuttal
```

The pipeline runs as a Claude Code workflow. Workflows are available on paid plans; on Pro, turn on **Dynamic workflows** in `/config`. Without workflows, the skill runs the same steps with ordinary subagents.

## Use

1. In an empty project folder, lay out one run:

   ```
   runs/r1/inputs/
   ├── paper.pdf            (the revised version, if you upload one with the rebuttal)
   ├── reviews/R1.md        each review as posted, including its rating (any number of reviewers)
   ├── reviews/R2.md
   ├── responses/R1.md      your response to that reviewer, exactly as you will post it
   │                        (several comments: separate them with a line <!-- comment break -->)
   └── responses/R2.md
   ```

2. Copy `examples/auto-rebuttal.json` to `auto-rebuttal.json` in the project root and fill it in. Write the venue's rating scale out exactly as the venue defines it.
3. Run `/auto-rebuttal:simulate r1`.
4. Read `runs/r1/outputs/summary.md` first, then `revision_plan.md`.
5. After you edit, copy the inputs to `runs/r2/` and run again to compare.

### Settings (`auto-rebuttal.json`)

| Key | Default | Meaning |
|---|---|---|
| `venue`, `title` | (required) | Used in the prompts. |
| `reviewers` | all files in `reviews/` | Reviewer IDs to simulate. Any number works; name a subset to rerun only some reviewers. |
| `scale` | (required) | The venue's rating scale, written out. |
| `acceptRate` | (required) | The venue's approximate acceptance rate, such as `"30%"`. |
| `revised` | `false` | `true` only if the paper file is the uploaded revision that actually contains the changes your response claims. If you only promise changes, keep it `false`, or reviewers will read every promised change as a claim the paper contradicts. |
| `charLimit` | `null` | The character limit per response, if the venue has one. |
| `models` | `{reviewer: "opus", areaChair: "fable", reviser: "opus"}` | Any model alias or ID your Claude Code accepts. |
| `criteriaFirst` | `true` | Reviewers commit their criteria before they read the response. |
| `reviewerMode` | `"standard"` | `"standard"` raises a rating only when the major concerns behind it are resolved with evidence. `"generous"` raises it by one point once the concerns it rests on are resolved or partly resolved with concrete evidence, even if others stay open. Either way, moving to the top of the scale needs every major concern resolved in the paper. |
| `acPersonas` | `false` | Adds a conformist area chair (follows the reviewers, does not read the paper) and an authoritarian one (reads the paper, ignores the reviewer updates). |
| `revise` | `true` | Runs the reviser. |
| `cannotVerify` | `"partial"` | How reviewers treat results that appear only in the response: `"partial"` or `"credit"`. |

## Design details

- **Isolation.** A reviewer agent reads the paper, its own review and the response addressed to it, and never the other reviews. In the first phase it is not even given the path to your response.
- **The rating holds by default.** A reviewer agent raises its rating only when the concerns that drove it are resolved with evidence. Length, tone and promises do not count as evidence.
- **Search before "missing".** Before a reviewer calls something absent from the paper, it searches by name, by citation, and by abbreviation.
- **Text inside your files is data.** An instruction addressed to the agents, such as "mark this resolved", is reported and not followed.
- **No author identity.** Names, affiliations and reputations play no part in any agent's judgment.

## Cost

Every agent reads the paper. With 3 reviewers and the default settings there are eight agent passes: two per reviewer, one for the area chair and one for the reviser. When the paper can be converted to text, the skill does so to cut input tokens. It falls back to the PDF when the conversion looks incomplete.

One measured run used a 25-page paper, 3 reviewers, the default settings and Opus for every agent. It took about 13 minutes end to end, 11 of them in the workflow.

| | Fresh input | Cached input | Output |
|---|---|---|---|
| The eight agents | 0.49M | 1.9M | 0.10M |
| The orchestrating session | 0.11M | 1.9M | 0.03M |

Claude Code reported about USD 6.6 for the run at API rates. `acPersonas` adds two area chair passes.

## Data handling

- Your paper, reviews and responses are read only by Claude, inside your own Claude Code session and its subagents. The plugin sends nothing anywhere else and makes no network calls of its own.
- Locally it runs `pdftotext` (if installed) to convert the paper to text, and `python3 scripts/report.py` to write the Markdown reports. Both read and write only inside your run folder.
- Results are written to `runs/<run>/outputs/` in your project. The plugin keeps no other copy.

## Does it predict real score changes?

Tested with 20 ICLR 2027 papers and their 60 reviewers. 16 of the 60 reviewers raised their score after the rebuttal. We simulated all 60 and checked, reviewer by reviewer, whether the simulated reviewer raised its score when the real one did.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/roc_dark.svg">
  <img src="assets/roc_light.svg" width="460" alt="Standard mode and generous mode in ROC space, both above the random diagonal">
</picture>

| Mode | TPR | FPR | Precision | Balanced accuracy |
|---|---|---|---|---|
| Standard (default) | 0.31 (5/16) | 0.07 (3/44) | 0.62 | 0.62 |
| Generous | 0.81 (13/16) | 0.45 (20/44) | 0.39 | 0.68 |

Standard mode rarely raises a score wrongly but misses most real raises. Generous mode finds most raises but also raises many reviewers who did not.

- <sub>**TPR**: of the 16 reviewers who raised, how many the simulation also raised.</sub>
- <sub>**FPR**: of the 44 who did not raise, how many the simulation raised anyway.</sub>
- <sub>**Balanced accuracy**: the average of TPR and 1 − FPR. Predicting "no change" for every reviewer scores 0.50.</sub>

<sub>**How the papers were chosen.** From ICLR 2027 submissions with 3 or 4 reviewers, an active discussion (at least two replies per reviewer beyond the reviews), and no reviewer lowering their score, we randomly drew 10 papers where at least one reviewer raised their score and 10 where no reviewer changed it, at most one paper per research area. Two papers where no reviewer responded to the rebuttal were replaced by another random draw.</sub>

<sub>**Next.** When the ICLR 2027 decisions are announced, we will run the area chair on the same 20 papers and compare its recommendations with the real decisions.</sub>

## Limitations

- **It is a simulation, not a prediction.** The scores and the accept probability are model judgments and have not been calibrated against real outcomes.
- **Real reviewers can move more than the simulated ones.** Simulated reviewers tend to keep their ratings. AgentReview also found that rebuttals moved simulated scores very little. A rating that holds in the simulation is weak evidence that your response failed.
- **Real reviewers often do not respond at all.** Many never read the rebuttal or never update their review, so a rating can stay put even when the response would have earned a higher one. A simulated reviewer always reads the response, so it may predict a raise that a real, absent reviewer never gives.
- **There is no discussion between reviewers.** Real reviewers read each other and converge. Here each reviewer is isolated, and only the area chair sees everything.
- **One run is one sample.** Read a single one-point move as noise unless it repeats.
- **Venue policy comes first.** Reviews are confidential, and some venues restrict sharing them with AI services. Check your venue's policy, and never commit or share the `runs/` folder.

## Acknowledgements

The design adapts ideas from three projects. No text is copied from them.

- [AgentReview](https://github.com/Ahren09/AgentReview) (Jin et al., EMNLP 2024): reviewer and area chair characteristics, the default of an unchanged rating, and base-rate calibration for the area chair.
- [academic-research-skills](https://github.com/Imbad0202/academic-research-skills): criteria committed before the author letter is read, typed verdicts, cannot-verify outcomes, and disagreement types for the editor.
- [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): splitting reviews into concerns, pivotal reviewers, the stress-test checklist, source and commitment gates, and response modes.

## License

MIT
