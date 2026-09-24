from collections import Counter

CORNERS = {"a1", "a8", "h1", "h8"}
KINGSIDE_FILES = {"e", "f", "g", "h"}
QUEENSIDE_FILES = {"a", "b", "c", "d"}
CASTLED_SQUARES = {"g1", "g8"}
UNCASTLED_KING_SQUARES = {"e1", "e8"}

DATASET_TOP_SQUARES = {"White": "g1", "Black": "g8"}

# Checkmate Quadrant thresholds
CONCENTRATION_THRESHOLD = 0.42  # top-3-squares share >= this = "concentrated"
QUADRANT_MIN_GAMES = 20  # minimum games required on EACH axis before assigning a quadrant

QUADRANT_NAMES = {
    ("concentrated", "concentrated"): "Club Player",
    ("concentrated", "chaotic"): "Calculated Risk-Taker",
    ("chaotic", "concentrated"): "The Talent",
    ("chaotic", "chaotic"): "Anyone's Game",
}


def calculate_concentration(square_counts):
    """
    Returns the share of total games accounted for by the top 3 most
    common squares, as a float between 0 and 1. Returns None if there's
    no data at all.
    """
    total = sum(square_counts.values())
    if total == 0:
        return None
    top3 = sorted(square_counts.values(), reverse=True)[:3]
    return sum(top3) / total


def determine_checkmate_quadrant(white_mated, black_mated, white_delivered, black_delivered):
    """
    Computes a player's position on the Checkmate Quadrant:
      X-axis: Death Pattern (concentration of their own checkmate losses)
      Y-axis: Kill Pattern (concentration of checkmates they've delivered)

    Returns a dict with the quadrant name and both scores, or a dict with
    "insufficient_data": True if either axis doesn't meet QUADRANT_MIN_GAMES.
    """
    total_mated = sum(white_mated.values()) + sum(black_mated.values())
    total_delivered = sum(white_delivered.values()) + sum(black_delivered.values())

    if total_mated < QUADRANT_MIN_GAMES or total_delivered < QUADRANT_MIN_GAMES:
        return {
            "insufficient_data": True,
            "mated_games": total_mated,
            "delivered_games": total_delivered,
            "min_required": QUADRANT_MIN_GAMES,
        }

    combined_mated = Counter(white_mated) + Counter(black_mated)
    combined_delivered = Counter(white_delivered) + Counter(black_delivered)

    death_score = calculate_concentration(combined_mated)
    kill_score = calculate_concentration(combined_delivered)

    death_type = "concentrated" if death_score >= CONCENTRATION_THRESHOLD else "chaotic"
    kill_type = "concentrated" if kill_score >= CONCENTRATION_THRESHOLD else "chaotic"

    quadrant_name = QUADRANT_NAMES[(death_type, kill_type)]

    return {
        "insufficient_data": False,
        "quadrant_name": quadrant_name,
        "death_score": round(death_score * 100, 1),
        "kill_score": round(kill_score * 100, 1),
        "death_type": death_type,
        "kill_type": kill_type,
    }


# --- Trait Stack building blocks (not yet displayed anywhere -- see vision doc) ---

def calculate_piece_signature(parsed_games):
    """
    Scores the Bishop vs Knight dichotomy for a set of games (either mated
    or delivered games work the same way). Returns a dict with:
      - score: -1.0 (all Knight) to +1.0 (all Bishop), or None if there's
        no Bishop/Knight data to work with (e.g. only queen/rook mates)
      - bishop_count, knight_count, total_minor_piece_mates
    Queen/Rook/Pawn mates are ignored entirely for this specific signature --
    it only measures the balance WITHIN minor piece mates.
    """
    bishop_symbols = {"b", "B"}
    knight_symbols = {"n", "N"}

    piece_counts = Counter(g["mating_piece"] for g in parsed_games if g.get("mating_piece"))
    bishop_count = sum(c for p, c in piece_counts.items() if p in bishop_symbols)
    knight_count = sum(c for p, c in piece_counts.items() if p in knight_symbols)
    total_minor = bishop_count + knight_count

    if total_minor == 0:
        return {
            "score": None,
            "bishop_count": 0,
            "knight_count": 0,
            "total_minor_piece_mates": 0,
        }

    score = (bishop_count - knight_count) / total_minor
    return {
        "score": round(score, 2),
        "bishop_count": bishop_count,
        "knight_count": knight_count,
        "total_minor_piece_mates": total_minor,
    }


def calculate_board_region_signature(square_counts):
    """
    Scores the Kingside vs Queenside dichotomy for a single square-count
    dict (e.g. combined white+black mated squares, or combined delivered
    squares). Returns a dict with:
      - score: -1.0 (all queenside) to +1.0 (all kingside), or None if
        there's no data at all
      - kingside_count, queenside_count, total
    """
    kingside_count = sum(c for sq, c in square_counts.items() if sq[0] in KINGSIDE_FILES)
    queenside_count = sum(c for sq, c in square_counts.items() if sq[0] in QUEENSIDE_FILES)
    total = kingside_count + queenside_count

    if total == 0:
        return {
            "score": None,
            "kingside_count": 0,
            "queenside_count": 0,
            "total": 0,
        }

    score = (kingside_count - queenside_count) / total
    return {
        "score": round(score, 2),
        "kingside_count": kingside_count,
        "queenside_count": queenside_count,
        "total": total,
    }


def determine_badges(parsed_games, total_games_checked):
    if not parsed_games:
        return []

    total = len(parsed_games)
    square_counts = Counter(g["mate_square"] for g in parsed_games)
    piece_counts = Counter(g["mating_piece"] for g in parsed_games if g["mating_piece"])
    file_counts = Counter(g["mate_square"][0] for g in parsed_games)

    badges = []

    corner_mates = sum(c for sq, c in square_counts.items() if sq in CORNERS)
    if corner_mates >= 5:
        badges.append({
            "name": "Corner Case",
            "emoji": "📐",
            "description": f"Mated in a corner {corner_mates} times. Nowhere to run, nowhere to hide."
        })

    top_square, top_count = square_counts.most_common(1)[0]
    top_share = top_count / total
    if top_share >= 0.5:
        badges.append({
            "name": "Creature of Habit",
            "emoji": "🔁",
            "description": f"{round(top_share*100)}% of your mates land on {top_square}. Same square, every time — some habits die hard."
        })
    elif len(square_counts) >= 8 and top_share < 0.15:
        badges.append({
            "name": "Chaos Agent",
            "emoji": "🌀",
            "description": f"Mated across {len(square_counts)} different squares. Delightfully unpredictable — nobody knows where you're headed, including you."
        })

    perimeter_no_corner_mates = sum(
        c for sq, c in square_counts.items()
        if (sq[0] in {"a", "h"} or sq[1] in {"1", "8"}) and sq not in CORNERS
    )
    if perimeter_no_corner_mates > 0 and perimeter_no_corner_mates / total >= 0.25:
        badges.append({
            "name": "Wallflower",
            "emoji": "🧍",
            "description": "You tend to get mated on the side of the board. Get movin'!"
        })

    starting_square_mates = sum(c for sq, c in square_counts.items() if sq in UNCASTLED_KING_SQUARES)
    if starting_square_mates > 0:
        badges.append({
            "name": "Never Left Home",
            "emoji": "🛏️",
            "description": "You got mated on your starting square. You never even left home."
        })

    castled_combined_mates = sum(c for sq, c in square_counts.items() if sq in CASTLED_SQUARES)
    if castled_combined_mates / total >= 0.5:
        badges.append({
            "name": "No Surprises Here",
            "emoji": "📖",
            "description": "Most of your mates happen on your castled square. Completely normal. Almost suspiciously so."
        })

    kingside_mates = sum(c for f, c in file_counts.items() if f in KINGSIDE_FILES)
    queenside_mates = sum(c for f, c in file_counts.items() if f in QUEENSIDE_FILES)
    if queenside_mates > 0 and queenside_mates / total >= 0.25:
        badges.append({
            "name": "Queenside Wanderer",
            "emoji": "🧭",
            "description": "A large share of your mates happen on the queenside. You're an unconventional one."
        })

    if piece_counts:
        queen_symbols = {"q", "Q"}
        queen_mates = sum(c for p, c in piece_counts.items() if p in queen_symbols)
        if queen_mates / total >= 0.8:
            badges.append({
                "name": "Queenslayer's Victim",
                "emoji": "👑",
                "description": f"Slain by the queen {round(queen_mates/total*100)}% of the time. She came, she saw, she conquered."
            })

        minor_symbols = {"n", "N", "b", "B"}
        minor_mates = sum(c for p, c in piece_counts.items() if p in minor_symbols)
        if minor_mates / total >= 0.2:
            badges.append({
                "name": "Underdog Fan",
                "emoji": "🐎",
                "description": "A good share of your mates come from minor pieces, not the heavy hitters. You must root for the underdogs."
            })

        pawn_symbols = {"p", "P"}
        pawn_mates = sum(c for p, c in piece_counts.items() if p in pawn_symbols)
        if pawn_mates > 0:
            badges.append({
                "name": "Pawn's Revenge",
                "emoji": "♟️",
                "description": f"You've been mated by a pawn in your last {total_games_checked} games. You must think you're special. (You're not!)"
            })

    if total_games_checked > 0:
        mate_rate = total / total_games_checked
        if mate_rate >= 0.15:
            badges.append({
                "name": "Glass King",
                "emoji": "🥃",
                "description": f"Checkmated in {round(mate_rate*100)}% of your recent games. You don't know when to give up, don't ya?"
            })
        elif mate_rate <= 0.02 and total_games_checked >= 200:
            badges.append({
                "name": "Hard To Get",
                "emoji": "🛡️",
                "description": f"Only {total} checkmate loss{'es' if total != 1 else ''} in your last {total_games_checked} games. You're hard to get."
            })

    white_games = [g for g in parsed_games if g["mated_side"] == "White"]
    black_games = [g for g in parsed_games if g["mated_side"] == "Black"]
    outlier = False
    for games, side in [(white_games, "White"), (black_games, "Black")]:
        if not games:
            continue
        side_squares = Counter(g["mate_square"] for g in games)
        side_top = side_squares.most_common(1)[0][0]
        if side_top != DATASET_TOP_SQUARES[side]:
            outlier = True
    if outlier:
        badges.append({
            "name": "Outlier",
            "emoji": "🔬",
            "description": "Your most common mate square isn't the one everyone else gets mated on. You're built different."
        })

    # --- Material advantage at time of mate ---
    # material_diff is always from White's perspective. Flip sign if the
    # user was playing Black, so a positive number always means "the user
    # had more material" regardless of which side they played.
    material_advantage_mates = 0
    for g in parsed_games:
        if g.get("material_diff") is None:
            continue
        user_material = g["material_diff"] if g["mated_side"] == "White" else -g["material_diff"]
        if user_material >= 5:
            material_advantage_mates += 1

    if material_advantage_mates > 0:
        badges.append({
            "name": "Piece Up, Still Down",
            "emoji": "🤡",
            "description": f"You've been mated {material_advantage_mates} time{'s' if material_advantage_mates != 1 else ''} while up significant material. Being ahead doesn't mean being safe."
        })

    # --- Piece count remaining at time of mate ---
    endgame_mates = sum(1 for g in parsed_games if g.get("piece_count_at_mate") is not None and g["piece_count_at_mate"] <= 6)
    middlegame_mates = sum(1 for g in parsed_games if g.get("piece_count_at_mate") is not None and g["piece_count_at_mate"] >= 20)

    if endgame_mates >= 3:
        badges.append({
            "name": "Endgame Grinder",
            "emoji": "⏳",
            "description": f"Mated {endgame_mates} times in a nearly empty endgame. You held on long enough to get ground down."
        })

    if middlegame_mates >= 3:
        badges.append({
            "name": "Middlegame Massacre",
            "emoji": "💥",
            "description": f"Mated {middlegame_mates} times with most of the pieces still on the board. Fast, brutal, over before it settled down."
        })

    # --- All 64 squares covered (extremely rare) ---
    if len(square_counts) >= 64:
        badges.append({
            "name": "The Cartographer",
            "emoji": "🗺️",
            "description": "You've been checkmated on every single square on the board. There is nowhere left to hide, because you've already been everywhere."
        })

    return badges


OPENING_PUN_BADGES = {
    "Sicilian Defense": {
        "name": "Sicilian Offense",
        "emoji": "⚔️",
        "description": "You've delivered checkmate in the Sicilian Defense {count} times. Turns out you're actually playing offense."
    },
    "Caro-Kann Defense": {
        "name": "Caro-Kann Cannon",
        "emoji": "💣",
        "description": "You've delivered checkmate in the Caro-Kann {count} times. Fire in the hole."
    },
    "Italian Game": {
        "name": "Mamma Mia",
        "emoji": "🍝",
        "description": "You've delivered checkmate in the Italian Game {count} times. Mamma mia, that's a spicy mate-a."
    },
    "Scandinavian Defense": {
        "name": "IKEA Disassembly",
        "emoji": "🪑",
        "description": "You disassembled the opponent with the Scandinavian Defense {count} times."
    },
    "French Defense": {
        "name": "French Kiss (of Death)",
        "emoji": "💋",
        "description": "You've delivered checkmate in the French Defense {count} times. A kiss they won't forget."
    },
}


def determine_delivered_badges(delivered_games):
    """
    Looks at games where the user delivered checkmate and awards
    opening-specific pun badges and a rook-specific badge, each requiring
    3+ occurrences to feel earned rather than a fluke.
    """
    if not delivered_games:
        return []

    opening_counts = Counter(g["opening"] for g in delivered_games)
    piece_counts = Counter(g["mating_piece"] for g in delivered_games if g["mating_piece"])
    badges = []

    for raw_opening, count in opening_counts.items():
        for known_opening, badge_info in OPENING_PUN_BADGES.items():
            if raw_opening.startswith(known_opening) and count >= 3:
                badges.append({
                    "name": badge_info["name"],
                    "emoji": badge_info["emoji"],
                    "description": badge_info["description"].format(count=count)
                })
                break  # avoid double-matching the same game count under multiple keys

    rook_symbols = {"r", "R"}
    rook_mates_delivered = sum(c for p, c in piece_counts.items() if p in rook_symbols)
    if rook_mates_delivered >= 3:
        badges.append({
            "name": "THE ROOOOOK",
            "emoji": "♜",
            "description": f"You've delivered checkmate with a rook {rook_mates_delivered} times. Levy would be proud."
        })

    # --- Flipped versions of the victim-side square/pattern badges ---
    total = len(delivered_games)
    square_counts = Counter(g["mate_square"] for g in delivered_games)
    file_counts = Counter(g["mate_square"][0] for g in delivered_games)

    corner_delivered = sum(c for sq, c in square_counts.items() if sq in CORNERS)
    if corner_delivered >= 5:
        badges.append({
            "name": "Cornered 'Em",
            "emoji": "📐",
            "description": f"Delivered checkmate in a corner {corner_delivered} times. You hunt in tight spaces."
        })

    perimeter_no_corner_delivered = sum(
        c for sq, c in square_counts.items()
        if (sq[0] in {"a", "h"} or sq[1] in {"1", "8"}) and sq not in CORNERS
    )
    if perimeter_no_corner_delivered > 0 and perimeter_no_corner_delivered / total >= 0.25:
        badges.append({
            "name": "Wall Basher",
            "emoji": "🧱",
            "description": "You tend to deliver checkmate on the side of the board. Efficient, if unconventional."
        })

    starting_square_delivered = sum(c for sq, c in square_counts.items() if sq in UNCASTLED_KING_SQUARES)
    if starting_square_delivered > 0:
        badges.append({
            "name": "Home Invasion",
            "emoji": "🚪",
            "description": "You've delivered checkmate on your opponent's starting square. They never even left."
        })

    top_square, top_count = square_counts.most_common(1)[0]
    top_share = top_count / total
    if len(square_counts) >= 8 and top_share < 0.15:
        badges.append({
            "name": "Agent of Chaos",
            "emoji": "🌀",
            "description": f"Delivered checkmate across {len(square_counts)} different squares. Unpredictable, and proud of it."
        })
    elif top_share >= 0.5:
        badges.append({
            "name": "Signature Move",
            "emoji": "🔁",
            "description": f"{round(top_share*100)}% of your delivered mates land on {top_square}. That's basically your finishing move."
        })

    castled_combined_delivered = sum(c for sq, c in square_counts.items() if sq in CASTLED_SQUARES)
    if castled_combined_delivered / total >= 0.5:
        badges.append({
            "name": "Classic",
            "emoji": "📖",
            "description": "Most of your delivered mates land on your opponent's castled square. Textbook execution."
        })

    queen_symbols = {"q", "Q"}
    queen_delivered = sum(c for p, c in piece_counts.items() if p in queen_symbols)
    if queen_delivered / total >= 0.8:
        badges.append({
            "name": "The Queenslayer",
            "emoji": "👑",
            "description": f"You deliver checkmate with your queen {round(queen_delivered/total*100)}% of the time. She came, she saw, she conquered — for you."
        })

    # --- Material advantage/disadvantage on delivered mates ---
    # material_diff is White's perspective. The user is whichever side did
    # NOT get mated in a delivered_games entry.
    sacrifice_mates = 0
    cleanup_mates = 0
    for g in delivered_games:
        if g.get("material_diff") is None:
            continue
        user_side = "Black" if g["mated_side"] == "White" else "White"
        user_material = g["material_diff"] if user_side == "White" else -g["material_diff"]
        if user_material <= -5:
            sacrifice_mates += 1
        elif user_material >= 5:
            cleanup_mates += 1

    if sacrifice_mates >= 3:
        badges.append({
            "name": "All In",
            "emoji": "🎲",
            "description": f"You've delivered checkmate {sacrifice_mates} times while significantly down material. High risk, high reward."
        })

    if cleanup_mates >= 3:
        badges.append({
            "name": "The Cleanup",
            "emoji": "🧹",
            "description": f"You've delivered checkmate {cleanup_mates} times while already way ahead on material. Clean, efficient, no drama."
        })

    underpromoted_mates = sum(1 for g in delivered_games if g.get("underpromoted_mate"))
    if underpromoted_mates > 0:
        badges.append({
            "name": "The Disrespect",
            "emoji": "👎",
            "description": f"You've delivered checkmate {underpromoted_mates} time{'s' if underpromoted_mates != 1 else ''} with a piece you deliberately didn't promote to a queen. You didn't need one."
        })

    # --- Piece count remaining at time of delivered mate ---
    endgame_delivered = sum(1 for g in delivered_games if g.get("piece_count_at_mate") is not None and g["piece_count_at_mate"] <= 6)
    middlegame_delivered = sum(1 for g in delivered_games if g.get("piece_count_at_mate") is not None and g["piece_count_at_mate"] >= 20)

    if endgame_delivered >= 3:
        badges.append({
            "name": "Endgame Grinder",
            "emoji": "⏳",
            "description": f"Delivered checkmate {endgame_delivered} times in a nearly empty endgame. Patient, methodical, relentless."
        })

    if middlegame_delivered >= 3:
        badges.append({
            "name": "Middlegame Massacre",
            "emoji": "💥",
            "description": f"Delivered checkmate {middlegame_delivered} times with most of the pieces still on the board. You don't wait around."
        })

    # --- En passant used in a game you won by checkmate ---
    en_passant_wins = sum(1 for g in delivered_games if g.get("en_passant_used"))
    if en_passant_wins > 0:
        badges.append({
            "name": "I Know The Rules",
            "emoji": "📜",
            "description": f"En passant was played in {en_passant_wins} of your checkmate wins. Most players forget this rule exists. You don't."
        })

    # --- Queenside castling (rare, statistically) ---
    queenside_castle_delivered = 0
    for g in delivered_games:
        user_side = "Black" if g["mated_side"] == "White" else "White"
        user_castled_side = g.get("white_castled_side") if user_side == "White" else g.get("black_castled_side")
        if user_castled_side == "queenside":
            queenside_castle_delivered += 1

    if queenside_castle_delivered >= 2:
        badges.append({
            "name": "The Minority",
            "emoji": "♛",
            "description": f"You castled queenside in {queenside_castle_delivered} of your checkmate wins. Most players never leave the kingside."
        })

    # --- All 64 squares covered (extremely rare) ---
    if len(square_counts) >= 64:
        badges.append({
            "name": "The Cartographer",
            "emoji": "🗺️",
            "description": "You've delivered checkmate on every single square on the board. Total domination, corner to corner."
        })

    return badges


def generate_share_text(username, total_games, total_games_checked, badges, top_square=None, total_delivered=0, url="chess-mate-analysis.onrender.com"):
    """
    Generates a short, copy-pasteable text blurb summarizing a user's
    checkmate profile, suitable for sharing on social media.
    """
    lines = ["I ran the numbers on my own checkmates. Turns out I have a type."]
    lines.append(f"{total_games} checkmate loss{'es' if total_games != 1 else ''} in my last {total_games_checked} games.")

    if top_square:
        lines.append(f"My danger square: {top_square}.")

    if total_delivered > 0:
        lines.append(f"Also delivered {total_delivered} checkmate{'s' if total_delivered != 1 else ''} of my own.")

    if badges:
        badge_line = " ".join(f"{b['emoji']} {b['name']}" for b in badges)
        lines.append(f"Badges unlocked: {badge_line}")

    lines.append(f"Check your own at {url}")

    return "\n".join(lines)