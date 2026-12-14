# 科研工作台

[English](README.md)

本地科研工作台：创建研究项目、上传 CSV、显式变量与单位配置、真实引擎质量分析、图表和报告导出。项目、数据集和报告保存在本地 SQLite 数据库；不支持多用户或公网部署。
工作台首页是模压台账。选择“登记模压”，填写图纸版本、中心厚度与对称公差、两面 PV 上限和设备信息。整套配方每行填写一个“参数名=值 单位”。配方编号须包含版本。可附 UTF-8 CSV，首列 time_s 为非负、严格递增的秒数，其余列为数值信号，列名请注明单位。文件最多 500 万字符。保存后从模压曲线选择通道查看并缩放时间序列。

完成的循环可按模穴登记样品，中断的循环保留记录。按样品逐次登记仪器、方法与测量值。中心厚度用 mm，两面 PV 用 μm。超限标记超差，同项复测结论不一致时提示复核。三项均在闭区间内仅表示初筛达标。需人工确认口径、基准、仪器可比性及其他验收条件。记录只追加，编号唯一，导出 JSON 包含全部原始曲线。科研概览位于 /overview，台账尚未自动转入建模数据集。仅供本地单用户使用。


## 本地启动

需要 Python 3.11 或以上，以及 Node.js 22.22+（22.x）或 26.14+（26.x）。在仓库根目录构建前端，再启动本地服务：

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e . -r apps/api/requirements.txt
npm --prefix apps/web ci
npm --prefix apps/web run build
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8080
```

打开 http://127.0.0.1:8080 。API 和工作台共用该地址。默认数据库为 `~/.ingot/research.sqlite3`，可通过 `INGOT_DB_PATH` 指定路径。设计见[科研工作台](../../docs/workbench.md)。

工作台各栏目有独立地址，支持直接打开、刷新和浏览器前进或后退。科研证据台账可通过 `/reports` 打开。

## 运行合成示例

1. 在空白概览或“研究项目”中点击“创建合成示例”。工作台从仓库的 [工业示例](../../examples/industrial/README.zh-CN.md) 读取两份 CSV，每份 24 条观测。每次运行创建独立项目，无需模型密钥。
2. 点击“复核最近分析”，比较温度和压力模型与训练均值基线在验证集上的 RMSE。检查超出训练范围的记录数量。更低的误差不能证明因果关系。
3. 在“报告台账”中点击“复核全部报告”，从保存的数据重新计算两份质量报告、假设检验和多变量分析。单项失败不会中断其余复核。可进入报告查看证据并导出 JSON。

这些数据仅供演示。两种分析共用同一验证集，不能算作两次独立验证。

## 前端开发

Vite 开发服务器会把 `/api` 代理到 8000 端口，因此在 8000 端口启动 API 后再运行：

```bash
cd apps/web
npm ci
npm run dev
```

打开 http://127.0.0.1:5173 。

## 模型服务

在启动 API 前设置 `INGOT_MODEL_ENDPOINT`（HTTPS Chat Completions 地址）、`INGOT_MODEL_NAME`、`INGOT_MODEL_API_KEY`。科研助手经明确同意后发送问题、变量定义及可选已审查知识，不发送原始 CSV。模型建议须人工审查，不自动执行。

在「系统设置」可查看每项变量的配置状态。设置有效后，可手动发送固定测试文本验证连接；测试可能产生一次模型调用费用。
