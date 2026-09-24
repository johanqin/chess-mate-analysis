import chess.pgn
import chess
import zstandard as zstd
import io

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}


def detect_underpromoted_mate(game, mating_side_color, mate_square):
    """
    Walks through the game move by move, tracking any piece that was
    created via underpromotion (promoted to Knight, Bishop, or Rook,
    not Queen). If one of those tracked pieces is still alive and is
    the exact piece delivering checkmate, returns True.

    This tracks piece IDENTITY across moves (not just "did an
    underpromotion happen somewhere in this game"), since the piece may
    move several times between promoting and delivering mate.
    """
    board = game.board()
    tracked_squares = set()  # squares currently occupied by an underpromoted piece

    for move in game.mainline_moves():
        # If a tracked piece is being captured, stop tracking it
        if move.to_square in tracked_squares and board.is_capture(move):
            tracked_squares.discard(move.to_square)

        # If a tracked piece is moving, update its tracked square
        if move.from_square in tracked_squares:
            tracked_squares.discard(move.from_square)
            tracked_squares.add(move.to_square)

        # If this move IS an underpromotion, start tracking the new piece
        if move.promotion is not None and move.promotion != chess.QUEEN:
            tracked_squares.add(move.to_square)

        board.push(move)

    return mate_square in tracked_squares and board.piece_at(mate_square) is not None \
        and board.piece_at(mate_square).color == mating_side_color


def calculate_material_diff(board):
    """
    Returns material balance from White's perspective at the given board
    position: positive means White has more material, negative means Black
    does. King is worth 0 since both sides always have exactly one.
    """
    diff = 0
    for piece in board.piece_map().values():
        value = PIECE_VALUES[piece.piece_type]
        diff += value if piece.color == chess.WHITE else -value
    return diff


def parse_game(game):
    headers = game.headers
    result = headers.get("Result", "*")
    opening = headers.get("Opening", "Unknown")
    eco = headers.get("ECO", "???")
    white_elo = headers.get("WhiteElo", None)
    black_elo = headers.get("BlackElo", None)
    time_control = headers.get("TimeControl", None)
    board = game.end().board()
    if not board.is_checkmate():
        return None
    mated_side = "Black" if board.turn == chess.BLACK else "White"
    mated_king_color = chess.BLACK if mated_side == "Black" else chess.WHITE
    king_square = board.king(mated_king_color)
    mate_square = chess.square_name(king_square)
    last_move = game.end().move
    mating_piece = board.piece_at(last_move.to_square)
    mating_piece_type = mating_piece.symbol() if mating_piece else None
    move_count = game.end().ply() // 2
    material_diff = calculate_material_diff(board)  # positive = White ahead, at time of mate
    mating_side_color = chess.WHITE if mated_side == "Black" else chess.BLACK
    underpromoted_mate = detect_underpromoted_mate(game, mating_side_color, last_move.to_square)
    return {
        "opening": opening,
        "eco": eco,
        "result": result,
        "mated_side": mated_side,
        "mate_square": mate_square,
        "move_count": move_count,
        "white_elo": white_elo,
        "black_elo": black_elo,
        "time_control": time_control,
        "mating_piece": mating_piece_type,
        "mate_type": None,
        "material_diff": material_diff,
        "underpromoted_mate": underpromoted_mate,
    }


def stream_games(pgn_path):
    with open(pgn_path, encoding="utf-8", errors="ignore") as f:
        while True:
            game = chess.pgn.read_game(f)
            if game is None:
                break
            parsed = parse_game(game)
            if parsed is not None:
                yield parsed


def stream_games_zst(zst_path, limit=None):
    dctx = zstd.ZstdDecompressor()
    with open(zst_path, "rb") as fh:
        with dctx.stream_reader(fh) as reader:
            text_stream = io.TextIOWrapper(reader, encoding="utf-8")
            count = 0
            while True:
                game = chess.pgn.read_game(text_stream)
                if game is None:
                    break
                parsed = parse_game(game)
                if parsed is not None:
                    yield parsed
                    count += 1
                    if limit and count >= limit:
                        break