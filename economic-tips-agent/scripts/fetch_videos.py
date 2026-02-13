"""
fetch_videos.py - YouTube 채널에서 최근 24시간 이내 영상 목록을 가져오는 스크립트

YouTube RSS 피드를 사용하여 각 채널의 최신 영상을 조회하고,
설정된 시간 범위(기본 24시간) 내의 영상만 필터링합니다.
"""

import json
import sys
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser
import httpx
from dateutil import parser as dateutil_parser


def get_project_root():
    """프로젝트 루트 디렉토리 반환"""
    return Path(__file__).parent.parent.resolve()


def load_channels():
    """channels.json에서 채널 목록 로드"""
    config_path = get_project_root() / "config" / "channels.json"
    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["channels"]


def load_settings():
    """settings.json에서 설정 로드"""
    config_path = get_project_root() / "config" / "settings.json"
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def fetch_recent_videos(channel: dict, max_age_hours: int = 24) -> list:
    """
    YouTube RSS 피드에서 특정 채널의 최근 영상을 가져옵니다.
    """
    cutoff_time = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
    recent_videos = []

    print(f"  📡 [{channel['name']}] RSS 피드 조회 중...")

    # 채널 페이지에서 channel_id를 가져와서 RSS 구성
    feed_url = None
    try:
        response = httpx.get(
            f"https://www.youtube.com/{channel['handle']}",
            follow_redirects=True,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )

        channel_id = None
        text = response.text

        match = re.search(r'"channelId"\s*:\s*"(UC[a-zA-Z0-9_-]+)"', text)
        if match:
            channel_id = match.group(1)

        if not channel_id:
            match = re.search(r'"externalId"\s*:\s*"(UC[a-zA-Z0-9_-]+)"', text)
            if match:
                channel_id = match.group(1)

        if channel_id:
            feed_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
            print(f"  ✅ 채널 ID 발견: {channel_id}")
        else:
            print(f"  ⚠️  채널 ID를 찾을 수 없습니다.")
            return []

    except Exception as e:
        print(f"  ⚠️  채널 페이지 접근 실패: {e}")
        return []

    # RSS 피드 파싱
    try:
        feed = feedparser.parse(feed_url)

        if not feed.entries:
            print(f"  ⚠️  [{channel['name']}] 피드에 영상이 없습니다.")
            return []

        for entry in feed.entries:
            published_str = entry.get("published", "")
            if not published_str:
                continue

            published_date = dateutil_parser.parse(published_str)
            if published_date.tzinfo is None:
                published_date = published_date.replace(tzinfo=timezone.utc)

            # max_age_hours 이내 필터링
            if published_date >= cutoff_time:
                video_id = entry.get("yt_videoid", "")
                if not video_id:
                    link = entry.get("link", "")
                    m = re.search(r"v=([a-zA-Z0-9_-]+)", link)
                    if m:
                        video_id = m.group(1)

                video_info = {
                    "video_id": video_id,
                    "title": entry.get("title", "제목 없음"),
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                    "published": published_date.isoformat(),
                    "channel_name": channel["name"],
                    "channel_handle": channel["handle"],
                    "category": channel.get("category", "기타"),
                    "summary": entry.get("summary", "")[:200]
                }
                recent_videos.append(video_info)
                print(f"  📹 발견: {video_info['title'][:50]}...")

        if not recent_videos:
            print(f"  ℹ️  [{channel['name']}] 최근 {max_age_hours}시간 이내 새 영상 없음")

    except Exception as e:
        print(f"  ❌ [{channel['name']}] RSS 피드 파싱 실패: {e}")

    return recent_videos


def fetch_all_channels(max_age_hours: int = 24) -> list:
    """모든 채널에서 최근 영상을 수집합니다."""
    channels = load_channels()
    settings = load_settings()

    if max_age_hours is None:
        max_age_hours = settings.get("video_filter", {}).get("max_age_hours", 24)

    all_videos = []

    print(f"🔍 {len(channels)}개 채널에서 최근 {max_age_hours}시간 영상 검색 시작...\n")

    for channel in channels:
        videos = fetch_recent_videos(channel, max_age_hours)
        all_videos.extend(videos)

    print(f"\n📊 총 {len(all_videos)}개 영상 발견")

    return all_videos


def save_results(videos: list, output_path: str = None):
    """결과를 JSON 파일로 저장"""
    if output_path is None:
        output_dir = get_project_root() / "output"
        output_dir.mkdir(exist_ok=True)
        date_str = datetime.now().strftime("%Y-%m-%d")
        output_path = output_dir / f"{date_str}_videos.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(videos, f, ensure_ascii=False, indent=2)

    print(f"💾 결과 저장: {output_path}")
    return output_path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="YouTube 채널 최근 영상 수집")
    parser.add_argument("--hours", type=int, default=24, help="최근 N시간 이내 영상 (기본: 24)")
    parser.add_argument("--save", action="store_true", help="결과를 JSON 파일로 저장")
    parser.add_argument("--json", action="store_true", help="JSON 형식으로 출력")
    args = parser.parse_args()

    videos = fetch_all_channels(max_age_hours=args.hours)

    if args.save:
        save_results(videos)

    if args.json:
        print(json.dumps(videos, ensure_ascii=False, indent=2))
    elif videos:
        print("\n" + "=" * 60)
        print("📋 수집된 영상 목록:")
        print("=" * 60)
        for i, v in enumerate(videos, 1):
            print(f"\n{i}. [{v['channel_name']}] {v['title']}")
            print(f"   URL: {v['url']}")
            print(f"   게시일: {v['published']}")
