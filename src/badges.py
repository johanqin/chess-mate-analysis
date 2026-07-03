from collections import Counter

CORNERS = {"a1", "a8", "h1", "h8"}
KINGSIDE_FILES = {"e", "f", "g", "h"}
QUEENSIDE_FILES = {"a", "b", "c", "d"}
CASTLED_SQUARES = {"g1", "g8"}
UNCASTLED_KING_SQUARES = {"e1", "e8"}

DATASET_TOP_SQUARES = {"White": "g1", "Black": "g8"}


def determine_badges(parsed_games, total_games_checked):
    if not parsed_games:
        return []

    total = len(parsed_games)
    square_counts = Counter(g["mate_square"] for g in parsed_games)
    piece_counts = Counter(g["mating_piece"] for g in parsed_games if g["mating_piece"])
    file_counts = Counter(g["mate_square"][0] for g in parsed_games)

    badges = []

    corner_mates = sum(c for sq, c in square_counts.items() if sq in CORNERS)
    if corner_mates > 0:
        badges.append({
            "name": "Corner Case",
            "emoji": "📐",
            "description": f"Mated in a corner {corner_mates} time{'s' if corner_mates != 1 else ''}. Nowhere to run, nowhere to hide."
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

    uncastled_mates = sum(c for sq, c in square_counts.items() if sq in UNCASTLED_KING_SQUARES)
    castled_mates = sum(c for sq, c in square_counts.items() if sq in CASTLED_SQUARES)
    if uncastled_mates > castled_mates and uncastled_mates > 0:
        badges.append({
            "name": "Lives On The Edge",
            "emoji": "🏰",
            "description": "Most players get checkmated on their castled square. You get mated in the center. Dying on the edge, literally."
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

    return badges


def generate_share_text(username, total_games, total_games_checked, badges, top_square=None, url="chess-mate-analysis.onrender.com"):
    lines = ["I ran the numbers on my own checkmates. Turns out I have a type."]
    lines.append(f"{total_games} checkmate loss{'es' if total_games != 1 else ''} in my last {total_games_checked} games.")

    if top_square:
        lines.append(f"My danger square: {top_square}.")

    if badges:
        badge_line = " ".join(f"{b['emoji']} {b['name']}" for b in badges)
        lines.append(f"Badges unlocked: {badge_line}")

    lines.append(f"Check your own at {url}")

    return "\n".join(lines)