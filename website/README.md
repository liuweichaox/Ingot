# Ingot website / 官网与文档站

One static deployment, two surfaces: project landing pages at / and /zh-CN/, documentation at /docs/ and /docs/zh-CN/. / 一个静态部署，两套界面：项目首页与双语文档站。

The Python build reads canonical repository Markdown, rewrites local links, copies SVG assets and emits static HTML. No research backend, tracking or model calls. / 构建读取仓库 Markdown，重写本地链接并复制 SVG，输出静态 HTML，不调用科研后端、不追踪用户、不调用模型。

```sh
python -m venv .venv
python -m pip install -r website/requirements.txt
python website/build.py
python -m http.server 8000 --directory website/dist
```

Open http://localhost:8000/. Configure repository Settings → Pages → Build and deployment → Source → GitHub Actions for publication; run the Pages workflow. / 在仓库设置中选择 GitHub Actions 发布源，运行 Pages 工作流。Default address / 默认地址: https://liuweichaox.github.io/Ingot/

The build checks local links, asset existence and SVG XML. / 构建检查本地链接、资源及 SVG XML。Website is separate from the future research application in apps/. / 官网独立于未来 apps/ 科研应用。
