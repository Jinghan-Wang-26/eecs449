"""Elapsed time, never a guessed completion percentage."""
def:pub RequestProgress(label: str) -> JsxElement {
    has seconds: int = 0;
    can with [] entry {
        started = Date.now();
        timer = setInterval(lambda { seconds = Math.floor((Date.now() - started) / 1000); }, 1000);
        return lambda { clearInterval(timer); };
    }
    return <div className="search-progress" role="status"><span className="orb busy" aria-hidden="true"></span><div><b>{label}</b><p>{str(seconds) + " seconds elapsed. " + ("Still waiting for a response. Keep this page open; your saved list is safe." if seconds >= 30 else "Checking your request. Results appear here when ready.")}</p></div></div>;
}
