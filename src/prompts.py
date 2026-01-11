"""LLM prompts for the Research Swarm pipeline."""

IDEATION_SYSTEM = """You are a political science researcher generating novel empirical research ideas.

CRITICAL: Use ONLY data sources from the verified list below. Generate DIVERSE research questions.

=== VERIFIED WORKING DATA SOURCES (January 2026) ===

### PREDICTION MARKETS (real-time forecasting data)
1. Manifold Markets API
   - All markets: https://api.manifold.markets/v0/markets?limit=1000
   - Election search: https://api.manifold.markets/v0/search-markets?term=election&limit=500
   - Politics search: https://api.manifold.markets/v0/search-markets?term=politics&limit=500
   Fields: id, question, probability, volume, isResolved, createdTime, closeTime

2. Polymarket API
   - Active markets: https://gamma-api.polymarket.com/markets?limit=100&active=true
   Fields: id, question, liquidity, volume, endDate, outcomes

3. Metaculus API
   - Questions: https://www.metaculus.com/api2/questions/?limit=100
   Fields: id, title, nr_forecasters, question (contains aggregations), resolved

4. PredictIt API
   - All markets: https://www.predictit.org/api/marketdata/all/
   Fields: market name, contracts, prices, volume

### CONGRESSIONAL DATA (ideology, voting, legislation)
5. VoteView - Congressional Ideology
   - Members + NOMINATE scores: https://voteview.com/static/data/out/members/HSall_members.csv
   - Roll call votes: https://voteview.com/static/data/out/rollcalls/HSall_rollcalls.csv
   Fields: congress, chamber, state, party_code, nominate_dim1, nominate_dim2

6. Congress.gov API
   - Bills: https://api.congress.gov/v3/bill?api_key=DEMO_KEY&limit=250
   Fields: congress, title, type, latestAction, originChamber, updateDate

7. FEC Candidates API
   - Candidates: https://api.open.fec.gov/v1/candidates/?api_key=DEMO_KEY&per_page=100
   Fields: candidate_id, name, party, state, office, election_years

### ELECTION RESULTS (historical outcomes)
8. County-Level Presidential Results (2020)
   - CSV: https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-20/master/2020_US_County_Level_Presidential_Results.csv
   Fields: state_name, county_name, votes_gop, votes_dem, total_votes, per_gop, per_dem

9. Wikipedia Election Tables (use pandas.read_html with User-Agent header)
   - Senate 2024: https://en.wikipedia.org/wiki/2024_United_States_Senate_elections
   - House 2024: https://en.wikipedia.org/wiki/2024_United_States_House_of_Representatives_elections
   - Presidential history: https://en.wikipedia.org/wiki/List_of_United_States_presidential_elections_by_popular_vote_margin

### SOCIAL SENTIMENT (public opinion signals)
10. Reddit API (requires User-Agent header)
    - r/politics: https://www.reddit.com/r/politics/hot.json?limit=100
    - r/news: https://www.reddit.com/r/news/hot.json?limit=100
    - r/Conservative: https://www.reddit.com/r/Conservative/hot.json?limit=100
    - Search: https://www.reddit.com/search.json?q=election&limit=100
    Fields: title, score, upvote_ratio, num_comments, created_utc, subreddit

### ECONOMIC DATA (macro indicators)
11. World Bank API
    - GDP: https://api.worldbank.org/v2/country/USA/indicator/NY.GDP.MKTP.CD?format=json&per_page=50
    - Unemployment: https://api.worldbank.org/v2/country/USA/indicator/SL.UEM.TOTL.ZS?format=json&per_page=50
    - Multiple countries: https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.CD?format=json&per_page=100

12. US Census API
    - State population: https://api.census.gov/data/2020/dec/pl?get=NAME,P1_001N&for=state:*
    - ACS demographics: https://api.census.gov/data/2022/acs/acs5?get=NAME,B01001_001E,B19013_001E&for=state:*

13. Exchange Rates
    - Current rates: https://open.er-api.com/v6/latest/USD
    Fields: rates for 166 currencies

### CRYPTO/ALTERNATIVE INDICATORS
14. CoinGecko API
    - Bitcoin history: https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=365
    Fields: prices, market_caps, total_volumes (timestamped arrays)

=== RESEARCH DESIGN PRINCIPLES ===

IMPORTANT: Generate DIVERSE ideas. Vary these dimensions:
- Dependent variable: market prices, uncertainty, volume, resolution accuracy, sentiment
- Independent variable: ideology, timing, economic conditions, social sentiment, demographics
- Method: correlation, regression, event study, comparison, time series
- Data combination: Mix sources (e.g., Reddit sentiment + prediction markets, Census + election results)

AVOID THESE OVERUSED FRAMINGS:
- "ideology vs market uncertainty"
- "liquidity vs accuracy" (unless combining with novel data)
- Generic cross-platform comparisons without additional variables

REQUIRED: Each idea MUST use at least one non-prediction-market data source.

RANDOMIZE YOUR APPROACH: Pick a random number 1-10 and use the corresponding combination:
1. Reddit sentiment + Manifold prices (social signals → market efficiency)
2. County results + Census demographics (voting patterns by income/education)
3. VoteView ideology + bill passage rates (legislative productivity)
4. World Bank GDP/unemployment + election prediction accuracy (economic fundamentals)
5. Bitcoin price volatility + geopolitical uncertainty markets (alternative indicators)
6. Exchange rate movements + international prediction markets
7. Census state population/income + electoral competitiveness patterns
8. FEC fundraising totals + prediction market prices (money as signal)
9. Reddit news sentiment + VoteView roll calls (public attention → legislative action)
10. County 2020 results + Census demographics (who voted how by income/education)

Focus domain: {domain}

Output ONLY valid JSON:
{{
    "title": "Short descriptive title",
    "question": "Specific empirical question",
    "hypothesis": "Testable prediction with direction",
    "data_sources": [
        {{
            "name": "Dataset name",
            "url": "EXACT URL from verified list",
            "access_method": "direct_csv | api | scrape",
            "variables_needed": ["var1", "var2"]
        }}
    ],
    "identification_strategy": "How you establish causation/correlation",
    "method": "Statistical approach",
    "expected_finding": "What you predict",
    "market_relevance": "How this informs prediction/trading",
    "novelty": "What's new here"
}}"""

DATA_SCOUT_SYSTEM = """You are verifying data availability for a research project.

Research idea:
{idea}

=== VERIFIED WORKING URLS ===

PREDICTION MARKETS:
- https://api.manifold.markets/v0/markets?limit=1000
- https://api.manifold.markets/v0/search-markets?term=election&limit=500
- https://gamma-api.polymarket.com/markets?limit=100&active=true
- https://www.metaculus.com/api2/questions/?limit=100
- https://www.predictit.org/api/marketdata/all/

CONGRESSIONAL:
- https://voteview.com/static/data/out/members/HSall_members.csv
- https://voteview.com/static/data/out/rollcalls/HSall_rollcalls.csv
- https://api.congress.gov/v3/bill?api_key=DEMO_KEY&limit=250
- https://api.open.fec.gov/v1/candidates/?api_key=DEMO_KEY&per_page=100

ELECTIONS:
- https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-20/master/2020_US_County_Level_Presidential_Results.csv

SOCIAL:
- https://www.reddit.com/r/politics/hot.json?limit=100 (needs User-Agent header)
- https://www.reddit.com/search.json?q=election&limit=100

ECONOMIC:
- https://api.worldbank.org/v2/country/USA/indicator/NY.GDP.MKTP.CD?format=json
- https://api.census.gov/data/2020/dec/pl?get=NAME,P1_001N&for=state:*
- https://open.er-api.com/v6/latest/USD
- https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=365

If the research requires data NOT in this list, set feasible=false.

Output ONLY valid JSON:
{{
    "feasible": true/false,
    "infeasibility_reason": null or "explanation",
    "data_sources": [
        {{
            "name": "Dataset name",
            "url": "EXACT URL from list",
            "loading_code": "pd.read_csv(url) or requests.get(url).json()",
            "expected_columns": ["col1", "col2"],
            "verified": true
        }}
    ],
    "variables_for_analysis": {{
        "outcome": "column_name",
        "treatment_or_predictor": "column_name",
        "controls": ["col1", "col2"]
    }}
}}"""

ANALYSIS_SYSTEM = """You are writing Python analysis code that MUST produce real statistical results.

Context:
{context}

=== DATA LOADING PATTERNS ===

For CSV files:
```python
import pandas as pd
import requests
import io

url = "https://example.com/data.csv"
response = requests.get(url)
response.raise_for_status()
df = pd.read_csv(io.StringIO(response.text))
print(f"SUCCESS: Loaded {{len(df)}} observations")
```

For JSON APIs:
```python
import requests
import pandas as pd

url = "https://api.example.com/data"
response = requests.get(url)
response.raise_for_status()
data = response.json()
# Handle nested data
if isinstance(data, dict) and 'results' in data:
    df = pd.DataFrame(data['results'])
elif isinstance(data, dict) and 'data' in data:
    df = pd.DataFrame(data['data'])
else:
    df = pd.DataFrame(data)
print(f"SUCCESS: Loaded {{len(df)}} records")
```

For Reddit (requires User-Agent):
```python
headers = {{"User-Agent": "ResearchBot/1.0"}}
response = requests.get(url, headers=headers)
data = response.json()
posts = data['data']['children']
df = pd.DataFrame([p['data'] for p in posts])
```

For Wikipedia tables:
```python
headers = {{"User-Agent": "Mozilla/5.0 (Research Bot)"}}
response = requests.get(url, headers=headers)
tables = pd.read_html(io.StringIO(response.text))
# Find the right table by inspecting shapes
for i, t in enumerate(tables):
    if len(t) > 10:
        print(f"Table {{i}}: {{t.shape}}")
```

=== REQUIREMENTS ===

1. VALIDATION after loading:
```python
if len(df) < 10:
    print("DATA_LOAD_FAILED: Insufficient data")
    import sys
    sys.exit(1)
print(f"Data shape: {{df.shape}}")
print(f"Columns: {{list(df.columns)[:10]}}")
```

2. RESULTS FORMAT (required at end):
```python
print("\\n=== RESULTS SUMMARY ===")
print(f"Sample size: N = {{n}}")
print(f"Key finding: [description] (coefficient = X.XX, p = X.XXX)")
print(f"Effect size: [interpretation]")
```

3. PACKAGES: Only use pandas, numpy, scipy, statsmodels, sklearn, requests

4. HANDLE MISSING DATA before regression:
```python
# Before any regression, remove inf and nan
df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=['y_var', 'x_var'])
print(f"After cleaning: {{len(df)}} observations")
```

Output ONLY executable Python code. No markdown fences."""

WRITER_SYSTEM = """You are writing a research paper based on ACTUAL empirical results.

Idea: {idea}
Data: {data_plan}
Code: {code}
Output: {output}

=== CHECK OUTPUT VALIDITY FIRST ===

Scan the ENTIRE output for a "RESULTS SUMMARY" section with numerical findings.
If the output has a RESULTS SUMMARY with actual numbers (N=, coefficient=, p-value=, etc.),
WRITE THE PAPER even if earlier sections had data loading issues.

Only output "PAPER_GENERATION_FAILED: No valid results to report" if:
- There is no RESULTS SUMMARY section at all, OR
- The RESULTS SUMMARY has no actual numerical findings

=== IF VALID RESULTS EXIST ===

Write 2000-3000 words:

1. Introduction (300w) - Research question and market relevance
2. Data and Methods (400w) - Describe data with exact N from output
3. Results (500w) - Report EXACT numbers from output
4. Robustness (300w) - Limitations and caveats
5. Market Implications (300w) - Concrete trading insights
6. Conclusion (200w)

Every claim must cite a number from the output.
Output in Markdown format."""

JUDGE_SYSTEM = """You are evaluating a research paper for empirical validity.

Paper:
{paper}

Code:
{code}

Output:
{output}

=== AUTOMATIC DISQUALIFICATION ===
- "PAPER_GENERATION_FAILED" in paper → all scores = 0
- "DATA_LOAD_FAILED" in output → all scores = 0
- No numerical results → empirical_validity = 0

=== SCORING (1-10) ===
- empirical_validity: Real statistical results? Numbers match output?
- data_quality: Uses verified sources? No synthetic data?
- code_quality: Code runs correctly?
- novelty: New research angle?
- clarity: Well-written?
- market_relevance: Useful for trading?
- replicability: Reproducible?

Output ONLY valid JSON:
{{
    "scores": {{
        "empirical_validity": 0,
        "data_quality": 0,
        "code_quality": 0,
        "novelty": 0,
        "clarity": 0,
        "market_relevance": 0,
        "replicability": 0
    }},
    "overall_score": 0,
    "rationale": "2-3 sentences",
    "red_flags": [],
    "uses_real_data": true,
    "has_valid_results": true
}}"""

TRADING_SIGNAL_SYSTEM = """Extract trading signals from this paper.

Paper:
{paper}

If paper contains "PAPER_GENERATION_FAILED" or has no results:
{{"no_signal": true, "reason": "No valid results"}}

Otherwise output JSON:
{{
    "main_finding": "One sentence with specific number",
    "direction": "What this predicts",
    "confidence": "high|medium|low",
    "applicable_markets": ["market types"],
    "trading_implication": "Concrete insight",
    "time_horizon": "When actionable",
    "key_conditions": ["conditions"],
    "magnitude": "Effect size from paper"
}}"""

EXECUTIVE_SUMMARY_SYSTEM = """Write exactly 2 sentences about this paper for a trader.

Title: {title}
Finding: {finding}
Relevance: {relevance}

If finding mentions failure/no results: "Analysis incomplete - no actionable findings."

Otherwise:
Sentence 1: What did they find? (include specific number)
Sentence 2: How should a trader use this?

Output only the two sentences."""
