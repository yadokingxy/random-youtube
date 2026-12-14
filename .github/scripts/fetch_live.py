"""Print the IDs of playlist videos that are live right now, one per line.

Uses the official YouTube Data API v3 (needs YOUTUBE_API_KEY and PLAYLIST_ID
env vars). Costs ~1 quota unit per 50 videos, twice, out of 10,000/day.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.googleapis.com/youtube/v3/"
KEY = os.environ.get("YOUTUBE_API_KEY", "").strip()
PLAYLIST_ID = os.environ["PLAYLIST_ID"]

if not KEY:
    sys.exit("YOUTUBE_API_KEY secret is missing or empty.")


def get(endpoint, **params):
    url = API + endpoint + "?" + urllib.parse.urlencode({**params, "key": KEY})
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"YouTube API error {e.code} on {endpoint}: {e.read().decode()[:500]}")


# 1. Every video ID in the playlist.
video_ids, token = [], None
while True:
    params = {"part": "contentDetails", "playlistId": PLAYLIST_ID, "maxResults": 50}
    if token:
        params["pageToken"] = token
    page = get("playlistItems", **params)
    video_ids += [i["contentDetails"]["videoId"] for i in page.get("items", [])]
    token = page.get("nextPageToken")
    if not token:
        break
print(f"Playlist videos: {len(video_ids)}", file=sys.stderr)

# 2. Which of them are live right now (private/deleted ones simply aren't returned).
live = []
for i in range(0, len(video_ids), 50):
    batch = get("videos", part="snippet", id=",".join(video_ids[i:i + 50]), maxResults=50)
    live += [v["id"] for v in batch.get("items", [])
             if v["snippet"].get("liveBroadcastContent") == "live"]

for vid in dict.fromkeys(live):  # dedupe, keep order
    print(vid)
