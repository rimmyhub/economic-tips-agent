"""
scheduler.py - 매일 오전 8시 자동 실행 스케줄러

에이전트 파이프라인을 매일 지정된 시간에 자동 실행합니다.
Windows Task Scheduler 등록 스크립트도 포함합니다.
"""

import json
import sys
import os
import time
import subprocess
from datetime import datetime
from pathlib import Path

try:
    import schedule
except ImportError:
    print("❌ schedule 라이브러리가 필요합니다.")
    print("   설치: pip install schedule")
    sys.exit(1)


def get_project_root():
    return Path(__file__).parent.parent


def load_settings():
    config_path = get_project_root() / "config" / "settings.json"
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def run_pipeline():
    """
    전체 파이프라인 실행:
    1. 리서치 에이전트
    2. 종합 에이전트
    """
    print(f"\n{'🚀' * 30}")
    print(f"⏰ 파이프라인 시작: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'🚀' * 30}\n")
    
    project_root = get_project_root()
    python = sys.executable
    
    # Step 1: 리서치 에이전트 실행
    print("=" * 60)
    print("🔍 Phase 1: 리서치 에이전트")
    print("=" * 60)
    
    try:
        result = subprocess.run(
            [python, str(project_root / "agents" / "research_agent.py")],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=str(project_root)
        )
        print(result.stdout)
        if result.returncode != 0:
            print(f"⚠️ 리서치 에이전트 오류:\n{result.stderr}")
    except subprocess.TimeoutExpired:
        print("❌ 리서치 에이전트 타임아웃 (5분)")
        return
    except Exception as e:
        print(f"❌ 리서치 에이전트 실행 실패: {e}")
        return
    
    # Step 2: 종합 에이전트 실행
    print(f"\n{'=' * 60}")
    print("📝 Phase 2: 종합 에이전트")
    print("=" * 60)
    
    try:
        result = subprocess.run(
            [python, str(project_root / "agents" / "synthesis_agent.py"), "--use-mcp"],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=str(project_root)
        )
        print(result.stdout)
        if result.returncode != 0:
            print(f"⚠️ 종합 에이전트 오류:\n{result.stderr}")
    except subprocess.TimeoutExpired:
        print("❌ 종합 에이전트 타임아웃 (5분)")
    except Exception as e:
        print(f"❌ 종합 에이전트 실행 실패: {e}")
    
    print(f"\n{'✅' * 30}")
    print(f"파이프라인 완료: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'✅' * 30}\n")


def start_scheduler():
    """
    Python schedule 라이브러리를 사용한 스케줄러.
    매일 오전 8시에 파이프라인을 실행합니다.
    """
    settings = load_settings()
    hour = settings.get("schedule", {}).get("hour", 8)
    minute = settings.get("schedule", {}).get("minute", 0)
    
    schedule_time = f"{hour:02d}:{minute:02d}"
    
    print(f"📅 스케줄러 시작됨")
    print(f"  ⏰ 매일 {schedule_time}에 실행")
    print(f"  🔄 Ctrl+C로 중지")
    print()
    
    schedule.every().day.at(schedule_time).do(run_pipeline)
    
    while True:
        schedule.run_pending()
        time.sleep(60)  # 1분마다 체크


def create_windows_task():
    """
    Windows Task Scheduler에 작업을 등록합니다.
    """
    settings = load_settings()
    hour = settings.get("schedule", {}).get("hour", 8)
    minute = settings.get("schedule", {}).get("minute", 0)
    
    project_root = get_project_root()
    python = sys.executable
    main_script = project_root / "main.py"
    
    task_name = "EconomicTipsAgent"
    
    # schtasks 명령어 생성
    cmd = (
        f'schtasks /create /tn "{task_name}" '
        f'/tr "{python} {main_script}" '
        f'/sc daily /st {hour:02d}:{minute:02d} '
        f'/f'
    )
    
    print(f"📋 Windows Task Scheduler 등록 명령어:")
    print(f"\n  {cmd}\n")
    print("위 명령어를 관리자 권한 PowerShell에서 실행하세요.")
    
    return cmd


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="경제 꿀팁 에이전트 스케줄러")
    parser.add_argument("--run-now", action="store_true", help="지금 즉시 파이프라인 실행")
    parser.add_argument("--schedule", action="store_true", help="Python 스케줄러 시작")
    parser.add_argument("--windows-task", action="store_true", help="Windows Task Scheduler 등록 명령 출력")
    args = parser.parse_args()
    
    if args.run_now:
        run_pipeline()
    elif args.windows_task:
        create_windows_task()
    elif args.schedule:
        start_scheduler()
    else:
        print("사용법:")
        print("  --run-now       지금 즉시 실행")
        print("  --schedule      Python 스케줄러 시작 (매일 반복)")
        print("  --windows-task  Windows Task Scheduler 등록 명령 출력")
