'''
랭그래프 - 단기기억을 위해 메모리 추가
'''

# 1. 모듈 가져오기
from langgraph.graph import StateGraph, END, MessagesState, START
from typing import TypedDict
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage
from langchain_aws import ChatBedrock, ChatBedrockConverse
from langgraph.prebuilt import ToolNode, tools_condition
from dotenv import load_dotenv
import os
import boto3

# 메모리 관련
# 단기기억용, 프로그램 종료되면 삭제
from langgraph.checkpoint.memory import MemorySaver

# 2. 메모리 생성
# 현재는 RAM에 저장, 실제는 물리적 벡터디비 
memory = MemorySaver()

# 2. 환경변수 로드
load_dotenv()

# 3. LLM 추론용 객체 생성
llm = ChatBedrock(model = os.getenv('MODEL_ID'),
                  client = boto3.client('bedrock-runtime', region_name=os.getenv('AWS_REGION'))
                )

# 4. 툴 준비
@tool
def multiplay( a: int, b: int ) -> int:
    '''
    두 수를 곱한 후 반환
    '''
    print(f'            [TOOL 실행] {a} X {b} 계산 중...')
    return a*b

# 5. TOOL 모아서 LLM에 등록
tools = [ multiplay ]
llm_with_tools = llm.bind_tools( tools )

# 6. 노드 구성
def chatbot_node( state: MessagesState ):
    print('[chatbot_node 호출 전 상태값]', state)
    res = llm_with_tools.invoke( state['messages'] )
    # MessagesState 형식에 맞춰 구성
    new_state = {"messages": [res]}

    print('[chatbot_node 호출 후 상태값]', new_state)
    return new_state

# 7. 그래프 구성
workflow = StateGraph(MessagesState)

# 노드 추가
# 내용 보고 생각 -> 판단 노드
workflow.add_node('chatbot', chatbot_node)
workflow.add_node('tools', ToolNode(tools))

# 시작점
workflow.add_edge(START, 'chatbot')
# 조건부 규칙 부여
workflow.add_conditional_edges(
    'chatbot',         # 이전 노드가 텍스트 응답을 했다면, END로 이동
    tools_condition    # 이전 노드가 도구를 필요로 하면, 도구 노드로 이동
)
workflow.add_edge('tools', 'chatbot')

# TODO 랭그래프 생성시 컴파일 옵션으로 단기기억 공간 제공
app = workflow.compile(checkpointer=memory)

if __name__ == '__main__':
    # TODO config 구성
    # 사용자별로 기억관리, "user-1" 고정
    config = {"configurable": {"thread_id": "user-1"}}
    while True:
        # 1. 질의 획득
        user_input = input('\n유저: ').lower()
        # 2. 탈출 코드
        if user_input == 'q': break
        # 3. 프롬프트 구성
        prompt = { "messages": [ HumanMessage(content=user_input) ]}
        print(prompt)
        # 4. 그래프 작동( invoke: 동기식, stream: 비동기식 )
        # TODO config 세팅
        for evt in app.stream( prompt, stream_mode= 'values', config=config ):
            msg = evt['messages'][-1] # 마지막 추가된 응답 내용
            print("Agent", msg.content)

'''
1차 질문
    100곱하기2는
2차 질문
    100 곱하기 3은
3차 질문
    그간 물어봣던 질문들을 간단하게 정리해줘
'''