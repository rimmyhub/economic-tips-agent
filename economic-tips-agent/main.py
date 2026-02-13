"""
main.py - 경제 꿀팁 에이전트 메인 실행 스크립트

리서치 에이전트와 종합 에이전트를 순차적으로 실행합니다.
"""

import sys
import os
from pathlib import Path
from datetime import datetime

# Windows cp949 인코딩 문제 해결
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr.encoding != 'utf-8':
    sys.stderr.reconfigure(encoding='utf-8')
os.environ['PYTHONIOENCODING'] = 'utf-8'

# 프로젝트 루트와 하위 디렉토리를 path에 추가 (모든 import 전에!)
project_root = Path(__file__).parent.resolve()
for subdir in ["", "scripts", "agents"]:
    p = str(project_root / subdir) if subdir else str(project_root)
    if p not in sys.path:
        sys.path.insert(0, p)

from agents.research_agent import run_research
from agents.synthesis_agent import run_synthesis


def main(hours: int = 24, notebook_url: str = None):
    """
    메인 파이프라인 실행
    """
    print("╔══════════════════════════════════════════════════════╗")
    print("║  💰 경제 꿀팁 에이전트 v1.0                           ║")
    print("║  20~30대 여성을 위한 맞춤 경제 정보                    ║")
    print(f"║  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                              ║")
    print("╚══════════════════════════════════════════════════════╝")
    print()

    # Phase 1: 리서치
    research_result = run_research(max_age_hours=hours)

    if research_result["videos_processed"] == 0:
        print("\n⚠️  수집된 영상이 없어 종합 에이전트를 건너뜁니다.")
        print("💡 더 넓은 범위로 검색하려면: python main.py --hours 72")
        return

    print("\n" + "─" * 60 + "\n")

    # Phase 2: 종합 (MCP 모드 - NotebookLM은 외부에서 질의)
    result = run_synthesis(notebook_url=notebook_url, use_mcp=True)

    if result:
        print("\n✨ 파이프라인 완료! output/ 폴더에서 결과를 확인하세요.")

    # NotebookLM 질의를 위한 가이드 출력
    date_str = datetime.now().strftime("%Y-%m-%d")
    question_file = project_root / "output" / f"{date_str}_question.md"

    if question_file.exists():
        print(f"\n📋 NotebookLM 질의용 파일: {question_file}")
        print("   이 파일의 내용을 NotebookLM에 넣어서 질문하세요.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="경제 꿀팁 에이전트")
    parser.add_argument("--hours", type=int, default=24, help="최근 N시간 영상 (기본: 24)")
    parser.add_argument("--notebook-url", type=str, help="NotebookLM 노트북 URL")
    args = parser.parse_args()

    main(hours=args.hours, notebook_url=args.notebook_url)
