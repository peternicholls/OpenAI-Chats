# Research commission — ChatGPT conversation formatting

**Status:** Ready for research  
**Owner:** Project maintainer  
**Scope:** Branch 004 conversation display and the import and API paths that supply it  
**Purpose:** Identify formatting introduced or encountered since the January 2026 import and specify how to reproduce it in the archive.

## Research questions

1. Which constructs occur in the January baseline and the latest imported conversations? Which are new, more common, or handled differently?
2. For each construct, does the export retain enough information to reconstruct the original presentation? Where are content, metadata, assets or ordering lost?
3. Which constructs can be rendered faithfully with the existing Markdown renderer, which need dedicated components, and which require a readable fallback?
4. What evidence distinguishes a source format change from a regression in the archive importer, API or browser renderer?

## Evidence to collect

- Compare conversations by original ID using the pre-import database backup and current archive. Confirm the baseline provenance and separate newly added chats from new messages in existing chats.
- Inspect representative stored messages and, where available, the original export JSON and its browser viewer. Record source paths, message IDs, content types, metadata fields and observed browser output. Keep private conversation content local and use synthetic examples in committed fixtures.
- Inventory headings, lists, tables, code, math, links, citations, images, file references, reasoning and tool turns, structured content, and unfamiliar tags. Include counts with denominators and examples of failures.
- Investigate the raw `<card>`, `<grid>`, `<caption>` and `<Cite>` markup seen in the browser samples. Determine which syntax is actually present in export data and whether its visual meaning can be established.
- Trace the current importer, database, segment builder and React renderer. Check whether message metadata survives incremental imports and whether existing records can be repaired from the original export.

## Starting sources

- [OpenAI engineering explanation of Intelligent UI](https://openai.com/index/how-we-built-intelligent-ui/) describes a response format using Markdown, JSX-like components and JavaScript, with a sandbox and native renderers. It does not establish the schema of the local exports.
- [OpenAI export guidance](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data) describes the export viewer and conversation JSON.
- [OpenAI data analysis guidance](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt) describes interactive tables and charts.
- Local browser samples include *HEVY chat*, *COORDINATOR evidence reconciliation OLD*, *Chrome Ext. Development.* and *Running OCLP iMac*. The new samples showed raw custom tags alongside working Markdown, tables and highlighted code.

## Deliverables

1. A research report with an inventory of constructs, dated sources, confidence, representative evidence and unresolved questions.
2. A mapping from exported fields and syntax to expected display, including examples of information lost during import and the recovery options.
3. A prioritised implementation plan covering parser boundaries, component behaviour, accessibility, safe handling of unknown tags and links, and fallback presentation.
4. Synthetic fixtures and a browser comparison checklist for each supported construct, including mixed content, malformed input and existing chats.
5. A recommendation on what can be replicated from saved data and what cannot be recovered, with an estimate of implementation effort.

## Acceptance

Every proposed formatting change must point to a reproducible example and explain its expected display. Separate documented behaviour, local observations and hypotheses. Include browser checks for both import groups and identify any gaps requiring original exports or reference screenshots. Preserve canonical message content and avoid executing code or arbitrary markup from imported conversations.

Research is ready for implementation review when the report and plan are saved under this directory. Implementation and release remain separate decisions.
