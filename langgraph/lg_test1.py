# 1. 모듈 가져오기
from langgraph.graph import StateGraph, END
#    공유 메모리 형태 규정시 활용
from typing import TypedDict

# 2. 상태 정의 (데이터 저장할 그릇, 공유 메모리, 모든 노드에서 사용 가능)
'''
{"msg": "..."},
'''

# 노드들이 공유하는 데이터 그릇
class CustomState(TypedDict):
    msg: str

# 3. 특정 작업을 하는 노드 준비
# 기존 상태값에 특정 내용을 앞에 추가
def add_prefix( state: CustomState ):
    # state: 공유 메모리, 전역 상태, 랭그래프에서 관리되는 상태
    return { 'msg': "hello " + state['msg'] }

# 기존 상태값에 특정 내용을 뒤에 추가
def add_surfix( state: CustomState ):
    return { 'msg': state['msg'] + " !!" }

# 4. 그래프 연결, 단방향

# 4-1. 공유 메모리를 활용하여 상태 그래프 구성
workflow = StateGraph( CustomState )

# 4-2. 노드 추가, 설정 전까지 시작, 끝 모름
workflow.add_node("T1", add_prefix)
workflow.add_node("T2", add_surfix)

# 4-3. 방향성 설정
workflow.set_entry_point("T1")
workflow.add_edge('T1', 'T2')
workflow.add_edge("T2", END)

# 4-4. 실행 가능한 형태로
app = workflow.compile()

# 5. 데이터 주입하여 그래프 호출 -> 그래프 순환하며 요청에 대한 처리 수행
#    데이터 형태: 공유 메모리 참조
res = app.invoke( {"msg": "랭그래프"} )
print( res )