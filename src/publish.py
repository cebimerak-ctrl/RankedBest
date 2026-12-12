import json, os, pathlib, time, requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

OUT = pathlib.Path("output")
meta = json.loads((OUT / "meta.json").read_text())
VIDEO = OUT / "short.mp4"


def upload_youtube():
    creds = Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
    )
    yt = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {"title": meta["title"], "description": meta["description"],
                    "tags": meta["tags"], "categoryId": "24"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(VIDEO), resumable=True))
    res = None
    while res is None:
        _, res = req.next_chunk()
    print("YouTube:", res["id"])


def upload_instagram():
    """Reels via Graph API. Needs a public video URL; the workflow creates it
    as a GitHub Release asset and passes it in PUBLIC_VIDEO_URL."""
    token = os.environ["IG_ACCESS_TOKEN"]
    uid = os.environ["IG_USER_ID"]
    video_url = os.environ["PUBLIC_VIDEO_URL"]
    base = "https://graph.facebook.com/v21.0"
    c = requests.post(f"{base}/{uid}/media", data={
        "media_type": "REELS", "video_url": video_url,
        "caption": meta["description"], "access_token": token}).json()
    cid = c["id"]
    while requests.get(f"{base}/{cid}", params={"fields": "status_code",
                       "access_token": token}).json().get("status_code") != "FINISHED":
        time.sleep(10)
    pub = requests.post(f"{base}/{uid}/media_publish",
                        data={"creation_id": cid, "access_token": token}).json()
    print("Instagram:", pub)


def upload_tiktok():
    """Content Posting API (FILE_UPLOAD). Requires an approved TikTok developer app."""
    token = os.environ["TT_ACCESS_TOKEN"]
    size = VIDEO.stat().st_size
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"}
    init = requests.post("https://open.tiktokapis.com/v2/post/publish/video/init/", headers=h, json={
        "post_info": {"title": meta["title"][:150], "privacy_level": "SELF_ONLY"},
        "source_info": {"source": "FILE_UPLOAD", "video_size": size,
                        "chunk_size": size, "total_chunk_count": 1}}).json()
    url = init["data"]["upload_url"]
    requests.put(url, data=VIDEO.read_bytes(), headers={
        "Content-Range": f"bytes 0-{size-1}/{size}",
        "Content-Type": "video/mp4"})
    print("TikTok init:", init["data"]["publish_id"])


if __name__ == "__main__":
    for name, fn in [("youtube", upload_youtube), ("instagram", upload_instagram),
                     ("tiktok", upload_tiktok)]:
        if os.environ.get(f"ENABLE_{name.upper()}") == "1":
            fn()
