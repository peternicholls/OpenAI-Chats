---
name: speckit-analyze
description: Check the feature specification, plan, and tasks for consistency without modifying them.
disable-model-invocation: true
---

Delegate to the `speckit.analyze` custom agent. Pass the user's arguments and relevant feature context, wait for the result, and relay it. If the agent is unavailable, report that instead of running the workflow yourself.
