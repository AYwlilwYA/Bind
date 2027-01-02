# CSV 全批解析：任意单切点的有限实测

实际应用中的 UTF-8、双引号及 CRLF 可能横跨块边界；解析器不能因选择不同块大小而改变数据，也不能在第二块报错时泄漏第一块的行。

原 Bind.CSV.Batch.Portable@2 没有改。此独立测试使用原当前521 CLI、本地 Core 5799c3…、原公开 Batch@2（原始SHA bca94f9…7ab7）、明确锁定的三个纯依赖。给定20字节的合成CSV：含 UTF-8多字节、双引号转义、引号内CRLF、正常CRLF、尾部空字段。通过 Python csv.reader(strict=True) 独立获得预期结果，然后对每个单切点0..20逐一实际执行。

实际通过35次：
- 21个单切点，另两种每字节/空块混合；
- 后部非法引号的11个单切点，绝对偏移6保持不变，错误chunk随分块正确变化，phase=feed且不泄漏此前完整行；
- 结束时的未闭合引号，phase=finish、offset4/opening2，不返回部分行。

所有实际结果与事前独立预期一致，原checked IR transport验证为真、effect0；全部使用同一Checked IR摘要。没有新Store、业务批准、额外独立IR执行或语义修复。没有发现上述小矩阵内的错误，不表示所有长度、任意多切点组合、方言、容量和错误均已穷尽验证。

自己的复验：先按原公开库README准备三个纯依赖所在的精确库目录、实际学习CLI及Core绝对路径。此脚本只调用精确521 CLI/Core进行固定实测，不将其他工具身份冒充相同。目录的 csv.lock.json 是直接包调用的三个依赖锁，不是整个普通项目锁。真实包源位于 v24/bind-csv-pure-local-research/Bind.CSV.Batch.Portable@2.json。选择事先不存在的 receipt 路径：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    T="$REPO/v24/bind-csv-cut-check"
    python3 -I -S -B "$T/check-cuts.py" --bind "$BIND" --core "$CORE" --package "$REPO/v24/bind-csv-pure-local-research/Bind.CSV.Batch.Portable@2.json" --library-dir "$LIBRARIES" --receipt "$HOME/BindCSV-Cuts-New.jsonl.gz"

脚本输出每项通过与否；gzip是新生成的可逐项核对执行回执，标准库源码不变。
