# Quickstart: Verify Incremental Import

These steps describe expected behavior after implementation. Use synthetic exports and a disposable database. No ChatGPT sign-in, previous download comparison, or external service is needed.

## CLI workflow

1. Seed a temporary database with a synthetic baseline export. Include an existing chat with a tag and favorite, a second existing chat with no expected changes, and a third chat that is absent from the next export.
2. Prepare a second export containing one new chat with one message, a newer title and one new message for the tagged favorite, and an unchanged copy of the second existing chat. Set a unique keyword in each new message.
3. Import the second export using the existing command:

   ```bash
   chatgpt-archive --db "$TEST_DB" --json import ./fresh-export.zip
   ```

   Expect the existing success fields and this additional result:

   ```json
   {
     "delta": {
       "conversations_added": 1,
       "conversations_updated": 1,
       "conversations_unchanged": 1,
       "messages_added": 2,
       "no_changes": false
     }
   }
   ```

4. Browse or list the resulting chats and search for the new keywords. The favorite keeps its tag, favorite status, old messages, and original ID. The previously saved chat omitted by the new export remains available.
5. Re-run the same command or supply the extracted folder instead of the ZIP. Expect zero added and updated chats, three unchanged chats, zero new messages, and `no_changes: true`. The source files must be unchanged.
6. Try an export with a valid new chat followed by an invalid or conflicting record. Expect a nonzero exit, a failure reason on stderr, no success summary, and no change in browse or search results. In the automated test, also induce a write failure after a successful insert to verify database and FTS rollback, not just input validation.
7. With synthetic ZIPs whose directory and entry headers are readable, test corruption in the conversation member and in an ignored attachment separately. The first must fail without writes; the second must not block a valid refresh.

## Web workflow

Point the local API at a separate disposable database and seed it with the same baseline. Upload the fresh ZIP from the Import view. Confirm that the terminal summary matches the CLI, a second upload reports no changes, and polling and SSE both omit the delta on failure. Confirm that the refreshed chat is visible when returning to browse or search without a manual cache reset.

- Restore a legacy `complete` import progress snapshot with no `delta`. Both polling and SSE must report `idle` without a delta. A new committed import must report `complete` with its real delta, including after restart.
- Run two consecutive accepted uploads in the same dialog with the first poll of each job already `complete` (one changed import, followed by a no-op). Verify that the previous result is cleared on acceptance, both jobs show their own terminal result exactly once, and only the first invalidates cache entries. A response from an earlier polling cycle must not restore stale state.

## Keyword Search Benchmark

1. Generate a fixed synthetic export with 2,000 conversations and 32 messages per conversation (64,000 messages) using `tests/fixtures/generate_test_data.py` as the fixture helper. Use deterministic IDs and synthetic text. Place `deltaorchid` once in the added chat, `commonharbor` in one message of every tenth baseline chat, and omit `absentlattice`. Seed a disposable database with the first 1,999 conversations, then refresh with the full export.
2. Time just the library keyword search in `chatgpt_archive/search.py`, not command startup, with the same open SQLite connection, limit 20, and no date filters. For each of those three single-term queries, run 3 warm-ups and 20 measured runs, using a monotonic timer. Record the machine and SQLite version and the nearest-rank p95 (19th value after sorting the 20 durations).
3. Require p95 under 500 ms for each query after refresh. Also verify that the rare query finds the added chat, the common query returns the expected limited page of matches, and the absent query returns none. Do not use the owner's data or treat measurements on different machines as comparable.

## Focused checks

```bash
pytest tests/test_importer.py tests/test_cli.py tests/integration/test_api_import.py api/tests/test_import.py api/tests/test_progress.py
```

Run the import component tests through the existing Vitest runner. Cover success/no-op rendering and one failure without a success state. Use a fixture containing only synthetic records for all checks above.
