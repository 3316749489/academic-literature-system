import lancedb
from app.core.config import settings

_uri = str(settings.lancedb_path)
_db: lancedb.DBConnection | None = None
_collection: object | None = None


def get_lancedb() -> lancedb.DBConnection:
    global _db
    if _db is None:
        _db = lancedb.connect(_uri)
    return _db


def get_collection(name: str = "literature_chunks"):
    global _collection
    db = get_lancedb()
    if name not in db.table_names():
        import pyarrow as pa
        schema = pa.schema([
            pa.field("chunk_id", pa.string()),
            pa.field("literature_id", pa.int64()),
            pa.field("text", pa.string()),
            pa.field("page", pa.int32()),
            pa.field("section_title", pa.string()),
            pa.field("vector", pa.list_(pa.float32(), 1536)),
        ])
        _collection = db.create_table(name, schema=schema)
    else:
        _collection = db.open_table(name)
    return _collection
