#!/usr/bin/env -S uv run --script

# XXX: AI SLOP BELOW!

import argparse
import json
import os
import re
import sys
from collections.abc import Sequence
from typing import Any, Protocol, TypedDict
from urllib.parse import urlparse

import spotipy
from spotipy.oauth2 import SpotifyOAuth

PLAYLIST_ID_PATTERN = re.compile(r"^[A-Za-z0-9]{22}$")
SPOTIFY_ENV_VARS = (
    "SPOTIPY_CLIENT_ID",
    "SPOTIPY_CLIENT_SECRET",
    "SPOTIPY_REDIRECT_URI",
)


class PlaylistInputError(ValueError): ...


def normalize_playlist_id(playlist: str) -> str:
    value = playlist.strip()

    if PLAYLIST_ID_PATTERN.fullmatch(value):
        return value

    uri_parts = value.split(":")
    if len(uri_parts) == 3 and uri_parts[:2] == ["spotify", "playlist"]:
        playlist_id = uri_parts[2]
        if PLAYLIST_ID_PATTERN.fullmatch(playlist_id):
            return playlist_id

    parsed = urlparse(value)
    if parsed.scheme in {"http", "https"} and parsed.hostname in {
        "open.spotify.com",
        "www.open.spotify.com",
    }:
        path_parts = [part for part in parsed.path.split("/") if part]
        if len(path_parts) == 2 and path_parts[0] == "playlist":
            playlist_id = path_parts[1]
            if PLAYLIST_ID_PATTERN.fullmatch(playlist_id):
                return playlist_id

    raise PlaylistInputError(
        "playlist must be a Spotify playlist URL, URI, or 22-character ID"
    )


class SpotifyClient(Protocol):
    def playlist_items(
        self,
        playlist_id: str,
        *,
        limit: int,
        additional_types: tuple[str, ...],
    ) -> dict[str, Any]: ...

    def next(self, result: dict[str, Any]) -> dict[str, Any] | None: ...


class Album(TypedDict):
    id: str
    name: str
    artists: list[str]


def get_unique_albums(
    playlist_id: str,
    spotify: SpotifyClient,
) -> list[Album]:
    albums: list[Album] = []
    seen_album_ids: set[str] = set()

    page = spotify.playlist_items(
        playlist_id,
        limit=50,
        additional_types=("track", "episode"),
    )

    while page is not None:
        items = page.get("items", [])
        if not isinstance(items, list):
            items = []

        for entry in items:
            if not isinstance(entry, dict):
                continue

            # Spotify currently uses "track". Accept "item" as a defensive
            # fallback for responses that use the newer generic item wording.
            track = entry.get("track") or entry.get("item")
            if not isinstance(track, dict) or track.get("type") not in (None, "track"):
                continue

            album = track.get("album")
            if not isinstance(album, dict):
                continue

            album_id = album.get("id")
            album_name = album.get("name")
            if (
                not isinstance(album_id, str)
                or not album_id
                or not isinstance(album_name, str)
                or not album_name
                or album_id in seen_album_ids
            ):
                continue

            artist_names: list[str] = []
            artist_items = album.get("artists", [])
            if isinstance(artist_items, list):
                for artist in artist_items:
                    if not isinstance(artist, dict):
                        continue
                    artist_name = artist.get("name")
                    if (
                        isinstance(artist_name, str)
                        and artist_name
                        and artist_name not in artist_names
                    ):
                        artist_names.append(artist_name)

            seen_album_ids.add(album_id)
            albums.append({"id": album_id, "name": album_name, "artists": artist_names})

        if not page.get("next"):
            break
        page = spotify.next(page)

    return albums


class ConfigurationError(RuntimeError): ...


def create_spotify_client() -> SpotifyClient:
    missing = [name for name in SPOTIFY_ENV_VARS if not os.environ.get(name)]
    if missing:
        raise ConfigurationError(
            "missing required environment variable(s): " + ", ".join(missing)
        )

    auth_manager = SpotifyOAuth(
        client_id=os.environ["SPOTIPY_CLIENT_ID"],
        client_secret=os.environ["SPOTIPY_CLIENT_SECRET"],
        redirect_uri=os.environ["SPOTIPY_REDIRECT_URI"],
        scope="playlist-read-private",
        cache_path=".cache-spotify",
    )

    return spotipy.Spotify(auth_manager=auth_manager)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Return the unique albums represented in a Spotify playlist."
    )
    parser.add_argument(
        "playlist",
        help="Spotify playlist URL, URI, or 22-character playlist ID",
    )

    args = parser.parse_args(argv)

    try:
        playlist_id = normalize_playlist_id(args.playlist)
        spotify = create_spotify_client()
        albums = get_unique_albums(playlist_id, spotify)
    except (PlaylistInputError, ConfigurationError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Spotify request failed: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(albums, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
