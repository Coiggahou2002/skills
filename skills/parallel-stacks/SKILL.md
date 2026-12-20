---
name: parallel-stacks
description: "Use when more than one worktree, branch or coding agent runs the application on the same machine at once, when setting up or changing the local launcher, or when local stacks steal each other's jobs, events or logins. Gives every worktree its own complete state plane (database, cache, channels, queues) inside one shared set of services, its own ports and its own *.localhost hostname, and hands over a signed-in link."
license: MIT
metadata:
  category: engineering
  gives: "Several agents run your app side by side on one machine without taking each other's jobs, events or logins."
  zh: "多个 agent 在同一台机器上同时跑你的应用，互不抢任务、不串消息、不互相踢下线。"
---

# Parallel stacks

Gives every worktree its own local stack, so several coding agents can run, test and hand over the application at the same time. Worth setting up as soon as two agents may run the app on one machine; the bugs it prevents look like flaky behaviour and are slow to trace.

A different port isolates HTTP requests. It does not isolate background work. Every process that connects to the same task tables, cache or broker belongs to the same deployment and will claim, consume or overwrite the other stack's work.

## Steps

1. **List the shared state.** Every place the app keeps or exchanges state: database, test database, cache, pub/sub, message broker, scheduler and lock keys, object storage, local files, incoming webhooks. For each, name the unit that isolates it.

   | State | Isolate by | Trap |
   |---|---|---|
   | Relational database | one database per worktree, and a second one for its tests | sharing the test database makes parallel test runs fail at random |
   | Cache keys | a logical database number or a key prefix | |
   | Pub/sub channels | a channel-name prefix | a Redis logical database scopes keys, never channels: two worktrees on db 3 and db 4 still receive each other's events |
   | Message broker | a virtual host per worktree | queues named by an entity id collide inside one virtual host |
   | Scheduler, locks, rate limits | a key prefix | |
   | Object storage, files | a bucket prefix or a per-worktree folder | |

2. **Derive everything from one slug.** Make a short, stable slug from the worktree path and derive every name in the table from it. One launcher command (`up`, `down`, `destroy`, `status`) creates the namespaces, writes the resulting settings to a per-worktree env file and starts the app. Nobody sets these variables by hand.
3. **Share the services, not the state.** Run one set of database, cache and broker containers for the whole machine, and give each worktree its namespaces inside them. Resetting a worktree drops only its own namespaces. Never stop or recreate the shared services to reset your own data: they hold every other worktree's data. When the shared services differ from what this branch expects, print the difference and leave them running.

   On a Mac, prefer OrbStack to Docker Desktop as the container runtime. Many stacks multiply whatever the runtime holds, and OrbStack takes memory on demand and returns it to macOS, idles near 0% CPU, and keeps its disk image sparse so it shrinks when data is deleted ([its comparison](https://docs.orbstack.dev/compare/docker-desktop)). It is free for personal use; commercial use needs a license per user ([licensing](https://docs.orbstack.dev/licensing)). Run one runtime only: two side by side each reserve their own memory and disk.
4. **Pick ports by probing.** Start from the standard port and step forward to the first free one, then record the choice in the env file. A taken port means another stack; never attach to it.
5. **Give each stack its own hostname.** Browsers scope cookies by host, not by port, so every stack on `127.0.0.1` shares one cookie jar: signing in to one signs the others out, and with refresh-token rotation it can revoke them. Serve each stack at `<task>.localhost:<port>` (any `*.localhost` name resolves to loopback without a hosts file) and set the app's base URL to it so OAuth callbacks, CORS and generated links use that origin.
6. **Hand over a signed-in link.** Seed a test account, sign in on the alias in browser automation, open the target page, refresh, and confirm it is still signed in. Hand over that one URL. A fixed test account across all stacks is safe only because the hostnames keep their sessions apart. What to show once the link opens is in [ui-proof](../ui-proof/SKILL.md).
7. **Stop what nobody uses.** Stop a stack after a stretch with no real requests (health checks do not count) and keep its data, so `up` brings it back. Destroy the namespaces of worktrees whose branches have merged. Cap anything heavy each stack runs at once, such as browser tests, because ten stacks multiply it by ten.

## Output

- One launcher with `up`, `down`, `destroy` and `status`, documented in the repository's agent instructions.
- A per-worktree env file listing the slug, every namespace and every port.
- The handoff: `http://<task>.localhost:<port>/<page>`, already signed in.

## Pitfalls

- Falling back to the default database in the shared env file when isolation fails. Stop and report instead.
- Isolating the web process and forgetting the workers: they claim the other stack's jobs.
- A branch older than the launcher may carry a setup that recreates the shared services; update it before starting a stack from it.
- Handing over `localhost:<port>` while another stack is signed in on the same host.
