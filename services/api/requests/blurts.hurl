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


# Only the author can delete it
DELETE {{address}}/v1/blurts/{{blurt}}
Authorization: Bearer {{asha}}
HTTP 404


DELETE {{address}}/v1/blurts/{{blurt}}
Authorization: Bearer {{hana}}
HTTP 204


GET {{address}}/v1/blurts?after={{newest}}
Authorization: Bearer {{asha}}
HTTP 200
[Asserts]
jsonpath "$.gone" includes "{{blurt}}"
