"""Synthetic public-demo, receipt and recipe states used only by browser checks."""
import json;
import copy;
import uuid;
import from unittest.mock { patch }
import from tests.test_conversation { chat_user }
import from tests.test_budget { visit_user }
import from tests.test_visits { NOW }
import from tests.test_recipes { SHAKSHUKA }
import from models.events { ShoppingWorkspace }
import from models.graph { owned }
import from server.shopping { shopping_operation }
import from server.visits { visit_action }
import from server.workflows { start_new_plan }

with entry {
    empty = chat_user();
    plain = copy.deepcopy(shopping_operation(empty, "view", {}, NOW));
    with patch("server.recipes.lookup", return_value=SHAKSHUKA) {
        recipe = copy.deepcopy(shopping_operation(empty, "recipe_open", {"id":"52963"}, NOW));
    }
    shopping_operation(empty, "recipe_close", {}, NOW);
    listed = copy.deepcopy(shopping_operation(empty, "save_interest", {"category":"rice", "qty":1}, NOW));
    p = visit_user(NOW);
    plan = owned(p, ShoppingWorkspace).visit_plans[0];
    visit_action(p, {"key":plan["key"], "action":"accept", "acknowledge_unknowns":True}, NOW);
    visit_action(p, {"key":plan["key"], "action":"outcome", "category":"rice", "outcome":"PURCHASED", "bought_qty":2, "actual_paid":""}, NOW);
    start_new_plan(p, str(uuid.uuid4()), NOW);
    p.home_address = ""; p.location = {};
    missing = copy.deepcopy(shopping_operation(p, "view", {}, NOW));
    paid = shopping_operation(p, "expense_complete", {"id":missing["budget"]["missing_payments"][0]["id"], "amount":6.25}, NOW);
    print(json.dumps({"empty":plain, "recipe":recipe, "listed":listed, "missing":missing, "paid":paid}));
}
