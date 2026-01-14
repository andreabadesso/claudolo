"""Docker management for claudolo."""

import json
import subprocess
from pathlib import Path
from typing import Optional

IMAGE_NAME = "claudolo:latest"


def check_docker_installed() -> bool:
    """Check if Docker is installed and running."""
    try:
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            check=True,
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def image_exists() -> bool:
    """Check if the claudolo image exists."""
    result = subprocess.run(
        ["docker", "images", "-q", IMAGE_NAME],
        capture_output=True,
        text=True,
    )
    return bool(result.stdout.strip())


def build_image(dockerfile_path: Path) -> bool:
    """Build the claudolo Docker image."""
    result = subprocess.run(
        ["docker", "build", "-t", IMAGE_NAME, str(dockerfile_path.parent)],
        cwd=dockerfile_path.parent,
    )
    return result.returncode == 0


def container_exists(name: str) -> bool:
    """Check if a container with the given name exists."""
    result = subprocess.run(
        ["docker", "ps", "-a", "--filter", f"name=^claudolo-{name}$", "--format", "{{.Names}}"],
        capture_output=True,
        text=True,
    )
    return bool(result.stdout.strip())


def container_running(name: str) -> bool:
    """Check if a container is running."""
    result = subprocess.run(
        ["docker", "ps", "--filter", f"name=^claudolo-{name}$", "--format", "{{.Names}}"],
        capture_output=True,
        text=True,
    )
    return bool(result.stdout.strip())


def create_container(name: str, shared_dir: Path, env_vars: dict = None) -> bool:
    """Create a new container."""
    shared_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "docker", "create",
        "--name", f"claudolo-{name}",
        "-it",
        "-v", f"{shared_dir}:/shared",
        "--hostname", name,
    ]

    # Pass through environment variables (auth token, etc)
    if env_vars:
        for key, value in env_vars.items():
            cmd.extend(["-e", f"{key}={value}"])

    cmd.append(IMAGE_NAME)

    result = subprocess.run(cmd, capture_output=True)
    return result.returncode == 0


def start_container(name: str) -> bool:
    """Start a container."""
    result = subprocess.run(
        ["docker", "start", f"claudolo-{name}"],
        capture_output=True,
    )
    return result.returncode == 0


def stop_container(name: str) -> bool:
    """Stop a container."""
    result = subprocess.run(
        ["docker", "stop", f"claudolo-{name}"],
        capture_output=True,
    )
    return result.returncode == 0


def remove_container(name: str) -> bool:
    """Remove a container."""
    # Stop first if running
    if container_running(name):
        stop_container(name)

    result = subprocess.run(
        ["docker", "rm", f"claudolo-{name}"],
        capture_output=True,
    )
    return result.returncode == 0


def attach_container(name: str):
    """Attach to a running container's tmux session with Claude Code."""
    import os
    # Try to attach to existing session, or create new one with claude
    os.execvp("docker", [
        "docker", "exec", "-it", f"claudolo-{name}",
        "bash", "-c",
        "tmux attach -t claude 2>/dev/null || tmux new-session -s claude 'claude --dangerously-skip-permissions'",
    ])


def exec_in_container(name: str, command: list[str]):
    """Execute a command in a container."""
    import os
    os.execvp("docker", ["docker", "exec", "-it", f"claudolo-{name}"] + command)


def list_containers() -> list[dict]:
    """List all claudolo containers."""
    result = subprocess.run(
        [
            "docker", "ps", "-a",
            "--filter", "name=^claudolo-",
            "--format", "{{json .}}",
        ],
        capture_output=True,
        text=True,
    )

    containers = []
    for line in result.stdout.strip().split("\n"):
        if line:
            data = json.loads(line)
            # Remove "claudolo-" prefix from name
            name = data["Names"].replace("claudolo-", "")
            containers.append({
                "name": name,
                "status": "running" if data["State"] == "running" else "stopped",
                "created": data["CreatedAt"],
            })
    return containers
