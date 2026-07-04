import os
import psycopg2

DATABASE_URL = os.environ.get("DATABASE_URL")

def get_connection():
    return psycopg2.connect(DATABASE_URL)

def record_lookup(fired_badge_names):
    """
    Increments the total lookup count once, and increments the fire count
    for each badge name that fired during this lookup.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO lookup_stats (id, total_lookups)
        VALUES (1, 1)
        ON CONFLICT (id) DO UPDATE SET total_lookups = lookup_stats.total_lookups + 1
    """)

    for badge_name in fired_badge_names:
        cursor.execute("""
            INSERT INTO badge_stats (badge_name, times_fired)
            VALUES (%s, 1)
            ON CONFLICT (badge_name) DO UPDATE SET times_fired = badge_stats.times_fired + 1
        """, (badge_name,))

    conn.commit()
    cursor.close()
    conn.close()


def get_badge_rarity(badge_name):
    """
    Returns the percentage of all lookups that have earned this badge,
    or None if there's not enough data yet to be meaningful.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT total_lookups FROM lookup_stats WHERE id = 1")
    row = cursor.fetchone()
    total_lookups = row[0] if row else 0

    if total_lookups < 20:  # not enough data yet to show a meaningful percentage
        cursor.close()
        conn.close()
        return None

    cursor.execute("SELECT times_fired FROM badge_stats WHERE badge_name = %s", (badge_name,))
    row = cursor.fetchone()
    times_fired = row[0] if row else 0

    cursor.close()
    conn.close()

    return round(times_fired / total_lookups * 100, 1)