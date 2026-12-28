# A new guest starts, and changes their settings.
POST {{address}}/v1/readers
HTTP 201
[Captures]
# Hidden when the answers are shown
token: jsonpath "$.token" redact
[Asserts]
jsonpath "$.reader_id" isUuid


# Everyone starts on Automatic
GET {{address}}/v1/me
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$.language" == null
jsonpath "$.script" == null


# Change one setting. The other stays as it was
PATCH {{address}}/v1/me
Authorization: Bearer {{token}}
{ "language": "hi-IN", "voice": "man" }
HTTP 200
[Asserts]
jsonpath "$.language" == "hi-IN"
jsonpath "$.script" == null
jsonpath "$.voice" == "man"


# It was saved
GET {{address}}/v1/me
Authorization: Bearer {{token}}
HTTP 200
[Asserts]
jsonpath "$.language" == "hi-IN"


# A language we do not have changes nothing
PATCH {{address}}/v1/me
Authorization: Bearer {{token}}
{ "language": "xx-XX" }
HTTP 422
[Asserts]
jsonpath "$.error.code" == "invalid_input"
jsonpath "$.error.retry" == false


# Delete everything. The token stops working at once
DELETE {{address}}/v1/me
Authorization: Bearer {{token}}
HTTP 204


GET {{address}}/v1/me
Authorization: Bearer {{token}}
HTTP 401
[Asserts]
jsonpath "$.error.code" == "unauthorized"
