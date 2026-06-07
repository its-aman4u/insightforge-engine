"""
SSH Tunnel — Context-managed SSH tunnel for secure DB access.

The tunnel creates an encrypted local port that forwards to the
remote database:

    Your Machine :auto → (encrypted SSH) → Server → MySQL :3306

Always use as a context manager to guarantee cleanup on crash.
"""

from sshtunnel import SSHTunnelForwarder
from contextlib import contextmanager
import os
import logging

logger = logging.getLogger(__name__)


@contextmanager
def open_tunnel(
    ssh_host: str = None,
    ssh_port: int = None,
    ssh_user: str = None,
    ssh_key_path: str = None,
    ssh_password: str = None,
    remote_host: str = None,
    remote_port: int = None,
):
    """
    Opens SSH tunnel and yields the local port.
    Always closes cleanly — even on crash.

    All parameters default to environment variables if not provided.

    Yields:
        int: The local port number to connect to.

    Example:
        with open_tunnel() as local_port:
            engine = get_engine(port=local_port)
            df = pd.read_sql("SELECT 1", engine)
    """
    host = ssh_host or os.environ["SSH_HOST"]
    port = ssh_port or int(os.environ.get("SSH_PORT", 22))
    user = ssh_user or os.environ["SSH_USER"]
    key_path = ssh_key_path or os.environ.get("SSH_KEY_PATH")
    password = ssh_password or os.environ.get("SSH_PASSWORD")
    r_host = remote_host or os.environ.get("MYSQL_HOST", "127.0.0.1")
    r_port = remote_port or int(os.environ.get("MYSQL_PORT", 3306))

    # Build auth kwargs — prefer key, fall back to password
    auth_kwargs = {}
    if key_path:
        auth_kwargs["ssh_pkey"] = key_path
    if password:
        auth_kwargs["ssh_password"] = password

    server = SSHTunnelForwarder(
        (host, port),
        ssh_username=user,
        **auth_kwargs,
        remote_bind_address=(r_host, r_port),
        # Local port 0 = OS picks a free port (avoids "Address in use")
        local_bind_address=("127.0.0.1", 0),
    )

    logger.info(f"Opening SSH tunnel to {host}:{port} → {r_host}:{r_port}")
    server.start()

    try:
        local_port = server.local_bind_port
        logger.info(f"Tunnel open on local port {local_port}")
        yield local_port
    finally:
        server.stop()
        logger.info("SSH tunnel closed")
