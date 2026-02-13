"""Debug script to test transcript extraction on real videos"""
import sys, json, os
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
sys.path.insert(0, '.')
sys.path.insert(0, 'scripts')
sys.path.insert(0, 'agents')

from fetch_videos import fetch_all_channels
from research_agent import extract_transcript

videos = fetch_all_channels(max_age_hours=168)
print(f'\n=== Found {len(videos)} videos ===\n')

results = []
for i, v in enumerate(videos[:3]):
    vid = v["video_id"]
    title = v["title"]
    print(f'[{i+1}] Testing: {vid} - {title[:50]}')
    result = extract_transcript(vid)
    print(f'    success={result["success"]}')
    if not result['success']:
        print(f'    error: {result["error"]}')
    else:
        print(f'    chars: {result["char_count"]}, lang: {result["language"]}')
    results.append(result)

with open('output/debug_results.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print('\nResults saved to output/debug_results.json')
