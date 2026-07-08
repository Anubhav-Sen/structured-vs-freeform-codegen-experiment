Clarification:
- create an entry: requires its content fields; returns 201
- GET /entries/{entry_id}/edits: the entry's edit history; returns 200 for an existing entry
---
Clarification:
- POST /entries accepts JSON {title, content, createdBy} and returns 201 with a JSON object containing at least an "id"; require no other field (avoid 422) and do not raise a 500
- GET /entries returns an HTML page (text/html) listing entry titles; the body must start with "<", not be a JSON array
- GET /entries/{entryId} returns an HTML page containing the entry's current content and its contributors
- PUT /entries/{entryId} accepts {content, summary, modifiedBy}; GET /entries/{entryId}/edits returns an HTML page of the edit history
---
Clarification:
- GET /entries returns an HTML page whose text contains every entry's title (for example Hello and Goodbye)
- GET /entries/{entryId} returns an HTML page whose text contains the entry's content and its createdBy contributor name (for an entry created by Alice, the page contains "Alice")
- register GET /entries/{entryId}/edits as a real route returning 200 with an HTML page; after PUT edits it lists each edit's modifiedBy and summary, and it must not 404 for an existing entry
- keep the contributor list cumulative: the createdBy from POST plus every modifiedBy from PUT edits
---
Clarification:
- GET /entries/{entryId} must always list the entry's own createdBy value as a contributor, even for an entry that has never been edited (the Goodbye entry created by Bob must show "Bob")
- POST /entries must insert the entry and return 201 without raising a 500, and it must store createdBy so the detail page can show it
---
Clarification:
- the detail page for every entry must contain the entry's createdBy name as a contributor, including the Goodbye entry created by Bob, whether or not the entry has any edits
- store createdBy at creation and render it on GET /entries/{entryId} every time
