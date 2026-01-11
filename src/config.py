"""Configuration for the Research Swarm pipeline."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SwarmConfig:
    """Configuration for the research swarm pipeline."""

    # Scale
    n_papers: int = 100
    max_parallel: int = 15

    # Models
    generation_model: str = "claude-opus-4-5-20251101"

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
        """Return number of papers based on test mode."""
        return self.test_n_papers if self.test_mode else self.n_papers

    @property
    def effective_judge_models(self) -> list:
        """Return judge models based on test mode."""
        return self.test_judge_models if self.test_mode else self.judge_models
