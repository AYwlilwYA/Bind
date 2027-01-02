# 稳定整数ID去重与分组 Bind.Sequence.UniqueI64@1

列表排序会改变原顺序，普通去重通常丢失原记录位置。这一纯库给日志、订单和批次ID整理提供稳定去重与原位置追溯，一次返回：

    group_stable(items:list[i64])
      -> Sum(Ok:{values:list[i64],counts:list[i64],first_indices:list[i64],inverse:list[i64]},
             Error:{actual:i64,limit:i64})

例如输入 [3,1,3,2,1,3]：
- values=[3,1,2]：按首次出现顺序。
- counts=[3,2,1]：每个ID出现数。
- first_indices=[0,1,3]：首次出现的原始索引。
- inverse=[0,1,0,2,1,0]：原每个位置对应values的组索引，可恢复原输入。

空列表返回四个空列表；最多128个有符号64位整数，超限明确 Error({actual,limit:128})。不改变输入。仅本纯有限范围，不是通用哈希表、任意类型或大型数据专用库。原实现用已存在的列表 get/append/put 与有界扫描（最坏O(n²)），不增加底层能力，锁空、无宿主权限。

使用原真实工具绝对路径（避免 Bash 内建 bind 冲突）：

    "$BIND" run --package "$LIB/Bind.Sequence.UniqueI64@1.json" --package-entry group_stable \
      --library-dir "$LIB" --library-lock "$LIB/empty.lock.json" \
      --core "$CORE" --core-sha256 "$(sha256sum "$CORE" | cut -d' ' -f1)" \
      --args '{"items":[3,1,3,2,1,3]}'

也可在普通草案明确 use("Bind.Sequence.UniqueI64@1::group_stable","group_ids")；以精确依赖锁、独立规则和普通plan/start建立新图。本次未加入默认目录或新建Store。

公开已有库能排序/merge/equal_ranges、gather/splice/partition、histogram或Data.Index，但未找到本稳定四字段去重接口。原实际521工具check，原精确包组装、原真实Core translate/check-ir；22组独立参考输入各运行Source及独立checked IR，共44次全部相符。包含空、负数、极值、全相同、128全不同/交错/尾部新值、129错误。独立参考以Python字典分组，不按同一线性扫描算法。实际checkedIR SHA6d7ecb41d868a18e01c9b75bf91eaa4de93d3c8cea0653b7d9a8385d9b4e72a8，effect0，不是全域证明。

[真实普通订单批次项目](../bind-public-library-current-stage-research/examples-order-batch/README.zh-CN.md)：新图 Gate6、保存图 Source 与独立 IR 各6次均匹配独立规则，计算重复项总数，精确锁，可复建。
