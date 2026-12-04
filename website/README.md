# Ingot website / 官网与文档站

One canonical source tree; three independent static build targets. / 一套权威源码，三种独立静态构建目标。

| Target | Output directory | Intended deployment |
| --- | --- | --- |
| home | website/dist/home | https://liuweichaox.github.io/Ingot/ |
| docs | website/dist/docs | https://liuweichaox.github.io/Ingot/docs/ |
| combined (default) | website/dist/pages | GitHub Pages project site |

Temporary public URLs use GitHub Pages only. No custom domain is configured or referenced during this phase. / 当前阶段仅使用 GitHub Pages 公共地址，不配置或引用自定义域名。

## Build / 构建

From repository root / 在仓库根目录执行：

```sh
python -m pip install -r website/requirements.txt
python website/build.py --target combined
python website/build.py --target home
python website/build.py --target docs
python website/check_deployments.py
python -m http.server 8000 --directory website/dist/pages
```

The default cross-site origins point to the GitHub Pages project URL. Combined builds keep relative links. / 默认跨站地址指向 GitHub Pages 项目站；组合构建使用相对链接。

All builds validate local file links and SVG XML. The CI checks cross-domain navigation and publishes separate artifacts for independent hosting. Both languages share canonical Markdown and SVG assets. / 所有构建检查本地文件链接与 SVG XML；CI 检查跨域导航并生成独立发布产物；双语共享 Markdown 与 SVG。

## Deployment / 发布

GitHub Pages remains the combined fallback. For now, publish only the combined GitHub Pages project site. The separate home/docs build targets remain available for a future hosting decision but are not public deployment targets in this phase. / 当前只发布 GitHub Pages 组合项目站。独立官网和文档构建目标暂时保留，但本阶段不单独发布。

See [deployment guide](../deploy/website/README.md). / 详见部署指南。
