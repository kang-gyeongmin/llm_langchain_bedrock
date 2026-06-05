'''
- Agent 개발
    - LangChain, LangGraph 구성
    - Bedrock 기반 LLM 사용
    - MCP 이용하여 Tool 사용
'''

# 1. 모듈 가져오기
import os
import boto3
import asyncio
from dotenv import load_dotenv

from langchain_aws import ChatBedrock
from langchain_core.messages import HumanMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END, MessagesState
from langgraph.prebuilt import ToolNode

from mcp_tools_adapter import MCPClient

# 2. 환경변수 로드
load_dotenv()

# 3. BedrockMCPAgent 클래스 구성
class BedrockMCPAgent:
    # 생성자
    def __init__(self, server_script: str='server.py', use_bedrock: bool='True'):
        self.server_script  = server_script
        self.use_bedrock    = use_bedrock  # LLM 출처 구분
        self.llm            = None         # ChatBedrock,          LLM 자체
        self.tools          = []
        self.graph          = None         # LangGraph Workflow,   LLM, 도구 등 배치 그래프
        self.mcp_adapter    = None         # mcp_tools_adapter.py, 객체와 MCP 서버 연동

    # 초기화
    async def initialize( self ):
        # MCP Tool 로드
        print(f'MCP Server와 연결 중 ...')
        # mcp_tools_adapter.py 연결 작업 기술

        # LLM 생성
        print(f'LLM 초기화중 ... ')
        self._init_llm()

        # LangGraph 기반 에이전트 구성    
        print(f'LangGraph Agent 구성 중 ... ')
        self._setup_graph()

        print(f'초기화 완료\n프롬프트 입력 대기 ...')
        return self

    # llm 생성
    async def _init_llm(self):
        try:
            self.llm = ChatBedrock(
                model_id = os.getenv('MODEL_ID'),
                client       = boto3.client('bedrock-runtime', region_name=os.getenv('AWS_REGION') ),
                model_kwargs = {"temperature":0.7, "max_tokens": 2000}
            )
            print('Bedrock LLM 객체 생성 완료')
        except Exception as e:
            # 다른 모델 사용
            # pip install anthropic 또는 openai ..
            # from langchain_anthropic import ChatAnthropic
            print(f'Bedrock LLM 객체 생성 실패\n{e}')
            pass
        pass 

    # 그래프 구성
    def _setup_graph(self):
        # 1. LLM에 MCP 도구 바인딩
        llm_with_tools = self.llm.bind_tools(self.tools)

        # 2. 공유메모리(상태)를 가진 그래프 생성
        workflow = StateGraph(MessagesState)

        # 3. 그래프 노드 추가
        def call_agent( state: MessagesState ) -> dict:
            '''LLM 호출 TOOL 선택, 응답 생성'''
            messages = state['messages']
            res = llm_with_tools.invoke( messages )

            return {'messages': [res]}
            
        tool_node = ToolNode(self.tools)
        workflow.add_node('agent', call_agent)
        workflow.add_node('tools', tool_node)

        # 4. 엣지 설정
        def 조건부함수(state:MessagesState)->str:
            '''tool_calls 값 체크 후 tool/END 판단'''
            messages = state['messages']
            last_msg = messages[-1]
            if hasattr(last_msg, 'tool_calls') and last_msg.tool_calls:
                return 'tools'
            return 'end'
        workflow.set_entry_point('agent')
        workflow.add_conditional_edges(
            'agent',
            조건부함수,
            {
                "tools": 'tools',
                "end": END
            }
        )
        workflow.add_edge('tools', 'agent')

        # 5. 그래프 컴파일
        self.graph = workflow.compile()
        pass

    # =============================================================

    # 프롬프트(사용자 요청) 처리
    async def process_query(self, user_input:str) -> str:
        print(f'\n사용자 입력: {user_input}\n')
        # 1. 메시지 구성
        messages = [ HumanMessage(content=user_input) ]
        # 2. 메시지 전달하여 그래프 실행
        try:
            # 그래프 실행
            result = self.graph.invoke({"messages":messages})
            # 최종 메시지 추출
            last_msg = result['messages'][-1]
            if hasattr(last_msg, 'content'):
                res = last_msg.content
            else:
                res = str(last_msg)
            print(f'\n에이전트 응답 {res}')
            return res
        except Exception as e:
            msg = f'\n메시지 처리 중 에러 발생 {e}'
            print(msg)
            return msg
    
    # 메모리 정리
    
    pass

# 4. 메인함수
async def main():
    # BedrockMCPAgent 생성
    agent = BedrockMCPAgent()
    try:
        agent.initialize()

        # 사용자 입력 대기 -> 무한루프 / 1회성
        query = input('\n프롬프트 입력\n> ').strip()

        # BedrockMCPAgent의 사용자 요청 처리 함수 호출
        if query:
            await agent.process_query( query )
            
    except Exception as e:
        print(f'main() 오류 발생 {e}') 

# 5. 서비스 가동
if __name__ == '__main__':
    asyncio.run(main())