Clarification:
- register a service: POST with serviceId and token
- the token identifies the service on later calls
- a registered service must appear when queried by its token
---
Clarification:
- POST /heartbeat with JSON {serviceId, token} stores or updates a service record keyed by serviceId together with its token, recording the current time as its last notification, and returns 200 without raising a 500
- the overview endpoint is POST /services with a JSON body {token} (a POST, not a GET); return 200 with a JSON array of {serviceId, lastNotification} for every service registered under a matching token
- the same serviceId registered under two different tokens is two distinct records; a query returns exactly the services registered with the supplied token
- a token with no services returns an empty array with 200, not a 500
---
Clarification:
- store each heartbeat keyed by the pair (serviceId, token), so the same serviceId sent with two different tokens becomes two separate records and neither overwrites the other
- POST /services with {token} returns 200 with a JSON array of {serviceId, lastNotification} for every record whose stored token equals the request token, and an empty array (still 200) for a token with no records
- because the same serviceId is registered under two different tokens, a query with the first token must still return that serviceId
- POST /heartbeat with {serviceId, token} inserts or updates the record and returns 200 without raising a 500
