import json
import os
import time
import requests
from badges import determine_badges, determine_delivered_badges, generate_share_text
from chesscom_fetch import fetch_user_games_chesscom
from flask import Flask, jsonify, render_template, request
from lichess_fetch import fetch_user_games, aggregate_personal_mate_squares, aggregate_delivered_mate_squares
from rarity_tracker import record_lookup

# Simple in-memory cache: {username_lowercase: (timestamp, result_dict)}
# Avoids re-fetching from Lichess every time the same user is looked up.
PERSONAL_ANALYSIS_CACHE = {}
CACHE_TTL_SECONDS = 60 * 30  # 30 minutes

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

with open("src/static/mate_data.json") as f:
    MATE_DATA = json.load(f)

@app.route("/api/openings")
def list_openings():
    return jsonify(sorted(MATE_DATA.keys()))

@app.route("/api/mate-squares/<opening>")
def mate_squares(opening):
    opening_data = MATE_DATA.get(opening, {})
    result = opening_data.get("all", {"white": {}, "black": {}})
    return jsonify(result)

@app.route("/api/mate-squares/<opening>/<band>")
def mate_squares_by_band(opening, band):
    opening_data = MATE_DATA.get(opening, {})
    result = opening_data.get(band, {"white": {}, "black": {}})
    return jsonify(result)

@app.route("/api/mate-squares/<opening>/<band>/<speed>")
def mate_squares_by_band_and_speed(opening, band, speed):
    opening_data = MATE_DATA.get(opening, {})
    speed_data = opening_data.get(speed, {})
    result = speed_data.get(band, {"white": {}, "black": {}})
    return jsonify(result)

@app.route("/api/personal-analysis/<username>")
def personal_analysis(username):
    platform = request.args.get("platform", "lichess").lower()
    if platform not in ("lichess", "chesscom"):
        return jsonify({"error": "Invalid platform. Use 'lichess' or 'chesscom'."}), 400
 
    cache_key = (platform, username.lower())
    cached = PERSONAL_ANALYSIS_CACHE.get(cache_key)
 
    if cached is not None:
        cached_at, cached_result = cached
        if time.time() - cached_at < CACHE_TTL_SECONDS:
            return jsonify(cached_result)
 
    try:
        if platform == "lichess":
            mated_games, delivered_games, total_games_checked = fetch_user_games(username, max_games=500)
        else:
            mated_games, delivered_games, total_games_checked = fetch_user_games_chesscom(username)
    except requests.exceptions.HTTPError as e:
        print(f"[FETCH] {platform} lookup for {username!r} failed: HTTP {e.response.status_code} from {e.response.url}")
        if e.response.status_code == 404:
            return jsonify({"error": "User not found"}), 404
        return jsonify({"error": f"{platform} API error"}), 502
    except requests.exceptions.RequestException:
        return jsonify({"error": f"Could not reach {platform} API"}), 502
 
    if not mated_games and not delivered_games:
        result = {
            "white": {},
            "black": {},
            "total_games": 0,
            "total_games_checked": total_games_checked,
            "badges": [],
            "delivered": {"white": {}, "black": {}, "total_delivered": 0},
            "delivered_badges": [],
            "share_text": None,
        }
    else:
        result = aggregate_personal_mate_squares(mated_games, total_games_checked)
        badges = determine_badges(mated_games, total_games_checked)
 
        delivered_result = aggregate_delivered_mate_squares(delivered_games)
        delivered_badges = determine_delivered_badges(delivered_games)

        all_badge_names = [b["name"] for b in badges] + [b["name"] for b in delivered_badges]
        print(f"[RARITY] Attempting to record {len(all_badge_names)} badges: {all_badge_names}")
        try:
            record_lookup(all_badge_names)
            print("[RARITY] record_lookup succeeded")
        except Exception as e:
            print(f"[RARITY] record_lookup FAILED: {e}")
 
        all_squares = {**result["white"], **result["black"]}
        top_square = max(all_squares, key=all_squares.get) if all_squares else None
 
        share_text = generate_share_text(
            username=username,
            total_games=result["total_games"],
            total_games_checked=total_games_checked,
            badges=badges + delivered_badges,
            top_square=top_square,
            total_delivered=delivered_result["total_delivered"],
        )
 
        result["badges"] = badges
        result["delivered"] = delivered_result
        result["delivered_badges"] = delivered_badges
        result["share_text"] = share_text
 
    PERSONAL_ANALYSIS_CACHE[cache_key] = (time.time(), result)
    return jsonify(result)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port)