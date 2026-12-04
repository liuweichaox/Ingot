# Website deployment / 网站部署

## Temporary publishing policy / 临时发布策略

For this phase, all public website links must use GitHub Pages only. Do not configure, publish, or reference any Ingot custom domain. / 当前阶段所有公开网站链接仅使用 GitHub Pages；不配置、不发布、不引用 Ingot 自定义域名。

- Product website: https://liuweichaox.github.io/Ingot/
- Documentation: https://liuweichaox.github.io/Ingot/docs/
- Source repository: https://github.com/liuweichaox/Ingot

The Ingot repository is the single source of truth for product pages, documentation, branding, and diagrams. / Ingot 仓库是官网、文档、品牌素材和图表的唯一源码。

## GitHub Pages build / 构建与发布

The workflow `.github/workflows/pages.yml` builds the combined site from the repository root and deploys `website/dist/pages` to the Ingot project Pages site.

```sh
python -m pip install -r website/requirements.txt
python website/build.py --target combined
python website/check_deployments.py
```

The resulting project site is served beneath the repository path `/Ingot/`. All internal links and assets must remain relative so that the project site works without a custom domain. / 项目站发布在 `/Ingot/` 路径下，内部链接和静态资源必须使用相对路径，不依赖自定义域名。

## Independent build targets / 独立构建目标

The `home` and `docs` build targets remain available for future hosting decisions. They are CI artifacts only for now and are not separate public deployments. / `home` 和 `docs` 两种构建目标暂时仅作为 CI 产物，不单独公开部署。

## Release checklist / 发布检查

- Confirm the workflow deploys from the Ingot repository's `main` branch.
- Verify `/Ingot/`, `/Ingot/docs/`, Chinese and English navigation.
- Check SVG, CSS, logo and all relative asset paths.
- Test desktop and mobile layouts.
- Ensure no custom-domain reference is emitted in generated HTML.
- Keep the previous successful deployment available for rollback.

- 确认 Ingot 仓库 `main` 分支触发部署。
- 验证官网、文档、中英文导航。
- 检查 SVG、CSS、Logo 和相对资源路径。
- 检查桌面端和移动端。
- 确保构建产物不包含自定义域名引用。
- 保留上一个成功部署版本以便回滚。
