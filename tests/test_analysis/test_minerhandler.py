import sqlite3
import subprocess
import tempfile
import unittest
from concurrent.futures import Future
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import create_engine
from src.import_repos_metadata import ensure_repository_table_columns
from src.minerhandler import (
    GitCloneError,
    _format_active_worker_summary,
    append_history_finding,
    clone_repository,
    ensure_analysis_columns,
    is_safe_windows_archive_path,
    read_history_checkpoint,
    repository_temp_directory,
    resolve_repository_table,
    run_batch,
    terminate_process_pool,
    write_history_checkpoint,
)
from test_analysis.dependency_analysis.miners import OOMiner, miner_group_for_language


class ArchitectureMinerTests(unittest.TestCase):
    def test_repository_table_migration_adds_missing_model_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            db_file = Path(directory) / "test.db"
            engine = create_engine(f"sqlite:///{db_file}")
            with engine.begin() as connection:
                connection.exec_driver_sql(
                    "CREATE TABLE repos "
                    "(id INTEGER PRIMARY KEY, url TEXT NOT NULL, Category TEXT)"
                )

            ensure_repository_table_columns(engine)

            with engine.connect() as connection:
                columns = {
                    row[1]
                    for row in connection.exec_driver_sql("PRAGMA table_info(repos)")
                }
                id_primary_key = next(
                    row
                    for row in connection.exec_driver_sql("PRAGMA table_info(repos)")
                    if row[1] == "id"
                )[5]

            engine.dispose()

        self.assertEqual(id_primary_key, 1)
        self.assertIn("dependency_density", columns)
        self.assertIn("analysis_status", columns)
        self.assertIn("miner_group", columns)

    def test_repository_temp_directory_uses_short_prefix_and_cleans_up(self):
        with repository_temp_directory() as temporary:
            repository = temporary / "r"
            repository.mkdir()
            (repository / "sample.txt").write_text("test", encoding="utf-8")
            self.assertTrue(repository.exists())
            self.assertLessEqual(len(temporary.name), 12)

        self.assertFalse(temporary.exists())

    def test_process_pool_timeout_terminates_and_reaps_workers(self):
        class WorkerProcess:
            def __init__(self):
                self.terminate_called = False
                self.join_called = False
                self.alive = True

            def is_alive(self):
                return self.alive

            def terminate(self):
                self.terminate_called = True
                self.alive = False

            def join(self, timeout=None):
                del timeout
                self.join_called = True

        class Executor:
            def __init__(self):
                self.shutdown_called = False
                self._processes = {1: WorkerProcess()}

            def shutdown(self, wait=True, cancel_futures=True):
                del wait, cancel_futures
                self.shutdown_called = True

        executor = Executor()
        terminate_process_pool(executor)

        process = executor._processes[1]
        self.assertTrue(executor.shutdown_called)
        self.assertTrue(process.terminate_called)
        self.assertTrue(process.join_called)

    def test_windows_archive_filter_rejects_colons_and_reserved_names(self):
        self.assertFalse(is_safe_windows_archive_path("test/fuzz/id:000000"))
        self.assertFalse(is_safe_windows_archive_path("docs/md/node:stream"))
        self.assertFalse(is_safe_windows_archive_path("docs/NUL/file.txt"))
        self.assertFalse(is_safe_windows_archive_path("docs/trailing./file.txt"))
        self.assertTrue(is_safe_windows_archive_path("src/miner.py"))

    def test_history_checkpoint_and_jsonl_persistence(self):
        row_key = 999999991
        checkpoint_file, findings_file = (
            read_history_checkpoint(row_key),
            None,
        )
        del checkpoint_file

        initial = read_history_checkpoint(row_key)
        initial["completed_intervals"] = 2
        initial["last_processed_sha"] = "sha-400"
        write_history_checkpoint(row_key, initial)
        append_history_finding(
            row_key,
            {
                "interval": 2,
                "end_sha": "sha-400",
                "status": "completed",
            },
        )

        restored = read_history_checkpoint(row_key)
        from src.minerhandler import checkpoint_paths

        _, findings_file = checkpoint_paths(row_key)

        self.assertEqual(restored["completed_intervals"], 2)
        self.assertEqual(restored["last_processed_sha"], "sha-400")
        self.assertIn('"end_sha": "sha-400"', findings_file.read_text(encoding="utf-8"))

        checkpoint_file, findings_file = checkpoint_paths(row_key)
        checkpoint_file.unlink(missing_ok=True)
        findings_file.unlink(missing_ok=True)

    def test_miner_reports_live_file_progress(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "one.py").write_text(
                "import os\ndef first():\n    return 1\n",
                encoding="utf-8",
            )
            (root / "two.py").write_text(
                "import one\ndef second():\n    return 2\n",
                encoding="utf-8",
            )
            updates = []
            metrics = OOMiner().analyze(
                root,
                progress_callback=lambda processed, total, path: updates.append(
                    (processed, total, path)
                ),
            )

        self.assertEqual(
            set(metrics),
            {
                "dependency_density",
                "efferent_coupling",
                "afferent_coupling",
                "instability",
                "cohesion",
            },
        )
        self.assertTrue(updates)
        self.assertEqual(updates[-1][0:2], (2, 2))
        self.assertIn("two.py", updates[-1][2])

    def test_large_source_file_is_skipped_without_progress_stall(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            small = root / "small.py"
            small.write_text("def small():\n    return 1\n", encoding="utf-8")
            large = root / "bundle.py"
            large.write_text("x" * (2 * 1024 * 1024 + 1), encoding="utf-8")

            updates = []
            metrics = OOMiner().analyze(
                root,
                progress_callback=lambda processed, total, path: updates.append(
                    (processed, total, path)
                ),
            )

        self.assertEqual(
            set(metrics),
            {
                "dependency_density",
                "efferent_coupling",
                "afferent_coupling",
                "instability",
                "cohesion",
            },
        )
        self.assertTrue(updates)
        self.assertEqual(updates[-1][0:2], (1, 1))

    def test_active_worker_summary_includes_elapsed_timeout(self):
        row_key = 999999992
        from unittest.mock import MagicMock

        from src.minerhandler import checkpoint_paths

        checkpoint_file, _findings_file = checkpoint_paths(row_key)
        write_history_checkpoint(
            row_key,
            {
                "stage": "analyzing_interval",
                "current_interval": 2,
                "total_intervals": 3,
                "files_processed": 50,
                "files_total": 100,
            },
        )
        future = MagicMock()
        future_tuple = (
            row_key,
            "example",
            "https://example.com/repo",
            "Python",
            __import__("time").monotonic(),
        )
        summary = _format_active_worker_summary(
            {future: future_tuple},
            2400,
        )
        checkpoint_file.unlink(missing_ok=True)

        self.assertIn("elapsed=", summary)
        self.assertIn("/2400s", summary)
        self.assertIn("[50/100 files]", summary)

    def test_git_clone_disables_interactive_prompts(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "repository"
            with patch("src.minerhandler.subprocess.run") as run:
                clone_repository(
                    "https://api.github.com/repos/example/repository",
                    destination,
                    30,
                )

        run.assert_called_once()
        command = run.call_args.args[0]
        environment = run.call_args.kwargs["env"]
        self.assertIn("core.longpaths=true", command)
        self.assertIn("core.protectNTFS=false", command)
        self.assertIn("--no-checkout", command)
        self.assertIn("--no-tags", command)
        self.assertIn("--single-branch", command)
        self.assertEqual(environment["GIT_TERMINAL_PROMPT"], "0")
        self.assertEqual(environment["GCM_INTERACTIVE"], "Never")

    def test_git_clone_exit_128_has_actionable_error(self):
        error = subprocess.CalledProcessError(
            128,
            ["git", "clone"],
            stderr="fatal: repository not found",
        )
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "repository"
            with patch("src.minerhandler.subprocess.run", side_effect=error):
                with self.assertRaises(GitCloneError) as raised:
                    clone_repository(
                        "https://github.com/example/deleted",
                        destination,
                        30,
                    )

        self.assertIn("exit status 128", str(raised.exception))
        self.assertIn("repository not found", str(raised.exception))

    def test_analysis_columns_are_added_once(self):
        with tempfile.TemporaryDirectory() as directory:
            db_file = Path(directory) / "test.db"
            connection = sqlite3.connect(db_file)
            connection.execute(
                "CREATE TABLE final_analysis_dataset "
                "(id INTEGER PRIMARY KEY, url TEXT, language TEXT)"
            )
            connection.commit()

            table = resolve_repository_table(connection)
            ensure_analysis_columns(connection, table)
            ensure_analysis_columns(connection, table)
            columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(final_analysis_dataset)"
                )
            }
            connection.close()

        expected = {
            "dependency_density",
            "efferent_coupling",
            "afferent_coupling",
            "instability",
            "cohesion",
            "analysis_status",
            "error_log",
            "miner_group",
        }
        self.assertTrue(expected.issubset(columns))

    def test_miner_group_routing(self):
        self.assertEqual(miner_group_for_language("Java"), "oo_imperative")
        self.assertEqual(miner_group_for_language("Haskell"), "functional")
        self.assertEqual(miner_group_for_language("HTML"), "markup_config")
        self.assertEqual(miner_group_for_language("UnknownLanguage"), "fallback")

    def test_dependency_density_and_coupling(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.py").write_text(
                "import b\ndef method_one():\n    return shared\n",
                encoding="utf-8",
            )
            (root / "b.py").write_text(
                "import a\ndef method_two():\n    return shared\n",
                encoding="utf-8",
            )

            metrics = OOMiner().analyze(root)

            self.assertEqual(metrics["dependency_density"], 1.0)
            self.assertEqual(metrics["efferent_coupling"], 1.0)
            self.assertEqual(metrics["afferent_coupling"], 1.0)
            self.assertEqual(metrics["instability"], 0.5)
            self.assertEqual(
                set(metrics),
                {
                    "dependency_density",
                    "efferent_coupling",
                    "afferent_coupling",
                    "instability",
                    "cohesion",
                },
            )

    def test_coupling_metrics_use_per_module_maxima(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "hub.py").write_text(
                "value = 1\n",
                encoding="utf-8",
            )
            (root / "a.py").write_text(
                "import hub\nimport c\nimport d\n",
                encoding="utf-8",
            )
            (root / "b.py").write_text(
                "import hub\n",
                encoding="utf-8",
            )
            (root / "c.py").write_text(
                "value = 1\n",
                encoding="utf-8",
            )
            (root / "d.py").write_text(
                "value = 1\n",
                encoding="utf-8",
            )

            metrics = OOMiner().analyze(root)

            self.assertEqual(metrics["efferent_coupling"], 3.0)
            self.assertEqual(metrics["afferent_coupling"], 2.0)
            self.assertEqual(
                metrics["instability"],
                (1.0 + 1.0 + 0.0 + 0.0 + 0.0) / 5,
            )

    def test_reset_failed_and_zero_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            db_file = Path(directory) / "test.db"
            connection = sqlite3.connect(db_file)
            connection.execute(
                "CREATE TABLE final_analysis_dataset "
                "(id INTEGER PRIMARY KEY, url TEXT, language TEXT, "
                "analysis_status TEXT, error_log TEXT)"
            )
            connection.execute(
                "INSERT INTO final_analysis_dataset "
                "(id, url, language, analysis_status, error_log) "
                "VALUES (1, NULL, 'Python', 'failed', 'old error')"
            )
            connection.commit()
            connection.close()
            connection.close()

            completed, failed = run_batch(
                db_file,
                limit=0,
                workers=1,
            )

            connection = sqlite3.connect(db_file)
            status = connection.execute(
                "SELECT analysis_status FROM final_analysis_dataset WHERE id=1"
            ).fetchone()[0]
            connection.close()

        self.assertEqual((completed, failed), (0, 0))
        self.assertEqual(status, "pending")

    def test_run_batch_skips_completed_and_retries_failed_repositories_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            db_file = Path(directory) / "test.db"
            connection = sqlite3.connect(db_file)
            connection.execute(
                "CREATE TABLE final_analysis_dataset "
                "(id INTEGER PRIMARY KEY, url TEXT, language TEXT, "
                "analysis_status TEXT, error_log TEXT)"
            )
            connection.executemany(
                "INSERT INTO final_analysis_dataset "
                "(id, url, language, analysis_status, error_log) "
                "VALUES (?, ?, ?, ?, ?)",
                [
                    (
                        1,
                        "https://github.com/example/completed",
                        "Python",
                        "completed",
                        None,
                    ),
                    (
                        2,
                        "https://github.com/example/pending",
                        "Python",
                        "pending",
                        None,
                    ),
                    (
                        3,
                        "https://github.com/example/failed",
                        "Python",
                        "failed",
                        "old error",
                    ),
                    (4, None, "Python", None, None),
                ],
            )
            connection.commit()
            connection.close()

            class InlineExecutor:
                def __init__(self, max_workers=None):
                    pass

                def submit(self, function, *args):
                    future = Future()
                    try:
                        future.set_result(function(*args))
                    except Exception as error:
                        future.set_exception(error)
                    return future

                def shutdown(self, wait=True, cancel_futures=True):
                    pass

            with (
                patch(
                    "src.minerhandler.process_repository_task",
                    return_value={
                        "status": "completed",
                        "metrics": {
                            "dependency_density": 0.0,
                            "efferent_coupling": 0.0,
                            "afferent_coupling": 0.0,
                            "instability": 0.0,
                            "cohesion": 0.0,
                        },
                        "miner_group": "oo_imperative",
                        "error": None,
                    },
                ),
                patch(
                    "src.minerhandler.ProcessPoolExecutor",
                    InlineExecutor,
                ),
            ):
                completed, failed = run_batch(
                    db_file,
                    workers=1,
                )

            connection = sqlite3.connect(db_file)
            statuses = dict(
                connection.execute(
                    "SELECT id, analysis_status FROM final_analysis_dataset ORDER BY id"
                ).fetchall()
            )
            connection.close()

        self.assertEqual((completed, failed), (2, 1))
        self.assertEqual(statuses[1], "completed")
        self.assertEqual(statuses[2], "completed")
        self.assertEqual(statuses[3], "completed")
        self.assertEqual(statuses[4], "failed")


if __name__ == "__main__":
    unittest.main()
