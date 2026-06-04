'''
MCP 1.27.2
외부 도구를 구현한 MCP 서버, FastMCP를 이용하여 간결하게 구성
'''

# 1. 모듈 가져오기
import sys
import logging
from datetime import datetime
from mcp.server.fastmcp import FastMCP

# 2. 로깅 설정
#    출력값 섞이면 불편 -> stderr 출력 조정
logging.basicConfig(
    level=logging.INFO,
    format='[MCP Server] %(levelname)s: %(message)s',
    stream=sys.stderr
)

logger = logging.getLogger(__name__)
logger.info('MCPServer 구성 중 .. ')

# 3. MCP 서버 설정
mcp = FastMCP('6ToolsMCPServer')
logger.info('MCPServer 구성(초기화) 중 .. ')

# 4. 인메모리
note_memory = dict()

# 5. 툴 구현(외부에 특정 리소스, s/w, 기타..), 편의상 간단한 기능 구성, 6개 구성
##   Tool 1: add -> 타입 힌트 / 주석 명시
@mcp.tool()
def add(a: float, b: float) -> str:
    '''
    두 수를 더하는 계산기

    Args:
        a: 첫번째 수치
        b: 두번째 수치

    Returns
        계산 결과
    '''
    logger.info(f'Tool 1 add 호출: {a} + {b} = {a + b}')
    return f"계산 결과: {a} + {b} = {a + b}"

##   Tool 2: 서버측 현재 시간 
@mcp.tool()
def get_time() -> str:
    '''
    서버측 현재 시간 조회

    Returns
        현재 시간 문자열
    '''
    cur_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    logger.info(f'Tool 2 get_time 호출: {cur_time}')
    return f"현재 시간: {cur_time}"

# CRUD 도구
##   Tool 3: save_note 메모 저장
@mcp.tool()
def save_note(note_id: str, note_content=str) -> str:
    '''
    메모 저장

    Args:
        note_id: 메모리 고유 ID, 키값
        note_content: 메모 내용

    Returns
        저장 완료 메시지
    '''

    # 방어 코드
    if not note_id or not note_content:
        logger.warning('필수 파라미터 누락')
        return "Fail 필수 파라미터 누락"
    
    # 저장 처리
    note_memory[note_id] = {
        "content": note_content,
        "created_at": datetime.now().isoformat()
    }

    # 로깅
    logger.info(f'save_note 호출: note_id={note_id}')

    # 반환
    return f"메모 저장 완료 {note_id}"
    pass

##   Tool 4: list_note 메모 목록 조회
@mcp.tool()
def list_note() -> str:
    '''
    저장된 모든 메모 목록 조회

    Returns
        저장된 모든 메모
    '''

    if not note_memory:
        logger.info(f'list_note 호출: 저장된 메모 없음')
        return '저장된 메모 없음'
    
    # 존재하면 말뭉치 하나로 구성
    notes = "\n".join([
        f'- id: {note_id}, content: {value["content"]}'
        for note_id, value in note_memory.items()
    ])
    return f'저장된 모든 메모: \n{notes}'

##   Tool 5: delete_note 메모 삭제
@mcp.tool()
def delete_note(note_id:str) -> str:
    '''
    메모 삭제
    Args:
        note_id: 메모의 고유 ID

    Returns
        현재 시간 문자열
    '''
    # 실습, 삭제는 del
    if note_id in note_memory:
        del note_memory[note_id]
        logger.info(f'delete_note 호출: note_id={note_id}')
        return f'메모 삭제 완료! {note_id}'
    else:
        logger.info(f'delete_note 실패: note_id={note_id}로 구분되는 메모리가 없음')
        return f'메모 삭제 실패, {note_id}로 구분되는 메모가 없음'
    pass

##   Tool 6. rag_search 검색 증강
@mcp.tool()
def rag_research():
    '''
    메모 검색
    '''


# 6. 서버 가동
if __name__ == '__main__':
    logger.info('MCPServer 가동 중...')
    logger.info('STDIO모드로 가동 중 ... ')

    # stdio 모드로 구동
    mcp.run( transport="stdio" )