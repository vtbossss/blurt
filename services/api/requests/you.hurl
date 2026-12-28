# The reader's own page: who they are, and the phrases they pin.
POST {{address}}/v1/readers
HTTP 201
[Captures]
token: jsonpath "$.token" redact


# Everyone starts without a name
GET {{address}}/v1/me/profile
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$.name" == ""
jsonpath "$.card_colours" == null
jsonpath "$.card_picture" == "books"


# Change two fields. The others stay
PATCH {{address}}/v1/me/profile
Authorization: Bearer {{token}}
{ "name": "Hana", "card_colours": "monsoon" }
HTTP 200
[Asserts]
jsonpath "$.name" == "Hana"
jsonpath "$.line" == ""
jsonpath "$.card_colours" == "monsoon"


# Pin a line that they typed
POST {{address}}/v1/pins
Authorization: Bearer {{token}}
{ "client_id": "my-first-pin", "text": "A cow is a wish.", "book_title": "Godan", "book_author": "Premchand" }
HTTP 201
[Captures]
pin: jsonpath "$.id"
[Asserts]
jsonpath "$.entry_id" == null
jsonpath "$.book_title" == "Godan"


# Sent again, it is the same pin
POST {{address}}/v1/pins
Authorization: Bearer {{token}}
{ "client_id": "my-first-pin", "text": "A cow is a wish." }
HTTP 200
[Asserts]
jsonpath "$.id" == "{{pin}}"


PATCH {{address}}/v1/pins/{{pin}}
Authorization: Bearer {{token}}
{ "text": "A cow is his whole dream." }
HTTP 200
[Asserts]
jsonpath "$.text" == "A cow is his whole dream."


GET {{address}}/v1/pins
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$" count == 1


DELETE {{address}}/v1/pins/{{pin}}
Authorization: Bearer {{token}}
HTTP 204


# What someone thinks of Blurt. Only an empty one here, because a real answer has no reader. So on
# the live server, we could not delete it afterwards
POST {{address}}/v1/feedback
Authorization: Bearer {{token}}
{ }
HTTP 422
[Asserts]
jsonpath "$.error.code" == "invalid_input"


# Leave nothing behind
DELETE {{address}}/v1/me
Authorization: Bearer {{token}}
HTTP 204
