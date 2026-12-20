# Data model

## Export

A source identity with a manifest hash, import time and member list. Each
member records its original relative path, byte count, digest, media type,
storage reference and validation status. Unknown members remain retrievable.

## Source revision

A conversation ID, canonicalisation version, record hash and export membership.
Retain the complete source object and mapping. A revision can coexist with
other revisions of the same conversation. Local favourites and tags remain local.

## Node and transcript projection

A node has a source node ID, parent ID, source order, optional message and
complete source fields. Structural nodes have no message. The selected
projection references an export revision and its current node. It records the
ordered ancestor path or a deterministic fallback and diagnostic. Alternative
nodes remain in the source revision.

## Asset

A source pointer and ID, original filename, byte hash, MIME evidence, storage
reference and availability. Associations connect assets to source revisions
and message nodes. Conflicting IDs retain separate evidence.

## Auxiliary record

A corpus name, source identity, raw member reference, parsed fields and links
to known conversations or assets. Unknown formats remain in the member
inventory. Account records have a separate access path and are excluded from
ordinary search.

## Reconciliation plan and receipt

The plan identifies the export hash, database state, per-field findings and
proposed changes with preconditions. The receipt identifies the plan, backup,
applied changes and skipped conflicts. Repeated application recognises completed
changes. A changed database or source requires a new plan.

## Import checkpoint

A run identifies the source hash, completed units, staged files and committed
receipts. Resume verifies the source and completed units before proceeding.
Quarantined members retain their original name and generated storage identity.

## Transcript content

A message contains ordered typed parts, attachment availability and citation
references. Unknown parts retain an inspectable source value. A branch read
uses an explicit revision and node ID and returns the same message shape.

## Auxiliary view policy

An ordinary view accepts only registered corpora and allowed fields. Account
records, unclassified corpora and raw members are excluded. Site views expose
only reviewed descriptive fields and relationships.
