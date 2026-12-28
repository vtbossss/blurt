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
