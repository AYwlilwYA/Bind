# Ordinary detached complete dependency lock review (candidate, not released)

The existing coordinate-only `bind project library plan Bind.Url.Reference@1 --entry resolve` remains unchanged. New candidate form:

```sh
bind project library plan --package app.json --entry review --library-lock library.lock.json
```

It reads the explicitly named local ordinary package and old exact lock, validates every old row against the installed catalog, traverses the actual existing semantic reference resolver for all supplied static definitions (including unused/exported definitions), and lists missing exact coordinates, locked SHA rows and a deterministic reference witness. The preview includes an additive complete lock, original direct locked formation proof status and actual selected checked-IR identity only after the existing checker succeeds. It never writes a lock, accepts a business policy, updates a workspace, runs an application, changes a version or grants host access.

Scope: installed ordinary pure/mixed catalog sources only, selected pure effect-free checked entry; no remote registry, local custom package lookup, arbitrary host use, implicit upgrade or old Store migration. Existing malformed/stale/ambiguous references remain refused. If a dependency or type is not admitted, there is no successful preview. This is a source-only isolated candidate prior to real CLI replay.

实际候选回验：真实 V114 普通两库依赖缺口自动定位 Std9 精确原坐标及静态定义，保留原三行，完整锁四行；已有完整锁无新增。原检查及形成通过，六种错误控制拒绝，旧资产不变。预览仍不是批准或锁覆盖，也不运行程序。
