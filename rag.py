#!/usr/bin/env python3
"""
RAG (Retrieval-Augmented Generation) application.
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from pathlib import PosixPath

# from openai import OpenAI
import chromadb
import ollama
from sentence_transformers import SentenceTransformer
from docx import Document
import time
from functools import wraps

# Configure logging
log = logging.getLogger(__name__)

def setup_logging(verbose=False):
    """Configure logging based on verbosity level."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

def measure_time(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        end = time.perf_counter()
        log.warning(f"{func.__name__} took {end - start:.4f} seconds")
        return result
    return wrapper

@measure_time
def create_embeddings(source, model, collection):
    # Get all files from source directory
    source_path = Path(source).expanduser().resolve()
    if not source_path.exists():
        log.error(f"Source directory '{source}' does not exist")
        return
    
    log.info(f"Processing files from: {source_path}")
    
    # List all text files in the directory
    text_extensions = {'.txt', '.md', '.py', '.js', '.html', '.css', '.json', '.xml', '.csv', '.doc', '.docx'}
    files = []
    for file_path in source_path.rglob('*'):
        if file_path.is_file() and file_path.suffix.lower() in text_extensions:
            files.append(file_path)
        else:
            log.debug(f"Skipping {file_path} because it is not a valid text file")
    
    if len(files) == 0:
        log.error("Failed to find any valid text files to process")
        return

    log.info(f"Found {len(files)} files to process")
    
    # Process each file
    chunk_id = 0
    for file_path in files:
        try:
            # Read file content
            content = ''
            # word docs require special handling
            if file_path.suffix in ['.doc', '.docx']:
                try:
                    document = Document(file_path)
                    for paragraph in document.paragraphs:
                        content += paragraph.text
                except Exception as e:
                    log.error(f"Error reading document: {e}")
                    # TODO: accept partial ingestion failures
                    raise e
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            
            # Chunk into 500 character blocks
            chunks = [content[i:i+500] for i in range(0, len(content), 500)]
            
            # Create embeddings and store in ChromaDB
            for chunk in chunks:
                if chunk.strip():  # Skip empty chunks
                    embedding = model.encode(chunk).tolist()
                    collection.add(
                        ids=[str(chunk_id)],
                        documents=[chunk],
                        embeddings=[embedding],
                        metadatas=[{"source": str(file_path), "chunk_index": chunk_id}]
                    )
                    chunk_id += 1
            
            log.debug(f"Processed: {file_path.name}")
        except Exception as e:
            log.error(f"Error processing {file_path}: {e}")
            # TODO: accept partial ingestion failures
            raise e

    log.info(f"Total chunks stored: {chunk_id}")

@measure_time
def llm_query(prompt):
    log.info("Generating response with ollama")
    response = ollama.chat(
        model="mistral:7b-instruct",
        messages=[{"role": "user", "content": prompt}]
    )

    log.info(response['message']['content'])

def dostuff(source, question):
    # Init clients
    log.info("Initializing ChromaDB client and SentenceTransformer model")
    chroma_client = chromadb.Client()
    collection = chroma_client.create_collection("docs")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    create_embeddings(source, model, collection)
    
    # Query the collection
    log.debug(f"Querying collection for: {question}")
    query_embedding = model.encode(question).tolist()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=5
    )
    
    # Get context from retrieved chunks
    context = "\n\n".join(results['documents'][0])
    log.debug(f"Retrieved {len(results['documents'][0])} chunks for context")

    prompt = f"Answer the following based only on the context:\n\n{context}\n\nQuestion: {question}\nAnswer:"

    llm_query(prompt)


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
    
    # Query command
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
        default="~/Documents",
        required=True,
        help="Path to source directory"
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
        log.info(f"Starting RAG query: '{question}' in source: '{source}'")
        dostuff(source, question)

    else:
        log.error(f"Invalid command {args.command}")
        raise Exception(f"Invalid command {args.command}")

if __name__ == "__main__":
    main()