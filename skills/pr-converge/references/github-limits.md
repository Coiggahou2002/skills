# GitHub API limits

The budget is per user and shared by every session, script and token of that user, so ten agents each watching a few pull requests draw from one pot. One watch at the 60 s default spends about 120 GraphQL points and 60 REST requests an hour. Watch many pull requests at once, or poll faster, only after checking `gh api rate_limit` (that call is free).

When the limit is hit, the watcher sleeps until the reset by itself. Never retry in a loop while limited, since GitHub may block the token.

## Primary limits

As of December 2026 ([REST](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api), [GraphQL](https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api)):

| Who calls | REST per hour | GraphQL points per hour |
|---|---|---|
| A signed-in user (`gh`, a personal token) | 5,000 | 5,000 |
| A GitHub App in an ordinary org | 5,000, plus 50 per repo and per user over 20, up to 12,500 | same |
| A GitHub App in an Enterprise Cloud org | 15,000 | 10,000 |
| `GITHUB_TOKEN` inside Actions | 1,000 per repo (15,000 on Enterprise Cloud) | same |
| Not signed in | 60, per IP | not allowed |

## Secondary limits

On top of these, secondary limits apply to everyone: at most 100 requests in flight, 900 REST or 2,000 GraphQL points a minute, and 80 content-creating requests (comments, pushes through the API) a minute or 500 an hour. Secondary limits cannot be queried; a 403 or 429 with `retry-after` means wait that long.
