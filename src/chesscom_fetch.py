import requests
import chess.pgn
import io
from pgn_parser import parse_game

# Chess.com's PubAPI requires a descriptive User-Agent or requests may be
# throttled/blocked. Contact info in the UA is their documented best practice.
HEADERS = {
    "User-Agent": "ChessMateAnalyzer/1.0 (contact: hello.jqin@gmail.com)"
}

ARCHIVES_URL = "https://api.chess.com/pub/player/{username}/games/archives"

# How many recent monthly archives to check before stopping. Chess.com has
# no single "export everything" endpoint like Lichess -- games are split
# into one archive per month, so this caps how many months back we look.
MAX_MONTHS_TO_CHECK = 6


def fetch_user_mate_games_chesscom(username, max_months=MAX_MONTHS_TO_CHECK):
    """
    Fetches recent games for a Chess.com user across their most recent
    monthly archives, and returns only the ones where that user was
    checkmated, parsed via the existing parse_game(). Mirrors the return
    signature of fetch_user_mate_games() in lichess_fetch.py:
    (list_of_parsed_mate_games, total_games_checked).
    """
    archives_response = requests.get(
        ARCHIVES_URL.format(username=username),
        headers=HEADERS,
        timeout=30,
    )
    archives_response.raise_for_status()
    archive_urls = archives_response.json().get("archives", [])

    if not archive_urls:
        return [], 0

    # Most recent months first
    archive_urls = archive_urls[-max_months:]
    archive_urls.reverse()

    results = []
    total_games_checked = 0
    target = username.lower()

    for archive_url in archive_urls:
        pgn_url = archive_url + "/pgn"
        try:
            pgn_response = requests.get(pgn_url, headers=HEADERS, timeout=30)
            pgn_response.raise_for_status()
        except requests.exceptions.RequestException:
            # Skip a bad/missing month rather than failing the whole lookup
            continue

        pgn_stream = io.StringIO(pgn_response.text)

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
                results.append(parsed)
            elif parsed["mated_side"] == "Black" and black_name == target:
                results.append(parsed)

    return results, total_games_checked