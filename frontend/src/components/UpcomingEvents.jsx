import '../css/upcoming_events.css';

const humanize = (v) =>{
    const t = (v||'').replaceAll('_', ' ');
    return t.charAt(0).toUpperCase() + t.slice(1);
};

// renders nothing if there aren't any
function UpcomingEvents({ events }) {
    // using en-CA as dates are in YYYY-MM-DD
    const today = new Date().toLocaleDateString('en-CA');
    const monthOut = new Date();
    monthOut.setDate(monthOut.getDate() + 60);
    const inAMonth = monthOut.toLocaleDateString('en-CA');

    const upcoming = (events || [])
        .filter((e) => e.date >= today && e.date <= inAMonth)
        .sort((a, b) => a.date.localeCompare(b.date));

    if (upcoming.length === 0) return null;

    return (
        <section className="upcoming-box">
            <div className="upcoming-head">
                <div className="upcoming-title">Upcoming in the next 60 days: {upcoming.length}</div>
            </div>

            <ol className="upcoming-list">
                {upcoming.map((e) => (
                    <li key={e.key} className="upcoming-item">
                        <span className="upcoming-date">
                            {e.date === today ? 'Today'
                                : new Date(`${e.date}T00:00:00`).toLocaleDateString('en-US', {
                                      weekday: 'short',
                                      month: 'short',
                                      day: 'numeric',
                                  })}
                        </span>

                        <span className="upcoming-type">{e.subType || humanize(e.type)}</span>
                        {e.companyName && <span className="upcoming-company">{e.companyName}</span>}
                        <span className="upcoming-notes">{humanize(e.notes)}</span>
                        {e.status && <span className="upcoming-status">{humanize(e.status)}</span>}
                    </li>
                ))}
            </ol>
        </section>
    );
}

export default UpcomingEvents;
