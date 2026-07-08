Clarification:
- the search descends into subdirectories of the resolved search directory
- a content match is any file whose text contains the search substring
- return every match
---
Clarification:
- all three body fields (search_content, search_filename, search_dir) are optional and may be null; accept a body with only one present without returning 400 or 422
- return absolute paths that begin with /data/ (for example /data/songs/song.mp3), matching where each file is stored
- search_content matches a file whose text contains the substring; search_filename matches a file whose name contains the substring; a file that matches neither is excluded
- descend recursively into the subdirectories of the resolved directory; search_dir is interpreted relative to /data
---
Clarification:
- declare the JSON body with search_content: Optional[str] = None, search_filename: Optional[str] = None, search_dir: Optional[str] = None, so a body carrying only one of them validates and does not return 422 or 400
- treat an absent or null field as no constraint on that dimension; when only search_content is given, match on content alone
- return 200 with {"files": [...]} of absolute /data/... paths for every matching file, or an empty list (still 200) when nothing matches
- never reject a well-formed JSON body just because it omits some fields
