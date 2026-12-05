import {useEffect,useRef} from 'react';
import * as echarts from 'echarts';
import type {Evidence} from '../../types/research';
export function QualityChart({report}:{report:Evidence}){
 const ref=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!ref.current||!report.report.quality)return;const chart=echarts.init(ref.current);const q=report.report.quality as Record<string,Record<string,number>>;chart.setOption({tooltip:{trigger:'axis'},legend:{bottom:0},grid:{left:48,right:20,top:20,bottom:55},xAxis:{type:'category',data:Object.keys(q)},yAxis:{type:'value',minInterval:1},series:[['usable','有效'],['missing','缺失'],['invalid_numeric','无效'],['out_of_range','越界']].map(([k,n])=>({name:n,type:'bar',data:Object.values(q).map(v=>v[k])}))});const observer=new ResizeObserver(()=>chart.resize());observer.observe(ref.current);return()=>{observer.disconnect();chart.dispose()}},[report]);
 return <div ref={ref} className="chart"/>;
}
