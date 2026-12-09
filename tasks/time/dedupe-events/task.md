accept_event(event, clock, store, sink) drops a duplicate too late. An event is `{id, body}`. Accept it the first time its id is seen: store the clock.now() under the id, call sink.push(event), and return `{accepted: true}`.

If the same id arrives again while clock.now() is strictly less than the stored time plus WINDOW_MS (60000), return `{accepted: false}` and do not push. At exactly 60000 ms later, accept it again and push. Use clock.now(), not a timestamp on the event. WINDOW_MS lives in limits and other code imports it, so leave that constant at 60000.
