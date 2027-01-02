# A guest adds an email, and then opens the same journal on a second device.
POST {{address}}/v1/readers
HTTP 201
[Captures]
phone: jsonpath "$.token" redact
# A new email in each run, so that it has no journal yet
name: jsonpath "$.reader_id"


POST {{address}}/v1/readers
HTTP 201
[Captures]
laptop: jsonpath "$.token" redact


# A guest has no email
GET {{address}}/v1/me/login
Authorization: Bearer {{phone}}
HTTP 200
[Asserts]
jsonpath "$.email" == null


# On a laptop, the fake sends nothing, and the code is always the same
POST {{address}}/v1/me/login/code
Authorization: Bearer {{phone}}
{ "email": "{{name}}@example.com", "language": "hi" }
HTTP 204


# The next one has to wait a minute
POST {{address}}/v1/me/login/code
Authorization: Bearer {{phone}}
{ "email": "{{name}}@example.com" }
HTTP 429
[Asserts]
header "Retry-After" exists
jsonpath "$.error.retry" == true


POST {{address}}/v1/me/login
Authorization: Bearer {{phone}}
{ "email": "{{name}}@example.com", "code": "000000" }
HTTP 422
[Asserts]
jsonpath "$.error.code" == "code_wrong"


POST {{address}}/v1/me/login
Authorization: Bearer {{phone}}
{ "email": "{{name}}@example.com", "code": "123456" }
HTTP 200
[Asserts]
jsonpath "$.email" endsWith "…@example.com"
jsonpath "$.joined" == false
jsonpath "$.needs_yes" == null


# The second device opens the same journal
POST {{address}}/v1/me/login/code
Authorization: Bearer {{laptop}}
{ "email": "{{name}}@example.com" }
HTTP 204


POST {{address}}/v1/me/login
Authorization: Bearer {{laptop}}
{ "email": "{{name}}@example.com", "code": "123456" }
HTTP 200
[Asserts]
jsonpath "$.joined" == true


# A third device has a book already, so nothing changes without a yes
POST {{address}}/v1/readers
HTTP 201
[Captures]
tablet: jsonpath "$.token" redact


POST {{address}}/v1/books
Authorization: Bearer {{tablet}}
{ "title": "A book from before", "author": "Someone" }
HTTP 201


POST {{address}}/v1/me/login/code
Authorization: Bearer {{tablet}}
{ "email": "{{name}}@example.com" }
HTTP 204


POST {{address}}/v1/me/login
Authorization: Bearer {{tablet}}
{ "email": "{{name}}@example.com", "code": "123456" }
HTTP 200
[Asserts]
jsonpath "$.joined" == false
jsonpath "$.needs_yes.books" == 1


# After the yes, the phone has the book too
POST {{address}}/v1/me/login
Authorization: Bearer {{tablet}}
{ "email": "{{name}}@example.com", "code": "123456", "join": true }
HTTP 200
[Asserts]
jsonpath "$.joined" == true
jsonpath "$.needs_yes" == null


GET {{address}}/v1/books
Authorization: Bearer {{phone}}
HTTP 200
[Asserts]
jsonpath "$[0].title" == "A book from before"


# The phone is lost
DELETE {{address}}/v1/me/login/others
Authorization: Bearer {{laptop}}
HTTP 204


GET {{address}}/v1/me
Authorization: Bearer {{phone}}
HTTP 401


# Logging out keeps the journal
DELETE {{address}}/v1/me/login
Authorization: Bearer {{laptop}}
HTTP 204


GET {{address}}/v1/me
Authorization: Bearer {{laptop}}
HTTP 401


# It opens again with the same email
POST {{address}}/v1/readers
HTTP 201
[Captures]
new_phone: jsonpath "$.token" redact


POST {{address}}/v1/me/login/code
Authorization: Bearer {{new_phone}}
{ "email": "{{name}}@example.com" }
HTTP 204


POST {{address}}/v1/me/login
Authorization: Bearer {{new_phone}}
{ "email": "{{name}}@example.com", "code": "123456" }
HTTP 200
[Asserts]
jsonpath "$.joined" == true


GET {{address}}/v1/books
Authorization: Bearer {{new_phone}}
HTTP 200
[Asserts]
jsonpath "$[0].title" == "A book from before"


DELETE {{address}}/v1/me
Authorization: Bearer {{new_phone}}
HTTP 204
