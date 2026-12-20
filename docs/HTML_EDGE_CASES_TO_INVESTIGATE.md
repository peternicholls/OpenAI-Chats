# HTML edge cases to investigate

The examples below come from the stored transcript inventory. They are leads
for review. Check each matching turn against live ChatGPT and the archive.

| Priority | Case | Example | What to check |
|---|---|---|---|
| 1 | FileCite with line ranges | [Ontology Architecture](https://chatgpt.com/c/6b24dd81-38b0-83eb-a8b1-b3e4cfaa0da3) | Resolve file identity and line ranges where metadata permits. The inventory found 262 opening tags across 65 chats. |
| 2 | MemoryCite | [Skill Investment Advice](https://chatgpt.com/c/6b24777b-0b48-83ed-8b6f-7a6c5edef652) | Check whether the live page displays a memory citation or a separate disclosure. 76 tags across 55 chats. |
| 3 | Entity with category and value | [COORDINATOR Project](https://chatgpt.com/c/6b163983-b74c-83eb-a66a-ccf6deaab38a) | Preserve the readable entity label and check whether any link or card belongs to it. 246 tags across 46 chats. |
| 4 | Icons outside cards | [Draft reply to Gareth](https://chatgpt.com/c/6b0ff873-83d8-83eb-b05a-6cd407e17376) | The success icon now renders. Check other names, sizes, colours and icons on their own lines. |
| 5 | Unmapped icon names | [Card coverage inventory](TRANSCRIPT_TAG_COVERAGE.md) | Review the 139 names outside the frontend map. Check whether Lucide has equivalents and whether the layout parser accepts them. |
| 6 | HTML line breaks | [HEVY chat](https://chatgpt.com/c/686b0d70-4e58-8000-9e92-6075f3072550) | Check `<br>`, `<br/>` and uppercase forms in prose and tables. Compare line spacing. |
| 7 | HTML tables and nested labels | [Email Checker](https://chatgpt.com/c/6b22f8b0-663c-83eb-9192-8f888017ccd0) | Check rows, cells, headers and nested text inside cards. Preserve reading order on narrow screens. |
| 8 | Disabled buttons and actions | [Email Checker](https://chatgpt.com/c/6b22f8b0-663c-83eb-9192-8f888017ccd0) | Check button labels, variants and icon placement. Archived actions must remain inert. |
| 9 | Automation displays | [Email Checker](https://chatgpt.com/c/6b22f8b0-663c-83eb-9192-8f888017ccd0) | Check missing automation IDs and what the live page shows when status cannot be retrieved. |
| 10 | Image groups | [HEVY session connection](https://chatgpt.com/c/6a2917f6-3504-83eb-a193-a3e729bd24d0) | Check whether image assets were exported. Avoid treating search queries as image files. |
| 11 | Application blocks | [DOCX feature developement](https://chatgpt.com/c/6b224115-8484-83ed-a955-9c9bfca18440) | Compare supported galleries with other app blocks. Keep saved scripts inert. |
| 12 | Charts with expressions | [Usage Analysis](https://chatgpt.com/c/6b230c4a-5f8c-83eb-8d2f-d424af2f8202) | Check data formats, labels, units and expressions against the live plot. |
| 13 | Writing blocks | [Skill Investment Advice](https://chatgpt.com/c/6b24777b-0b48-83ed-8b6f-7a6c5edef652) | Check escaped tags, nested Markdown and incomplete closing tags. |
| 14 | Reference links and citations | [Find Hope for Britain Paper Link](https://chatgpt.com/c/6b249286-8b58-83ed-849d-8a1eac0c966e) | Check explicit IDs, missing metadata, grouped citations and unresolved links. |
| 15 | SVG geometry and templates | [CD Abstraction Layers](https://chatgpt.com/c/6b256dbe-feac-83eb-9806-4298904457ac) | Compare labels and geometry visually. Review bounded loops and unsupported paths. |
| 16 | Disclosure HTML | [AI Document Management Solution](https://chatgpt.com/c/6855d834-fc70-8000-ab23-87ac2deeb456) | Check details and summary outside code. Determine whether the live page shows a disclosure. |
| 17 | HTML fragments in prose | [Tag coverage inventory](TRANSCRIPT_TAG_COVERAGE.md) | Review `div`, `span`, `p`, `a` and list tags in context. Preserve text and safe links where appropriate. |

Counts refer to opening tags in the inventory, including historical branches.
Some examples may be code or source material presented as prose. Classify the
turn before changing rendering. Never run archived scripts or expressions.
