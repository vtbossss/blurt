# Someone posts a blurt, another person sees it, and it is deleted. Never run this on the live
# server: real people would read it.
POST {{address}}/v1/readers
HTTP 201
[Captures]
hana: jsonpath "$.token" redact


POST {{address}}/v1/readers
HTTP 201
[Captures]
asha: jsonpath "$.token" redact


# What is there now
GET {{address}}/v1/blurts
Authorization: Bearer {{asha}}
HTTP 200
[Captures]
newest: jsonpath "$.newest"
[Asserts]
jsonpath "$.start_again" == false
jsonpath "$.ask_again_in" > 0


# "The cow is his whole dream", in Tamil
POST {{address}}/v1/blurts
Authorization: Bearer {{hana}}
{
  "client_id": "try-1",
  "book": {
    "title": "Godan",
    "author": "Premchand",
    "cover_url": "https://covers.openlibrary.org/b/id/12069261-M.jpg",
    "catalogue_id": "/works/OL26112603W"
  },
  "text": "அந்த பசுதான் அவனுடைய முழு கனவு"
}
HTTP 201
[Captures]
blurt: jsonpath "$.id"
[Asserts]
jsonpath "$.mine" == true
jsonpath "$.language" == "ta-IN"
jsonpath "$.name" isString


# Nothing in it
POST {{address}}/v1/blurts
Authorization: Bearer {{hana}}
{ "client_id": "try-2", "book": { "title": "Godan" }, "text": "" }
HTTP 422
[Asserts]
jsonpath "$.error.code" == "invalid_input"


# The other one gets only what is new
GET {{address}}/v1/blurts?after={{newest}}
Authorization: Bearer {{asha}}
HTTP 200
[Asserts]
jsonpath "$.blurts[0].id" == "{{blurt}}"
jsonpath "$.blurts[0].mine" == false


# Refused, each with its own code
POST {{address}}/v1/blurts
Authorization: Bearer {{hana}}
{ "client_id": "try-3", "book": { "title": "Godan" }, "text": "Call me on 98765 43210" }
HTTP 422
[Asserts]
jsonpath "$.error.code" == "blurt_private"


POST {{address}}/v1/blurts
Authorization: Bearer {{hana}}
{ "client_id": "try-4", "book": { "title": "Godan" }, "text": "You are stupid" }
HTTP 422
[Asserts]
jsonpath "$.error.code" == "blurt_rude"


POST {{address}}/v1/blurts
Authorization: Bearer {{hana}}
{ "client_id": "try-5", "book": { "title": "Godan" }, "text": "Buy now for half the price" }
HTTP 422
[Asserts]
jsonpath "$.error.code" == "blurt_off_topic"


# Only the author can delete it
DELETE {{address}}/v1/blurts/{{blurt}}
Authorization: Bearer {{asha}}
HTTP 404


# Someone felt it too, and takes it back
POST {{address}}/v1/blurts/{{blurt}}/felt
Authorization: Bearer {{asha}}
HTTP 204


GET {{address}}/v1/blurts?after={{newest}}
Authorization: Bearer {{asha}}
HTTP 200
[Asserts]
jsonpath "$.blurts[0].felt" == 1
jsonpath "$.blurts[0].felt_by_me" == true


DELETE {{address}}/v1/blurts/{{blurt}}/felt
Authorization: Bearer {{asha}}
HTTP 204


# Someone reports it, and hides the one who wrote it
POST {{address}}/v1/blurts/{{blurt}}/reports
Authorization: Bearer {{asha}}
{ "reason": "other" }
HTTP 204


POST {{address}}/v1/blurts/{{blurt}}/hide-person
Authorization: Bearer {{asha}}
HTTP 200
[Asserts]
jsonpath "$.gone" includes "{{blurt}}"


DELETE {{address}}/v1/blurts/{{blurt}}
Authorization: Bearer {{hana}}
HTTP 204


GET {{address}}/v1/blurts?after={{newest}}
Authorization: Bearer {{asha}}
HTTP 200
[Asserts]
jsonpath "$.gone" includes "{{blurt}}"
