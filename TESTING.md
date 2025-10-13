# Cangjie AI Backend - API Testing Guide

这个文档说明如何测试 Cangjie AI Backend 的 API，包括符合 AG-UI 协议的流式和非流式端点。

## 快速开始

### 1. 启动后端服务

确保已安装依赖并配置环境变量（`.env` 文件中的 `OPENAI_API_KEY`）：

```powershell
# 进入后端目录
cd cangjie-backend

# 激活虚拟环境（如果使用）
.\.venv\Scripts\Activate.ps1

# 启动服务
uvicorn src.main:app --reload --port 8000
```

服务将在 `http://localhost:8000` 启动。

### 2. 导入 Postman Collection

1. 打开 Postman
2. 点击 **Import**
3. 选择文件：`Cangjie_AI_Backend.postman_collection.json`
4. Collection 将自动导入，包含所有测试端点

### 3. 配置环境变量

在 Postman 中，Collection 已经预设了一个环境变量：

- `base_url`: `http://localhost:8000`

如果你的服务运行在不同的端口或地址，可以在 Postman 的 Variables 标签中修改。

## API 端点说明

### 1. Health Check - `GET /`

**用途**：验证服务是否正常运行

**示例响应**：
```json
{
    "status": "ok",
    "message": "Cangjie backend is running"
}
```

### 2. Get Available Tools - `GET /api/tools`

**用途**：获取后端可用的工具列表

**示例响应**：
```json
{
    "tools": [
        {
            "name": "get_weather",
            "description": "Get the weather for a given location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string"
                    }
                }
            }
        }
    ]
}
```

### 3. Agent Run (Streaming) - `POST /api/agent/run`

**用途**：使用 Server-Sent Events (SSE) 进行流式 AI Agent 执行

**特点**：
- 符合 AG-UI 协议
- 实时返回执行过程
- 支持工具调用跟踪

**请求体**：
```json
{
    "messages": [
        {
            "role": "user",
            "content": "What's the weather in San Francisco?"
        }
    ],
    "state": {
        "proverbs": []
    },
    "tools": [],
    "config": {}
}
```

**事件类型**：

1. **RUN_STARTED** - 执行开始
```
data: {"event":"RUN_STARTED","data":{"run_id":"...","timestamp":"..."},"timestamp":"..."}
```

2. **TEXT_MESSAGE_CHUNK** - 文本响应块
```
data: {"event":"TEXT_MESSAGE_CHUNK","data":{"run_id":"...","content":"...","role":"assistant"},"timestamp":"..."}
```

3. **TOOL_CALL_CHUNK** - 工具调用
```
data: {"event":"TOOL_CALL_CHUNK","data":{"run_id":"...","tool_name":"get_weather","tool_args":{"location":"San Francisco"},"tool_call_id":"..."},"timestamp":"..."}
```

4. **RUN_FINISHED** - 执行完成
```
data: {"event":"RUN_FINISHED","data":{"run_id":"...","timestamp":"...","full_response":"..."},"timestamp":"..."}
```

5. **RUN_ERROR** - 错误发生
```
data: {"event":"RUN_ERROR","data":{"run_id":"...","error":"...","timestamp":"..."},"timestamp":"..."}
```

### 4. Agent Invoke (Non-Streaming) - `POST /api/agent/invoke`

**用途**：非流式 AI Agent 执行，适合简单的请求-响应模式

**请求体**：与流式端点相同

**示例响应**：
```json
{
    "success": true,
    "response": {
        "role": "assistant",
        "content": "The weather for San Francisco is 70 degrees.",
        "timestamp": "2024-01-01T00:00:00.000000"
    },
    "state": {
        "proverbs": []
    }
}
```

## 使用 PowerShell 测试流式端点

由于 Postman 对 SSE 的支持有限，推荐使用命令行工具测试流式端点：

### 使用 curl（需要安装 curl for Windows）

```powershell
# 简单问题测试
curl -X POST http://localhost:8000/api/agent/run `
  -H "Content-Type: application/json" `
  -d '{\"messages\":[{\"role\":\"user\",\"content\":\"Hello!\"}],\"state\":{\"proverbs\":[]}}' `
  --no-buffer

# 工具调用测试
curl -X POST http://localhost:8000/api/agent/run `
  -H "Content-Type: application/json" `
  -d '{\"messages\":[{\"role\":\"user\",\"content\":\"What is the weather in Tokyo?\"}],\"state\":{\"proverbs\":[]}}' `
  --no-buffer
```

### 使用 PowerShell 原生方式

```powershell
$body = @{
    messages = @(
        @{
            role = "user"
            content = "What's the weather in Beijing?"
        }
    )
    state = @{
        proverbs = @()
    }
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "http://localhost:8000/api/agent/invoke" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

## 测试场景

### 场景 1: 简单对话（无工具）

**请求**：
```json
{
    "messages": [
        {
            "role": "user",
            "content": "Hello, can you introduce yourself?"
        }
    ],
    "state": {"proverbs": []}
}
```

**预期**：Agent 直接响应，不调用任何工具

### 场景 2: 工具调用（天气查询）

**请求**：
```json
{
    "messages": [
        {
            "role": "user",
            "content": "What's the weather like in New York?"
        }
    ],
    "state": {"proverbs": []}
}
```

**预期**：
1. Agent 调用 `get_weather` 工具
2. 返回天气信息（模拟数据："70 degrees"）

### 场景 3: 多轮对话

**请求**：
```json
{
    "messages": [
        {
            "role": "user",
            "content": "What's the weather in Paris?"
        },
        {
            "role": "assistant",
            "content": "The weather for Paris is 70 degrees."
        },
        {
            "role": "user",
            "content": "How about London?"
        }
    ],
    "state": {"proverbs": []}
}
```

**预期**：Agent 理解上下文，查询伦敦天气

### 场景 4: 使用 Proverbs 状态

**请求**：
```json
{
    "messages": [
        {
            "role": "user",
            "content": "Tell me about the proverbs"
        }
    ],
    "state": {
        "proverbs": [
            "A journey of a thousand miles begins with a single step",
            "When the winds of change blow, some build walls, others build windmills"
        ]
    }
}
```

**预期**：Agent 在响应中引用或讨论这些谚语

## 常见问题

### Q: 收到 422 Unprocessable Entity 错误

**原因**：请求体格式不正确

**解决**：确保 JSON 格式正确，`messages` 是数组，每个消息有 `role` 和 `content` 字段

### Q: 收到 500 Internal Server Error

**原因**：
1. 没有配置 `OPENAI_API_KEY` 环境变量
2. OpenAI API 配额不足
3. 后端代码错误

**解决**：
1. 检查 `.env` 文件
2. 查看后端日志：`uvicorn src.main:app --reload --log-level debug`

### Q: 流式端点在 Postman 中显示不完整

**原因**：Postman 对 SSE 的支持有限

**解决**：使用 curl 或浏览器 EventSource API 测试流式端点

### Q: 非流式端点超时

**原因**：
1. LangChain/OpenAI 响应慢
2. 网络问题

**解决**：
1. 增加 Postman 的超时时间
2. 检查网络连接
3. 使用更快的模型（如 `gpt-3.5-turbo`）

## 前端集成

前端可以使用 EventSource API 来消费流式端点：

```typescript
const eventSource = new EventSource('http://localhost:8000/api/agent/run', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify({
        messages: [
            { role: 'user', content: 'Hello!' }
        ],
        state: { proverbs: [] }
    })
});

eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Event:', data.event);
    console.log('Data:', data.data);
    
    if (data.event === 'RUN_FINISHED') {
        eventSource.close();
    }
};

eventSource.onerror = (error) => {
    console.error('EventSource error:', error);
    eventSource.close();
};
```

## 下一步

1. ✅ 导入 Postman Collection
2. ✅ 测试所有端点
3. 🚀 集成前端应用
4. 📝 添加更多自定义工具
5. 🔒 添加身份验证和授权

---

**注意**：此 API 遵循 AG-UI 协议，与 CopilotKit 和其他 AI-UI 框架兼容。

