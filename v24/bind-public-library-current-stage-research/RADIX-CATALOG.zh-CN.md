# 可选库目录25项：整数进制格式化

现有24项原候选原样，新增显式 Bind.Int.Radix@1（format）。旧17/21/22/24项清单以及原默认候选行为保持，旧程序图、库锁、核心与正式安装不变。Radix@1 没有外部依赖，支持有符号64位整数2–36进制格式化，小写、负号、无前缀，非法基数返回 Error；不是浮点格式化或任意进制解析。

完整公开仓库中：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    T="$REPO/v24/bind-public-library-current-stage-research"
    python3 -I -S -B "$T/public-libraries-current.py" --repo "$REPO" --manifest "$T/catalog-extended-radix.json" --manifest-sha256 2a567a5fb4cb820f409bcee28fde64741d02ca328e5b1d0e042f065e94e575ca find Bind.Int.Radix

原校验器实际读取固定公开Git commit efaf8cf98e36fd5406ca8e9b29f9e427aeca254a、tree 11f332feee64cef278f335905a5eddf91a9e6969。25项总879421字节；旧24行路径、摘要、导出完全保持；真实find新Radix，旧/新工具分别查询旧17/21/22/24的整个清单，原始输出逐字节一致。

普通新项目依然使用同一个 prepare 并明确选择 --require-coordinate Bind.Int.Radix@1；草案 use 明确版本、原规划器读取实际独立规则和锁。此前24项普通项目完整真实start/Gate/run/正负小提交保持有效。这次新25项未建立Store、未重新执行全部prepare或双plan，不能把查询当作新工程业务批准。

直接包可用（原包/锁已经真实公开）：

    LIB="$REPO/v24/bind-int-radix-library"
    "$BIND" run --package "$LIB/Bind.Int.Radix@1.json" --package-entry format --library-dir "$LIB" --library-lock "$LIB/empty.lock.json" --core "$CORE" --core-sha256 "$(sha256sum "$CORE" | cut -d' ' -f1)" --args '{"value":-9223372036854775808,"radix":16}'

使用原实际工具绝对路径，避免Bash内建bind冲突。真实521读取已公开原源码和空依赖锁重新check，另实跑两个独立输入：i64最小负数基数16返回 "-8000000000000000"，非法基数37返回原明确错误。effect0、独立checked IR transport真，IR SHA53027b7a9aa3ddd79e43e7cd21fef7a10b1eaefbb73b663b263a380fdcbbe277。先前完整12例源码测试同样实际通过；本轮未另执行独立IR、不新建或修改项目图。
