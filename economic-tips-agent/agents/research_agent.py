"""
research_agent.py - 리서치 에이전트

YouTube 채널에서 최근 영상을 수집하고, youtube-summarizer 스킬을 활용하여
자막을 추출하고 1차 요약을 생성합니다.
"""

import json
import sys
import os
from datetime import datetime
from pathlib import Path

# youtube-summarizer 스킬의 transcript 추출 기능 활용
try:
    from youtube_transcript_api import YouTubeTranscriptApi
except ImportError:
    print("❌ youtube-transcript-api가 필요합니다.")
    print("   설치: pip install youtube-transcript-api")
    sys.exit(1)

# 프로젝트 루트 추가
_project_root = str(Path(__file__).parent.parent.resolve())
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)
_scripts_dir = str(Path(__file__).parent.parent.resolve() / "scripts")
if _scripts_dir not in sys.path:
    sys.path.insert(0, _scripts_dir)

from fetch_videos import fetch_all_channels, save_results


def extract_transcript(video_id: str, preferred_languages: list = None) -> dict:
    """
    YouTube 영상에서 자막을 추출합니다 (youtube-transcript-api v1.2.4+).
    
    Args:
        video_id: YouTube 영상 ID
        preferred_languages: 선호 언어 목록 (기본: ['ko', 'en'])
    
    Returns:
        자막 정보 딕셔너리 (text, language, is_generated)
    """
    if preferred_languages is None:
        preferred_languages = ["ko", "en"]
    
    try:
        api = YouTubeTranscriptApi()
        
        # 선호 언어로 자막 가져오기 시도
        try:
            result = api.fetch(video_id, languages=preferred_languages)
            snippets = result.snippets
            full_text = " ".join([s.text for s in snippets])
            language_used = preferred_languages[0] if preferred_languages else "unknown"
            
            return {
                "success": True,
                "text": full_text,
                "language": language_used,
                "is_generated": False,
                "segment_count": len(snippets),
                "char_count": len(full_text)
            }
        except Exception:
            # 선호 언어가 없으면 어떤 언어라도 시도
            try:
                result = api.fetch(video_id)
                snippets = result.snippets
                full_text = " ".join([s.text for s in snippets])
                
                return {
                    "success": True,
                    "text": full_text,
                    "language": "auto",
                    "is_generated": True,
                    "segment_count": len(snippets),
                    "char_count": len(full_text)
                }
            except Exception as e2:
                return {"success": False, "error": str(e2)}
        
    except Exception as e:
        return {"success": False, "error": str(e)}


def summarize_transcript(title: str, channel_name: str, transcript_text: str) -> str:
    """
    자막 텍스트를 1차 요약합니다.
    간단한 키워드/주제 추출 방식으로 요약합니다.
    
    Args:
        title: 영상 제목
        channel_name: 채널명
        transcript_text: 자막 텍스트
    
    Returns:
        요약된 텍스트
    """
    # 자막 텍스트를 적당한 길이로 줄이기 (NotebookLM에 넣을 수 있도록)
    max_chars = 10000
    if len(transcript_text) > max_chars:
        # 앞/중간/뒤에서 균등하게 추출
        part_size = max_chars // 3
        text = (
            transcript_text[:part_size] + 
            "\n\n[...중략...]\n\n" +
            transcript_text[len(transcript_text)//2 - part_size//2 : len(transcript_text)//2 + part_size//2] +
            "\n\n[...중략...]\n\n" +
            transcript_text[-part_size:]
        )
    else:
        text = transcript_text
    
    summary = f"""## [{channel_name}] {title}

### 영상 자막 내용

{text}

---
"""
    return summary


def run_research(max_age_hours: int = 24) -> dict:
    """
    리서치 에이전트의 메인 실행 함수.
    
    1. 유튜브 채널에서 최근 영상 수집
    2. 각 영상의 자막 추출
    3. 1차 요약 생성
    4. 결과 반환
    
    Returns:
        리서치 결과 딕셔너리
    """
    print("=" * 60)
    print("🔍 리서치 에이전트 시작")
    print("=" * 60)
    print()
    
    # Step 1: 최근 영상 수집
    print("📡 Step 1: 최근 영상 수집 중...")
    videos = fetch_all_channels(max_age_hours=max_age_hours)
    
    if not videos:
        print("\n⚠️  최근 영상이 없습니다.")
        return {
            "success": True,
            "videos_found": 0,
            "videos_processed": 0,
            "summaries": [],
            "combined_text": "",
            "timestamp": datetime.now().isoformat()
        }
    
    print(f"\n📹 총 {len(videos)}개 영상 발견")
    
    # Step 2: 자막 추출 및 요약
    print("\n📝 Step 2: 자막 추출 및 요약 중...")
    processed_videos = []
    combined_summaries = []
    
    for i, video in enumerate(videos, 1):
        print(f"\n  [{i}/{len(videos)}] {video['title'][:50]}...")
        
        # 자막 추출
        transcript_result = extract_transcript(video["video_id"])
        
        if transcript_result["success"]:
            print(f"  ✅ 자막 추출 완료 ({transcript_result['char_count']}자, {transcript_result['language']})")
            
            # 1차 요약 생성
            summary = summarize_transcript(
                title=video["title"],
                channel_name=video["channel_name"],
                transcript_text=transcript_result["text"]
            )
            
            video_result = {
                "video_id": video["video_id"],
                "title": video["title"],
                "url": video["url"],
                "channel_name": video["channel_name"],
                "category": video["category"],
                "published": video["published"],
                "transcript_language": transcript_result["language"],
                "transcript_length": transcript_result["char_count"],
                "is_auto_generated": transcript_result["is_generated"],
                "summary": summary
            }
            processed_videos.append(video_result)
            combined_summaries.append(summary)
        else:
            print(f"  ❌ 자막 추출 실패: {transcript_result['error']}")
    
    # Step 3: 종합 텍스트 생성
    combined_text = f"""# 📊 일일 경제 유튜브 리서치 리포트
    
**날짜:** {datetime.now().strftime('%Y년 %m월 %d일')}
**수집 영상:** {len(processed_videos)}개 (총 {len(videos)}개 중)
**분석 채널:** {', '.join(set(v['channel_name'] for v in processed_videos))}

---

{"".join(combined_summaries)}
"""
    
    # 결과 저장
    result = {
        "success": True,
        "videos_found": len(videos),
        "videos_processed": len(processed_videos),
        "summaries": processed_videos,
        "combined_text": combined_text,
        "timestamp": datetime.now().isoformat()
    }
    
    # JSON 결과 저장
    output_dir = Path(__file__).parent.parent / "output"
    output_dir.mkdir(exist_ok=True)
    
    date_str = datetime.now().strftime("%Y-%m-%d")
    
    # JSON 결과
    json_path = output_dir / f"{date_str}_research.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    # 텍스트 결과
    text_path = output_dir / f"{date_str}_research.md"
    with open(text_path, "w", encoding="utf-8") as f:
        f.write(combined_text)
    
    print(f"\n{'=' * 60}")
    print(f"✅ 리서치 완료!")
    print(f"  📹 수집 영상: {len(videos)}개")
    print(f"  ✅ 처리 완료: {len(processed_videos)}개")
    print(f"  💾 결과 저장: {json_path}")
    print(f"  📄 텍스트 저장: {text_path}")
    print(f"{'=' * 60}")
    
    return result


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="리서치 에이전트 - YouTube 영상 수집 및 요약")
    parser.add_argument("--hours", type=int, default=24, help="최근 N시간 이내 영상 (기본: 24)")
    args = parser.parse_args()
    
    result = run_research(max_age_hours=args.hours)
    
    if result["videos_processed"] == 0:
        print("\n💡 최근 영상이 없습니다. --hours 값을 늘려보세요.")
        print("   예: python research_agent.py --hours 72")
