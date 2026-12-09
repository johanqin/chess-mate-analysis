# Chess Mate Square Analyzer

**Live app: [chess-mate-analysis.onrender.com](https://chess-mate-analysis.onrender.com/)** (free hosting, so the first load may take a few seconds to wake up)

![Preview of the checkmate heatmap](src/static/preview.png)

## Live Post
[I Built a Chess Checkmate Heatmap — Here's What 1.5 Million Games Revealed](https://lichess.org/@/TheMarginalEye/blog/i-built-a-chess-checkmate-heatmap-heres-what-15-million-games-revealed/BO7ljc6r)

A full data pipeline analyzing 1.5 million Lichess checkmate games across 92 named openings to map where kings get mated — broken down by opening choice, rating level, and time control. The database also tracks mating piece, used in the blog post's analysis of which piece delivers the final blow. Includes an interactive heatmap with rating and time control filters, plus a personal lookup that analyzes your own **Lichess or Chess.com** checkmate history.

## What it does
- Parses PGN/ZST files from the Lichess open database
- Stores checkmate games in a SQLite database
- Analyzes mate square frequency by opening, rating band, and time control
- Applies a minimum sample-size threshold so sparse combinations show "not enough data" instead of a misleading heatmap
- Generates heatmap visualizations
- Fetches and analyzes a player's own checkmate history from **Lichess or Chess.com**, both where you were mated and where you delivered mate
- Awards badges based on your personal mate patterns, with anonymous rarity tracking

## Key findings
- The castled square (g1/g8) is the most common mate square across every opening and skill level
- 1.e4 produces 2.5x more checkmates than 1.d4, ending ~4-6 moves earlier
- Queens deliver ~65% of all checkmates regardless of opening family
- In 1.d4, White's queen delivers mate 41.5% of the time at beginner level vs Black's 25% — a gap that nearly vanishes at expert level (33.5% vs 33.2%)
- Opening choice predicts your danger zone. Knowing your opening's heatmap is preparation most players never do.
- Some "prepared" openings — the London System, Catalan, Budapest Defense — have almost no recorded checkmates at beginner level (800-1200), despite being common overall. Cause unconfirmed.

## Personal Lookup (Lichess and Chess.com)
Pick a platform, enter any public username, and the app shows a heatmap of that account's own checkmate history.

| | Lichess | Chess.com |
|---|---|---|
| Source | Lichess games API | Chess.com Published-Data API (monthly archives) |
| Games checked | Most recent 500 | Games from the 6 most recent months |
| Authentication | None | None (sends a descriptive User-Agent, as Chess.com requests) |

Both platforms are parsed into the same format, so the heatmap, delivered-mate view and badges work identically for either one. Results are cached in memory for 30 minutes so repeat lookups don't hit the platform APIs again.

## Setup
Requires Python 3.9+.

```bash
git clone https://github.com/johanqin/chess-mate-analysis.git
cd chess-mate-analysis

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

python3 src/app.py
```

Then open http://localhost:5001 (set the `PORT` environment variable to change it).

Run the app **from the repository root**, since it loads `src/static/mate_data.json` by relative path. The pre-computed opening data is already included in the repo, so you do not need to download anything to try the heatmap and the personal lookup.

**Optional: badge rarity tracking.** Set `DATABASE_URL` to a Postgres connection string to record anonymous badge counts. Without it, everything else still works; the app logs a warning and skips rarity tracking.

**Optional: rebuild the opening dataset yourself.** Download a monthly `.pgn.zst` file from the [Lichess open database](https://database.lichess.org), then:

```bash
python3 src/main.py data/your_file.pgn.zst   # parse checkmate games into SQLite (optional second argument: game limit)
python3 src/export_data.py                   # aggregate into src/static/mate_data.json
python3 src/app.py
```

## How it works
**Opening heatmaps (pre-computed).** A parser streams a Lichess monthly dump, keeps only games that ended in checkmate, and records the opening, rating band, time control, mating piece and the square the king was mated on. An export step aggregates those rows into a single JSON file. Combinations with too few games are flagged as "not enough data" rather than drawn.

**Personal lookup (live).**
1. You enter a username and choose Lichess or Chess.com.
2. The server fetches your recent games from that platform's public API.
3. Each game is parsed with the same checkmate parser used for the big dataset. Games you lost by checkmate go in one bucket, games where you delivered mate in another.
4. Mate squares are counted and shown on a board heatmap, and badges are awarded from your patterns.
5. The result is cached for 30 minutes.

## How I built it
Built with AI coding tools; I designed the analysis, checked results against the raw data, and wrote the findings.

- **Python and Flask** for the web app and JSON API
- **python-chess** to read PGN, replay games and detect the mate square, mating piece, material difference, en passant, castling side and underpromoted mates
- **SQLite** to store the 1.5M parsed checkmate games locally, with **zstandard** to stream compressed Lichess dumps without unpacking them
- **Vanilla JavaScript and HTML** for the interactive board, filters and platform toggle
- **Postgres** (via `psycopg2`) for anonymous badge rarity counts
- **Render** for hosting, with Open Graph tags for link previews and Cloudflare Web Analytics

A few design choices worth knowing about:
- Opening data is pre-computed into a static JSON file, so the common case is instant and needs no database in production.
- Personal lookups read the platform APIs directly, so the app never stores a player's games.
- Minimum sample sizes guard against heatmaps that look meaningful but are only a handful of games.

## Data source
[Lichess open database](https://database.lichess.org) and the public Lichess and Chess.com APIs.
