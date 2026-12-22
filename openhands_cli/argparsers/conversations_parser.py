"""Argument parser for listing local conversations."""

import argparse


def add_conversations_parser(subparsers: argparse._SubParsersAction) -> None:
    """Register the local conversation commands."""
    parser = subparsers.add_parser(
        "conversations", help="Manage saved local conversations"
    )
    commands = parser.add_subparsers(dest="conversations_command", required=True)
    list_parser = commands.add_parser("list", help="List saved local conversations")
    list_parser.add_argument(
        "--json",
        dest="conversations_json",
        action="store_true",
        help="Print a JSON array instead of a terminal listing",
    )
    list_parser.add_argument(
        "--limit",
        "-l",
        type=int,
        default=100,
        help="Maximum number of conversations to list (default: 100)",
    )
