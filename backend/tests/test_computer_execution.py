"""Functional tests for task-local observations and action reporting."""

import os
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, local
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import computer_use
from computer_execution import execute_observed_action

_bootstrap = tempfile.TemporaryDirectory(prefix="arisa-computer-execution-")
with patch.dict(os.environ, {"DATABASE_PATH": str(Path(_bootstrap.name) / "test.sqlite3")}):
    import main as backend


class ComputerExecutionTests(unittest.TestCase):
    def test_action_reports_observation_without_claiming_click_outcome(self):
        with patch.object(computer_use, "computer_action", return_value={"success": True}), \
             patch.object(computer_use, "observe_screen", return_value={"active_window": "Editor"}):
            result = execute_observed_action("click_control", target="Open")
        self.assertEqual(result["verification"]["status"], "observed")
        self.assertEqual(result["observation"]["active_window"], "Editor")

    def test_focus_verifies_matching_window(self):
        with patch.object(computer_use, "computer_action", return_value={"success": True}), \
             patch.object(computer_use, "observe_screen", return_value={"active_window": "Notepad"}):
            result = execute_observed_action("focus_window", target="Notepad")
        self.assertEqual(result["verification"]["status"], "verified")

    def test_observation_failure_preserves_action_result(self):
        with patch.object(computer_use, "computer_action", return_value={"success": True}), \
             patch.object(computer_use, "observe_screen", side_effect=RuntimeError("window closed")):
            result = execute_observed_action("press_keys", keys="TAB")
        self.assertTrue(result["success"])
        self.assertEqual(result["verification"]["status"], "unavailable")

    def test_failed_action_does_not_observe(self):
        with patch.object(computer_use, "computer_action", side_effect=RuntimeError("missing")), \
             patch.object(computer_use, "observe_screen") as observe:
            result = execute_observed_action("click_control", target="Missing")
        self.assertFalse(result["success"])
        observe.assert_not_called()

    def test_concurrent_scopes_keep_separate_observations(self):
        barrier, state = Barrier(2), local()

        def window():
            return SimpleNamespace(handle=state.number, window_text=lambda: f"Window {state.number}")

        def run(number):
            state.number = number
            with computer_use.observation_scope():
                computer_use.observe_screen()
                barrier.wait(timeout=5)
                return computer_use._current_observation()["handle"]

        with patch.object(computer_use, "_foreground_window", side_effect=window), \
             patch.object(computer_use, "_control_records", return_value=[]), \
             ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(run, (1, 2))), [1, 2])

    def test_expired_deadline_stops_before_model_call(self):
        client = SimpleNamespace()
        with patch.object(backend, "COMPUTER_TASK_TIMEOUT_SECONDS", 0), \
             patch.object(backend, "_create_chat_completion_with_fallback") as complete:
            reply, acted = backend.create_computer_assisted_reply(
                client, model="test", messages=[{"role": "user", "content": "Click Open"}],
                temperature=0, max_tokens=100, allow_desktop_actions=True,
                allow_computer_use=True, allow_screen_vision=False, task_id="deadline-test",
            )
        self.assertIn("time limit", reply)
        self.assertFalse(acted)
        complete.assert_not_called()

    def test_cancellation_during_model_response_prevents_action(self):
        def complete(*_, **__):
            with backend._computer_cancel_lock:
                backend._computer_cancelled_tasks.add("during-model")
            return SimpleNamespace(), "test"

        with patch.object(backend, "_create_chat_completion_with_fallback", side_effect=complete), \
             patch.object(backend, "_execute_computer_tool") as execute:
            reply, acted = backend.create_computer_assisted_reply(
                SimpleNamespace(), model="test", messages=[{"role": "user", "content": "Click Open"}],
                temperature=0, max_tokens=100, allow_desktop_actions=True,
                allow_computer_use=True, allow_screen_vision=False, task_id="during-model",
            )
        self.assertIn("stopped", reply)
        self.assertFalse(acted)
        execute.assert_not_called()
        self.assertFalse(backend._computer_task_cancelled("during-model"))

    def test_expired_fallback_does_not_call_provider(self):
        with self.assertRaises(backend.ComputerTaskDeadlineExceeded):
            backend._create_chat_completion_with_fallback(
                SimpleNamespace(), {"model": "test"}, deadline=time.monotonic() - 1,
            )

    def test_provider_timeout_is_limited_to_remaining_budget(self):
        create = Mock(return_value=SimpleNamespace(model="test"))
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        with patch.object(backend, "_model_candidates", return_value=["test"]), \
             patch.object(backend, "_record_completion_usage"):
            backend._create_chat_completion_with_fallback(client, {"model": "test"}, deadline=time.monotonic() + 5)
        self.assertGreater(create.call_args.kwargs["timeout"], 0)
        self.assertLessEqual(create.call_args.kwargs["timeout"], 5)

    def test_exception_cleans_up_task_state(self):
        with patch.object(backend, "_create_chat_completion_with_fallback", side_effect=ValueError("failed")), \
             patch.object(backend, "_clear_computer_task", wraps=backend._clear_computer_task) as clear:
            with self.assertRaisesRegex(ValueError, "failed"):
                backend.create_computer_assisted_reply(
                    SimpleNamespace(), model="test", messages=[{"role": "user", "content": "Click Open"}],
                    temperature=0, max_tokens=100, allow_desktop_actions=True,
                    allow_computer_use=True, allow_screen_vision=False, task_id="error-test",
                )
        clear.assert_called_with("error-test")

    def test_cancellation_stops_provider_fallback(self):
        def fail(**_):
            with backend._computer_cancel_lock:
                backend._computer_cancelled_tasks.add("fallback-test")
            raise TimeoutError("provider unavailable")

        create = Mock(side_effect=fail)
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        try:
            with patch.object(backend, "_model_candidates", return_value=["first", "second"]), \
                 patch.object(backend, "_retryable_generation_error", return_value=True):
                with self.assertRaises(backend.ComputerTaskCancelled):
                    backend._create_chat_completion_with_fallback(
                        client, {"model": "first"}, deadline=time.monotonic() + 5, task_id="fallback-test",
                    )
            self.assertEqual(create.call_count, 1)
        finally:
            backend._clear_computer_task("fallback-test")
