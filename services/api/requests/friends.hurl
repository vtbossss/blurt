# Two guests become friends with a link, and one of them leaves.
POST {{address}}/v1/readers
HTTP 201
[Captures]
hana: jsonpath "$.token" redact


POST {{address}}/v1/readers
HTTP 201
[Captures]
asha: jsonpath "$.token" redact


# A friend must know who it is
POST {{address}}/v1/invites
Authorization: Bearer {{hana}}
HTTP 409
[Asserts]
jsonpath "$.error.code" == "name_needed"


PATCH {{address}}/v1/me/profile
Authorization: Bearer {{hana}}
{ "name": "Hana" }
HTTP 200


PATCH {{address}}/v1/me/profile
Authorization: Bearer {{asha}}
{ "name": "Asha" }
HTTP 200


POST {{address}}/v1/invites
Authorization: Bearer {{hana}}
HTTP 201
[Captures]
code: jsonpath "$.code" redact


# See who it is from. This changes nothing
POST {{address}}/v1/invites/open
Authorization: Bearer {{asha}}
{ "code": "{{code}}" }
HTTP 200
[Asserts]
jsonpath "$.from_name" == "Hana"


POST {{address}}/v1/invites/accept
Authorization: Bearer {{asha}}
{ "code": "{{code}}" }
HTTP 200
[Captures]
friend: jsonpath "$.friend_id"


GET {{address}}/v1/friends
Authorization: Bearer {{asha}}
HTTP 200
[Asserts]
jsonpath "$" count == 1
jsonpath "$[0].id" == "{{friend}}"
jsonpath "$[0].name" == "Hana"
jsonpath "$[0].reading" isEmpty


# A book that friends do not see
POST {{address}}/v1/books
Authorization: Bearer {{hana}}
{ "title": "Godan", "author": "Premchand" }
HTTP 201
[Captures]
book: jsonpath "$.id"


PATCH {{address}}/v1/books/{{book}}
Authorization: Bearer {{hana}}
{ "hidden_from_friends": true }
HTTP 200
[Asserts]
jsonpath "$.hidden_from_friends" == true


# They read a book together
POST {{address}}/v1/circles
Authorization: Bearer {{asha}}
{ "book": { "title": "Godan", "author": "Premchand" }, "member_ids": ["{{friend}}"] }
HTTP 201
[Captures]
circle: jsonpath "$.id"
[Asserts]
jsonpath "$.name" == null
jsonpath "$.members" count == 1
jsonpath "$.thoughts" isEmpty


# A circle of two has no name of its own
PATCH {{address}}/v1/circles/{{circle}}
Authorization: Bearer {{asha}}
{ "name": "Us" }
HTTP 422


# Only what is in the journal can be shared
POST {{address}}/v1/circles/{{circle}}/thoughts
Authorization: Bearer {{asha}}
{ "thoughts": [{ "entry_id": "00000000-0000-0000-0000-000000000000", "text": "He lied." }] }
HTTP 404


PATCH {{address}}/v1/circles/{{circle}}/thoughts/00000000-0000-0000-0000-000000000000
Authorization: Bearer {{asha}}
{ "hidden": true }
HTTP 404


DELETE {{address}}/v1/circles/{{circle}}/thoughts/00000000-0000-0000-0000-000000000000
Authorization: Bearer {{asha}}
HTTP 404


POST {{address}}/v1/circles/{{circle}}/seen
Authorization: Bearer {{asha}}
HTTP 204


GET {{address}}/v1/circles
Authorization: Bearer {{hana}}
HTTP 200
[Asserts]
jsonpath "$" count == 1
jsonpath "$[0].id" == "{{circle}}"
jsonpath "$[0].started_by_me" == false


DELETE {{address}}/v1/circles/{{circle}}/members/me
Authorization: Bearer {{hana}}
HTTP 204


# Old links stop working
DELETE {{address}}/v1/invites
Authorization: Bearer {{hana}}
HTTP 204


DELETE {{address}}/v1/friends/{{friend}}
Authorization: Bearer {{asha}}
HTTP 204


# Leave nothing behind
DELETE {{address}}/v1/me
Authorization: Bearer {{hana}}
HTTP 204


DELETE {{address}}/v1/me
Authorization: Bearer {{asha}}
HTTP 204
