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

- `swarm_output/browser_*.html` - Interactive paper browser
- `swarm_output/analysis_bundle_*.json` - Full data for AI analysis
- `swarm_output/analysis_bundle_signals_*.json` - Trading insights only
- `swarm_output/papers/` - Individual paper packages

## Architecture

1. **Generation** (Opus 4.5): Ideation → Data Scout → Analysis → Writing
2. **Evaluation** (Diverse Council): Claude, GPT-4o, Gemini, DeepSeek, Llama via OpenRouter
3. **Post-processing**: Trading signals, summaries, browser interface

## Key Constraints

- **Real data only** - No synthetic data fallbacks
- **Test mode first** - Always run `--test` before full pipeline
- **Incremental saves** - Papers saved immediately after generation

## File Structure

```
research-swarm/
├── src/
│   ├── swarm.py          # Main pipeline
│   ├── config.py         # Configuration
│   ├── prompts.py        # LLM prompts
│   ├── models.py         # Data structures
│   └── outputs.py        # Output builders
├── scripts/
│   └── test_apis.py      # API connectivity tests
├── runs/                  # Run metadata (tracked)
├── swarm_output/          # Full outputs (not tracked)
└── swarm_test/            # Test outputs (not tracked)
```

## Cost Estimates

| Mode | Papers | Judges | Est. Cost |
|------|--------|--------|-----------|
| Test | 3 | 2 | $1-2 |
| Full | 100 | 5 | $35-50 |

See `INSTRUCTIONS.md` for full implementation details.
