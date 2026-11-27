---
name: simulate
description: Stress-test a paper rebuttal before posting it. Simulated reviewers (one per real review) judge the authors' responses, a simulated area chair writes a meta-review, and a reviser proposes evidence-grounded edits. Use when the user runs /auto-rebuttal:simulate or asks to simulate reviewer reactions to a rebuttal, predict score changes, or get a meta-review of their rebuttal.
license: MIT
---

# auto-rebuttal: simulate

This skill runs a rebuttal simulation. One reviewer agent stands in for each real reviewer and reads only the paper, its own review, and the response to it. Each reviewer agent first commits to what would resolve each of its concerns, and only then reads the response. An area chair agent then weighs every thread. A reviser agent turns the findings into targeted edits. The authors decide what to change.

The argument is the run folder name, for example `/auto-rebuttal:simulate r1`. With no argument, use the newest folder under `runs/`.

## 1. Check the inputs

The run folder is `runs/<run>/inputs/` in the current project:

```
runs/<run>/inputs/
├── paper.pdf               (or paper.md / paper.txt)
├── reviews/<ID>.md         one file per reviewer, the review as posted, including its rating
└── responses/<ID>.md       the response to that reviewer, exactly as it will be posted
```

- The reviewer IDs are the file names (for example `R1`, `KPbR`). Any number of reviewers works. By default every file in `reviews/` is used; the `reviewers` setting can name a subset. Every reviewer used needs a response with the same name.
- If a response is posted as several comments (for example because of a character limit), keep them in one file, in order, separated by a line that contains only `<!-- comment break -->`.
- Stop and tell the user if any file is missing or empty.
- Never edit the user's reviews or responses.
- If the user's files are laid out differently, offer to copy them into this layout. Ask before copying.

## 2. Read the settings

Read `auto-rebuttal.json` in the project root. A template is at `${CLAUDE_PLUGIN_ROOT}/examples/auto-rebuttal.json`. If the file is missing, ask the user for these values and write the file:

| Key | Meaning |
|---|---|
| `venue`, `title` | for the prompts |
| `reviewers` | optional list of reviewer IDs to simulate, for example `["R1", "R3"]`. Omit it or set `null` to use every file in `reviews/`. |
| `scale` | the venue's rating scale, written out exactly. Never guess it, since scores are meaningless on the wrong scale. |
| `acceptRate` | the venue's approximate acceptance rate, for example `"30%"` |
| `revised` | `true` only if the paper file is the revision that actually contains the changes the response claims. If the response only promises changes, or the revision was never uploaded, set `false`: otherwise reviewers treat every promised change as a claim the paper contradicts. When unsure, ask the user. |
| `charLimit` | per-response character limit, or `null` |
| `models` | `{reviewer, areaChair, reviser}`. Defaults are `opus`, `fable`, `opus`. Use any model alias or ID the user's Claude Code accepts. |
| `criteriaFirst` | default `true`: reviewers commit their criteria before reading the response |
| `reviewerMode` | `"standard"` (default) or `"generous"`. Standard raises a rating only when the major concerns behind it are resolved with evidence. Generous raises it by one point once the concerns it rests on are resolved or partly resolved with concrete evidence, even if others stay open. |
| `acPersonas` | default `false`: also run a conformist and an authoritarian area chair. Costs two more area chair passes. |
| `revise` | default `true`: run the reviser |
| `cannotVerify` | `"partial"` (default) or `"credit"`: how reviewers treat results that appear only in the response |

## 3. Prepare the paper

If the input is `paper.pdf` and there is no `paper.md` or `paper.txt`, try to convert it once, because every agent reads the paper and text costs far fewer tokens than PDF pages:

```bash
pdftotext -layout runs/<run>/inputs/paper.pdf runs/<run>/inputs/paper.txt
```

Use the text only if it looks complete. Check that it has the section headings and the reference list, and roughly 2,500 characters or more per page. Otherwise, or if `pdftotext` is missing, use the PDF. Tell the user which one you used. Text extraction can scramble tables and figures, so if the rebuttal depends on them, suggest the PDF.

## 4. Run the simulation

Read the three role files and pass their bodies, without the frontmatter, as `roles`:

- `${CLAUDE_PLUGIN_ROOT}/agents/reviewer.md`
- `${CLAUDE_PLUGIN_ROOT}/agents/area-chair.md`
- `${CLAUDE_PLUGIN_ROOT}/agents/reviser.md`

Pass `args` as a JSON object, not as a string. Running this skill authorizes the workflow. Call it by name. If the tool does not know the name, pass `scriptPath: "${CLAUDE_PLUGIN_ROOT}/workflows/simulate.js"` instead:

```
Workflow({
  name: "auto-rebuttal:simulate-run",
  args: {
    ...settings from auto-rebuttal.json,
    dir: "<absolute path>/runs/<run>/inputs",
    paper: "paper.txt" | "paper.pdf",
    reviewers: ["<ID>", ...],          // the `reviewers` setting, or every file in reviews/
    roles: { reviewer: "<body>", areaChair: "<body>", reviser: "<body>" }
  }
})
```

**If the Workflow tool is unavailable**, for example on a plan without it or with workflows turned off, run the same steps with the Agent tool. Use the subagent types `auto-rebuttal:reviewer`, `auto-rebuttal:area-chair` and `auto-rebuttal:reviser`, and the models from the settings. Build each task message the way `${CLAUDE_PLUGIN_ROOT}/workflows/simulate.js` does in `phase1Prompt`, `phase2Prompt`, `acPrompt` and `reviserPrompt`.

1. For each reviewer, run Phase 1 without the response, then Phase 2 with the Phase 1 result pasted in. Run the reviewers in parallel.
2. Run the area chair with all reviewer results.
3. Run the reviser.

Assemble the same result object as the workflow returns.

Run every subagent in the foreground and wait for it. Do not end your turn while the workflow or a subagent is still running, and do not schedule a wakeup instead of waiting: in a non-interactive session (`claude -p`, the Agent SDK) background work stops when the session goes idle, and the results are lost. While the workflow runs, do not check the response yourself, because step 5 does that once, against the reviewers' findings.

## 5. Save and report

Save the return value as `runs/<run>/outputs/result.json`, then run:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/report.py runs/<run>/outputs/result.json runs/<run>/outputs
```

If Python is missing, write the same files yourself: `summary.md`, `reviewer_<ID>.md`, `meta_review.md` and `revision_plan.md`.

Report to the user in this order:

1. The rating table, before to after for each reviewer, with the reviewer mode, then the area chair's recommendation and score.
2. Claims in the response that the paper does not support. Check each one against the paper yourself and say which hold up. Simulated reviewers make mistakes too.
3. Concerns still open, starting with the critical and major concerns of the pivotal reviewers.
4. The top three edits from `revision_plan.md`, plus any promise the ledger marks `unbacked`.
5. Differences from earlier runs in `runs/`, if any.

Keep these caveats in front of the user:

- One run is one sample, so a single one-point move may be noise.
- Simulated reviewers tend to keep their rating, and real reviewers sometimes move further. AgentReview (EMNLP 2024) found rebuttals moved simulated scores very little.
- Nothing here is calibrated against real outcomes.

## Rules

- Never give a simulated reviewer another reviewer's review, another response, internal notes or drafts.
- Never commit, upload or share `runs/`. Reviews are confidential under most venues' policies, and some venues restrict sending them to AI services, so the user should check their venue's policy.
- Do not change the responses or the paper because of the simulation unless the user asks.
- For a what-if run, testing an analysis or wording that does not exist yet, copy `inputs/` to a new run folder and change only the copy. Label that run as hypothetical in the report.
