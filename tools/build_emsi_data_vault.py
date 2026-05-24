#!/usr/bin/env python3
"""Build a local EMSI post data vault from crawled JSON files.

The output is intentionally analyst-friendly:
- raw JSONL/JSON copies for lossless inspection
- SQLite raw tables for simple querying
- Data Vault 2.0 style hubs, links, satellites
- flat reporting views and CSV exports
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


DEFAULT_POSTS = Path("/private/tmp/emsi_posts_all.jsonl")
DEFAULT_CHANNELS = Path("/private/tmp/emsi_channels_full.json")
DEFAULT_CRAWL_SUMMARY = Path("/private/tmp/emsi_crawl_summary.json")
DEFAULT_OUTPUT = Path("emsi_data_vault")


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def stable_hash(*parts: Any) -> str:
    text = "||".join("" if part is None else str(part) for part in parts)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def int_or_none(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def bool_int(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, (int, float)):
        return 1 if value else 0
    text = str(value).strip().lower()
    if text in {"true", "1", "yes"}:
        return 1
    if text in {"false", "0", "no"}:
        return 0
    return None


def iter_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def flatten_channels(channels: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    seen: set[int] = set()

    def add(channel: dict[str, Any], parent: dict[str, Any] | None = None) -> None:
        channel_id = int_or_none(channel.get("id") or channel.get("channelId"))
        if channel_id is None or channel_id in seen:
            return
        seen.add(channel_id)
        copied = dict(channel)
        if parent:
            copied.setdefault("parentChannelId", parent.get("id"))
            copied.setdefault("parentChannelName", parent.get("name"))
        output.append(copied)
        for key in ("subchannels", "subChannels", "subChannelList", "children"):
            for child in channel.get(key) or []:
                if isinstance(child, dict):
                    add(child, copied)

    for item in channels:
        add(item)
    return output


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA journal_mode = WAL;
        PRAGMA synchronous = NORMAL;
        PRAGMA foreign_keys = OFF;

        DROP VIEW IF EXISTS v_posts_flat;
        DROP VIEW IF EXISTS v_channel_post_counts;
        DROP VIEW IF EXISTS v_daily_posts;
        DROP VIEW IF EXISTS v_user_post_counts;
        DROP VIEW IF EXISTS v_emoji_counts;
        DROP VIEW IF EXISTS v_posts_with_mentions;
        DROP VIEW IF EXISTS v_city_posts;

        DROP TABLE IF EXISTS raw_posts;
        DROP TABLE IF EXISTS raw_channels;
        DROP TABLE IF EXISTS raw_crawl_summary;
        DROP TABLE IF EXISTS post_emojis;
        DROP TABLE IF EXISTS post_user_mentions;
        DROP TABLE IF EXISTS post_channel_mentions;
        DROP TABLE IF EXISTS post_event_mentions;

        DROP TABLE IF EXISTS hub_post;
        DROP TABLE IF EXISTS hub_user;
        DROP TABLE IF EXISTS hub_channel;
        DROP TABLE IF EXISTS hub_event;
        DROP TABLE IF EXISTS hub_emoji;

        DROP TABLE IF EXISTS link_post_author;
        DROP TABLE IF EXISTS link_post_channel;
        DROP TABLE IF EXISTS link_post_reply;
        DROP TABLE IF EXISTS link_post_user_mention;
        DROP TABLE IF EXISTS link_post_channel_mention;
        DROP TABLE IF EXISTS link_post_event_mention;
        DROP TABLE IF EXISTS link_post_emoji;

        DROP TABLE IF EXISTS sat_post_content;
        DROP TABLE IF EXISTS sat_user_profile;
        DROP TABLE IF EXISTS sat_channel_details;
        DROP TABLE IF EXISTS sat_event_details;
        DROP TABLE IF EXISTS sat_emoji_details;

        CREATE TABLE raw_posts (
            post_id INTEGER PRIMARY KEY,
            user_id INTEGER,
            username TEXT,
            user_name_color TEXT,
            picture_url TEXT,
            content TEXT,
            channel_id INTEGER,
            source_channel_id INTEGER,
            source_channel_name TEXT,
            attachment_url TEXT,
            reply_to_post_id INTEGER,
            create_date TEXT,
            update_date TEXT,
            subchannel_id INTEGER,
            subchannel_name TEXT,
            subchannel_message_count INTEGER,
            emoji_total INTEGER DEFAULT 0,
            emoji_kind_count INTEGER DEFAULT 0,
            user_mention_count INTEGER DEFAULT 0,
            channel_mention_count INTEGER DEFAULT 0,
            event_mention_count INTEGER DEFAULT 0,
            raw_json TEXT NOT NULL
        );

        CREATE TABLE raw_channels (
            channel_id INTEGER PRIMARY KEY,
            name TEXT,
            type INTEGER,
            parent_channel_id INTEGER,
            parent_channel_name TEXT,
            placeholder TEXT,
            is_read INTEGER,
            post_id INTEGER,
            is_write INTEGER,
            is_subscribe INTEGER,
            message_order_type INTEGER,
            order_id INTEGER,
            can_reply INTEGER,
            is_voice_channel INTEGER,
            is_view_only INTEGER,
            raw_json TEXT NOT NULL
        );

        CREATE TABLE raw_crawl_summary (
            key TEXT PRIMARY KEY,
            value TEXT
        );

        CREATE TABLE post_emojis (
            post_id INTEGER,
            emoji_id INTEGER,
            emoji_key TEXT,
            unified TEXT,
            url TEXT,
            count INTEGER,
            is_sent INTEGER,
            raw_json TEXT,
            PRIMARY KEY (post_id, emoji_id, emoji_key)
        );

        CREATE TABLE post_user_mentions (
            post_id INTEGER,
            user_id INTEGER,
            username TEXT,
            picture_url TEXT,
            raw_json TEXT,
            PRIMARY KEY (post_id, user_id, username)
        );

        CREATE TABLE post_channel_mentions (
            post_id INTEGER,
            channel_id INTEGER,
            name TEXT,
            parent_channel_id INTEGER,
            parent_channel_name TEXT,
            type TEXT,
            raw_json TEXT,
            PRIMARY KEY (post_id, channel_id, name)
        );

        CREATE TABLE post_event_mentions (
            post_id INTEGER,
            event_id INTEGER,
            name TEXT,
            channel_id INTEGER,
            event_date TEXT,
            city_name TEXT,
            type TEXT,
            raw_json TEXT,
            PRIMARY KEY (post_id, event_id, name)
        );

        CREATE TABLE hub_post (
            post_hk TEXT PRIMARY KEY,
            post_id INTEGER UNIQUE NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE hub_user (
            user_hk TEXT PRIMARY KEY,
            user_id INTEGER UNIQUE NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE hub_channel (
            channel_hk TEXT PRIMARY KEY,
            channel_id INTEGER UNIQUE NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE hub_event (
            event_hk TEXT PRIMARY KEY,
            event_id INTEGER UNIQUE NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE hub_emoji (
            emoji_hk TEXT PRIMARY KEY,
            emoji_id INTEGER NOT NULL,
            emoji_key TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL,
            UNIQUE (emoji_id, emoji_key)
        );

        CREATE TABLE link_post_author (
            link_hk TEXT PRIMARY KEY,
            post_hk TEXT NOT NULL,
            user_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE link_post_channel (
            link_hk TEXT PRIMARY KEY,
            post_hk TEXT NOT NULL,
            channel_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE link_post_reply (
            link_hk TEXT PRIMARY KEY,
            post_hk TEXT NOT NULL,
            parent_post_hk TEXT NOT NULL,
            parent_post_id INTEGER NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE link_post_user_mention (
            link_hk TEXT PRIMARY KEY,
            post_hk TEXT NOT NULL,
            user_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE link_post_channel_mention (
            link_hk TEXT PRIMARY KEY,
            post_hk TEXT NOT NULL,
            channel_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE link_post_event_mention (
            link_hk TEXT PRIMARY KEY,
            post_hk TEXT NOT NULL,
            event_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE link_post_emoji (
            link_hk TEXT PRIMARY KEY,
            post_hk TEXT NOT NULL,
            emoji_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            record_source TEXT NOT NULL
        );

        CREATE TABLE sat_post_content (
            post_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            hashdiff TEXT NOT NULL,
            content TEXT,
            attachment_url TEXT,
            create_date TEXT,
            update_date TEXT,
            source_channel_id INTEGER,
            source_channel_name TEXT,
            reply_to_post_id INTEGER,
            raw_json TEXT NOT NULL,
            PRIMARY KEY (post_hk, hashdiff)
        );

        CREATE TABLE sat_user_profile (
            user_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            hashdiff TEXT NOT NULL,
            username TEXT,
            user_name_color TEXT,
            picture_url TEXT,
            PRIMARY KEY (user_hk, hashdiff)
        );

        CREATE TABLE sat_channel_details (
            channel_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            hashdiff TEXT NOT NULL,
            name TEXT,
            type INTEGER,
            parent_channel_id INTEGER,
            parent_channel_name TEXT,
            placeholder TEXT,
            is_read INTEGER,
            is_write INTEGER,
            is_subscribe INTEGER,
            can_reply INTEGER,
            is_voice_channel INTEGER,
            is_view_only INTEGER,
            order_id INTEGER,
            raw_json TEXT NOT NULL,
            PRIMARY KEY (channel_hk, hashdiff)
        );

        CREATE TABLE sat_event_details (
            event_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            hashdiff TEXT NOT NULL,
            name TEXT,
            channel_id INTEGER,
            event_date TEXT,
            city_name TEXT,
            type TEXT,
            raw_json TEXT NOT NULL,
            PRIMARY KEY (event_hk, hashdiff)
        );

        CREATE TABLE sat_emoji_details (
            emoji_hk TEXT NOT NULL,
            load_dts TEXT NOT NULL,
            hashdiff TEXT NOT NULL,
            emoji_key TEXT,
            unified TEXT,
            url TEXT,
            raw_json TEXT NOT NULL,
            PRIMARY KEY (emoji_hk, hashdiff)
        );
        """
    )


def insert_channels(conn: sqlite3.Connection, channels_payload: dict[str, Any], load_dts: str) -> None:
    channels = flatten_channels(channels_payload.get("data") or [])
    for channel in channels:
        channel_id = int_or_none(channel.get("id") or channel.get("channelId"))
        if channel_id is None:
            continue
        raw = json_text(channel)
        conn.execute(
            """
            INSERT OR REPLACE INTO raw_channels VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                channel_id,
                channel.get("name"),
                int_or_none(channel.get("type")),
                int_or_none(channel.get("parentChannelId")),
                channel.get("parentChannelName"),
                channel.get("placeHolder") or channel.get("placeholder"),
                bool_int(channel.get("isRead")),
                int_or_none(channel.get("postId")),
                bool_int(channel.get("isWrite")),
                bool_int(channel.get("isSubscribe")),
                int_or_none(channel.get("messageOrderType")),
                int_or_none(channel.get("orderId")),
                bool_int(channel.get("canReply")),
                bool_int(channel.get("isVoiceChannel")),
                bool_int(channel.get("isViewOnly")),
                raw,
            ),
        )
        channel_hk = stable_hash("channel", channel_id)
        hashdiff = stable_hash(raw)
        conn.execute("INSERT OR IGNORE INTO hub_channel VALUES (?, ?, ?, ?)", (channel_hk, channel_id, load_dts, "meetingchallenge:Channel/get-active-channel"))
        conn.execute(
            """
            INSERT OR IGNORE INTO sat_channel_details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                channel_hk,
                load_dts,
                hashdiff,
                channel.get("name"),
                int_or_none(channel.get("type")),
                int_or_none(channel.get("parentChannelId")),
                channel.get("parentChannelName"),
                channel.get("placeHolder") or channel.get("placeholder"),
                bool_int(channel.get("isRead")),
                bool_int(channel.get("isWrite")),
                bool_int(channel.get("isSubscribe")),
                bool_int(channel.get("canReply")),
                bool_int(channel.get("isVoiceChannel")),
                bool_int(channel.get("isViewOnly")),
                int_or_none(channel.get("orderId")),
                raw,
            ),
        )


def insert_post(conn: sqlite3.Connection, post: dict[str, Any], load_dts: str) -> None:
    post_id = int_or_none(post.get("id"))
    if post_id is None:
        return
    user_id = int_or_none(post.get("userId"))
    channel_id = int_or_none(post.get("channelId"))
    source_channel_id = int_or_none(post.get("_sourceChannelId")) or channel_id
    reply_to_post_id = int_or_none(post.get("replyTo"))
    sub_info = post.get("subChannelInfo") or {}
    emojis = post.get("emojiList") or []
    user_mentions = post.get("mentionList") or []
    channel_mentions = post.get("channelMentionList") or []
    event_mentions = post.get("eventMentionList") or []
    emoji_total = sum(int_or_none(item.get("count")) or 0 for item in emojis if isinstance(item, dict))
    raw = json_text(post)

    conn.execute(
        """
        INSERT OR REPLACE INTO raw_posts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            post_id,
            user_id,
            post.get("userName"),
            post.get("userNameColor"),
            post.get("pictureUrl"),
            post.get("content"),
            channel_id,
            source_channel_id,
            post.get("_sourceChannelName"),
            post.get("attachmentUrl"),
            reply_to_post_id,
            post.get("createDate"),
            post.get("updateDate"),
            int_or_none(sub_info.get("id")),
            sub_info.get("name"),
            int_or_none(sub_info.get("messageCount")),
            emoji_total,
            len(emojis),
            len(user_mentions),
            len(channel_mentions),
            len(event_mentions),
            raw,
        ),
    )

    post_hk = stable_hash("post", post_id)
    conn.execute("INSERT OR IGNORE INTO hub_post VALUES (?, ?, ?, ?)", (post_hk, post_id, load_dts, "meetingchallenge:Post/get-posts-v2"))
    conn.execute(
        """
        INSERT OR IGNORE INTO sat_post_content VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            post_hk,
            load_dts,
            stable_hash(post.get("content"), post.get("attachmentUrl"), post.get("createDate"), post.get("updateDate"), raw),
            post.get("content"),
            post.get("attachmentUrl"),
            post.get("createDate"),
            post.get("updateDate"),
            source_channel_id,
            post.get("_sourceChannelName"),
            reply_to_post_id,
            raw,
        ),
    )

    if user_id is not None:
        user_hk = stable_hash("user", user_id)
        conn.execute("INSERT OR IGNORE INTO hub_user VALUES (?, ?, ?, ?)", (user_hk, user_id, load_dts, "meetingchallenge:Post/get-posts-v2"))
        conn.execute(
            "INSERT OR IGNORE INTO sat_user_profile VALUES (?, ?, ?, ?, ?, ?)",
            (
                user_hk,
                load_dts,
                stable_hash(post.get("userName"), post.get("userNameColor"), post.get("pictureUrl")),
                post.get("userName"),
                post.get("userNameColor"),
                post.get("pictureUrl"),
            ),
        )
        conn.execute(
            "INSERT OR IGNORE INTO link_post_author VALUES (?, ?, ?, ?, ?)",
            (stable_hash("post_author", post_id, user_id), post_hk, user_hk, load_dts, "meetingchallenge:Post/get-posts-v2"),
        )

    if source_channel_id is not None:
        channel_hk = stable_hash("channel", source_channel_id)
        conn.execute("INSERT OR IGNORE INTO hub_channel VALUES (?, ?, ?, ?)", (channel_hk, source_channel_id, load_dts, "meetingchallenge:Post/get-posts-v2"))
        conn.execute(
            "INSERT OR IGNORE INTO link_post_channel VALUES (?, ?, ?, ?, ?)",
            (stable_hash("post_channel", post_id, source_channel_id), post_hk, channel_hk, load_dts, "meetingchallenge:Post/get-posts-v2"),
        )

    if reply_to_post_id is not None:
        parent_hk = stable_hash("post", reply_to_post_id)
        conn.execute("INSERT OR IGNORE INTO hub_post VALUES (?, ?, ?, ?)", (parent_hk, reply_to_post_id, load_dts, "meetingchallenge:Post/get-posts-v2:reply_to"))
        conn.execute(
            "INSERT OR IGNORE INTO link_post_reply VALUES (?, ?, ?, ?, ?, ?)",
            (stable_hash("post_reply", post_id, reply_to_post_id), post_hk, parent_hk, reply_to_post_id, load_dts, "meetingchallenge:Post/get-posts-v2"),
        )

    for emoji in emojis:
        if not isinstance(emoji, dict):
            continue
        emoji_id = int_or_none(emoji.get("id")) or 0
        emoji_key = str(emoji.get("key") or "")
        emoji_hk = stable_hash("emoji", emoji_id, emoji_key)
        emoji_raw = json_text(emoji)
        conn.execute("INSERT OR IGNORE INTO hub_emoji VALUES (?, ?, ?, ?, ?)", (emoji_hk, emoji_id, emoji_key, load_dts, "meetingchallenge:Post/get-posts-v2"))
        conn.execute(
            "INSERT OR IGNORE INTO sat_emoji_details VALUES (?, ?, ?, ?, ?, ?, ?)",
            (emoji_hk, load_dts, stable_hash(emoji_raw), emoji_key, emoji.get("unified"), emoji.get("url"), emoji_raw),
        )
        conn.execute(
            "INSERT OR REPLACE INTO post_emojis VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (post_id, emoji_id, emoji_key, emoji.get("unified"), emoji.get("url"), int_or_none(emoji.get("count")), bool_int(emoji.get("isSent")), emoji_raw),
        )
        conn.execute(
            "INSERT OR IGNORE INTO link_post_emoji VALUES (?, ?, ?, ?, ?)",
            (stable_hash("post_emoji", post_id, emoji_id, emoji_key), post_hk, emoji_hk, load_dts, "meetingchallenge:Post/get-posts-v2"),
        )

    for mention in user_mentions:
        if not isinstance(mention, dict):
            continue
        mentioned_user_id = int_or_none(mention.get("id") or mention.get("userId"))
        if mentioned_user_id is None:
            continue
        mention_raw = json_text(mention)
        mentioned_user_hk = stable_hash("user", mentioned_user_id)
        conn.execute("INSERT OR IGNORE INTO hub_user VALUES (?, ?, ?, ?)", (mentioned_user_hk, mentioned_user_id, load_dts, "meetingchallenge:Post/mentionList"))
        conn.execute(
            "INSERT OR IGNORE INTO sat_user_profile VALUES (?, ?, ?, ?, ?, ?)",
            (mentioned_user_hk, load_dts, stable_hash(mention.get("username"), "", mention.get("pictureUrl")), mention.get("username"), "", mention.get("pictureUrl")),
        )
        conn.execute(
            "INSERT OR REPLACE INTO post_user_mentions VALUES (?, ?, ?, ?, ?)",
            (post_id, mentioned_user_id, mention.get("username"), mention.get("pictureUrl"), mention_raw),
        )
        conn.execute(
            "INSERT OR IGNORE INTO link_post_user_mention VALUES (?, ?, ?, ?, ?)",
            (stable_hash("post_user_mention", post_id, mentioned_user_id), post_hk, mentioned_user_hk, load_dts, "meetingchallenge:Post/mentionList"),
        )

    for mention in channel_mentions:
        if not isinstance(mention, dict):
            continue
        mentioned_channel_id = int_or_none(mention.get("id") or mention.get("channelId"))
        if mentioned_channel_id is None:
            continue
        mention_raw = json_text(mention)
        mentioned_channel_hk = stable_hash("channel", mentioned_channel_id)
        conn.execute("INSERT OR IGNORE INTO hub_channel VALUES (?, ?, ?, ?)", (mentioned_channel_hk, mentioned_channel_id, load_dts, "meetingchallenge:Post/channelMentionList"))
        conn.execute(
            "INSERT OR IGNORE INTO sat_channel_details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                mentioned_channel_hk,
                load_dts,
                stable_hash(mention_raw),
                mention.get("name"),
                None,
                int_or_none(mention.get("parentChannelId")),
                mention.get("parentChannelName"),
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                mention_raw,
            ),
        )
        conn.execute(
            "INSERT OR REPLACE INTO post_channel_mentions VALUES (?, ?, ?, ?, ?, ?, ?)",
            (post_id, mentioned_channel_id, mention.get("name"), int_or_none(mention.get("parentChannelId")), mention.get("parentChannelName"), mention.get("type"), mention_raw),
        )
        conn.execute(
            "INSERT OR IGNORE INTO link_post_channel_mention VALUES (?, ?, ?, ?, ?)",
            (stable_hash("post_channel_mention", post_id, mentioned_channel_id), post_hk, mentioned_channel_hk, load_dts, "meetingchallenge:Post/channelMentionList"),
        )

    for mention in event_mentions:
        if not isinstance(mention, dict):
            continue
        event_id = int_or_none(mention.get("id") or mention.get("eventId"))
        if event_id is None:
            continue
        mention_raw = json_text(mention)
        event_hk = stable_hash("event", event_id)
        conn.execute("INSERT OR IGNORE INTO hub_event VALUES (?, ?, ?, ?)", (event_hk, event_id, load_dts, "meetingchallenge:Post/eventMentionList"))
        conn.execute(
            "INSERT OR IGNORE INTO sat_event_details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                event_hk,
                load_dts,
                stable_hash(mention_raw),
                mention.get("name"),
                int_or_none(mention.get("channelId")),
                mention.get("eventDate"),
                mention.get("cityName"),
                mention.get("type"),
                mention_raw,
            ),
        )
        conn.execute(
            "INSERT OR REPLACE INTO post_event_mentions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (post_id, event_id, mention.get("name"), int_or_none(mention.get("channelId")), mention.get("eventDate"), mention.get("cityName"), mention.get("type"), mention_raw),
        )
        conn.execute(
            "INSERT OR IGNORE INTO link_post_event_mention VALUES (?, ?, ?, ?, ?)",
            (stable_hash("post_event_mention", post_id, event_id), post_hk, event_hk, load_dts, "meetingchallenge:Post/eventMentionList"),
        )


def create_indexes_and_views(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_raw_posts_create_date ON raw_posts(create_date);
        CREATE INDEX IF NOT EXISTS idx_raw_posts_channel ON raw_posts(source_channel_id, create_date);
        CREATE INDEX IF NOT EXISTS idx_raw_posts_user ON raw_posts(user_id, create_date);
        CREATE INDEX IF NOT EXISTS idx_raw_posts_reply ON raw_posts(reply_to_post_id);
        CREATE INDEX IF NOT EXISTS idx_post_emojis_emoji ON post_emojis(emoji_key, emoji_id);
        CREATE INDEX IF NOT EXISTS idx_mentions_user ON post_user_mentions(user_id);
        CREATE INDEX IF NOT EXISTS idx_event_mentions_event ON post_event_mentions(event_id);

        CREATE VIEW v_posts_flat AS
        SELECT
            post_id,
            create_date,
            substr(create_date, 1, 10) AS create_day,
            user_id,
            username,
            channel_id,
            source_channel_id AS channel_id_read_from,
            source_channel_name AS channel_name,
            reply_to_post_id,
            content,
            attachment_url,
            emoji_total,
            emoji_kind_count,
            user_mention_count,
            channel_mention_count,
            event_mention_count
        FROM raw_posts;

        CREATE VIEW v_channel_post_counts AS
        SELECT
            source_channel_id AS channel_id,
            source_channel_name AS channel_name,
            COUNT(*) AS post_count,
            COUNT(DISTINCT user_id) AS unique_users,
            MIN(create_date) AS first_post_at,
            MAX(create_date) AS last_post_at,
            SUM(CASE WHEN attachment_url IS NOT NULL AND attachment_url <> '' THEN 1 ELSE 0 END) AS attachment_posts,
            SUM(emoji_total) AS emoji_total
        FROM raw_posts
        GROUP BY source_channel_id, source_channel_name
        ORDER BY post_count DESC;

        CREATE VIEW v_daily_posts AS
        SELECT
            substr(create_date, 1, 10) AS post_day,
            COUNT(*) AS post_count,
            COUNT(DISTINCT user_id) AS unique_users,
            COUNT(DISTINCT source_channel_id) AS active_channels,
            SUM(emoji_total) AS emoji_total
        FROM raw_posts
        GROUP BY substr(create_date, 1, 10)
        ORDER BY post_day;

        CREATE VIEW v_user_post_counts AS
        SELECT
            user_id,
            username,
            COUNT(*) AS post_count,
            COUNT(DISTINCT source_channel_id) AS channels_used,
            MIN(create_date) AS first_post_at,
            MAX(create_date) AS last_post_at,
            SUM(emoji_total) AS emoji_total
        FROM raw_posts
        WHERE user_id IS NOT NULL
        GROUP BY user_id, username
        ORDER BY post_count DESC;

        CREATE VIEW v_emoji_counts AS
        SELECT
            emoji_id,
            emoji_key,
            unified,
            url,
            COUNT(DISTINCT post_id) AS posts_with_emoji,
            SUM(COALESCE(count, 0)) AS reaction_count
        FROM post_emojis
        GROUP BY emoji_id, emoji_key, unified, url
        ORDER BY reaction_count DESC;

        CREATE VIEW v_posts_with_mentions AS
        SELECT
            p.post_id,
            p.create_date,
            p.username,
            p.source_channel_name AS channel_name,
            p.content,
            GROUP_CONCAT(DISTINCT pum.username) AS mentioned_users,
            GROUP_CONCAT(DISTINCT pcm.name) AS mentioned_channels,
            GROUP_CONCAT(DISTINCT pem.name) AS mentioned_events
        FROM raw_posts p
        LEFT JOIN post_user_mentions pum ON pum.post_id = p.post_id
        LEFT JOIN post_channel_mentions pcm ON pcm.post_id = p.post_id
        LEFT JOIN post_event_mentions pem ON pem.post_id = p.post_id
        GROUP BY p.post_id;

        CREATE VIEW v_city_posts AS
        SELECT
            CASE
                WHEN source_channel_name LIKE '%İstanbul%' OR source_channel_name LIKE '%Istanbul%' THEN 'İstanbul'
                WHEN source_channel_name LIKE '%İzmir%' OR source_channel_name LIKE '%Izmir%' THEN 'İzmir'
                WHEN source_channel_name LIKE '%Ankara%' THEN 'Ankara'
                WHEN source_channel_name LIKE '%Kocaeli%' THEN 'Kocaeli'
                WHEN source_channel_name LIKE '%Antalya%' THEN 'Antalya'
                WHEN source_channel_name LIKE '%Diğer Şehir%' THEN 'Diğer Şehirler'
                ELSE 'Genel / şehir dışı'
            END AS city_bucket,
            COUNT(*) AS post_count,
            COUNT(DISTINCT user_id) AS unique_users,
            MIN(create_date) AS first_post_at,
            MAX(create_date) AS last_post_at
        FROM raw_posts
        GROUP BY city_bucket
        ORDER BY post_count DESC;
        """
    )


def export_query(conn: sqlite3.Connection, query: str, path: Path) -> None:
    cursor = conn.execute(query)
    rows = cursor.fetchall()
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([description[0] for description in cursor.description])
        writer.writerows(rows)


def write_readme(output_dir: Path, stats: dict[str, Any]) -> None:
    readme = output_dir / "README.md"
    template_path = Path(__file__).with_name("emsi_data_vault_README_TEMPLATE.md")
    if template_path.exists():
        template = template_path.read_text(encoding="utf-8")
        readme.write_text(template.format(**stats), encoding="utf-8")
        return

    readme.write_text(
        "\n".join(
            [
                "# EMSI Data Vault",
                "",
                "SQLite vault, raw JSONL files, and CSV exports for the crawled EMSI posts.",
                "",
                f"- Posts: {stats.get('posts')}",
                f"- Channels: {stats.get('channels')}",
                f"- Users: {stats.get('users')}",
                f"- Events mentioned: {stats.get('events')}",
                f"- Emojis: {stats.get('emojis')}",
                f"- Built at: {stats.get('built_at')}",
                "",
                "Open with:",
                "",
                "```sh",
                "sqlite3 emsi_posts_vault.sqlite",
                "```",
                "",
            ]
        ),
        encoding="utf-8",
    )


def build(args: argparse.Namespace) -> None:
    output_dir = args.output.resolve()
    raw_dir = output_dir / "raw"
    exports_dir = output_dir / "exports"
    raw_dir.mkdir(parents=True, exist_ok=True)
    exports_dir.mkdir(parents=True, exist_ok=True)

    sqlite_path = output_dir / "emsi_posts_vault.sqlite"
    if sqlite_path.exists():
        sqlite_path.unlink()

    shutil.copy2(args.posts, raw_dir / "emsi_posts_all.jsonl")
    shutil.copy2(args.channels, raw_dir / "emsi_channels_full.json")
    if args.crawl_summary.exists():
        shutil.copy2(args.crawl_summary, raw_dir / "emsi_crawl_summary.json")
    with args.posts.open("rb") as src, gzip.open(raw_dir / "emsi_posts_all.jsonl.gz", "wb", compresslevel=6) as dst:
        shutil.copyfileobj(src, dst)

    load_dts = now_utc()
    channels_payload = json.loads(args.channels.read_text(encoding="utf-8"))
    crawl_summary = json.loads(args.crawl_summary.read_text(encoding="utf-8")) if args.crawl_summary.exists() else {}

    conn = sqlite3.connect(sqlite_path)
    try:
        create_schema(conn)
        insert_channels(conn, channels_payload, load_dts)
        for key, value in crawl_summary.items():
            conn.execute("INSERT OR REPLACE INTO raw_crawl_summary VALUES (?, ?)", (key, json_text(value)))

        count = 0
        with conn:
            for post in iter_jsonl(args.posts):
                insert_post(conn, post, load_dts)
                count += 1
                if count % 10000 == 0:
                    conn.commit()
                    print(f"inserted_posts={count}", flush=True)

        create_indexes_and_views(conn)
        conn.execute("VACUUM")

        export_query(conn, "SELECT * FROM v_posts_flat ORDER BY create_date DESC", exports_dir / "posts_flat.csv")
        export_query(conn, "SELECT * FROM v_channel_post_counts", exports_dir / "channel_post_counts.csv")
        export_query(conn, "SELECT * FROM v_city_posts", exports_dir / "city_post_counts.csv")
        export_query(conn, "SELECT * FROM v_daily_posts", exports_dir / "daily_posts.csv")
        export_query(conn, "SELECT * FROM v_emoji_counts LIMIT 500", exports_dir / "emoji_counts_top500.csv")

        stats = {
            "posts": conn.execute("SELECT COUNT(*) FROM raw_posts").fetchone()[0],
            "channels": conn.execute("SELECT COUNT(*) FROM raw_channels").fetchone()[0],
            "users": conn.execute("SELECT COUNT(*) FROM hub_user").fetchone()[0],
            "events": conn.execute("SELECT COUNT(*) FROM hub_event").fetchone()[0],
            "emojis": conn.execute("SELECT COUNT(*) FROM hub_emoji").fetchone()[0],
            "built_at": load_dts,
        }
        (output_dir / "manifest.json").write_text(json_text(stats) + "\n", encoding="utf-8")
        write_readme(output_dir, stats)
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--posts", type=Path, default=DEFAULT_POSTS)
    parser.add_argument("--channels", type=Path, default=DEFAULT_CHANNELS)
    parser.add_argument("--crawl-summary", type=Path, default=DEFAULT_CRAWL_SUMMARY)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build(args)


if __name__ == "__main__":
    main()
