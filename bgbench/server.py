"""Starts llama-server for one model and stops it afterwards."""

import contextlib
import json
import pathlib
import subprocess
import time
import urllib.error
import urllib.request

START_TIMEOUT_SECONDS = 180
CONFIG = pathlib.Path(__file__).resolve().parent.parent / "config/models.json"


def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def command(config, model, models_dir, port, vision):
    server, files = config["server"], config["models"][model]
    arguments = ["llama-server", "-m", models_dir / files["file"], "--host", "127.0.0.1", "--port", port]
    arguments += ["-ngl", server["gpu_layers"], "-np", server["slots"], "-c", server["context"], "--jinja"]
    arguments += ["-ctk", server["cache_type"], "-ctv", server["cache_type"]]
    if vision:
        return [str(a) for a in arguments + ["--mmproj", models_dir / files["mmproj"]]]
    arguments += ["--spec-type", "draft-mtp", "--spec-draft-n-max", files["draft_n_max"]]
    if "draft" in files:
        arguments += ["-md", models_dir / files["draft"], "-ngld", server["gpu_layers"]]
    else:
        arguments += ["-ctkd", server["cache_type"], "-ctvd", server["cache_type"]]
    return [str(a) for a in arguments]


def _wait_until_ready(process, port):
    for _ in range(START_TIMEOUT_SECONDS):
        if process.poll() is not None:
            raise RuntimeError("llama-server stopped while loading, see the log")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2):
                return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(1)
    raise TimeoutError("llama-server did not become ready")


@contextlib.contextmanager
def running(arguments, port, log_path):
    """Yields the chat endpoint of a server that lives only inside the with block."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a") as log:
        process = subprocess.Popen(arguments, stdout=log, stderr=log)
        try:
            _wait_until_ready(process, port)
            yield f"http://127.0.0.1:{port}/v1/chat/completions"
        finally:
            process.terminate()
            process.wait()


def request_body(config, model, content):
    sampling = config["sampling"]
    return {
        "messages": [{"role": "user", "content": content}],
        "temperature": sampling["temperature"],
        "top_p": sampling["top_p"],
        "top_k": config["models"][model]["top_k"],
        "seed": sampling["seed"],
        "max_tokens": sampling["max_tokens"],
        "chat_template_kwargs": {"enable_thinking": False},
    }
