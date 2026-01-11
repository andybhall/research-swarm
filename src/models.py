"""Data models for the Research Swarm pipeline."""

from dataclasses import dataclass, field, asdict
from pathlib import Path
import json


@dataclass
class PaperPackage:
    """Complete package for a generated research paper."""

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

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return asdict(self)

    def save(self, output_dir: Path) -> None:
        """Save paper package to output directory."""
        paper_dir = output_dir / self.id
        paper_dir.mkdir(parents=True, exist_ok=True)

        # Save full package as JSON
        with open(paper_dir / "package.json", "w") as f:
            json.dump(self.to_dict(), f, indent=2, default=str)

        # Save analysis code separately
        with open(paper_dir / "analysis.py", "w") as f:
            f.write(self.analysis_code)

        # Save paper text as markdown
        with open(paper_dir / "paper.md", "w") as f:
            f.write(self.paper_text)

        # Save execution output
        with open(paper_dir / "output.txt", "w") as f:
            f.write(self.analysis_output)

        # Save trading signals if present
        if self.trading_signals:
            with open(paper_dir / "trading_signals.json", "w") as f:
                json.dump(self.trading_signals, f, indent=2)


@dataclass
class JudgeScore:
    """Evaluation score from a single judge model."""

    paper_id: str
    model: str
    scores: dict
    rationale: str
    red_flags: list
    raw_response: str = ""
