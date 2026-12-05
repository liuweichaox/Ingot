import {useTranslation} from "react-i18next";
import {useEffect,useRef} from 'react';
import {init, use} from 'echarts/core';
import {BarChart} from 'echarts/charts';
import {GridComponent, LegendComponent, TooltipComponent} from 'echarts/components';
import {CanvasRenderer} from 'echarts/renderers';
import type {Evidence} from '../../types/research';
use([BarChart, GridComponent, LegendComponent, TooltipComponent, CanvasRenderer]);

export function QualityChart({report}:{report:Evidence}){
 const {t} = useTranslation();
 const ref=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!ref.current||!report.report.quality)return;const chart=init(ref.current);const q=report.report.quality as Record<string,Record<string,number>>;chart.setOption({color:['#146d67','#597f9b','#c27344','#a34f59'],tooltip:{trigger:'axis'},legend:{bottom:0},grid:{left:48,right:20,top:20,bottom:55},xAxis:{type:'category',data:Object.keys(q)},yAxis:{type:'value',minInterval:1},series:[['usable',t("valid")],['missing',t("missing")],['invalid_numeric',t("invalid")],['out_of_range',t("outOfRange")]].map(([k,n])=>({name:n,type:'bar',data:Object.values(q).map(v=>v[k])}))});const observer=new ResizeObserver(()=>chart.resize());observer.observe(ref.current);return()=>{observer.disconnect();chart.dispose()}},[report,t]);
 return <div ref={ref} className="chart"/>;
}
