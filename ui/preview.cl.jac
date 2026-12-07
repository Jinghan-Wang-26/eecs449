"""Public, local-only walkthrough. It never calls shopping APIs or saves data."""
def:pub SampleTrip -> JsxElement {
    has shown: bool = False, rice: bool = True, eggs: bool = True, compared: bool = False;
    count = (1 if rice else 0) + (1 if eggs else 0);
    return <section className="sample-trip" aria-label="Sample shopping trip">
        <button type="button" aria-expanded={shown} onClick={lambda e: MouseEvent { shown = not shown; }}>{"Close sample" if shown else "Try a sample trip · no account needed"}</button>
        {if shown {
            <div><h2>See how a trip works</h2><p>Illustrative sample only. These stores, prices and routes are fictional. Nothing is saved or ordered.</p>
                <fieldset><legend>1. Choose your shopping list</legend>
                    <label><input type="checkbox" checked={rice} onChange={lambda e: ChangeEvent { rice = e.target.checked; compared = False; }} />Rice · 1 package</label>
                    <label><input type="checkbox" checked={eggs} onChange={lambda e: ChangeEvent { eggs = e.target.checked; compared = False; }} />Eggs · 1 carton</label>
                </fieldset>
                <p>2. Set your starting point, time and travel mode. For this sample: a neighborhood center, Saturday 2–5 pm, walking.</p>
                <button type="button" className="go" disabled={count == 0} onClick={lambda e: MouseEvent { compared = True; }}>Compare sample options</button>
                {if compared {
                    <div aria-live="polite"><h3>3. Compare evidence before choosing</h3><div className="comparison-grid">
                        <article className="comparison-card"><h4>Sample Market A</h4><p>{str(count) + "/" + str(count) + " items with sample prices"}</p><strong>{"$" + Number((4 if rice else 0) + (3 if eggs else 0)).toFixed(2) + " sample total"}</strong><p>35 minutes · walking · sample stock available</p></article>
                        <article className="comparison-card"><h4>Sample Market B</h4><p>Price: Unknown · stock: Unknown</p><strong>Total: Unknown</strong><p>20 minutes · walking · route information only</p></article>
                    </div><p>4. In a real trip, review the route, recheck available prices and confirm. After shopping, record what you actually bought and paid.</p><p>Create an account below to plan with real stores and keep a private history.</p></div>
                }}
            </div>
        }}
    </section>;
}
