# PeterAIWorks / ai-hub

**AI Agents & Workflows Hub — 开源 AI 智能体与自动化工作流总库（AI Theme、AI Video 等）**

把可复用的 AI 智能体、提示词模板和可运行工作流集中在同一个公开仓库里。每个智能体都按同一套目录规范交付：中文说明、提示词、CLI、样例输入输出，以及可选的 API 配置模板。任何人都可以先用 `--dry-run` 在本地跑通，再按需接入自己的模型与媒体服务。

当前收录两个完整工作流：

- **AI Theme**：把 builder 原始笔记变成可发布的 X 主帖、三条自回复评论串，以及信息图提示词。
- **AI Video**：四步治愈系视频推文流水线，从故事脚本、2D 分镜、图生视频到剪映草稿。

---

## 智能体总览

| 公开名称 | 目录 | 状态 | 一句话说明 | 快速入口 |
| --- | --- | --- | --- | --- |
| AI Theme | [`agents/ai-theme/`](agents/ai-theme/) | 可用 | 推文分享与主题内容策划：主帖润色、三段评论串、信息图提示词 | [使用说明](agents/ai-theme/README.md) · [样例](agents/ai-theme/examples/) |
| AI Video | [`agents/ai-video/`](agents/ai-video/) | 可用 | 四步 AI 治愈系视频推文流水线：脚本 → 插画 → 图生视频 → 剪映拼装 | [使用说明](agents/ai-video/README.md) · [样例](agents/ai-video/examples/) |

后续智能体按同一规范追加到本表，例如 `AI Ops`、`AI Research`、`AI Design`。

---

## AI 智能体统一命名规范

新增智能体时，请同时遵守公开名称、目录路径和文件夹布局，保证总库目录可检索、可复制、可测试。

### 1. 公开名称

格式：`AI <Domain>`

- 使用 Title Case
- `AI` 与领域词之间保留一个空格
- 领域词用简洁英文名词

示例：

| 公开名称 | 适用场景 |
| --- | --- |
| AI Theme | 主题内容与社交分享 |
| AI Video | 视频脚本与成片流水线 |
| AI Ops | 运维与值班自动化 |
| AI Research | 调研、综述与资料整理 |
| AI Design | 视觉方案与设计提示词 |

### 2. 目录路径

格式：`agents/ai-<slug>/`

- 全部小写
- 单词之间用 kebab-case 连字符
- `<slug>` 与公开名称中的领域词对应

对照：

| 公开名称 | 目录路径 |
| --- | --- |
| AI Theme | `agents/ai-theme/` |
| AI Video | `agents/ai-video/` |
| AI Ops | `agents/ai-ops/` |
| AI Research | `agents/ai-research/` |
| AI Design | `agents/ai-design/` |

### 3. 每个智能体的固定布局

```text
agents/ai-<slug>/
├── README.md          # 中文使用指南、架构、快速开始、定制说明
├── prompts/           # 可复用提示词模板
├── workflow/          # 可运行脚本 / CLI / 配置
├── examples/          # 样例输入与输出，便于立刻试跑
└── .env.example       # 可选 API 配置模板（只放变量名与说明）
```

约定：

1. `README.md` 使用中文，覆盖用途、架构、快速开始和定制方式。
2. `prompts/` 只放可复用模板，变量用清晰占位符。
3. `workflow/` 提供可直接执行的 CLI；默认支持 `--dry-run`，无密钥也能本地验证。
4. `examples/` 同时提供样例输入和一份已生成的参考输出。
5. `.env.example` 列出可选环境变量。密钥通过环境变量注入，源码与样例中不写真实密钥。
6. 在根目录总览表中登记公开名称、路径、状态、摘要和链接。

---

## 快速开始

需要 Python 3.10+。两个工作流的 `--dry-run` 模式只依赖标准库；`AI Video` 的占位视频渲染会在本机已安装 `ffmpeg` 时生成可播放片段。

```bash
git clone https://github.com/PeterAIWorks/ai-hub.git
cd ai-hub

# AI Theme：原始笔记 → 主帖 + 三条自回复 + 视觉 brief
python3 agents/ai-theme/workflow/run.py \
  --input agents/ai-theme/examples/sample-note.md \
  --output /tmp/ai-theme-out \
  --dry-run

# AI Video：四步流水线一次跑通
python3 agents/ai-video/workflow/run.py \
  --input agents/ai-video/examples/sample-brief.md \
  --output /tmp/ai-video-out \
  --stage all \
  --dry-run
```

接入真实模型时，复制对应目录下的 `.env.example` 为 `.env`，填入自己的 OpenAI 兼容接口配置，再去掉 `--dry-run`。

运行测试：

```bash
python3 -m pip install -r requirements.txt
python3 -m pytest -q
```

---

## 仓库结构

```text
ai-hub/
├── README.md                 # 总库说明、命名规范、智能体索引
├── LICENSE                   # MIT
├── requirements.txt          # 测试依赖
├── .gitignore
├── tests/                    # 两个智能体的 dry-run 端到端测试
└── agents/
    ├── ai-theme/             # AI Theme
    │   ├── README.md
    │   ├── .env.example
    │   ├── prompts/
    │   ├── workflow/
    │   └── examples/
    └── ai-video/             # AI Video
        ├── README.md
        ├── .env.example
        ├── prompts/
        ├── workflow/
        └── examples/
```

---

## 贡献新智能体

1. 选定公开名称 `AI <Domain>` 与目录 `agents/ai-<slug>/`。
2. 按固定布局补齐 `README.md`、`prompts/`、`workflow/`、`examples/`、`.env.example`。
3. 提供 `--dry-run`，保证无密钥也能端到端跑通。
4. 在 `tests/` 增加对应测试，并更新本页总览表。

---

## 许可证

本仓库以 [MIT License](LICENSE) 开源。
