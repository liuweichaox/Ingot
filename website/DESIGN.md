# Ingot web design system / 官网与文档设计规范

This repository contains two separate web experiences with separate visual systems. Do not merge their CSS, typography, layout patterns, or navigation conventions.

本仓库包含两个独立的网站体验，必须分别维护视觉系统。禁止合并 CSS、字体体系、布局模式和导航约定。

## Product website / 产品官网
- Identity: scientific instrument / research lab, not generic SaaS.
- Palette: near-black blue-black canvas, mineral cyan for data, restrained brass for evidence and emphasis.
- Typography: Manrope + Noto Sans SC; IBM Plex Mono for technical annotations.
- Layout: spacious editorial hero, custom scientific-field SVG, angular instrument-like surfaces, restrained capability panels.
- Graphics: source-controlled SVG; explain real system concepts, never decorative pseudo-metrics.
- Content: distinguish current architecture from implemented and validated capabilities.

## Documentation / 技术文档
- Identity: technical reference desk, not marketing.
- Palette: cool paper, slate ink, desaturated teal; automatic dark theme.
- Typography: Inter + Noto Sans SC; Fira Code for code; Source Serif 4 for major article headings.
- Layout: narrow readable article measure, persistent compact sidebar, strong heading hierarchy, plain tables and code blocks.
- Navigation: documentation-first, active location, responsive sidebar.

## Shared constraints / 共同约束
- Use the Ingot mark and approved diagrams only.
- Preserve bilingual parity and relative-link integrity.
- Respect keyboard focus, reduced motion, contrast, and narrow-screen behavior.
- Do not invent performance numbers, customer stories, product capabilities, or scientific findings.
- Keep the personal website's editorial identity in its own repository.

## Quality gates / 质量门禁
Build all three targets; validate all local links and SVG XML; inspect desktop and mobile renders; verify no docs stylesheet is used on the product home and no product stylesheet is used in docs.
