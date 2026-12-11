import os
from pathlib import Path
from sqlalchemy import create_engine, text

_default_data_dir = Path(os.getenv("APPDATA", str(Path.home()))) / "Goodgift Digital" / "GGD Nexus"
_default_data_dir.mkdir(parents=True, exist_ok=True)
DB_PATH = os.getenv('NEXUS_DB_PATH', str(_default_data_dir / 'nexus_tasks.db'))
Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
engine = create_engine(f'sqlite:///{DB_PATH}', connect_args={'check_same_thread': False})

def init_db():
    with engine.begin() as conn:
        conn.execute(text('''CREATE TABLE IF NOT EXISTS task_events (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL, event_type TEXT NOT NULL, message TEXT NOT NULL, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)'''))
        conn.execute(text('''CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, title TEXT NOT NULL, provider TEXT NOT NULL, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, updated_at DATETIME DEFAULT CURRENT_TIMESTAMP)'''))
        conn.execute(text('''CREATE TABLE IF NOT EXISTS provider_configs (id TEXT PRIMARY KEY, type TEXT NOT NULL, name TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, base_url TEXT, model TEXT, updated_at DATETIME DEFAULT CURRENT_TIMESTAMP)'''))
        conn.execute(text('''CREATE TABLE IF NOT EXISTS conversation_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL, provider TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE)'''))

def save_user_message(conversation_id: str, title: str, prompt: str, requested_provider: str):
    """Commit the user's message before contacting an external AI provider."""
    with engine.begin() as conn:
        conn.execute(text('INSERT OR IGNORE INTO conversations (id, title, provider) VALUES (:id, :title, :provider)'), {'id': conversation_id, 'title': title[:80] or 'New conversation', 'provider': requested_provider})
        conn.execute(text("INSERT INTO conversation_messages (conversation_id, role, content, provider) VALUES (:id, 'user', :content, :provider)"), {'id': conversation_id, 'content': prompt, 'provider': requested_provider})
        conn.execute(text('UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=:id'), {'id': conversation_id})

def save_assistant_message(conversation_id: str, provider: str, reply: str):
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO conversation_messages (conversation_id, role, content, provider) VALUES (:id, 'assistant', :content, :provider)"), {'id': conversation_id, 'content': reply, 'provider': provider})
        conn.execute(text('UPDATE conversations SET provider=:provider, updated_at=CURRENT_TIMESTAMP WHERE id=:id'), {'id': conversation_id, 'provider': provider})

def save_exchange(conversation_id: str, title: str, provider: str, prompt: str, reply: str):
    save_user_message(conversation_id, title, prompt, provider)
    save_assistant_message(conversation_id, provider, reply)

def list_conversations():
    with engine.begin() as conn:
        rows = conn.execute(text('SELECT id, title, provider, created_at, updated_at FROM conversations ORDER BY updated_at DESC LIMIT 50')).mappings()
        return [dict(row) for row in rows]

def get_conversation(conversation_id: str):
    with engine.begin() as conn:
        conversation = conn.execute(text('SELECT id, title, provider, created_at, updated_at FROM conversations WHERE id=:id'), {'id': conversation_id}).mappings().first()
        if not conversation:
            return None
        messages = conn.execute(text('SELECT role, content, provider, created_at FROM conversation_messages WHERE conversation_id=:id ORDER BY id'), {'id': conversation_id}).mappings()
        return {'conversation': dict(conversation), 'messages': [dict(row) for row in messages]}


def list_provider_configs():
    with engine.begin() as conn:
        rows = conn.execute(text('SELECT id, type, name, enabled, base_url, model, updated_at FROM provider_configs ORDER BY name')).mappings()
        return [dict(row) for row in rows]


def get_provider_config(provider_id: str):
    with engine.begin() as conn:
        row = conn.execute(text('SELECT id, type, name, enabled, base_url, model, updated_at FROM provider_configs WHERE id=:id'), {'id': provider_id}).mappings().first()
        return dict(row) if row else None


def save_provider_config(config: dict):
    with engine.begin() as conn:
        conn.execute(text('''INSERT INTO provider_configs (id, type, name, enabled, base_url, model)
            VALUES (:id, :type, :name, :enabled, :base_url, :model)
            ON CONFLICT(id) DO UPDATE SET type=excluded.type, name=excluded.name, enabled=excluded.enabled,
            base_url=excluded.base_url, model=excluded.model, updated_at=CURRENT_TIMESTAMP'''), config)


def delete_provider_config(provider_id: str):
    with engine.begin() as conn:
        conn.execute(text('DELETE FROM provider_configs WHERE id=:id'), {'id': provider_id})
