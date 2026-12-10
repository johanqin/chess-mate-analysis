import requests
import chess.pgn
import io
from collections import defaultdict
from pgn_parser import parse_game

LICHESS_API_URL = "https://lichess.org/api/games/user/{username}"

def fetch_user_games(username, max_games=500):
    """
    Fetches recent games for a Lichess user and, in a single pass, splits
    checkmate games into two buckets:
      - mated_games: games where this user was the one checkmated
      - delivered_games: games where this user delivered the checkmate

    Both use the existing parse_game() output. Returns:
        (mated_games, delivered_games, total_games_checked)
    """
    params = {
        "max": max_games,
        "opening": "true",
        "clocks": "false",
        "evals": "false",
    }
    headers = {
        "Accept": "application/x-chess-pgn",
        "User-Agent": "ChessMateAnalyzer/1.0 (https://github.com/johanqin/chess-mate-analysis)",
    }

    response = requests.get(
        LICHESS_API_URL.format(username=username),
        params=params,
        headers=headers,
        stream=True,
        timeout=30,
    )
    response.raise_for_status()

    pgn_text = response.text
    pgn_stream = io.StringIO(pgn_text)

    mated_games = []
    delivered_games = []
    total_games_checked = 0
    target = username.lower()

    while True:
        game = chess.pgn.read_game(pgn_stream)
        if game is None:
            break
        total_games_checked += 1

        parsed = parse_game(game)
        if parsed is None:
            continue  # not a checkmate game, skip

        white_name = game.headers.get("White", "").lower()
        black_name = game.headers.get("Black", "").lower()

        if parsed["mated_side"] == "White" and white_name == target:
            mated_games.append(parsed)
        elif parsed["mated_side"] == "Black" and black_name == target:
            mated_games.append(parsed)
        elif parsed["mated_side"] == "White" and black_name == target:
            # White got mated, Black (this user) delivered it
            delivered_games.append(parsed)
        elif parsed["mated_side"] == "Black" and white_name == target:
            # Black got mated, White (this user) delivered it
            delivered_games.append(parsed)

    return mated_games, delivered_games, total_games_checked


# Kept for backward compatibility with any code still calling the old name
def fetch_user_mate_games(username, max_games=500):
    mated_games, _, total_games_checked = fetch_user_games(username, max_games)
    return mated_games, total_games_checked


def aggregate_delivered_mate_squares(delivered_games):
    """
    Rolls up games where the user delivered checkmate into the same
    {"white": {...}, "black": {...}} shape as aggregate_personal_mate_squares,
    but here "white"/"black" refers to which side the USER was playing when
    they delivered the mate (not the side that got mated).
    """
    white_counts = defaultdict(int)
    black_counts = defaultdict(int)

    for game in delivered_games:
        square = game["mate_square"]
        # If the mated_side was White, this user was playing Black (and vice versa)
        user_side = "Black" if game["mated_side"] == "White" else "White"
        if user_side == "White":
            white_counts[square] += 1
        else:
            black_counts[square] += 1

    return {
        "white": dict(white_counts),
        "black": dict(black_counts),
        "total_delivered": len(delivered_games),
    }


def aggregate_personal_mate_squares(parsed_games, total_games_checked):
    """
    Takes the list of parsed checkmate games (from fetch_user_mate_games)
    and rolls them up into the same {"white": {...}, "black": {...}} shape
    that the existing heatmap frontend (drawBoard in script.js) expects.

    Note: for a personal lookup, "white" counts are games where the user
    got mated while playing White, and "black" counts are games where the
    user got mated while playing Black -- NOT split by opponent color.
    """
    white_counts = defaultdict(int)
    black_counts = defaultdict(int)

    for game in parsed_games:
        square = game["mate_square"]
        if game["mated_side"] == "White":
            white_counts[square] += 1
        else:
            black_counts[square] += 1

    return {
        "white": dict(white_counts),
        "black": dict(black_counts),
        "total_games": len(parsed_games),
        "total_games_checked": total_games_checked,
    }