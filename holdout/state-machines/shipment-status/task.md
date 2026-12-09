Add transition(shipment, action, role) for a shipment `{status}`. Return `{status}`.

Warehouse packs a created shipment (created → packed) and ships a packed one (packed → shipped). The system delivers a shipped shipment (shipped → delivered). The customer may cancel a created or packed shipment (→ cancelled). A shipped shipment cannot be cancelled.

If another role could do this action from this status, raise FORBIDDEN. If nobody can, raise ILLEGAL_TRANSITION.
