# Live reconciliation proposal

The December 20 export was imported and verified on a disposable database.
No import or reconciliation was run against the live archive as part of validation.

1. Generate a read-only inventory using the current live archive and the
   owner-selected source. Save the plan in private local storage.
2. Review counts for conflicts, missing payloads, parent links and source revision
   matches. Select an initial conversation scope with an unambiguous revision.
3. Rehearse the scoped plan on a disposable SQLite copy. Inspect the selected
   path, alternate nodes, file states, favorites and tags. Restore the rehearsal
   backup and verify the pre-apply state.
4. Present the proposed live changes and their plan identity for owner approval.
   Use the exact approved plan and a new private backup path for an authorized
   live apply. Generate a new inventory if the database or source has changed.
5. Verify the stored receipt and re-run inventory after an approved apply.
   Keep conflicts for separate review with the original evidence.
