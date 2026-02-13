"""
synthesis_agent.py - 종합 에이전트

리서치 에이전트의 결과를 NotebookLM에 전달하고,
20~30대 여성 타겟 경제 꿀팁 콘텐츠를 생성합니다.

사용법:
    python agents/synthesis_agent.py
    python agents/synthesis_agent.py --input output/2026-02-13_research.json
    python agents/synthesis_agent.py --notebook-url "https://notebooklm.google.com/notebook/..."
"""

import json
import sys
import os
import subprocess
from datetime import datetime
from pathlib import Path


def get_project_root():
    """프로젝트 루트 디렉토리 반환"""
    return Path(__file__).parent.parent


def load_settings():
    """settings.json에서 설정 로드"""
    config_path = get_project_root() / "config" / "settings.json"
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_research_data(input_path: str = None) -> dict:
    """
    리서치 에이전트의 결과 데이터를 로드합니다.
    
    Args:
        input_path: 입력 파일 경로 (없으면 오늘 날짜 파일 자동 탐색)
    
    Returns:
        리서치 데이터 딕셔너리
    """
    if input_path:
        path = Path(input_path)
    else:
        output_dir = get_project_root() / "output"
        date_str = datetime.now().strftime("%Y-%m-%d")
        path = output_dir / f"{date_str}_research.json"
    
    if not path.exists():
        print(f"❌ 리서치 데이터 파일을 찾을 수 없습니다: {path}")
        print("💡 먼저 리서치 에이전트를 실행하세요:")
        print("   python agents/research_agent.py")
        return None
    
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def prepare_notebooklm_content(research_data: dict) -> str:
    """
    리서치 데이터를 NotebookLM에 질문할 형태로 준비합니다.
    
    Args:
        research_data: 리서치 에이전트 결과
    
    Returns:
        NotebookLM에 전달할 종합 텍스트
    """
    settings = load_settings()
    target = settings.get("target_audience", {})
    age_range = target.get("age_range", "20~30대")
    gender = target.get("gender", "여성")
    
    summaries = research_data.get("summaries", [])
    
    if not summaries:
        return None
    
    # 채널별 영상 정리
    channel_summaries = {}
    for s in summaries:
        channel = s.get("channel_name", "알 수 없음")
        if channel not in channel_summaries:
            channel_summaries[channel] = []
        channel_summaries[channel].append(s)
    
    # NotebookLM 질문 구성
    question = f"""다음은 오늘 수집한 경제 유튜브 영상들의 자막 내용입니다.

이 내용들을 종합하여 {age_range} {gender}을 타겟으로 한 '오늘의 경제 꿀팁' 콘텐츠를 만들어주세요.

요구사항:
1. {age_range} {gender}이 실생활에서 바로 적용할 수 있는 실용적인 팁 위주로
2. 어려운 경제 용어는 쉽게 풀어서 설명
3. 각 팁마다 구체적인 실행 방법 포함
4. 재테크, 절약, 투자, 소비 등 다양한 카테고리로 분류
5. 출처 영상 정보도 함께 표시
6. 톤앤매너: 친근하고 가벼운 언니/친구 같은 말투

수집된 영상 ({len(summaries)}개):
"""
    
    for channel, videos in channel_summaries.items():
        question += f"\n### [{channel}]\n"
        for v in videos:
            question += f"\n**{v['title']}**\n"
            question += f"URL: {v['url']}\n"
            # 자막 요약 텍스트 (길이 제한)
            summary_text = v.get("summary", "")
            if len(summary_text) > 3000:
                summary_text = summary_text[:3000] + "\n...(중략)"
            question += f"{summary_text}\n"
    
    return question


def query_notebooklm(question: str, notebook_url: str = None) -> str:
    """
    NotebookLM MCP를 통해 질문하고 답변을 받습니다.
    
    이 함수는 에이전트 실행 시 MCP 도구를 통해 호출됩니다.
    standalone 실행 시에는 notebooklm 스킬의 ask_question.py를 사용합니다.
    
    Args:
        question: NotebookLM에 전달할 질문
        notebook_url: NotebookLM 노트북 URL (선택)
    
    Returns:
        NotebookLM 답변 텍스트
    """
    # notebooklm 스킬의 스크립트 경로
    skill_path = get_project_root().parent / "skills" / "notebooklm"
    run_py = skill_path / "scripts" / "run.py"
    
    if run_py.exists():
        cmd = [
            sys.executable, str(run_py), "ask_question.py",
            "--question", question
        ]
        
        if notebook_url:
            cmd.extend(["--notebook-url", notebook_url])
        
        print("🤖 NotebookLM에 질문 전송 중...")
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                cwd=str(skill_path)
            )
            
            if result.returncode == 0:
                return result.stdout
            else:
                print(f"⚠️  NotebookLM 스킬 오류: {result.stderr}")
                return None
        except subprocess.TimeoutExpired:
            print("⚠️  NotebookLM 응답 타임아웃 (120초)")
            return None
        except Exception as e:
            print(f"❌ NotebookLM 실행 오류: {e}")
            return None
    else:
        print("ℹ️  NotebookLM 스킬 스크립트를 찾을 수 없습니다.")
        print("   MCP 도구를 통해 직접 질문하세요.")
        return None


def format_output(notebooklm_response: str, research_data: dict) -> str:
    """
    NotebookLM 응답을 최종 콘텐츠 형식으로 포맷팅합니다.
    
    Args:
        notebooklm_response: NotebookLM 답변
        research_data: 리서치 데이터
    
    Returns:
        최종 마크다운 콘텐츠
    """
    settings = load_settings()
    target = settings.get("target_audience", {})
    date_str = datetime.now().strftime("%Y년 %m월 %d일")
    
    summaries = research_data.get("summaries", [])
    channels = list(set(s["channel_name"] for s in summaries))
    
    output = f"""# 💰 오늘의 경제 꿀팁 ({date_str})

> {target.get('age_range', '20~30대')} {target.get('gender', '여성')}을 위한 맞춤 경제 정보

---

{notebooklm_response if notebooklm_response else '⚠️ NotebookLM 응답을 받지 못했습니다. 리서치 데이터를 직접 참고하세요.'}

---

## 📺 참고 영상

"""
    
    for s in summaries:
        output += f"- [{s['channel_name']}] **{s['title']}** - [영상 보기]({s['url']})\n"
    
    output += f"""
---

*이 콘텐츠는 {', '.join(channels)} 채널의 최근 영상을 기반으로 AI가 자동 생성했습니다.*
*생성일: {datetime.now().strftime('%Y-%m-%d %H:%M')}*
"""
    
    return output


def run_synthesis(input_path: str = None, notebook_url: str = None, use_mcp: bool = False) -> str:
    """
    종합 에이전트의 메인 실행 함수.
    
    Args:
        input_path: 리서치 데이터 파일 경로
        notebook_url: NotebookLM 노트북 URL
        use_mcp: MCP 도구 사용 여부 (False면 스킬 스크립트 직접 실행)
    
    Returns:
        최종 콘텐츠 텍스트
    """
    print("=" * 60)
    print("📝 종합 에이전트 시작")
    print("=" * 60)
    print()
    
    # Step 1: 리서치 데이터 로드
    print("📂 Step 1: 리서치 데이터 로드 중...")
    research_data = load_research_data(input_path)
    
    if not research_data:
        print("❌ 리서치 데이터 없음. 종료합니다.")
        return None
    
    if research_data.get("videos_processed", 0) == 0:
        print("⚠️  처리된 영상이 없습니다.")
        return None
    
    print(f"  ✅ {research_data['videos_processed']}개 영상 데이터 로드 완료")
    
    # Step 2: NotebookLM 질문 준비
    print("\n🔧 Step 2: NotebookLM 질문 준비 중...")
    question = prepare_notebooklm_content(research_data)
    
    if not question:
        print("❌ 질문 생성 실패")
        return None
    
    print(f"  ✅ 질문 준비 완료 ({len(question)}자)")
    
    # 질문 내용 저장 (디버깅/참고용)
    output_dir = get_project_root() / "output"
    output_dir.mkdir(exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    
    question_path = output_dir / f"{date_str}_question.md"
    with open(question_path, "w", encoding="utf-8") as f:
        f.write(question)
    print(f"  💾 질문 저장: {question_path}")
    
    # Step 3: NotebookLM 질의
    print("\n🤖 Step 3: NotebookLM 질의 중...")
    
    if not use_mcp:
        # 스킬 스크립트 방식
        settings = load_settings()
        if not notebook_url:
            notebook_url = settings.get("notebooklm", {}).get("notebook_url", "")
        
        if notebook_url:
            response = query_notebooklm(question, notebook_url)
        else:
            print("  ⚠️  NotebookLM URL이 설정되지 않았습니다.")
            print("  ℹ️  config/settings.json의 notebooklm.notebook_url을 설정하거나")
            print("     --notebook-url 옵션을 사용하세요.")
            print("  ℹ️  또는 MCP 도구를 통해 직접 질문할 수 있습니다.")
            response = None
    else:
        print("  ℹ️  MCP 모드: 외부에서 NotebookLM 질의를 수행합니다.")
        response = None
    
    # Step 4: 최종 콘텐츠 포맷팅
    print("\n📄 Step 4: 최종 콘텐츠 생성 중...")
    final_content = format_output(response, research_data)
    
    # 최종 결과 저장
    output_path = output_dir / f"{date_str}_경제꿀팁.md"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(final_content)
    
    print(f"\n{'=' * 60}")
    print(f"✅ 종합 에이전트 완료!")
    print(f"  📄 최종 콘텐츠: {output_path}")
    print(f"{'=' * 60}")
    
    return final_content


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="종합 에이전트 - NotebookLM 기반 경제 꿀팁 생성")
    parser.add_argument("--input", type=str, help="리서치 데이터 파일 경로")
    parser.add_argument("--notebook-url", type=str, help="NotebookLM 노트북 URL")
    parser.add_argument("--use-mcp", action="store_true", help="MCP 도구 모드 사용")
    args = parser.parse_args()
    
    result = run_synthesis(
        input_path=args.input,
        notebook_url=args.notebook_url,
        use_mcp=args.use_mcp
    )
    
    if result:
        print("\n📋 최종 콘텐츠 미리보기:")
        print("-" * 40)
        print(result[:500] + "..." if len(result) > 500 else result)
