- new feature: remove empty lines from note if there are any
- for any multiline note (after removing empty lines) use first line as header / title and don't include in line itself so command
```sh
note "1 on 1
discuss with Roberto progress
problem with Mike

"
```
should create note with 
```json
{
    "id": 1,
    "timestamp": "2025-09-22T09:25:05.124720",
    "content": "discuss with Roberto progress \nproblem with Mike",
    "type": "note",
    "meeting_id": null,
    "context": {},
    "tags": [],
    "todo_id": null,
    "header": "1 on 1"
}
```
during review programm should output header before the first line
so the output for the note above should look like:
```sh
...
1 on 1
** Line 1 of 2 (Note 1 of 1 (Header: '1 on 1'), from 09:21)
discuss with Roberto progress
...
```