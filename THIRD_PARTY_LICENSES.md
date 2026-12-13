# Third-party licensing review / 第三方授权核查

Preliminary manifest review only; not a complete software bill of materials or redistribution clearance. Dependencies remain under their own licenses. Preserve upstream notices and verify exact installed versions, transitive dependencies, bundled binaries, fonts, assets, models and datasets before distribution.

| Manifest | Direct dependencies reviewed for inventory |
| --- | --- |
| pyproject.toml | NumPy, setuptools, pytest, Ruff, Pyright |
| apps/api/requirements.txt | FastAPI, Uvicorn |
| apps/web/package.json | Base UI, Tailwind CSS, TanStack Table, class-variance-authority, cn, ECharts, i18next, lucide-react, React, React DOM, react-i18next, React Router, React type definitions, TypeScript, Vite |

Common upstream license families include BSD-3-Clause (NumPy), MIT (React, FastAPI), Apache-2.0 (ECharts, TypeScript), and ISC (Lucide). Exact version metadata and bundled notices remain to be verified; in particular do not assume the license of `cn` or native/transitive components. Candidate technologies in the README are not treated as installed dependencies.

发布前须核查锁文件及实际构建产物的全部直接与传递依赖、版权声明、第三方素材、模型和数据；本清单不代表完整合规认证。第三方内容保留原授权。
