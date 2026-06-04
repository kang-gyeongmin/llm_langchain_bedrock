'''
식사 추천
    - RAG 활용 -> 툴로 차용하여 활용: @tool -> rag 활용 (벡터 디비 활용)
        - 환각 현상 방지 (할루시네이션)
            - 존재하지 않는 것을 있는 것처럼 창작하여 답변
        - 내부 데이터 접근 불가
            - LLM 관점에서 private한 데이터는 모름
            - 보안 이슈
        - 최신 정보 부재 (LLM이 모르는 정보)

    - 전체 의사결정 구조
        - 랭 그래프 활용
    - 필요시 부분적으로 랭체인 고려
        - 프롬프트 -> LLM 추론: 랭체인으로 묶어서 하나의 단위(노드)로 구성 가능
    - 프롬프트
        - fewshot 활용

- 도구 사용 이슈
    - LLM 자율적 진행
'''

# 1. 모듈 가져오기

from langgraph.graph import StateGraph, END
from typing import TypedDict, List
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, BaseMessage
from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate
from langchain_aws import ChatBedrockConverse
from langgraph.prebuilt import ToolNode, tools_condition
from dotenv import load_dotenv
import os
import boto3

# rag 추가
from tools import rag_search

# 환경변수 로드
load_dotenv()

# LLM 모델 구성 ChatBedrockConverse
llm = ChatBedrockConverse(  model       = os.getenv('MODEL_ID'),
                            max_tokens  = 1000,
                            temperature = 0.5,
                            region_name = os.getenv('AWS_REGION'),
                        )

# 툴 등록한 LLM 모델 획득
tools = [ rag_search ]
llm_with_tools = llm.bind_tools(tools)

# 퓨샷 프롬프트 구성
# 샘플 형태는 다양
examples = [
    {"input": "비 오는 날 국물이 땡겨", "output": " 국룰이죠. 칼국수와 잔치국수가 좋습니다."},
    {"input": "다이어트를 위해서 오늘 칼로리가 낮은 것으로", "output": "관리 중이시군요. 닭가슴살 샐러드 드세요."},
]
example_prompt = ChatPromptTemplate.from_messages([
    ('human', '{input}'),
    ('ai', '{output}'),
])
few_shot_prompt = FewShotChatMessagePromptTemplate(
    examples = examples,
    example_prompt = example_prompt
)
final_prompt = ChatPromptTemplate.from_messages([
    # 1. 페르소나(역할)
    ('system', '당신은 센스 있는 식사 메뉴 추천 전문가입니다. 사용자의 상황에 맞춰서 메뉴를 추천하고 식당을 찾으세요'),
    # 2. 퓨샷 샘플
    few_shot_prompt,
    # 3. 사용자 질문
    ('human', '{messages}')
])

# 랭그래프 상태 구성
class AgentState(TypedDict):
    messages: List[ BaseMessage ]

# 노드 정의
# 사용자의 질의를 보고 생각하는 단계 구성 (메뉴 추천, 도구 사용 결정)
def thinking_node( state: AgentState ):
    # 사용자 입력내용 획득
    msg = state['messages']
    # 랭체인 구성 (일방향): 퓨샷 프롬프트
    chain = final_prompt | llm_with_tools
    # 1차 추론 요청
    res = chain.invoke( {"messages": msg} )
    # 응답 결과 반환
    return {'messages': [ res ]}

# 툴, 도구 사용하기로 결정했다면 실제 도구 제공 -> 외부 기능 -> ... -> MCP 연계
def tool_node( state: AgentState):
    # RAG를 이용한 검색 증강 -> LLM이 모르는 데이터를 프롬프트에 반영하여 추론 요청 과정
    last_msg = state['messages'][-1]
    print('tool_node 호출: 툴 사용 LLM 응답', last_msg.tool_calls)
    if last_msg.tool_calls:
        # 툴 획득
        last_msg.tool_calls[0]
        # last_msg.tool_calls 세팅되었을 때 값
        '''
        last_msg.tool_Calls
            {
                'name': 'rag_search',
                'args': {'cate': '가벼운 식사'},
                'id': 'tooluse-zfwfew...',
                'type': 'tool_call'
            }
        '''

        # 툴 사용 (rag 수행)
        result = rag_search.invoke(tool['args'])
        print( 'RAG 호출 결과', result)
        return {'messages': [
            HumanMessage(content=f'[사내데이터 검색 결과]: {result}\n 제공된 정보를 기반으로 최종 답변 해주세요')
        ]}

    return {"messages": []}

# 검색 결과를 바탕으로 최종 답변 추론
# 실제는 다시 thinking_node로 다시 가서 최종 구성해도됨.
def final_answer_node( state: AgentState ):
    msg = state['messages']
    res = llm.invoke( msg ) # 툴이 필요 없거나, 툴을 사용했거나 답변에 충족하는 내용을 가지고 있으므로 llm 처리
    return {"message": [res]}

# 랭그래프 연결
workflow = StateGraph(AgentState)
workflow.add_node('thinking', thinking_node)
workflow.add_node('tool', tool_node)
workflow.add_node('final_answer', final_answer_node)
workflow.set_entry_point('thinking') # 최초 프롬프트를 가지고 추론 진행 (직접 / 도구)

# 조건부 엣지
# LLM 호출을 통해서 답변 마무리 / 도구를 이용하여 마무리
def custom_check_tool_node( state: AgentState ):
    # thinking 작업 마무리 -> 답변 충분 -> END
    # 부족하면 도구 -> tool : (컨텍스트 추가 (검색증강을 통해 부속적인 내용 추가) -> LLM 추론)
    # 마지막 메시지: AI응답에서 tool_calls 값 체크
    last_msg = state['messages'][-1]
    # 툴 사용여부 체크
    if last_msg.tool_calls:
        print('툴 사용 필요')
        return 'tool'
    return END
    pass

workflow.add_conditional_edges('thinking', custom_check_tool_node)
# # 방향성 설정
workflow.add_edge('tool', 'final_answer')
# workflow.add_edge('thinking', 'final_answer')
workflow.add_edge('final_answer', END)


# 흐름 시나리오
# 프롬프트 -> thinking -> END
# 프롬프트 -> thinking -> 부족함 -> tool -> rag -> final_answer -> END

랭그래프객체 = workflow.compile()

if __name__ == '__main__':
    res = 랭그래프객체.invoke( {"messages": "가벼운 식사"})
    print( res )