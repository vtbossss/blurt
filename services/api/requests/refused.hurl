# What strangers must not be able to do. It saves nothing and costs nothing.
GET {{address}}/v1/me
HTTP 401
[Asserts]
jsonpath "$.error.code" == "unauthorized"


GET {{address}}/v1/me
Authorization: Bearer not-a-real-token
HTTP 401
[Asserts]
jsonpath "$.error.code" == "unauthorized"


PATCH {{address}}/v1/me
{ "language": "hi-IN" }
HTTP 401


# Refused before Sarvam hears anything
POST {{address}}/v1/transcripts
[Multipart]
audio: file,beep.wav;
HTTP 401
[Asserts]
jsonpath "$.error.code" == "unauthorized"


GET {{address}}/v1/nothing-here
HTTP 404
[Asserts]
jsonpath "$.error.code" == "not_found"
