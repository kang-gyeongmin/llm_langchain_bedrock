'''
MCP Client
    - 실행하는 로투 디렉토리 클리어하게 사용해야 함
MCP Server와 통신
'''
# 1. 모듈 가져오기
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters # 커넥션 담당
from mcp.client.stdio import stdio_client # 입력, 출력을 가진 클라이언트

# 2. MCP Client 클래스 구성
class MCPClient:
    '''MCP Server와 통신하는 클래스'''
    # 생성자
    def __init__(self, server_script: str = 'server.py'):
        '''
        Args:
            server_script: 실행할 Server측 스크립트 경로
        '''
        self.server_script = server_script
        self.tools = [] # MCP Server에게 툴 목록 가져와서 저장
        pass

    async def run(self):
        print(f'MCP Server 접속중...')
        # Server 접속시 필요한 정보 세팅
        server_params = StdioServerParameters(
            command  = sys.executable,
            args     = [self.server_script],
            env      = None
        )
        print(f'sys.executable {sys.executable} server_script {self.server_script}')
        try:
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    print(f'MCP 서버 연결 성공')
                    # 1. 세션 초기화
                    await session.initialize()

                    # 2. 사용 가능한 모든 도구 조회
                    print(f'MCP 서버측에 도구 목록 요청')
                    res = await session.list_tools()
                    self.tools = res.tools
                    print(f'Tool 개수: {len(self.tools)} {self.tools[0]}')
                    for i, tool in enumerate(self.tools, 1):
                        print(f'{i}. {tool.name}')
                        print(f'설명: {tool.description}')
                        # 파라미터(매개변수) 정보 추출 -> 스키마 -> 매개변수명, 타입
                        if hasattr(tool, 'inputSchema') and tool.inputSchema:
                            props = tool.inputSchema.get('properties', {}) # 키 -> 값 추출 (인덱싱), 비어있는 경우 대비 초기값 부여
                            if props:
                                print(f' 입력: {", ".join(props.keys())}')
                            print('\n'+'-'*30)
                        print('\n'+'-'*30)
                        print('도구 호출 테스트')
                        print('\n'+'-'*30)
                        await self.call_tool( session, "add", {"a": 100, "b": 5})
                        await self.call_tool( session, "get_time", {})
                        await self.call_tool( session, "list_note", {})
                        await self.call_tool( session, "save_note", {"note_id": "de-001", "note_content": "MCP 1"})
                        await self.call_tool( session, "save_note", {"note_id": "de-002", "note_content": "MCP 2"})
                        await self.call_tool( session, "list_note", {})
                        await self.call_tool( session, "delete_note", {"note_id":"de-001"})
                        await self.call_tool( session, "list_note", {})
            pass
        except Exception as e:
            print(f'MCP Server 접속 오류: {e}')

    async def call_tool(self, session, tool_name: str, arguments: dict):
        try:
            print(f'\n{tool_name} 도구 사용')
            print(f'인자: {arguments}')
            result = await session.call_tool(tool_name, arguments)
            # 결과 출력
            if hasattr(result, 'content') and result.content:
                for content in  result.content:
                    if hasattr(content, 'text'):
                        return print(f'결과 : \n    {content.text}')
                    else:
                        return print(f'결과: \n     {content}')
            else:
                return result
        except Exception as e:
            print(f'에러 발생 {e}')
            raise

# 3. 비동기 main 함수 구성
async def main():
    '''비동기식 메인 함수'''
    # MCP Client 객체 생성
    client = MCPClient()
    # 가동
    await client.run()

# 4. 비동기 함수 호출 -> MCP 서버 연동
if __name__ == '__main__':
    # 비동기 처리 라이브러리
    asyncio.run( main() )