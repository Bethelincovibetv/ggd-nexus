import keyring
from keyring.errors import NoKeyringError

_SERVICE = "GGD Nexus"
_ACCOUNT = "gemini_api_key"

def get_gemini_key() -> str:
    try:
        return keyring.get_password(_SERVICE, _ACCOUNT) or ""
    except NoKeyringError:
        return ""

def set_gemini_key(value: str) -> None:
    keyring.set_password(_SERVICE, _ACCOUNT, value)

def delete_gemini_key() -> None:
    try:
        keyring.delete_password(_SERVICE, _ACCOUNT)
    except keyring.errors.PasswordDeleteError:
        pass


def get_provider_secret(provider_id: str) -> str:
    try:
        return keyring.get_password(_SERVICE, f"provider:{provider_id}") or ""
    except NoKeyringError as exc:
        raise RuntimeError("Windows secure credential storage is unavailable. Configure Windows Credential Manager and try again.") from exc


def set_provider_secret(provider_id: str, value: str) -> None:
    if not provider_id or not value:
        raise ValueError("A provider ID and non-empty credential are required.")
    keyring.set_password(_SERVICE, f"provider:{provider_id}", value)


def delete_provider_secret(provider_id: str) -> None:
    try:
        keyring.delete_password(_SERVICE, f"provider:{provider_id}")
    except keyring.errors.PasswordDeleteError:
        pass
    except NoKeyringError as exc:
        raise RuntimeError("Windows secure credential storage is unavailable.") from exc
