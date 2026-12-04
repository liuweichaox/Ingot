# Website deployment / 网站部署

## Source of truth / 唯一源码

Ingot main is the source for branding, diagrams, project pages and documentation. The existing liuweichaox.github.io repository contains a generated legacy Next.js site and should be treated as a publishing destination only if its existing domain binding is confirmed. Do not edit generated JavaScript or manually patch old HTML. / 主仓库维护品牌、图形、官网和文档；旧发布仓库仅在确认其域名绑定后作为发布目标，不手工修改编译产物。

## Independent hosting / 独立托管

Configure two static projects, both tracking Ingot main. / 两个静态项目均跟踪主仓库 main。

| Setting | Home | Docs |
| --- | --- | --- |
| Root | repository root | repository root |
| Build | python -m pip install -r website/requirements.txt && python website/build.py --target home | python -m pip install -r website/requirements.txt && python website/build.py --target docs |
| Output | website/dist/home | website/dist/docs |
| Domain | ingotstack.com | docs.ingotstack.com |

Configure DNS and HTTPS at the actual hosting provider. Do not change the apex DNS before testing the replacement and recording a rollback plan. / 在实际托管商配置 DNS 和 HTTPS；替换站点验证完成且具备回滚方案前不修改主域名 DNS。

## GitHub Pages / GitHub Pages 备用站

The existing workflow publishes the combined target and uploads separate home/docs artifacts. If the user-site repository is used for the apex, deploy the home artifact to that repository using its configured Pages source; cross-repository automation requires explicit write authorization. Docs requires its own hosting project or Pages site. A single Pages site cannot bind two independent origins to different subpaths. / 现有工作流发布组合站并上传独立产物；若用户站仓库承载根域名，按其 Pages 发布源部署 home 产物，跨仓库自动化需单独授权；Docs 需要独立托管项目或 Pages 站点。

## Cutover checklist / 切换检查

- Verify the existing domain mapping and current site source. / 确认域名映射及当前站点来源。
- Build and test all three targets; inspect light/dark and mobile layouts. / 构建并检查三种产物及深浅主题、移动端。
- Test independent hosts with preview URLs before binding domains. / 先测试独立预览站点。
- Keep the previous deployment commit and DNS records for rollback. / 保留旧部署提交及 DNS 记录以回滚。
- Verify HTTPS, navigation, localized paths and assets on both domains. / 验证双域名 HTTPS、导航、语言路径及资源。
- Switch README public links only after both domains are verified. / 双域名验证上线后再切换 README 公共入口。
