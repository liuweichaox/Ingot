# Ingot website

One canonical source tree; three independent static build targets.

| Target | Output directory | Intended deployment |
| --- | --- | --- |
| home | website/dist/home | https://liuweichaox.github.io/Ingot/ |
| docs | website/dist/docs | https://liuweichaox.github.io/Ingot/docs/ |
| combined (default) | website/dist/pages | GitHub Pages project site |

Temporary public URLs use GitHub Pages only. No custom domain is configured or referenced during this phase.

## Languages

English is the default at `/Ingot/` and `/Ingot/docs/`. Simplified Chinese is available at `/Ingot/zh-CN/` and `/Ingot/docs/zh-CN/`. Legacy English URLs redirect to the canonical routes.

## Build

From repository root

```sh
python -m pip install -r website/requirements.txt
python website/build.py --target combined
python website/build.py --target home
python website/build.py --target docs
python website/check_deployments.py
python -m http.server 8000 --directory website/dist/pages
```

The default cross-site origins point to the GitHub Pages project URL. Combined builds keep relative links.

All builds validate local file links and SVG XML. The CI checks cross-domain navigation and publishes separate artifacts for independent hosting. Both languages share canonical Markdown and SVG assets.

## Deployment

GitHub Pages remains the combined fallback. For now, publish only the combined GitHub Pages project site. The separate home/docs build targets remain available for a future hosting decision but are not public deployment targets in this phase.

See [deployment guide](../deploy/website/README.md).
