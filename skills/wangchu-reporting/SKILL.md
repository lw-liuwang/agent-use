---
name: wangchu-reporting
description: "Prepare work reports for managers, performance reviews, year-end summaries, project reviews, and report slide outlines. Use for 述职, 年终总结, 向上汇报, or similar requests to present work results. Do not use for routine agent task completion messages."
license: MIT
---

# Wangchu Reporting

Turn work records into a report that helps a manager understand results and make a decision. Keep the author's real contribution and the evidence clear.

This version is adapted from [Terencesun/wangchu-reporting](https://github.com/Terencesun/wangchu-reporting). See [UPSTREAM.md](UPSTREAM.md) for the source and changes.

## Collect the facts

Read the supplied notes and any existing draft first. Identify:

- The audience, report period, and purpose.
- The work the author owned and the work done by others.
- Results, sources, before and after values, units, and measurement periods.
- Difficulties, actions, unresolved risks, and decisions needed.

Use facts already in the request. Ask together for missing facts that affect the report. If the user wants a draft now, mark gaps with `[To add: specific fact]` or the same marker in the report language, such as `[待补充：具体数据]`.

Do not invent results, baselines, dates, ownership, or evidence. Use a range or comparison only when the source supports it. Keep estimates separate from measured results.

## Set the purpose and audience

State what the report should achieve. For example, it may explain delivery, support a performance review, request staff, or seek a decision.

| Audience | Main content |
| --- | --- |
| Direct manager | Progress, delivery risks, actions, and decisions needed. |
| Senior manager | Results, user or business value, costs, and the decision needed. |

Adjust detail to the actual audience. Keep technical facts that affect a decision. Remove work logs that do not support the purpose. Retain material failures, delays, limits, and risks.

Use the detail level allowed for the intended audience. Remove or replace private names and figures when that audience must not receive them. Do not send or publish the report unless the user asks.

## Show results with evidence

Use this pattern when the facts allow it:

`Action + measured change + before and after values + value to the user`

For example, a response time change from 2 seconds to 100 milliseconds is a 95% reduction in response time. It does not by itself prove a change in throughput or revenue.

Keep the units and test conditions consistent. Include a source or source note when available. If there is no metric, describe the verified change and mark the missing measure. Do not add a number only to make a result look stronger.

## Explain the work

Use a short account of the work where it helps explain a result:

1. Context: the starting state and the assigned goal.
2. Action: what the author and team did.
3. Difficulty: what failed or blocked progress, and the response.
4. Result: what was achieved, what was missed, and what remains.

Give credit to the right people. Do not turn a shared result into an individual claim. Do not claim that the work exceeded its goal unless the evidence shows it.

## Review the method and next steps

Identify a method that others can reuse when the work supports one. Describe its steps, tested scope, and limits. A short name can help readers refer to it. Do not invent a method or claim validation across projects to fill a section.

Close with the next action, the required decision or resources, and a way to check the result. For a proposed wider use, separate:

- What has already been verified.
- What is proposed and under which conditions.
- What result is expected and how it will be measured.

Label forecasts as forecasts. Give their basis and assumptions. If the basis is missing, state the question to test instead of a predicted percentage.

## Write the report

Use the user's language and requested format. If none is given, create a Markdown draft with:

1. A one-sentence result or current status.
2. The purpose and audience.
3. Results and supporting evidence.
4. A short account of the work, if useful.
5. Lessons, next actions, and decisions needed.
6. Missing facts marked for the author to complete.

Use the requested output path and follow the project rules. If no path is given, choose a suitable local document named `report-<topic>-<YYYYMMDD>.md`. Read an existing draft before editing it. Tell the user where the draft is saved and which material facts remain missing.

## Check the draft

- Does the level of detail fit the purpose and audience?
- Can each result and number be traced to the supplied facts?
- Are actual results, estimates, and future goals distinct?
- Are ownership, failures, risks, and limits accurate?
- Is each reuse claim supported by the work?
- Does the ending give a useful next action or decision?
