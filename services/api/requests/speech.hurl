# Turn a recording into text. With the real Sarvam, this uses credits.
POST {{address}}/v1/readers
HTTP 201
[Captures]
token: jsonpath "$.token" redact


# A file that is not a recording. Refused before Sarvam hears anything
POST {{address}}/v1/transcripts
Authorization: Bearer {{token}}
[Multipart]
audio: file,health.hurl;
HTTP 422
[Asserts]
jsonpath "$.error.code" == "audio_unreadable"


POST {{address}}/v1/transcripts
Authorization: Bearer {{token}}
[Multipart]
audio: file,{{recording}};
HTTP 200
[Asserts]
jsonpath "$.text" isString
jsonpath "$.text" not isEmpty
jsonpath "$.language" matches "^[a-z]{2,3}-IN$"
