# Feature Specification: Incremental ChatGPT Archive Import

**Feature Branch**: `007-incremental-archive-import`  
**Created**: 2026-12-18  
**Status**: Draft  
**Input**: User description: "To take a fresh download of the Chat archive and add the delta to the database"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add New Chats and Messages (Priority: P1)

As an archive owner, I want to import a fresh ChatGPT export into my existing local archive so I can find recent chats and follow-ups without losing older history or my local organization.

**Why this priority**: Adding new activity without rebuilding the archive is the core value.

**Independent Test**: Start with a local archive containing a tagged favorite and a conversation absent from the new export. Import a fresh export containing a new conversation and a follow-up in the favorite. Verify the new material is searchable and the existing history, tags, and favorites are intact.

**Acceptance Scenarios**:

1. **Given** a downloaded ChatGPT export ZIP or its extracted folder, **When** the owner supplies it for import into their existing archive, **Then** previously unseen conversations and messages are added and available through normal browsing and keyword search after the import succeeds.
2. **Given** an existing conversation appears in the export with the same original identifier, unseen messages, and a newer title, **When** the export is imported, **Then** those messages appear under the original conversation, its title is updated, and its tags and favorite status are unchanged.
3. **Given** a conversation or message is missing from the fresh export, **When** the export is imported, **Then** the saved record remains available.
4. **Given** two conversations share a title but have different original identifiers, **When** the export is imported, **Then** they remain separate conversations.
5. **Given** the owner supplies a downloaded export, **When** the refresh is run locally, **Then** the supplied files remain unchanged and no export contents are sent outside the local application.

### User Story 2 - Verify and Safely Repeat an Import (Priority: P2)

As an archive owner, I want to see what changed and safely retry an import so I can tell whether my archive is current.

**Why this priority**: Exports overlap heavily, and a processed count alone cannot tell the owner whether anything changed.

**Independent Test**: Import a valid export twice into a populated archive, then attempt an import with an invalid record following a valid new conversation. Compare the summaries and verify the invalid import left no partial changes.

**Acceptance Scenarios**:

1. **Given** an export with new, updated, and unchanged conversations, **When** import succeeds, **Then** the summary reports separate counts for each category and the total number of new messages.
2. **Given** the same export was just imported successfully, **When** the owner imports it again without intervening changes, **Then** no conversations or messages are duplicated and the summary explicitly reports no changes.
3. **Given** an export contains a stale title or different content for a message already stored under the same original identifier, **When** the export is imported, **Then** the saved title and message content are not overwritten by those incoming values.
4. **Given** an unreadable ZIP, a corrupt or unsupported conversation payload, an invalid conversation record, or a failure while saving, **When** the owner tries to refresh the archive, **Then** the import reports the failure and leaves the previously searchable archive unchanged, with no partially imported conversations or messages.

### Edge Cases

- An empty, valid export is a successful no-op; a download with no supported conversation data is rejected.
- If the ZIP can be opened and its conversation payload passes integrity checks, corruption confined to an ignored member such as an attachment does not block the import.
- An older export may still contribute unseen conversations or messages. It does not replace metadata already known to be newer.
- An equal or missing incoming update time does not authorize overwriting stored conversation metadata. A known incoming update time is newer than an unknown stored one; absent incoming metadata does not erase stored values.
- Multiple copies of the same conversation or message identifier in an export cannot produce duplicate records or inflate delta counts. Conflicting copies are rejected as invalid input.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let the owner refresh the existing local archive using a user-supplied ChatGPT export ZIP or extracted export folder, without requiring the owner to compare it with an earlier export.
- **FR-002**: The system MUST match conversations by their original export identifiers and messages by their original identifiers within each conversation. It MUST add each previously unseen conversation and message once, regardless of title or date.
- **FR-003**: The system MUST update export-owned conversation metadata only when the incoming update time is known and newer than the stored one, treating an unknown stored update time as older than any known incoming time. Absent incoming fields MUST NOT erase stored metadata. Already imported message content MUST NOT be overwritten.
- **FR-004**: The system MUST preserve conversations and messages omitted from the export, and MUST preserve local tags and favorites for existing conversations.
- **FR-005**: After a successful import, new conversations and messages and updated conversation metadata MUST be available through existing browsable views and keyword search as applicable, without a separate rebuild.
- **FR-006**: A successful import MUST report committed counts of unique conversations added, updated, and unchanged, and of messages added. An existing conversation counts as updated if its stored metadata changes or it gains messages; otherwise it counts as unchanged. A no-op MUST be identified explicitly.
- **FR-007**: The system MUST reject unreadable ZIP containers, missing, corrupt, or unsupported conversation payloads, invalid conversation records, and conflicting duplicate identifiers. Files outside the conversation payload are not validated. A failed import MUST provide a useful reason, report no success, and leave the local archive unchanged.
- **FR-008**: Importing MUST NOT modify the supplied export or send its contents to an external service.

### Key Entities *(include if feature involves data)*

- **ChatGPT Export**: A downloaded snapshot of conversations and messages used as the source for the refresh.
- **Conversation**: A chat with an original identifier, export-owned metadata, and independent local organization such as tags and favorite status.
- **Message**: A conversation entry that retains its original identifier and relationship to its parent conversation.
- **Import Summary**: The result of one refresh, including committed delta counts on success or a reason on failure.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a before-and-after test with overlapping exports, 100% of expected new conversations and messages are available after one import, and the reported counts match the independently determined delta.
- **SC-002**: Re-importing the same export adds zero conversations and messages and updates zero conversations. All pre-existing tags, favorites, and records absent from the export remain unchanged.
- **SC-003**: In every tested failure case, including a failure after a valid record has been encountered, no partial changes are visible and the owner receives a failure reason.
- **SC-004**: With a supported export already downloaded, the owner can start a refresh in one import operation without an older export, manual record comparison, or separate search rebuild.

## Assumptions

- The owner obtains the export through ChatGPT and supplies it locally. Automated downloads, account sign-in, and scheduling are out of scope.
- The delta is additive for chat history. It does not synchronize upstream deletions or edits to already imported messages.
- Importing attachment binaries and regenerating semantic search data are outside this refresh's scope.
