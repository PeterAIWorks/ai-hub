# 图生视频运动提示词

把静态分镜变成短镜头时，使用克制的治愈系运动，避免剧烈晃动。

## 模板

```text
{{CAMERA_MOTION}}. Gentle healing short-film motion, keep the 2D storybook illustration style, stable character identity, soft natural movement, no morphing, no extra limbs, no text.
```

## 推荐运动词

| 场景功能 | camera_motion |
| --- | --- |
| 开场建立 | slow push-in |
| 观察细节 | gentle pan left / right |
| 微小动作 | subtle character motion |
| 收束 | slow pull-back |

## 适配说明

- Kling / 即梦 Seedance / Runway 风格网关都可接收「首帧图 + 运动提示词」。
- 本仓库 Stage 3 通过 `VIDEO_SUBMIT_URL` 与 `VIDEO_POLL_URL` 提交并轮询。
- `--dry-run` 使用本地 ffmpeg（或回退方案）生成占位片段，便于无密钥验收整条流水线。
