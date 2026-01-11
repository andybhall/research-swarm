#!/usr/bin/env python3
"""Preview research ideas without running full pipeline.

Usage:
    python3 scripts/preview_ideas.py          # Generate 10 ideas
    python3 scripts/preview_ideas.py 20       # Generate 20 ideas
    python3 scripts/preview_ideas.py 10 --json  # Output as JSON
"""

import asyncio
import json
import sys
import random
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import anthropic
from src.config import SwarmConfig
from src.prompts import IDEATION_SYSTEM


async def generate_ideas(n_ideas: int = 10, output_json: bool = False):
    """Generate research ideas only."""

    config = SwarmConfig()
    client = anthropic.Anthropic()

    print(f"\n{'='*70}")
    print(f"RESEARCH IDEA PREVIEW - Generating {n_ideas} ideas")
    print(f"{'='*70}\n")

    ideas = []

    for i in range(n_ideas):
        domain = random.choice(config.domains)

        print(f"[{i+1}/{n_ideas}] Generating idea for: {domain}...", end=" ", flush=True)

        try:
            response = client.messages.create(
                model=config.generation_model,
                max_tokens=2000,
                system=IDEATION_SYSTEM.format(
                    available_data="\n".join(f"- {d}" for d in config.available_data),
                    domain=domain
                ),
                messages=[{"role": "user", "content": "Generate a research idea. Use ONLY verified data sources."}]
            )

            raw = response.content[0].text

            # Parse JSON
            try:
                idea = json.loads(raw)
            except json.JSONDecodeError:
                # Try to extract from markdown
                if "```json" in raw:
                    start = raw.find("```json") + 7
                    end = raw.find("```", start)
                    idea = json.loads(raw[start:end].strip())
                elif "```" in raw:
                    start = raw.find("```") + 3
                    end = raw.find("```", start)
                    idea = json.loads(raw[start:end].strip())
                else:
                    idea = {"parse_error": True, "raw": raw[:200]}

            idea["_domain"] = domain
            idea["_index"] = i + 1
            ideas.append(idea)

            title = idea.get("title", "Parse Error")[:50]
            print(f"✓ {title}")

        except Exception as e:
            print(f"✗ Error: {e}")
            ideas.append({"_error": str(e), "_domain": domain, "_index": i + 1})

    # Output
    if output_json:
        output_path = Path("swarm_test/idea_preview.json")
        output_path.parent.mkdir(exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(ideas, f, indent=2)
        print(f"\nSaved to: {output_path}")
    else:
        print(f"\n{'='*70}")
        print("GENERATED IDEAS")
        print(f"{'='*70}\n")

        for idea in ideas:
            if idea.get("parse_error") or idea.get("_error"):
                print(f"[{idea['_index']}] ERROR - {idea.get('_error', 'Parse failed')}")
                print()
                continue

            print(f"[{idea['_index']}] {idea.get('title', 'Untitled')}")
            print(f"    Domain: {idea['_domain']}")
            print(f"    Question: {idea.get('question', 'N/A')[:100]}")
            print(f"    Hypothesis: {idea.get('hypothesis', 'N/A')[:100]}")
            print(f"    Method: {idea.get('method', 'N/A')}")
            print(f"    Data Sources:")
            for ds in idea.get("data_sources", []):
                print(f"      - {ds.get('name', 'Unknown')}: {ds.get('url', 'No URL')[:60]}...")
            print(f"    Market Relevance: {idea.get('market_relevance', 'N/A')[:100]}")
            print()

    # Summary stats
    print(f"{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")

    successful = [i for i in ideas if not i.get("parse_error") and not i.get("_error")]
    print(f"Successfully generated: {len(successful)}/{n_ideas}")

    # Domain distribution
    domain_counts = {}
    for idea in successful:
        d = idea.get("_domain", "unknown")
        domain_counts[d] = domain_counts.get(d, 0) + 1

    print(f"\nBy domain:")
    for domain, count in sorted(domain_counts.items(), key=lambda x: -x[1]):
        print(f"  {domain}: {count}")

    # Data source usage
    source_counts = {}
    for idea in successful:
        for ds in idea.get("data_sources", []):
            url = ds.get("url", "")
            if "voteview" in url.lower():
                source_counts["VoteView"] = source_counts.get("VoteView", 0) + 1
            elif "manifold" in url.lower():
                source_counts["Manifold"] = source_counts.get("Manifold", 0) + 1
            elif "wikipedia" in url.lower():
                source_counts["Wikipedia"] = source_counts.get("Wikipedia", 0) + 1
            else:
                source_counts["Other"] = source_counts.get("Other", 0) + 1

    print(f"\nData sources used:")
    for source, count in sorted(source_counts.items(), key=lambda x: -x[1]):
        print(f"  {source}: {count}")

    return ideas


if __name__ == "__main__":
    n = 10
    output_json = False

    for arg in sys.argv[1:]:
        if arg == "--json":
            output_json = True
        elif arg.isdigit():
            n = int(arg)

    asyncio.run(generate_ideas(n, output_json))
