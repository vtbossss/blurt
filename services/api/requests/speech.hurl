# Turn a recording into a journal entry. With the real Sarvam, this uses credits.
POST {{address}}/v1/readers
HTTP 201
[Captures]
token: jsonpath "$.token" redact


# A book to talk about
POST {{address}}/v1/books
Authorization: Bearer {{token}}
{ "title": "Godan", "author": "Premchand" }
HTTP 201
[Captures]
book: jsonpath "$.id"


# A file that is not a recording. Refused before Sarvam hears anything
POST {{address}}/v1/books/{{book}}/entries
Authorization: Bearer {{token}}
[Multipart]
audio: file,health.hurl;
client_id: not-a-recording
HTTP 422
[Asserts]
jsonpath "$.error.code" == "audio_unreadable"


# This reader likes English letters
PATCH {{address}}/v1/me
Authorization: Bearer {{token}}
{ "script": "latin" }
HTTP 200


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
jsonpath "$.language" matches "^[a-z]{2,3}-IN$"
jsonpath "$.transcript_shown" not isEmpty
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


# A thought that they typed. It is an entry like any other
POST {{address}}/v1/books/{{book}}/entries
Authorization: Bearer {{token}}
[Multipart]
text: mujhe uske bhai pe bharosa nahi hai
client_id: my-first-typed-entry
HTTP 201
[Captures]
typed: jsonpath "$.id"
[Asserts]
jsonpath "$.language" == "hi-IN"
jsonpath "$.transcript_shown" == "mujhe uske bhai pe bharosa nahi hai"
jsonpath "$.typed" == true


# Only the recording is needed for the rest
DELETE {{address}}/v1/entries/{{typed}}
Authorization: Bearer {{token}}
HTTP 204


# Where they stopped. It is optional, and moves the bar of the book
PATCH {{address}}/v1/entries/{{entry}}
Authorization: Bearer {{token}}
{ "page": 120 }
HTTP 200
[Asserts]
jsonpath "$.page" == 120


# How many pages their own copy has
PATCH {{address}}/v1/books/{{book}}
Authorization: Bearer {{token}}
{ "pages": 288 }
HTTP 200
[Asserts]
jsonpath "$.page" == 120
jsonpath "$.pages" == 288


# The book knows about it
GET {{address}}/v1/books
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$[0].entry_count" == 1
jsonpath "$[0].last_chapter" == "4"
jsonpath "$[0].last_read_at" isIsoDate


# The entry is in the list
GET {{address}}/v1/books/{{book}}/entries
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$" count == 1
jsonpath "$[0].id" == "{{entry}}"


# Correct the takeaways. The chapter stays as it was
PATCH {{address}}/v1/entries/{{entry}}
Authorization: Bearer {{token}}
{ "takeaways": ["Uska bhai kuch chhupa raha hai"] }
HTTP 200
[Asserts]
jsonpath "$.takeaways" count == 1
jsonpath "$.takeaways[0]" == "Uska bhai kuch chhupa raha hai"
jsonpath "$.chapter" == "4"


# Next time they open the book, a recap of it
POST {{address}}/v1/books/{{book}}/recaps
Authorization: Bearer {{token}}
{ "scope": "recent" }
HTTP 201
[Captures]
recap: jsonpath "$.id"
[Asserts]
jsonpath "$.book_id" == "{{book}}"
jsonpath "$.text_shown" not isEmpty
jsonpath "$.seconds" > 1
jsonpath "$.audio_url" == "/v1/recaps/{{recap}}/audio"


# Opened again, it is the same recap. This costs nothing
POST {{address}}/v1/books/{{book}}/recaps
Authorization: Bearer {{token}}
{ "scope": "recent" }
HTTP 200
[Asserts]
jsonpath "$.id" == "{{recap}}"


# The whole book. After one entry, it says the same
POST {{address}}/v1/books/{{book}}/recaps
Authorization: Bearer {{token}}
{ "scope": "whole_book" }
HTTP 201
[Asserts]
jsonpath "$.scope" == "whole_book"
jsonpath "$.id" != "{{recap}}"


# Its sound
GET {{address}}/v1/recaps/{{recap}}/audio
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
header "Content-Type" == "audio/mpeg"
bytes count > 1000


# Say what did not sound right. Only these three reasons work: too_formal, odd_voice and
# not_what_i_said. This sends a wrong one on purpose, so trying the live backend never counts as a
# real reader's answer
POST {{address}}/v1/recaps/{{recap}}/feedback
Authorization: Bearer {{token}}
{ "reason": "only_trying" }
HTTP 422
[Asserts]
jsonpath "$.error.code" == "invalid_input"


# See what the book says about the entry. We do not know this book, so it asks a question from their
# own journal. For some journals there is nothing to ask
POST {{address}}/v1/books/{{book}}/checks
Authorization: Bearer {{token}}
{ "entry_id": "{{entry}}" }
HTTP 200
[Asserts]
jsonpath "$.kind" matches "question|nothing"
jsonpath "$.photos_left" isInteger


# A photo of a page. This is not one, on purpose: only photos reach Sarvam, so it costs nothing
POST {{address}}/v1/books/{{book}}/checks/photo
Authorization: Bearer {{token}}
[Multipart]
photo: file,beep.wav; image/jpeg
HTTP 422
[Asserts]
jsonpath "$.error.code" == "photo_unreadable"


# Delete the entry. Then it is gone, and so is the recap made from it
DELETE {{address}}/v1/entries/{{entry}}
Authorization: Bearer {{token}}
HTTP 204


DELETE {{address}}/v1/entries/{{entry}}
Authorization: Bearer {{token}}
HTTP 404
[Asserts]
jsonpath "$.error.code" == "not_found"


GET {{address}}/v1/recaps/{{recap}}/audio
Authorization: Bearer {{token}}
HTTP 404
[Asserts]
jsonpath "$.error.code" == "not_found"
