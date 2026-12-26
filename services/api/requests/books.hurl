# Search for a book. The list is empty if Open Library is down, so only its shape is checked.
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
