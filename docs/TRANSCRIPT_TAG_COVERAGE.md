# Transcript tag coverage

The read-only inventory scans stored user and assistant messages outside
Markdown code. It found 449 distinct tag names and 227 icon names. Tag-like
text includes HTML examples, type parameters and incomplete markup, so each
entry needs context before it can be classified as a rendering defect.

The private JSON report lists occurrence and conversation counts, contexts,
and the available renderer support for each tag. Icon entries show whether
the layout parser accepts the name and whether the frontend has a mapping.
The scan does not cover tool or system messages.

```sh
python3 -m scripts.inventory_transcript_tags ~/.chatgpt-archive/chats.db --report /private/path/tag-coverage.json
```

## Findings

* The standalone success icon in [Draft reply to Gareth](https://chatgpt.com/c/6b0ff873-83d8-83eb-b05a-6cd407e17376)
  now renders inline with a filled check and success colour. The live page
  confirms the surrounding text. The archive was checked for the SVG icon.
* The layout parser accepted several icon names that lacked frontend mappings.
  Mappings for those names were added. The current inventory has no names
  accepted by the layout parser and absent from the frontend map.
* 139 observed icon names remain outside the frontend map. Many also fall
  outside the layout parser's allowed set. Review these by frequency and
  match live turns before extending support.
* Card layouts and SVGs use dedicated parsers. A recognised tag can still
  fail because of its attributes, nesting or expressions. Reference tags
  such as FileCite, MemoryCite and Entity need separate review of their
  source metadata and intended display.

The report classifies support by tag name and context. It does not establish
that every instance renders correctly. Compare representative failing turns
with live ChatGPT and the archive before adding support.
