export const methods:Record<string,string>={profile:'数据质量',regression:'线性回归',multivariate:'多变量分析',hypotheses:'假设发现',experiment_design:'实验提案',experiment_review:'实验审查',experiment_feedback:'实验反馈',training_update:'训练数据更新',ai_suggestion:'AI 科研建议（非证据）',ai_review:'AI 计划审查',ai_execution:'AI 计划执行'};
export const sourceLabel=(s:string)=>s==='synthetic'?'合成数据':'用户提供';
