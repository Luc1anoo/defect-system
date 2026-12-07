# 架构说明

```text
Streamlit UI (app.py)
   |-- Search & Summary
   |-- MAP / Size / SPC / Photos
   |-- Review / SPEC
   |
Python analytics (src/analytics.py)
   |
SQLite access (src/db.py) ---- SQLite DB (data/defects.db)
                                  |
                           Image paths -> data/images/
```

`seed_data.py` 生成演示数据和合成显微照片。数据库与照片默认不入库，可在本地重建。

## 生产化路线
1. 规范基板局部坐标、设备坐标转换、缺陷尺寸单位。
2. 将业务逻辑抽离成 service/repository 模块，增加 pytest。
3. SQLite 升级到 PostgreSQL，数据导入加入幂等与事务。
4. 建立 FastAPI 和前端独立服务。
5. 接入 MES/EAP、检测设备数据及 NAS/对象存储。
6. 实现 SSO、RBAC、审批、审计、版本化 SPEC、正式 SPC 控制图和异常判异。
