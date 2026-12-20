-- Apply to a disposable baseline schema in tests.
INSERT INTO conversations (id, openai_id, title, update_time, is_favorite)
VALUES (1, 'branch-demo', 'Local title', 101, 1);
INSERT INTO messages (conversation_id, openai_id, author_role, content)
VALUES (1, 'answer', 'assistant', 'The selected answer'),
       (1, 'historical', 'assistant', 'Historical row');
INSERT INTO tags (id, name) VALUES (1, 'local');
INSERT INTO conversation_tags (conversation_id, tag_id) VALUES (1, 1);
