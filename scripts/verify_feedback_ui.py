"""Feedback UI regressions, with generated synthetic Jac snapshots only."""
import copy
import json
import os
import subprocess
from playwright.sync_api import expect
from verify_e2e import ROOT, JAC
from verify_plan_layout import check_bounds


def verify_feedback_ui(page, context, url):
    result = subprocess.run([str(JAC), 'run', 'scripts/ui_feedback_fixture.jac'], cwd=ROOT,
        env=dict(os.environ, CARTCOMPASS_ENV_LOADED='1', LLM_API_KEY='', GEOAPIFY_API_KEY='',
                 KROGER_CLIENT_ID='', KROGER_CLIENT_SECRET=''),
        text=True, capture_output=True, check=True, timeout=60)
    snapshots = json.loads(result.stdout.strip().splitlines()[-1])
    state = {'snapshot': 'empty', 'hold': None, 'held': None, 'actions': []}

    def fulfill(route, key):
        payload = copy.deepcopy(snapshots[key])
        payload['error'] = ''
        route.fulfill(status=200, json={'data': {'reports': [payload]}})

    def shopping(route):
        body = route.request.post_data_json
        action = body.get('action', 'view')
        state['actions'].append(action)
        if action == state['hold']:
            state['held'] = route
            return
        if action == 'expense_complete':
            assert body['data']['amount'] == '6.25'
            assert body['data']['id'] == snapshots['missing']['budget']['missing_payments'][0]['id']
            state['snapshot'] = 'paid'
        elif action == 'recipe_close':
            state['snapshot'] = 'empty'
        fulfill(route, state['snapshot'])

    page.route('**/walker/ShoppingAction', shopping)
    # External recipe pictures have no role in these interaction tests.
    page.route('https://www.themealdb.com/**', lambda route: route.abort())
    try:
        page.set_viewport_size({'width': 1280, 'height': 900})
        page.reload()
        page.get_by_role('button', name="I'd rather add items myself", exact=True).click()
        expect(page.get_by_role('button', name='Show dish ideas')).to_be_visible()
        expect(page.get_by_label('Trip summary').get_by_role('heading')).to_have_text("Tell me what you need. I'll plan the trip.")
        assert 'recipe_feed' not in state['actions'], state['actions']
        page.get_by_role('button', name='Hide assistant', exact=True).click()
        expect(page.locator('.assistant-panel')).not_to_be_visible()
        page.get_by_role('button', name='Show assistant', exact=True).click()
        expect(page.locator('.assistant-panel')).to_be_visible()
        print('PASS recipes opt in; desktop assistant can be hidden and restored', flush=True)

        # Hold one action open while a completed chat asks the panel to refresh.
        state['hold'] = 'refresh'
        page.get_by_role('button', name='Check for updates', exact=True).click()
        expect(page.get_by_text('Updating your shopping workspace', exact=True)).to_be_visible()
        page.wait_for_timeout(150)  # allow the intercepted request to be delivered
        assert state['held'] is not None
        page.evaluate("window.dispatchEvent(new CustomEvent('shopping-chat-updated', {detail:'chat'}))")
        expect(page.locator('.search-progress')).to_contain_text('seconds elapsed')
        before = state['actions'].count('view')
        state['snapshot'] = 'listed'
        state['hold'] = None
        fulfill(state['held'], 'empty')
        expect(page.locator('.shopping-items .item-name')).to_have_text('rice')
        assert state['actions'].count('view') > before
        print('PASS chat refresh queued while a shopping action is in flight', flush=True)

        # A recipe arriving on the empty first-use screen must be visible and dismissible.
        state['snapshot'] = 'empty'
        page.reload()
        expect(page.locator('.welcome-art')).to_be_visible()
        state['snapshot'] = 'recipe'
        page.evaluate("window.dispatchEvent(new CustomEvent('shopping-chat-updated', {detail:'chat'}))")
        expect(page.get_by_role('dialog', name='Shakshuka')).to_be_visible()
        assert page.locator('#recipe-sheet').evaluate('(el) => el.parentElement === document.body')
        page.get_by_role('button', name='Close recipe', exact=True).click()
        expect(page.locator('#recipe-sheet')).not_to_be_visible()
        page.get_by_role('button', name='Trip history', exact=True).click()
        expect(page.get_by_text('No past trips yet. Completed trips and purchases will appear here.')).to_be_visible()
        print('PASS recipe modal on an empty list, close recovery and history before setup', flush=True)

        state['snapshot'] = 'missing'
        page.reload()
        page.set_viewport_size({'width': 390, 'height': 844})
        page.get_by_role('button', name='Trip history', exact=True).click()
        expect(page.get_by_text('Previous visits and purchases')).to_be_visible()
        expect(page.locator('.workspace-content')).to_contain_text('Paid: not recorded')
        page.get_by_role('button', name='Review spending and missing amounts').click()
        expect(page.locator('.budget-panel')).to_contain_text('Spending is incomplete')
        expect(page.locator('.budget-figures')).to_contain_text('Unknown')
        page.get_by_role('button', name='Add receipt amount').click()
        check_bounds(page, 390, 'missing receipt form')
        page.get_by_label('Missing purchase amount', exact=True).fill('6.25')
        page.get_by_role('button', name='Save receipt amount').click()
        expect(page.locator('.budget-figures')).to_contain_text('$6.25')
        expect(page.locator('.budget-figures')).to_contain_text('$43.75')
        expect(page.get_by_role('button', name='Add receipt amount')).to_have_count(0)
        page.screenshot(path='/tmp/cartcompass-ui/receipt-corrected-390.png', full_page=True, animations='disabled')
        print('PASS missing-price disclosure and receipt completion from an archived trip on mobile', flush=True)
    finally:
        page.unroute('**/walker/ShoppingAction', shopping)
        page.unroute('https://www.themealdb.com/**')
