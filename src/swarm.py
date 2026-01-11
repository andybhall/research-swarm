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

from dotenv import load_dotenv
load_dotenv()  # Load .env file from current directory

from .config import SwarmConfig
from .models import PaperPackage, JudgeScore
from .prompts import (
    IDEATION_SYSTEM, DATA_SCOUT_SYSTEM, ANALYSIS_SYSTEM,
    WRITER_SYSTEM, JUDGE_SYSTEM, TRADING_SIGNAL_SYSTEM,
    EXECUTIVE_SUMMARY_SYSTEM
)


class ResearchSwarm:
    """Autonomous research paper generation pipeline."""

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

            # Set up environment with SSL certificates
            env = os.environ.copy()
            try:
                import certifi
                env['SSL_CERT_FILE'] = certifi.where()
                env['REQUESTS_CA_BUNDLE'] = certifi.where()
            except ImportError:
                pass

            try:
                result = subprocess.run(
                    ['python3', f.name],
                    capture_output=True,
                    text=True,
                    timeout=self.config.code_timeout,
                    cwd=tempfile.gettempdir(),
                    env=env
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
        except json.JSONDecodeError:
            pass

        # Try to extract JSON from markdown code blocks
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end > start:
                try:
                    return json.loads(text[start:end].strip())
                except json.JSONDecodeError:
                    pass

        if "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            if end > start:
                try:
                    return json.loads(text[start:end].strip())
                except json.JSONDecodeError:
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

    def validate_output(self, output: str) -> bool:
        """Check if output contains valid results."""
        # Check for explicit failure markers
        failure_markers = [
            "DATA_LOAD_FAILED",
            "FAILED: No data",
            "Error loading",
            "HTTP Error 403",
            "HTTP Error 404",
        ]

        # Count failures vs successes
        failure_count = sum(1 for marker in failure_markers if marker in output)

        # Check for success markers
        success_markers = [
            "SUCCESS:",
            "RESULTS SUMMARY",
            "Loaded",
            "observations",
        ]
        success_count = sum(1 for marker in success_markers if marker in output)

        # Check for actual numerical results (coefficients, p-values, etc.)
        import re
        has_numbers = bool(re.search(r'(coefficient|p-value|mean|std|count|correlation|r-squared|R²).*?[\d.]+', output, re.IGNORECASE))
        has_results_section = "RESULTS" in output.upper() or "SUMMARY" in output.upper()

        # Valid if: has success markers, has numbers, and not too many failures
        return (success_count >= 2 and has_numbers and has_results_section) or (success_count > failure_count and has_numbers)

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

        # === Stage 4b: Validate Output ===
        has_valid_results = self.validate_output(output)
        if not has_valid_results and status == "completed":
            status = "failed_no_results"
            errors.append("Output missing valid results or RESULTS SUMMARY")
            print(f"[{paper_id}] FAILED - no valid results in output")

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

        # === Stage 5b: Validate Paper ===
        if "PAPER_GENERATION_FAILED" in paper_text:
            if status == "completed":
                status = "failed_no_results"
            errors.append("Paper generation failed - no valid results")
            print(f"[{paper_id}] FAILED - paper generation failed")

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

    def _truncate_output_smart(self, output: str, max_chars: int = 4000) -> str:
        """Truncate output but prioritize RESULTS SUMMARY section."""
        if len(output) <= max_chars:
            return output

        # Find RESULTS SUMMARY section
        results_idx = output.upper().find("RESULTS SUMMARY")
        if results_idx == -1:
            results_idx = output.upper().find("=== RESULTS")

        if results_idx > 0:
            # Include beginning (data loading) + results section
            beginning = output[:1500]
            results_section = output[max(0, results_idx - 200):][:2500]
            return f"{beginning}\n\n[... truncated ...]\n\n{results_section}"
        else:
            # No results section found, take beginning and end
            return output[:2000] + "\n\n[... truncated ...]\n\n" + output[-2000:]

    async def evaluate_paper(self, package: PaperPackage, model: str) -> JudgeScore:
        """Single judge evaluation via OpenRouter."""

        # Smart truncation to include results
        truncated_output = self._truncate_output_smart(package.analysis_output, 4000)

        prompt = JUDGE_SYSTEM.format(
            paper=package.paper_text[:6000],
            code=package.analysis_code[:3000],
            output=truncated_output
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

    async def run_council(self, packages: list) -> list:
        """Run diverse model council."""

        completed = [p for p in packages if p.status == "completed"]
        models = self.config.effective_judge_models

        print(f"\n{'='*60}")
        print(f"COUNCIL: {len(completed)} papers x {len(models)} models")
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

    async def post_process(self, packages: list, rankings: list):
        """Generate signals, summaries, and outputs."""

        completed = [p for p in packages if p.status == "completed"]

        print(f"\nPost-processing {len(completed)} papers...")

        for package in completed:
            package.trading_signals = await self.extract_trading_signals(package)
            package.executive_summary = await self.generate_executive_summary(package)
            package.save(self.config.output_dir / "papers")

        # Build all output files
        self.build_outputs(packages, rankings)

    def build_outputs(self, packages: list, rankings: list):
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

        # Print any exceptions for debugging
        for i, exc in enumerate(exceptions):
            print(f"Exception {i}: {type(exc).__name__}: {exc}")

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

        # Store browser path for auto-open
        self.browser_path = self.config.output_dir / f"browser_{self.run_id}.html"

        print(f"\nOutputs: {self.config.output_dir}/")

        return rankings, packages


async def main(config: SwarmConfig):
    """Entry point for pipeline execution."""
    swarm = ResearchSwarm(config)
    return await swarm.run()


if __name__ == "__main__":
    import webbrowser

    test_mode = "--test" in sys.argv
    no_open = "--no-open" in sys.argv

    config = SwarmConfig(
        test_mode=test_mode,
        output_dir=Path("./swarm_test" if test_mode else "./swarm_output")
    )

    swarm = ResearchSwarm(config)
    asyncio.run(swarm.run())

    # Auto-open browser unless --no-open flag
    if not no_open and hasattr(swarm, 'browser_path') and swarm.browser_path.exists():
        print(f"\nOpening browser: {swarm.browser_path}")
        webbrowser.open(f"file://{swarm.browser_path.resolve()}")
