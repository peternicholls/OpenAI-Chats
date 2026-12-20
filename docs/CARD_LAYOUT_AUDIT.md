# Card layout audit

The read-only SQLite scan on 20 December 2026 found card tags in 200 chats.
The scan used the archive's layout scanner and parser on assistant messages,
excluding fenced and inline code. It found 927 card-containing layout blocks.
The parser accepted 420 and sent 507 to the fallback path across 161 chats.
Some chats contain both accepted and rejected blocks.

These counts cover stored messages, including historical branches. They measure
parser results and do not establish how many blocks the user saw in ChatGPT.
Tags inside code examples and unmatched inline tags do not count as layouts.

## Main areas to investigate

The rejected blocks include unsupported dimensions, labels, attributes, styles,
icons, self-closing tags and expressions. Many contain repetition or conditions.
Prioritise plain labels, dimensions and common attributes before extending the
bounded expression parser. Keep unsupported content inspectable and never
execute saved expressions or event handlers.

The local [Schedule UK casting summary](http://localhost/conversation/6afbb188-dc64-83eb-a988-6c02b528ee1e)
shows fallback notices. The corresponding [live chat](https://chatgpt.com/c/6afbb188-dc64-83eb-a988-6c02b528ee1e)
loaded a partial history during review. Matching every rejected block visually
remains outstanding. The earlier CD comparison showed reconstructed figures
locally and the hierarchy and captions in live ChatGPT.

## Reproduce

```sh
python3 -m scripts.audit_card_layouts ~/.chatgpt-archive/chats.db --report /private/path/card-audit.json
```

The report contains private titles, message IDs, offsets and parser outcomes.
Choose a new private output path. The command refuses to overwrite a report.
Use the IDs and offsets to review representative failures against live ChatGPT
and the archive. Record unavailable live turns as unverified.
