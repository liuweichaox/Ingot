# Ingot website / 官网与文档站

One canonical source tree; three independent static build targets. / 一套权威源码，三种独立静态构建目标。

| Target | Output directory | Intended deployment |
| --- | --- | --- |
| home | website/dist/home | https://ingotstack.com/ |
| docs | website/dist/docs | https://docs.ingotstack.com/ |
| combined (default) | website/dist/pages | GitHub Pages project site |

Custom domains are intended destinations, not proof of active deployment. / 自定义域名是目标地址，不表示已上线。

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

Use `--home-url https://preview.example.org --docs-url https://docs-preview.example.org` to override the cross-site origins for preview builds. Combined builds keep relative links. / 可覆盖跨站域名以进行预览；组合站保留相对路径。

All builds validate local file links and SVG XML. The CI checks cross-domain navigation and publishes separate artifacts for independent hosting. Both languages share canonical Markdown and SVG assets. / 所有构建检查本地文件链接与 SVG XML；CI 检查跨域导航并生成独立发布产物；双语共享 Markdown 与 SVG。

## Deployment / 发布

GitHub Pages remains the combined fallback. For independent hosting, configure two static projects from the same Ingot repository with the corresponding build commands and output folders. Use Python 3.12. Do not copy source code into the publishing repository. Existing domain DNS and publishing settings must be verified before cutover. / 保留 GitHub Pages 组合站；独立托管配置两个静态项目，采用对应命令及产物目录。使用 Python 3.12。不要在发布仓库重复维护源码，切换前核查 DNS 和发布设置。

See [deployment guide](../deploy/website/README.md). / 详见部署指南。
