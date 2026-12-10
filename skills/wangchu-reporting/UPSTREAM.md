# Source and Changes

This skill is adapted from [Terencesun/wangchu-reporting](https://github.com/Terencesun/wangchu-reporting), revision `5d2741693ce07ba105699e88fb6892b6486cb43f`.

The source entry point is [`skill/SKILL.md`](https://github.com/Terencesun/wangchu-reporting/blob/5d2741693ce07ba105699e88fb6892b6486cb43f/skill/SKILL.md). The upstream project credits the video [今日王处小课堂](https://www.bilibili.com/video/BV1xgkQz1E7X) as its source of ideas. It states that it is not an official product. This package does not claim approval from the upstream author or the video creator.

The upstream uses the MIT license. [LICENSE](LICENSE) preserves its full terms and copyright notice.

## Changes on 2026-12-10

- Rewrite the instructions in simple English. Use the user's language for generated reports.
- Keep the method: collect facts, set a purpose, match the audience, show measured results, explain the work, review reusable methods, and plan the next action.
- Limit the trigger to work reports for managers. Keep routine agent completion messages outside its scope.
- Preserve real ownership, failures, delays, and missing evidence. Do not require claims of results above target or a named method in every report.
- Correct the response time example. A change from 2 seconds to 100 milliseconds is a 95% reduction.
- Separate measured results from estimates and future goals. Require a basis for forecasts.
- Use the user's path and project rules for the draft. Apply privacy limits for the intended audience.
- Add agent UI metadata.

This package includes the skill instructions and license. It omits the upstream README images, HTML sources, and Node.js scoring tools. The scoring tools check keywords and fixed examples. They do not verify that report data is true or execute the declared agent behavior cases.
