---
name: speckit-checklist
description: Generate a feature checklist based on the user's requirements.
disable-model-invocation: true
---

Delegate to the `speckit.checklist` custom agent. Pass the user's arguments and relevant feature context, wait for the result, and relay it. If the agent is unavailable, report that instead of running the workflow yourself.
