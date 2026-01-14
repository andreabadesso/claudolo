"""CLI for claudolo."""

import subprocess
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm

from .config import get_api_key, set_api_key, load_config
from .docker import (
    IMAGE_NAME,
    attach_container,
    build_image,
    check_docker_installed,
    container_exists,
    container_running,
    create_container,
    exec_in_container,
    image_exists,
    list_containers,
    remove_container,
    start_container,
    stop_container,
)
from .utils import generate_name

app = typer.Typer(
    name="claudolo",
    help="Virtual environment for Claude Code - isolated containers with full control",
    no_args_is_help=True,
)
console = Console()


def get_claudolo_dir() -> Path:
    """Get the claudolo config directory."""
    return Path.home() / ".claudolo"


def get_instance_dir(name: str) -> Path:
    """Get the shared directory for an instance."""
    return get_claudolo_dir() / "instances" / name


def get_dockerfile_path() -> Path:
    """Get path to the Dockerfile."""
    # Check in package directory first
    pkg_dockerfile = Path(__file__).parent.parent.parent / "Dockerfile"
    if pkg_dockerfile.exists():
        return pkg_dockerfile
    # Fallback to current directory
    return Path.cwd() / "Dockerfile"


def ensure_image():
    """Ensure the Docker image exists, build if not."""
    if not image_exists():
        console.print("[yellow]Building claudolo image...[/yellow]")
        dockerfile = get_dockerfile_path()
        if not dockerfile.exists():
            console.print(f"[red]Error:[/red] Dockerfile not found at {dockerfile}")
            raise typer.Exit(1)
        if not build_image(dockerfile):
            console.print("[red]Error:[/red] Failed to build image")
            raise typer.Exit(1)
        console.print("[green]Image built successfully![/green]")


@app.command()
def create(
    name: Optional[str] = typer.Argument(None, help="Instance name (auto-generated if not provided)"),
):
    """Create a new claudolo instance."""
    if not check_docker_installed():
        console.print("[red]Error:[/red] Docker is not installed or not running.")
        raise typer.Exit(1)

    ensure_image()

    # Generate name if not provided
    if name is None:
        name = generate_name()
        # Make sure it's unique
        existing = [c["name"] for c in list_containers()]
        while name in existing:
            name = generate_name()

    if container_exists(name):
        console.print(f"[red]Error:[/red] Instance '{name}' already exists")
        raise typer.Exit(1)

    shared_dir = get_instance_dir(name)

    # Check for auth token
    token = get_api_key()
    env_vars = {}

    if not token:
        console.print("[yellow]No authentication configured.[/yellow]")
        console.print()
        console.print("Run 'claudolo auth' to set up authentication.")
        raise typer.Exit(1)

    # Set appropriate env var based on token type
    if token.startswith("sk-ant-oat"):
        env_vars["CLAUDE_CODE_OAUTH_TOKEN"] = token
        console.print("[dim]Using OAuth token[/dim]")
    else:
        env_vars["ANTHROPIC_API_KEY"] = token
        console.print("[dim]Using API key[/dim]")

    console.print(f"Creating instance [cyan]{name}[/cyan]...")

    if not create_container(name, shared_dir, env_vars):
        console.print("[red]Error:[/red] Failed to create container")
        raise typer.Exit(1)

    console.print(f"[green]Created:[/green] {name}")
    console.print(f"  Shared folder: {shared_dir}")
    console.print()

    if Confirm.ask("Start and connect now?", default=True):
        start(name)
        connect(name)


@app.command("list")
def list_cmd():
    """List all claudolo instances."""
    if not check_docker_installed():
        console.print("[red]Error:[/red] Docker is not installed or not running.")
        raise typer.Exit(1)

    containers = list_containers()

    if not containers:
        console.print("[dim]No instances found.[/dim]")
        console.print("Create one with: claudolo create")
        return

    table = Table(title="Claudolo Instances")
    table.add_column("Name", style="cyan")
    table.add_column("Status")
    table.add_column("Shared Folder")

    for c in containers:
        status_style = "green" if c["status"] == "running" else "dim"
        shared_dir = get_instance_dir(c["name"])
        table.add_row(
            c["name"],
            f"[{status_style}]{c['status']}[/{status_style}]",
            str(shared_dir),
        )

    console.print(table)


@app.command()
def start(name: str = typer.Argument(..., help="Instance name")):
    """Start a stopped instance."""
    if not container_exists(name):
        console.print(f"[red]Error:[/red] Instance '{name}' does not exist")
        raise typer.Exit(1)

    if container_running(name):
        console.print(f"Instance '{name}' is already running")
        return

    if start_container(name):
        console.print(f"[green]Started:[/green] {name}")
    else:
        console.print(f"[red]Error:[/red] Failed to start '{name}'")
        raise typer.Exit(1)


@app.command()
def stop(name: str = typer.Argument(..., help="Instance name")):
    """Stop a running instance."""
    if not container_exists(name):
        console.print(f"[red]Error:[/red] Instance '{name}' does not exist")
        raise typer.Exit(1)

    if stop_container(name):
        console.print(f"[green]Stopped:[/green] {name}")
    else:
        console.print(f"[red]Error:[/red] Failed to stop '{name}'")
        raise typer.Exit(1)


@app.command()
def connect(name: str = typer.Argument(..., help="Instance name")):
    """Connect to an instance (tmux session with Claude Code)."""
    if not container_exists(name):
        console.print(f"[red]Error:[/red] Instance '{name}' does not exist")
        raise typer.Exit(1)

    if not container_running(name):
        console.print(f"[yellow]Instance '{name}' is not running.[/yellow]")
        if Confirm.ask("Start it now?", default=True):
            start(name)
        else:
            raise typer.Exit(1)

    console.print(f"Connecting to {name}...")
    console.print("[dim]Tip: Detach with Ctrl+B then D[/dim]")
    attach_container(name)


@app.command()
def destroy(
    name: str = typer.Argument(..., help="Instance name"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
):
    """Destroy an instance (stop and remove)."""
    if not container_exists(name):
        console.print(f"[red]Error:[/red] Instance '{name}' does not exist")
        raise typer.Exit(1)

    if not force:
        console.print(f"[yellow]Warning:[/yellow] This will delete the container.")
        console.print(f"Shared folder at {get_instance_dir(name)} will be kept.")
        if not Confirm.ask("Continue?", default=False):
            raise typer.Exit(0)

    if remove_container(name):
        console.print(f"[green]Destroyed:[/green] {name}")
    else:
        console.print(f"[red]Error:[/red] Failed to destroy '{name}'")
        raise typer.Exit(1)


@app.command()
def shell(
    name: str = typer.Argument(..., help="Instance name"),
):
    """Open a shell in an instance (without tmux/claude)."""
    if not container_exists(name):
        console.print(f"[red]Error:[/red] Instance '{name}' does not exist")
        raise typer.Exit(1)

    if not container_running(name):
        console.print(f"[red]Error:[/red] Instance '{name}' is not running")
        raise typer.Exit(1)

    exec_in_container(name, ["bash"])


@app.command()
def build():
    """Rebuild the claudolo Docker image."""
    if not check_docker_installed():
        console.print("[red]Error:[/red] Docker is not installed or not running.")
        raise typer.Exit(1)

    console.print("Building claudolo image...")
    dockerfile = get_dockerfile_path()
    if not dockerfile.exists():
        console.print(f"[red]Error:[/red] Dockerfile not found at {dockerfile}")
        raise typer.Exit(1)

    if build_image(dockerfile):
        console.print("[green]Image built successfully![/green]")
    else:
        console.print("[red]Error:[/red] Build failed")
        raise typer.Exit(1)


@app.command()
def auth():
    """Set up authentication for Claude Code (Max plan users)."""
    import re

    console.print("Setting up Claude Code authentication...")
    console.print("This will generate a long-lived OAuth token from your Claude subscription.")
    console.print()

    if not Confirm.ask("Continue?", default=True):
        raise typer.Exit(0)

    # Run claude setup-token and capture output
    result = subprocess.run(
        ["claude", "setup-token"],
        capture_output=True,
        text=True,
    )

    output = result.stdout + result.stderr

    # Extract the token from output (starts with sk-ant-oat)
    token_match = re.search(r'(sk-ant-oat[A-Za-z0-9_-]+)', output)

    if token_match:
        token = token_match.group(1)
        set_api_key(token)
        masked = token[:12] + "..." + token[-4:]
        console.print(f"[green]Token saved![/green] ({masked})")
        console.print()
        console.print("You can now create instances with: claudolo create")
    else:
        console.print("[red]Failed to extract token from output.[/red]")
        console.print("You can manually set it with:")
        console.print("  claudolo config --set-key")
        raise typer.Exit(1)


@app.command()
def config(
    set_key: bool = typer.Option(False, "--set-key", help="Set or update the API/OAuth key"),
    show: bool = typer.Option(False, "--show", help="Show current config"),
):
    """Configure claudolo settings."""
    if set_key:
        api_key = Prompt.ask("Enter your API key or OAuth token", password=True)
        if api_key:
            set_api_key(api_key)
            console.print("[green]Key saved![/green]")
        else:
            console.print("[red]No key provided[/red]")
        return

    if show:
        cfg = load_config()
        if cfg.get("anthropic_api_key"):
            key = cfg["anthropic_api_key"]
            masked = key[:12] + "..." + key[-4:] if len(key) > 16 else "***"
            console.print(f"API/OAuth Key: {masked}")
        else:
            console.print("API/OAuth Key: [dim]not set[/dim]")
        return

    # Default: show help
    console.print("claudolo config options:")
    console.print("  --set-key    Set or update the API/OAuth key")
    console.print("  --show       Show current configuration")


@app.command()
def completion():
    """Install zsh completion."""
    completion_script = '''#compdef claudolo

_claudolo() {
    local -a commands instances

    commands=(
        'create:Create a new claudolo instance'
        'list:List all claudolo instances'
        'start:Start a stopped instance'
        'stop:Stop a running instance'
        'connect:Connect to an instance'
        'destroy:Destroy an instance'
        'shell:Open a shell in an instance'
        'build:Rebuild the Docker image'
        'auth:Set up authentication'
        'config:Configure settings'
        'completion:Install zsh completion'
    )

    _get_instances() {
        instances=(${(f)"$(docker ps -a --filter 'name=^claudolo-' --format '{{.Names}}' 2>/dev/null | sed 's/claudolo-//')"})
    }

    case "$words[2]" in
        start|stop|connect|destroy|shell)
            _get_instances
            _describe 'instance' instances
            ;;
        *)
            _describe 'command' commands
            ;;
    esac
}

compdef _claudolo claudolo
'''

    # Find appropriate fpath directory
    completions_dir = Path.home() / ".zsh" / "completions"
    completions_dir.mkdir(parents=True, exist_ok=True)

    completion_file = completions_dir / "_claudolo"
    completion_file.write_text(completion_script)

    console.print(f"[green]Installed:[/green] {completion_file}")

    # Check if directory is in fpath
    zshrc = Path.home() / ".zshrc"
    fpath_line = f'fpath=(~/.zsh/completions $fpath)'

    if zshrc.exists():
        content = zshrc.read_text()
        if "~/.zsh/completions" not in content and str(completions_dir) not in content:
            console.print()
            console.print("[yellow]Add this to your ~/.zshrc:[/yellow]")
            console.print(f"  {fpath_line}")
            console.print("  autoload -Uz compinit && compinit")
        else:
            console.print("[dim]Run: exec zsh[/dim]")


if __name__ == "__main__":
    app()
