# core/task_dashboard.py
from rich.live import Live
from rich.table import Table
from rich.console import Console
import time
import threading

console = Console()

def render_dashboard(task_manager):
    """Render the live task dashboard."""
    table = Table(title="⚙️ Kalki Task Dashboard", show_lines=True)
    table.add_column("Task ID", justify="center", style="cyan")
    table.add_column("Task", style="magenta")
    table.add_column("Status", justify="center", style="bold yellow")
    table.add_column("Progress", justify="center", style="green")

    for task_id, task in task_manager.tasks.items():
        progress = f"{task['progress']}%" if 'progress' in task else "-"
        status_color = {
            "running": "yellow",
            "done": "green",
            "error": "red",
            "cancelled": "dim"
        }.get(task["status"], "white")

        table.add_row(
            str(task_id),
            task["description"],
            f"[{status_color}]{task['status']}[/{status_color}]",
            progress
        )
    return table


def show_dashboard(task_manager):
    """Display the live dashboard until stopped by voice command."""
    console.print("[bold cyan]\n🚀 Starting live dashboard... (say 'close dashboard' to stop)[/bold cyan]")

    stop_flag = {"stop": False}

    def listen_for_stop():
        from core.speech_recognition import listen_command
        while not stop_flag["stop"]:
            cmd = listen_command()
            if cmd and ("close" in cmd.lower() or "hide" in cmd.lower()):
                stop_flag["stop"] = True
                break

    # Start listening in background
    threading.Thread(target=listen_for_stop, daemon=True).start()

    # Start live dashboard
    with Live(render_dashboard(task_manager), refresh_per_second=1, console=console) as live:
        while not stop_flag["stop"]:
            time.sleep(1)
            live.update(render_dashboard(task_manager))

    console.print("[bold red]\n🛑 Dashboard closed by your command, boss.[/bold red]")
