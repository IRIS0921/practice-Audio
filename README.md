# 语音约碰面地点助手

说一句话，帮你和朋友找中间的碰面地点。

对着网页按住说话，例如：「我在杭州东站，朋友在蒋村地铁站，在哪碰面合适？」系统会自动完成语音识别、地址提取、中点计算、附近 POI 搜索，并生成语音播报推荐结果。

## 链路示意图

```mermaid
sequenceDiagram
    participant U as 用户
    participant F as 前端 React :5175
    participant B as 后端 FastAPI :8003
    participant ASR as 百炼 ASR
    participant LLM as DeepSeek
    participant Map as 高德 Web API
    participant TTS as 百炼 TTS

    U->>F: 按住说话，松开结束
    F->>B: POST /upload（音频 webm）
    B-->>F: 保存成功
    F->>B: POST /asr
    B->>ASR: qwen3-asr-flash
    ASR-->>B: 识别文字
    B-->>F: text
    F->>B: POST /extract
    B->>LLM: deepseek-v4-flash
    LLM-->>B: address_a / address_b / category
    B-->>F: 三个槽位
    F->>B: POST /search
    B->>Map: 地理编码 ×2 + 周边搜索
    Map-->>B: 中点 + POI 列表
    B-->>F: midpoint + places
    F->>B: POST /finalize
    B->>LLM: 生成播报文案
    B->>TTS: qwen3-tts-flash
    TTS-->>B: 音频
    B-->>F: reply_text + audio_base64
    F->>U: 展示结果并自动播放
```

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React、Vite、Axios、MediaRecorder API |
| 后端 | Python、FastAPI、httpx、aiofiles、python-dotenv |
| 语音识别 | 阿里百炼 ASR（`qwen3-asr-flash`） |
| 信息提取 / 文案生成 | DeepSeek（`deepseek-v4-flash`） |
| 地图服务 | 高德 Web 服务 API（地理编码 + 周边搜索） |
| 语音合成 | 阿里百炼 TTS（`qwen3-tts-flash`，音色 Cherry） |

## 本地运行

### 1. 克隆仓库

```bash
git clone git@github.com:IRIS0921/practice-Audio.git
cd practice-Audio
```

### 2. 配置环境变量

```bash
cp backend/.env.example backend/.env
```

编辑 `backend/.env`，填入各服务的 API Key（见下方「环境变量」一节）。

### 3. 启动后端（端口 8003）

**Mac / Linux**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8003
```

**Windows（PowerShell）**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8003
```

启动后访问 http://127.0.0.1:8003/health 应返回 `{"status":"ok"}`。

### 4. 启动前端（端口 5175）

新开一个终端：

```bash
cd frontend
npm install
npm run dev
```

浏览器打开 http://localhost:5175 ，允许麦克风权限后即可使用。

## 环境变量

在 `backend/.env` 中配置（仅变量名与占位符，真实 Key 请自行申请填写）：

```env
# 阿里百炼（ASR + TTS）
BAILIAN_API_KEY=your_bailian_api_key_here

# DeepSeek（地址抽取 + 播报文案生成）
DEEPSEEK_API_KEY=your_deepseek_api_key_here

# 高德地图 Web 服务
AMAP_API_KEY=your_amap_api_key_here

# 后端端口（供模块引用，uvicorn 仍用命令行指定）
BACKEND_PORT=8003

# 前端地址，多个用英文逗号分隔
CORS_ORIGINS=http://localhost:5175,http://127.0.0.1:5175
```

> 配置只从 `backend/.env` 读取，代码不读系统环境变量，也不写死密钥。

## API 接口一览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 健康提示 |
| GET | `/health` | 健康检查 |
| POST | `/upload` | 上传录音文件 |
| POST | `/asr` | 语音转文字 |
| POST | `/extract` | 提取地址与碰面类型 |
| POST | `/search` | 地理编码 + 中点 + 周边 POI |
| POST | `/finalize` | 生成播报文案 + TTS 音频 |

## 已知限制

- **录音格式**：浏览器录制为 webm，需百炼 ASR 支持该格式；部分浏览器/环境可能有兼容差异。
- **中点算法**：两组经纬度简单取平均，适合同城短距离；跨城或距离很远时中点可能落在非城区。
- **地址歧义**：口语化地名（如「龙翔桥」）可能地理编码失败或匹配到错误城市，需用户换说法重试。
- **POI 搜索**：默认半径 3 km，仅返回前 3 条；中点在水域或无该类 POI 时会搜索失败。
- **音频时长**：ASR 模型支持最长约 5 分钟录音；TTS 输入有字符/Token 上限。
- **自动播放**：部分浏览器可能拦截页面自动播放 TTS，需用户手动点击「播放语音」。
- **仅本地演示**：当前为开发态配置，未做生产部署、鉴权、限流与 HTTPS。

## 下一步计划

- [ ] 页内嵌入地图，可视化标注两人位置、中点与推荐 POI
- [ ] 从 top3 POI 中由 LLM 智能挑选最优推荐（而非固定第一家）
- [ ] 支持用户编辑识别文字后重新提取与搜索
- [ ] 增加流水线进度提示（SSE / WebSocket）
- [ ] 生产环境部署（HTTPS、环境隔离、日志与监控）
- [ ] 中点算法升级为 geodesic 中点，并处理跨城场景

## 项目结构

```
AUDIO/
├── README.md
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 读取 backend/.env
│   ├── requirements.txt
│   ├── .env.example
│   ├── routers/             # API 路由
│   ├── services/            # 业务逻辑（ASR、提取、地图、TTS 等）
│   ├── schemas/             # Pydantic 模型
│   └── storage/             # 上传录音（git 忽略）
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── api/             # Axios 封装
        └── hooks/           # 录音 Hook
```
