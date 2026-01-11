# Research Swarm: Implementation Instructions

## Project Overview

Build an autonomous research pipeline that generates political science papers relevant to prediction markets, evaluates them with a diverse model council, and produces actionable trading insights.

**Key constraints:**
- Real data only—no synthetic data fallbacks
- Opus 4.5 for generation, diverse models via OpenRouter for judging
- Must support `--test` mode (3 papers) before full run (100 papers)
- All outputs self-contained and ready for downstream AI analysis
- Code synced to GitHub repo for version control and collaboration

---

## GitHub Setup

### Initial Repository Setup

```bash
# Create project directory
mkdir research-swarm
cd research-swarm

# Initialize git
git init

# Create .gitignore
cat > .gitignore << 'EOF'
# Outputs (large, regenerable)
swarm_output/
swarm_test/

# Environment
.env
*.env

# Python
__pycache__/
*.pyc
*.pyo
.venv/
venv/

# OS
.DS_Store
Thumbs.db

# IDE
.vscode/
.idea/
EOF

# Initial commit
git add .gitignore
git commit -m "Initial commit: .gitignore"

# Create GitHub repo (using gh CLI, or do manually on github.com)
gh repo create research-swarm --private --source=. --push

# Or manually:
# git remote add origin git@github.com:USERNAME/research-swarm.git
# git push -u origin main
```

### Repository Structure

```
research-swarm/
├── .gitignore
├── README.md              # Project overview and usage
├── INSTRUCTIONS.md        # This file (implementation guide)
├── requirements.txt       # Python dependencies
├── src/
│   ├── __init__.py
│   ├── swarm.py          # Main pipeline script
│   ├── config.py         # Configuration dataclass
│   ├── prompts.py        # All LLM prompts
│   ├── models.py         # Data structures
│   ├── generators.py     # Paper generation logic
│   ├── evaluators.py     # Council evaluation logic
│   ├── postprocess.py    # Trading signals, summaries
│   └── outputs.py        # File output builders
├── scripts/
│   ├── test_apis.py      # API connectivity tests
│   └── analyze_run.py    # Post-run analysis helpers
└── runs/                  # Optional: track run metadata (not full outputs)
    └── .gitkeep
```

### Commit Workflow

After implementing each major component:

```bash
# After completing config.py
git add src/config.py
git commit -m "Add configuration dataclass with test mode support"

# After completing models.py
git add src/models.py
git commit -m "Add PaperPackage and JudgeScore data models"

# After completing prompts.py
git add src/prompts.py
git commit -m "Add all LLM prompts for generation and evaluation"

# After completing main pipeline
git add src/swarm.py
git commit -m "Add main pipeline with async execution"

# After completing outputs
git add src/outputs.py
git commit -m "Add output builders: bundles, browser, prompts"

# Push to GitHub
git push origin main
```

### Environment Setup (for new machines/collaborators)

```bash
# Clone repo
git clone git@github.com:USERNAME/research-swarm.git
cd research-swarm

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip3 install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys

# Or export directly:
export ANTHROPIC_API_KEY=sk-ant-...
export OPENROUTER_API_KEY=sk-or-...
```

### Storing Run Metadata (Optional)

If you want to track run metadata in git without the large output files:

```bash
# After a run, save just the summary
cp swarm_output/rankings_*.json runs/
cp swarm_output/analysis_bundle_summaries.json runs/run_YYYYMMDD_HHMMSS_summaries.json

git add runs/
git commit -m "Add run metadata: YYYYMMDD_HHMMSS - X papers completed"
git push
```

---

## File Structure

Create this structure:

```
research-swarm/
├── .gitignore
├── README.md
├── INSTRUCTIONS.md
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── swarm.py              # Main pipeline script
│   ├── config.py             # Configuration dataclass
│   ├── prompts.py            # All LLM prompts (separate file for maintainability)
│   ├── models.py             # Data structures (PaperPackage, JudgeScore, etc.)
│   ├── generators.py         # Paper generation logic
│   ├── evaluators.py         # Council evaluation logic  
│   ├── postprocess.py        # Trading signals, summaries, browser
│   └── outputs.py            # File output builders
├── scripts/
│   ├── test_apis.py          # API connectivity tests
│   └── analyze_run.py        # Post-run analysis helpers
└── runs/                      # Run metadata (not full outputs)
    └── .gitkeep
```

---

## Implementation Steps

Complete these in order. Test each step before proceeding.

### Step 1: Configuration (`config.py`)

```python
from dataclasses import dataclass, field
from pathlib import Path

@dataclass
class SwarmConfig:
    # Scale
    n_papers: int = 100
    max_parallel: int = 15
    
    # Models
    generation_model: str = "claude-opus-4-5-20250514"
    
    # Diverse council via OpenRouter
    judge_models: list = field(default_factory=lambda: [
        "anthropic/claude-sonnet-4",
        "openai/gpt-4o",
        "google/gemini-2.0-flash-001",
        "deepseek/deepseek-r1",
        "meta-llama/llama-4-maverick",
    ])
    
    # Test mode
    test_mode: bool = False
    test_n_papers: int = 3
    test_judge_models: list = field(default_factory=lambda: [
        "anthropic/claude-sonnet-4",
        "openai/gpt-4o",
    ])
    
    # Paths
    output_dir: Path = field(default_factory=lambda: Path("./swarm_output"))
    
    # Execution
    code_timeout: int = 120
    
    # Domains for random assignment
    domains: list = field(default_factory=lambda: [
        "electoral prediction",
        "legislative forecasting",
        "policy change prediction",
        "political event timing",
        "market microstructure in political markets",
        "information aggregation in elections",
        "polling vs markets",
        "candidate behavior prediction",
        "voter turnout forecasting",
        "geopolitical event prediction",
    ])
    
    # Real, publicly accessible data sources
    available_data: list = field(default_factory=lambda: [
        "MIT Election Data + Science Lab (https://electionlab.mit.edu/data)",
        "FiveThirtyEight GitHub (https://github.com/fivethirtyeight/data)",
        "VoteView (https://voteview.com/data)",
        "FEC bulk data (https://www.fec.gov/data/browse-data/?tab=bulk-data)",
        "Manifold Markets API (https://docs.manifold.markets/api)",
        "ProPublica Congress API (https://projects.propublica.org/api-docs/congress-api/)",
        "GovTrack bulk data (https://www.govtrack.us/developers/data)",
        "OpenSecrets bulk data (https://www.opensecrets.org/bulk-data)",
        "Wikipedia election results tables",
        "Ballotpedia",
    ])
    
    @property
    def effective_n_papers(self) -> int:
        return self.test_n_papers if self.test_mode else self.n_papers
    
    @property
    def effective_judge_models(self) -> list:
        return self.test_judge_models if self.test_mode else self.judge_models
```

### Step 2: Data Models (`models.py`)

```python
from dataclasses import dataclass, field, asdict
from pathlib import Path
import json

@dataclass
class PaperPackage:
    id: str
    idea: dict
    data_plan: dict
    analysis_code: str
    analysis_output: str
    paper_text: str
    metadata: dict
    errors: list = field(default_factory=list)
    status: str = "completed"  # completed, failed_data, failed_execution, failed_other
    trading_signals: dict = field(default_factory=dict)
    executive_summary: str = ""
    
    def to_dict(self):
        return asdict(self)
    
    def save(self, output_dir: Path):
        paper_dir = output_dir / self.id
        paper_dir.mkdir(parents=True, exist_ok=True)
        
        with open(paper_dir / "package.json", "w") as f:
            json.dump(self.to_dict(), f, indent=2, default=str)
        
        with open(paper_dir / "analysis.py", "w") as f:
            f.write(self.analysis_code)
        
        with open(paper_dir / "paper.md", "w") as f:
            f.write(self.paper_text)
        
        with open(paper_dir / "output.txt", "w") as f:
            f.write(self.analysis_output)
        
        if self.trading_signals:
            with open(paper_dir / "trading_signals.json", "w") as f:
                json.dump(self.trading_signals, f, indent=2)

@dataclass
class JudgeScore:
    paper_id: str
    model: str
    scores: dict
    rationale: str
    red_flags: list
    raw_response: str = ""
```

### Step 3: Prompts (`prompts.py`)

Put all prompts in a separate file. This keeps the main logic clean.

**Critical prompt requirements:**
- Every prompt must emphasize NO SYNTHETIC DATA
- JSON output prompts must specify "Output ONLY valid JSON"
- Include exact field names expected in output

```python
IDEATION_SYSTEM = """You are a political science researcher generating novel empirical research ideas.

CRITICAL CONSTRAINTS:
- You MUST use real data that can be downloaded directly without authentication
- NO synthetic or simulated data under any circumstances
- The data must be accessible via direct URL download, public API, or web scraping

Available data sources:
{available_data}

Focus domain: {domain}

Output ONLY valid JSON with this exact structure:
{{
    "title": "Short descriptive title",
    "question": "Specific empirical question",
    "hypothesis": "Testable prediction with direction",
    "data_sources": [
        {{
            "name": "Dataset name",
            "url": "Direct download URL or API endpoint",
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

CRITICAL: 
- NO synthetic data
- If data requires authentication or doesn't exist, set feasible=false
- Provide EXACT URLs that can be accessed programmatically

Output ONLY valid JSON:
{{
    "feasible": true,
    "infeasibility_reason": null,
    "data_sources": [
        {{
            "name": "...",
            "url": "EXACT working URL",
            "loading_code": "pd.read_csv('url') or requests call",
            "expected_columns": ["col1", "col2"],
            "verified": true
        }}
    ],
    "variables_for_analysis": {{
        "outcome": "column_name",
        "treatment_or_predictor": "column_name",
        "controls": ["col1", "col2"]
    }}
}}

If not feasible:
{{
    "feasible": false,
    "infeasibility_reason": "Explain why",
    "data_sources": [],
    "variables_for_analysis": {{}}
}}"""

ANALYSIS_SYSTEM = """You are writing Python analysis code.

Context:
{context}

Requirements:
- Download/load REAL data from the URLs in the data plan
- NO synthetic data, NO np.random for fake data, NO simulated datasets
- Use only: pandas, numpy, scipy, statsmodels, sklearn, requests
- Handle errors gracefully—print clear error if data unavailable
- Print results clearly with coefficients and standard errors

Output ONLY executable Python code. No markdown fences, no explanation."""

WRITER_SYSTEM = """You are writing a short research paper.

Idea: {idea}
Data: {data_plan}  
Code: {code}
Output: {output}

Write 2000-3000 words in these sections:
1. Introduction (300w)
2. Data and Methods (400w)
3. Results (500w) - use ACTUAL numbers from output
4. Robustness (300w)
5. Market Implications (300w)
6. Conclusion (200w)

If the output shows errors, acknowledge them honestly.
Output in Markdown format."""

JUDGE_SYSTEM = """You are evaluating a research paper.

Paper:
{paper}

Code:
{code}

Output:
{output}

Score each 1-10:
- empirical_validity: Is the analysis sound?
- data_quality: Is this REAL data? Check for np.random, synthetic generation, fake URLs
- code_quality: Does code do what it claims?
- novelty: Is this new?
- clarity: Well-written?
- market_relevance: Useful for prediction/trading?
- replicability: Could someone reproduce this?

RED FLAGS to check:
- Any np.random generating fake data
- URLs that don't exist
- Results that don't match output
- Synthetic/simulated data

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
    "uses_real_data": true
}}"""

TRADING_SIGNAL_SYSTEM = """Extract trading signals from this paper.

Paper:
{paper}

Output ONLY valid JSON:
{{
    "main_finding": "One sentence",
    "direction": "What this predicts",
    "confidence": "high|medium|low",
    "applicable_markets": ["market types"],
    "trading_implication": "Concrete insight",
    "time_horizon": "When actionable",
    "key_conditions": ["conditions"],
    "magnitude": "Effect size if known"
}}"""

EXECUTIVE_SUMMARY_SYSTEM = """Write exactly 2 sentences about this paper for a trader.

Title: {title}
Finding: {finding}
Relevance: {relevance}

Sentence 1: What did they find?
Sentence 2: How should a trader use this?

Output only the two sentences."""
```

### Step 4: Core Pipeline (`src/swarm.py`)

**Key implementation notes:**

1. Use `asyncio.Semaphore` for rate limiting
2. Wrap all API calls in try/except
3. Parse JSON responses defensively
4. Log progress clearly
5. Save incrementally (don't lose work on crash)

```python
#!/usr/bin/env python3
"""Main research swarm pipeline."""

import anthropic
import httpx
import asyncio
import json
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime
import random
import os
import sys

from .config import SwarmConfig
from .models import PaperPackage, JudgeScore
from .prompts import (
    IDEATION_SYSTEM, DATA_SCOUT_SYSTEM, ANALYSIS_SYSTEM,
    WRITER_SYSTEM, JUDGE_SYSTEM, TRADING_SIGNAL_SYSTEM,
    EXECUTIVE_SUMMARY_SYSTEM
)

class ResearchSwarm:
    def __init__(self, config: SwarmConfig):
        self.config = config
        self.anthropic_client = anthropic.Anthropic()
        self.openrouter_key = os.environ.get("OPENROUTER_API_KEY")
        self.semaphore = asyncio.Semaphore(config.max_parallel)
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create output directories
        self.config.output_dir.mkdir(parents=True, exist_ok=True)
        (self.config.output_dir / "papers").mkdir(exist_ok=True)
    
    async def call_anthropic(self, system: str, user: str, max_tokens: int = 8000) -> str:
        """Rate-limited Anthropic API call."""
        async with self.semaphore:
            try:
                response = await asyncio.to_thread(
                    self.anthropic_client.messages.create,
                    model=self.config.generation_model,
                    max_tokens=max_tokens,
                    system=system,
                    messages=[{"role": "user", "content": user}]
                )
                return response.content[0].text
            except Exception as e:
                return f"API_ERROR: {str(e)}"
    
    async def call_openrouter(self, model: str, system: str, user: str, max_tokens: int = 2000) -> str:
        """Rate-limited OpenRouter API call for diverse models."""
        async with self.semaphore:
            try:
                async with httpx.AsyncClient(timeout=120) as client:
                    response = await client.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {self.openrouter_key}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": model,
                            "max_tokens": max_tokens,
                            "messages": [
                                {"role": "system", "content": system},
                                {"role": "user", "content": user}
                            ]
                        }
                    )
                    response.raise_for_status()
                    data = response.json()
                    return data["choices"][0]["message"]["content"]
            except Exception as e:
                return f"API_ERROR ({model}): {str(e)}"
    
    def execute_code(self, code: str) -> str:
        """Execute Python in subprocess with timeout."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            f.flush()
            
            try:
                result = subprocess.run(
                    ['python3', f.name],
                    capture_output=True,
                    text=True,
                    timeout=self.config.code_timeout,
                    cwd=tempfile.gettempdir()
                )
                output = result.stdout
                if result.stderr:
                    output += f"\n\nSTDERR:\n{result.stderr}"
                return output if output.strip() else "No output produced"
            except subprocess.TimeoutExpired:
                return f"EXECUTION_ERROR: Timed out ({self.config.code_timeout}s)"
            except Exception as e:
                return f"EXECUTION_ERROR: {str(e)}"
            finally:
                Path(f.name).unlink(missing_ok=True)
    
    def parse_json_response(self, text: str) -> dict:
        """Safely parse JSON from LLM response."""
        # Try direct parse first
        try:
            return json.loads(text)
        except:
            pass
        
        # Try to extract JSON from markdown code blocks
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end > start:
                try:
                    return json.loads(text[start:end].strip())
                except:
                    pass
        
        if "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            if end > start:
                try:
                    return json.loads(text[start:end].strip())
                except:
                    pass
        
        # Return error dict
        return {"parse_error": True, "raw": text[:500]}
    
    def clean_code(self, code: str) -> str:
        """Remove markdown fences from code."""
        code = code.strip()
        if code.startswith("```python"):
            code = code[9:]
        elif code.startswith("```"):
            code = code[3:]
        if code.endswith("```"):
            code = code[:-3]
        return code.strip()
    
    async def generate_paper(self, paper_idx: int) -> PaperPackage:
        """Generate single paper through all stages."""
        
        paper_id = f"paper_{self.run_id}_{paper_idx:03d}"
        domain = random.choice(self.config.domains)
        errors = []
        status = "completed"
        
        print(f"[{paper_id}] Starting - {domain}")
        
        # === Stage 1: Ideation ===
        idea_raw = await self.call_anthropic(
            IDEATION_SYSTEM.format(
                available_data="\n".join(f"- {d}" for d in self.config.available_data),
                domain=domain
            ),
            "Generate a research idea. REAL DATA ONLY."
        )
        
        idea = self.parse_json_response(idea_raw)
        if idea.get("parse_error"):
            errors.append("Failed to parse idea JSON")
        
        print(f"[{paper_id}] Idea: {idea.get('title', 'untitled')}")
        
        # === Stage 2: Data Scout ===
        data_raw = await self.call_anthropic(
            DATA_SCOUT_SYSTEM.format(idea=json.dumps(idea, indent=2)),
            "Verify data availability. NO SYNTHETIC DATA."
        )
        
        data_plan = self.parse_json_response(data_raw)
        if data_plan.get("parse_error"):
            errors.append("Failed to parse data plan JSON")
        elif not data_plan.get("feasible", True):
            errors.append(f"Data infeasible: {data_plan.get('infeasibility_reason')}")
            status = "failed_data"
            print(f"[{paper_id}] FAILED - data unavailable")
        
        # === Stage 3: Analysis Code ===
        context = f"IDEA:\n{json.dumps(idea, indent=2)}\n\nDATA PLAN:\n{json.dumps(data_plan, indent=2)}"
        code_raw = await self.call_anthropic(
            ANALYSIS_SYSTEM.format(context=context),
            "Write analysis code. REAL DATA ONLY. NO SYNTHETIC DATA."
        )
        code = self.clean_code(code_raw)
        
        print(f"[{paper_id}] Code: {len(code)} chars")
        
        # === Stage 4: Execute ===
        output = self.execute_code(code)
        if "EXECUTION_ERROR" in output or "Traceback" in output:
            errors.append(f"Execution issue: {output[:200]}")
            if status == "completed":
                status = "failed_execution"
            print(f"[{paper_id}] Execution issues")
        
        # === Stage 5: Write Paper ===
        paper_text = await self.call_anthropic(
            WRITER_SYSTEM.format(
                idea=json.dumps(idea, indent=2),
                data_plan=json.dumps(data_plan, indent=2),
                code=code[:4000],
                output=output[:3000]
            ),
            "Write the paper based on actual output."
        )
        
        print(f"[{paper_id}] Complete - {status}")
        
        package = PaperPackage(
            id=paper_id,
            idea=idea,
            data_plan=data_plan,
            analysis_code=code,
            analysis_output=output,
            paper_text=paper_text,
            metadata={
                "domain": domain,
                "generated_at": datetime.now().isoformat(),
                "model": self.config.generation_model
            },
            errors=errors,
            status=status
        )
        
        # Save immediately (don't lose work)
        package.save(self.config.output_dir / "papers")
        return package
    
    async def evaluate_paper(self, package: PaperPackage, model: str) -> JudgeScore:
        """Single judge evaluation via OpenRouter."""
        
        prompt = JUDGE_SYSTEM.format(
            paper=package.paper_text[:6000],
            code=package.analysis_code[:3000],
            output=package.analysis_output[:2000]
        )
        
        result = await self.call_openrouter(
            model, prompt,
            "Evaluate this paper. Check carefully for synthetic data."
        )
        
        scores = self.parse_json_response(result)
        
        return JudgeScore(
            paper_id=package.id,
            model=model,
            scores=scores.get("scores", {}),
            rationale=scores.get("rationale", ""),
            red_flags=scores.get("red_flags", []),
            raw_response=result
        )
    
    async def extract_trading_signals(self, package: PaperPackage) -> dict:
        """Extract trading signals from paper."""
        result = await self.call_anthropic(
            TRADING_SIGNAL_SYSTEM.format(paper=package.paper_text[:6000]),
            "Extract trading signals.",
            max_tokens=1000
        )
        return self.parse_json_response(result)
    
    async def generate_executive_summary(self, package: PaperPackage) -> str:
        """Generate 2-sentence summary."""
        return await self.call_anthropic(
            EXECUTIVE_SUMMARY_SYSTEM.format(
                title=package.idea.get("title", ""),
                finding=package.idea.get("expected_finding", ""),
                relevance=package.idea.get("market_relevance", "")
            ),
            "Write summary.",
            max_tokens=200
        )
    
    async def run_council(self, packages: list[PaperPackage]) -> list[dict]:
        """Run diverse model council."""
        
        completed = [p for p in packages if p.status == "completed"]
        models = self.config.effective_judge_models
        
        print(f"\n{'='*60}")
        print(f"COUNCIL: {len(completed)} papers × {len(models)} models")
        print(f"{'='*60}\n")
        
        all_scores = []
        for package in completed:
            print(f"Evaluating {package.id}...")
            tasks = [self.evaluate_paper(package, m) for m in models]
            scores = await asyncio.gather(*tasks)
            all_scores.extend(scores)
        
        # Aggregate
        paper_rankings = {}
        for score in all_scores:
            if score.paper_id not in paper_rankings:
                paper_rankings[score.paper_id] = {
                    "scores_by_model": {},
                    "red_flags": []
                }
            
            if score.scores:
                avg = sum(score.scores.values()) / len(score.scores) if score.scores else 0
                paper_rankings[score.paper_id]["scores_by_model"][score.model] = {
                    "average": avg,
                    "breakdown": score.scores,
                    "rationale": score.rationale
                }
            paper_rankings[score.paper_id]["red_flags"].extend(score.red_flags)
        
        # Compute final rankings
        final = []
        for paper_id, data in paper_rankings.items():
            avgs = [v["average"] for v in data["scores_by_model"].values() if v.get("average")]
            avg_score = sum(avgs) / len(avgs) if avgs else 0
            disagreement = max(avgs) - min(avgs) if len(avgs) > 1 else 0
            
            final.append({
                "paper_id": paper_id,
                "average_score": avg_score,
                "model_scores": data["scores_by_model"],
                "model_disagreement": disagreement,
                "red_flags": list(set(data["red_flags"]))
            })
        
        final.sort(key=lambda x: x["average_score"], reverse=True)
        return final
    
    async def post_process(self, packages: list[PaperPackage], rankings: list[dict]):
        """Generate signals, summaries, and outputs."""
        
        completed = [p for p in packages if p.status == "completed"]
        
        print(f"\nPost-processing {len(completed)} papers...")
        
        for package in completed:
            package.trading_signals = await self.extract_trading_signals(package)
            package.executive_summary = await self.generate_executive_summary(package)
            package.save(self.config.output_dir / "papers")
        
        # Build all output files
        self.build_outputs(packages, rankings)
    
    def build_outputs(self, packages: list[PaperPackage], rankings: list[dict]):
        """Generate all output files."""
        
        from .outputs import (
            build_analysis_bundles,
            build_browser,
            build_prompts_file
        )
        
        build_analysis_bundles(self.config, packages, rankings, self.run_id)
        build_browser(self.config, packages, rankings, self.run_id)
        build_prompts_file(self.config, packages, self.run_id)
    
    async def run(self):
        """Execute full pipeline."""
        
        n = self.config.effective_n_papers
        
        print(f"\n{'='*60}")
        print(f"RESEARCH SWARM {'(TEST MODE)' if self.config.test_mode else ''}")
        print(f"Papers: {n}")
        print(f"Model: {self.config.generation_model}")
        print(f"Council: {', '.join(m.split('/')[-1] for m in self.config.effective_judge_models)}")
        print(f"Run ID: {self.run_id}")
        print(f"{'='*60}\n")
        
        # Generate papers
        tasks = [self.generate_paper(i) for i in range(n)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        packages = [r for r in results if isinstance(r, PaperPackage)]
        exceptions = [r for r in results if isinstance(r, Exception)]
        
        # Stats
        completed = sum(1 for p in packages if p.status == "completed")
        failed_data = sum(1 for p in packages if p.status == "failed_data")
        failed_exec = sum(1 for p in packages if p.status == "failed_execution")
        
        print(f"\n{'='*60}")
        print(f"GENERATION COMPLETE")
        print(f"  Completed: {completed}")
        print(f"  Failed (data): {failed_data}")
        print(f"  Failed (execution): {failed_exec}")
        print(f"  Exceptions: {len(exceptions)}")
        print(f"{'='*60}\n")
        
        # Council
        rankings = await self.run_council(packages)
        
        # Post-process
        await self.post_process(packages, rankings)
        
        # Save rankings
        with open(self.config.output_dir / f"rankings_{self.run_id}.json", "w") as f:
            json.dump(rankings, f, indent=2)
        
        # Print top results
        print(f"\n{'='*60}")
        print("TOP PAPERS")
        print(f"{'='*60}\n")
        
        for i, r in enumerate(rankings[:5]):
            pkg = next((p for p in packages if p.id == r["paper_id"]), None)
            if pkg:
                print(f"{i+1}. [{r['average_score']:.1f}] {pkg.idea.get('title', 'Unknown')}")
        
        print(f"\nOutputs: {self.config.output_dir}/")
        
        return rankings, packages


async def main(config: SwarmConfig):
    swarm = ResearchSwarm(config)
    return await swarm.run()


if __name__ == "__main__":
    test_mode = "--test" in sys.argv
    
    config = SwarmConfig(
        test_mode=test_mode,
        output_dir=Path("./swarm_test" if test_mode else "./swarm_output")
    )
    
    asyncio.run(main(config))
```

**Note:** When running as a module (`python3 -m src.swarm`), the relative imports (`.config`, `.models`, etc.) will work correctly.

### Step 5: Output Builders (`src/outputs.py`)

Create functions to build:
1. `analysis_bundle.json` - full bundle
2. `analysis_bundle_top20.json` - fits most context windows
3. `analysis_bundle_signals.json` - compact trading focus
4. `analysis_bundle_summaries.json` - ultra compact
5. `analysis_summary.md` - markdown for chat
6. `browser.html` - interactive UI
7. `prompts.md` - ready-to-use analysis prompts

See the browser HTML template in the design discussion. Key features:
- Search/filter by text
- Filter by domain
- Sort by score or title
- Hide flagged papers
- Tab between paper text and code
- Self-contained single HTML file with inline JS

### Step 6: Requirements (`requirements.txt`)

```
anthropic>=0.39.0
httpx>=0.27.0
```

### Step 7: README (`README.md`)

```markdown
# Research Swarm

Autonomous pipeline for generating political science research papers relevant to prediction markets.

## Quick Start

```bash
# Clone and setup
git clone git@github.com:USERNAME/research-swarm.git
cd research-swarm
python3 -m venv venv
source venv/bin/activate
pip3 install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env with your keys, or:
export ANTHROPIC_API_KEY=sk-ant-...
export OPENROUTER_API_KEY=sk-or-...

# Test APIs
python3 scripts/test_apis.py

# Run test mode (3 papers, ~$1-2)
python3 -m src.swarm --test

# Run full pipeline (100 papers, ~$40)
python3 -m src.swarm
```

## Outputs

- `swarm_output/browser.html` - Interactive paper browser
- `swarm_output/analysis_bundle.json` - Full data for AI analysis
- `swarm_output/trading_signals.json` - Extracted trading insights
- `swarm_output/papers/` - Individual paper packages

## Architecture

1. **Generation** (Opus 4.5): Ideation → Data Scout → Analysis → Writing
2. **Evaluation** (Diverse Council): Claude, GPT-4o, Gemini, DeepSeek, Llama
3. **Post-processing**: Trading signals, summaries, browser interface

See `INSTRUCTIONS.md` for full implementation details.
```

### Step 8: Environment Template (`.env.example`)

```bash
# API Keys - copy to .env and fill in
ANTHROPIC_API_KEY=sk-ant-your-key-here
OPENROUTER_API_KEY=sk-or-your-key-here
```

### Step 9: Package Init (`src/__init__.py`)

```python
"""Research Swarm - Autonomous political science research pipeline."""
```

---

## Testing Checklist

Before running full pipeline, verify each component:

### Test 1: API Connectivity

Create `scripts/test_apis.py`:

```python
#!/usr/bin/env python3
"""Test API connectivity before running pipeline."""

import os
import sys

def test_anthropic():
    """Test Anthropic API."""
    print("Testing Anthropic API...")
    try:
        import anthropic
        client = anthropic.Anthropic()
        response = client.messages.create(
            model="claude-opus-4-5-20250514",
            max_tokens=100,
            messages=[{"role": "user", "content": "Say 'Anthropic API working'"}]
        )
        print(f"  ✓ {response.content[0].text}")
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False

def test_openrouter():
    """Test OpenRouter API."""
    print("Testing OpenRouter API...")
    try:
        import httpx
        response = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
                "Content-Type": "application/json"
            },
            json={
                "model": "openai/gpt-4o",
                "max_tokens": 50,
                "messages": [{"role": "user", "content": "Say 'OpenRouter API working'"}]
            },
            timeout=30
        )
        response.raise_for_status()
        msg = response.json()["choices"][0]["message"]["content"]
        print(f"  ✓ {msg}")
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False

def test_execution():
    """Test subprocess code execution."""
    print("Testing code execution...")
    try:
        import subprocess
        import tempfile
        from pathlib import Path
        
        code = "import pandas as pd; print('Code execution working')"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            f.flush()
            result = subprocess.run(
                ['python3', f.name],
                capture_output=True,
                text=True,
                timeout=30
            )
            Path(f.name).unlink()
        
        if result.returncode == 0:
            print(f"  ✓ {result.stdout.strip()}")
            return True
        else:
            print(f"  ✗ Error: {result.stderr}")
            return False
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False

if __name__ == "__main__":
    print("\n" + "="*50)
    print("API & ENVIRONMENT TESTS")
    print("="*50 + "\n")
    
    results = {
        "Anthropic": test_anthropic(),
        "OpenRouter": test_openrouter(),
        "Execution": test_execution(),
    }
    
    print("\n" + "="*50)
    print("RESULTS")
    print("="*50)
    
    all_passed = True
    for name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False
    
    print()
    sys.exit(0 if all_passed else 1)
```

Run it:
```bash
python3 scripts/test_apis.py
```

### Test 2: Single Paper Generation
```python
# In Python REPL or test script
from src.config import SwarmConfig
config = SwarmConfig(test_mode=True, test_n_papers=1)
# Then run pipeline with this config
```

### Test 3: Test Mode (3 papers)
```bash
cd research-swarm
python3 -m src.swarm --test
```

Verify:
- 3 papers attempted
- 2 judges evaluate each
- All output files created
- Browser loads and works

---

## Running Full Pipeline

```bash
# Navigate to project
cd research-swarm

# Activate virtual environment
source venv/bin/activate

# Set API keys (if not in .env)
export ANTHROPIC_API_KEY=sk-ant-...
export OPENROUTER_API_KEY=sk-or-...

# Run API tests first
python3 scripts/test_apis.py

# Test mode (always run first)
python3 -m src.swarm --test

# If test passes, full run
python3 -m src.swarm

# Commit run metadata to git (optional)
cp swarm_output/rankings_*.json runs/
git add runs/
git commit -m "Run completed: $(date +%Y%m%d)"
git push
```

---

## Expected Outputs

After successful run:

```
research-swarm/
├── src/                       # Source code (tracked in git)
├── scripts/                   # Utility scripts (tracked in git)
├── runs/                      # Run metadata only (tracked in git)
│   └── rankings_20250111.json
├── swarm_output/              # Full outputs (NOT in git)
│   ├── papers/
│   │   ├── paper_YYYYMMDD_HHMMSS_000/
│   │   │   ├── package.json
│   │   │   ├── analysis.py
│   │   │   ├── paper.md
│   │   │   ├── output.txt
│   │   │   └── trading_signals.json
│   │   ├── paper_YYYYMMDD_HHMMSS_001/
│   │   └── ...
│   ├── rankings_YYYYMMDD_HHMMSS.json
│   ├── analysis_bundle.json
│   ├── analysis_bundle_top20.json
│   ├── analysis_bundle_signals.json
│   ├── analysis_bundle_summaries.json
│   ├── analysis_summary.md
│   ├── browser.html
│   └── prompts.md
└── swarm_test/                # Test outputs (NOT in git)
    └── ...
```

---

## Error Handling Notes

1. **API errors**: Logged and paper continues with error in errors list
2. **JSON parse failures**: Returns `{"parse_error": true, "raw": ...}`
3. **Execution timeout**: Returns `EXECUTION_ERROR: Timed out`
4. **Data unavailable**: Status set to `failed_data`, skipped in evaluation
5. **Exceptions in async gather**: Filtered out, logged in stats

---

## Cost Estimates

| Mode | Papers | Judges | Est. Cost | Est. Time |
|------|--------|--------|-----------|-----------|
| Test | 3 | 2 | $1-2 | 5 min |
| Full | 100 | 5 | $35-50 | 1-2 hours |

---

## Common Issues

1. **"No module named anthropic"**: Run `pip3 install anthropic httpx`
2. **OpenRouter 401**: Check OPENROUTER_API_KEY is set correctly
3. **All papers fail_data**: Data sources may be rate-limited; reduce `max_parallel` in config
4. **Execution timeouts**: Increase `code_timeout` in config
5. **Browser blank**: Check browser.html was created; open dev console for JS errors
6. **Import errors**: Make sure you're running from repo root with `python3 -m src.swarm`
7. **Git push rejected**: Pull first with `git pull --rebase origin main`

---

## Development Workflow

### Making Changes

```bash
# Create feature branch
git checkout -b feature/improve-prompts

# Make changes
# ... edit files ...

# Test changes
python3 -m src.swarm --test

# Commit
git add -A
git commit -m "Improve ideation prompts for better data source specificity"

# Push branch
git push -u origin feature/improve-prompts

# Create PR on GitHub, or merge locally:
git checkout main
git merge feature/improve-prompts
git push origin main
```

### Iterating on Prompts

Prompts are the most likely thing to need tuning. Keep them in `src/prompts.py` and iterate:

```bash
# Edit prompts
vim src/prompts.py

# Test with single paper
python3 -c "
from src.config import SwarmConfig
from src.swarm import ResearchSwarm
import asyncio

config = SwarmConfig(test_mode=True, test_n_papers=1)
swarm = ResearchSwarm(config)
asyncio.run(swarm.run())
"

# If good, commit
git add src/prompts.py
git commit -m "Tune ideation prompt: more specific data URLs"
git push
```
