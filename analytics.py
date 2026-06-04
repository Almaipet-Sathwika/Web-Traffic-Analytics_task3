import pandas as pd
import json
import os
from collections import Counter


def _format_duration(seconds: float) -> str:
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d} min"


def _build_session_journeys(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.sort_values(["session_id", "sequence_number"])
        .groupby("session_id")["page"]
        .apply(lambda pages: " → ".join(pages.tolist()))
        .reset_index(name="journey")
    )


def analyze_traffic(df: pd.DataFrame, output_html="dashboard.html"):
    """Computes traffic metrics and generates an interactive HTML dashboard."""
    print("Starting web traffic analytics...")

    total_events = len(df)
    total_sessions = df["session_id"].nunique()
    total_users = df["user_id"].nunique()

    page_views = df["page"].value_counts().sort_values(ascending=False)
    most_viewed_page = page_views.index[0]
    most_viewed_count = int(page_views.iloc[0])

    avg_time_by_page = df.groupby("page")["time_on_page_seconds"].mean().sort_values(
        ascending=False
    )
    longest_time_page = avg_time_by_page.index[0]
    longest_time_avg = float(avg_time_by_page.iloc[0])

    session_sizes = df.groupby("session_id").size()
    bounce_sessions = (session_sizes == 1).sum()
    bounce_rate = (bounce_sessions / total_sessions * 100) if total_sessions else 0

    last_pages = (
        df.sort_values(["session_id", "sequence_number"])
        .groupby("session_id")
        .tail(1)["page"]
    )
    exit_counts = last_pages.value_counts()
    exit_rates = (exit_counts / total_sessions * 100).sort_values(ascending=False)
    top_exit_page = exit_rates.index[0]
    top_exit_rate = float(exit_rates.iloc[0])

    journeys_df = _build_session_journeys(df)
    journey_counts = journeys_df["journey"].value_counts().head(8)
    top_journeys = [
        {"path": path, "sessions": int(count)}
        for path, count in journey_counts.items()
    ]

    page_view_labels = page_views.index.tolist()
    page_view_values = [int(v) for v in page_views.values]

    time_labels = avg_time_by_page.index.tolist()
    time_values = [round(float(v), 1) for v in avg_time_by_page.values]

    exit_labels = exit_rates.index.tolist()
    exit_values = [round(float(v), 1) for v in exit_rates.values]

    events_sample = df.head(100).to_dict(orient="records")
    for row in events_sample:
        if hasattr(row.get("timestamp"), "isoformat"):
            row["timestamp"] = row["timestamp"].isoformat()

    print(f"Total page views (events): {total_events}")
    print(f"Unique sessions: {total_sessions}")
    print(f"Most viewed page: {most_viewed_page} ({most_viewed_count} views)")
    print(f"Longest avg time on page: {longest_time_page} ({_format_duration(longest_time_avg)})")
    print(f"Site bounce rate: {bounce_rate:.1f}%")
    print(f"Top exit page: {top_exit_page} ({top_exit_rate:.1f}% exit rate)")

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Web Traffic Analytics Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700;800&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {{
            --bg-primary: #0f172a;
            --bg-secondary: #1e293b;
            --border-color: rgba(255, 255, 255, 0.08);
            --accent-blue: #38bdf8;
            --accent-green: #34d399;
            --accent-red: #f87171;
            --accent-yellow: #fbbf24;
            --accent-orange: #fb923c;
            --text-main: #f8fafc;
            --text-secondary: #94a3b8;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: 'Outfit', sans-serif; }}
        body {{
            background-color: var(--bg-primary);
            color: var(--text-main);
            min-height: 100vh;
            padding: 2rem;
            background-image:
                radial-gradient(circle at 10% 20%, rgba(56, 189, 248, 0.06) 0%, transparent 40%),
                radial-gradient(circle at 90% 80%, rgba(251, 191, 36, 0.06) 0%, transparent 40%);
        }}
        .container {{ max-width: 1400px; margin: 0 auto; }}
        header {{
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 2.5rem;
            background: rgba(30, 41, 59, 0.6);
            backdrop-filter: blur(12px);
            border: 1px solid var(--border-color);
            padding: 1.5rem 2rem; border-radius: 1.5rem;
        }}
        .logo-icon {{
            background: linear-gradient(135deg, var(--accent-blue), var(--accent-yellow));
            width: 48px; height: 48px; border-radius: 12px;
            display: flex; align-items: center; justify-content: center;
            font-size: 1.5rem;
        }}
        header h1 {{
            font-size: 1.8rem; font-weight: 800;
            background: linear-gradient(to right, #fff, #94a3b8);
            -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        }}
        header p {{ font-size: 0.9rem; color: var(--text-secondary); }}
        .tutorial-btn {{
            background: linear-gradient(135deg, #ec4899, #f43f5e);
            color: white; text-decoration: none;
            padding: 0.8rem 1.5rem; border-radius: 9999px;
            font-weight: 600; font-size: 0.9rem;
        }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 1.5rem; margin-bottom: 2rem;
        }}
        .kpi-card {{
            background: rgba(30, 41, 59, 0.45);
            border: 1px solid var(--border-color);
            border-radius: 1.25rem; padding: 1.5rem;
        }}
        .kpi-title {{
            font-size: 0.8rem; color: var(--text-secondary);
            text-transform: uppercase; letter-spacing: 1px; margin-bottom: 0.5rem;
        }}
        .kpi-value {{ font-size: 2rem; font-weight: 700; }}
        .kpi-sub {{ font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.4rem; }}
        .analysis-grid {{
            display: grid; grid-template-columns: 1fr 1fr;
            gap: 1.5rem; margin-bottom: 2rem;
        }}
        @media (max-width: 1024px) {{ .analysis-grid {{ grid-template-columns: 1fr; }} }}
        .dashboard-box {{
            background: rgba(30, 41, 59, 0.45);
            border: 1px solid var(--border-color);
            border-radius: 1.5rem; padding: 2rem;
        }}
        .box-title {{ font-size: 1.2rem; font-weight: 700; margin-bottom: 1.5rem; }}
        .chart-container {{ position: relative; height: 280px; width: 100%; }}
        .insight-grid {{
            display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1.5rem; margin-bottom: 2rem;
        }}
        .insight-card {{
            background: rgba(15, 23, 42, 0.5);
            border: 1px solid var(--border-color);
            border-radius: 1rem; padding: 1.25rem;
        }}
        .insight-card h3 {{ font-size: 1rem; margin-bottom: 0.5rem; }}
        .insight-card p {{ font-size: 0.875rem; color: var(--text-secondary); line-height: 1.5; }}
        .badge {{
            display: inline-block; margin-top: 0.75rem;
            padding: 0.3rem 0.7rem; border-radius: 9999px;
            font-size: 0.75rem; font-weight: 600;
        }}
        .badge-views {{ background: rgba(56, 189, 248, 0.15); color: var(--accent-blue); }}
        .badge-time {{ background: rgba(52, 211, 153, 0.15); color: var(--accent-green); }}
        .badge-exit {{ background: rgba(248, 113, 113, 0.15); color: var(--accent-red); }}
        .journey-list {{ display: flex; flex-direction: column; gap: 0.75rem; }}
        .journey-item {{
            display: flex; justify-content: space-between; align-items: center;
            background: rgba(15, 23, 42, 0.5);
            border: 1px solid var(--border-color);
            border-radius: 0.75rem; padding: 0.9rem 1.2rem;
            font-size: 0.9rem;
        }}
        .journey-path {{ color: var(--accent-blue); font-weight: 600; }}
        .journey-count {{ color: var(--text-secondary); }}
        .recs-grid {{
            display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 1.5rem;
        }}
        .rec-card {{
            background: rgba(30, 41, 59, 0.45);
            border: 1px solid var(--border-color);
            border-radius: 1.25rem; padding: 1.5rem;
        }}
        .rec-card h4 {{ margin-bottom: 0.5rem; }}
        .rec-card p {{ font-size: 0.9rem; color: var(--text-secondary); line-height: 1.5; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
        th, td {{ padding: 0.75rem 1rem; border-bottom: 1px solid var(--border-color); text-align: left; }}
        th {{ color: var(--text-secondary); font-size: 0.75rem; text-transform: uppercase; }}
        .table-container {{
            overflow-x: auto; border-radius: 1rem;
            border: 1px solid var(--border-color);
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div style="display:flex;align-items:center;gap:1rem;">
                <div class="logo-icon">📊</div>
                <div>
                    <h1>Web Traffic Analytics</h1>
                    <p>User journeys, page views, session duration &amp; drop-off analysis</p>
                </div>
            </div>
            <a href="https://www.youtube.com/watch?v=dQw4w9WgXcQ" target="_blank" class="tutorial-btn">📹 Watch Tutorial</a>
        </header>

        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-title">Total Page Views</div>
                <div class="kpi-value">{total_events:,}</div>
                <div class="kpi-sub">{total_sessions} sessions · {total_users} users</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Most Viewed Page</div>
                <div class="kpi-value">{most_viewed_page}</div>
                <div class="kpi-sub">{most_viewed_count:,} views</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Highest Engagement</div>
                <div class="kpi-value">{longest_time_page}</div>
                <div class="kpi-sub">Avg. time: {_format_duration(longest_time_avg)}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Bounce Rate</div>
                <div class="kpi-value">{bounce_rate:.1f}%</div>
                <div class="kpi-sub">Single-page sessions</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Top Exit Page</div>
                <div class="kpi-value">{top_exit_page}</div>
                <div class="kpi-sub">{top_exit_rate:.1f}% of sessions end here</div>
            </div>
        </div>

        <div class="insight-grid">
            <div class="insight-card">
                <h3>👑 Page with Most Views</h3>
                <p>Visitors browse <strong>{most_viewed_page}</strong> more than any other page — optimize content and CTAs here to capture interest.</p>
                <span class="badge badge-views">{most_viewed_count:,} views</span>
            </div>
            <div class="insight-card">
                <h3>⏱️ Where Visitors Spend Most Time</h3>
                <p>Users linger longest on <strong>{longest_time_page}</strong>, suggesting high consideration. Support comparison tools and trust signals.</p>
                <span class="badge badge-time">Avg. {_format_duration(longest_time_avg)}</span>
            </div>
            <div class="insight-card">
                <h3>🚪 Bounce &amp; Exit Points</h3>
                <p><strong>{top_exit_page}</strong> is where most sessions end ({top_exit_rate:.1f}% exit rate). Review form friction, load time, and next-step clarity.</p>
                <span class="badge badge-exit">{top_exit_rate:.1f}% exit rate</span>
            </div>
        </div>

        <div class="analysis-grid">
            <div class="dashboard-box">
                <div class="box-title">Page Views by Page</div>
                <div class="chart-container"><canvas id="viewsChart"></canvas></div>
            </div>
            <div class="dashboard-box">
                <div class="box-title">Average Time on Page (seconds)</div>
                <div class="chart-container"><canvas id="timeChart"></canvas></div>
            </div>
        </div>

        <div class="analysis-grid">
            <div class="dashboard-box">
                <div class="box-title">Session Exit Rate by Page</div>
                <div class="chart-container"><canvas id="exitChart"></canvas></div>
            </div>
            <div class="dashboard-box">
                <div class="box-title">Top User Journeys</div>
                <div class="journey-list" id="journeyList"></div>
            </div>
        </div>

        <div class="dashboard-box" style="margin-bottom:2rem;">
            <div class="box-title">Engagement Improvement Plan</div>
            <div class="recs-grid">
                <div class="rec-card">
                    <h4>1. Strengthen {most_viewed_page}</h4>
                    <p>Add clear navigation to Pricing and Contact from your highest-traffic page to convert interest into action.</p>
                </div>
                <div class="rec-card">
                    <h4>2. Optimize {longest_time_page}</h4>
                    <p>Users research here longest — add FAQs, social proof, and a prominent CTA while attention is high.</p>
                </div>
                <div class="rec-card">
                    <h4>3. Reduce drop-off on {top_exit_page}</h4>
                    <p>Test shorter forms, live chat, and alternative contact paths to lower the {top_exit_rate:.1f}% exit rate.</p>
                </div>
            </div>
        </div>

        <div class="dashboard-box">
            <div class="box-title">Traffic Log Sample (first 100 events)</div>
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Event</th><th>Session</th><th>User</th><th>Page</th>
                            <th>Time (s)</th><th>Seq</th><th>Timestamp</th>
                        </tr>
                    </thead>
                    <tbody id="eventsTable"></tbody>
                </table>
            </div>
        </div>
    </div>

    <script>
        const pageViewLabels = {json.dumps(page_view_labels)};
        const pageViewValues = {json.dumps(page_view_values)};
        const timeLabels = {json.dumps(time_labels)};
        const timeValues = {json.dumps(time_values)};
        const exitLabels = {json.dumps(exit_labels)};
        const exitValues = {json.dumps(exit_values)};
        const topJourneys = {json.dumps(top_journeys)};
        const events = {json.dumps(events_sample)};

        const chartDefaults = {{
            responsive: true,
            maintainAspectRatio: false,
            plugins: {{ legend: {{ labels: {{ color: '#94a3b8', font: {{ family: 'Outfit' }} }} }} }},
            scales: {{
                x: {{ ticks: {{ color: '#94a3b8' }}, grid: {{ display: false }} }},
                y: {{ ticks: {{ color: '#94a3b8' }}, grid: {{ color: 'rgba(255,255,255,0.05)' }} }}
            }}
        }};

        new Chart(document.getElementById('viewsChart'), {{
            type: 'bar',
            data: {{
                labels: pageViewLabels,
                datasets: [{{ data: pageViewValues, backgroundColor: '#38bdf8', borderRadius: 6 }}]
            }},
            options: {{ ...chartDefaults, plugins: {{ legend: {{ display: false }} }} }}
        }});

        new Chart(document.getElementById('timeChart'), {{
            type: 'bar',
            data: {{
                labels: timeLabels,
                datasets: [{{ data: timeValues, backgroundColor: '#34d399', borderRadius: 6 }}]
            }},
            options: {{ ...chartDefaults, plugins: {{ legend: {{ display: false }} }} }}
        }});

        new Chart(document.getElementById('exitChart'), {{
            type: 'doughnut',
            data: {{
                labels: exitLabels,
                datasets: [{{ data: exitValues, backgroundColor: ['#f87171','#fb923c','#fbbf24','#38bdf8','#34d399','#a78bfa'] }}]
            }},
            options: {{ responsive: true, maintainAspectRatio: false, plugins: {{ legend: {{ position: 'bottom', labels: {{ color: '#94a3b8' }} }} }} }}
        }});

        const journeyList = document.getElementById('journeyList');
        topJourneys.forEach(j => {{
            const div = document.createElement('div');
            div.className = 'journey-item';
            div.innerHTML = `<span class="journey-path">${{j.path}}</span><span class="journey-count">${{j.sessions}} sessions</span>`;
            journeyList.appendChild(div);
        }});

        const tbody = document.getElementById('eventsTable');
        events.forEach(e => {{
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${{e.event_id}}</td>
                <td>${{e.session_id}}</td>
                <td>${{e.user_id}}</td>
                <td>${{e.page}}</td>
                <td>${{e.time_on_page_seconds}}</td>
                <td>${{e.sequence_number}}</td>
                <td>${{e.timestamp}}</td>`;
            tbody.appendChild(tr);
        }});
    </script>
</body>
</html>
"""

    with open(output_html, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"Dashboard generated at: {os.path.abspath(output_html)}")


if __name__ == "__main__":
    if os.path.exists("cleaned_data.csv"):
        analyze_traffic(pd.read_csv("cleaned_data.csv", parse_dates=["timestamp"]))
