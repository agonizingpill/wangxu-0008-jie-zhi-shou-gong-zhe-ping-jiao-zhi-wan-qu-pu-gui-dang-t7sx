# 阶纸 · 手工折屏铰纸弯曲谱归档

青槐装裱室由 5 人修整地方戏服展的手工折屏。试条员把纸铰在一次循环中的八个测点抄进保全簿，装裱师手算左右片差异，再把台账交给藏品库。手抄记录偶尔左右错置，不能凭峰值发现反复折弯的局部异常，续修时还可能覆盖前一版卷宗。

用服务登记折屏版次、纸族和左右试条，固定采样轴后做力谱非负分解。装裱师独立审签，藏品库按目录编号读取失败复样或正式卷宗。

## 快速启动

```sh
cp .env.example .env
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:18427/health
curl -fsS http://127.0.0.1:18427/openapi.json
docker compose exec -T backend python -m scripts.seed_demo
```

| 用户名 | 演示密码 | 角色 |
|---|---|---|
| admin | admin-wangxu-demo | 装裱审签，登记参考谱，接收工作室记录 |
| operator | operator-wangxu-demo | 登记折屏与试条，提交两片配对重建 |
| viewer | viewer-wangxu-demo | 藏品库查阅原始测次、重建与卷宗 |

`POST /auth/login` 接收 JSON 用户名和密码，业务 API 读取返回的 Bearer JWT。首次运行导入同版左、右试条与两纸族各 14 条参考谱，`SEED_DEMO=false` 用于关闭演示数据。管理员用 `POST /reference-bend-profiles` 添加其他实测参考。

## 一天的业务剧本

1. 9:00 试条员读取 `GET /screens` 的 `SCREEN-K17` 第 1 版。
2. 9:10 核对同版第 8 循环的 `K17-LEFT-08` 和 `K17-RIGHT-08`。
3. 9:30 用 `POST /screens/{edition_id}/studies` 提交成对试条，方向或循环不匹配时返回 409。
4. 9:40 在 `GET /bend-studies/{id}` 查看两基谱、权重、重建和两序 RMSE（`orientation_rmse`）。
5. 10:00 局部残差过大的第 10 循环不能签发，装裱室将干净的成对第 8 循环写入 `ARCH-K17`。
6. 10:20 管理员发布卷宗。藏品库可以重读，而试条员只能开下一版再接收试条。

左右两条试条抄自同一夹具，起点可能一起反了，所以一次拟合后用送审时锁定的参考谱，按原序和两片一起逆序各重建一次，不接受只翻一侧。未登记起点时，只有恰好一序两侧 RMSE 都达标才能签发，两序都达标则须先登记核实；登记过起点（`POST /bend-studies/{id}/start-verifications`，带凭据和指向的一序）就以签发时已登记的那一序为准，仍要求两侧达标。卷宗的 `accepted_orientation`、`acceptance_basis`、`orientation_rmse` 与 `start_verification` 记录采信依据，供藏品库复核。

## 模型与目录

提交时锁定纸族参考样本清单与两条原始读数并写进任务负载，输出参考谱的 SHA-256，worker 恢复时按送审值重算而不重读表。用至少 10 条、8 维的非负力谱训练一次 2 分量 NMF，再把两片按原序与逆序各投影一次。固定随机种子 23，卷宗阈值为每一侧 RMSE 不超过 0.65，超过阈值保留原始数据和返回说明。试条与参考数据均为合成演示。

纸族与左右方向的约束位于 `backend/migrations/010_screen_editions.sql` 和 `backend/domain/schemas.py`。起点核实与两序重建落在 `backend/migrations/040_coupon_orientation.sql`，签发规则见 `backend/domain/dossiers.py`。两级审签和版次冻结见 `backend/domain/dossiers.py` 与 `backend/domain/screen_registry.py`。业务接口位于 `backend/domain`，JWT、事务、审计和任务进程位于 `backend/core`。

Nginx 网关端口 18427，FastAPI 直连 19427，PostgreSQL 端口 17927，Redis 提供 worker 心跳。Python 3.11 开发时可安装 `backend/requirements.txt`，从 backend 目录运行 `uvicorn main:app`，并设置 `DATABASE_URL`、`JWT_SECRET`、`PROJECT_ID` 与 `REDIS_URL`。Compose 环境变量与示例口令见 `.env.example`。项目采用 MIT 许可证。
