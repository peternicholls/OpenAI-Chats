---
name: speckit-tasks
description: Generate dependency-ordered implementation tasks from the feature design artifacts.
disable-model-invocation: true
---

Delegate to the `speckit.tasks` custom agent. Pass the user's arguments and relevant feature context, wait for the result, and relay it. If the agent is unavailable, report that instead of running the workflow yourself.
