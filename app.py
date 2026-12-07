from pathlib import Path
import datetime
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from PIL import Image
from src.db import ROOT,init_db,query_df,execute
from src.analytics import apply_filters,add_effective_type,size_bins,spc_aggregate,demo_control_limits

st.set_page_config(page_title="Defect Management",page_icon="🔬",layout="wide")
init_db()
if query_df("SELECT COUNT(*) n FROM defects").iloc[0]["n"]==0:
    import seed_data
    seed_data.main()

def load():
    return add_effective_type(query_df("""
    SELECT d.*,i.inspection_equipment,i.recipe,i.inspection_time,i.inspection_id,
    s.substrate_id,s.lot_id,s.site,s.substrate_type,s.shape,s.size_inch,s.area_cm2,
    s.process_flow,s.process_step,s.process_equipment,s.equipment_type,
    (SELECT image_path FROM defect_images m WHERE m.defect_id=d.defect_id ORDER BY image_id LIMIT 1) AS image_path,
    (SELECT reviewed_type FROM defect_reviews r WHERE r.defect_id=d.defect_id ORDER BY review_id DESC LIMIT 1) AS reviewed_type,
    (SELECT review_status FROM defect_reviews r WHERE r.defect_id=d.defect_id ORDER BY review_id DESC LIMIT 1) AS review_status
    FROM defects d
    JOIN inspection_records i ON d.inspection_id=i.inspection_id
    JOIN substrates s ON s.substrate_id=i.substrate_id
    """))
data_all=load()
with st.sidebar:
    st.title("🔬 Defect Management")
    page=st.radio("功能模块",["检索与总览","MAP分析","尺寸分析","SPC趋势","缺陷照片","缺陷复核","SPC SPEC维护"])
    st.caption("MVP · 合成测试数据")

def filters(prefix):
    with st.expander("查询条件",expanded=page=="检索与总览"):
        cols=st.columns(4);args={}
        mapping=[("site","场地"),("size_inch","基板尺寸"),("substrate_type","基板类型"),
                 ("process_step","工艺步骤"),("process_flow","工艺流"),("process_equipment","工艺机台"),
                 ("inspection_equipment","检测机台"),("recipe","检测Recipe"),
                 ("equipment_type","工艺机台类型"),("lot_id","批次"),("substrate_id","基板编号")]
        for i,(key,label) in enumerate(mapping):
            values=sorted(data_all[key].dropna().unique().tolist())
            chosen=cols[i%4].selectbox(label,["全部"]+values,key=prefix+key)
            args[{"size_inch":"substrate_size"}.get(key,key)]=chosen
        a,b=st.columns(2)
        dates=pd.to_datetime(data_all.inspection_time)
        args["start"]=a.date_input("起始日期",dates.min().date(),key=prefix+"start")
        args["end"]=b.date_input("截止日期",dates.max().date(),key=prefix+"end")
    return apply_filters(data_all,args)

def metrics(d):
    a,b,c,dcol=st.columns(4)
    a.metric("缺陷总数",len(d));b.metric("检测基板",d.substrate_id.nunique())
    c.metric("平均每片缺陷",f"{len(d)/max(1,d.substrate_id.nunique()):.1f}")
    dcol.metric("缺陷类型",d.effective_type.nunique())

def map_figure(d,sid,highlight=None):
    sub=d[d.substrate_id==sid]
    if sub.empty:return go.Figure()
    r=sub.iloc[0];half=r.size_inch*25.4/2
    fig=go.Figure()
    if r["shape"]=="circle":
        theta=np.linspace(0,2*np.pi,200)
        fig.add_trace(go.Scatter(x=half*np.cos(theta),y=half*np.sin(theta),
          mode="lines",fill="toself",fillcolor="rgba(100,120,150,0.07)",
          line_color="gray",name="Boundary"))
    else:
        fig.add_shape(type="rect",x0=-half,y0=-half,x1=half,y1=half,line_color="gray")
    colors={"Particle":"blue","Pit":"red","Scratch":"orange","Dent":"green",
            "Contamination":"purple","Chipping":"brown"}
    for kind,group in sub.groupby("effective_type"):
        selected=group.defect_id.isin(highlight or [])
        fig.add_trace(go.Scatter(x=group.x_mm,y=group.y_mm,mode="markers",
         marker=dict(color=colors.get(kind,"gray"),size=np.where(selected,17,7),
                     symbol=np.where(selected,"diamond","circle")),
         text=group.defect_id,customdata=group.diameter_um, name=kind,
         hovertemplate="%{text}<br>X=%{x:.2f} mm<br>Y=%{y:.2f} mm<br>Size=%{customdata:.2f} μm<extra></extra>"))
    fig.update_layout(title=sid,height=410,margin=dict(l=10,r=10,t=45,b=5),
        xaxis_title="X (mm)",yaxis_title="Y (mm)",yaxis_scaleanchor="x")
    return fig

def table(d):
    st.dataframe(d[["defect_id","substrate_id","lot_id","effective_type",
      "diameter_um","x_mm","y_mm","inspection_time"]],use_container_width=True,hide_index=True)

def show_map(d,mode):
    ids=sorted(d.substrate_id.unique())
    if not ids:return
    if mode=="单基板":
        sid=st.selectbox("基板",ids)
        st.plotly_chart(map_figure(d,sid),use_container_width=True)
    else:
        cols=st.selectbox("每行列数",[1,2,3,4],index=1)
        for i in range(0,len(ids),cols):
            grid=st.columns(cols)
            for col,sid in zip(grid,ids[i:i+cols]):
                with col:st.plotly_chart(map_figure(d,sid),use_container_width=True)

if page=="检索与总览":
    st.title("缺陷检索 / Summary");d=filters("summary")
    if d.empty:st.warning("没有符合条件的数据");st.stop()
    metrics(d)
    c1,c2=st.columns(2)
    mode=c1.radio("展示方式",["多基板","单基板"],horizontal=True)
    st.subheader("基板 MAP")
    show_map(d,mode)
    st.subheader("缺陷明细");table(d)
    st.download_button("导出CSV",d.to_csv(index=False).encode("utf-8-sig"),"defects.csv")

elif page=="MAP分析":
    st.title("Defect MAP");d=filters("map")
    if d.empty:st.warning("没有符合条件的数据");st.stop()
    mode=st.radio("MAP模式",["单基板","多基板"],horizontal=True)
    method=st.radio("选择方法",["不选","按类型","坐标范围"],horizontal=True)
    if method=="按类型":
        kinds=st.multiselect("类型",sorted(d.effective_type.unique()),default=sorted(d.effective_type.unique()))
        d=d[d.effective_type.isin(kinds)]
    elif method=="坐标范围":
        a,b,c,e=st.columns(4)
        xmin=a.number_input("X min",value=float(d.x_mm.min()))
        xmax=b.number_input("X max",value=float(d.x_mm.max()))
        ymin=c.number_input("Y min",value=float(d.y_mm.min()))
        ymax=e.number_input("Y max",value=float(d.y_mm.max()))
        d=d[d.x_mm.between(xmin,xmax)&d.y_mm.between(ymin,ymax)]
    if d.empty:st.warning("无选中缺陷");st.stop()
    show_map(d,mode);metrics(d)
    t1,t2,t3,t4=st.tabs(["MAP","尺寸","趋势图","照片"])
    with t1:table(d)
    with t2:
        st.plotly_chart(px.histogram(d,x="diameter_um",color="effective_type",
          nbins=20,barmode="stack"),use_container_width=True)
    with t3:
        trend=spc_aggregate(d,"缺陷数量")
        st.plotly_chart(px.line(trend,x="period",y="value",markers=True),use_container_width=True)
    with t4:st.dataframe(d[["defect_id","image_path","effective_type"]],hide_index=True)

elif page=="尺寸分析":
    st.title("尺寸分布");d=filters("size")
    if d.empty:st.warning("没有数据");st.stop()
    a,b,c=st.columns(3)
    n=a.number_input("普通区间数 n",2,20,5)
    maximum=b.number_input("最大尺寸 μm",min_value=.1,value=10.)
    kind=c.radio("显示方式",["普通柱状图","堆叠柱状图"],horizontal=True)
    d=size_bins(d,int(n),float(maximum))
    metrics(d)
    if kind=="堆叠柱状图":
        counts=d.groupby(["size_bin","effective_type"]).size().reset_index(name="count")
        fig=px.bar(counts,x="size_bin",y="count",color="effective_type",barmode="stack")
    else:
        counts=d.groupby("size_bin").size().reset_index(name="count")
        fig=px.bar(counts,x="size_bin",y="count")
    st.plotly_chart(fig,use_container_width=True)
    st.caption(f"n={n} 个普通区间，另有 >{maximum} μm 尾档")

elif page=="SPC趋势":
    st.title("SPC 趋势");d=filters("spc")
    if d.empty:st.warning("没有数据");st.stop()
    a,b,c=st.columns(3)
    metric=a.selectbox("Y轴指标",["缺陷数量","平均缺陷尺寸","缺陷密度"])
    group=b.selectbox("X轴",["日期","Lot","基板"])
    interval=c.selectbox("统计周期",["日","周","月"])
    gr={"日期":"date","Lot":"lot","基板":"substrate"}[group]
    trend=spc_aggregate(d,metric,{"日":"D","周":"W","月":"M"}[interval],gr)
    fig=go.Figure(go.Scatter(x=trend.period,y=trend.value,mode="lines+markers",name=metric))
    mean,ucl,lcl=demo_control_limits(trend.value)
    if mean is not None:
        for label,value,color in [("CL",mean,"green"),("UCL",ucl,"red"),("LCL",lcl,"red")]:
            fig.add_hline(y=value,line_color=color,line_dash="dash",annotation_text=label+" (demo)")
    fig.update_layout(title=metric,height=470)
    st.plotly_chart(fig,use_container_width=True)
    st.warning("控制限为演示数据估算，不适用于正式过程判异。")
    period=st.selectbox("选择数据点以追溯",trend.period.astype(str))
    if gr=="lot":details=d[d.lot_id==period]
    elif gr=="substrate":details=d[d.substrate_id==period]
    else:details=d[pd.to_datetime(d.inspection_time).dt.to_period({"日":"D","周":"W","月":"M"}[interval]).astype(str)==period]
    table(details)

elif page=="缺陷照片":
    st.title("照片管理");d=filters("photos")
    if d.empty:st.warning("没有数据");st.stop()
    sid=st.selectbox("基板",sorted(d.substrate_id.unique()))
    d=d[d.substrate_id==sid]
    selected=st.multiselect("选择照片对应的缺陷（MAP高亮）",d.defect_id.tolist())
    for start in range(0,len(d),4):
        cols=st.columns(4)
        for col,(_,r) in zip(cols,d.iloc[start:start+4].iterrows()):
            with col:
                p=ROOT/r.image_path
                if p.exists():st.image(Image.open(p),use_container_width=True)
                st.caption(f"{r.defect_id} | {r.effective_type} | {r.diameter_um:.2f} μm")
    st.subheader("缺陷 MAP 定位")
    st.plotly_chart(map_figure(d,sid,selected),use_container_width=True)
    if selected:table(d[d.defect_id.isin(selected)])

elif page=="缺陷复核":
    st.title("缺陷人工复核");d=data_all
    did=st.selectbox("缺陷编号",d.defect_id.tolist())
    r=d[d.defect_id==did].iloc[0]
    a,b=st.columns(2)
    with a:
        p=ROOT/r.image_path
        if p.exists():st.image(Image.open(p),caption=f"原始分类：{r.original_type}")
    with b:
        st.write("原始类型：",r.original_type)
        st.write("当前类型：",r.effective_type)
        st.write("基板：",r.substrate_id)
        new_type=st.selectbox("复核分类",["Particle","Pit","Scratch","Dent","Contamination","Chipping","Unknown"])
        status=st.selectbox("复核结论",["Confirmed","Modified","False Detection"])
        reviewer=st.text_input("复核人",value="engineer")
        reason=st.text_area("复核理由")
        if st.button("保存复核",type="primary"):
            execute("""INSERT INTO defect_reviews(defect_id,reviewed_type,review_status,reviewer,reason,reviewed_at)
                VALUES(?,?,?,?,?,?)""",(did,new_type,status,reviewer,reason,
                datetime.datetime.now().isoformat(timespec="seconds")))
            st.success("已追加复核记录，原始数据未被覆盖");st.rerun()
    st.dataframe(query_df("SELECT * FROM defect_reviews WHERE defect_id=? ORDER BY review_id DESC",(did,)),hide_index=True)

else:
    st.title("SPC SPEC维护")
    st.dataframe(query_df("SELECT * FROM spc_specs ORDER BY spec_id DESC"),use_container_width=True)
    with st.form("spec"):
        a,b,c=st.columns(3)
        stype=a.selectbox("基板类型",sorted(data_all.substrate_type.unique()))
        size=b.selectbox("尺寸",sorted(data_all.size_inch.unique()))
        step=c.selectbox("工艺步骤",sorted(data_all.process_step.unique()))
        metric=st.selectbox("指标",["缺陷数量","平均缺陷尺寸","缺陷密度"])
        unit={"缺陷数量":"个/片","平均缺陷尺寸":"μm","缺陷密度":"个/cm²"}[metric]
        a,b,c=st.columns(3)
        lsl=a.number_input("LSL",value=0.0)
        target=b.number_input("Target",value=5.0)
        usl=c.number_input("USL",value=20.0)
        effective=st.date_input("生效日期")
        if st.form_submit_button("保存"):
            if not lsl<=target<=usl:st.error("需满足 LSL ≤ Target ≤ USL")
            else:
                execute("""INSERT INTO spc_specs(substrate_type,size_inch,process_step,metric,unit,
                lsl,target,usl,effective_from,version,active) VALUES(?,?,?,?,?,?,?,?,?,1,1)""",
                (stype,size,step,metric,unit,lsl,target,usl,str(effective)))
                st.success("已保存");st.rerun()
