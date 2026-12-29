# 普通自家库：同一个 `bind project library`（V89）

使用现有普通 Bind 包对象作为库源。新入口不增加语言规则、不另建锁或审批体系，不自动创建或转换已有工程定义。包的定义、版本、公开函数仍由原普通源对象维护；本操作不要求手抄内部版本锁、许可JSON、迁移请求或preview JSON。用户明确选择本地源、版本、归档及其可信摘要。

```sh
# 找安装已有库；可明确加入本地可信archive搜索该包声明的API。
bind project library find CSV
bind project library pack --package my-library@1.json --entry quote \
  --license Example.StockRules@1=NOASSERTION --output rules-1.bindpkg
bind project library install --archive rules-1.bindpkg \
  --archive-sha256 <明确可信归档原始摘要> --directory local-library
bind project library find StockRules --archive rules-1.bindpkg --archive-sha256 <摘要>

# 消费者源中的静态调用明确引用确切包版本；实际锁由原resolver创建。
bind project library prepare --package app.json --entry apply --directory my-app \
  --args-file input.json --archive rules-1.bindpkg --archive-sha256 <摘要>
bind project library run --directory my-app
# 若需要原独立业务约束和明确升级能力，在新建时额外提供：
#   --policy policy.json --approved-spec-sha256 <独立已批准规则摘要> --library-upgrades

# 开发者发布另一个精确本地版本：该pack仅本地数据包，不联网。
bind project library pack --package my-library@2.json --entry quote \
  --license Example.StockRules@2=NOASSERTION --output rules-2.bindpkg
bind project library upgrade-plan --directory my-app --replace Example.StockRules@2 \
  --archive rules-2.bindpkg --archive-sha256 <新归档摘要> --output upgrade-plan
# 阅读真实preview，明确同意原preview token后才请求原Gate/CAS。
bind project library upgrade-commit --directory my-app --plan upgrade-plan \
  --approve-preview <原真实preview token> --output-pin my-app/revision2.pin
bind project library run --directory my-app --pin my-app/revision2.pin
bind project library compile --directory my-app --pin my-app/revision2.pin --output my-app.elf
```

归档的原始hash标识数据文件，不是签名、许可证明、运行许可或业务认可。多个依赖归档时重复 `--archive` 与配对的 `--archive-sha256`；`pack` 有依赖时明确 `--library-dir`，每个成员提供显式 `--license coordinate=value`，例如 `NOASSERTION` 表示不代为断言权利。原 `package-lock`/`package-pack`/`package-install` 真实重新检查普通选定入口、exact依赖闭包与独立transport。重复完全相同归档安装复用；同坐标不同内容拒绝，不覆盖，也不从 `latest` 推断版本。下载、发布到公共仓库、宿主授权均不在此工具功能中。

`prepare` 使用实际静态检查的本地archive作为原V64 helper的局部stage后端；只在用户明确提供且原安装器独立验真后使用其成员。内置目录查找与stage保留既有exact V64能力（含CSV新增扩展）。与内置同坐标不同canonical bytes拒绝，绝不抢占。归档成员可以暂存但最终依赖锁由原实际语义引用决定；辅助 `local-archives.receipt.json` 只记已验证的归档摘要、选定静态入口与成员，**不是第二套锁或程序授权**。若新建不带policy只做detached ordinary检查运行，不自称原业务Gate。现有 accepted 项目升级阶段必须显式选旧依赖的不同版本、原静态接口相容、原稳定映射可证；新增/删除依赖成员、非同类接口等未获定义的迁移仍拒绝。旧版本Pin不自动变现行，明确新Pin运行；原Gate未运行的preview只是一份候选，原Gate通过才CAS。

## 实测（独立合成源与独立业务，不是用户生产批准）

自家库 `Example.StockRules@1`/`@2` 提供 `quote(quantity,unit_price,credit)` 与 `credit_limit(gross)`；消费者 `Example.StockQuote@1` 有实际三处跨包调用，13独立业务案例（128行中型）。原普通图源唯一维护，@1→@2表达改实现而保留接口/旧求值语义。实际通过原独立业务Gate/CAS并提交新rev2；原history/head逐对象证据三个call NodeID N38/N41/N59、每条ordered{PortID,value}完全相同，四个原API PortID 保持。DefID仍含确切版本：old `@1`→new `@2` 是明确真实retarget，不是静默换名。实际新pin native13/13，并真实standalone128行输出与独立Python算术完全一致。

`@3` 同样静态签名、正确入参类型，真实preview允许，但独立原业务Gate拒绝错误加信用额；原旧head、policy、lock和Pin均未改。`@4` 增加必需参数：原接口迁移E_PENDING，不擅自填值。重复安装完全相同归档原生复用；同坐标异内容、错归档hash、错误preview token、旧live pin、同版本或未知版本升级都受控拒绝。旧原pin明确historical读真实通过。现V79 `project commit --next-pin` 保留、V88 `project file cases` 旧真实Store回归、V64 CSV查找保留。

## 集成

仅新增 `project_library_workflow.py` 至活动CLI相邻，并应用 V65实际base的两处小hunk；继续使用精确已有 `bind-v64-library-workflow-active/source/library_project.py` SHA d4bd372ef209aaf5d255a279017c4348f41f58574f03caf7f536bac8bfb05b54。根管线重钉活动manifest，不动历史代码或其他V65命令。V88 file workflow、V79 exact next-pin保留。完整私测证据在冻结目录，源仍普通包对象，本例自定义库和独立策略归档均为独立本地合成测试；不代表用户授权公开其私测批准或将归档上传。没有新增语言底层primitive、任意外部命令或动态validator。
