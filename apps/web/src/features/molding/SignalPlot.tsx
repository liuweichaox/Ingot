import {useEffect, useRef, useState} from "react";
import {useTranslation} from "react-i18next";
import {api} from "../../services/api";
import * as echarts from "echarts";

export function SignalPlot({cycle, channels}: {cycle:string; channels:string[]}) {
  const {i18n} = useTranslation();
  const title = i18n.resolvedLanguage === "zh-CN" ? "模压曲线" : "Process signal";
  const [channel, select] = useState("");
  const [error, setError] = useState("");
  const element = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!channel || !element.current) return;
    const chart = echarts.init(element.current);
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(element.current);
    chart.showLoading();
    const query = new URLSearchParams({cycle, channel});
    api<number[][]>("molding/trace?" + query).then(points => {
      if (chart.isDisposed()) return;
      chart.hideLoading();
      chart.setOption({
        animation: false,
        tooltip: {trigger:"axis", renderMode:"richText"},
        grid: {containLabel:true, left:12, right:48, bottom:60},
        xAxis: {type:"value", name:"s", scale:true},
        yAxis: {type:"value", name:channel, scale:true},
        dataZoom: [{type:"inside"}, {type:"slider"}],
        series: [{type:"line", data:points, showSymbol:points.length < 50}],
      });
    }).catch(err => {
      if (!chart.isDisposed()) {
        chart.hideLoading();
        setError(String(err));
      }
    });
    return () => {observer.disconnect(); chart.dispose()};
  }, [cycle, channel]);

  return <>
    <label>{title} <select value={channel} onChange={e=>{setError(""); select(e.target.value)}}>
      <option value="">—</option>
      {channels.map(name=><option key={name}>{name}</option>)}
    </select></label>
    {error && <p role="alert">{error}</p>}
    {channel && <div ref={element} className="chart" role="img" aria-label={title+" "+channel}/>}
  </>;
}
