# Is the backend running, and can it reach its database?
GET {{address}}/health
HTTP 200
[Asserts]
jsonpath "$.status" == "ok"
jsonpath "$.database" == "ok"
