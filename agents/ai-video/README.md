# AI Video

**四步 AI 治愈系视频推文流水线**

把一句主题或一段 brief，推进成可继续精修的短片资产：

1. **Stage 1 脚本分镜**：大模型生成治愈系小故事、旁白、时长、统一 2D 插画提示词、镜头运动和字幕时间轴。
2. **Stage 2 批量出图**：按分镜生成关键帧；支持 OpenAI Images 兼容接口，也可只导出 Midjourney / 即梦提示词包；带本地断点续跑。
3. **Stage 3 图生视频**：可插拔的异步提交 / 轮询适配器（Kling / 即梦 Seedance / Runway 风格网关）；`--dry-run` 用本地占位片段保证端到端可验证。
4. **Stage 4 剪映拼装**：生成同步 `.srt`、可选 TTS 配音钩子，以及可导入剪映专业版的草稿包（`draft_content.json`、`draft_meta_info.json`、素材清单）。

---

## 架构

```text
brief.md
   │
   ▼
Stage 1  script     → stage1/storyboard.json + script.md
   │
   ▼
Stage 2  images     → stage2/frames/*.png + prompt-pack + checkpoint
   │
   ▼
Stage 3  video      → stage3/clips/*.mp4 + checkpoint
   │
   ▼
Stage 4  jianying   → subtitles.srt + voiceover.wav + jianying_draft/
```

`--dry-run` 不访问付费接口：

- Stage 1 使用内置样例故事结构，并按 brief 标题写入分镜。
- Stage 2 用标准库绘制统一风格的 2D 占位分镜图，同时导出提示词包。
- Stage 3 优先调用本机 `ffmpeg` 把静帧铺成 mp4；若未安装 ffmpeg，则保留静帧回退文件。
- Stage 4 写出真实 SRT、静音 WAV 和剪映草稿 JSON。

---

## 快速开始

在仓库根目录执行：

```bash
python3 agents/ai-video/workflow/run.py \
  --input agents/ai-video/examples/sample-brief.md \
  --output /tmp/ai-video-out \
  --stage all \
  --dry-run
```

只跑其中一步：

```bash
python3 agents/ai-video/workflow/run.py --stage script --dry-run --output /tmp/ai-video-out
python3 agents/ai-video/workflow/run.py --stage images --dry-run --output /tmp/ai-video-out
python3 agents/ai-video/workflow/run.py --stage video --dry-run --output /tmp/ai-video-out
python3 agents/ai-video/workflow/run.py --stage jianying --dry-run --output /tmp/ai-video-out
```

单步运行 `images` / `video` / `jianying` 时，输出目录里需要已有前置阶段产物。

参考输出见 [`examples/output/`](examples/output/)。

---

## 接入真实服务

```bash
cp agents/ai-video/.env.example agents/ai-video/.env
```

按需填写：

| 阶段 | 关键变量 | 说明 |
| --- | --- | --- |
| Stage 1 | `OPENAI_API_KEY` `OPENAI_BASE_URL` `OPENAI_MODEL` | OpenAI 兼容聊天接口 |
| Stage 2 | `IMAGE_PROVIDER=openai` `IMAGE_API_KEY` `IMAGE_BASE_URL` | Images API 或兼容端点 |
| Stage 2 | `IMAGE_PROVIDER=prompt-pack` | 只导出提示词包，并生成本地占位图以便后续阶段继续 |
| Stage 3 | `VIDEO_SUBMIT_URL` `VIDEO_POLL_URL` `VIDEO_API_KEY` | 通用异步图生视频网关 |
| Stage 4 | `TTS_PROVIDER=openai` | 可选配音；默认写静音轨，方便先对画面和字幕 |

Stage 3 约定：

- 提交：`POST VIDEO_SUBMIT_URL`，JSON 含 `image_base64`、`prompt`、`duration_sec`
- 返回：`id` / `job_id` / `task_id`
- 轮询：`GET VIDEO_POLL_URL`，把 `{job_id}` 或 `{id}` 换成任务号
- 完成：`status` 为 `succeeded` / `completed` 等，并提供 `video_url`

不同厂商字段不一致时，可在网关层做一次映射，再接到上述变量。

---

## 输出说明

```text
output/
├── pipeline-summary.json
├── stage1/
│   ├── storyboard.json
│   └── script.md
├── stage2/
│   ├── frames/s01.png ...
│   ├── prompt-pack.md
│   ├── prompt-pack.json
│   ├── checkpoint.json
│   └── manifest.json
├── stage3/
│   ├── clips/s01.mp4 ...
│   ├── checkpoint.json
│   └── manifest.json
└── stage4/
    ├── subtitles.srt
    ├── voiceover.wav
    └── jianying_draft/
        ├── draft_content.json
        ├── draft_meta_info.json
        ├── asset_manifest.json
        ├── subtitles.srt
        ├── IMPORT.md
        └── assets/
```

Stage 2 / 3 会读取 `checkpoint.json`。若某场景已完成且文件仍在，重跑时会跳过该场景。

---

## 定制

- 改故事结构与分镜字段：编辑 `prompts/healing_script_storyboard.md`
- 改出图风格：编辑 `prompts/keyframe_illustration.md` 与 Stage 1 的 `style_bible`
- 改镜头运动：编辑 `prompts/image_to_video_motion.md`
- 改画幅：`.env` 中的 `VIDEO_WIDTH`、`VIDEO_HEIGHT`、`VIDEO_FPS`
- 改 dry-run 样例故事：编辑 `workflow/stage1_script.py` 中的 `build_dry_run_storyboard`

---

## 命令参数

| 参数 | 说明 |
| --- | --- |
| `--input` / `-i` | brief 路径，默认 `examples/sample-brief.md` |
| `--output` / `-o` | 输出目录，默认 `examples/output` |
| `--stage` | `all` / `script` / `images` / `video` / `jianying` |
| `--dry-run` | 本地样例模式 |
| `--model` | 覆盖 Stage 1 模型名 |
