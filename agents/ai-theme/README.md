# AI Theme

**推文分享与主题内容策划工作流**

把 builder 的原始笔记、复盘草稿或灵感碎片，整理成可直接发布的 X 内容包：

1. 一条润色后的主帖
2. 恰好 3 条自回复评论串（问题 / 方法 / 结果）
3. 一份信息图视觉 brief（JSON + Markdown）

适合日常分享工作流、工具试用、独立开发进展，而不必每次从空白文档重写推文结构。

---

## 架构

```text
原始笔记 (Markdown)
        │
        ▼
┌───────────────────┐
│  解析标题与要点    │
└─────────┬─────────┘
          │
          ├──► 主帖润色提示词
          ├──► 三段自回复提示词
          └──► 信息图提示词
                    │
                    ▼
        主帖 + thread + visual brief
```

- `--dry-run`：本地规则引擎，不访问网络，适合演示、测试和改模板前的对照。
- 默认模式：读取 `.env` 中的 OpenAI 兼容接口，按 `prompts/` 模板调用大模型。

目录：

```text
agents/ai-theme/
├── README.md
├── .env.example
├── prompts/
│   ├── main_post_polisher.md
│   ├── comment_thread_generator.md
│   └── infographic_prompt_generator.md
├── workflow/
│   ├── run.py
│   ├── theme_engine.py
│   ├── llm_client.py
│   └── common.py
└── examples/
    ├── sample-note.md
    └── output/
```

---

## 快速开始

在仓库根目录执行：

```bash
python3 agents/ai-theme/workflow/run.py \
  --input agents/ai-theme/examples/sample-note.md \
  --output /tmp/ai-theme-out \
  --dry-run
```

成功后会看到：

```text
/tmp/ai-theme-out/
├── main-post.md
├── thread.md
├── visual-brief.json
├── visual-brief.md
├── package.json
└── package.md
```

仓库里的参考输出位于 [`examples/output/`](examples/output/)。

### 接入真实模型

```bash
cp agents/ai-theme/.env.example agents/ai-theme/.env
# 编辑 .env，填入 OPENAI_API_KEY 与可选的 OPENAI_BASE_URL / OPENAI_MODEL

python3 agents/ai-theme/workflow/run.py \
  --input agents/ai-theme/examples/sample-note.md \
  --output /tmp/ai-theme-live \
  --model gpt-4o-mini
```

未配置密钥时，请继续使用 `--dry-run`。

---

## 日常用法建议

1. 先用条目记下事实：做了什么、耗时变化、可复用步骤、下一步。
2. 运行 AI Theme，先看主帖是否有具体钩子。
3. 检查 3 条自回复是否分别承担背景、方法和结果。
4. 把 `visual-brief.json` 里的 `image_prompt` 交给图像工具，或按 Markdown brief 自行排版。
5. 发布时：主帖 + 三条自回复按顺序发出，配图使用信息图。

---

## 定制

- 改语气、长度、禁用词：编辑 `prompts/` 下三份模板。
- 改 dry-run 句式：编辑 `workflow/theme_engine.py` 中的 `build_dry_run_package`。
- 换模型或中转网关：修改 `.env` 的 `OPENAI_BASE_URL` 与 `OPENAI_MODEL`。
- 换输入：任何带标题和条目的 Markdown 笔记都可以作为 `--input`。

提示词占位符：

| 占位符 | 含义 |
| --- | --- |
| `{{NOTE}}` | 原始笔记全文 |
| `{{MAIN_POST}}` | 已润色主帖 |

---

## 命令参数

| 参数 | 说明 |
| --- | --- |
| `--input` / `-i` | 原始笔记路径，默认 `examples/sample-note.md` |
| `--output` / `-o` | 输出目录，默认 `examples/output` |
| `--dry-run` | 本地生成，不调用 API |
| `--model` | 覆盖环境变量中的模型名 |
| `--print-json` | 额外打印完整 JSON 结果 |
