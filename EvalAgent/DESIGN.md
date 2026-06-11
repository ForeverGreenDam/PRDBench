# EvalAgent 智能体设计文档

## 一、概述

EvalAgent 是一个基于 **Google ADK (Agent Development Kit)** 构建的代码质量评估智能体，用于自动执行测试计划并对被测代码进行打分。其核心能力是：接收一个结构化的测试计划（JSON 格式），按照测试计划逐条执行测试用例，观察程序的运行结果，给出 0/1/2 的评分并生成结构化报告。

### 1.1 设计目标

- **自动化评估**：替代人工逐条执行测试计划，大幅提高评估效率
- **多类型测试支持**：同时支持 CLI 交互测试、单元测试、文件生成比对测试
- **安全隔离**：在沙箱环境中运行被测代码，不修改任何被测文件
- **结构化输出**：输出标准的 JSON 报告，便于下游系统消费

### 1.2 技术栈

| 层次 | 技术选型 |
|------|---------|
| Agent 框架 | Google ADK (`LlmAgent` + `LoopAgent`) |
| LLM 接入 | LiteLlm（兼容 OpenAI 协议的自定义 wrapper） |
| 模型 | Gemini 2.5 Pro / Claude 3.7 Sonnet |
| 进程交互 | pexpect（伪终端驱动） |
| MCP 服务 | aiohttp（HTTP 服务） |
| 部署 | tmux + adk api_server |

---

## 二、系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                      调用层 (Evaluation/)                        │
│                                                                  │
│  Evaluation_infer.sh                                             │
│    └─ start_adk_server.sh                                       │
│         ├─ 启动 MCP 后端服务 (Python解释器 + 文件操作)             │
│         └─ 启动 ADK API Server                                  │
│                                                                  │
│  generate_code.py                                                │
│    ├─ POST /apps/code_eval_agent/.../sessions (创建会话)         │
│    └─ POST /run                                  (发送测试计划)   │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP REST
┌────────────────────────────▼────────────────────────────────────┐
│                   智能体核心 (code_eval_agent/)                    │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  agent.py                                                    ││
│  │  ┌─────────────────────┐  ┌──────────────────────────────┐  ││
│  │  │  LocalCodeAgentSystem│  │  code_agent_loop             │  ││
│  │  │  ┌───────────────┐  │  │  ┌────────────────────────┐  │  ││
│  │  │  │   LlmAgent    │  │  │  │     LoopAgent          │  │  ││
│  │  │  │ - model       │  │  │  │  - sub_agents=[agent]  │  │  ││
│  │  │  │ - instruction │──┼──┼──│  - max_iterations=10    │  │  ││
│  │  │  │ - tools       │  │  │  │  - 循环直到 exit_loop  │  │  ││
│  │  │  └───────────────┘  │  │  └────────────────────────┘  │  ││
│  │  └─────────────────────┘  └──────────────────────────────┘  ││
│  │                                                              ││
│  │  ┌──────────────────────────────────────────────────────────┐││
│  │  │  mcp_tools.py — 工具函数集合                               │││
│  │  │  ┌──────────┬──────────────┬────────────┬──────────────┐ │││
│  │  │  │ 文件操作  │  Shell交互   │   Judge    │   辅助工具    │ │││
│  │  │  │ read     │ start_shell  │ 模拟用户   │ exit_loop    │ │││
│  │  │  │ write    │ run_shell    │ 交互测试   │ deal_graph   │ │││
│  │  │  │ delete   │ kill_shell   │            │ list_ws      │ │││
│  │  │  └──────────┴──────────────┴────────────┴──────────────┘ │││
│  │  └──────────────────────────────────────────────────────────┘││
│  └─────────────────────────────────────────────────────────────┘│
└────────────────────────────┬────────────────────────────────────┘
                             │ pexpect / subprocess
┌────────────────────────────▼────────────────────────────────────┐
│                   基础服务层 (MCP Servers)                        │
│                                                                  │
│  ┌─────────────────────────┐  ┌───────────────────────────────┐ │
│  │  PythonInterpreterMCP   │  │  FileOperationsMCP            │ │
│  │  Port: 9001             │  │  Port: 8002                   │ │
│  │  - /execute (执行代码)    │  │  - /read (读取文件)           │ │
│  │  - /health (健康检查)    │  │  - /write (写入文件)          │ │
│  │  - /interactive (WS)    │  │  - /list (列出文件)           │ │
│  └─────────────────────────┘  │  - /health (健康检查)         │ │
│                               └───────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                   增强层 (Wrappers)                               │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  lite_llm_wrapper.py — LiteLlmWithSleep                     ││
│  │  - Token 预算管理 (按 session 追踪，500万上限)                ││
│  │  - 上下文压缩 (XML state_snapshot 摘要)                      ││
│  │  - 会话时间限制 (默认30分钟)                                  ││
│  │  - 自动重试 (最多4次)                                        ││
│  └─────────────────────────────────────────────────────────────┘│
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  mcp_retry_wrapper.py — MCP 容错层                          ││
│  │  - RobustMcpSessionManager (指数退避重试)                    ││
│  │  - RobustMcpToolset (工具获取降级)                           ││
│  │  - Monkey Patch (透明替换原生 MCP 类)                        ││
│  └─────────────────────────────────────────────────────────────┘│
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  shell_tool.py — 交互式 Shell 会话管理                       ││
│  │  - pexpect 伪终端驱动                                        ││
│  │  - session 注册表 (支持多会话并发)                            ││
│  │  - 三态返回: waiting / finished / output                     ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 文件结构

```
EvalAgent/
├── ai_http_server.py              # Flask 演示服务器 (测试用)
├── example_usage.py               # LiteLlmWithSleep 使用示例
├── lite_llm_wrapper.py            # LLM 增强封装 (Token管理/压缩/早停)
├── robust_lite_llm_wrapper.py     # 增强版 LLM 封装 (JSON修复)
├── mcp_retry_wrapper.py           # MCP 容错与重试机制
├── mcp_fix_guide.md               # MCP 连接问题排查指南
├── run_cli.py                     # CLI 入口
│
└── code_eval_agent/               # 智能体主包
    ├── __init__.py
    ├── agent.py                   # ★ 核心: Agent 定义 + System Prompt
    ├── config.py                  # 模型配置 / 端口 / 工作区 / 安全策略
    ├── main.py                    # CLI 入口 (交互模式/单任务模式)
    ├── mcp_config.py              # MCP 服务 URL 配置
    ├── mcp_servers.py             # MCP 服务端实现 (Python解释器/文件操作)
    ├── mcp_tools.py               # ★ 工具函数集合 (10+ 工具)
    ├── shell_tool.py              # ★ 交互式 Shell 管理 (pexpect)
    ├── interative_shell.py        # shell_tool 的副本
    ├── tools_definitions.py       # 工具 Schema 定义
    ├── shell_integration_example.py # Shell 集成示例
    ├── start.sh                   # 启动脚本
    └── README.md                  # 使用文档
```

---

## 三、核心设计详解

### 3.1 Agent 双重封装模式

EvalAgent 采用 **双层 Agent** 架构：

```
┌──────────────────────────────────────┐
│           LoopAgent                   │
│  max_iterations = 10                  │
│                                       │
│  ┌────────────────────────────────┐  │
│  │        LlmAgent                 │  │
│  │  - 单次 LLM 推理                 │  │
│  │  - 工具调用 & 结果观察            │  │
│  │  - 返回文本响应                   │  │
│  └────────────────────────────────┘  │
│                                       │
│  迭代 1: 理解 → 准备 → 执行测试1       │
│  迭代 2: 验证测试1 → 报告测试1         │
│  迭代 3: 理解 → 准备 → 执行测试2       │
│  迭代 4: 验证测试2 → 报告测试2         │
│  ...                                  │
│  迭代 N: exit_loop() 终止             │
└──────────────────────────────────────┘
```

**设计理由**：
- `LlmAgent` 负责单次推理，执行一次"思考-行动-观察"循环
- `LoopAgent` 包裹它实现多轮迭代，Agent 可以在一个任务中反复调用工具、观察结果、调整策略
- 通过 `exit_loop` 工具或 `max_iterations` 控制循环终止

关键代码：

```python
# agent.py
self.agent = LlmAgent(
    name="local_code_agent",
    model=model,
    instruction="...",    # system prompt
    tools=ALL_TOOLS,      # 工具列表
)

# 外层循环包装
code_agent_loop = LoopAgent(
    name="code_agent_loop",
    sub_agents=[self.agent],
    max_iterations=MAX_ITERATIONS,  # 10
)
```

### 3.2 System Prompt 设计

System prompt 是 EvalAgent 行为的核心控制器，约 320 行，精心组织了以下几个层次：

```
┌─────────────────────────────────────────┐
│           Layer 1: 角色定义               │
│  "interactive CLI agent specializing     │
│   in software QA automation"             │
├─────────────────────────────────────────┤
│           Layer 2: 核心原则 (6条)          │
│  - 遵守项目惯例                            │
│  - 不假设库可用性                          │
│  - 使用绝对路径                            │
│  - 不修改被测代码                          │
│  - 结构化 JSON 报告                        │
│  - 测试隔离                                │
├─────────────────────────────────────────┤
│           Layer 3: 6步工作流               │
│  Understand → Prepare → Execute →        │
│  Verify → Report → Ambiguity Handling    │
├─────────────────────────────────────────┤
│           Layer 4: 测试类型路由            │
│  shell_interaction → judge 工具           │
│  unit_test         → run_interactive_shell│
│  file_comparison   → run_interactive_shell│
│                      + deal_graph         │
├─────────────────────────────────────────┤
│           Layer 5: 操作规范                │
│  - 风格: 专业、直接、简洁                   │
│  - 安全: 不泄露密钥、不修改代码             │
│  - 工具: 路径/命令/会话的使用方式            │
├─────────────────────────────────────────┤
│           Layer 6: 工具 Schema             │
│  内嵌完整的 OpenAPI 风格工具定义            │
│  (让 LLM 理解每个工具的参数和用途)          │
├─────────────────────────────────────────┤
│           Layer 7: Few-Shot 示例          │
│  约100行完整示例，覆盖3种测试类型           │
│  展示完整的"理解→执行→打分→报告"流程        │
└─────────────────────────────────────────┘
```

**设计亮点**：
- 在 System Prompt 中嵌入完整的工具定义 Schema（第137-261行），让 LLM 精确理解每个工具的参数类型和用途，减少工具调用错误
- 使用约100行的逐步骤示例展示完整的评估流程，Few-Shot 方式极大提高了 LLM 的行为一致性

### 3.3 6步评估工作流

这是 EvalAgent 的核心执行范式，每一个测试用例都必须严格经过这6个步骤：

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ 1.理解   │───▶│ 2.准备   │───▶│ 3.执行   │───▶│ 4.验证   │───▶│ 5.报告   │───▶│ 6.异常   │
│Understand│    │Prepare   │    │Execute   │    │Verify    │    │Report    │    │Handling  │
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘
     │               │               │               │               │               │
     ▼               ▼               ▼               ▼               ▼               ▼
 检查测试计划    确保输入文件   根据类型选择   对比实际输出   生成JSON报告    缺失文件/
 验证文件存在    就绪/状态重置  执行工具      与预期结果     0/1/2打分     命令不明确
 理解预期行为    测试隔离                   (严格按des-                     → 请求用户
                                          cription标准)                    澄清
```

### 3.4 评分体系

| 分数 | 含义 | 判定条件 |
|------|------|---------|
| 0 | 未通过 | 功能完全未实现或执行失败 |
| 1 | 部分通过 | 功能部分实现但与预期有偏差 |
| 2 | 完全通过 | 功能完全符合预期描述 |

---

## 四、工具系统设计

### 4.1 工具全景图

```
                         ALL_TOOLS
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
   ┌────▼────┐          ┌────▼────┐          ┌────▼────┐
   │文件操作  │          │Shell操作 │          │ 辅助工具 │
   │         │          │         │          │         │
   │ read    │          │ start   │          │ exit    │
   │ write   │          │ run     │          │ judge   │
   │ delete  │          │ kill    │          │ deal    │
   │ list    │          │ system  │          │ create  │
   └─────────┘          └─────────┘          └─────────┘
```

### 4.2 工具详细设计

#### 4.2.1 文件操作工具

```python
read_file(file_path: str) -> dict
    # 返回: {file_path, content, size}
    # 安全: 沙箱路径校验，仅允许读取 WORKSPACE_DIR 和 /tmp

write_file(file_path: str, content: str) -> dict
    # 返回: {file_path, status, size}
    # 安全: 仅允许写入包含 "reports/" 目录的路径
    #       (杜绝修改被测源代码)

delete_file(file_path: str) -> dict
    # 返回: {file_path, status}
    # 安全: 同 write_file 的路径限制

list_workspace(workspace_name: str) -> dict
    # 返回: {workspace_path, files: [...]}
```

#### 4.2.2 Shell 操作工具

```python
run_system_command(command: str, timeout: int = 30) -> dict
    # 返回: {stdout, stderr, return_code}
    # 安全: 白名单校验，仅允许 SAFE_COMMANDS 列表中的命令
    # 白名单: ['ls', 'pwd', 'echo', 'cat', 'head', 'tail',
    #          'grep', 'find', 'python', 'python3', 'chmod',
    #          'cd', 'pytest']

start_interative_shell(cmd: str = "bash") -> dict
    # 返回: {session_id, output, waiting, finished}
    # 基于 pexpect 启动伪终端会话

run_interactive_shell(session_id: str, user_input: str) -> dict
    # 返回: {session_id, output, waiting, finished}
    # 向已有会话发送输入，获取输出
    # 安全: 追踪 Python 环境状态，防止绕过白名单

kill_shell_session(session_id: str) -> dict
    # 强制终止会话并释放资源
```

#### 4.2.3 Judge 工具（核心）

```python
judge(context: str, entry_command: str, input_file: str = None) -> dict
    # 返回: {success, log, error}
    #
    # 工作原理:
    #   1. pexpect.spawn(entry_command) 启动被测程序
    #   2. 从 input_file 逐行读取模拟用户输入
    #   3. sendline() 逐行发送
    #   4. 完整交互日志记录到 pexpect_interact.log
    #   5. 程序不自动退出 → 发送 Ctrl+C
    #   6. 返回日志供 Agent 分析打分
```

Judge 工具的设计精要：
- **伪终端 (PTY)** 驱动，程序认为自己在与真实用户交互
- **自定义 Logger** 区分 `program:` 和 `user:` 输出，日志可读性强
- **容错处理**：`KeyboardInterrupt` 视为正常退出，`exitstatus=130` (SIGINT) 也视为成功
- **超时保护**：30秒超时 + Ctrl+C 强制终止

#### 4.2.4 图表校验工具

```python
deal_graph(graph_path_list: list, prompt: str) -> dict
    # 返回: {MLLM_reply_content: str}
    #
    # 原理:
    #   1. 将图片文件编码为 base64
    #   2. 构造多模态 API 请求
    #   3. 调用视觉 LLM 校验图表内容
    #   4. 返回 LLM 的校验结论
```

#### 4.2.5 退出工具

```python
exit_loop(tool_context: ToolContext) -> dict
    # tool_context.actions.escalate = True
    # 触发 LoopAgent 终止循环
```

### 4.3 交互式 Shell 会话管理 (`shell_tool.py`)

这是底层最精巧的设计，提供了类 PTY 的交互能力：

```
┌─────────────────────────────────────────┐
│            _SESSIONS 注册表               │
│  {                                       │
│    "abc123": <pexpect.spawn object>,     │
│    "def456": <pexpect.spawn object>,     │
│  }                                       │
└─────────────────────────────────────────┘
                    │
                    ▼
         ┌──────────────────┐
         │   step() 函数     │
         │                  │
         │ cmd (首次)       │──▶ pexpect.spawn("/bin/bash", ["-c", cmd])
         │ session_id       │──▶ 获取已有会话
         │ user_input       │──▶ child.sendline(user_input)
         │                  │
         │ 返回:            │
         │ {                │
         │   session_id,    │
         │   output,        │──▶ 非阻塞读取 PTY 输出
         │   waiting,       │──▶ TIMEOUT → 等待输入
         │   finished       │──▶ EOF → 进程结束
         │ }                │
         └──────────────────┘
```

**三态返回机制**：
- `waiting=True, finished=False`：程序在等待用户输入，Agent 应继续发送
- `waiting=False, finished=False`：程序可能在运行中，Agent 应继续等待
- `finished=True`：程序已退出，Agent 可以分析输出

---

## 五、安全沙箱设计

EvalAgent 评估的是不可信的学生代码，安全性至关重要。它采用了多层防护：

### 5.1 命令白名单

```
┌──────────────────────────────────────┐
│          SAFE_COMMANDS               │
│  ls, pwd, echo, cat, head, tail,    │
│  grep, find, python, python3,       │
│  chmod, cd, pytest                   │
│                                      │
│  任何不在白名单的命令均被拒绝          │
└──────────────────────────────────────┘
```

### 5.2 路径沙箱

```
                   读取路径校验
                       │
          ┌────────────┼────────────┐
          ▼            ▼            ▼
    WORKSPACE_DIR    /tmp        相对路径
    (允许)          (允许)       (允许)
          │
          └──── 其他绝对路径 → 拒绝

                   写入路径校验
                       │
          ┌────────────┴────────────┐
          ▼                         ▼
   包含 "reports/"            其他路径
   的路径 (允许)              → 拒绝
```

### 5.3 文件类型限制

```python
ALLOWED_EXTENSIONS = [
    '.py', '.txt', '.md', '.json', '.yaml', '.yml',
    '.csv', '.sql', '.in', '.jsonl'
]
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
```

### 5.4 安全策略汇总

| 维度 | 策略 | 实现位置 |
|------|------|---------|
| 命令执行 | 白名单过滤 | `run_system_command`, `run_interactive_shell` |
| 文件读取 | 沙箱路径限制 | `validate_read_file_path` |
| 文件写入 | 仅限 reports/ 目录 | `validate_write_path` |
| 文件删除 | 仅限 reports/ 目录 | `delete_file` |
| 文件类型 | 扩展名白名单 | `config.py` |
| 文件大小 | 10MB 上限 | `MAX_FILE_SIZE` |
| 超时控制 | 命令30秒 / 会话30分钟 | 各工具 + `max_session_time` |

**核心安全原则**：EvalAgent **绝不能**修改被测代码。所有写操作被严格限制在 `reports/` 目录下，确保评估的公正性和代码的完整性。

---

## 六、LLM 增强层设计

### 6.1 `LiteLlmWithSleep` 类

继承自 Google ADK 的 `LiteLlm`，通过重写 `generate_content_async` 方法注入了三项增强能力：

```
LiteLlmWithSleep(LiteLlm)
│
├── Token 预算管理
│   ├── 按 session 追踪累计 token 消耗
│   ├── 达到 max_total_tokens (500万) → EarlyStop
│   └── 达到 warning_threshold (80%) → 注入警告 prompt
│
├── 上下文压缩
│   ├── 触发条件: content_tokens > max_tokens_threshold
│   ├── 压缩策略: LLM 自行摘要为 <state_snapshot> XML
│   │   ├── <overall_goal>     用户高层目标
│   │   ├── <key_knowledge>    关键事实和约束
│   │   ├── <file_system_state> 文件操作记录
│   │   ├── <recent_actions>   最近操作和结果
│   │   └── <current_plan>     当前计划和进度
│   └── 保留第1条消息 + 压缩摘要，丢弃中间历史
│
├── 会话时间限制
│   └── max_session_time (1800s) 超时自动终止
│
└── 自动重试
    ├── 最多重试 4 次
    ├── 重试间隔 1 秒
    └── 全部失败 → 生成 exit_loop 响应优雅降级
```

### 6.2 压缩机制流程图

```
generate_content_async() 被调用
         │
         ▼
   ┌─────────────┐
   │ 检查早停标志  │──Yes──▶ 返回 exit_loop 响应
   └──────┬──────┘
          │ No
          ▼
   ┌─────────────┐
   │ 检查Token上限 │──Yes──▶ 返回 exit_loop 响应
   └──────┬──────┘
          │ No
          ▼
   ┌─────────────┐
   │ 检查时间上限  │──Yes──▶ 返回 exit_loop 响应
   └──────┬──────┘
          │ No
          ▼
   ┌─────────────────┐
   │ 注入Token警告     │ (if usage >= 80%)
   └──────┬──────────┘
          │
          ▼
   ┌─────────────────┐
   │ 检查是否需要压缩  │──Yes──▶ 追加截断警告到 contents
   └──────┬──────────┘
          │
          ▼
   ┌─────────────────┐
   │ 调用父类 generate │
   │ _content_async   │
   └──────┬──────────┘
          │
          ▼
   ┌─────────────────┐
   │ 更新 Token 计数  │
   └──────┬──────────┘
          │
          ▼
   ┌─────────────────┐
   │ sleep (限速)     │
   └──────┬──────────┘
          │
          ▼
   ┌─────────────────┐
   │ 异常? ──Yes──▶  重试 (最多4次)
   └──────┬──────────┘
          │
          ▼
       返回响应
```

---

## 七、容错设计

### 7.1 MCP 容错机制

采用 **Monkey Patch** 模式，在 Agent 创建之前替换底层 MCP 类：

```python
# agent.py 第19-24行
from mcp_retry_wrapper import apply_mcp_monkey_patches
_patch_info = apply_mcp_monkey_patches()
```

替换效果：

```
原始 ADK 类                      替换后的类
─────────────────────────────────────────────────
McpSessionManager    ──▶    RobustMcpSessionManager
  create_session()              create_session_with_retry()
                                  ├── 最多重试 3 次
                                  ├── 指数退避 (1s → 2s → 4s)
                                  └── 区分错误类型

MCPToolset           ──▶    RobustMcpToolset
  get_tools()                    get_tools()
                                  ├── 捕获所有异常
                                  ├── 返回降级结果 (空列表)
                                  └── 绝不抛出异常 (避免 500)
```

### 7.2 降级链条

```
LLM 调用
  │
  ├── 成功 ──────────────────────────────▶ 正常流程
  │
  ├── 第1次失败 ──▶ 等待1秒 ──▶ 重试
  │
  ├── 第2次失败 ──▶ 等待1秒 ──▶ 重试
  │
  ├── 第3次失败 ──▶ 等待1秒 ──▶ 重试
  │
  └── 第4次失败 ──▶ trigger early_stop
                    └── 返回 exit_loop 响应
                        └── session 标记为 stopped
                            └── 后续请求直接返回停止响应

MCP 工具获取
  │
  ├── 成功 ──────────────────────────────▶ 返回工具列表
  │
  └── 失败 ──▶ 返回 fallback_tools (空列表)
               └── Agent 无工具可用，但不会崩溃
```

---

## 八、部署架构

### 8.1 启动流程

```
start_adk_server.sh
│
├── Step 1: 清理旧 tmux 会话 (避免端口冲突)
│
├── Step 2: 启动 MCP 后端服务
│   └── tmux session "file_server_{MODEL}"
│       ├── conda activate evalADK
│       ├── export 各端口环境变量
│       └── cd EvalAgent/code_eval_agent && ./start.sh
│           ├── 检查依赖
│           ├── 启动 PythonInterpreterMCP (port 9001)
│           └── 启动 FileOperationsMCP    (port 8002)
│
├── Step 3: 等待 5 秒 (服务就绪)
│
├── Step 4: 启动 ADK API Server
│   └── tmux session "adk_server_{MODEL}"
│       ├── conda activate evalADK
│       ├── export 环境变量
│       └── cd EvalAgent && adk api_server --port {PORT}
│
└── Step 5: 等待 15 秒 (服务器就绪)
```

### 8.2 调用链路

```
generate_code.py
│
├── 1. 创建会话
│   POST /apps/code_eval_agent/users/{model}/sessions/{session_id}
│
├── 2. 发送测试计划
│   POST /run
│   Body: {
│     "appName": "code_eval_agent",
│     "userId": "{model_name}",
│     "sessionId": "s_{session_id}",
│     "newMessage": {
│       "role": "user",
│       "parts": [{"text": "<测试计划 JSON + 指令>"}]
│     }
│   }
│
├── 3. ADK Server 处理
│   └── LoopAgent
│       └── LlmAgent.instruction (system prompt)
│           └── LLM 推理
│               └── 工具调用
│                   └── 返回结果
│                       └── 下一轮推理
│                           └── ...
│                               └── exit_loop()
│
└── 4. 返回结果 (SSE 流式)
    └── Agent 的最终回复 (包含 JSON 报告)
```

### 8.3 环境变量

| 变量 | 用途 | 默认值 |
|------|------|--------|
| `ADK_MODEL` | 选择使用的 LLM 模型 | None |
| `CODE_AGENT_WORKSPACE_DIR` | 被测项目根目录 | `/tmp/code_agent_workspace` |
| `PYTHON_INTERPRETER_PORT` | Python解释器MCP端口 | 9001 |
| `FILE_OPERATIONS_PORT` | 文件操作MCP端口 | 8002 |
| `SYSTEM_OPERATIONS_PORT` | 系统操作MCP端口 | 8003 |
| `ENABLE_PATH_RESTRICTION` | 是否启用路径限制 | true |

---

## 九、数据流

### 9.1 输入：测试计划格式

```json
[
  {
    "metric": "1.3 Menu Navigation - Export Results Submenu",
    "description": "1. **Act:** Start the program...\n2. **Assert:** Observe...",
    "type": "shell_interaction",
    "testcases": [{
      "test_command": "python src/main.py",
      "test_input": "evaluation/inputs/inputs_for_test_1.3.in"
    }],
    "input_files": null,
    "expected_output_files": null,
    "expected_output": "Successfully display all export results submenu options."
  },
  {
    "metric": "3.2 Unit Test - Generate Huffman Codes",
    "description": "1. **Pre-check:** ...\n2. **Arrange:** ...",
    "type": "unit_test",
    "testcases": [{
      "test_command": "pytest src/tests/test_huffman.py::TestHuffman::test_generate_huffman_codes -v",
      "test_input": null
    }],
    ...
  }
]
```

### 9.2 输出：结构化报告

```json
[
  {
    "metric": "1.3 Menu Navigation - Export Results Submenu",
    "description": "1. **Act:** ...",
    "score": 0,
    "explanation": "The program directly chose 'Export Results' without generating Huffman codes..."
  },
  {
    "metric": "3.2 Unit Test - Generate Huffman Codes",
    "description": "1. **Pre-check:** ...",
    "score": 2,
    "explanation": "The test command was executed successfully..."
  }
]
```

### 9.3 测试类型路由

```
测试计划
   │
   ├── type == "shell_interaction"
   │   └── judge(context, entry_command, input_file)
   │       └── pexpect 驱动程序 + 模拟用户输入
   │       └── 返回完整交互日志
   │
   ├── type == "unit_test"
   │   └── run_interactive_shell(session_id, test_command)
   │       └── 执行 pytest 命令
   │       └── 返回 stdout/stderr
   │
   └── type == "file_comparison"
       └── run_interactive_shell(session_id, test_command)
           └── 执行文件生成命令
           └── deal_graph(graph_path_list, prompt)
               └── 调用多模态 LLM 校验生成的文件/图表
```

---

## 十、设计亮点总结

| 序号 | 设计点 | 价值 |
|------|--------|------|
| 1 | **结构化 System Prompt** | 320行分7层组织的 prompt + Few-Shot 示例，让 LLM 行为高度可预测 |
| 2 | **双 Agent 模式** | `LlmAgent`(单次推理) + `LoopAgent`(多轮迭代)，支持复杂多步骤任务 |
| 3 | **pexpect 伪终端交互** | `judge` 工具能以真实用户的方式与 CLI 程序交互，突破传统测试框架限制 |
| 4 | **测试类型多态路由** | 同一套 Agent 通过 `type` 字段动态选择执行策略，覆盖三种测试类型 |
| 5 | **多层安全沙箱** | 命令白名单 + 路径沙箱 + 文件类型限制 + 超时控制，多层防护 |
| 6 | **不修改被测代码** | 写入路径严格限制在 `reports/` 目录，确保评估公正 |
| 7 | **优雅降级链条** | LLM失败→重试→早停；MCP失败→重试→空工具列表；Token超限→压缩→终止 |
| 8 | **Monkey Patch 容错** | 透明替换底层 MCP 类，无需修改业务代码即可获得重试和降级能力 |
| 9 | **Session 隔离** | 全局 `_SESSIONS` 注册表管理多个并发 Shell 会话，互不干扰 |
| 10 | **Token 预算管理** | 按 session 追踪消耗，80% 警告 + 100% 终止 + 上下文压缩，控制成本 |
| 11 | **Session 时间限制** | 30分钟超时自动终止，防止失控 |
| 12 | **结构化输出** | 严格 JSON 格式报告，`metric` + `description` + `score` + `explanation` 四字段 |

---

## 十一、改进建议

1. **配置外部化**：API key 等敏感信息硬编码在 `config.py` 中，建议改为环境变量或配置文件
2. **重复代码**：`interative_shell.py` 是 `shell_tool.py` 的副本，应删除其中一个
3. **测试覆盖**：项目中缺少单元测试，`test_agent.py` 在 README 中被提及但未实现
4. **MCP 服务解耦**：当前 MCP 工具函数直接调用本地函数而非通过 MCP 协议，MCP 服务 (`mcp_servers.py`) 实际上未被工具使用
5. **日志管理**：`pexpect_interact.log` 每次都覆盖写入，历史日志会丢失，建议按 session 或时间戳归档
6. **`max_iterations` 合理值**：默认 10 次迭代对于包含大量测试用例的计划可能不够，建议动态计算或配置化
