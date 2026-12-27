# Turn a recording into text, and into a journal entry. With the real Sarvam, this uses credits.
POST {{address}}/v1/readers
HTTP 201
[Captures]
token: jsonpath "$.token" redact


# A file that is not a recording. Refused before Sarvam hears anything
POST {{address}}/v1/transcripts
Authorization: Bearer {{token}}
[Multipart]
audio: file,health.hurl;
HTTP 422
[Asserts]
jsonpath "$.error.code" == "audio_unreadable"


POST {{address}}/v1/transcripts
Authorization: Bearer {{token}}
[Multipart]
audio: file,{{recording}};
HTTP 200
[Asserts]
jsonpath "$.text" isString
jsonpath "$.text" not isEmpty
jsonpath "$.language" matches "^[a-z]{2,3}-IN$"


# Now for real: a book to talk about
POST {{address}}/v1/books
Authorization: Bearer {{token}}
{ "title": "Godan", "author": "Premchand" }
HTTP 201
[Captures]
book: jsonpath "$.id"


# The recording becomes an entry in it
POST {{address}}/v1/books/{{book}}/entries
Authorization: Bearer {{token}}
[Multipart]
audio: file,{{recording}};
client_id: my-first-recording
chapter: 4
HTTP 201
[Captures]
entry: jsonpath "$.id"
[Asserts]
jsonpath "$.book_id" == "{{book}}"
jsonpath "$.client_id" == "my-first-recording"
jsonpath "$.chapter" == "4"
jsonpath "$.transcript" not isEmpty
jsonpath "$.takeaways" isList
jsonpath "$.mood" isString
jsonpath "$.recap_available" isBoolean


# Sent again, it is the same entry. This costs nothing
POST {{address}}/v1/books/{{book}}/entries
Authorization: Bearer {{token}}
[Multipart]
audio: file,{{recording}};
client_id: my-first-recording
HTTP 200
[Asserts]
jsonpath "$.id" == "{{entry}}"


# The book knows about it
GET {{address}}/v1/books
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$[0].entry_count" == 1
jsonpath "$[0].last_chapter" == "4"
jsonpath "$[0].last_read_at" isIsoDate
