from typing import Union
from fastapi import FastAPI
import chromadb
import logging
from chromadb.config import Settings
from chromadb.api import ClientAPI

from constants import CHROMA_COLLECTION_NAME, DEFAULT_DOCUMENT_SOURCE, PERSISTENT_STATE_PATH
from rag import dostuff

app = FastAPI()
log = logging.getLogger('rag')

CHROMA_CLIENT: ClientAPI = chromadb.PersistentClient(
    path=PERSISTENT_STATE_PATH,
    settings=Settings(anonymized_telemetry=False)
)

@app.get("/query")
async def root(
    question: str,
    source: Union[str, None] = DEFAULT_DOCUMENT_SOURCE
):
    answer = dostuff(CHROMA_CLIENT, source, question) # pyright: ignore[reportArgumentType]
    return {
        'response': answer
    }

@app.post("/clean")
async def clean(collection: Union[str, None] = CHROMA_COLLECTION_NAME):
    if clean:
        try:
            CHROMA_CLIENT.delete_collection(name=collection) # pyright: ignore[reportArgumentType]
        except chromadb.errors.NotFoundError:
            log.warning("Requested to delete collection with name 'test' with '--clean' but no such collection exists")

    return {
        'message': f'deleted collection {collection}'
    }