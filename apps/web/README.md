# 科研工作台

本地科研工作台：创建研究项目、上传 CSV、显式变量与单位配置、真实引擎质量分析、图表和报告导出。项目、数据集和报告保存在本地 SQLite 数据库；不支持多用户或公网部署。

在仓库根目录运行：

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e . -r apps/api/requirements.txt
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
```

另开终端：

```bash
cd apps/web
nvm use
npm install
npm run dev
```

打开 http://127.0.0.1:5173 。设计见[科研工作台](../../docs/workbench.md)。
