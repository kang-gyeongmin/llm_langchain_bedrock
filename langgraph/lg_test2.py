'''
TOOL 사용, LLM 적용
'''

# 1. 모듈 가져오기
from langgraph.graph import StateGraph, END, MessagesState, START
from typing import TypedDict
from dotenv import load_dotenv
import os
import boto3

# 툴 정의
from langchain_core.tools import tool

# 사용자의 메시지 형태 편하게 구성
from langchain_core.messages import HumanMessage

# AWS bedrock llm 호출시 사용
from langchain_aws import ChatBedrock

# tool -> node로 변환, 조건부 tool 적용
from langgraph.prebuilt import ToolNode, tools_condition


# 2. 환경변수 로드
load_dotenv()

# 3. LLM 추론용 객체 생성
#    모델별로 ChatBedrock or ChatBedrockConverse 교차 적용
llm = ChatBedrock(model = os.getenv('MODEL_ID'),
                  client = boto3.client('bedrock-runtime', region_name=os.getenv('AWS_REGION'))
                )

# 4. 툴 정의
@tool   # LLM이 이 함수를 도구로 인식할 수 있도록 함
def multiplay( a: int, b: int ) -> int:
    ''' 두 수를 곱한 후 반환 '''
    print(f'            [TOOL 실행] {a} X {b} 계산 중...')
    return a*b
# 프롬프트를 받고 LLM은 직접 추론할지 도구를 사용할지 스스로 판단하여 처리함


# 5. TOOL을 모아서 LLM에 등록
tools = [ multiplay ]
# llm에게 툴 등록
llm_with_tools = llm.bind_tools( tools )

# 6. 노드 구성
def chatbot_node( state: MessagesState ):
    print('[chatbot_node 호출 전 상태값]', state)

    # chatbot_node: 전달된 내용을 LLM에 전달
    # mssages 키값은 MessagesState에 정의되어있음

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
# 목적 수행 -> 행동 노드
workflow.add_node('tools', ToolNode(tools))

# 방향성
workflow.add_edge(START, 'chatbot')

# 조건에 따라 행동을 다르게 수행 구성 -> 조건부 규칙
workflow.add_conditional_edges(
    'chatbot',         # 이전 노드가 텍스트 응답을 했다면, END로 이동
    tools_condition    # 이전 노드가 도구를 필요로 하면, 도구 노드로 이동
)

# 도구 사용 -> 챗봇
workflow.add_edge('tools', 'chatbot')

# 그래프 실행 가능하게 구성
app = workflow.compile()

# 테스트
if __name__ == '__main__':
    while True:
        # 1. 질의 획득
        user_input = input('\n유저: ').lower()
        # 2. 탈출 코드
        if user_input == 'q': break
        # 3. 프롬프트 구성
        prompt = { "messages": [ HumanMessage(content=user_input) ]}
        print(prompt)
        # 4. 그래프 작동( invoke: 동기식, stream: 비동기식 )
        for evt in app.stream( prompt, stream_mode= 'values' ):
            msg = evt['messages'][-1] # 마지막 추가된 응답 내용
            print("Agent", msg.content)

'''
openai.gpt ... : LLM에서 직접 추론하여 응답 도구 사용 X
us.anthropic.claude ... : 도구 사용, LLM 2회 추론 행위
- 현재는 프롬프트 입력 -> 새 채딩창 컨셉 -> 단기 기억 X -> 이전 대화 내용을 기억해서 프롬프트에 전달 X (이전 컨셉)
- 메모리 적용 -> 같은 내용에 대해서 반복 작업 X
'''