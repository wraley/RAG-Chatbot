#!/usr/bin/env python3
"""
CLI interface for the RAG application.
"""

import argparse
import logging
import sys
import json
import chromadb
from chromadb.config import Settings
from chromadb.api import ClientAPI

from constants import CHROMA_COLLECTION_NAME, DEFAULT_DOCUMENT_SOURCE, PERSISTENT_STATE_PATH
from util import METRICS, setup_logging
from rag import dostuff

log = logging.getLogger('rag')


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
            clean(chroma_client, CHROMA_COLLECTION_NAME)

        dostuff(chroma_client, source, question)

        log.info(f"\n{json.dumps(METRICS, indent=4)}")
    else:
        log.error(f"Invalid command {args.command}")
        raise Exception(f"Invalid command {args.command}")

if __name__ == "__main__":
    main()