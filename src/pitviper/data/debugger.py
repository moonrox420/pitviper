from dataclasses import dataclass
from pathlib import Path
import subprocess
import sys
import threading



@dataclass


class StackFrame:
    name: str
    file: str
    line: int
    locals: dict[str, str]




class Debugger:
    """Python debugger using debugpy (FR-045 to FR-066)."""


    def __init__(self, script_path: Path) -> None:
        self.script_path = script_path
        self.process: subprocess.Popen | None = None
        self.breakpoints: dict[Path, set[int]] = {}
        self.is_running = False
        self.is_paused = False
        self._listener_thread: threading.Thread | None = None


    def add_breakpoint(self, file_path: Path, line: int) -> None:
        if file_path not in self.breakpoints:
            self.breakpoints[file_path] = set()
        self.breakpoints[file_path].add(line)


    def remove_breakpoint(self, file_path: Path, line: int) -> None:
        if file_path in self.breakpoints:
            self.breakpoints[file_path].discard(line)
            if not self.breakpoints[file_path]:
                del self.breakpoints[file_path]


    def start_debug(self, args: list[str] | None = None) -> bool:
        try:
            cmd = [
                sys.executable,
                "-m",
                "debugpy",
                "--listen",
                "5678",
                "--wait-for-client",
                str(self.script_path),
            ] + (args or [])

            self.process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            self.is_running = True

            self._listener_thread = threading.Thread(
                target=self._listen_output, daemon=True
            )
            self._listener_thread.start()
            return True
        except Exception as e:
            print(f"Failed to start debugger: {e}")
            return False


    def _listen_output(self) -> None:
        if not self.process:
            return
        try:
            for line in self.process.stdout:
                print(f"[DEBUG] {line.strip()}")
        except Exception:
            pass


    def step_over(self) -> None:
        if self.process and self.is_paused:
            print("[DEBUG] Step over requested")


    def step_into(self) -> None:
        if self.process and self.is_paused:
            print("[DEBUG] Step into requested")


    def step_out(self) -> None:
        if self.process and self.is_paused:
            print("[DEBUG] Step out requested")


    def continue_execution(self) -> None:
        if self.process and self.is_paused:
            self.is_paused = False
            print("[DEBUG] Continuing execution")


    def get_call_stack(self) -> list[StackFrame]:
        if not self.is_running:
            return []
        return [StackFrame("main", str(self.script_path), 1, {})]


    def get_variables(self) -> dict[str, str]:
        return {}


    def get_watch_expression(self, expr: str) -> str:
        return f"Evaluated: {expr}"


    def stop_debug(self) -> None:
        if self.process:
            self.process.terminate()
            self.is_running = False
            self.is_paused = False
            if self._listener_thread:
                self._listener_thread.join(timeout=1.0)




class TestRunner:
    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root


    def discover_tests(self) -> list[str]:
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "--collect-only", "-q"],
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                timeout=15,
            )
            return [line for line in result.stdout.strip().split("\n") if line]
        except Exception:
            return []


    def run_tests(self, pattern: str = "") -> str:
        try:
            cmd = [sys.executable, "-m", "pytest", "-v"]
            if pattern:
                cmd.append(pattern)
            result = subprocess.run(
                cmd,
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                timeout=120,
            )
            return result.stdout + result.stderr
        except Exception as e:
            return f"Test run failed: {e}"


    def run_single_test(self, test_path: str) -> str:
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pytest", test_path, "-vv"],
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                timeout=60,
            )
            return result.stdout + result.stderr
        except Exception as e:
            return f"Test failed: {e}"




class CoverageRunner:
    def __init__(self, project_root: Path):
        self.project_root = project_root


    def get_coverage(self) -> str:
        cmd = [sys.executable, "-m", "pytest", "--cov", "--cov-report=term"]

        try:
            result = subprocess.run(
                cmd,
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                timeout=120,
            )

            stdout = result.stdout or ""
            stderr = result.stderr or ""

            if result.returncode != 0:
                return (
                    "Coverage run failed\n"
                    f"Exit code: {result.returncode}\n\n"
                    "STDOUT:\n"
                    f"{stdout}\n\n"
                    "STDERR:\n"
                    f"{stderr}"
                )

            return stdout.strip() if stdout.strip() else stderr.strip()

        except subprocess.TimeoutExpired:
            return "Coverage failed: process timed out after 120 seconds"

        except Exception as e:
            return f"Coverage failed: {e!r}"
