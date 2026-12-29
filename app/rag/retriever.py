"""Chroma 색인 접근."""

import chromadb
from chromadb.errors import NotFoundError

from app import config


def is_index_ready() -> bool:
    """색인된 청크가 하나라도 있으면 True."""
    # PersistentClient는 폴더가 없으면 새로 만들므로 먼저 확인한다.
    if not (config.CHROMA_DIR / "chroma.sqlite3").is_file():
        return False
    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    try:
        collection = client.get_collection(
            config.COLLECTION_NAME, embedding_function=None
        )
    except NotFoundError:
        return False
    return collection.count() > 0
