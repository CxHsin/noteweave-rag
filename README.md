# noteweave-rag

`noteweave-rag` 是一个面向个人知识库的本地优先 RAG 原型项目，目标是让你基于自己的笔记进行问答、总结、对比，并且始终能看到答案引用了哪些原始内容。

这个项目的核心思路很直接：

- 知识文件尽量留在本地
- 以 `Markdown` 为主，也支持 `HTML` 和可提取文本的 `PDF`
- 先做可解释、可追溯的检索
- 不把检索过程藏在一个黑盒聊天机器人后面

## 为什么做这个项目

很多“笔记助手”最后都停留在“对文本块做语义搜索”。`noteweave-rag` 想更进一步，更贴近真实的个人知识工作流：

- 回答你在笔记里写过的事实性问题
- 跨多篇笔记总结某个主题
- 比较不同文档里对同一问题的不同表述
- 利用笔记之间的轻量关系，比如链接、标签和主题邻近性

当前这版实现，更偏向一个透明、可验证的工程原型，而不是一个包装完美但内部不可见的聊天产品。

## 当前功能

- 本地优先的知识目录：`data/knowledge/`
- 支持 `Markdown`、`HTML`、可提取文本的 `PDF`
- 基于标题结构的分块
- 基于链接和共享标签的轻量关系层
- 监听知识目录变化并自动重建索引
- `FastAPI` 后端，提供索引与问答接口
- `Next.js` 前端，展示回答、引用和相关笔记
- 预留 OpenAI embedding 的混合检索链路
- 未配置 API Key 时自动回退到词法检索

## 项目结构

项目当前主要分成三部分：

- `backend/`
  负责摄取、索引、检索和问答 API
- `frontend/`
  负责网页交互界面
- `data/knowledge/`
  本地知识库目录

设计文档放在：

- `docs/spark/`
  项目 spec 和设计记录

## 技术栈

- 后端：`Python`、`FastAPI`、`watchdog`、`pypdf`、`BeautifulSoup`
- 前端：`Next.js`、`React`、`TypeScript`
- 检索：
  当前默认是词法检索；配置 OpenAI key 后可启用语义检索

## 当前检索模式

后端目前支持两种模式：

1. `lexical`
   未配置 OpenAI key 时的默认模式
2. `hybrid_semantic`
   配置 `OPENAI_API_KEY` 后自动启用

在语义模式下，系统会：

- 为 chunk 生成 OpenAI embedding
- 为用户查询生成 embedding
- 融合词法分数和语义分数
- 额外做一层轻量 rerank，利用标题、段落标题和短语命中信号

前端界面会显示当前回答使用的是哪一种检索模式。

## 快速开始

### 1. 启动后端

```powershell
cd backend
python -m pip install -e .
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

后端接口：

- `GET /healthz`
- `POST /api/index`
- `POST /api/chat`

### 2. 启动前端

安装依赖：

```powershell
cd frontend
pnpm install
```

启动开发服务：

```powershell
cd frontend
pnpm dev
```

前端地址：

- `http://127.0.0.1:3000`

如果当前环境里的 `pnpm dev` 会被供应链策略检查拦住，也可以直接运行 Next：

```powershell
cd frontend
.\node_modules\.bin\next.cmd dev --hostname 127.0.0.1 --port 3000
```

### 3. 启用语义检索

把 `.env.example` 复制为 `.env`，然后填写：

```env
OPENAI_API_KEY=你的_key
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

之后重启后端。如果 key 可用，界面中的检索模式会从 `lexical fallback` 切换为 `semantic + rerank`。

## 使用方式示例

1. 把你的笔记放进 `data/knowledge/`
2. 启动后端和前端
3. 打开网页界面
4. 提问，例如：
   - `总结我关于 chunking strategy 的笔记`
   - `比较我笔记里的 GraphRAG 和 classic RAG`
   - `我写过哪些关于 retrieval quality 的内容？`
5. 查看回答、引用片段和相关笔记

## 当前项目状态

这还是一个早期但可运行的原型。

已经具备的能力：

- 本地知识摄取
- 文件变化自动刷新
- 可见引用
- 轻量关系增强检索
- 可选的语义检索链路

目前仍然比较简化或尚未完成的部分：

- 真正的增量索引，而不是变更后全量重建
- 更强的 reranker
- 生产级向量存储
- 更稳健的 PDF 解析与规范化
- 正式的评测集和评测脚本
- 部署与发布流程

## 仓库目录

```text
.
|-- backend/
|-- data/
|   `-- knowledge/
|-- docs/
|   `-- spark/
`-- frontend/
```

## 路线图

- 把“变更后重建”升级为真正的增量索引
- 引入更强的 reranker
- 补充一个小型评测集来持续验证检索质量
- 增强回答综合能力，而不仅是返回相关片段
- 从轻量关系层逐步演进到更强的图辅助检索

## 开发说明

- 当 `data/knowledge/` 为空时，系统会自动创建样例笔记
- `.env` 已加入 git ignore，仓库中只保留 `.env.example`
- `.codex/`、`node_modules/`、构建产物和 Python 生成元数据都已忽略

## License

当前仓库还没有添加正式许可证。
