import json
from typing import Union
from fastapi import FastAPI
import chromadb
import logging
from chromadb.config import Settings
from chromadb.api import ClientAPI

from constants import CHROMA_COLLECTION_NAME, DEFAULT_DOCUMENT_SOURCE, PERSISTENT_STATE_PATH
from rag import dostuff, clean
from util import METRICS, setup_logging

setup_logging(verbose=True)

app = FastAPI()
log = logging.getLogger('rag')

CHROMA_CLIENT: ClientAPI = chromadb.PersistentClient(
    path=PERSISTENT_STATE_PATH,
    settings=Settings(anonymized_telemetry=False)
)

@app.get("/query")
async def route_query(
    question: str,
    source: Union[str, None] = DEFAULT_DOCUMENT_SOURCE
):
    answer = dostuff(CHROMA_CLIENT, source, question) # pyright: ignore[reportArgumentType]
    log.info(f"\n{json.dumps(METRICS, indent=4)}")
    return {
        'response': answer
    }

@app.post("/clean")
async def route_clean(collection: Union[str, None] = CHROMA_COLLECTION_NAME):
    clean(CHROMA_CLIENT, collection) # pyright: ignore[reportArgumentType]

    return {
        'message': f'deleted collection {collection}'
    }