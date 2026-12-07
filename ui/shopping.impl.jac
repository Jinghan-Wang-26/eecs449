"""Server calls for the shopping panel. `operate` reports success so multi-step
flows (recording several purchases) can stop at the first failure."""

impl ShoppingPanel.operate(action: str, data: dict, source: str = "") -> bool {
    if request_lock.current {
        if action == "view" { refresh_queued = source or "refresh"; }
        return False;
    }
    request_lock.current = True;
    busy = True; active_action = action;
    ok = False;
    try {
        result = root spawn ShoppingAction(action=action, data=data);
        if not result.reports or len(result.reports) == 0 {
            notice = "No response from shopping tools.";
        } else {
            payload = result.reports[0];
            if payload["error"] {
                notice = payload["error"];
                error_notice = payload["error"];
            } else {
                error_notice = "";
                # Tell the chat what its reply changed, so it can show a change card.
                if source == "chat" and snapshot.get("workspace") {
                    changes = describe_changes(snapshot, payload);
                    if len(changes) > 0 {
                        window.dispatchEvent(new(CustomEvent, "workspace-changed", {"detail": changes}));
                    }
                }
                snapshot = payload;
                notice = payload["message"] or ("Checked " + payload["checked_at"]);
                ok = True;
            }
        }
    } except Exception {
        failure = "The shopping request failed. Check your connection and try again.";
        notice = failure;
        error_notice = failure;
    }
    request_lock.current = False;
    busy = False; active_action = "";
    return ok;
}

impl ShoppingPanel.save(e: FormEvent) -> None {
    e.preventDefault();
    ok = await operate("save_interest", {"category": category.strip().lower(), "kind": "NEED", "qty": quantity,
        "target_price": "0", "replenishment_days": "0", "last_purchased_at": ""});
    if ok { category = ""; quantity = "1"; document.getElementById("quick-item")?.focus({"preventScroll": True}); }
}
