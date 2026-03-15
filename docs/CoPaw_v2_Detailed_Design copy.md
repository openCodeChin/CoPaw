# CoPaw v2.0 详细设计文档

> 基于 CoPaw 现有架构的扩展设计
> 版本: v2.0.0 | 日期: 2026-03-12

---

## 一、PRD 产品需求文档

### 1.1 产品定位

CoPaw 是一款**个人 AI 智能体工作站**，v2.0 目标是成为用户日常工作的**一站式 AI 入口**，通过多模态交互、知识库管理、工作台集成，实现"一个软件办理日常工作"。

### 1.2 目标用户

| 用户类型 | 需求场景 | 核心功能 |
|----------|----------|----------|
| 知识工作者 | 文档处理、信息检索、报告撰写 | 知识库、多模态对话、Skill |
| 开发者 | 代码编写、调试、技术调研 | MCP 工具、代码 Skill、工作台 |
| 团队管理者 | 任务分配、进度跟踪、沟通协调 | 多频道接入、定时任务、工作台 |
| 普通用户 | 日常问答、文件整理、生活助手 | 语音交互、知识库、简单 Skill |

### 1.3 功能需求清单

#### P0 - 核心功能（必须实现）

| # | 功能模块 | 需求描述 | 验收标准 |
|---|----------|----------|----------|
| 1 | **用户登录** | 支持多用户账号体系，数据隔离 | 用户A无法访问用户B的数据 |
| 2 | **权限管理** | 模块级、数据级权限控制 | 管理员/普通用户权限区分 |
| 3 | **文件上传** | 聊天支持上传文件（PDF/Word/Excel/图片） | 支持拖拽、粘贴、点击上传 |
| 4 | **图片理解** | 多模态模型理解图片内容 | 上传截图可询问内容 |
| 5 | **语音输入** | 语音转文字输入 | 支持麦克风录音识别 |
| 6 | **知识库** | 本地文档索引、向量检索、RAG | 上传文档后可问答 |

#### P1 - 重要功能（优先实现）

| # | 功能模块 | 需求描述 | 验收标准 |
|---|----------|----------|----------|
| 7 | **工作台** | 任务看板、日历、待办、笔记 | 可拖拽的任务管理 |
| 8 | **语音输出** | TTS 语音播报回复 | 支持多种音色 |
| 9 | **视频理解** | 视频内容摘要、关键帧提取 | 上传视频可询问内容 |
| 10 | **团队协作** | 工作空间共享、权限分配 | 多用户协作同一项目 |

#### P2 - 增强功能（后续迭代）

| # | 功能模块 | 需求描述 | 验收标准 |
|---|----------|----------|----------|
| 11 | **插件市场** | 第三方插件安装、管理 | 插件可热插拔 |
| 12 | **工作流编排** | 可视化流程设计 | 拖拽式流程编排 |
| 13 | **数据分析** | 使用统计、效率分析 | 可视化报表 |

---

## 二、技术架构设计

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              表现层 (Presentation)                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐  │
│  │   Web UI    │  │  Desktop App│  │   Mobile    │  │   CLI Terminal  │  │
│  │  (React)    │  │  (Tauri)    │  │   (TBD)     │  │                 │  │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └────────┬────────┘  │
│         └─────────────────┴─────────────────┴─────────────────┘           │
│                                    │                                      │
│                              HTTP/WebSocket                              │
└────────────────────────────────────┼──────────────────────────────────────┘
                                     │
┌────────────────────────────────────┼──────────────────────────────────────┐
│                              网关层 (Gateway)                             │
│                                    │                                      │
│  ┌─────────────────────────────────┴──────────────────────────────────┐   │
│  │                    CoPaw Gateway (FastAPI)                         │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌──────────┐ │   │
│  │  │  Auth JWT   │  │ Rate Limit  │  │   Router    │  │  Logger  │ │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └──────────┘ │   │
│  └───────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
                                     │
┌────────────────────────────────────┼──────────────────────────────────────┐
│                              业务层 (Business)                            │
│                                    │                                      │
│  ┌──────────────┐  ┌──────────────┼──────────────┐  ┌────────────────┐   │
│  │   User Auth  │  │   Chat Engine┼──┐           │  │  Knowledge Base│   │
│  │  ├─ Login    │  │   ├─ Text    │  │           │  │  ├─ Document   │   │
│  │  ├─ Register │  │   ├─ Image   │  │           │  │  ├─ Vector DB  │   │
│  │  ├─ RBAC     │  │   ├─ Voice   │  │           │  │  ├─ RAG        │   │
│  │  └─ Session  │  │   └─ File    │  │           │  │  └─ Search     │   │
│  └──────────────┘  │              │  │           │  └────────────────┘   │
│                    │  ┌───────────┘  │           │                       │
│  ┌──────────────┐  │  │  Agent Core  │           │  ┌────────────────┐   │
│  │  Workbench   │  │  │  ├─ ReAct    │           │  │   Channels     │   │
│  │  ├─ Task     │  │  │  ├─ Skills   │           │  │  ├─ DingTalk   │   │
│  │  ├─ Calendar │  │  │  ├─ Memory   │           │  │  ├─ Feishu     │   │
│  │  ├─ Note     │  │  │  └─ MCP      │           │  │  ├─ Discord    │   │
│  │  └─ Kanban   │  │  └──────────────┘           │  │  └─ Console    │   │
│  └──────────────┘                                │  └────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
                                     │
┌────────────────────────────────────┼──────────────────────────────────────┐
│                              数据层 (Data)                                │
│                                    │                                      │
│  ┌──────────────┐  ┌──────────────┴──────────────┐  ┌────────────────┐   │
│  │  PostgreSQL  │  │    Vector DB (Qdrant)       │  │  Redis Cache   │   │
│  │  ├─ Users    │  │    ├─ Document Embeddings   │  │  ├─ Sessions   │   │
│  │  ├─ Messages │  │    ├─ Memory Embeddings     │  │  ├─ Rate Limit │   │
│  │  ├─ Tasks    │  │    └─ Knowledge Index       │  │  └─ Real-time  │   │
│  │  └─ Workspaces│  └─────────────────────────────┘  └────────────────┘   │
│  └──────────────┘                                                        │
│  ┌──────────────┐  ┌─────────────────────────────┐  ┌────────────────┐   │
│  │  Object Store│  │    Full-Text Search (Meilisearch)                │   │
│  │  (MinIO/S3)  │  │    ├─ Document Content      │  │                │   │
│  │  ├─ Files    │  │    └─ Message History       │  │                │   │
│  │  └─ Images   │  └─────────────────────────────┘  └────────────────┘   │
│  └──────────────┘                                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

### 2.2 技术栈选型

| 层级 | 组件 | 技术选型 | 理由 |
|------|------|----------|------|
| 前端 | Web UI | React 19 + TypeScript | 生态成熟，类型安全 |
| 前端 | 状态管理 | Zustand | 轻量，无样板代码 |
| 前端 | UI 组件 | Ant Design / Chakra UI | 企业级组件库 |
| 前端 | 桌面端 | Tauri (Rust) | 包体小，性能高 |
| 后端 | API 框架 | FastAPI | 异步支持，自动生成文档 |
| 后端 | Agent 框架 | AgentScope | CoPaw 原生支持 |
| 后端 | 认证 | JWT + OAuth2 | 标准安全方案 |
| 数据库 | 关系型 | PostgreSQL | 支持 JSON，扩展性好 |
| 数据库 | 向量 | Qdrant | 高性能，易部署 |
| 数据库 | 缓存 | Redis | 会话、限流、实时 |
| 搜索 | 全文 | Meilisearch | 毫秒级搜索，容错好 |
| 存储 | 对象 | MinIO | S3 兼容，本地部署 |
| 消息队列 | 异步 | Celery + Redis | 任务队列，定时任务 |

---

## 三、详细设计

### 3.1 用户登录与权限模块

#### 3.1.1 功能设计

```
┌─────────────────────────────────────────────────────────────┐
│                     用户认证流程                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────┐      ┌──────────┐      ┌──────────┐          │
│  │  注册    │─────▶│  登录    │─────▶│  JWT Token│         │
│  │          │      │          │      │           │         │
│  │ • 邮箱   │      │ • 邮箱   │      │ • Access  │         │
│  │ • 密码   │      │ • 密码   │      │ • Refresh │         │
│  │ • 验证码 │      │ • OAuth  │      │ • 过期时间│         │
│  └──────────┘      └──────────┘      └─────┬─────┘         │
│                                             │               │
│                                             ▼               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                  权限验证中间件                        │   │
│  │  • Token 验证                                       │   │
│  │  • 权限检查 (RBAC)                                   │   │
│  │  • 资源访问控制 (Data Permission)                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

#### 3.1.2 数据模型

```python
# models/user.py
from sqlalchemy import Column, String, DateTime, Boolean, JSON, Integer
from sqlalchemy.orm import relationship

class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True)  # UUID
    email = Column(String(255), unique=True, nullable=False)
    username = Column(String(100), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    
    # 用户状态
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    
    # 个人设置
    avatar = Column(String(500))
    preferences = Column(JSON, default={})  # 主题、语言等
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)
    
    # 关系
    workspaces = relationship("Workspace", back_populates="owner")
    sessions = relationship("UserSession", back_populates="user")

class Workspace(Base):
    """工作空间 - 数据隔离单元"""
    __tablename__ = "workspaces"
    
    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    owner_id = Column(String(36), ForeignKey("users.id"))
    
    # 工作空间配置
    settings = Column(JSON, default={})
    
    # 成员关系
    members = relationship("WorkspaceMember", back_populates="workspace")
    
    owner = relationship("User", back_populates="workspaces")

class WorkspaceMember(Base):
    """工作空间成员 - 多对多关系"""
    __tablename__ = "workspace_members"
    
    workspace_id = Column(String(36), ForeignKey("workspaces.id"), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), primary_key=True)
    
    # 角色: owner / admin / member / guest
    role = Column(String(20), default="member")
    
    # 权限粒度
    permissions = Column(JSON, default={
        "can_read": True,
        "can_write": True,
        "can_delete": False,
        "can_invite": False,
        "can_manage_settings": False
    })

class UserSession(Base):
    """用户会话 - 多设备登录管理"""
    __tablename__ = "user_sessions"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"))
    
    # JWT Token
    access_token = Column(String(500))
    refresh_token = Column(String(500))
    expires_at = Column(DateTime)
    
    # 设备信息
    device_info = Column(JSON)  # {device_id, device_name, os, browser}
    ip_address = Column(String(45))
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
```

#### 3.1.3 API 接口

```python
# api/auth.py
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

router = APIRouter(prefix="/auth", tags=["认证"])

@router.post("/register", response_model=UserResponse)
async def register(user_data: UserRegister):
    """用户注册"""
    pass

@router.post("/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    """用户登录 - 返回 JWT"""
    pass

@router.post("/login/oauth/{provider}")
async def oauth_login(provider: str, code: str):
    """OAuth 登录 (GitHub/Google)"""
    pass

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(refresh_token: str):
    """刷新 Access Token"""
    pass

@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """登出 - 吊销 Token"""
    pass

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    pass

@router.put("/me")
async def update_user_info(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user)
):
    """更新用户信息"""
    pass
```

#### 3.1.4 权限控制实现

```python
# core/permissions.py
from functools import wraps
from fastapi import HTTPException, Depends

class PermissionChecker:
    """权限检查装饰器"""
    
    def __init__(self, required_permissions: list):
        self.required_permissions = required_permissions
    
    def __call__(self, func):
        @wraps(func)
        async def wrapper(*args, current_user: User = Depends(get_current_user), **kwargs):
            # 检查用户是否有权限
            workspace_id = kwargs.get('workspace_id')
            if workspace_id:
                member = await get_workspace_member(workspace_id, current_user.id)
                if not member:
                    raise HTTPException(403, "无权限访问此工作空间")
                
                for perm in self.required_permissions:
                    if not member.permissions.get(perm, False):
                        raise HTTPException(403, f"缺少权限: {perm}")
            
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper

# 使用示例
@router.delete("/workspaces/{workspace_id}")
@PermissionChecker(["can_delete"])
async def delete_workspace(
    workspace_id: str,
    current_user: User = Depends(get_current_user)
):
    """删除工作空间 - 需要 can_delete 权限"""
    pass
```

---

### 3.2 多模态聊天模块

#### 3.2.1 功能设计

```
┌─────────────────────────────────────────────────────────────┐
│                    多模态消息处理流程                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  用户输入                                                   │
│     │                                                       │
│     ├──▶ 文本 ────▶ 直接处理                                │
│     │                                                       │
│     ├──▶ 文件 ────▶ 上传 ──▶ 存储 ──▶ 提取内容              │
│     │              (MinIO)    (OCR/Parser)                  │
│     │                                                       │
│     ├──▶ 图片 ────▶ 上传 ──▶ 存储 ──▶ Vision Model          │
│     │              (MinIO)    (图片描述)                     │
│     │                                                       │
│     └──▶ 语音 ────▶ 录音 ──▶ ASR ──▶ 文本                   │
│                   (WebRTC)   (Whisper)                      │
│                                                             │
│     ▼                                                       │
│  ┌─────────────────────────────────────┐                   │
│  │         消息组装 (Message Block)     │                   │
│  │  [{type: "text", content: "..."},    │                   │
│  │   {type: "image", url: "..."},       │                   │
│  │   {type: "file", name: "..."}]       │                   │
│  └─────────────────────────────────────┘                   │
│     │                                                       │
│     ▼                                                       │
│  Agent 处理 (ReAct)                                         │
│     │                                                       │
│     ├──▶ 多模态模型 (GPT-4V/Qwen-VL)                         │
│     │                                                       │
│     └──▶ 工具调用 (如果需要处理文件)                          │
│                                                             │
│     ▼                                                       │
│  响应输出                                                   │
│     ├──▶ 文本 ────▶ 直接显示                                │
│     ├──▶ 图片 ────▶ 渲染显示                                │
│     └──▶ 语音 ────▶ TTS ──▶ 播放                            │
│                   (Edge-TTS)                                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

#### 3.2.2 文件上传实现

```python
# api/chat.py
from fastapi import APIRouter, UploadFile, File, Form
from typing import List, Optional

router = APIRouter(prefix="/chat", tags=["聊天"])

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    workspace_id: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    """
    上传文件到聊天
    
    支持类型:
    - 文档: PDF, DOCX, XLSX, PPTX, TXT, MD
    - 图片: JPG, PNG, GIF, WebP
    - 音频: MP3, WAV, M4A, OGG
    - 视频: MP4, AVI, MOV (仅提取音频/关键帧)
    """
    # 1. 验证文件类型和大小
    file_type = validate_file_type(file.content_type)
    if not file_type:
        raise HTTPException(400, "不支持的文件类型")
    
    # 2. 生成唯一文件名
    file_id = str(uuid.uuid4())
    ext = file.filename.split('.')[-1]
    storage_path = f"{workspace_id}/{file_id}.{ext}"
    
    # 3. 上传到对象存储
    content = await file.read()
    await minio_client.put_object(
        bucket_name="copaw-files",
        object_name=storage_path,
        data=content,
        length=len(content),
        content_type=file.content_type
    )
    
    # 4. 提取文件内容 (异步)
    if file_type == "document":
        content_preview = await extract_document_content(content, ext)
    elif file_type == "image":
        content_preview = await generate_image_description(content)
    elif file_type == "audio":
        content_preview = await transcribe_audio(content)
    else:
        content_preview = None
    
    # 5. 保存文件元数据到数据库
    file_record = FileRecord(
        id=file_id,
        workspace_id=workspace_id,
        filename=file.filename,
        storage_path=storage_path,
        file_type=file_type,
        size=len(content),
        content_preview=content_preview,
        uploaded_by=current_user.id
    )
    await db.add(file_record)
    
    return FileUploadResponse(
        file_id=file_id,
        filename=file.filename,
        url=f"/files/{file_id}",
        type=file_type,
        preview=content_preview
    )

@router.post("/messages")
async def send_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user)
):
    """
    发送消息 (支持多模态)
    
    Request Body:
    {
        "workspace_id": "ws_xxx",
        "session_id": "sess_xxx",  # 可选，新建会话
        "content": [
            {"type": "text", "text": "分析这个文档"},
            {"type": "file", "file_id": "file_xxx"},
            {"type": "image", "file_id": "img_xxx"}
        ],
        "agent_id": "office-assistant",  # 可选
        "stream": true  # 是否流式返回
    }
    """
    pass
```

#### 3.2.3 语音处理

```python
# services/voice.py
import whisper
from edge_tts import Communicate

class VoiceService:
    def __init__(self):
        # 加载 Whisper 模型
        self.asr_model = whisper.load_model("base")
        
    async def speech_to_text(self, audio_bytes: bytes) -> str:
        """语音转文字"""
        # 保存临时文件
        temp_path = f"/tmp/{uuid.uuid4()}.wav"
        with open(temp_path, "wb") as f:
            f.write(audio_bytes)
        
        # Whisper 识别
        result = self.asr_model.transcribe(temp_path, language="zh")
        
        # 清理临时文件
        os.remove(temp_path)
        
        return result["text"]
    
    async def text_to_speech(self, text: str, voice: str = "zh-CN-XiaoxiaoNeural") -> bytes:
        """文字转语音"""
        communicate = Communicate(text, voice)
        
        # 生成音频
        audio_bytes = b""
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_bytes += chunk["data"]
        
        return audio_bytes
```

---

### 3.3 知识库模块

#### 3.3.1 功能设计

```
┌─────────────────────────────────────────────────────────────┐
│                     知识库架构                                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  文档上传                                                   │
│     │                                                       │
│     ▼                                                       │
│  ┌─────────────────────────────────────┐                   │
│  │         文档处理管道                 │                   │
│  │                                     │                   │
│  │  1. 格式识别 (PDF/DOCX/TXT/MD)      │                   │
│  │     │                               │                   │
│  │  2. 内容提取                        │                   │
│  │     ├─ PDF: PyMuPDF                 │                   │
│  │     ├─ DOCX: python-docx            │                   │
│  │     └─ 图片: OCR (PaddleOCR)        │                   │
│  │     │                               │                   │
│  │  3. 文本清洗                        │                   │
│  │     ├─ 去除页眉页脚                 │                   │
│  │     ├─ 表格转文本                   │                   │
│  │     └─ 代码块标记                   │                   │
│  │     │                               │                   │
│  │  4. 智能分块                        │                   │
│  │     ├─ 按语义段落 (Semantic)        │                   │
│  │     ├─ 按固定长度 (Fixed)           │                   │
│  │     └─ 递归分块 (Recursive)         │                   │
│  │     │                               │                   │
│  │  5. 向量化                          │                   │
│  │     └─ Embedding Model              │                   │
│  │        (BGE-M3/text-embedding-3)    │                   │
│  │                                     │                   │
│  └─────────────────────────────────────┘                   │
│     │                                                       │
│     ▼                                                       │
│  ┌─────────────────────────────────────┐                   │
│  │         存储层                       │                   │
│  │                                     │                   │
│  │  PostgreSQL (元数据)                │                   │
│  │  ├─ documents: 文档信息             │                   │
│  │  ├─ chunks: 分块内容                │                   │
│  │  └─ knowledge_bases: 知识库配置     │                   │
│  │                                     │                   │
│  │  Qdrant (向量检索)                  │                   │
│  │  └─ Collection: knowledge_chunks    │                   │
│  │     ├─ vector: 768/1024/1536 维     │                   │
│  │     ├─ payload: {doc_id, chunk_id, │                   │
│  │     │              content, metadata}│                  │
│  │     └─ 索引: HNSW (近似最近邻)       │                   │
│  │                                     │                   │
│  │  Meilisearch (全文搜索)             │                   │
│  │  └─ 文档内容全文索引                 │                   │
│  │                                     │                   │
│  └─────────────────────────────────────┘                   │
│     │                                                       │
│     ▼                                                       │
│  RAG 检索 (用户提问时)                                       │
│     │                                                       │
│     ├──▶ 查询理解 (Query Understanding)                      │
│     │      ├─ 意图识别                                       │
│     │      ├─ 关键词提取                                     │
│     │      └─ 查询扩展 (同义词/相关词)                        │
│     │                                                       │
│     ├──▶ 混合检索 (Hybrid Search)                            │
│     │      ├─ 向量检索 (Qdrant)                              │
│     │      │   └─ 相似度: Cosine/Dot Product                 │
│     │      ├─ 全文检索 (Meilisearch)                         │
│     │      │   └─ BM25 评分                                  │
│     │      └─ 结果融合 (RRF - Reciprocal Rank Fusion)        │
│     │                                                       │
│     ├──▶ 重排序 (Rerank)                                     │
│     │      └─ Cross-Encoder 模型                             │
│     │                                                       │
│     └──▶ 上下文组装 (Context Assembly)                        │
│            ├─ 去重                                           │
│            ├─ 按相关性排序                                    │
│            └─ 截断到上下文窗口                                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

#### 3.3.2 数据模型

```python
# models/knowledge_base.py

class KnowledgeBase(Base):
    """知识库"""
    __tablename__ = "knowledge_bases"
    
    id = Column(String(36), primary_key=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"))
    name = Column(String(100), nullable=False)
    description = Column(Text)
    
    # 分块配置
    chunk_config = Column(JSON, default={
        "strategy": "semantic",  # semantic / fixed / recursive
        "chunk_size": 500,
        "chunk_overlap": 50,
        "separator": "\n\n"  # 分隔符
    })
    
    # 向量化配置
    embedding_config = Column(JSON, default={
        "model": "BAAI/bge-m3",  # 或 OpenAI text-embedding-3
        "vector_dim": 1024,
        "batch_size": 32
    })
    
    # 检索配置
    retrieval_config = Column(JSON, default={
        "top_k": 5,
        "score_threshold": 0.7,
        "rerank_enabled": True,
        "rerank_model": "BAAI/bge-reranker-base"
    })
    
    # 统计
    document_count = Column(Integer, default=0)
    chunk_count = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)

class Document(Base):
    """知识库文档"""
    __tablename__ = "documents"
    
    id = Column(String(36), primary_key=True)
    kb_id = Column(String(36), ForeignKey("knowledge_bases.id"))
    
    # 文件信息
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50))  # pdf/docx/txt/md
    file_size = Column(Integer)
    storage_path = Column(String(500))  # MinIO 路径
    
    # 处理状态
    status = Column(String(20), default="pending")  # pending/processing/completed/failed
    processing_error = Column(Text)
    
    # 提取的内容摘要
    content_preview = Column(Text)  # 前1000字符
    page_count = Column(Integer)  # 页数（PDF/DOCX）
    
    # 元数据
    metadata = Column(JSON, default={})  # 作者、创建时间、标签等
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    chunks = relationship("DocumentChunk", back_populates="document")

class DocumentChunk(Base):
    """文档分块"""
    __tablename__ = "document_chunks"
    
    id = Column(String(36), primary_key=True)
    document_id = Column(String(36), ForeignKey("documents.id"))
    kb_id = Column(String(36), ForeignKey("knowledge_bases.id"))
    
    # 分块内容
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer)  # 在文档中的序号
    
    # 向量 ID (Qdrant 中的 ID)
    vector_id = Column(String(36), unique=True)
    
    # 用于检索的元数据
    metadata = Column(JSON, default={})
    
    document = relationship("Document", back_populates="chunks")
```

#### 3.3.3 RAG 检索实现

```python
# services/rag.py
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

class RAGService:
    def __init__(self):
        self.qdrant = QdrantClient(host="localhost", port=6333)
        self.meili = meilisearch.Client("http://localhost:7700")
        self.embedder = SentenceTransformer("BAAI/bge-m3")
        
    async def search(
        self,
        query: str,
        kb_id: str,
        top_k: int = 5,
        score_threshold: float = 0.7
    ) -> List[RetrievalResult]:
        """
        混合检索：向量检索 + 全文检索 + Rerank
        """
        # 1. 查询向量化
        query_vector = self.embedder.encode(query).tolist()
        
        # 2. 向量检索 (Qdrant)
        vector_results = self.qdrant.search(
            collection_name=f"kb_{kb_id}",
            query_vector=query_vector,
            limit=top_k * 2,  # 多取一些用于重排序
            score_threshold=score_threshold,
            with_payload=True
        )
        
        # 3. 全文检索 (Meilisearch)
        text_results = self.meili.index(f"kb_{kb_id}").search(
            query,
            {"limit": top_k * 2}
        )["hits"]
        
        # 4. RRF 融合 (Reciprocal Rank Fusion)
        fused_results = self._rrf_fusion(vector_results, text_results, k=60)
        
        # 5. Cross-Encoder 重排序
        reranked = await self._rerank(query, fused_results[:top_k])
        
        return reranked
    
    def _rrf_fusion(self, vector_results, text_results, k=60):
        """RRF 融合算法"""
        scores = {}
        
        # 向量检索得分
        for rank, result in enumerate(vector_results):
            doc_id = result.payload["doc_id"]
            scores[doc_id] = scores.get(doc_id, 0) + 1 / (k + rank)
        
        # 全文检索得分
        for rank, result in enumerate(text_results):
            doc_id = result["doc_id"]
            scores[doc_id] = scores.get(doc_id, 0) + 1 / (k + rank)
        
        # 按得分排序
        sorted_results = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_results
    
    async def _rerank(self, query: str, results: List) -> List[RetrievalResult]:
        """Cross-Encoder 重排序"""
        # 使用 cross-encoder 计算 query 和 document 的相关性
        pairs = [[query, result.content] for result in results]
        scores = self.cross_encoder.predict(pairs)
        
        # 按重排序得分排序
        for result, score in zip(results, scores):
            result.rerank_score = score
        
        return sorted(results, key=lambda x: x.rerank_score, reverse=True)
```

---

### 3.4 工作台模块

#### 3.4.1 功能设计

```
┌─────────────────────────────────────────────────────────────┐
│                     工作台界面                                │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐   │
│  │  顶部导航栏                                          │   │
│  │  [今日概览] [任务看板] [日历] [笔记] [文件] [统计]    │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌──────────────┐  ┌──────────────────────────────────┐   │
│  │   侧边栏      │  │           主内容区                │   │
│  │              │  │                                  │   │
│  │ [快速创建]   │  │  ┌────────────────────────────┐  │   │
│  │  + 新任务    │  │  │      今日待办               │  │   │
│  │  + 新笔记    │  │  │  ☐ 完成 PRD 文档            │  │   │
│  │  + 新日程    │  │  │  ☐  Review 代码             │  │   │
│  │              │  │  │  ☑ 团队周会                 │  │   │
│  │ [智能助手]   │  │  └────────────────────────────┘  │   │
│  │  🤖 帮我规划 │  │                                  │   │
│  │     今天任务 │  │  ┌────────────────────────────┐  │   │
│  │              │  │  │      最近文件               │  │   │
│  │ [快捷入口]   │  │  │  📄 需求文档.pdf            │  │   │
│  │  📊 数据看板 │  │  │  📊 统计报表.xlsx           │  │   │
│  │  📝 会议记录 │  │  └────────────────────────────┘  │   │
│  │              │  │                                  │   │
│  └──────────────┘  └──────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

#### 3.4.2 任务看板 (Kanban)

```python
# models/workbench.py

class Task(Base):
    """任务"""
    __tablename__ = "tasks"
    
    id = Column(String(36), primary_key=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"))
    
    # 任务内容
    title = Column(String(200), nullable=False)
    description = Column(Text)
    
    # 状态
    status = Column(String(20), default="todo")  # todo/in_progress/review/done
    priority = Column(String(10), default="medium")  # low/medium/high/urgent
    
    # 分配
    assignee_id = Column(String(36), ForeignKey("users.id"))
    creator_id = Column(String(36), ForeignKey("users.id"))
    
    # 时间
    due_date = Column(DateTime)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # 标签和分类
    tags = Column(JSON, default=[])
    category = Column(String(50))  # 工作/个人/学习
    
    # AI 辅助
    ai_suggested = Column(Boolean, default=False)  # 是否 AI 建议
    ai_priority_score = Column(Float)  # AI 优先级评分
    
    # 关联
    parent_id = Column(String(36), ForeignKey("tasks.id"))  # 子任务
    related_message_id = Column(String(36))  # 关联的聊天消息

class CalendarEvent(Base):
    """日历事件"""
    __tablename__ = "calendar_events"
    
    id = Column(String(36), primary_key=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"))
    
    title = Column(String(200), nullable=False)
    description = Column(Text)
    
    # 时间
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    all_day = Column(Boolean, default=False)
    
    # 重复规则
    recurrence = Column(JSON)  # RRULE 格式
    
    # 参与人
    attendees = Column(JSON, default=[])  # [{user_id, status}]
    
    # 关联
    source = Column(String(20))  # manual / dingtalk / feishu / ai_suggested
    external_event_id = Column(String(100))  # 外部日历 ID

class Note(Base):
    """笔记"""
    __tablename__ = "notes"
    
    id = Column(String(36), primary_key=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"))
    
    title = Column(String(200))
    content = Column(Text)  # Markdown 格式
    
    # 笔记类型
    note_type = Column(String(20), default="note")  # note/meeting/daily/idea
    
    # AI 生成
    ai_generated = Column(Boolean, default=False)
    ai_summary = Column(Text)  # AI 摘要
    
    # 关联
    linked_tasks = Column(JSON, default=[])  # 关联任务 IDs
    linked_messages = Column(JSON, default=[])  # 关联消息 IDs
```

#### 3.4.3 AI 辅助规划

```python
# services/workbench_ai.py

class WorkbenchAIService:
    """工作台的 AI 辅助功能"""
    
    async def plan_daily_tasks(self, user_id: str, workspace_id: str) -> List[Task]:
        """
        AI 规划今日任务
        
        输入:
        - 未完成的任务
        - 日历事件
        - 历史完成模式
        - 用户偏好
        
        输出:
        - 优先级排序的任务列表
        - 时间分配建议
        """
        # 1. 获取上下文
        pending_tasks = await self.get_pending_tasks(user_id)
        calendar_events = await self.get_today_events(user_id)
        recent_completed = await self.get_recent_completed(user_id, days=7)
        
        # 2. 构建 prompt
        prompt = f"""
        作为时间管理助手，请为用户规划今天的任务。
        
        未完成任务:
        {self._format_tasks(pending_tasks)}
        
        今日日程:
        {self._format_events(calendar_events)}
        
        历史完成模式:
        {self._analyze_patterns(recent_completed)}
        
        请输出:
        1. 今日应完成的 Top 3 任务（带优先级理由）
        2. 每个任务的预估时间
        3. 建议的时间安排
        """
        
        # 3. 调用 LLM
        response = await self.llm.chat(prompt)
        
        # 4. 解析并创建任务建议
        suggested_tasks = self._parse_suggestions(response)
        
        return suggested_tasks
    
    async def auto_summarize_meeting(
        self,
        meeting_transcript: str,
        participants: List[str]
    ) -> MeetingSummary:
        """自动生成会议纪要"""
        prompt = f"""
        请将以下会议内容整理为结构化纪要：
        
        参会人: {', '.join(participants)}
        
        会议内容:
        {meeting_transcript}
        
        输出格式:
        ## 会议主题
        ## 关键决策
        ## 行动项 (带负责人和截止时间)
        ## 待跟进问题
        """
        
        response = await self.llm.chat(prompt)
        return self._parse_meeting_summary(response)
```

---

## 四、数据表汇总 (共 35 张)

| 模块 | 表名 | 说明 |
|------|------|------|
| **用户认证** | users | 用户基本信息 |
| | workspaces | 工作空间 |
| | workspace_members | 空间成员关系 |
| | user_sessions | 登录会话 |
| **聊天** | chat_sessions | 聊天会话 |
| | chat_messages | 消息记录 |
| | message_blocks | 多模态消息块 |
| | files | 上传文件元数据 |
| **知识库** | knowledge_bases | 知识库配置 |
| | documents | 文档信息 |
| | document_chunks | 文档分块 |
| | vector_collections | 向量集合配置 |
| **工作台** | tasks | 任务 |
| | calendar_events | 日历事件 |
| | notes | 笔记 |
| | kanban_boards | 看板 |
| | kanban_columns | 看板列 |
| **Agent** | agents | Agent 配置 |
| | skills | Skill 配置 |
| | mcp_servers | MCP 服务器 |
| | mcp_tools | MCP 工具 |
| **频道** | channels | 外部频道配置 |
| | channel_webhooks | Webhook 配置 |
| **定时任务** | scheduled_tasks | 定时任务 |
| | task_executions | 任务执行记录 |
| **审计** | audit_logs | 审计日志 |
| | usage_stats | 使用统计 |
| | error_logs | 错误日志 |

---

## 五、技术实现路线图

### Phase 1: 基础架构 (2周)
- [ ] 用户认证模块
- [ ] 工作空间数据隔离
- [ ] 基础聊天功能

### Phase 2: 多模态 (2周)
- [ ] 文件上传/下载
- [ ] 图片理解 (Vision Model)
- [ ] 语音输入 (ASR)

### Phase 3: 知识库 (3周)
- [ ] 文档处理管道
- [ ] 向量数据库集成
- [ ] RAG 检索实现

### Phase 4: 工作台 (3周)
- [ ] 任务看板
- [ ] 日历集成
- [ ] AI 规划助手

### Phase 5: 优化 (2周)
- [ ] 性能优化
- [ ] 安全加固
- [ ] 文档完善

---

**文档版本**: v1.0.0 | **日期**: 2026-03-12 | **预计开发周期**: 12周
