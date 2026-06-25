import aiosqlite
from app.core.config import settings

DB: aiosqlite.Connection | None = None


async def get_db() -> aiosqlite.Connection:
    global DB
    if DB is None:
        DB = await aiosqlite.connect(str(settings.sqlite_path))
        DB.row_factory = aiosqlite.Row
    return DB


async def init_sqlite():
    db = await get_db()
    await db.executescript("""
        CREATE TABLE IF NOT EXISTS literature (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            authors TEXT,
            year INTEGER,
            doi TEXT UNIQUE,
            arxiv_id TEXT UNIQUE,
            abstract TEXT,
            journal TEXT,
            source TEXT,
            file_path TEXT,
            markdown_content TEXT,
            entities_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS highlights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            literature_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            page INTEGER,
            color TEXT DEFAULT '#FFD700',
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (literature_id) REFERENCES literature(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            literature_id INTEGER,
            title TEXT DEFAULT '新对话',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (literature_id) REFERENCES literature(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
            content TEXT NOT NULL,
            sources_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS app_config (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_literature_doi ON literature(doi);
        CREATE INDEX IF NOT EXISTS idx_literature_year ON literature(year);
        CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);
        CREATE INDEX IF NOT EXISTS idx_highlights_lit ON highlights(literature_id);
    """)
    await db.commit()
