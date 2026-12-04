# Independent visual systems / 独立视觉体系

The Ingot product website and developer documentation are separate experiences. They share brand assets and content contracts, not a page template or stylesheet. The Liu Weichao personal website remains a separate repository and brand.

Ingot 产品官网与开发者文档是两种独立体验：共享品牌资产与内容契约，不共享页面模板或样式表。刘伟超个人网站位于独立仓库，保持独立品牌。

## Product website / 产品官网
- Deep navy, restrained gold, cyan data accents; science-oriented hero and visual panels.
- Capability cards, architecture and research workflow diagrams.
- Explains mission, system concepts, current maturity, and roadmap; no fabricated results or customer claims.

## Documentation / 技术文档
- Neutral documentation-first palette, compact navigation, readable article width.
- Dedicated sidebar, active-page state, code blocks, tables, and mobile navigation.
- Technical reference rather than product marketing.

## Build / 构建
The generator selects styles-home.css and styles-docs.css independently. Combined output places the documentation stylesheet at docs/styles.css; standalone home and docs targets each receive their own styles.css.
