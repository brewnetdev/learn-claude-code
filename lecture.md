# Learn Claude Code - 하네스 엔지니어링 완전 학습 가이드

> **"지능은 모델에서 온다. 하네스는 그 지능이 작동할 세계를 만든다."**
>
> 이 문서는 `learn-claude-code` 레포지토리의 12개 세션을 10단계 레벨로 재구성한 실전 학습 가이드입니다.
> 각 레벨마다 **왜 필요한지 → 핵심 개념 → 관련 소스 → 실행 방법 → 이해해야 할 것**을 정리합니다.

---

## 사전 준비: 환경 설정

### 설치

```sh
git clone https://github.com/shareAI-lab/learn-claude-code
cd learn-claude-code

# Python 가상환경 생성 및 활성화
python3.12 -m venv .venv
source .venv/bin/activate

# 의존성 설치
pip install -r requirements.txt
```

### 의존성 (`requirements.txt`)

```
anthropic>=0.25.0      # Anthropic API 클라이언트
python-dotenv>=1.0.0   # .env 파일 로딩
pyyaml>=6.0            # SKILL.md YAML frontmatter 파싱 (s05)
```

### API 키 설정

```sh
cp .env.example .env
```

`.env` 파일을 열어서 수정:

```env
ANTHROPIC_API_KEY=sk-ant-xxx    # 필수: Anthropic 콘솔에서 발급
MODEL_ID=claude-sonnet-4-6      # 필수: 사용할 모델
```

**비용을 줄이고 싶다면** Anthropic 호환 프로바이더를 사용할 수 있습니다:

| Provider | MODEL_ID | ANTHROPIC_BASE_URL |
|----------|----------|--------------------|
| Anthropic | claude-sonnet-4-6 | (기본값) |
| DeepSeek | deepseek-chat | https://api.deepseek.com/anthropic |
| GLM (Zhipu) | glm-5 | https://api.z.ai/api/anthropic |
| MiniMax | MiniMax-M2.5 | https://api.minimax.io/anthropic |
| Kimi | kimi-k2.5 | https://api.moonshot.ai/anthropic |

### 프로젝트 구조

```
learn-claude-code/
├── agents/                  # Python 구현체 (s01~s12 + s_full 캡스톤)
│   ├── s01_agent_loop.py    # Level 1: 에이전트 루프
│   ├── s02_tool_use.py      # Level 2: 도구 확장
│   ├── s03_todo_write.py    # Level 3: 계획 수립
│   ├── s04_subagent.py      # Level 4: 서브에이전트
│   ├── s05_skill_loading.py # Level 5: 스킬 로딩
│   ├── s06_context_compact.py # Level 6: 컨텍스트 압축
│   ├── s07_task_system.py   # Level 7: 태스크 시스템
│   ├── s08_background_tasks.py # Level 8: 백그라운드 실행
│   ├── s09_agent_teams.py   # Level 9a: 에이전트 팀
│   ├── s10_team_protocols.py # Level 9b: 팀 프로토콜
│   ├── s11_autonomous_agents.py # Level 9c: 자율 에이전트
│   ├── s12_worktree_task_isolation.py # Level 9d: 워크트리 격리
│   └── s_full.py            # Level 10: 전체 통합 캡스톤
├── docs/{en,zh,ja}/         # 세션별 문서 (영어, 중국어, 일본어)
├── skills/                  # 스킬 파일 (s05에서 사용)
│   ├── agent-builder/       # 에이전트 빌더 스킬
│   ├── code-review/         # 코드 리뷰 스킬
│   ├── mcp-builder/         # MCP 서버 빌더 스킬
│   └── pdf/                 # PDF 처리 스킬
├── web/                     # Next.js 인터랙티브 학습 플랫폼
└── tests/                   # 스모크 테스트
```

### 웹 플랫폼 (선택사항)

시각적으로 에이전트 흐름을 추적하고 싶다면:

```sh
cd web && npm install && npm run dev   # http://localhost:3000
```

---

## 핵심 철학: 시작하기 전에 반드시 이해할 것

### 에이전트란 무엇인가

```
에이전트 = 훈련된 모델 + 하네스(환경)
```

- **모델**: 인지, 추론, 행동하는 능력. 훈련으로 획득됨. 코드로 만들 수 없음.
- **하네스**: 모델이 실제 세계에서 작동할 수 있게 해주는 인프라.

```
하네스 = Tools(도구) + Knowledge(지식) + Observation(관찰) + Action(실행) + Permissions(권한)
```

### 에이전트가 아닌 것

드래그 앤 드롭 워크플로우 빌더, 프롬프트 체인 오케스트레이션, if-else 분기로 LLM을 연결하는 것은 에이전트가 아닙니다. 그것은 규칙 기반 파이프라인입니다.

### 하네스 엔지니어의 역할

1. **도구 구현** — 에이전트에게 손을 줌 (파일 읽기/쓰기, 셸, API 등)
2. **지식 큐레이션** — 에이전트에게 도메인 전문성을 줌 (필요할 때 로딩)
3. **컨텍스트 관리** — 에이전트에게 깨끗한 기억을 줌 (격리, 압축)
4. **권한 통제** — 에이전트에게 경계를 줌 (샌드박스, 승인 워크플로우)

---

## Level 1: 에이전트 루프 — "One loop & Bash is all you need"

> 모든 에이전트의 뼈대. 이후 모든 레벨이 이 루프 위에 쌓입니다.

### 핵심 개념

모든 AI 에이전트는 단 하나의 패턴으로 귀결됩니다:

```
while stop_reason == "tool_use":
    response = LLM(messages, tools)
    execute tools
    append results
```

```
+--------+      +-------+      +---------+
|  User  | ---> |  LLM  | ---> |  Tool   |
| prompt |      |       |      | execute |
+--------+      +---+---+      +----+----+
                    ^                |
                    |   tool_result  |
                    +----------------+
                    (loop until stop_reason != "tool_use")
```

모델이 도구를 호출하면 실행하고 결과를 돌려줌. 모델이 도구를 안 부르면 종료.
**모델이 멈추기로 결정**할 때까지 루프. 코드가 흐름을 제어하는 게 아님.

### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s01_agent_loop.py` | 구현체 (121줄) |
| `docs/en/s01-the-agent-loop.md` | 개념 문서 |

### 소스 핵심 부분 (`s01_agent_loop.py`)

```python
# 시스템 프롬프트: 에이전트의 정체성 정의
SYSTEM = f"You are a coding agent at {os.getcwd()}. Use bash to solve tasks."

# 도구 정의: bash 하나만
TOOLS = [{
    "name": "bash",
    "description": "Run a shell command.",
    "input_schema": {
        "type": "object",
        "properties": {"command": {"type": "string"}},
        "required": ["command"],
    },
}]

# 에이전트 루프: 30줄 미만
def agent_loop(messages: list):
    while True:
        response = client.messages.create(
            model=MODEL, system=SYSTEM, messages=messages,
            tools=TOOLS, max_tokens=8000,
        )
        messages.append({"role": "assistant", "content": response.content})
        # 모델이 도구를 호출하지 않으면 종료
        if response.stop_reason != "tool_use":
            return
        # 도구 실행 → 결과 수집 → messages에 추가 → 루프
        results = []
        for block in response.content:
            if block.type == "tool_use":
                output = run_bash(block.input["command"])
                results.append({"type": "tool_result",
                                "tool_use_id": block.id,
                                "content": output})
        messages.append({"role": "user", "content": results})
```

### 실행 및 실습

```sh
python agents/s01_agent_loop.py
```

**실습 1**: 파일 생성 — 에이전트가 bash를 호출하는 과정 관찰
```
s01 >> Create a file called hello.py that prints "Hello, World!"
```

**실습 2**: 정보 조회 — 루프가 한 번만 돌고 끝나는 경우
```
s01 >> What is the current git branch?
```

**실습 3**: 다단계 작업 — 루프가 여러 번 도는 경우
```
s01 >> Create a directory called test_output and write 3 files in it
```

### 이해해야 할 것

| 개념 | 설명 |
|------|------|
| `stop_reason` | LLM 응답의 종료 이유. `"tool_use"`이면 도구 호출 요청, `"end_turn"`이면 대화 종료 |
| `messages` 리스트 | 전체 대화 기록. assistant 응답과 user(tool_result)가 교대로 쌓임 |
| `tool_result` | 도구 실행 결과를 `"role": "user"`로 감싸서 다시 LLM에 전달 |
| 제어 흐름 | **모델이** 언제 도구를 부르고 언제 멈출지 결정함. 코드는 실행만 함 |

### 이 레벨에서 만들어지는 것

| Component | 내용 |
|-----------|------|
| Agent loop | `while True` + stop_reason 분기 |
| Tools | bash (1개) |
| Messages | user/assistant가 교대로 쌓이는 누적 리스트 |
| Control flow | `stop_reason != "tool_use"`이면 종료 |

---

## Level 2: 도구 확장 — "Adding a tool means adding one handler"

> 루프는 그대로. 도구만 추가하면 에이전트의 능력이 확장됩니다.

### 핵심 개념

```
+----------+      +-------+      +------------------+
|   User   | ---> |  LLM  | ---> | Tool Dispatch    |
|  prompt  |      |       |      | {                |
+----------+      +---+---+      |   bash: run_bash |
                      ^          |   read: run_read |
                      |          |   write: run_wr  |
                      +----------+   edit: run_edit |
                      tool_result| }                |
                                 +------------------+
```

**디스패치 맵 패턴**: LLM이 호출할 도구 이름(문자열)을 실제 실행할 함수로 연결하는 딕셔너리.

도구가 없거나 1개일 때는 이렇게 씁니다:
```python
# s01: 도구가 bash 하나뿐이라 하드코딩
if block.type == "tool_use":
    output = run_bash(block.input["command"])
```

도구가 4개, 10개, 24개로 늘어나면? if/elif를 계속 추가해야 합니다:
```python
# 이렇게 하면 도구 추가할 때마다 분기를 수정해야 함 (나쁜 패턴)
if block.name == "bash":
    output = run_bash(block.input["command"])
elif block.name == "read_file":
    output = run_read(block.input["path"])
elif block.name == "write_file":
    output = run_write(block.input["path"], block.input["content"])
# ... 도구가 늘어날수록 elif가 끝없이 늘어남
```

디스패치 맵은 이걸 **딕셔너리 조회 한 줄**로 해결합니다:
```python
# 디스패치 맵: {도구이름: 핸들러함수}
TOOL_HANDLERS = {
    "bash":       lambda **kw: run_bash(kw["command"]),
    "read_file":  lambda **kw: run_read(kw["path"]),
    "write_file": lambda **kw: run_write(kw["path"], kw["content"]),
}

# 실행: 이름으로 함수를 찾아서 호출 (도구가 몇 개든 이 한 줄)
handler = TOOL_HANDLERS[block.name]
output = handler(**block.input)
```

**핵심**: 새 도구를 추가할 때 루프 코드를 건드리지 않고, 딕셔너리에 한 줄만 추가하면 됩니다.

### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s02_tool_use.py` | 구현체 (151줄) |
| `docs/en/s02-tool-use.md` | 개념 문서 |
| `skills/agent-builder/references/tool-templates.py` | 도구 정의 템플릿 참고 |

### 소스 핵심 부분 (`s02_tool_use.py`)

```python
# 디스패치 맵: 도구 이름 → 핸들러 함수
TOOL_HANDLERS = {
    "bash":       lambda **kw: run_bash(kw["command"]),
    "read_file":  lambda **kw: run_read(kw["path"], kw.get("limit")),
    "write_file": lambda **kw: run_write(kw["path"], kw["content"]),
    "edit_file":  lambda **kw: run_edit(kw["path"], kw["old_text"], kw["new_text"]),
}

# 경로 샌드박싱: 작업 디렉토리 밖으로 나가지 못하게 방어
def safe_path(p: str) -> Path:
    path = (WORKDIR / p).resolve()
    if not path.is_relative_to(WORKDIR):
        raise ValueError(f"Path escapes workspace: {p}")
    return path

# 루프: s01과 완전히 동일한 구조. 달라진 건 디스패치 한 줄뿐.
for block in response.content:
    if block.type == "tool_use":
        handler = TOOL_HANDLERS.get(block.name)  # <-- 이 줄만 다름
        output = handler(**block.input) if handler else f"Unknown tool: {block.name}"
```

### 실행 및 실습

```sh
python agents/s02_tool_use.py
```

**실습 1**: bash가 아닌 전용 도구 사용 관찰
```
s02 >> Read the file agents/s01_agent_loop.py
```
→ 에이전트가 `bash`(cat) 대신 `read_file` 도구를 선택하는지 관찰

**실습 2**: 도구 연쇄 호출 관찰
```
s02 >> Create a file called test.txt with content "hello", then change it to "world"
```
→ `write_file` → `edit_file` 순서로 두 도구가 연쇄 호출됨

**실습 3**: s01과 비교
```
s02 >> Create greet.py with a greet(name) function, then add a docstring to it
```
→ write_file로 생성, edit_file로 수정. s01에서는 모두 bash로 했을 것

### 이해해야 할 것

| 개념 | 설명 |
|------|------|
| 디스패치 맵 | `TOOL_HANDLERS = {name: func}` 패턴. 도구 추가 = 딕셔너리에 항목 추가 |
| `safe_path()` | 경로 샌드박싱. `WORKDIR` 밖으로의 파일 접근을 차단하는 보안 메커니즘 |
| 도구 스키마 | `input_schema`로 각 도구의 파라미터를 JSON Schema로 정의. LLM이 이를 보고 파라미터를 구성 |
| 루프 불변성 | **agent_loop() 함수 구조가 s01과 100% 동일**. 새 도구를 추가해도 루프를 수정할 필요 없음 |

### 변경점 (s01 대비)

| Component | Before (s01) | After (s02) |
|-----------|-------------|-------------|
| Tools | 1개 (bash) | 4개 (bash, read_file, write_file, edit_file) |
| Dispatch | 하드코딩된 bash 호출 | `TOOL_HANDLERS` 딕셔너리 |
| Path safety | 없음 | `safe_path()` 샌드박스 |
| Agent loop | while + stop_reason | **변경 없음** |

---

## Level 3: 계획 수립 — "An agent without a plan drifts"

> 복잡한 작업에서 에이전트가 길을 잃지 않게 계획을 세우도록 유도합니다.

### 핵심 개념

```
+------------------+          +-----------------------+
| Agent Loop       |          | TodoManager state     |
| (s01과 동일)      |          | [ ] task A            |
| + 도구에 todo 추가 | <------> | [>] task B <- doing   |
| + nag reminder   |          | [x] task C            |
+------------------+          +-----------------------+
                                        |
                              if rounds_since_todo >= 3:
                                inject <reminder>
```

#### 왜 계획이 필요한가?

Level 1~2의 에이전트에게 "파이썬 패키지를 만들고, 테스트를 작성하고, 문서도 추가해줘"라고 하면 어떻게 될까요?
에이전트는 파일 하나 만들다가 테스트로 넘어가고, 다시 돌아와서 빠뜨린 파일을 만들고, 문서는 잊어버립니다.
**계획 없이 일하는 에이전트는 표류합니다.**

#### TodoManager — 에이전트의 체크리스트

TodoManager는 에이전트가 스스로 "할 일 목록"을 만들고 관리하는 도구입니다.
에이전트가 `todo` 도구를 호출하면 이런 상태가 만들어집니다:

```
[ ] #1: __init__.py 생성          (pending — 아직 안 함)
[>] #2: utils.py 구현             (in_progress — 지금 하는 중)
[x] #3: 디렉토리 구조 설계        (completed — 완료)
```

이 목록은 에이전트 자신이 보고 판단하는 용도입니다. "다음에 뭘 해야 하지?" → 목록을 보고 판단.

#### Nag Reminder — 부드러운 유도

에이전트가 작업에 몰두하다 보면 todo 업데이트를 잊을 수 있습니다.
하네스는 **3라운드 연속** todo 도구를 안 쓰면, tool_result에 이 메시지를 슬쩍 끼워넣습니다:

```xml
<reminder>Update your todos.</reminder>
```

강제가 아닙니다. "야, todo 좀 갱신해"라고 넌지시 알려주는 것뿐입니다.
모델이 무시할 수도 있지만, 대부분 이 힌트를 보고 todo를 업데이트합니다.

#### in_progress 1개 제한 — 멀티태스킹 방지

TodoManager는 `in_progress` 상태인 항목을 **동시에 1개만** 허용합니다.
왜? LLM은 여러 작업을 동시에 "진행 중"으로 놓으면 이것저것 왔다 갔다 하다가 하나도 제대로 못 끝냅니다.
한 번에 하나씩 끝내도록 강제하는 것이 완료율을 높이는 핵심입니다.

> **그럼 병렬 에이전트(Level 9)는?**
> Level 9에서 배우는 병렬 실행은 하나의 에이전트가 멀티태스킹하는 게 아닙니다.
> **집중하는 에이전트를 여러 개 띄우는 것**입니다.
> ```
> 에이전트 alice (스레드 1):        에이전트 bob (스레드 2):
>   [>] task A ← 이것만 집중         [>] task B ← 이것만 집중
>   자기 messages[]                  자기 messages[]
>   자기 TodoManager                 자기 TodoManager
> ```
> 각 에이전트는 여전히 한 번에 하나만 합니다. 병렬성은 에이전트 **수**로 달성합니다.

### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s03_todo_write.py` | 구현체 (212줄) |
| `docs/en/s03-todo-write.md` | 개념 문서 |

### 소스 핵심 부분 (`s03_todo_write.py`)

```python
class TodoManager:
    def update(self, items: list) -> str:
        # 최대 20개 제한
        # in_progress는 동시에 1개만 허용
        # 상태: pending / in_progress / completed
        ...

    def render(self) -> str:
        # [ ] #1: task A        (pending)
        # [>] #2: task B        (in_progress)
        # [x] #3: task C        (completed)
        # (2/3 completed)
        ...

# Nag reminder: 3라운드 연속 todo 안 쓰면 주입
rounds_since_todo = 0 if used_todo else rounds_since_todo + 1
if rounds_since_todo >= 3:
    results.append({"type": "text", "text": "<reminder>Update your todos.</reminder>"})
```

### 실행 및 실습

```sh
python agents/s03_todo_write.py
```

**실습 1**: 다단계 작업에서 계획 수립 관찰
```
s03 >> Refactor hello.py: add type hints, docstrings, and a main guard
```
→ 에이전트가 먼저 todo 리스트를 만들고, 하나씩 `[>]` → `[x]`로 진행하는 과정 관찰

**실습 2**: 복잡한 작업
```
s03 >> Create a Python package with __init__.py, utils.py, and tests/test_utils.py
```
→ 여러 파일 생성이 필요한 작업에서 계획의 효과 확인

**실습 3**: nag reminder 관찰
→ 에이전트가 도구만 계속 쓰고 todo를 갱신하지 않으면 `<reminder>` 메시지가 주입되는지 확인

### 이해해야 할 것

| 개념 | 설명 |
|------|------|
| TodoManager | 에이전트의 자체 진행 추적. 하네스가 "계획을 세워라"고 **강제하지 않고**, 도구를 제공할 뿐 |
| Nag Reminder | 부드러운 유도. 모델의 자율성을 존중하면서 방향을 잡아주는 하네스 패턴 |
| in_progress 제한 | 동시에 1개만 진행 가능. 모델이 여러 작업을 동시에 시작하여 표류하는 것을 방지 |
| 계획 vs 실행 | 계획(todo)과 실행(bash/read/write/edit)이 분리됨. 둘 다 도구일 뿐 |

### 변경점 (s02 대비)

| Component | Before (s02) | After (s03) |
|-----------|-------------|-------------|
| Tools | 4개 | 5개 (+todo) |
| Planning | 없음 | TodoManager (pending/in_progress/completed) |
| Nag injection | 없음 | 3라운드 후 `<reminder>` |
| Agent loop | 단순 디스패치 | + `rounds_since_todo` 카운터 |

---

## Level 4: 서브에이전트 — "Break big tasks down; each subtask gets a clean context"

> 탐색이나 부분 작업을 독립된 컨텍스트에서 실행하여, 부모 에이전트의 대화를 깨끗하게 유지합니다.

### 핵심 개념

```
Parent agent                     Subagent
+------------------+             +------------------+
| messages=[...]   |             | messages=[prompt] |  <-- 부모 히스토리 없는 새 컨텍스트
|                  |  dispatch   |                  |
| tool: task       | ----------> | while tool_use:  |
|   prompt="..."   |             |   call tools     |
|                  |  summary    |                  |
|   result = "..." | <---------- | return last text |
+------------------+             +------------------+
          |
Parent context stays clean.
Subagent context is discarded.
```

- **컨텍스트 격리**: 서브에이전트는 `messages=[{prompt}]`로 시작. 부모의 대화 히스토리 없이 프롬프트만 받음
- **요약만 반환**: 서브에이전트의 전체 대화는 버려지고, 마지막 텍스트만 부모에게 돌아감
- **재귀 방지**: 서브에이전트는 `task` 도구를 갖지 않음 (자식이 또 자식을 만들 수 없음)
- **파일시스템 공유**: 대화는 격리하지만, 같은 파일시스템에서 작업

### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s04_subagent.py` | 구현체 (188줄) |
| `docs/en/s04-subagent.md` | 개념 문서 |
| `skills/agent-builder/references/subagent-pattern.py` | 서브에이전트 패턴 참고 |

### 소스 핵심 부분 (`s04_subagent.py`)

```python
def run_subagent(prompt: str) -> str:
    sub_messages = [{"role": "user", "content": prompt}]  # 부모 히스토리 없이 프롬프트만
    for _ in range(30):  # 무한루프 방지
        response = client.messages.create(
            model=MODEL, system=SUBAGENT_SYSTEM, messages=sub_messages,
            tools=CHILD_TOOLS, max_tokens=8000,    # task 도구 없음
        )
        sub_messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason != "tool_use":
            break
        # ... 도구 실행 ...
    # 마지막 텍스트만 반환. 나머지 대화는 버림.
    return "".join(b.text for b in response.content if hasattr(b, "text")) or "(no summary)"
```

### 실행 및 실습

```sh
python agents/s04_subagent.py
```

**실습 1**: 탐색 작업 위임
```
s04 >> Explore this project structure and summarize what each directory contains
```
→ `task` 도구가 호출되어 서브에이전트가 탐색. 부모는 요약만 받음

**실습 2**: 독립적 서브태스크
```
s04 >> Use a subtask to read all .py files in agents/ and summarize each one
```
→ 서브에이전트가 여러 파일을 읽어도 부모 컨텍스트는 깨끗하게 유지됨

**실습 3**: 파일시스템 공유 확인
```
s04 >> Use a subtask to create a module called helper.py, then verify it exists from here
```
→ 서브에이전트가 만든 파일을 부모가 볼 수 있음

### 이해해야 할 것

| 개념 | 설명 |
|------|------|
| 컨텍스트 격리 | `messages=[{prompt}]`로 시작 (부모 히스토리 없이 프롬프트만). 부모의 대화가 오염되지 않음 |
| 요약만 반환 | 서브에이전트의 전체 추론 과정은 버리고 최종 결과만 전달 |
| CHILD_TOOLS | 부모의 도구에서 `task`를 제외한 목록. 재귀적 서브에이전트 생성 방지 |
| 안전 한계 | `for _ in range(30)` — 서브에이전트가 무한 루프에 빠지는 것 방지 |
| Claude Code와의 관계 | Claude Code의 `Agent` 도구가 바로 이 패턴 (독립 messages[], 요약 반환) |

### 변경점 (s03 대비)

| Component | Before (s03) | After (s04) |
|-----------|-------------|-------------|
| Tools | 5개 (base) | 5개 (base) + task (부모 전용) |
| Context | 단일 공유 | 부모 + 자식 격리 |
| Subagent | 없음 | `run_subagent()` 함수 |
| Return | N/A | 요약 텍스트만 |

---

## Level 5: 스킬 로딩 — "Load knowledge when you need it, not upfront"

> 도메인 지식을 시스템 프롬프트에 다 넣지 않고, 필요할 때만 로딩합니다.

### 핵심 개념

```
Layer 1 (시스템 프롬프트 — 저렴):          Layer 2 (tool_result — 온디맨드):
+--------------------------------------+   +--------------------------------------+
| Skills available:                    |   | tool_result:                         |
|   - pdf: Process PDF files...        |   | <skill>                              |
|   - code-review: Review code...      |   |   Full PDF processing instructions   |
|   - agent-builder: Design agents...  |   |   Step 1: ...                        |
+--------------------------------------+   |   Step 2: ...                        |
  ~100 tokens/skill (메뉴판)               | </skill>                             |
                                           +--------------------------------------+
                                             필요할 때만 (주문)
```

- **Layer 1**: 스킬 이름 + 설명만 시스템 프롬프트에 삽입 (토큰 절약)
- **Layer 2**: 모델이 `load_skill("pdf")`을 호출하면 전체 내용을 `tool_result`로 주입

### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s05_skill_loading.py` | 구현체 (228줄) |
| `docs/en/s05-skill-loading.md` | 개념 문서 |
| `skills/agent-builder/SKILL.md` | 에이전트 빌더 스킬 (설계 철학, 안티패턴) |
| `skills/code-review/SKILL.md` | 코드 리뷰 스킬 (보안/성능/유지보수 체크리스트) |
| `skills/mcp-builder/SKILL.md` | MCP 서버 빌더 스킬 (Python/TS 템플릿) |
| `skills/pdf/SKILL.md` | PDF 처리 스킬 (추출/생성/병합) |
| `skills/agent-builder/references/` | 참고 자료 (철학, 미니멀 에이전트, 도구 템플릿) |

### 소스 핵심 부분 (`s05_skill_loading.py`)

```python
class SkillLoader:
    def _load_all(self):
        # skills/*/SKILL.md 파일을 모두 스캔
        for f in sorted(self.skills_dir.rglob("SKILL.md")):
            text = f.read_text()
            meta, body = self._parse_frontmatter(text)  # YAML frontmatter 파싱
            name = meta.get("name", f.parent.name)
            self.skills[name] = {"meta": meta, "body": body, "path": str(f)}

    def get_descriptions(self) -> str:
        """Layer 1: 시스템 프롬프트용 짧은 설명"""
        # "  - pdf: Process PDF files..."
        ...

    def get_content(self, name: str) -> str:
        """Layer 2: tool_result로 전체 내용 반환"""
        return f"<skill name=\"{name}\">\n{skill['body']}\n</skill>"

# 시스템 프롬프트에 Layer 1 주입
SYSTEM = f"""You are a coding agent at {WORKDIR}.
Skills available:
{SKILL_LOADER.get_descriptions()}"""
```

#### 시스템 프롬프트 vs 컨텍스트 주입 — 뭐가 다른가?

이 레포에서 `SYSTEM` 변수는 API 호출의 `system=` 파라미터로 들어갑니다:

```python
response = client.messages.create(
    system=SYSTEM,       # ← 시스템 프롬프트 (API의 system 파라미터)
    messages=messages,   # ← 대화 메시지 (user/assistant 교대)
    tools=TOOLS,
)
```

**이 두 가지는 전달 경로가 다릅니다:**

| 구분 | API 파라미터 | 역할 |
|------|-------------|------|
| 시스템 프롬프트 | `system=` | 모델의 기본 지침. "너는 코딩 에이전트다" 같은 정체성 |
| 대화 메시지 | `messages=` | user/assistant 대화 기록 + tool_result |

이 레포의 s05에서는 스킬 **이름 목록**을 `system=`에, 스킬 **전체 내용**을 `messages`(tool_result)에 넣습니다.

> **실제 Claude Code에서는?**
>
> Claude Code도 동일한 구조이지만, 소스가 더 많습니다:
>
> | 전달 경로 | 내용 |
> |-----------|------|
> | `system=` (시스템 프롬프트) | Claude Code 내장 지침 (도구 사용법, 보안 규칙, 톤 등) |
> | `messages=` (컨텍스트 주입) | CLAUDE.md, Memory, MCP 서버 지침, Hooks 컨텍스트 |
>
> **CLAUDE.md는 시스템 프롬프트가 아닙니다.** `messages=`의 대화 컨텍스트로 주입됩니다.
> s05의 스킬 전체 내용이 `tool_result`로 들어가는 것과 같은 원리입니다.
> 확인하려면 프로젝트 루트의 `CLAUDE.md`나 `~/.claude/CLAUDE.md`를 직접 열어보면 됩니다.

### 스킬 파일 구조 (`skills/agent-builder/SKILL.md` 예시)

```yaml
---
name: agent-builder
description: |
  Design and build AI agents for any domain...
---

# Agent Builder

## The Core Philosophy
> The model already knows how to be an agent. Your job is to get out of the way.
...
```

### 실행 및 실습

```sh
python agents/s05_skill_loading.py
```

**실습 1**: 사용 가능한 스킬 확인
```
s05 >> What skills are available?
```
→ 시스템 프롬프트에 있는 스킬 목록 응답

**실습 2**: 스킬 로딩 관찰
```
s05 >> I want to build an agent for hotel management
```
→ `load_skill("agent-builder")` 호출 → 전체 가이드가 tool_result로 주입

**실습 3**: 코드 리뷰 스킬
```
s05 >> Review the code in agents/s01_agent_loop.py for security issues
```
→ `load_skill("code-review")` → 체크리스트 기반 리뷰

### 이해해야 할 것

| 개념 | 설명 |
|------|------|
| 2계층 주입 | Layer 1 = 메뉴판 (시스템 프롬프트), Layer 2 = 주문 (tool_result). 토큰 효율성 극대화 |
| YAML frontmatter | `---` 사이에 메타데이터 (name, description, tags). 본문과 분리 |
| 점진적 공개 | 모델은 스킬의 **존재**를 알고, **내용**은 필요할 때 가져옴 |
| 도메인 범용성 | 스킬 디렉토리에 새 SKILL.md만 추가하면 어떤 도메인이든 지식 확장 가능 |
| Claude Code와의 관계 | Claude Code의 `load_skill` / Skill 시스템이 이 패턴 |

### 변경점 (s04 대비)

| Component | Before (s04) | After (s05) |
|-----------|-------------|-------------|
| Tools | 5개 + task | 5개 + load_skill |
| System prompt | 정적 문자열 | + 스킬 설명 목록 |
| Knowledge | 없음 | `skills/*/SKILL.md` 파일 |
| Injection | 없음 | 2계층 (system + tool_result) |

---

## Level 6: 컨텍스트 압축 — "Context will fill up; you need a way to make room"

> 에이전트가 무한히 작업하려면 "전략적 망각"이 필요합니다.

### 핵심 개념

```
Every turn:
[Layer 1: micro_compact]           (매 턴, 자동)
  3턴 이전의 tool_result → "[Previous: used bash]"로 교체
  단, read_file 결과는 보존 (재참조용)
        |
        v
[Check: tokens > 50000?]
   |               |
   no              yes
   |               |
   v               v
continue    [Layer 2: auto_compact]
              전체 대화를 .transcripts/에 저장
              LLM에게 요약 요청
              messages를 [요약]으로 교체
                    |
                    v
            [Layer 3: compact tool]
              모델이 직접 compact 도구 호출
              즉시 요약 + 교체
```

### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s06_context_compact.py` | 구현체 (257줄) |
| `docs/en/s06-context-compact.md` | 개념 문서 |

### 소스 핵심 부분 (`s06_context_compact.py`)

```python
THRESHOLD = 50000          # 토큰 임계값
KEEP_RECENT = 3            # 최근 3개 tool_result는 보존
PRESERVE_RESULT_TOOLS = {"read_file"}  # read_file 결과는 항상 보존

# Layer 1: 오래된 도구 결과를 플레이스홀더로 교체
def micro_compact(messages: list) -> list:
    # 3턴 이전의 tool_result 중, read_file이 아닌 것을 축약
    result["content"] = f"[Previous: used {tool_name}]"

# Layer 2: 임계값 초과 시 전체 요약
def auto_compact(messages: list) -> list:
    # 1) .transcripts/에 전체 대화 저장 (데이터 유실 없음)
    # 2) LLM에게 요약 요청
    # 3) messages를 [요약 1개]로 교체
    return [{"role": "user", "content": f"[Compressed]\n\n{summary}"}]

# 루프에서의 사용:
def agent_loop(messages: list):
    while True:
        micro_compact(messages)              # Layer 1: 매 턴
        if estimate_tokens(messages) > THRESHOLD:
            messages[:] = auto_compact(messages)  # Layer 2: 자동
        # ... LLM 호출 ...
        if block.name == "compact":
            messages[:] = auto_compact(messages)  # Layer 3: 수동
```

### 실행 및 실습

```sh
python agents/s06_context_compact.py
```

**실습 1**: micro_compact 관찰
```
s06 >> Read every Python file in agents/ directory
```
→ 여러 파일을 읽은 후, 이전 도구 결과가 `[Previous: used bash]`로 교체되는지 관찰
→ 단, `read_file` 결과는 보존됨

**실습 2**: auto_compact 트리거
→ 계속 대화하며 파일을 읽고 수정 반복. `[auto_compact triggered]` 메시지가 뜰 때까지
→ `.transcripts/` 디렉토리에 저장된 전체 기록 확인

**실습 3**: 수동 compact
```
s06 >> Compress our conversation to save context
```
→ compact 도구 호출 → 즉시 요약 및 교체

### 이해해야 할 것

| 개념 | 설명 |
|------|------|
| 3계층 전략 | micro(매턴 자동) → auto(임계값 자동) → manual(수동). 점진적 압축 |
| read_file 보존 | 파일 내용은 재참조가 필요하므로 압축하지 않음. 나머지는 압축 가능 |
| 트랜스크립트 | 원본 대화는 디스크에 저장. 컨텍스트에서 지워져도 데이터는 유실 없음 |
| `messages[:] =` | 리스트를 in-place로 교체. 호출자의 참조가 유지됨 |
| Claude Code와의 관계 | Claude Code의 `/compact` 명령어, 자동 컨텍스트 압축이 이 패턴 |

### 변경점 (s05 대비)

| Component | Before (s05) | After (s06) |
|-----------|-------------|-------------|
| Tools | 5개 + load_skill | 5개 + compact |
| Context mgmt | 없음 | 3계층 압축 |
| Micro-compact | 없음 | 오래된 결과 → 플레이스홀더 |
| Auto-compact | 없음 | 토큰 임계값 트리거 |
| Transcripts | 없음 | `.transcripts/`에 저장 |

---

## Level 7: 태스크 시스템 — "Break big goals into small tasks, order them, persist to disk"

> Level 3의 TodoManager는 `messages` 리스트 안에만 존재합니다.
> Level 6에서 컨텍스트를 압축하면 messages가 요약으로 교체되므로, todo 목록도 같이 사라집니다.
> 해결책: **태스크를 `.tasks/task_1.json` 같은 파일로 디스크에 저장**합니다.
> 파일은 messages 밖에 있으니, 컨텍스트를 아무리 압축해도 살아남습니다.

### 핵심 개념

```
.tasks/
  task_1.json  {"id":1, "subject":"...", "status":"completed", ...}
  task_2.json  {"id":2, "blockedBy":[1], "status":"pending", ...}
  task_3.json  {"id":3, "blockedBy":[2], ...}

의존성 해소:
+----------+     +----------+     +----------+
| task 1   | --> | task 2   | --> | task 3   |
| complete |     | blocked  |     | blocked  |
+----------+     +----------+     +----------+
     |                ^
     +--- task 1 완료 → task 2의 blockedBy에서 1 제거 → task 2 unblock
```

- **파일 기반 영속화**: 태스크 하나 = JSON 파일 하나. 컨텍스트 압축과 무관하게 생존
- **의존성 그래프**: `blockedBy` 배열로 태스크 간 선후관계 정의
- **자동 unblock**: 태스크 완료 시 의존하던 태스크의 blockedBy에서 자동 제거
- **다중 에이전트 기반**: s09~s12에서 여러 에이전트가 이 태스크 보드를 공유

### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s07_task_system.py` | 구현체 |
| `docs/en/s07-task-system.md` | 개념 문서 |

### 소스 핵심 부분 (`s07_task_system.py`)

```python
class TaskManager:
    def __init__(self, tasks_dir: Path):
        self.dir = tasks_dir       # .tasks/ 디렉토리
        self.dir.mkdir(exist_ok=True)

    def create(self, subject: str, description: str = "") -> str:
        task = {
            "id": self._next_id, "subject": subject,
            "description": description,
            "status": "pending", "blockedBy": [], "owner": "",
        }
        self._save(task)  # .tasks/task_N.json으로 저장

    def update(self, task_id: int, status: str = None, ...):
        # status를 "completed"로 변경 시 → _clear_dependency 호출
        ...

    def _clear_dependency(self, completed_id: int):
        # 모든 태스크를 스캔하여 blockedBy에서 completed_id 제거
        ...
```

도구 8개: `bash`, `read_file`, `write_file`, `edit_file`, `task_create`, `task_update`, `task_list`, `task_get`

### 실행 및 실습

```sh
python agents/s07_task_system.py
```

**실습 1**: 의존성이 있는 태스크 생성
```
s07 >> Create three tasks: 1) setup database schema, 2) create API endpoints (depends on 1), 3) write integration tests (depends on 2)
```
→ `.tasks/` 디렉토리에 JSON 파일 3개 생성 확인

**실습 2**: 의존성 해소 관찰
```
s07 >> Complete task 1, then list all tasks
```
→ task 1 완료 → task 2의 blockedBy에서 1이 자동 제거됨

**실습 3**: 태스크 보드 확인
```
s07 >> List all tasks with their dependencies
```

**실습 4**: 직접 JSON 파일 확인
```sh
cat .tasks/task_1.json
```

### 이해해야 할 것

| 개념 | 설명 |
|------|------|
| 대화 안 vs 밖 | todo(s03) = 대화 안 상태 → 압축 시 소멸. task(s07) = 파일 → 영구 생존 |
| 의존성 그래프 | `blockedBy` 배열. DAG(방향 비순환 그래프) 구조 |
| 자동 unblock | `_clear_dependency()` — 완료된 태스크 ID를 모든 태스크의 blockedBy에서 제거 |
| 멀티에이전트 기반 | s09에서 팀이, s11에서 자율 에이전트가 이 태스크 보드를 읽고 작업을 가져감 |

### 변경점 (s06 대비)

| Component | Before (s06) | After (s07) |
|-----------|-------------|-------------|
| Tools | 5개 + compact | 8개 (+task_create/update/list/get) |
| Planning | 인메모리 체크리스트 | 디스크 기반 태스크 그래프 |
| Dependencies | 없음 | `blockedBy` 엣지 |
| Persistence | 압축 시 소멸 | 파일로 생존 |

---

## Level 8: 백그라운드 실행 — "Run slow operations in the background; the agent keeps thinking"

> 느린 작업이 에이전트를 블로킹하지 않도록 백그라운드에서 실행합니다.

### 핵심 개념

```
Main thread                Background thread
+-----------------+        +-----------------+
| agent loop      |        | task executes   |
| ...             |        | ...             |
| [LLM call] <---+------- | enqueue(result) |
|  ^drain queue   |        +-----------------+
+-----------------+

Timeline:
Agent ----[spawn A]----[spawn B]----[other work]----
             |              |
             v              v
          [A runs]      [B runs]        (parallel)
             |              |
             +-- notification queue --> [results injected]
```

- **BackgroundManager**: 데몬 스레드로 명령 실행 + 결과를 알림 큐에 넣음
- **drain**: 매 LLM 호출 전에 큐를 비우고 결과를 messages에 주입
- **비블로킹**: `run()` 호출 즉시 반환. 에이전트는 다른 작업 계속 가능

### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s08_background_tasks.py` | 구현체 |
| `docs/en/s08-background-tasks.md` | 개념 문서 |

### 실행 및 실습

```sh
python agents/s08_background_tasks.py
```

**실습 1**: 백그라운드 실행 + 동시 작업
```
s08 >> Run "sleep 5 && echo done" in the background, then create a file called notes.txt while it runs
```
→ 백그라운드 작업이 실행되는 동안 에이전트가 다른 작업을 계속하는지 관찰

**실습 2**: 여러 백그라운드 작업
```
s08 >> Start 3 background tasks: "sleep 2 && echo first", "sleep 4 && echo second", "sleep 6 && echo third". Then check their status.
```

도구 6개: `bash`, `read_file`, `write_file`, `edit_file`, `background_run`, `check_background`

### 이해해야 할 것

| 개념 | 설명 |
|------|------|
| 데몬 스레드 | `threading.Thread(daemon=True)` — 메인 프로세스 종료 시 자동 정리 |
| 알림 큐 | `queue.Queue()` — 스레드 안전한 결과 전달 통로 |
| drain 패턴 | 매 LLM 호출 전에 큐의 모든 완료 알림을 꺼내서 messages에 주입 |
| 비블로킹 | `run()` 즉시 반환. 결과는 나중에 큐를 통해 도착 |

### 변경점 (s07 대비)

| Component | Before (s07) | After (s08) |
|-----------|-------------|-------------|
| Tools | 8개 | 6개 (base + background_run + check) |
| Execution | 블로킹만 | 블로킹 + 백그라운드 스레드 |
| Notification | 없음 | Queue로 결과 전달 |
| Concurrency | 없음 | 데몬 스레드 |

---

## Level 9: 멀티에이전트 시스템 — 팀, 프로토콜, 자율성, 격리

> 하나의 에이전트로 부족할 때, 여러 에이전트가 협업하는 구조.
> 이 레벨은 4개의 세션(s09~s12)을 포괄합니다. 난이도가 급격히 올라가는 구간입니다.

### Level 9a: 에이전트 팀 (s09) — "When the task is too big for one, delegate to teammates"

#### spawn이란?

**spawn = 새 에이전트를 생성하여 별도 스레드에서 실행시키는 것**입니다.
프로세스나 스레드를 "낳는다(spawn)"는 프로그래밍 용어입니다.

```
리더가 "spawn alice as coder"라고 하면:
1. alice라는 이름의 새 에이전트를 만듬
2. alice 전용 스레드를 시작
3. alice는 그 스레드 안에서 자기만의 agent_loop()를 돌림
4. alice 전용 인박스 파일(alice.jsonl)이 생성됨
```

#### s04 서브에이전트와 뭐가 다른가?

```
s04 서브에이전트:  spawn → 작업 → 요약 반환 → 소멸
                  일회용. 작업 끝나면 사라짐. 부모가 결과 기다림(블로킹).

s09 팀메이트:     spawn → 작업 → idle → 작업 → ... → shutdown
                  영속적. 작업 끝나도 살아있음. 다음 메시지 올 때까지 대기.
```

서브에이전트는 택배 기사(배달 끝나면 사라짐), 팀메이트는 같은 사무실 동료(계속 자리에 있음)입니다.

#### 전체 흐름: 팀 구성 → 통신 → 작업

**1단계: 팀 구성 파일** — 누가 팀에 있는지 기록

```
.team/config.json
{
  "team_name": "default",
  "members": [
    {"name": "alice", "role": "coder", "status": "idle"},
    {"name": "bob",   "role": "tester", "status": "idle"}
  ]
}
```
spawn할 때마다 이 파일에 멤버가 추가됩니다.

**2단계: 인박스 파일** — 각 팀원에게 메시지를 보내는 통로

```
.team/inbox/
  alice.jsonl    ← alice에게 보낸 메시지가 한 줄씩 쌓임
  bob.jsonl      ← bob에게 보낸 메시지가 한 줄씩 쌓임
  lead.jsonl     ← 리더(사용자 에이전트)에게 온 메시지
```

**3단계: 메시지 보내기** — 파일에 한 줄 추가

```python
# send_message("alice", "fix the auth bug") 하면:
open("alice.jsonl", "a").write(msg + "\n")   # append 모드로 한 줄 추가
```
이메일 보내는 것과 같습니다. alice가 안 읽어도 파일에 쌓여 있습니다.

**4단계: 메시지 읽기** — 파일을 읽고 비우기 (drain)

```python
# alice가 read_inbox() 하면:
msgs = [json.loads(line) for line in alice.jsonl]  # 전부 읽기
open("alice.jsonl", "w").close()                    # 파일 비우기
```
우편함에서 편지를 꺼내면 우편함이 비워지는 것과 같습니다.

**5단계: 작업 실행** — alice는 메시지를 받으면 자기 agent_loop에서 작업

```
리더 ──send_message("alice", "fix auth bug")──→ alice.jsonl
                                                    │
alice 스레드: read_inbox() → 메시지 발견             │
              → LLM 호출 → 도구 사용 → 작업 완료    │
              → send_message("lead", "done!")  ──→ lead.jsonl
                                                    │
리더: read_inbox() → "done!" 확인                    │
```

#### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s09_agent_teams.py` | 구현체 |
| `docs/en/s09-agent-teams.md` | 개념 문서 |

#### 실행 및 실습

```sh
python agents/s09_agent_teams.py
```

```
s09 >> Spawn a teammate named alice with role "coder"
s09 >> Spawn a teammate named bob with role "tester"
s09 >> Send alice a message: "implement a fibonacci function in fib.py"
s09 >> Broadcast "status update: phase 1 complete" to all teammates
```

**REPL 명령어**: 에이전트 실행 시 나오는 입력창(`s09 >>`)을 REPL이라고 합니다.
REPL = **R**ead(입력 읽기) → **E**val(실행) → **P**rint(결과 출력) → **L**oop(반복).
`/`로 시작하는 입력은 LLM에 보내지 않고 하네스가 직접 처리하는 단축키입니다.

| 명령어 | 하는 일 |
|--------|---------|
| `/team` | `.team/config.json`의 팀원 목록 출력 |
| `/inbox` | 리더 인박스(lead.jsonl) 확인 |

도구 9개: base 4 + `spawn_teammate`, `list_teammates`, `send_message`, `read_inbox`, `broadcast`

---

### Level 9b: 팀 프로토콜 (s10) — "Teammates need shared communication rules"

#### 핵심 개념

```
Shutdown 프로토콜:                    Plan Approval 프로토콜:

Lead                  Teammate       Teammate              Lead
+----------------+    +----------+  +----------------+    +----------+
| shutdown_req   | -> | 수신     |  | plan_request   | -> | 검토     |
| {request_id:   |    | 판단     |  | {request_id:   |    | 승인?    |
|  "abc"}        |    | 응답     |  |  "xyz"}        |    | 응답     |
+----------------+    +----+-----+  +----------------+    +----+-----+
                           |                                    |
                           v                                    v
                  shutdown_response              plan_approval_response
                  {request_id:"abc",             {request_id:"xyz",
                   approve: true}                 approve: false}

공통 FSM: pending → approved | rejected
핵심: request_id로 요청-응답을 연결 (correlation)
```

#### 핵심 개념 설명

- **request_id 상관**: 리더가 "alice 종료해줘"라고 보내면 고유 ID(예: `"abc"`)가 붙습니다.
  alice가 응답할 때도 같은 ID를 붙여 보내서, 어떤 요청에 대한 응답인지 매칭합니다.
  여러 요청이 동시에 날아가도 섞이지 않습니다.

- **FSM (Finite State Machine, 유한 상태 머신)**: 정해진 상태들 사이를 규칙에 따라 이동하는 구조.
  여기서는 상태가 딱 3개입니다:
  ```
  pending ──(승인)──→ approved
     │
     └──(거부)──→ rejected
  ```
  자판기처럼 "돈 없음 → 돈 넣음 → 음료 나옴" 같은 고정된 흐름입니다.
  코드에서는 `shutdown_requests[request_id]["status"]` 값이 바뀌는 것이 전부입니다.

- **2가지 프로토콜이 동일한 패턴**: shutdown(종료 요청)과 plan approval(계획 승인)이
  둘 다 "request_id 발급 → pending → approved/rejected" 같은 구조.
  패턴 하나만 이해하면 둘 다 이해됩니다.

#### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s10_team_protocols.py` | 구현체 |
| `docs/en/s10-team-protocols.md` | 개념 문서 |

#### 실행 및 실습

```sh
python agents/s10_team_protocols.py
```

```
s10 >> Spawn alice as a coder, then request her shutdown
s10 >> Spawn bob, have him submit a plan for review, then approve it
```

도구 12개: s09의 9개 + `shutdown_request`, `shutdown_response`, `plan_approval`

---

### Level 9c: 자율 에이전트 (s11) — "Teammates scan the board and claim tasks themselves"

#### 핵심 개념

```
Teammate lifecycle:
+-------+
| spawn |
+---+---+
    |
    v
+-------+  tool_use    +-------+
| WORK  | <----------- |  LLM  |
+---+---+              +-------+
    |
    | stop_reason != tool_use
    v
+--------+
| IDLE   | 5초마다 폴링, 최대 60초
+---+----+
    |
    +---> check inbox → 메시지 있음? → WORK로 복귀
    |
    +---> scan .tasks/ → 미할당+미차단 태스크 발견? → claim → WORK로 복귀
    |
    +---> 60초 timeout → 자동 shutdown
```

- **자동 태스크 클레임**: 리더가 지시하지 않아도 팀원이 태스크 보드를 스캔하고 작업을 가져감
- **WORK/IDLE 2단계**: 작업 완료 → idle → 인박스/태스크 확인 → 작업 재개 or 종료
- **Identity 재주입**: 컨텍스트 압축 후 팀원이 자기 역할을 잊지 않도록 정체성 블록 재삽입

#### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s11_autonomous_agents.py` | 구현체 |
| `docs/en/s11-autonomous-agents.md` | 개념 문서 |

#### 실행 및 실습

```sh
python agents/s11_autonomous_agents.py
```

```
s11 >> Create 3 tasks: implement auth, write tests, update docs
s11 >> Spawn alice as "coder" and bob as "tester"
```
→ alice와 bob이 자동으로 태스크 보드를 스캔하고 작업을 가져가는 과정 관찰

**REPL 명령어란?** 에이전트 프롬프트(`s11 >>`)에서 `/`로 시작하는 특수 명령어입니다.
LLM에게 보내는 게 아니라, 하네스가 직접 처리하는 단축키입니다.

| 명령어 | 하는 일 |
|--------|---------|
| `/tasks` | `.tasks/` 디렉토리의 태스크 목록 출력 (상태, 소유자 포함) |
| `/team` | `.team/config.json`의 팀원 목록 출력 (이름, 역할, working/idle 상태) |

도구 14개: s10의 12개 + `idle`, `claim_task`

---

### Level 9d: 워크트리 격리 (s12) — "Each works in its own directory, no interference"

#### 핵심 개념

```
Control Plane (제어)              Execution Plane (실행)
.tasks/                           .worktrees/
  task_12.json                      index.json
  {                                 {
    "id": 12,                         "worktrees": [{
    "subject": "Auth refactor",         "name": "auth-refactor",
    "status": "in_progress",            "path": ".worktrees/auth-refactor",
    "worktree": "auth-refactor"  ←bind→ "branch": "wt/auth-refactor",
  }                                     "task_id": 12,
                                        "status": "active"
                                      }]
                                    }

각 에이전트가 독립된 git worktree에서 작업 → 파일 충돌 없음
```

- **태스크-워크트리 바인딩**: 태스크에 `worktree` 필드, 워크트리에 `task_id` 필드로 양방향 연결
- **git worktree**: 하나의 레포에서 여러 작업 디렉토리를 동시에 운영
- **EventBus**: `.worktrees/events.jsonl`에 생애주기 이벤트 기록 (관찰 가능성)
- **상태 머신**: Task(pending→in_progress→completed), Worktree(absent→active→removed|kept)

#### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s12_worktree_task_isolation.py` | 구현체 |
| `docs/en/s12-worktree-task-isolation.md` | 개념 문서 |

#### 실행 및 실습

```sh
python agents/s12_worktree_task_isolation.py
```

```
s12 >> Create tasks for "backend auth refactor" and "frontend login page"
s12 >> Create worktree "auth-refactor" for task 1
s12 >> Run "git status --short" in worktree "auth-refactor"
s12 >> List all worktrees and inspect events
```

도구 16개: base 4 + task 4 (`task_create/list/get/update`) + `task_bind_worktree` + worktree 7 (`worktree_create/list/status/run/remove/keep/events`)

### Level 9 전체 이해해야 할 것

| 개념 | 세션 | 설명 |
|------|------|------|
| 영속적 팀원 vs 일회용 서브에이전트 | s09 | spawn→idle→work→idle (영속) vs spawn→work→return→소멸 (일회) |
| JSONL 메일박스 | s09 | 파일 기반 비동기 통신. append-only 쓰기, drain 읽기 |
| request_id correlation | s10 | 요청-응답을 고유 ID로 연결하는 패턴 |
| FSM (유한 상태 머신) | s10 | pending → approved/rejected. 모든 프로토콜의 공통 패턴 |
| 자동 클레임 | s11 | 리더 지시 없이 팀원이 태스크 보드를 스캔하고 작업 가져감 |
| Identity 재주입 | s11 | 컨텍스트 압축 후 역할/정체성 정보를 다시 넣어주는 패턴 |
| 워크트리 격리 | s12 | git worktree로 각 에이전트에 독립 작업 디렉토리 제공 |
| 이벤트 버스 | s12 | 생애주기 이벤트를 JSONL로 기록하여 관찰 가능성 확보 |

---

## Level 10: 전체 통합 캡스톤 — "All mechanisms combined"

> s01~s11의 모든 메커니즘이 하나로 합쳐진 완성체.

### 핵심 개념

```
+------------------------------------------------------------------+
|                        FULL AGENT                                 |
|                                                                   |
|  System prompt (s05 skills, task-first + optional todo nag)      |
|                                                                   |
|  Before each LLM call:                                            |
|  +--------------------+  +------------------+  +--------------+  |
|  | Microcompact (s06) |  | Drain bg (s08)   |  | Check inbox  |  |
|  | Auto-compact (s06) |  | notifications    |  | (s09)        |  |
|  +--------------------+  +------------------+  +--------------+  |
|                                                                   |
|  Tool dispatch (s02 pattern):                                     |
|  +--------+----------+----------+---------+-----------+          |
|  | bash   | read     | write    | edit    | TodoWrite |          |
|  | task   | load_sk  | compress | bg_run  | bg_check  |          |
|  | t_crt  | t_get    | t_upd    | t_list  | spawn_tm  |          |
|  | list_tm| send_msg | rd_inbox | bcast   | shutdown  |          |
|  | plan   | idle     | claim    |         |           |          |
|  +--------+----------+----------+---------+-----------+          |
|                                                                   |
|  Subagent (s04):  spawn → work → return summary                  |
|  Teammate (s09):  spawn → work → idle → auto-claim (s11)        |
|  Shutdown (s10):  request_id handshake                            |
|  Plan gate (s10): submit → approve/reject                         |
+------------------------------------------------------------------+
```

### 관련 소스

| 파일 | 설명 |
|------|------|
| `agents/s_full.py` | 캡스톤 구현체 (모든 메커니즘 통합) |

### 통합 구조

| 세션 원본 | s_full에서의 역할 |
|-----------|-------------------|
| s01 Agent Loop | `agent_loop()` — 불변의 핵심 루프 |
| s02 Tool Use | `TOOL_HANDLERS` — 23개 도구 디스패치 맵 |
| s03 TodoWrite | `TodoManager` — 계획 추적 + nag reminder |
| s04 Subagent | `run_subagent()` — 컨텍스트 격리 실행 |
| s05 Skills | `SkillLoader` — 2계층 지식 주입 |
| s06 Compact | `microcompact()` + `auto_compact()` — 3계층 압축 |
| s07 Tasks | `TaskManager` — 파일 기반 태스크 그래프 |
| s08 Background | `BackgroundManager` — 데몬 스레드 + 알림 큐 |
| s09 Teams | `MessageBus` + `TeammateManager` — JSONL 메일박스 |
| s10 Protocols | `shutdown_requests` + `plan_requests` — FSM 핸드셰이크 |
| s11 Autonomous | `idle` + `claim_task` — 자율 태스크 클레임 |

### 매 LLM 호출 전 파이프라인

```python
# 1. Layer 1 압축 (s06)
microcompact(messages)

# 2. 토큰 임계값 확인 → Layer 2 압축 (s06)
if estimate_tokens(messages) > TOKEN_THRESHOLD:
    messages[:] = auto_compact(messages)

# 3. 백그라운드 알림 drain (s08)
for note in bg_manager.drain_notifications():
    messages[-1]["content"].append(note)

# 4. 인박스 확인 (s09)
inbox_msgs = message_bus.read_inbox("lead")
if inbox_msgs:
    messages[-1]["content"].append(inbox_summary)

# 5. LLM 호출
response = client.messages.create(...)
```

### 실행 및 실습

```sh
python agents/s_full.py
```

**REPL 명령어:**
- `/compact` — 수동 컨텍스트 압축
- `/tasks` — 전체 태스크 보드
- `/team` — 팀원 목록 + 상태
- `/inbox` — 리더 인박스 확인

**실습 1**: 전체 워크플로우
```
s_full >> Create a task board: 1) implement user model, 2) create API routes (depends on 1), 3) write tests (depends on 2)
s_full >> Spawn alice as "backend-coder" and bob as "tester"
```
→ 태스크 생성, 팀 구성, 자율 클레임, 팀 통신이 모두 작동하는지 관찰

**실습 2**: REPL 명령어 활용
```
/tasks    → 태스크 보드 확인
/team     → 팀원 상태 확인
/inbox    → 리더에게 온 메시지 확인
/compact  → 컨텍스트 정리
```

### 이해해야 할 것

이 파일을 읽을 때 확인할 핵심 질문:

1. **루프가 s01과 같은가?** — 네. `while True` + `stop_reason` 분기. 변하지 않음.
2. **메커니즘은 어디에 추가됐는가?** — 루프 **안**의 LLM 호출 전(압축, drain, inbox)과 도구 디스패치 맵.
3. **메커니즘 간 의존성은?** — micro_compact → auto_compact → drain → inbox → LLM 호출 순서.
4. **도구 개수가 왜 23개인가?** — s01의 1개에서 각 세션마다 메커니즘별 도구가 추가된 결과.

---

## 학습 로드맵 요약

```
             설치 (15분)
               |
    Level 1: 에이전트 루프 (30분)     ← 모든 것의 기반
               |
    Level 2: 도구 확장 (30분)         ← 루프 불변, 도구만 추가
               |
    Level 3: 계획 수립 (45분)         ← 표류 방지
               |
    Level 4: 서브에이전트 (45분)      ← 컨텍스트 격리
               |
    Level 5: 스킬 로딩 (30분)         ← 온디맨드 지식
               |
    Level 6: 컨텍스트 압축 (45분)     ← 무한 세션
               |
    Level 7: 태스크 시스템 (45분)     ← 영속적 상태
               |
    Level 8: 백그라운드 실행 (30분)   ← 비블로킹
               |
    Level 9: 멀티에이전트 (2~3시간)   ← 팀/프로토콜/자율/격리
       |     |     |     |
      9a    9b    9c    9d
     팀   프로토콜 자율  워크트리
               |
    Level 10: 캡스톤 (1시간)          ← 전체 통합
```

### 매 레벨마다 이 순서로

1. **모토 읽기** — 이 문서 각 레벨 상단의 인용구
2. **문서 읽기** — `docs/en/sXX-*.md` (개념, 다이어그램, 변경점 표)
3. **코드 읽기** — `agents/sXX_*.py` (파일 상단 ASCII 다이어그램 → 핵심 클래스/함수)
4. **실행하기** — 이 문서의 "실행 및 실습" 따라하기
5. **비교하기** — 이전 레벨과 코드 diff. 루프가 변했는지? 뭐가 추가됐는지?

### 이 레포를 넘어서

학습 완료 후 활용 방향:

| 방향 | 설명 |
|------|------|
| **나만의 도메인 에이전트** | s02의 `TOOL_HANDLERS`에 당신의 도메인 도구를 추가 |
| **나만의 스킬** | `skills/` 디렉토리에 SKILL.md 작성 (YAML frontmatter + 본문) |
| **교육 자료** | 3개 국어 문서 + 웹 플랫폼으로 완성된 교육 콘텐츠 |
| **프로덕션 적용** | Kode CLI, Kode Agent SDK로 실제 배포 |

### 핵심 원칙 (모든 레벨을 관통하는 불변 진리)

1. **모델이 에이전트다** — 코드는 루프를 돌릴 뿐
2. **루프는 변하지 않는다** — s01부터 s_full까지 동일한 while + stop_reason
3. **도구가 능력을 만든다** — 도구 추가 = 딕셔너리에 항목 추가
4. **지식은 온디맨드** — 시스템 프롬프트에 다 넣지 말고, 필요할 때 로딩
5. **컨텍스트는 보호 대상** — 격리(서브에이전트), 압축(compact), 영속화(task)
6. **모델을 믿어라** — 워크플로우를 강제하지 말고, 도구를 주고 판단하게 하라

---

### 이 레포에 없는 것 — 하네스 vs 오케스트레이션의 차이

이 레포를 학습하다 보면 "planner-generator-evaluator 3 에이전트 구조"나
"LangGraph 스타일 DAG 워크플로우" 같은 패턴이 왜 없는지 궁금할 수 있습니다.
**의도적으로 없습니다.** 이 레포의 철학과 그 패턴들은 근본적으로 다릅니다.

#### 오케스트레이션 방식 (이 레포가 가르치지 않는 것)

```
코드가 흐름을 제어:
  1단계: planner 에이전트 호출 → 계획 생성
  2단계: generator 에이전트 호출 → 결과 생성
  3단계: evaluator 에이전트 호출 → 평가
  4단계: 통과 안 되면 2단계로 돌아감
```

코드가 "먼저 계획해, 그 다음 생성해, 그 다음 평가해"라고 **흐름을 강제**합니다.
각 단계에 별도의 프롬프트, 별도의 LLM 호출, 코드로 연결된 파이프라인.
이것은 에이전트가 아니라 **프롬프트 체인**입니다.

#### 하네스 방식 (이 레포가 가르치는 것)

```
모델이 흐름을 결정:
  하네스: 도구를 제공하고, 컨텍스트를 관리하고, 루프를 돌림
  모델: 스스로 계획하고(todo), 실행하고(bash/write), 결과를 보고 판단
  코드는 모델이 요청한 도구를 실행할 뿐, 흐름을 지시하지 않음
```

| 역할 | 오케스트레이션 | 하네스 (이 레포) |
|------|---------------|-----------------|
| 계획 | planner 에이전트를 코드가 별도 호출 | 모델이 `todo` 도구로 스스로 계획 (Level 3) |
| 생성 | generator 에이전트를 코드가 별도 호출 | 모델이 `bash/write/edit`로 직접 실행 (Level 2) |
| 평가 | evaluator 에이전트를 코드가 별도 호출 | 모델이 결과를 보고 스스로 판단 (루프가 계속 돌기 때문) |
| 위임 | 코드가 어떤 에이전트에게 보낼지 라우팅 | 모델이 `task` 도구로 서브에이전트에게 위임 (Level 4) |

이 레포의 멀티에이전트(Level 9)에서도 역할을 **코드가 강제하지 않습니다.**
팀원에게 "너는 coder야"라고 시스템 프롬프트로 알려주면, 모델이 알아서
그 역할에 맞게 행동합니다. 흐름을 코드로 고정하는 게 아니라, 모델이 판단하게 합니다.

README 원문이 이 입장을 명확히 밝힙니다:

> *"Prompt plumbing agents are the fantasy of programmers who don't train models.*
> *They attempt to brute-force intelligence by stacking procedural logic —*
> *massive rule trees, node graphs, chain-of-prompt waterfalls —*
> *and praying that enough glue code will somehow emergently produce autonomous behavior.*
> *It won't. You cannot engineer your way to agency. Agency is learned, not programmed."*

**요약**: 이 레포에 planner/generator/evaluator 구조가 없는 이유는
"빠뜨린 것"이 아니라, **그게 에이전트가 아니라고 보기 때문**입니다.
모델이 이미 계획, 생성, 평가 능력을 갖고 있으므로,
코드가 할 일은 그 능력이 발현될 환경(하네스)을 만드는 것뿐입니다.
