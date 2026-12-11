from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import uuid
from pathlib import Path
import httpx

BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
DATA_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "GGD-Nexus" / "models"
IMPORT_DIR = DATA_DIR / "imports"
OPERATIONS: dict[str, dict] = {}
_TASKS: dict[str, asyncio.Task] = {}
_CANCEL: dict[str, asyncio.Event] = {}
_PROCESSES: dict[str, asyncio.subprocess.Process] = {}


def validate_model_name(value: str) -> str:
    name = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._:-]{0,63}", name):
        raise ValueError("Model name must use 1–64 letters, numbers, dots, underscores, hyphens, or colons.")
    return name


async def list_installed_models() -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(BASE_URL + "/api/tags")
            response.raise_for_status()
            data = response.json()
        return [{"name": item.get("name"), "size": item.get("size"), "digest": item.get("digest"),
                 "modified_at": item.get("modified_at")}
                for item in data.get("models", []) if item.get("name")]
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("Ollama is offline or its model list could not be read. Start Ollama and refresh.") from exc


async def delete_model(model_name: str) -> None:
    name = validate_model_name(model_name)
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.request("DELETE", BASE_URL + "/api/delete", json={"name": name})
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            raise RuntimeError("That model is not installed in Ollama.") from exc
        raise RuntimeError("Ollama could not remove this model (HTTP " + str(exc.response.status_code) + ").") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError("Could not reach Ollama to remove the model.") from exc


def _new_operation(kind: str, model: str) -> str:
    operation_id = uuid.uuid4().hex
    OPERATIONS[operation_id] = {"id": operation_id, "kind": kind, "model": model, "status": "queued",
                                "completed": 0, "total": None, "message": "Waiting to start."}
    _CANCEL[operation_id] = asyncio.Event()
    return operation_id


async def _run_pull(operation_id: str, model_name: str):
    state = OPERATIONS[operation_id]
    state.update(status="running", message="Connecting to Ollama…")
    try:
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream("POST", BASE_URL + "/api/pull",
                                     json={"name": model_name, "stream": True}) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if _CANCEL[operation_id].is_set():
                        state.update(status="cancelled", message="Download cancelled.")
                        return
                    if not line:
                        continue
                    try:
                        item = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    state["message"] = item.get("status", "Downloading…")
                    if isinstance(item.get("completed"), int):
                        state["completed"] = item["completed"]
                    if isinstance(item.get("total"), int):
                        state["total"] = item["total"]
        if _CANCEL[operation_id].is_set():
            state.update(status="cancelled", message="Download cancelled.")
        else:
            state.update(status="completed", message="Model download completed.")
    except httpx.HTTPStatusError as exc:
        state.update(status="failed", message="Ollama pull failed (HTTP " + str(exc.response.status_code) + ").")
    except httpx.HTTPError:
        state.update(status="failed", message="Could not download the model. Check Ollama and your network connection.")
    except asyncio.CancelledError:
        state.update(status="cancelled", message="Download cancelled.")
    finally:
        _TASKS.pop(operation_id, None)
        _CANCEL.pop(operation_id, None)


async def start_pull(model_name: str) -> str:
    name = validate_model_name(model_name)
    operation_id = _new_operation("pull", name)
    _TASKS[operation_id] = asyncio.create_task(_run_pull(operation_id, name))
    return operation_id


async def import_gguf(source: Path, model_name: str) -> str:
    name = validate_model_name(model_name)
    if source.suffix.lower() != ".gguf" or not source.is_file():
        raise ValueError("Select a valid .gguf model file.")
    IMPORT_DIR.mkdir(parents=True, exist_ok=True)
    destination = IMPORT_DIR / (uuid.uuid4().hex + ".gguf")
    if shutil.disk_usage(IMPORT_DIR).free < source.stat().st_size * 1.05:
        raise RuntimeError("There is not enough free disk space to copy this GGUF file.")
    shutil.copy2(source, destination)
    operation_id = _new_operation("import", name)
    _TASKS[operation_id] = asyncio.create_task(_run_import(operation_id, destination, name))
    return operation_id


async def _run_import(operation_id: str, gguf_path: Path, model_name: str):
    state = OPERATIONS[operation_id]
    modelfile = gguf_path.with_suffix(".Modelfile")
    state.update(status="running", message="Preparing Ollama Modelfile…")
    try:
        modelfile.write_text("FROM " + str(gguf_path.resolve()) + "\n", encoding="utf-8")
        process = await asyncio.create_subprocess_exec(
            "ollama", "create", model_name, "-f", str(modelfile),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
        )
        _PROCESSES[operation_id] = process
        try:
            output, _ = await asyncio.wait_for(process.communicate(), timeout=7200)
        except asyncio.TimeoutError:
            process.kill()
            await process.wait()
            state.update(status="failed", message="Ollama import timed out. The source GGUF was retained.")
            return
        if process.returncode != 0:
            details = (output or b"").decode("utf-8", errors="replace")[-1000:]
            state.update(status="failed", message="Ollama could not register the GGUF model: " + details)
        else:
            state.update(status="completed", message="GGUF model imported and registered with Ollama.")
    except asyncio.CancelledError:
        process = _PROCESSES.get(operation_id)
        if process and process.returncode is None:
            process.kill()
            await process.wait()
        state.update(status="cancelled", message="GGUF import cancelled. The copied GGUF file was retained.")
    except FileNotFoundError:
        state.update(status="failed", message="Ollama CLI was not found. Install Ollama and ensure its command is on PATH.")
    except Exception:
        state.update(status="failed", message="GGUF import failed. The copied model file was retained for inspection.")
    finally:
        try:
            modelfile.unlink(missing_ok=True)
        except Exception:
            pass
        _TASKS.pop(operation_id, None)
        _CANCEL.pop(operation_id, None)
        _PROCESSES.pop(operation_id, None)


def get_operation(operation_id: str) -> dict | None:
    return OPERATIONS.get(operation_id)


async def cancel_operation(operation_id: str) -> bool:
    event = _CANCEL.get(operation_id)
    if not event:
        return False
    event.set()
    task = _TASKS.get(operation_id)
    if task:
        process = _PROCESSES.get(operation_id)
        if process and process.returncode is None:
            process.kill()
        task.cancel()
    OPERATIONS[operation_id].update(status="cancelled", message="Cancellation requested.")
    return True
