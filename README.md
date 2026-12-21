# EVARA’S BLOG

*Keep documenting. Keep designing. Keep&nbsp;growing.*

这是我的个人博客，写技术，也记生活。我把源码公开，顺便记下这个小站是怎么一点点长出来的。

博客用 FastAPI 和原生 HTML、CSS、JavaScript 搭建，支持 Markdown 和 HTML 文章，无需前端编译。

## 帷幕下的纸签

首页的导航是一排用细线吊着的纸签，每张都故意歪了一点。

| 栏目 | 路径 | 翻开看看 |
| --- | --- | --- |
| 首页 | `/` | 今天的签名、最新文章和最近一张便签。 |
| 正在做 | `/now` | 按月历翻便签，看看那天在写代码，还是在追番。 |
| 个人项目 | `/projects` | 我做过的小项目，点开卡片就能去逛逛。 |
| 文章 | `/blog` | 按主题整理的技术笔记，记下问题和解法。 |
| 书影音 | `/records/media` | 一面封面墙，放着书、电影、动漫、剧集、游戏和专辑。 |
| 见闻 | `/articles` | 用转盘翻阅图文，逛逛我留意到的人和事。 |
| 个人 | `/me` | 一段自我介绍，和一张标着我去过哪些地方的地图。 |

## 藏在页面里的小设计

看完《拾荒者统治》，我在书影音的封面墙旁种了一棵白树。纸鸟纷纷落下，藏进树皮的细纹里。猜猜，点哪道树纹能惊起飞鸟？

![白鸟落在树上，融入树皮，点击后重新飞起。](docs/images/white-tree.gif)

| [首页的窗帘](app/static/curtain-home/home.js) | [见闻的转盘](app/static/articles/carousel.js) |
| --- | --- |
| ![帷幕下的缎带、手账与便签](docs/images/home.jpg) | ![转盘与当前选中的见闻封面](docs/images/dial.jpg) |
| 往下读，窗帘就慢慢拉开。 | 像给收音机调台一样，转一格，换一篇。 |

*画面取自博客，使用示例内容。动图中的圆圈标示点击位置。*

## 项目结构

从 [`app/main.py`](app/main.py) 可以顺着上面的路径找到各个页面。想看白树怎么藏住飞鸟，可以对照[树的 SVG](app/templates/_media_roost.html) 和[飞鸟的动作脚本](app/static/media/roost.js)。

```text
evara-blog/
├── app/               博客应用
│   ├── main.py        FastAPI 入口与页面路由
│   ├── templates/     Jinja2 页面模板与片段
│   ├── static/        静态页面、样式、交互脚本与插画
│   └── legacy/        旧版个人页
├── resources/         站点内容与格式示例
├── scripts/           文章迁移、见闻预览与足迹地图绘制工具
├── tests/             自动化测试与样例数据
├── openspec/          功能规范、设计决策与历次变更
└── docs/              维护手册与演示素材
```

[博客源码](app/) · [设计存档](openspec/changes/archive/) · [写作与维护手册](docs/guide.md)
