# 2D 分镜插画提示词

把 Stage 1 的 `style_bible` 与单场景 `illustration_prompt` 合并，得到可直接交给图像模型的最终提示词。

## 合并模板

```text
{{STYLE_BIBLE}}

Scene {{SCENE_ID}}: {{ILLUSTRATION_PROMPT}}

Camera: {{CAMERA_MOTION}}
Consistent character design, 2D storybook illustration, soft lighting, vertical 9:16 composition, no text, no watermark.
```

## Midjourney 后缀

```text
--ar 9:16 --stylize 150 --v 6
```

## 即梦 / 通用中文补充

```text
竖构图，2D 绘本插画，角色外形与前序分镜保持一致，柔和光线，画面中不要出现文字和水印。
```

## 使用说明

- Stage 2 会为每个 scene 导出上述最终提示词。
- `--dry-run` 或 `IMAGE_PROVIDER=prompt-pack` 时，只写出提示词包，便于粘贴到 Midjourney 或即梦。
- 调用 OpenAI Images 兼容接口时，使用合并后的英文提示词。
