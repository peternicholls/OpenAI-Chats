---
name: speckit-taskstoissues
description: Convert existing feature tasks into dependency-ordered GitHub issues.
disable-model-invocation: true
---

Delegate to the `speckit.taskstoissues` custom agent. Pass the user's arguments and relevant feature context, wait for the result, and relay it. If the agent is unavailable, report that instead of running the workflow yourself.
