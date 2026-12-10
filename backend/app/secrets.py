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
