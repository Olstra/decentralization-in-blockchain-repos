import logging
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from statistics import fmean

import matplotlib.pyplot as plt
from sqlalchemy import MetaData, Table, inspect, select
from sqlmodel import Session

from src.analysis.decentrality_analysis.models.analysis_result import AnalysisResult
from src.analysis.decentrality_analysis.models.centrality_category import (
    CentralityCategory,
)
from src.analysis.decentrality_analysis.models.metric_type import MetricType
from src.analysis.issue_resolution_time.models.analysis_issue import AnalysisIssue
from src.data_collection.repo.repo import Repo
from src.shared.paths import RESULTS_OUTPUT_DIR

_logger = logging.getLogger(__name__)
_SECONDS_PER_DAY = 24 * 60 * 60


class VisualizationService:
    def __init__(self, output_dir: Path = RESULTS_OUTPUT_DIR) -> None:
        self.output_dir = output_dir

    def create_visualizations(self, session: Session) -> list[Path]:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        written_files: list[Path] = []

        plots = (
            (
                "commits_satoshi_index.png",
                "Commit Satoshi index by repository group",
                "Satoshi index",
                "analysis_commits",
                CentralityCategory.REF_CLIENT_DEV,
                MetricType.SATOSHI_INDEX,
            ),
            (
                "commits_gini_index.png",
                "Commit Gini index by repository group",
                "Gini index",
                "analysis_commits",
                CentralityCategory.REF_CLIENT_DEV,
                MetricType.GINI_INDEX,
            ),
            (
                "pull_requests_satoshi_index.png",
                "Pull request Satoshi index by repository group",
                "Satoshi index",
                "analysis_pull_requests",
                CentralityCategory.IMPROVEMENT_PROTOCOL,
                MetricType.SATOSHI_INDEX,
            ),
            (
                "pull_requests_gini_index.png",
                "Pull request Gini index by repository group",
                "Gini index",
                "analysis_pull_requests",
                CentralityCategory.IMPROVEMENT_PROTOCOL,
                MetricType.GINI_INDEX,
            ),
        )

        for filename, title, ylabel, table_name, category, metric in plots:
            samples = self._load_centrality_samples(
                session,
                table_name,
                category,
                metric,
            )
            path = self._write_boxplot(filename, title, ylabel, samples)
            if path is not None:
                written_files.append(path)

        issue_samples = self._load_issue_resolution_samples(session)
        issue_samples = {
            group: [seconds / _SECONDS_PER_DAY for seconds in values]
            for group, values in issue_samples.items()
        }
        path = self._write_boxplot(
            "issue_resolution_time.png",
            "Issue resolution time by repository group",
            "Resolution time (days)",
            issue_samples,
        )
        if path is not None:
            written_files.append(path)

        return written_files

    @staticmethod
    def _load_centrality_samples(
        session: Session,
        requested_table: str,
        category: CentralityCategory,
        metric: MetricType,
    ) -> dict[str, list[float]]:
        connection = session.connection()
        available_tables = set(inspect(connection).get_table_names())
        if requested_table not in available_tables:
            if "analysis_results" not in available_tables:
                raise RuntimeError(
                    f"Neither '{requested_table}' nor 'analysis_results' exists."
                )
            query = (
                select(AnalysisResult.repo_id, Repo.blockchain, AnalysisResult.result)
                .join(Repo, AnalysisResult.repo_id == Repo.id)
                .where(
                    AnalysisResult.centrality_category == category,
                    AnalysisResult.metric == metric,
                    AnalysisResult.result.is_not(None),
                )
            )
            return VisualizationService._average_samples(session.exec(query).all())

        result_table = Table(
            requested_table,
            MetaData(),
            autoload_with=connection,
        )

        filters = []
        if "metric" in result_table.c and "result" in result_table.c:
            value_column = result_table.c.result
            filters.append(result_table.c.metric.in_((metric.name, metric.value)))
            if "centrality_category" in result_table.c:
                filters.append(
                    result_table.c.centrality_category.in_(
                        (category.name, category.value)
                    )
                )
        else:
            metric_column_name = (
                ("nakamoto_index", "satoshi_index")
                if metric is MetricType.SATOSHI_INDEX
                else ("gini_index",)
            )
            value_column = next(
                (
                    result_table.c[name]
                    for name in metric_column_name
                    if name in result_table.c
                ),
                None,
            )
            if value_column is None:
                raise ValueError(
                    f"Table '{requested_table}' has no column for {metric.value}."
                )

        query = (
            select(result_table.c.repo_id, Repo.blockchain, value_column)
            .select_from(
                result_table.join(Repo.__table__, result_table.c.repo_id == Repo.id)
            )
            .where(*filters, value_column.is_not(None))
        )
        return VisualizationService._average_samples(session.execute(query).all())

    @staticmethod
    def _load_issue_resolution_samples(session: Session) -> dict[str, list[float]]:
        query = (
            select(
                AnalysisIssue.repo_id,
                Repo.blockchain,
                AnalysisIssue.total_solving_time_simple,
            )
            .join(Repo, AnalysisIssue.repo_id == Repo.id)
            .where(AnalysisIssue.total_solving_time_simple.is_not(None))
        )
        return VisualizationService._average_samples(session.exec(query).all())

    @staticmethod
    def _average_samples(rows: Sequence[Sequence[object]]) -> dict[str, list[float]]:
        values_by_repo: dict[int, list[float]] = defaultdict(list)
        blockchain_by_repo: dict[int, bool] = {}

        for repo_id, blockchain, raw_value in rows:
            if raw_value is None:
                continue
            if not isinstance(repo_id, int):
                raise TypeError(
                    f"Invalid repository ID in analysis result: {repo_id!r}"
                )

            values_by_repo[repo_id].append(float(raw_value))
            blockchain_by_repo[repo_id] = isinstance(blockchain, str) and bool(
                blockchain.strip()
            )

        samples: dict[str, list[float]] = {
            "Blockchain": [],
            "Non-blockchain": [],
        }
        for repo_id, values in values_by_repo.items():
            group = "Blockchain" if blockchain_by_repo[repo_id] else "Non-blockchain"
            samples[group].append(fmean(values))

        return samples

    def _write_boxplot(
        self,
        filename: str,
        title: str,
        ylabel: str,
        samples: dict[str, list[float]],
    ) -> Path | None:
        groups = [(label, values) for label, values in samples.items() if values]
        if not groups:
            _logger.warning("Skipping %s: no analysis results are available.", filename)
            return None

        figure, axis = plt.subplots(figsize=(8, 6))
        try:
            axis.boxplot(
                [values for _, values in groups],
                tick_labels=[label for label, _ in groups],
            )
            axis.set_title(title)
            axis.set_ylabel(ylabel)
            axis.grid(axis="y", alpha=0.3)
            figure.tight_layout()
            path = self.output_dir / filename
            figure.savefig(path, dpi=150)
            return path
        finally:
            plt.close(figure)
