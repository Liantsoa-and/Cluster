#!/usr/bin/env python3
"""Gestion dynamique du backend HAProxy du Sprint 2.

Usage :
    python3 manager.py list
    python3 manager.py add <nom> <hote> [port]
    python3 manager.py remove <nom>
    python3 manager.py disable <nom>
    python3 manager.py enable <nom>

Le socket Runtime API est publié par Docker uniquement sur 127.0.0.1:9999.
"""

import csv
import io
import ipaddress
from pathlib import Path
import re
import subprocess
import sys

SOCKET_ADDRESS = "TCP:127.0.0.1:9999"
BACKEND_NAME = "web_servers"
DEFAULT_PORT = 80
COMPOSE_FILE = Path(__file__).resolve().parent / "Sprint-01" / "compose.yaml"
NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")
HOST_RE = re.compile(r"^[A-Za-z0-9.-]+$")


def run_haproxy_command(command: str) -> str:
    """Envoie une commande au socket d’administration HAProxy local."""
    try:
        result = subprocess.run(
            ["socat", "-", SOCKET_ADDRESS],
            input=command + "\n",
            text=True,
            capture_output=True,
            timeout=5,
            check=False,
        )
    except FileNotFoundError:
        raise RuntimeError("'socat' n'est pas installé. Installez-le avec: sudo apt install socat")
    except subprocess.TimeoutExpired:
        raise RuntimeError("Délai dépassé pendant la communication avec HAProxy.")

    if result.returncode != 0:
        details = result.stderr.strip() or "connexion impossible"
        raise RuntimeError(f"Impossible de joindre HAProxy sur 127.0.0.1:9999 : {details}")
    return result.stdout.strip()


def check_runtime_response(response: str) -> None:
    lowered = response.lower()
    if any(marker in lowered for marker in ("error", "failed", "no such", "can't", "cannot", "already exists")):
        raise RuntimeError(response)


def validate_name(name: str) -> None:
    if not NAME_RE.fullmatch(name):
        raise ValueError("Nom invalide : utilisez uniquement lettres, chiffres, '_' ou '-'.")


def validate_host(host: str) -> None:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if not HOST_RE.fullmatch(host) or not host or host.startswith(".") or host.endswith("."):
            raise ValueError("Hôte invalide : fournissez une adresse IP ou un nom DNS simple.")


def resolve_runtime_host(host: str) -> str:
    """HAProxy Runtime API requires an IP for newly-added servers.

    For this local Compose scenario, accept a service name and look up the
    running container address. Literal IPs remain supported for other nodes.
    """
    try:
        ipaddress.ip_address(host)
        return host
    except ValueError:
        pass

    try:
        compose = subprocess.run(
            ["docker", "compose", "-f", str(COMPOSE_FILE), "ps", "-q", host],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        container_id = compose.stdout.strip()
        if compose.returncode == 0 and container_id:
            inspect = subprocess.run(
                ["docker", "inspect", "--format={{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", container_id],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            address = inspect.stdout.strip()
            if inspect.returncode == 0 and address:
                return str(ipaddress.ip_address(address))
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    raise ValueError(
        f"Impossible de résoudre '{host}' en IP. Pour ce cluster Compose, démarrez le service puis utilisez son nom; sinon fournissez une adresse IP."
    )


def list_servers() -> None:
    output = run_haproxy_command("show stat")
    stream = io.StringIO(output)
    header = stream.readline()
    if header.startswith("# "):
        header = header[2:]
    rows = csv.DictReader([header, *stream.readlines()])
    servers = [row for row in rows if row.get("pxname") == BACKEND_NAME and row.get("svname") not in ("BACKEND", "FRONTEND")]
    if not servers:
        print(f"Aucun serveur trouvé dans le backend '{BACKEND_NAME}'.")
        return

    print(f"{'Nom':<15} {'Adresse':<30} {'État':<12}")
    print("-" * 60)
    for row in servers:
        address = row.get("addr") or "?"
        print(f"{row.get('svname', '?'):<15} {address:<30} {row.get('status', '?'):<12}")


def add_server(name: str, host: str, port: int = DEFAULT_PORT) -> None:
    validate_name(name)
    validate_host(host)
    if not 1 <= port <= 65535:
        raise ValueError("Le port doit être compris entre 1 et 65535.")
    resolved_host = resolve_runtime_host(host)
    command = (
        f"add server {BACKEND_NAME}/{name} {resolved_host}:{port} check"
    )
    response = run_haproxy_command(command)
    check_runtime_response(response)
    check_runtime_response(run_haproxy_command(f"enable health {BACKEND_NAME}/{name}"))
    check_runtime_response(run_haproxy_command(f"enable server {BACKEND_NAME}/{name}"))
    print(f"[OK] Serveur '{name}' ({resolved_host}:{port}) ajouté. Attendez le health check pour son état UP.")


def remove_server(name: str) -> None:
    validate_name(name)
    server = f"{BACKEND_NAME}/{name}"
    check_runtime_response(run_haproxy_command(f"disable server {server}"))
    response = run_haproxy_command(f"del server {server}")
    try:
        check_runtime_response(response)
    except RuntimeError:
        # Restore service if HAProxy could not delete it (for example, because
        # it is statically declared in the config or still has open sessions).
        run_haproxy_command(f"enable server {server}")
        raise
    print(f"[OK] Serveur '{name}' supprimé du backend.")


def set_server_state(name: str, action: str) -> None:
    validate_name(name)
    if action not in ("enable", "disable"):
        raise ValueError("Action inconnue.")
    response = run_haproxy_command(f"{action} server {BACKEND_NAME}/{name}")
    check_runtime_response(response)
    state = "activé" if action == "enable" else "désactivé"
    print(f"[OK] Serveur '{name}' {state}.")


def print_help() -> None:
    print(__doc__)


def main(argv: list[str]) -> int:
    if not argv or argv[0].lower() in ("help", "-h", "--help"):
        print_help()
        return 0 if argv else 1

    command = argv[0].lower()
    try:
        if command == "list" and len(argv) == 1:
            list_servers()
        elif command == "add" and len(argv) in (3, 4):
            port = int(argv[3]) if len(argv) == 4 else DEFAULT_PORT
            add_server(argv[1], argv[2], port)
        elif command in ("remove", "rm", "del") and len(argv) == 2:
            remove_server(argv[1])
        elif command in ("enable", "disable") and len(argv) == 2:
            set_server_state(argv[1], command)
        else:
            print_help()
            return 2
    except (ValueError, RuntimeError) as error:
        print(f"[ERREUR] {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
