"""Output file builders for the Research Swarm pipeline."""

import json
from pathlib import Path
from datetime import datetime

from .config import SwarmConfig
from .models import PaperPackage


def build_analysis_bundles(config: SwarmConfig, packages: list, rankings: list, run_id: str):
    """Build analysis bundle JSON files at different sizes."""

    completed = [p for p in packages if p.status == "completed"]

    # Create paper lookup by ID
    paper_lookup = {p.id: p for p in completed}

    # Full bundle
    full_bundle = {
        "run_id": run_id,
        "generated_at": datetime.now().isoformat(),
        "test_mode": config.test_mode,
        "total_papers": len(packages),
        "completed_papers": len(completed),
        "rankings": rankings,
        "papers": [
            {
                "id": p.id,
                "title": p.idea.get("title", "Unknown"),
                "question": p.idea.get("question", ""),
                "hypothesis": p.idea.get("hypothesis", ""),
                "domain": p.metadata.get("domain", ""),
                "paper_text": p.paper_text,
                "analysis_code": p.analysis_code,
                "analysis_output": p.analysis_output,
                "trading_signals": p.trading_signals,
                "executive_summary": p.executive_summary,
                "errors": p.errors,
                "status": p.status
            }
            for p in completed
        ]
    }

    with open(config.output_dir / f"analysis_bundle_{run_id}.json", "w") as f:
        json.dump(full_bundle, f, indent=2)

    # Top 20 bundle (fits most context windows)
    top_20_ids = [r["paper_id"] for r in rankings[:20]]
    top_20_bundle = {
        "run_id": run_id,
        "generated_at": datetime.now().isoformat(),
        "description": "Top 20 papers by average score",
        "papers": [
            {
                "id": p.id,
                "title": p.idea.get("title", "Unknown"),
                "question": p.idea.get("question", ""),
                "domain": p.metadata.get("domain", ""),
                "paper_text": p.paper_text[:8000],  # Truncate for context
                "trading_signals": p.trading_signals,
                "executive_summary": p.executive_summary,
                "score": next((r["average_score"] for r in rankings if r["paper_id"] == p.id), 0)
            }
            for p in completed if p.id in top_20_ids
        ]
    }

    with open(config.output_dir / f"analysis_bundle_top20_{run_id}.json", "w") as f:
        json.dump(top_20_bundle, f, indent=2)

    # Signals-only bundle (compact, trading-focused)
    signals_bundle = {
        "run_id": run_id,
        "generated_at": datetime.now().isoformat(),
        "description": "Trading signals only",
        "papers": [
            {
                "id": p.id,
                "title": p.idea.get("title", "Unknown"),
                "domain": p.metadata.get("domain", ""),
                "trading_signals": p.trading_signals,
                "executive_summary": p.executive_summary,
                "score": next((r["average_score"] for r in rankings if r["paper_id"] == p.id), 0)
            }
            for p in completed
        ]
    }

    with open(config.output_dir / f"analysis_bundle_signals_{run_id}.json", "w") as f:
        json.dump(signals_bundle, f, indent=2)

    # Ultra-compact summaries bundle
    summaries_bundle = {
        "run_id": run_id,
        "generated_at": datetime.now().isoformat(),
        "description": "Executive summaries only",
        "papers": [
            {
                "id": p.id,
                "title": p.idea.get("title", "Unknown"),
                "domain": p.metadata.get("domain", ""),
                "executive_summary": p.executive_summary,
                "score": next((r["average_score"] for r in rankings if r["paper_id"] == p.id), 0)
            }
            for p in completed
        ]
    }

    with open(config.output_dir / f"analysis_bundle_summaries_{run_id}.json", "w") as f:
        json.dump(summaries_bundle, f, indent=2)

    # Markdown summary for chat interfaces
    md_lines = [
        f"# Research Swarm Summary - {run_id}",
        "",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"Total Papers: {len(packages)} | Completed: {len(completed)}",
        "",
        "## Top Papers by Score",
        ""
    ]

    for i, r in enumerate(rankings[:10]):
        p = paper_lookup.get(r["paper_id"])
        if p:
            md_lines.append(f"### {i+1}. {p.idea.get('title', 'Unknown')} (Score: {r['average_score']:.1f})")
            md_lines.append("")
            md_lines.append(f"**Domain:** {p.metadata.get('domain', 'Unknown')}")
            md_lines.append("")
            md_lines.append(f"**Summary:** {p.executive_summary}")
            md_lines.append("")
            if p.trading_signals:
                md_lines.append(f"**Trading Signal:** {p.trading_signals.get('trading_implication', 'N/A')}")
                md_lines.append("")
            md_lines.append("---")
            md_lines.append("")

    with open(config.output_dir / f"analysis_summary_{run_id}.md", "w") as f:
        f.write("\n".join(md_lines))

    print(f"  Built analysis bundles: full, top20, signals, summaries, markdown")


def build_browser(config: SwarmConfig, packages: list, rankings: list, run_id: str):
    """Build interactive HTML browser."""

    # Only include papers that are completed AND have a minimum score
    MIN_SCORE_THRESHOLD = 5.0  # Papers must score at least 5/10 to appear in browser

    completed = [p for p in packages if p.status == "completed"]

    # Build paper data for JavaScript, filtering by score
    paper_data = []
    excluded_count = 0
    for p in completed:
        score = next((r["average_score"] for r in rankings if r["paper_id"] == p.id), 0)
        red_flags = next((r["red_flags"] for r in rankings if r["paper_id"] == p.id), [])

        # Skip papers below threshold
        if score < MIN_SCORE_THRESHOLD:
            excluded_count += 1
            continue

        paper_data.append({
            "id": p.id,
            "title": p.idea.get("title", "Unknown"),
            "question": p.idea.get("question", ""),
            "domain": p.metadata.get("domain", ""),
            "score": score,
            "red_flags": red_flags,
            "paper_text": p.paper_text,
            "analysis_code": p.analysis_code,
            "analysis_output": p.analysis_output,
            "trading_signals": p.trading_signals,
            "executive_summary": p.executive_summary
        })

    # Get unique domains from papers that made it through the filter
    domains = sorted(set(p["domain"] for p in paper_data if p.get("domain")))

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Research Swarm Browser - {run_id}</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; }}
        .header {{ background: #1a1a2e; color: white; padding: 20px; position: sticky; top: 0; z-index: 100; }}
        .header h1 {{ font-size: 1.5rem; margin-bottom: 10px; }}
        .controls {{ display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }}
        .controls input, .controls select {{ padding: 8px 12px; border: none; border-radius: 4px; font-size: 14px; }}
        .controls input {{ flex: 1; min-width: 200px; }}
        .controls select {{ background: white; }}
        .controls label {{ display: flex; align-items: center; gap: 5px; font-size: 14px; }}
        .container {{ display: flex; height: calc(100vh - 100px); }}
        .sidebar {{ width: 350px; background: white; border-right: 1px solid #ddd; overflow-y: auto; }}
        .paper-item {{ padding: 15px; border-bottom: 1px solid #eee; cursor: pointer; transition: background 0.2s; }}
        .paper-item:hover {{ background: #f0f0f0; }}
        .paper-item.active {{ background: #e3f2fd; border-left: 3px solid #2196f3; }}
        .paper-item.flagged {{ opacity: 0.6; }}
        .paper-title {{ font-weight: 600; margin-bottom: 5px; font-size: 14px; }}
        .paper-meta {{ font-size: 12px; color: #666; }}
        .paper-score {{ display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 12px; font-weight: 600; }}
        .score-high {{ background: #c8e6c9; color: #2e7d32; }}
        .score-mid {{ background: #fff9c4; color: #f57f17; }}
        .score-low {{ background: #ffcdd2; color: #c62828; }}
        .flag-badge {{ background: #ffcdd2; color: #c62828; padding: 2px 6px; border-radius: 4px; font-size: 10px; margin-left: 5px; }}
        .main {{ flex: 1; overflow-y: auto; padding: 20px; }}
        .paper-detail {{ background: white; border-radius: 8px; padding: 20px; max-width: 900px; margin: 0 auto; }}
        .paper-detail h2 {{ margin-bottom: 10px; }}
        .tabs {{ display: flex; gap: 5px; margin: 20px 0; border-bottom: 2px solid #eee; }}
        .tab {{ padding: 10px 20px; cursor: pointer; border: none; background: none; font-size: 14px; color: #666; }}
        .tab.active {{ color: #2196f3; border-bottom: 2px solid #2196f3; margin-bottom: -2px; }}
        .tab-content {{ display: none; }}
        .tab-content.active {{ display: block; }}
        .code-block {{ background: #1e1e1e; color: #d4d4d4; padding: 15px; border-radius: 4px; overflow-x: auto; font-family: 'Monaco', 'Menlo', monospace; font-size: 13px; white-space: pre-wrap; }}
        .output-block {{ background: #f5f5f5; padding: 15px; border-radius: 4px; font-family: monospace; font-size: 13px; white-space: pre-wrap; }}
        .paper-content {{ line-height: 1.6; }}
        .paper-content h1, .paper-content h2, .paper-content h3 {{ margin: 20px 0 10px 0; }}
        .paper-content p {{ margin: 10px 0; }}
        .signal-box {{ background: #e8f5e9; padding: 15px; border-radius: 4px; margin: 15px 0; }}
        .signal-box h4 {{ margin-bottom: 10px; color: #2e7d32; }}
        .empty-state {{ text-align: center; padding: 50px; color: #666; }}
        .stats {{ font-size: 13px; color: #888; margin-top: 5px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Research Swarm Browser</h1>
        <div class="stats">Run: {run_id} | Papers: {len(paper_data)} shown (score >= {MIN_SCORE_THRESHOLD}) | {excluded_count} excluded</div>
        <div class="controls">
            <input type="text" id="search" placeholder="Search papers...">
            <select id="domain-filter">
                <option value="">All Domains</option>
                {"".join(f'<option value="{d}">{d}</option>' for d in domains)}
            </select>
            <select id="sort">
                <option value="score">Sort by Score</option>
                <option value="title">Sort by Title</option>
            </select>
            <label>
                <input type="checkbox" id="hide-flagged"> Hide Flagged
            </label>
        </div>
    </div>
    <div class="container">
        <div class="sidebar" id="sidebar"></div>
        <div class="main" id="main">
            <div class="empty-state">Select a paper from the sidebar</div>
        </div>
    </div>

    <script>
        const papers = {json.dumps(paper_data)};
        let selectedId = null;

        function getScoreClass(score) {{
            if (score >= 7) return 'score-high';
            if (score >= 5) return 'score-mid';
            return 'score-low';
        }}

        function renderSidebar() {{
            const search = document.getElementById('search').value.toLowerCase();
            const domain = document.getElementById('domain-filter').value;
            const sort = document.getElementById('sort').value;
            const hideFlagged = document.getElementById('hide-flagged').checked;

            let filtered = papers.filter(p => {{
                if (search && !p.title.toLowerCase().includes(search) && !p.question.toLowerCase().includes(search)) return false;
                if (domain && p.domain !== domain) return false;
                if (hideFlagged && p.red_flags.length > 0) return false;
                return true;
            }});

            if (sort === 'score') {{
                filtered.sort((a, b) => b.score - a.score);
            }} else {{
                filtered.sort((a, b) => a.title.localeCompare(b.title));
            }}

            const sidebar = document.getElementById('sidebar');
            sidebar.innerHTML = filtered.map(p => `
                <div class="paper-item ${{p.id === selectedId ? 'active' : ''}} ${{p.red_flags.length > 0 ? 'flagged' : ''}}"
                     onclick="selectPaper('${{p.id}}')">
                    <div class="paper-title">${{p.title}}</div>
                    <div class="paper-meta">
                        <span class="paper-score ${{getScoreClass(p.score)}}">${{p.score.toFixed(1)}}</span>
                        ${{p.domain}}
                        ${{p.red_flags.length > 0 ? '<span class="flag-badge">' + p.red_flags.length + ' flags</span>' : ''}}
                    </div>
                </div>
            `).join('');
        }}

        function selectPaper(id) {{
            selectedId = id;
            const p = papers.find(x => x.id === id);
            if (!p) return;

            renderSidebar();

            const main = document.getElementById('main');
            main.innerHTML = `
                <div class="paper-detail">
                    <h2>${{p.title}}</h2>
                    <div class="paper-meta">
                        <span class="paper-score ${{getScoreClass(p.score)}}">${{p.score.toFixed(1)}}</span>
                        ${{p.domain}}
                    </div>
                    <p style="margin-top: 10px; color: #666;"><strong>Question:</strong> ${{p.question}}</p>

                    ${{p.executive_summary ? `<div class="signal-box"><h4>Executive Summary</h4>${{p.executive_summary}}</div>` : ''}}

                    ${{p.trading_signals && p.trading_signals.trading_implication ? `
                        <div class="signal-box">
                            <h4>Trading Signal</h4>
                            <p><strong>Finding:</strong> ${{p.trading_signals.main_finding || 'N/A'}}</p>
                            <p><strong>Implication:</strong> ${{p.trading_signals.trading_implication || 'N/A'}}</p>
                            <p><strong>Confidence:</strong> ${{p.trading_signals.confidence || 'N/A'}} | <strong>Horizon:</strong> ${{p.trading_signals.time_horizon || 'N/A'}}</p>
                        </div>
                    ` : ''}}

                    ${{p.red_flags.length > 0 ? `<div style="background: #ffebee; padding: 10px; border-radius: 4px; margin: 15px 0;"><strong>Red Flags:</strong> ${{p.red_flags.join(', ')}}</div>` : ''}}

                    <div class="tabs">
                        <button class="tab active" onclick="showTab('paper')">Paper</button>
                        <button class="tab" onclick="showTab('code')">Code</button>
                        <button class="tab" onclick="showTab('output')">Output</button>
                    </div>

                    <div class="tab-content active" id="tab-paper">
                        <div class="paper-content">${{marked(p.paper_text)}}</div>
                    </div>
                    <div class="tab-content" id="tab-code">
                        <div class="code-block">${{escapeHtml(p.analysis_code)}}</div>
                    </div>
                    <div class="tab-content" id="tab-output">
                        <div class="output-block">${{escapeHtml(p.analysis_output)}}</div>
                    </div>
                </div>
            `;
        }}

        function showTab(name) {{
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById('tab-' + name).classList.add('active');
        }}

        function escapeHtml(text) {{
            const div = document.createElement('div');
            div.textContent = text || '';
            return div.innerHTML;
        }}

        // Simple markdown parser
        function marked(text) {{
            if (!text) return '';
            return text
                .replace(/^### (.*$)/gm, '<h3>$1</h3>')
                .replace(/^## (.*$)/gm, '<h2>$1</h2>')
                .replace(/^# (.*$)/gm, '<h1>$1</h1>')
                .replace(/\\*\\*(.*?)\\*\\*/g, '<strong>$1</strong>')
                .replace(/\\*(.*?)\\*/g, '<em>$1</em>')
                .replace(/\\n/g, '<br>');
        }}

        // Event listeners
        document.getElementById('search').addEventListener('input', renderSidebar);
        document.getElementById('domain-filter').addEventListener('change', renderSidebar);
        document.getElementById('sort').addEventListener('change', renderSidebar);
        document.getElementById('hide-flagged').addEventListener('change', renderSidebar);

        // Initial render
        renderSidebar();
        if (papers.length > 0) selectPaper(papers[0].id);
    </script>
</body>
</html>'''

    with open(config.output_dir / f"browser_{run_id}.html", "w") as f:
        f.write(html)

    print(f"  Built browser: browser_{run_id}.html ({len(paper_data)} papers, {excluded_count} excluded for low score)")


def build_prompts_file(config: SwarmConfig, packages: list, run_id: str):
    """Build ready-to-use analysis prompts."""

    completed = [p for p in packages if p.status == "completed"]

    prompts = f'''# Analysis Prompts for Research Swarm Run {run_id}

Use these prompts with AI assistants to analyze the research output.

---

## Quick Summary Prompt

```
I have {len(completed)} political science research papers generated by an AI research pipeline.
Each paper analyzes real political data and extracts trading signals for prediction markets.

Please review the attached analysis_bundle_summaries.json and:
1. Identify the 3 most actionable trading insights
2. Flag any papers that seem unreliable
3. Suggest which findings warrant deeper investigation
```

---

## Deep Dive Prompt

```
I'm attaching the full analysis bundle from a research swarm run.

For the top 5 papers by score:
1. Summarize the key finding in one sentence
2. Evaluate the strength of the evidence (strong/moderate/weak)
3. Identify potential confounds or limitations
4. Rate the trading applicability (1-10)
5. Suggest follow-up analyses
```

---

## Cross-Paper Synthesis Prompt

```
Review all papers in this bundle and identify:
1. Common themes across multiple papers
2. Contradictory findings that need resolution
3. Gaps in coverage - what important questions weren't addressed?
4. The single most surprising finding
5. A unified trading strategy that incorporates multiple findings
```

---

## Red Flag Analysis Prompt

```
Some papers in this bundle were flagged with potential issues.
Please review the flagged papers and:
1. Assess whether each flag is valid
2. Determine if findings are still usable despite flags
3. Identify any papers that should be completely discarded
4. Suggest how flagged issues could be addressed
```

---

## Market Application Prompt

```
I want to apply these research findings to prediction market trading.

For each paper with a trading signal:
1. Identify specific markets where this applies
2. Estimate the expected edge (if any)
3. Suggest position sizing based on confidence
4. Identify conditions that would invalidate the signal
5. Recommend monitoring metrics
```

---

## File Reference

- Full bundle: analysis_bundle_{run_id}.json
- Top 20: analysis_bundle_top20_{run_id}.json
- Signals only: analysis_bundle_signals_{run_id}.json
- Summaries: analysis_bundle_summaries_{run_id}.json
- Markdown: analysis_summary_{run_id}.md
- Browser: browser_{run_id}.html
'''

    with open(config.output_dir / f"prompts_{run_id}.md", "w") as f:
        f.write(prompts)

    print(f"  Built prompts file: prompts_{run_id}.md")
