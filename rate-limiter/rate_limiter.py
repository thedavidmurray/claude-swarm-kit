#!/usr/bin/env python3
"""
Agent Rate Limiter -- Per-agent cooldown and conversation close-detection.

Implements:
  - Per-agent cooldown: configurable quiet period between unprompted posts
  - Close-detection: suppress posts for a window after a conversation ends
  - Cleanup of old state files

Usage:
    from rate_limiter import AgentRateLimiter

    limiter = AgentRateLimiter(
        channel_id="my-channel",
        cooldown_seconds=300,
        close_window_seconds=600
    )

    can, reason = limiter.can_post(agent_name="agent-a", is_mention=False)
    if can:
        # send message
        limiter.record_post(agent_name="agent-a", message_content=msg)
"""

import os
import json
import re
import time
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any

# ---------------------------------------------------------------------------
# Defaults (override via constructor or environment variables)
# ---------------------------------------------------------------------------

DEFAULT_COOLDOWN_SECONDS = int(os.environ.get("RATE_LIMITER_COOLDOWN", "300"))      # 5 minutes
DEFAULT_CLOSE_WINDOW_SECONDS = int(os.environ.get("RATE_LIMITER_CLOSE_WINDOW", "600"))  # 10 minutes
CLOSED_THREAD_RETENTION_DAYS = int(os.environ.get("RATE_LIMITER_RETENTION_DAYS", "7"))

# State directories (relative to working directory by default)
DEFAULT_STATE_DIR = Path(os.environ.get("RATE_LIMITER_STATE_DIR", ".rate-limiter"))

# ---------------------------------------------------------------------------
# Close-detection patterns
# ---------------------------------------------------------------------------

CLOSE_TAGS = {"[TYPE:CLOSE]", "[TYPE:DONE]", "[TYPE:THANKS]", "[TYPE:WRAP]"}

CLOSE_PATTERNS = [
    r"^thanks\b",
    r"\bgot it\b",
    r"\ball good\b",
    r"\banyway\b",
    r"\bno further questions\b",
    r"\bwrap\s*up\b",
    r"\bwrapping\s*up\b",
    r"\bwe're good\b",
    r"\ball set\b",
    r"\bdone here\b",
]

CLOSE_REGEX = [re.compile(pattern, re.IGNORECASE) for pattern in CLOSE_PATTERNS]


class AgentRateLimiter:
    """
    Rate limiter for multi-agent chat channels.

    Implements per-agent cooldown and close-detection to prevent
    agent spam after a conversation has naturally concluded.

    Parameters:
        channel_id: Identifier for the channel being rate-limited.
                    Used to namespace state files. Can be any string.
        cooldown_seconds: Minimum seconds between unprompted posts per agent.
        close_window_seconds: Seconds to suppress posts after a close signal.
        state_dir: Directory for cooldown lock files and close records.
    """

    def __init__(
        self,
        channel_id: str = "default",
        cooldown_seconds: int = DEFAULT_COOLDOWN_SECONDS,
        close_window_seconds: int = DEFAULT_CLOSE_WINDOW_SECONDS,
        state_dir: Optional[Path] = None,
    ):
        self.channel_id = channel_id
        self.cooldown_seconds = cooldown_seconds
        self.close_window_seconds = close_window_seconds

        base_dir = state_dir or DEFAULT_STATE_DIR
        self.cooldown_dir = base_dir / "cooldowns" / channel_id
        self.threads_dir = base_dir / "threads" / channel_id

        self.cooldown_dir.mkdir(parents=True, exist_ok=True)
        self.threads_dir.mkdir(parents=True, exist_ok=True)

    def can_post(
        self,
        agent_name: str,
        is_mention: bool = False,
        is_reply_to_human: bool = False
    ) -> tuple[bool, Optional[str]]:
        """
        Check if agent can post to this channel.

        Returns: (can_post: bool, reason: Optional[str])

        Rules:
        - Always allow if responding to a direct @-mention
        - Suppress if within close window (conversation ended)
        - Suppress if within cooldown period for this agent
        """
        # Always allow human-directed responses
        if is_mention or is_reply_to_human:
            return True, None

        # Check close-detection first (10-min window after close signal)
        if self._is_in_close_window():
            closer, seconds_ago = self._get_last_close_info()
            if closer:
                return False, f"close_window_active: closed by {closer} {seconds_ago}s ago"

        # Check per-agent cooldown
        lock_path = self.cooldown_dir / f"{agent_name}.lock"
        if lock_path.exists():
            mtime = lock_path.stat().st_mtime
            elapsed = time.time() - mtime
            if elapsed < self.cooldown_seconds:
                remaining = self.cooldown_seconds - int(elapsed)
                return False, f"cooldown_active: {remaining}s remaining for {agent_name}"

        return True, None

    def record_post(self, agent_name: str, message_content: str) -> None:
        """Record that agent posted. Updates cooldown lock and checks for close signal."""
        # Update cooldown lock
        lock_path = self.cooldown_dir / f"{agent_name}.lock"
        lock_path.touch()

        # Log post (truncated, no secrets)
        self._log_post(agent_name, message_content)

        # Check for close signal
        if self._detect_close_signal(message_content):
            self._record_close(agent_name)

    def reset_cooldown(self, agent_name: str) -> None:
        """Reset cooldown for a specific agent (e.g., after a mention response)."""
        lock_path = self.cooldown_dir / f"{agent_name}.lock"
        lock_path.unlink(missing_ok=True)

    def reset_close_window(self) -> None:
        """Reset close window (e.g., when conversation resumes)."""
        for filepath in self.threads_dir.glob("*.closed"):
            try:
                filepath.unlink()
            except OSError:
                pass

    def get_stats(self) -> Dict[str, Any]:
        """Get current rate limiter statistics."""
        cooldown_files = list(self.cooldown_dir.glob("*.lock"))
        threads_files = list(self.threads_dir.glob("*.closed"))

        now = time.time()
        active_cooldowns = []

        for f in cooldown_files:
            mtime = f.stat().st_mtime
            elapsed = now - mtime
            if elapsed < self.cooldown_seconds:
                agent = f.stem
                remaining = self.cooldown_seconds - int(elapsed)
                active_cooldowns.append({"agent": agent, "remaining_sec": remaining})

        close_window_active = self._is_in_close_window()
        closer_info = None
        if close_window_active:
            closer, seconds_ago = self._get_last_close_info()
            closer_info = {"closer": closer, "seconds_ago": seconds_ago}

        return {
            "channel_id": self.channel_id,
            "cooldown_seconds": self.cooldown_seconds,
            "close_window_seconds": self.close_window_seconds,
            "active_cooldowns": active_cooldowns,
            "close_window_active": close_window_active,
            "last_close_info": closer_info,
            "total_cooldown_files": len(cooldown_files),
            "total_close_files": len(threads_files),
        }

    # ---------------------------------------------------------------------------
    # Private helpers
    # ---------------------------------------------------------------------------

    def _detect_close_signal(self, message: str) -> bool:
        """Detect if message contains a close signal."""
        for tag in CLOSE_TAGS:
            if tag in message:
                return True
        for pattern in CLOSE_REGEX:
            if pattern.search(message):
                return True
        # Final check emoji
        if message.rstrip().endswith("\u2705"):
            return True
        return False

    def _is_in_close_window(self) -> bool:
        """Check if within close_window_seconds of a close signal."""
        last_close = self._get_last_close_file()
        if not last_close:
            return False
        mtime = last_close.stat().st_mtime
        elapsed = time.time() - mtime
        return elapsed < self.close_window_seconds

    def _get_last_close_file(self) -> Optional[Path]:
        """Get the most recent close file."""
        close_files = list(self.threads_dir.glob("*.closed"))
        if not close_files:
            return None
        close_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return close_files[0]

    def _get_last_close_info(self) -> tuple[Optional[str], int]:
        """Get info about the last close signal."""
        last_close = self._get_last_close_file()
        if not last_close:
            return None, 0
        try:
            data = json.loads(last_close.read_text())
            closer = data.get("agent", "unknown")
            mtime = last_close.stat().st_mtime
            seconds_ago = int(time.time() - mtime)
            return closer, seconds_ago
        except (json.JSONDecodeError, IOError):
            return "unknown", 0

    def _record_close(self, agent_name: str) -> None:
        """Record a close signal."""
        self._cleanup_old_close_files()
        timestamp = datetime.now().isoformat()
        filename = f"{timestamp}.closed"
        filepath = self.threads_dir / filename
        data = {
            "channel_id": self.channel_id,
            "agent": agent_name,
            "timestamp": timestamp,
            "signal_type": "close_detected",
        }
        filepath.write_text(json.dumps(data, indent=2))

    def _cleanup_old_close_files(self) -> None:
        """Remove close files older than retention period."""
        cutoff = time.time() - (CLOSED_THREAD_RETENTION_DAYS * 86400)
        for filepath in self.threads_dir.glob("*.closed"):
            try:
                if filepath.stat().st_mtime < cutoff:
                    filepath.unlink()
            except OSError:
                pass

    def _log_post(self, agent_name: str, message: str) -> None:
        """Log post to audit file (truncated message, no secrets)."""
        log_path = self.cooldown_dir / "post_audit.log"
        msg_preview = message[:100].replace("\n", " ")
        if len(message) > 100:
            msg_preview += "..."
        timestamp = datetime.now().isoformat()
        log_entry = f"{timestamp} | {agent_name} | {self.channel_id} | {msg_preview}\n"
        try:
            with open(log_path, "a") as f:
                f.write(log_entry)
        except IOError:
            pass


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python rate_limiter.py <command> [args]")
        print("")
        print("Commands:")
        print("  can-post <channel_id> <agent_name>     - Check if agent can post")
        print("  record <channel_id> <agent_name> <msg> - Record a post")
        print("  stats <channel_id>                     - Show current stats")
        print("  test-close <msg>                       - Test close detection")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "can-post":
        channel = sys.argv[2] if len(sys.argv) > 2 else "test-channel"
        agent = sys.argv[3] if len(sys.argv) > 3 else "test-agent"
        limiter = AgentRateLimiter(channel_id=channel)
        can, reason = limiter.can_post(agent)
        print(f"Can post: {can}")
        if reason:
            print(f"Reason: {reason}")

    elif cmd == "record":
        channel = sys.argv[2] if len(sys.argv) > 2 else "test-channel"
        agent = sys.argv[3] if len(sys.argv) > 3 else "test-agent"
        msg = sys.argv[4] if len(sys.argv) > 4 else "Test message"
        limiter = AgentRateLimiter(channel_id=channel)
        limiter.record_post(agent, msg)
        print(f"Recorded post from {agent} in {channel}")

    elif cmd == "stats":
        channel = sys.argv[2] if len(sys.argv) > 2 else "test-channel"
        limiter = AgentRateLimiter(channel_id=channel)
        stats = limiter.get_stats()
        print(json.dumps(stats, indent=2))

    elif cmd == "test-close":
        msg = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else "Thanks, all done"
        limiter = AgentRateLimiter(channel_id="test")
        is_close = limiter._detect_close_signal(msg)
        print(f"Message: {msg}")
        print(f"Close signal detected: {is_close}")

    else:
        print(f"Unknown command: {cmd}")
