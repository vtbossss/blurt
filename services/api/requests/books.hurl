# Search for a book, and keep some. A search is empty if Open Library is down, so only its shape
# is checked.
POST {{address}}/v1/readers
HTTP 201
[Captures]
token: jsonpath "$.token" redact


GET {{address}}/v1/books/search?q=Godan
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$" isList


GET {{address}}/v1/books/search?q=The%20White%20Tiger
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$" isList


# गोदान
GET {{address}}/v1/books/search?q=%E0%A4%97%E0%A5%8B%E0%A4%A6%E0%A4%BE%E0%A4%A8
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$" isList


# Nothing to search for
GET {{address}}/v1/books/search?q=
Authorization: Bearer {{token}}
HTTP 422
[Asserts]
jsonpath "$.error.code" == "invalid_input"


# Some to start with
GET {{address}}/v1/books/popular
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$" count == 20
jsonpath "$[0].cover_url" isString


# Nothing saved yet
GET {{address}}/v1/books
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$" isEmpty


# Add a book from a search
POST {{address}}/v1/books
Authorization: Bearer {{token}}
{
  "title": "Godan",
  "author": "Premchand",
  "cover_url": "https://covers.openlibrary.org/b/id/12069261-M.jpg",
  "catalogue_id": "/works/OL26112603W"
}
HTTP 201
[Captures]
godan: jsonpath "$.id"
[Asserts]
jsonpath "$.id" isUuid
jsonpath "$.title" == "Godan"
jsonpath "$.last_read_at" == null
jsonpath "$.entry_count" == 0


# The same book again gives back the first
POST {{address}}/v1/books
Authorization: Bearer {{token}}
{ "title": "Godan", "author": "Premchand", "catalogue_id": "/works/OL26112603W" }
HTTP 200
[Asserts]
jsonpath "$.id" == "{{godan}}"


# Its cover. We have a copy, or send the phone on to Open Library
GET {{address}}/v1/covers/999999999999.jpg
HTTP 302


# Add one by hand
POST {{address}}/v1/books
Authorization: Bearer {{token}}
{ "title": "ചെമ്മീൻ", "author": "തകഴി" }
HTTP 201
[Asserts]
jsonpath "$.cover_url" == null
jsonpath "$.catalogue_id" == null


# Both are there, newest first
GET {{address}}/v1/books
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$" count == 2
jsonpath "$[0].title" == "ചെമ്മീൻ"
jsonpath "$[1].id" == "{{godan}}"


# Someone may not know the author
POST {{address}}/v1/books
Authorization: Bearer {{token}}
{ "title": "A book without an author" }
HTTP 201
[Asserts]
jsonpath "$.author" == ""


# But a book needs a title
POST {{address}}/v1/books
Authorization: Bearer {{token}}
{ "author": "Premchand" }
HTTP 422
[Asserts]
jsonpath "$.error.code" == "invalid_input"
