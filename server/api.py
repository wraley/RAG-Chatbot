import json
from typing import Union, List
from fastapi import FastAPI
from contextlib import asynccontextmanager
import chromadb
import logging
from chromadb.config import Settings
from chromadb.api import ClientAPI
from sqlmodel import create_engine, SQLModel, Session

from constants import CHROMA_COLLECTION_NAME, DEFAULT_DOCUMENT_SOURCE, PERSISTENT_STATE_PATH
from rag import dostuff, clean
from util import METRICS, setup_logging
from models import Transaction

setup_logging(verbose=True)

log = logging.getLogger('rag')

CHROMA_CLIENT: ClientAPI = chromadb.PersistentClient(
    path=PERSISTENT_STATE_PATH,
    settings=Settings(anonymized_telemetry=False)
)

SQLLITE_FILE_NAME = "/persistent_state/transactions.db"
SQLLITE_URL = f"sqlite:///{SQLLITE_FILE_NAME}"
engine = create_engine(SQLLITE_URL)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the ML model
    create_db_and_tables()
    # yield to API server
    yield
    # do any cleanup logic

app = FastAPI(lifespan=lifespan)

@app.get("/query")
async def route_query(
    question: str,
    source: Union[str, None] = DEFAULT_DOCUMENT_SOURCE
):
    answer = dostuff(CHROMA_CLIENT, source, question) # pyright: ignore[reportArgumentType]

    # Save transaction to database
    transaction = Transaction(question=question, response=answer)
    with Session(engine) as session:
        session.add(transaction)
        session.commit()

    log.info(f"\n{json.dumps(METRICS, indent=4)}")
    return {
        'response': answer
    }

@app.get("/list")
async def route_list() -> List[Transaction]:
    with Session(engine) as session:
        transactions = session.query(Transaction).all()
        return transactions

@app.post("/clean")
async def route_clean(collection: Union[str, None] = CHROMA_COLLECTION_NAME):
    clean(CHROMA_CLIENT, collection) # pyright: ignore[reportArgumentType]

    return {
        'message': f'deleted collection {collection}'
    }