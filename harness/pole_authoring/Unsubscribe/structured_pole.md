that implements the HTTP API specified by the following OpenAPI 3.2.0 contract:

```yaml
openapi: 3.2.0
info:
  title: UnsubscribeApp
  description: UnsubscribeApp provides a simple endpoint to decide whether a user requested to be unsubscribed from a mailing list
  version: 1.0.11
paths:
  /decideUnsubscribe:
    post:
      summary: Expects a raw E-Mail from a user (i.e. reply to a mailing list) and returns whether the user who sent the email should be unsubscribed together with the user's E-Mail address. Emails requesting to be unsubscribed are expected to contain related keywords or phrases such as "unsubscribe", "remove me", "deregister me", "stop sending me", or "delete me".
      requestBody:
        required: true
        content:
          text/plain:
            schema:
              type: string
            examples:
              example1:
                summary: Neutral reply
                value: |
                  MIME-Version:1.0
                  In-Reply-To:<CAL5Lp9Xyo0mEQ6-c1yAQ+SuKXrT4Xu5y-7BnvnGS4RMjZOBJ=g@mail.gmail.com>
                  From:Chris <c@sigparser.com>
                  Date:Wed, 9 Jan 2019 08:36:15 -0800
                  Message-ID:<CABxEEoizOPyCLkq4+FBGNaw7KC2TJDfTZF5dp8xD9aFjDQoL+Q@mail.gmail.com>
                  Subject:Re:food for thought
                  To:Paul <p@sigparser.com>
                  Content-Type:multipart/related; boundary="000000000000382db9057f0910d6"

                  --000000000000382db9057f0910d6
                  Content-Type:multipart/alternative; boundary="000000000000382db0057f0910d5"

                  --000000000000382db0057f0910d5
                  Content-Type:text/plain; charset="UTF-8"
                  Content-Transfer-Encoding:quoted-printable

                  Ok.  Just a thought.  Got it.

                  --000000000000382db0057f0910d5
                  Content-Type:text/html; charset="UTF-8"
                  Content-Transfer-Encoding:quoted-printable

                  <div><div dir=3D"auto">Ok.=C2=A0 Just a thought.=C2=A0 Got it. =C2=A0</div>=
                  </div><div><br><div class=3D"gmail_quote"><div dir=3D"ltr">On Wed, Jan 9, 2=
              example2:
                summary: Unsubscribe request
                value: |
                  MIME-Version:1.0
                  In-Reply-To:<CAJ5Lp8Xyo0mEQ6-c1yAQ+SuKXrT4Xu5y-7BnvnGS4RMjZOBJ=g@mail.gmail.com>
                  From:Alex <alex@example.com>
                  Date:Thu, 10 Jan 2019 14:21:11 -0800
                  Message-ID:<CABxEEoizOPyCLkq4+FBGNaw7KC2TJDfTZF5dp8xD9aFjDQoL+R@mail.gmail.com>
                  Subject:Re:Newsletter Subscription
                  To:Paul <p@sigparser.com>
                  Content-Type:multipart/alternative; boundary="000000000000382db0057f0910d7"

                  --000000000000382db0057f0910d7
                  Content-Type:text/plain; charset="UTF-8"
                  Content-Transfer-Encoding:quoted-printable

                  Please unsubscribe me from this mailing list.

                  --000000000000382db0057f0910d7
                  Content-Type:text/html; charset="UTF-8"
                  Content-Transfer-Encoding:quoted-printable
                  <div>Please unsubscribe me from this mailing list.</div>
                  --000000000000382db0057f0910d7--
      responses:
        '200':
          description: Decision made
          content:
            application/json:
              schema:
                type: object
                properties:
                  email:
                    type: string
                    example: c@sigparser.com
                  unsubscribe:
                    type: boolean
                    example: true
```
