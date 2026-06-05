'''
MCP Server와 통신
MCP에서 정의한 Tool을 Langchain / LangGraph용 Tool로 변환 처리
LLM이 해당 도구에 대한 이해와 사용 판단에 정확한 정보 제공
'''
# 1. 모듈 가져오기
import asyncio
import sys
from typing import Optional
from mcp import ClientSession, StdioServerParameters # 커넥션 담당
from mcp.client.stdio import stdio_client # 입력, 출력을 가진 클라이언트
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Filed, create_model

# 2. MCP ToolAdapter 클래스 구성
class MCPToolAdapter:
    ''' 
        MCP Server와 통신하는 클래스
        LangChain/LangGraph Tool로 변환 제공
    '''
    # 생성자
    def __init__(self, server_script: str = 'server.py'):
        self.server_script    = server_script
        self.mcp_tools        = []
        # MCP Server에게 툴 목록 가져와서 저장
        self.tools            = [] 
        self.read_stream      = None
        self.write_stream     = None
        # 세션 멤버변수 -> 여러 함수에서 사용하겠다
        self.session: Optional[ClientSession] = None
        # 입출력에 관한 내부적 프로세스 접근을 위한 컨텍스트
        self._stdio_context   = None
        pass
    
    # 초기화
    async def initialize( self ):
            '''MCP Server 연결, Tool 로드'''
            server_params = StdioServerParameters(
                 command  = sys.executable,
                 args     = [self.server_script],
                 env      = None
            )
            # 메시지가 오염되면 출력을 sys.stderr
            print('MCP 서버 연결 중...')

            try:
                 pass
            except Exception as e:
                 print('MCP 연결 실패', e)
            pass
    

# 3. 테스트
if __name__ == '__main__':
    # 비동기 처리 라이브러리
    asyncio.run( main() )