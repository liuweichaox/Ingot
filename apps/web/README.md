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

## 模型服务

在启动 API 前设置 `INGOT_MODEL_ENDPOINT`（HTTPS Chat Completions 地址）、`INGOT_MODEL_NAME`、`INGOT_MODEL_API_KEY`。科研助手经明确同意后发送问题、变量定义及可选已审查知识，不发送原始 CSV。模型建议须人工审查，不自动执行。
