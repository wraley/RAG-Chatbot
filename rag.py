#!/usr/bin/env python3
"""
RAG (Retrieval-Augmented Generation) application.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import List, Set
import json
import chromadb
import ollama
from sentence_transformers import SentenceTransformer
from docx import Document
from pypdf import PdfReader

import time
from functools import wraps
from chromadb.config import Settings
from chromadb.api import ClientAPI

from constants import CHROMA_COLLECTION_NAME, DEFAULT_DOCUMENT_SOURCE, METADATA_KEY_FILEPATH, PERSISTENT_STATE_PATH, SUPPORTED_FILE_TYPES


# Configure logging
log = logging.getLogger('rag')

METRICS = {}

def setup_logging(verbose=False):
    """Configure logging based on verbosity level."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=logging.WARNING,
        format='%(asctime)s - %(name)s - %(filename)s:%(lineno)d - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    log.setLevel(level)

    # Set the logging level for a specific dependency logger (e.g., 'urllib3')
    logging.getLogger('pypdf').setLevel(logging.ERROR)

def measure_time(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        end = time.perf_counter()
        func_name = func.__name__
        latency = round(end - start, 4)

        log.debug(f"{func_name} took {latency} seconds")

        METRICS[f"{func_name}.time"] = latency
        return result
    return wrapper

def get_all_embedded_files(collection: chromadb.Collection) -> Set[str]:
    results = collection.get()
    files = set()

    total_documents = collection.count()
    log.debug(f"Found {total_documents} documents in the collection.\n")

    if results['documents'] is None or results['metadatas'] is None:
        log.warning("Expected documents or metadata to not be None!")
        return files

    if results['ids']:
        for i in range(len(results['ids'])):

            # Access metadata to see the original source filename if it was stored
            # The key for the source file can vary based on how it was indexed.
            # Common keys include 'source', 'file_name', or 'filename'.
            metadata = results['metadatas'][i]
            if metadata:
                # log.debug(f"Metadata: {metadata}")
                files.add(metadata.get(METADATA_KEY_FILEPATH))
    else:
        log.warning("No documents found in the collection.")

    return files

@measure_time
def create_embeddings(source, model, collection):
    # Get all files from source directory
    source_path = Path(source).expanduser().resolve()
    if not source_path.exists():
        log.error(f"Source directory '{source}' does not exist")
        return
    
    log.info(f"Processing files from: {source_path}")
    
    # List all text files in the directory
    files: List[Path] = []
    for file_path in source_path.rglob('*'):
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_FILE_TYPES:
            files.append(file_path)
        # else:
            # log.debug(f"Skipping {file_path} because it is not a valid text file")
    
    if len(files) == 0:
        log.error("Failed to find any valid text files to process")
        return

    log.info(f"Found {len(files)} files in source dir")

    # lookup files we've already cached
    # TODO: we assume that files dont change
    # implement a way to clear cache, or to compare if files have changed
    cached_files: Set[str] = get_all_embedded_files(collection)
    log.info(f"Found cached files: {cached_files}")
    
    # Process each file
    chunk_id = 0
    for file_path in files:
        if str(file_path) in cached_files:
            log.debug(f"Skipping embedding creation for {file_path} because it has already been processed")
            continue
        log.debug(f"{file_path} is new file to index")
        try:
            # Read file content
            content = ''
            # word docs require special handling
            # if a word doc is in use it will create a special "~$" lock file which
            #   should not be parsed as it contains no useful information
            if file_path.suffix in ['.doc', '.docx'] and "~$" not in str(file_path):
                try:
                    log.debug(f"Reading Word Document at {file_path}")
                    document = Document(str(file_path))
                    for paragraph in document.paragraphs:
                        content += paragraph.text
                except Exception as e:
                    log.error(f"Error reading document: {e}")
                    # TODO: accept partial ingestion failures
                    raise e
            elif file_path.suffix == '.pdf':
                try:
                    log.debug(f"Reading PDF Document at {file_path}")
                    reader = PdfReader(str(file_path))
                    for page in reader.pages:
                        content += page.extract_text()
                except Exception as e:
                    log.error(f"Error reading PDF: {e}")
                    # TODO: accept partial ingestion failures
                    raise e
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            
            # Chunk into 500 character blocks
            # TODO: better chunking strategy
            chunks = [content[i:i+500] for i in range(0, len(content), 500)]
            
            # Create embeddings and store in ChromaDB
            for chunk in chunks:
                if chunk.strip():  # Skip empty chunks
                    embedding = model.encode(chunk).tolist()
                    collection.add(
                        ids=[str(chunk_id)],
                        documents=[chunk],
                        embeddings=[embedding],
                        metadatas=[{METADATA_KEY_FILEPATH: str(file_path), "chunk_index": chunk_id}]
                    )
                    chunk_id += 1
            
            log.debug(f"Processed: {file_path.name}")
        except Exception as e:
            log.error(f"Error processing {file_path}: {e}")
            # TODO: accept partial ingestion failures
            raise e

    log.info(f"Total chunks stored: {chunk_id}")

@measure_time
def llm_query(prompt) -> str:
    log.info("Generating response with ollama")
    chat_response: ollama.ChatResponse = ollama.chat(
        model="mistral:7b-instruct",
        messages=[{"role": "user", "content": prompt}]
    )

    answer = chat_response['message']['content']
    log.info(f"Response: {answer}")
    return answer

def dostuff(chroma_client: ClientAPI, source: str, question: str) -> str:
    collection = chroma_client.get_or_create_collection(name=CHROMA_COLLECTION_NAME)
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    create_embeddings(source, model, collection)
    
    # Query the collection
    log.debug(f"Querying collection for: {question}")
    query_embedding = model.encode(question).tolist()
    results: chromadb.QueryResult = collection.query(
        query_embeddings=[query_embedding],
        n_results=5
    )
    if results['documents'] is None:
        raise Exception("Expected results documents but found None")
    
    result_document = results['documents'][0]
    # Get context from retrieved chunks
    context = "\n\n".join(result_document)
    log.debug(f"Retrieved {len(results['documents'][0])} chunks for context")

    prompt = f"Answer the following based only on the context:\n\n{context}\n\nQuestion: {question}\nAnswer:"

    return llm_query(prompt)

def create_parser():
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        description="RAG (Retrieval-Augmented Generation) application",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    # Add common arguments
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    
    # Create subparsers for different commands
    subparsers = parser.add_subparsers(
        dest="command",
        help="Available commands",
        metavar="COMMAND"
    )
    
    query_parser = subparsers.add_parser(
        "query",
        help="Query the indexed documents",
    )
    query_parser.add_argument(
        "question",
        help="Question to ask",
    )
    query_parser.add_argument(
        "--source",
        type=str,
        default=DEFAULT_DOCUMENT_SOURCE,
        help="Path to source directory"
    )
    query_parser.add_argument(
        "-c", "--clean",
        action="store_true",
        help="Enable verbose output"
    )
    
    return parser


def main():
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()
    
    # Setup logging based on verbosity
    setup_logging(args.verbose)
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    log.debug(f"Running command: {args.command}")
    
    if args.command == "query":
        question = args.question
        source = args.source
        clean = args.clean
        
        log.info(f"Starting RAG query: '{question}' in source: '{source}' with clean={clean}")
        
        # Init clients
        log.info(f"Initializing ChromaDB client (path={PERSISTENT_STATE_PATH}) and SentenceTransformer model")
        chroma_client: ClientAPI = chromadb.PersistentClient(path=PERSISTENT_STATE_PATH, settings=Settings(anonymized_telemetry=False))
        
        if clean:
            try:
                chroma_client.delete_collection(name=CHROMA_COLLECTION_NAME)
            except chromadb.errors.NotFoundError:
                log.warning("Requested to delete collection with name 'test' with '--clean' but no such collection exists")
        
        dostuff(chroma_client, source, question)

        log.info(f"\n{json.dumps(METRICS, indent=4)}")
    else:
        log.error(f"Invalid command {args.command}")
        raise Exception(f"Invalid command {args.command}")

if __name__ == "__main__":
    main()