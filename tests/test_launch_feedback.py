"""Feedback regressions using synthetic graphs/providers, never live credentials."""
import copy
import unittest
import uuid
from unittest.mock import patch

import jaclang
from ai.intents import parse_request
from ai.conversation import saved_message, missing_fields
from models.events import ShoppingWorkspace
from models.graph import owned, trip_of, add_need
from harness.agent import handle_request, conversation_context
from server.workflows import workflow, start_new_plan
from server.visits import visit_action, visit_context
from budget.ledger import budget_view, complete_payment, correct_expense, plan_budget_notes
from planning.visits import recommend
from planning.retail import apply_quotes
from tests.test_conversation import chat_user
from tests.test_budget import visit_user, shopper
from tests.test_visits import context, NOW, TRAVEL
from tests.test_retail_visits import STORE, QUOTE, current_plan


class ConversationFeedbackTests(unittest.TestCase):
    def extract(self, text, value, context=None):
        with patch('ai.intents.complete_json', return_value=value):
            return parse_request(text, [], context or {})

    def test_trip_budget_does_not_overwrite_weekly_budget_and_resets(self):
        p = chat_user()
        p.weekly_budget = 90
        with patch('ai.intents.complete_json', return_value={'intent': 'update', 'profile': {'weekly_budget': 30}}):
            reply = handle_request(p, 'I have a $30 budget for this trip', [])
        self.assertEqual(p.weekly_budget, 90)
        self.assertEqual(trip_of(p).budget, 30)
        self.assertEqual(visit_context(p, NOW)['profile']['weekly_budget'], 30)
        self.assertIn('budget for this trip: $30.00', reply)
        start_new_plan(p, str(uuid.uuid4()), NOW)
        self.assertEqual(conversation_context(p)['budget'], 90)
        self.assertEqual(trip_of(p).budget, -1)

    def test_weekly_budget_remains_explicit(self):
        parsed = self.extract('My weekly budget is $70', {'intent': 'update', 'profile': {'weekly_budget': 70}})
        self.assertEqual(parsed['profile']['weekly_budget'], 70)
        self.assertNotIn('trip_budget', parsed)

    def test_no_car_requires_a_real_choice_and_never_assumes_walk(self):
        p = chat_user()
        with patch('ai.intents.complete_json', return_value={'intent': 'update', 'profile': {'transport': ['WALK']}}):
            reply = handle_request(p, "I don't have a car", [])
        self.assertEqual(p.transport, ['BUS'])
        self.assertIn('walk, cycle or take the bus', reply)
        self.assertIn('transport', missing_fields(conversation_context(p)))
        self.assertEqual(visit_context(p, NOW)['profile']['transport'], [])
        workflow(p, 'update_profile', {'transport': ['BIKE']}, NOW)
        self.assertNotIn('transport', missing_fields(conversation_context(p)))
        self.assertEqual(p.transport, ['BIKE'])
        explicit = self.extract('No car, I can take the bus', {'intent': 'update', 'profile': {'transport': ['BUS']}})
        self.assertFalse(explicit['transport_question'])

    def test_time_reply_never_replays_a_stale_address_selection(self):
        p = chat_user()
        p.home_address = 'Confirmed synthetic starting point'
        p.location = {'lat': 42, 'lon': -83, 'id': 'test'}
        with patch('ai.intents.complete_json', return_value={'intent': 'update', 'address_choice': 2, 'profile': {'free_windows': ['SAT 14:00-17:00']}}):
            reply = handle_request(p, 'Saturday 2-5pm', [])
        self.assertEqual(p.free_windows, ['SAT 14:00-17:00'])
        self.assertEqual(p.home_address, 'Confirmed synthetic starting point')
        self.assertNotIn('address selection', reply)
        parsed = self.extract('2', {'intent': 'update', 'address_choice': 2}, {'address_pending': True})
        self.assertEqual(parsed['address_choice'], 2)

    def test_vague_afternoon_does_not_silently_reuse_an_old_window(self):
        p = chat_user()
        p.free_windows = ['MON 09:00-10:00']
        with patch('ai.intents.complete_json', return_value={'intent': 'update', 'profile': {'free_windows': ['SAT 12:00-17:00']}}):
            reply = handle_request(p, 'Saturday afternoon', [])
        self.assertIn('start and end times', reply)
        self.assertEqual(p.free_windows, ['MON 09:00-10:00'])
        self.assertIn('free_windows', missing_fields(conversation_context(p)))
        self.assertEqual(visit_context(p, NOW)['profile']['free_windows'], [])
        workflow(p, 'update_profile', {'free_windows': ['SAT 14:00-17:00']}, NOW)
        self.assertNotIn('free_windows', missing_fields(conversation_context(p)))

    def test_afternoon_tea_does_not_invent_a_time_question(self):
        result = self.extract('Buy afternoon tea', {'intent': 'update', 'needs': [{'category': 'tea'}]})
        self.assertFalse(result['time_question'])

    def test_recipe_request_keeps_its_address_and_profile_updates(self):
        from tests.test_recipes import SHAKSHUKA
        p = chat_user()
        location = {'id': 'synthetic', 'address': 'Synthetic landmark', 'lat': 42, 'lon': -83, 'precision': 'amenity', 'confidence': 1}
        proposal = {'intent': 'recipe', 'dish': 'Shakshuka', 'address': 'Synthetic landmark', 'trip_budget': 20}
        with patch('ai.intents.complete_json', return_value=proposal), \
             patch('server.workflows.geocode', return_value=[location]), \
             patch('server.recipes.search', return_value=[SHAKSHUKA]), \
             patch('server.recipes.lookup', return_value=SHAKSHUKA):
            reply = handle_request(p, 'Cook Shakshuka, starting at Synthetic landmark, with $20', [])
        self.assertEqual(p.home_address, location['address'])
        self.assertEqual(trip_of(p).budget, 20)
        self.assertEqual(owned(p, ShoppingWorkspace).recipe_draft['name'], 'Shakshuka')
        self.assertIn('Nothing is added until you confirm', reply)

    def test_saved_summary_has_no_python_arrays(self):
        text = saved_message({'profile': {'transport': ['BUS', 'WALK'], 'free_windows': ['SAT 14:00-17:00']}, 'needs': []}, 'en')
        self.assertIn('travel by bus, walk', text)
        self.assertNotIn('[', text)

    def test_full_list_rejection_does_not_partially_save_new_constraints(self):
        from app_settings import get_settings
        p = chat_user()
        p.weekly_budget = 90
        for i in range(get_settings()['max_active_needs']):
            add_need(p, {'type': 'synthetic-item-' + str(i), 'qty': 1})
        proposal = {'intent': 'update', 'trip_budget': 30, 'needs': [{'category': 'rice'}]}
        with patch('ai.intents.complete_json', return_value=proposal), self.assertRaises(ValueError):
            handle_request(p, 'Add rice, with $30 for this trip', [])
        self.assertEqual(p.weekly_budget, 90)
        self.assertIsNone(trip_of(p))

    def test_setup_validation_is_atomic(self):
        p = chat_user()
        with self.assertRaises(ValueError):
            workflow(p, 'update_profile', {'trip_budget': 35, 'transport': []}, NOW)
        self.assertIsNone(trip_of(p))
        self.assertEqual(p.transport, ['BUS'])


class MissingPaymentTests(unittest.TestCase):
    def purchase(self, paid=''):
        p = visit_user(NOW)
        plan = owned(p, ShoppingWorkspace).visit_plans[0]
        visit_action(p, {'key': plan['key'], 'action': 'accept', 'acknowledge_unknowns': True}, NOW)
        visit_action(p, {'key': plan['key'], 'action': 'outcome', 'category': 'rice', 'outcome': 'PURCHASED', 'bought_qty': 2, 'actual_paid': paid}, NOW)
        return p, plan

    def test_missing_amount_is_unknown_not_a_complete_zero_total(self):
        p, plan = self.purchase()
        view = budget_view(p, NOW)
        self.assertEqual(view['spent'], 0)
        self.assertFalse(view['complete'])
        self.assertEqual(view['missing_count'], 1)
        self.assertIsNone(view['remaining'])
        self.assertEqual(len(view['missing_payments']), 1)
        self.assertEqual(plan_budget_notes(p, [{'key': 'x', 'status': 'PROPOSED', 'total': 99}], NOW), {})

    def test_later_receipt_survives_new_trip_and_retries_do_not_double_count(self):
        p, plan = self.purchase()
        entry_id = budget_view(p, NOW)['missing_payments'][0]['id']
        start_new_plan(p, str(uuid.uuid4()), NOW)
        self.assertEqual(len(owned(p, ShoppingWorkspace).visit_history), 1)
        data = {'id': entry_id, 'amount': '6.25'}
        complete_payment(p, data, NOW)
        complete_payment(p, data, NOW)
        view = budget_view(p, NOW)
        self.assertTrue(view['complete'])
        self.assertEqual(view['spent'], 6.25)
        self.assertEqual(view['remaining'], 43.75)
        self.assertEqual(len(view['entries']), 1)
        self.assertEqual(owned(p, ShoppingWorkspace).visit_history[0]['reported_paid_usd'], 6.25)
        with self.assertRaises(ValueError):
            complete_payment(p, {'id': entry_id, 'amount': '7.25'}, NOW)
        with self.assertRaises(ValueError):
            complete_payment(shopper(), data, NOW)

    def test_zero_is_only_known_when_user_explicitly_records_zero(self):
        p, plan = self.purchase()
        entry_id = budget_view(p, NOW)['missing_payments'][0]['id']
        for value in ['', -2, 'nan', 'inf', True, 10001]:
            with self.assertRaises(ValueError):
                complete_payment(p, {'id': entry_id, 'amount': value}, NOW)
        self.assertIsNone(plan['items'][0]['actual_paid'])
        complete_payment(p, {'id': entry_id, 'amount': 0}, NOW)
        view = budget_view(p, NOW)
        self.assertEqual(view['missing_count'], 0)
        self.assertEqual(view['remaining'], 50)
        self.assertEqual(plan['items'][0]['actual_paid'], 0)

    def test_receipt_correction_updates_archived_trip_and_ledger_together(self):
        p, plan = self.purchase('8.50')
        entry_id = budget_view(p, NOW)['entries'][0]['id']
        start_new_plan(p, str(uuid.uuid4()), NOW)
        correct_expense(p, {'id': entry_id, 'amount': '7.25'}, NOW)
        self.assertEqual(budget_view(p, NOW)['spent'], 7.25)
        archived = owned(p, ShoppingWorkspace).visit_history[0]
        self.assertEqual(archived['reported_paid_usd'], 7.25)
        self.assertEqual(archived['items'][0]['actual_paid'], 7.25)

    def test_old_missing_purchase_does_not_block_next_weeks_budget(self):
        p, plan = self.purchase()
        view = budget_view(p, '2030-01-08T10:00:00-05:00')
        self.assertEqual(view['missing_count'], 0)
        self.assertEqual(len(view['missing_payments']), 1)
        self.assertEqual(view['remaining'], 50)


class StoreAndFareTests(unittest.TestCase):
    def test_bus_user_estimate_is_used_and_unknown_is_not_zero(self):
        ctx = context()
        ctx['profile']['tax_rate'] = 0
        base = current_plan(ctx=ctx)
        base['route']['mode'] = 'BUS'
        base['route']['cost'] = None
        base['route']['notice'] = 'Synthetic timetable; live fares unknown.'
        lookup = {'rows': {'rice': [copy.deepcopy(QUOTE)]}, 'errors': {}}
        for fare in [-1, 0, 3]:
            ctx['profile']['transport_cost'] = fare
            result = apply_quotes(copy.deepcopy(base), lookup, ctx, NOW)
            self.assertEqual(result['transport_estimate'], None if fare < 0 else fare)
            self.assertEqual(result['estimated_total'], None if fare < 0 else result['current_subtotal'] + fare)

    def test_filter_applies_before_bounded_selection_and_never_substitutes(self):
        ctx = context()
        ctx['store_filter'] = 'Meijer'
        other = dict(STORE, id='unrelated', name='Target', source='geoapify', product_access=False)
        wanted = dict(STORE, id='wanted', name='Meijer - Synthetic', source='geoapify', product_access=False)
        with patch('planning.visits.nearby_with_history', return_value={'stores': [other, wanted], 'notices': []}), \
             patch('planning.visits.store_details', side_effect=lambda s: s), \
             patch('planning.visits.route', return_value=TRAVEL):
            result = recommend(ctx, NOW)
        self.assertEqual(result['checked_stores'], 1)
        self.assertEqual(result['nearby_count'], 2)
        self.assertTrue(all(p['store']['id'] == 'wanted' for p in result['plans']))
        self.assertTrue(all(p.get('estimated_total') is None for p in result['plans']))
        ctx['store_filter'] = 'Not a real store'
        with patch('planning.visits.nearby_with_history', return_value={'stores': [other, wanted], 'notices': []}), \
             patch('planning.visits.store_details') as details:
            result = recommend(ctx, NOW)
        self.assertEqual(result['plans'], [])
        details.assert_not_called()
        self.assertTrue(any('preference was not relaxed' in n for n in result['notices']))

    def test_filter_change_invalidates_old_options_and_new_trip_clears_it(self):
        p = visit_user(NOW)
        plan = owned(p, ShoppingWorkspace).visit_plans[0]
        workflow(p, 'select_store', {'name': 'Meijer'}, NOW)
        self.assertEqual(plan['status'], 'CANCELLED')
        self.assertEqual(visit_context(p, NOW)['store_filter'], 'Meijer')
        start_new_plan(p, str(uuid.uuid4()), NOW)
        self.assertEqual(visit_context(p, NOW)['store_filter'], '')


if __name__ == '__main__':
    unittest.main()
