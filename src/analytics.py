import numpy as np
import pandas as pd

def apply_filters(df,filters):
    out=df.copy()
    keys={"site":"site","substrate_size":"size_inch","substrate_type":"substrate_type",
          "process_step":"process_step","process_flow":"process_flow",
          "inspection_equipment":"inspection_equipment","recipe":"recipe",
          "process_equipment":"process_equipment","equipment_type":"equipment_type",
          "lot_id":"lot_id","substrate_id":"substrate_id"}
    for key,col in keys.items():
        value=filters.get(key)
        if value is not None and value!="全部" and value!="":
            out=out[out[col].isin(value) if isinstance(value,list) else out[col]==value]
    if filters.get("start"):
        out=out[pd.to_datetime(out.inspection_time)>=pd.Timestamp(filters["start"])]
    if filters.get("end"):
        out=out[pd.to_datetime(out.inspection_time)<pd.Timestamp(filters["end"])+pd.Timedelta(days=1)]
    return out

def add_effective_type(df):
    out=df.copy()
    out["effective_type"]=out["reviewed_type"].fillna(out["original_type"]) if "reviewed_type" in out else out["original_type"]
    return out

def size_bins(df,n=5,max_size=None):
    if df.empty:return df.assign(size_bin=pd.Series(dtype=str))
    maximum=float(max_size or max(df.diameter_um.max(),1))
    edges=np.linspace(0,maximum,n+1)
    labels=[f"{edges[i]:.2f}–{edges[i+1]:.2f}" for i in range(n)]
    out=df.copy()
    out["size_bin"]=pd.cut(out.diameter_um,bins=edges,labels=labels,include_lowest=True,right=False).astype("object").fillna(f">{maximum:.2f}")
    out.loc[out.diameter_um>=maximum,"size_bin"]=f">{maximum:.2f}"
    return out

def spc_aggregate(df,metric,interval="D",group_by="date"):
    if df.empty:return pd.DataFrame(columns=["period","value"])
    work=df.copy()
    work["inspection_time"]=pd.to_datetime(work.inspection_time)
    if group_by=="lot":key="lot_id"
    elif group_by=="substrate":key="substrate_id"
    else:
        work["period"]=work.inspection_time.dt.to_period(interval).astype(str)
        key="period"
    if metric=="缺陷数量":
        result=work.groupby(key).size().rename("value").reset_index()
    elif metric=="平均缺陷尺寸":
        result=work.groupby(key).diameter_um.mean().rename("value").reset_index()
    else:
        numerator=work.groupby(key).size().rename("count")
        area=work.drop_duplicates("substrate_id").groupby(key).area_cm2.sum().rename("area")
        result=pd.concat([numerator,area],axis=1).fillna(0).reset_index()
        result["value"]=result["count"]/result["area"].replace(0,np.nan)
    if key!="period":result=result.rename(columns={key:"period"})
    return result.sort_values("period")

def demo_control_limits(series):
    vals=pd.to_numeric(series,errors="coerce").dropna()
    if len(vals)<2:return None,None,None
    mean=float(vals.mean()); sd=float(vals.std(ddof=1))
    return mean,mean+3*sd,max(0,mean-3*sd)
