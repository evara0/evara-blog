# 博客使用与维护手册

[回到设计手记](../README.md)

这里记着我怎么在本地运行博客、往各个栏目里添内容，以及改完页面后如何检查。文中的相对路径从仓库根目录算起。

[启动](#环境与启动) · [内容目录](#管理站点内容) · [修改页面](#修改页面) · [书影音](#发布书影音记录) · [技术文章](#发布-markdown-技术文章) · [见闻](#发布见闻与本机预览) · [测试](#测试) · [访问统计](#后端访问统计)

## 栏目与入口

- `/`：主页，依次展示签名与可选的心情表情、最近发布的两篇技术文章、最近一天的正在做便签。
- `/now`：最近便签、月历与逐条翻页。
- `/blog`：Markdown 与 HTML 技术文章目录，`/blog/<slug>` 阅读正文。
- `/records/media`：书籍、电影、动漫、剧集、游戏和专辑的封面墙。
- `/articles`：见闻转盘与正文。旧入口 `/records/notes` 跳转到这里。
- `/me`：个人介绍、个人项目、足迹地图和时间线。旧地址 `/projects` 和 `/static/projects.html` 跳转到 `/me#projects`。

六项导航互通。旧记录汇总地址 `/records` 仍可访问。首页使用悬挂纸签，导航样式、插画和 IM Fell English 字体及许可证位于 `app/static/curtain-home/`。其他页面使用 `app/static/navigation.css` 中的纯文字导航，栏目名优先使用系统中的华文宋体。Quicksand 字体及许可证位于 `app/static/fonts/`，中文使用系统字体回退。

## 环境与启动

需要 Python 3.11+ 和 [uv](https://docs.astral.sh/uv/)。在源码项目根目录执行：

```bash
uv sync --frozen
uv run --frozen uvicorn app.main:app --host 127.0.0.1 --port 2526
```

访问 [主页](http://127.0.0.1:2526/)、[正在做](http://127.0.0.1:2526/now)和[个人页](http://127.0.0.1:2526/me)。Ctrl+C 停止，重新执行启动命令即可重启。开发时可添加 `--reload` 自动重载 Python 代码。只需要应用依赖时可用 `uv sync --no-dev --frozen` 和 `uv run --no-dev --frozen`。

Node.js 只用于保留的旧宇宙行为测试，不是网站运行依赖，无需 npm 安装。

## 管理站点内容

站点的 TXT、Markdown 和书影音 JSON 内容统一放在项目根目录的 `resources/`。

```text
resources/
├── signatures/YYYY-MM-DD.txt   # 当天的签名
├── moods/YYYY-MM-DD.txt        # 当天的可选表情
├── notes/YYYY-MM-DD.txt        # 正在做便签
├── personal/YYYY-MM-DD.txt     # 个人介绍，读取最新日期
├── footprints/visits.json      # 个人足迹到访记录
├── articles/<分类目录>/YYYY-MM-DD-<slug>.md  # 技术文章（也支持 .html）
├── articles/assets/<slug>/    # 技术文章的图片和样式
├── project_cards.json         # 个人项目卡片
├── carousel/catalog.json       # 图文文章目录；配图放在 carousel/covers/
├── media/records.json          # 书影音记录，封面放在 media/covers/
├── media/reviews/<slug>.md     # 书影音长评
└── examples/                  # 内容格式示例
```

可在 `resources/moods/YYYY-MM-DD.txt` 中选填一个常见表情，例如 🌿 或 ☀️，文件使用 UTF-8。首页读取服务器当天的文件，把表情放在签名前。留空或省略该文件时只显示签名，修改后刷新即可。

便签位于 `resources/notes/`，使用 UTF-8，文件名必须是有效日期，例如 `2026-09-23.txt`。

保存后刷新即可。页面展示不晚于运行环境当天的最近便签。未来日期可出现在月历，但不会提前成为最新内容。月度便签每页一条，默认显示当月最新便签，上一页查看更早的便签，下一页查看更新的便签。点击月历中有标记的日期可直接查看当天便签。

同一屏幕下，最新便签和便签归档各自保持固定高度。长便签保留换行，可在正文内滚动阅读，或用 Tab 聚焦正文后按方向键滚动。切换便签后从首行开始显示。

最新便签和归档优先使用华文宋体。顶格的主题可以单独写一行，例如 `Evals：`，也可以写成 `日语：复习单词`。桌面上主题在左、正文在右，窄屏或主题较长时上下排列。无标题的文字直接显示。

正在做页面分为技术面和个人面。新旧便签都按顶格主题行分类。Blog、追番、日语、扒谱、音乐、电影、阅读、生活、心情和旅行归入个人面，其余主题默认归入技术面。

顶格写 `Blog：`、`blog:` 或单独一行 `Blog`，该主题和后续正文就会出现在个人面，直到下一个主题。Blog 不区分大小写。早期便签中，顶格、无冒号且含「个人blog」或「个人 Blog」的记录只将该行归入个人面。

可单独一行写 `[个人]` 或 `[技术]` 手动指定分类，直到下一个标记。手动标记优先于自动识别。分类只影响双面展示，原始文件和首页内容不会被改写。

将签名写入 `resources/signatures/YYYY-MM-DD.txt`。服务器当天的文件显示在首页顶部和其他页面页尾，保存后刷新生效。文件支持 UTF-8 BOM、多行和 HTML 纯文本转义。当天签名缺失、空白、不可读或编码错误时省略签名区域。可复制 `resources/examples/signature.example.txt` 为日期文件后编辑。

实际心情、便签、签名、个人介绍、足迹、文章、图文目录和书影音内容由使用者维护，默认不进入 Git。各类别目录的 `.gitkeep` 和 `resources/examples/` 随源码纳入版本管理；`resources/html-script-allowlist.toml` 存放本地 HTML 脚本授权配置，也不进入 Git。已有环境升级时，将旧签名文件（`resources/signature.txt` 或项目根目录的 `signature.txt`）移到 `resources/signatures/`，并用对应日期命名。仍在旧根目录的 `moods/`、`notes/` 和 `articles/` 移到 `resources/`，保留相对结构。目标同名内容先核对再迁移。重启服务后，原页面地址可继续使用。

## 修改页面

| 内容 | 文件 |
| --- | --- |
| 主页与正在做 | `app/static/index.html`、`app/templates/home.html`、`app/static/now.html` |
| 公共样式与便签交互 | `app/static/style.css`、`app.js` |
| 栏目与个人页结构 | `app/static/records.html`、`record-media.html`、`me.html` |
| 个人项目画廊 | `app/templates/_external_project_cards.html`、`app/static/projects/` |
| 书影音与白树 | `app/templates/_media_records.html`、`app/templates/_media_roost.html`、`app/static/media/` |
| 个人介绍与足迹 | `resources/personal/YYYY-MM-DD.txt`、`resources/footprints/visits.json` |
| 技术文章内容 | `resources/articles/<分类目录>/YYYY-MM-DD-<slug>.md` 或 `.html` |
| 技术博客模板与排版 | `app/templates/blog.html`、`app/static/technical-blog.css` |
| 见闻页面与样式 | `app/templates/articles.html`、`app/static/articles/` |
| 保留的旧宇宙页面 | `app/legacy/me.html`；相关资源 `app/static/me.css`、`me.js`、`me-scene.js` |
| 路由与签名 | `app/main.py` |
| 便签读取 | `app/notes.py` |

静态文件保存后刷新即可，缓存时强制刷新；后端代码更新需要重启或开发模式自动重载。修改导航或站名时同步各页面的导航和标题。

## 配置外部项目卡

将已有的 `app/project_cards.json` 复制到 `resources/project_cards.json`，目标已存在时保留目标文件。新环境可复制 [项目卡示例](../resources/examples/project_cards.example.json)。使用 `EVARA_RESOURCES_DIR` 时，文件位于指定资源根目录。实际项目卡配置不纳入 Git，请随站点内容备份。编辑 `resources/project_cards.json`。每个条目填写 `title`（名称）、`description`（简介）和 `url`（HTTP 或 HTTPS 链接）。页面只展示有效的配置项，按数组顺序排列。没有有效项目时显示「暂无项目」。保存后刷新 `/me#projects` 即可查看。可选字段 `cover` 用于选择配色和图标。可选值为 `loop`（绿色链环）、`cards`（暖橘色卡片）和 `journal`（靛蓝色刊页）。省略或填入未知值时使用 `loop`。

## 发布书影音记录

在项目根目录创建 `resources/media/records.json`，填写 UTF-8 JSON 数组。可以复制 [虚构条目示例](../resources/examples/media.example.json) 到该位置，再把 [示例封面](../resources/examples/media-covers/) 复制到 `resources/media/covers/` 后编辑。作品按类别分行，同行按数组顺序展示，保存后刷新 `/records/media` 即可，无需重启。缺少文件或数组为空时显示空状态，文件打不开、JSON 不完整或必填字段无效时显示读取失败提示。

| 字段 | 填写方式 |
| --- | --- |
| `title` | 必填，非空标题。搜不到的作品也可直接手填。 |
| `category` | 必填，`book`（书籍）、`movie`（电影）、`anime`（动漫）、`series`（剧集）、`game`（游戏）、`album`（专辑）。旧值 `film-tv` 归入电影，`music` 归入专辑。 |
| `cover` | 可选，将允许公开的图片放在 `resources/media/covers/`，填写该目录内的文件名，如 `coast.png`。支持 PNG、JPEG、GIF、WebP 和 AVIF。文件缺失或无法提供时在相同尺寸的封面位置显示占位。 |
| `date` | 可选，阅读、观看或聆听的日期，格式为 `YYYY-MM-DD`。 |
| `rating` | 可选，0 到 10 的数字。 |
| `comment` | 可选，公开短评，按纯文本显示。 |
| `review` | 可选，长评的文件标识，如 `after-the-rain`。使用小写字母、数字和连字符。 |
| `source_url` | 可选，读者可点击的公开 HTTP(S) 来源。 |

要发布长评，给作品加上 `"review": "after-the-rain"`，将正文保存为 UTF-8 的 `resources/media/reviews/after-the-rain.md`。作品名来自 JSON，Markdown 文件直接写正文即可。刷新后卡片会出现箭头，读者可打开 `/records/media/reviews/after-the-rain`。想引用图片时可填写图片的公开 URL。

`resources/media/` 默认被 Git 忽略，实际记录、封面和长评需要随站点内容单独备份或部署。示例文件随源码保存，只有复制到公开目录后才会显示。

### 从 Watcharr 选录观影记录

1. 在 Watcharr 的个人资料处导出观看列表 JSON，将原始导出存放在仓库和站点目录之外。
2. 在本地打开导出，按标题和观看状态逐条核对，只挑选明确愿意公开的作品。日期确认是观影日期后再填写，评分确认原量纲后再换成十分制。无法确认时省略。当前流程以模拟导出验收，实际实例的导出结构、字段名和含义需按你的版本核对。
3. 在临时副本中按上表重建所选对象，电影的类别填 `movie`。例如，假设导出中有公开的虚构电影「海岸夜行」和未选的「山谷回声」，则只合入 `{"title":"海岸夜行","category":"movie","date":"2026-10-02"}`。短评、来源链接和封面逐项核对后才填入。
4. 对照现有目录，决定修订还是追加。可用 `uv run --frozen python -m json.tool <待检查文件>` 检查 JSON 语法，再把核对后的数组保存为 `resources/media/records.json`。
5. 刷新页面，检查公开字段、封面和展示顺序。核对暂存候选和站点发布目录，确保未选记录、私人字段和原始导出都留在站点之外。

## 发布 Markdown 技术文章

每篇文章放在 `resources/articles/<分类目录>/`，文件名使用 `YYYY-MM-DD-<slug>.md`，例如 `resources/articles/python/2026-01-01-hello-python.md`；日期必须与 front matter 一致，slug 使用小写英文字母、数字和连字符。可复制 `resources/examples/article/index.md` 作为起点。文件使用 UTF-8，开头为 YAML front matter：

```markdown
---
title: "文章标题"
date: 2026-01-01
summary: "文章摘要"
tags: [Python, 笔记]
draft: false
---

## 第一节

正文与 ![图片说明](image.png)
```

`title`、`date`、`summary`、`tags` 必填；标题与摘要为非空字符串，日期为 `YYYY-MM-DD`，标签为字符串列表（可以为空）。`draft` 可省略，默认为 `false`，设为 `true` 时不公开。日期晚于服务器本地当天、元数据无效或文件无法读取的文章不会出现在列表，正文和图片也返回 404；无效条目会在服务日志中提示。相同日期按 slug 排序。保存或新增文件后刷新即可，无需重启。

技术博客左侧大类由 JSON 配置，正文 `category` 必须是其中的类别。默认配置位于 `app/blog_categories.json`；可复制为 `resources/blog-categories.json` 并编辑：

```json
{
  "categories": ["AI", "Python", "Skills", "日语", "其他"],
  "default": "其他",
  "directories": {"ai": "AI", "python": "Python", "skills": "Skills", "japanese": "日语", "other": "其他"}
}
```

分类目录由 JSON 的 `directories` 映射到类别，默认映射为 `ai` → `AI`、`python` → `Python`、`skills` → `Skills`、`japanese` → `日语`、`other` → `其他`。分类目录中的文章以目录为准，无需填写 `category`，已有字段也不会覆盖目录分类。旧平铺文件仍按 front matter 的 `category` 分类，未填写时归入 `default`。本地自定义配置要自行填写 `directories`，目录名只能使用小写英文、数字和连字符且须与类别一一对应；未映射的目录不读取。跨位置重复 slug 的文章不发布。每篇文章属于一个大类，`tags` 用于展示和关键词检索。配置保存后刷新生效；本地覆盖文件被 Git 忽略，须随个人内容备份。

正文支持 Markdown、表格、代码块和自动标题目录，原始 HTML 不执行。图片放在 `resources/articles/assets/<slug>/` 或其子目录，正文使用相对路径，例如 `![说明](image.png)`。支持 PNG、JPEG、GIF、WebP、AVIF，不开放 SVG、其他文件或目录外路径。正文无需 JavaScript。

技术文章与配图默认由 Git 忽略。文章目录链接支持以 slug 为锚点，启用脚本时旧的 `/blog#<slug>` 书签可跳转到独立正文页。

## 发布 HTML 技术文章

将完整的 UTF-8 文档保存为 `resources/articles/<分类目录>/YYYY-MM-DD-<slug>.html`。文件开头使用与 Markdown 相同的 YAML front matter（含 `title`、`date`、`summary`、`tags`），其后写完整 HTML 文档：

```html
---
title: 文章标题
date: 2026-12-02
summary: 文章摘要
tags: [HTML, 示例]
category: 其他
---
<!doctype html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>文章标题</title>
  <meta name="date" content="2026-12-02">
  <meta name="description" content="文章摘要">
  <meta name="keywords" content="HTML, 示例">
  <meta name="draft" content="false">
</head>
```

文章会和 Markdown 一起进入目录与首页排序。同日期和 slug 同时存在 Markdown 和 HTML 时优先使用 Markdown；同 slug 的不同日期文件视为冲突。HTML 的 front matter 不会传给浏览器，CSS 和配图放在 `articles/assets/<slug>/` 并使用相对路径。HTML 默认在静态沙箱中展示，表单和外部脚本被禁用。旧目录格式仍可读取。

### 迁移旧文章

先备份文章与配置，在项目根目录将旧目录复制到一个尚不存在的隔离目标目录：

```powershell
uv run --frozen python -m scripts.migrate_flat_articles resources/articles backups/flat-articles-preview --config resources/blog-categories.json
```

脚本不修改源目录，不覆盖已有目标；分类使用文章中的 `category` 或配置的默认类别，不读取旧 JSON 文章映射。核对输出、图片及 HTML 后，须在新代码生效时再切换内容目录，保留原目录作为回退。运行中的旧版代码不能读取平铺文件。

### 授权互动 HTML

核对内联 JavaScript 后，将它的哈希登记在 `resources/html-script-allowlist.toml`。例如在项目根目录执行以下命令，为指定文章生成配置片段。将片段加入已有配置，保留其他已核对的条目。

```bash
python -c "import json; from app.article_scripts import inline_script_hashes; from app.markdown_articles import read_article; from pathlib import Path; slug='transformer-translation'; doc=read_article(Path('resources/articles'), slug); print(f'[{slug}]'); print('script_hashes = ' + json.dumps(inline_script_hashes(doc.body)))"
```

页面内嵌和单独打开的正文使用同一份授权。文章的脚本集合须与配置完整匹配，变更任何脚本后需重新核对并更新哈希。删除对应表或保存不匹配的配置后，刷新即回到静态模式。授权配置由 Git 忽略，部署时与对应 HTML 一起同步到服务端。

## 发布见闻与本机预览

将公开文章写入 `resources/carousel/catalog.json` 的 UTF-8 数组；文件缺失或数组为空时显示空状态。数组顺序即目录顺序。每篇使用唯一的 `slug`（小写字母、数字及连字符，例如 `morning-walk`），填写 `title`、`summary`、`cover`、`cover_alt` 及至少包含一段文字的 `paragraphs` 数组。将图片放入 `resources/carousel/covers/`，`cover` 填写对应的站内地址，例如 `/articles/images/morning.webp`，建议使用 4:3 图幅。仅目录中引用的图片可访问。正文段落按纯文本展示，保存后刷新生效。数组为空时，公开文章页显示空状态。

转存文章时，可填写 `author` 署名和 `source_url` 原文地址。正文配图写入 `images`，每张填写 `/articles/images/<文件名>` 格式的站内 `src`、替代文字 `alt`、实际像素 `width` 和 `height`，以及插入位置 `after_paragraph`（从第 1 段开始编号）。

从旧版本迁移时，将原 `app/articles.json` 复制到新路径，将图片复制到 `resources/carousel/covers/` 并将 JSON 中的图片地址改为 `/articles/images/<文件名>`；若有重名文件须先改名。更新部署前请单独备份实际内容。

在项目根目录启动本机样例：

```bash
uv run --frozen python -m scripts.preview_articles
```

打开 [文章预览](http://127.0.0.1:8791/articles)。预览进程仅监听回环地址，从 `tests/fixtures/articles/` 读取四篇带「本机验收样例」标记的内容和封面。常规启动读取正式目录。

## 维护个人介绍与足迹

在 `resources/personal/` 创建 UTF-8 文件，命名为有效日期，例如 `2026-12-06.txt`。个人页读取文件名日期最新的文件（未来日期也参与排序），按纯文本展示并保留换行；空文件或缺失时显示空状态，读取失败时显示提示。可参考 `resources/examples/personal.example.txt`。保存后刷新即可。

`resources/footprints/visits.json` 是按单次到访填写的 UTF-8 数组，可参考 `resources/examples/footprints.example.json`。每条记录包含 `cityId`、显示用的 `city`、`date`（`YYYY-MM-DD` 或 `YYYY-MM`）和 `note`；居住经历可以使用起始月份作为 `date`，并在 `note` 中写明完整起止月份。可附 `photo` 对象，内含同源图片的 `src` 和替代文字 `alt`。同一城市的历次记录使用相同的 `cityId`。时间线与地图分别加载，城市缺少点位时仍可在时间线阅读。缺失文件或空数组显示空状态，JSON 错误显示读取提示。保存后刷新即可。若旧环境在 `app/static/footprints/visits.json` 中有记录，核对后复制到新路径，避免覆盖已有内容。

介绍和足迹文件不进入 Git 或代码发布包；不同环境的内容需分别维护和备份，代码发布后还需将对应内容放入服务器共享 `resources/` 才会显示。

`app/static/footprints/atlas.svg` 是站内托管的海报式示意底图，使用 [Natural Earth 1:10m 公共领域地理数据](https://www.naturalearthdata.com/about/terms-of-use/) 绘制。它和 `map.json` 使用同一兰伯特投影。公开发布前核对适用的地图要求。

| 字段 | 内容 |
| --- | --- |
| `image` | `src`（从 `/` 开始的同源路径）、图幅 `width` 和 `height`、`alt`、`source`。 |
| `provinces` | 对象数组。每项包含唯一的 `id`、`name` 和 `polygons`。`polygons` 是多边形数组，每个多边形由至少三个 `[x, y]` 顶点组成，闭合由地图处理。多个分离区域可填写多个多边形。 |
| `cities` | 对象数组。每项包含 `id`（与到访的 `cityId` 对应）、`name`、`province`（对应省级地区 `id`）和 `[x, y]` 格式的 `point`。 |
| `notice` | 可选的图幅说明，供本地验收标明样例数据。 |

修改底图配色或图幅时，从 [Natural Earth 5.1.2 GeoJSON](https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2/geojson) 获取脚本引用的五份图层，运行 `python scripts/render_footprints_atlas.py <GeoJSON目录>` 同时生成图幅和坐标。手动新增点位时，图幅左上角的像素坐标 `(px, py)` 对应 `[px / width, py / height]`。更换图幅后在总览、地区聚焦和手机视口复核地图与标记。Leaflet 1.9.4 随源码分发，许可证位于 `app/static/vendor/leaflet/`。

## 旧个人页

宇宙探索已关闭。旧 `/me` 现为个人页，公开别名 `/static/me.html` 临时重定向到 `/me`；旧 HTML 保存在非公开的 `app/legacy/me.html`，相关资源保留供将来恢复。

## 测试

在项目根目录、包含 dev 依赖的环境执行：

```bash
uv run --frozen python -m unittest discover -s tests -v
node --test tests/test_personal_interactions.cjs
```

共享应用测试覆盖页面路由、导航、签名转义、便签 API 与筛选；旧宇宙源码的独立测试仍可运行。实际运行内容不会因测试被改写。

## 规划与 Git 边界

共享 `openspec/` 维护应用需求、设计和任务。默认 Git 内容包括应用、字体与许可证、依赖清单和锁文件、应用测试、通用说明与产品规划。

本机资料由忽略规则排除：`deploy/`、`MAINTENANCE.md`、`TECH_STACK.md`、`openspec-local/`，本机发布／备份辅助脚本及相应测试，以及实际内容、虚拟环境、缓存、备份和生成文件。新的源码检出不提供私人部署环境；本机已有工具继续保留在原路径。

维护者的部署与维护规划在 `openspec-local/openspec/`。本机目录存在时进入 `openspec-local` 运行 OpenSpec CLI，与共享规划独立；具体操作、地址和配置仅记录在被忽略的维护资料中。Git 提交或推送不触发服务器发布。

## 个人页版本回退

应用源码版本通过 Git 管理。现有本机还保留个人页九文件快照工具和原版 ZIP，工具与维护记录不随共享仓库交付，具体备份路径及恢复命令见本地维护资料。

本机快照恢复会一并还原其记录的 README、维护卡和打包脚本；恢复前会验证清单并保存当前版。恢复后再次提交前复查本地资料忽略边界和通用 README，避免带回实际环境信息。服务器实际内容须另行备份，程序回退不等于内容恢复。

## API

- `GET /api/current`：运行环境当天日期和最近便签，无内容时 note 为 null。
- `GET /api/notes?month=YYYY-MM`：指定月份便签，从新到旧；参数格式不合法返回 422。


## 后端访问统计

FastAPI 记录公开页面浏览、书影音来源链接点击和页面可见停留时间。技术文章按独立正文页统计，历史的旧文章打开事件仍可查询。数据默认写入站点目录下的 `.site-data/analytics.sqlite3`。线上可用 `EVARA_ANALYTICS_DB` 指定一个受限的持久化路径，应用进程和维护者应使用同一配置。`EVARA_ANALYTICS_DB=off` 可关闭采集。使用 Uvicorn 反向代理时，只将实际入口加入 `--forwarded-allow-ips`，并确认入口向应用传递可信的客户端地址和协议。确认 HTML 请求到达 FastAPI，或明确记录入口缓存导致的覆盖范围。

维护命令在服务器上执行，日期按 Asia/Shanghai 计算，`--to` 不含当天。日报可用 `--save` 保存已结束日期的快照。

```powershell
uv run --frozen python -m app.analytics summary --from 2026-12-01 --to 2026-12-02
uv run --frozen python -m app.analytics daily --from 2026-12-01 --to 2026-12-02 --save
uv run --frozen python -m app.analytics details --from 2026-12-01 --to 2026-12-02 --show-ip
uv run --frozen python -m app.analytics cleanup --scope ips --before 2026-12-01
```

默认统计排除识别到的爬虫。到访按同一浏览器连续 30 分钟无活动切分，跨日到访归入开始当天。禁用 Cookie 的访问仍计入 PV，归入无法关联的明细。停留统计反映页面可见时间，上报缺失以未知处理。

访问事件、IP 和已保存的日报默认全量保留。清理命令默认预览，只有附加 `--execute` 才会删除。`--scope ips` 只删除指定日期之前的 IP。`--scope events` 删除指定日期之前开始的浏览和关联明细，并保留已保存的日报快照。需要保留日报时，先使用 `daily --save` 生成对应日期的快照。
