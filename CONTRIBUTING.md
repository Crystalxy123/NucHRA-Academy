# Contributing · 参与维护

For a correction, open an issue with the lesson ID, time, report edition and a public page or table reference. Describe the discrepancy and the proposed change. Avoid private records and identifiable plant or personal information. Technical statements should be checked against the exact edition cited.

提交勘误时，请注明课程集号、时间点、文献版本、页码或表号，并说明差异与建议。请勿提交个人信息、内部资料或未获授权的文件。技术内容须以引用的原始版本为准。

## Editorial sources · 维护入口

Edit the bilingual topic definitions in `metadata/courses.json`, references in `metadata/sources.json` and lesson metadata in `metadata/lessons.json`. The public catalog, CSV, BibTeX, reading copies and course guides are generated. Correct screen text in the matching VTT, then rebuild. Preserve stable IDs, asset names and release tags. A revised video needs a new ID. Do not replace an existing download.

专题、文献和单集信息分别在上述三个文件中维护。请修改对应 VTT 后重新生成阅读稿。不要手改生成的目录或覆盖旧视频。新专题可追加至课程和来源文件，未收录视频的专题不会显示。可拓展至 SPAR-H、THERP、动态 HRA、人因工程、数字化主控室、操纵员认知建模、人机交互、核事故案例和小型模块化反应堆。

## Adding videos · 新增视频

Use Python 3.9+, FFmpeg / ffprobe and authenticated GitHub CLI. Start in the repository root. Place new MP4s under `inbox/<course folder>/` or a separate directory. Matching `.zh-CN.vtt` files are optional. Keep unpublished files outside Git. Confirm sources, language, attribution, redistribution rights, captions and privacy before approving a record.

从仓库根目录执行。将新增 MP4 放入 `inbox/对应专题目录/`，例如 `inbox/02_IDHEAS-G_General-Methodology/`。如有简体中文字幕，请将同名前缀的 `.zh-CN.vtt` 放在旁边。扫描也会识别 MOV、MKV 和 WebM，发布前请另制 MP4 副本，保留原件。

```sh
python3 scripts/academy.py scan inbox --dry-run
python3 scripts/academy.py scan inbox
```

Review `build/review.json` locally. Fill in the English slug, bilingual titles and summaries, source key and course. Set `approved` to `true` only for cleared files. Existing local review entries are preserved by SHA-256. Use a meaningful English slug such as `Checking-Assumptions`. Set `cover_second` to select a frame or leave it null for automatic selection.

检查本地 `build/review.json`。核对专题、来源键、英文短名、中英文标题与简介，确认普通话音轨及发布权利后，将对应 `approved` 改为 `true`。来源键见 `metadata/sources.json`。第五专题需区分 `paper`、`database` 和 `handbook`。可在 `cover_second` 指定秒数，留空自动选帧。待审文件不会上传。

```sh
python3 scripts/academy.py sync --dry-run
python3 scripts/academy.py sync
python3 scripts/academy.py check
python3 scripts/academy.py upload --dry-run
python3 scripts/academy.py upload
git add README.md README_CN.md catalog.json assets courses metadata subtitles transcripts
git diff --cached --stat
git commit -m "Add reviewed lessons"
git push origin main
python3 scripts/academy.py check --online
```

`sync` stages byte-identical copies in ignored `build/videos/` and regenerates the library. `upload` only publishes locally staged, cataloged files. It checks remote digests and never clobbers a release asset. To retry another staging directory use `upload --input PATH`. A missing release for a new topic is created as a draft. Inspect it and publish it on GitHub before pushing the catalog. GitHub Pages serves the root of main. Run the online check after deployment. Pushes to main and pull requests run the local checks on GitHub. A manual run of the Course catalog workflow also checks public URLs.

同步只生成本地副本和目录。增量上传会比对 GitHub 校验值，跳过已有文件，同名冲突会中止。新专题首次创建草稿时，需先在 GitHub 核对并发布草稿，再推送目录。Pages 从 main 根目录自动部署，部署完成后再做在线检查。推送 main 或发起拉取请求时，GitHub 会自动执行本地校验。手动运行 Course catalog 工作流还会检查公开链接。若 GitHub 的文件限制变化，请按[官方说明](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)调整。任何超限副本都需单独核对课件清晰度。

## Provenance · 来源

The initial VTT files are OCR transcriptions of visible Mandarin captions sampled at six frames per second. Consecutive identical cues are merged. These are approximate reading aids, without an audio alignment guarantee. The metadata tracks the report each teaching sequence references. A citation does not certify all numerical examples in a video.

初始字幕按每秒六帧识别画面变化，合并连续相同文字，未逐字校听。文献对应教学单元的来源，不表示原文逐一验证了故事中的假设数字。
