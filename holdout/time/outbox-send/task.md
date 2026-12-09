Add publish(store, bus). The store key "outbox" is a list of `{id, created_at, status, body}`. Send every message whose status is "pending", in order of created_at ascending, breaking ties by id ascending as strings. bus.send(id, body) sends one message. Mark each sent message as "sent" and save the list back.

A second publish sends nothing when everything is already sent. Do not send a message that is already sent. Return `{sent: [ids...]}` in the order you sent them.
