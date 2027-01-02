# HMAC-SHA256：给同一份字节数据生成带密钥的消息标记（Bind 0.1）

Bind 已有纯值库 Bind.Hash.SHA256@1，可以对字节计算 SHA-256。新库 Bind.Hash.HMACSHA256@1 组合原 SHA 库，额外支持输入密钥和消息，计算完整的32字节 HMAC-SHA256 标记。它使用原 Bind 图、原核心与原 SHA 库，无第三方 C/Python 运行时，也不替换原 SHA 版本。

HMAC 的构造参考 [RFC 2104](https://www.rfc-editor.org/rfc/rfc2104.html)，公开互操作测试参考 [RFC 4231 第4节](https://www.rfc-editor.org/rfc/rfc4231.html#section-4)。

## 接口和边界

`Bind.Hash.HMACSHA256@1::digest(key:list<i64>, message:list<i64>)`

- 每项是0..255的整数，即一个字节；密钥最多1024字节，消息最多4096字节。
- 成功返回 Ok 及完整32字节消息标记，不截断。
- 超长输入明确返回 KeyLimit 或 MessageLimit；非法字节返回 KeyByte 或 MessageByte 和第一个错误位置；原 SHA 库错误嵌套在 Hash 中。错误不产生部分标记，非法密钥错误不返回原密钥字节。
- 先检查两个长度，再检查密钥字节和消息字节，不读写文件或网络，不授予宿主权限。

**重要：** 这是有界纯值算法和有限互操作验证，不是已经过恒时或侧信道安全审核的生产密码库。不提供密钥生成、存储、擦除、签名认证协议、恒时标记比较或生产安全保证。不要把真实密钥放在命令行参数、程序图、独立规则、公开仓库、输出日志或本例证据中。空密钥测试用于数学兼容性，不推荐安全使用。所有示例只使用公开 RFC 测试向量和合成字节；不接触 Bind 私有工具链授权或签名。

## 示例一：正式工具链中的新请求标记项目

使用当前实际安装的正式 Bind，可执行文件必须是绝对路径，不要误调用 Bash 内建 bind。

```sh
SRC="$PWD/v24/bind-hmac-sha256-library-research"
BIND=/absolute/path/to/bind
WORK="$(mktemp -d /tmp/bind-hmac-request.XXXXXX)"
cd "$WORK"
cp "$SRC/examples/request/main.bind" "$SRC/examples/request/rules.bind" .
"$BIND" project plan --text-source main.bind --rules-text rules.bind \
  --text-package App.RequestTag --library-dir "$SRC/library" \
  --library-lock "$SRC/examples/lock.json" --review review.json
```

此目录中的 library/ 包含新 HMAC 源码和完全未修改的原 SHA256@1 依赖。精确库锁同时固定两个版本和内容摘要。新库尚未收入正式安装标准库目录。

阅读实际完整独立规则，明确接受这个合成示例后，执行实际返回的完整 start_command，再执行：

```sh
"$BIND" project run --pin pin.json --args-file "$SRC/examples/request/rfc4231-1.args.json"
"$BIND" project run --pin pin.json --args-file "$SRC/examples/request/rfc4231-6.args.json"
"$BIND" project run --pin pin.json --args-file "$SRC/examples/request/max-combined.args.json"
"$BIND" project run --pin pin.json --args-file "$SRC/examples/request/key-negative.args.json"
```

第一个公开测试向量的标记以十六进制表示为：
`b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7`。
实际 API 返回32个字节整数，而不是显示字符串。第二个测试使用大于 SHA256 分组的公开密钥。第三个是1024字节密钥和4096字节消息的合成上界样例；最后一个返回明确 KeyByte 错误。

## 示例二：本地源码 Core 的独立批次项目

先按公开源码构建指南得到本机实际 attestation 文件，再创建另一个独立示例工作区：

```sh
LOCAL_BIND=/absolute/path/to/local/bind
ATTESTATION=/absolute/path/to/attestation.json
WORK="$(mktemp -d /tmp/bind-hmac-batch.XXXXXX)"
cd "$WORK"
cp "$SRC/examples/batch/main.bind" "$SRC/examples/batch/rules.bind" .
"$LOCAL_BIND" project source-local plan --text-source main.bind \
  --rules-text rules.bind --library-dir "$SRC/library" \
  --attestation "$ATTESTATION" \
  --attestation-sha256 "$(sha256sum "$ATTESTATION" | cut -d ' ' -f1)" \
  --review review.json --directory accepted
```

查看实际独立规则和自动解析的精确库锁，明确接受后执行返回的完整 start_command：

```sh
"$LOCAL_BIND" project source-local run --locator accepted/locator.json \
  --local-pin accepted/pin.json --args-file "$SRC/examples/batch/manifest-8x512.args.json"
"$LOCAL_BIND" project source-local run --locator accepted/locator.json \
  --local-pin accepted/pin.json --args-file "$SRC/examples/batch/late-invalid.args.json"
```

批次是独立示例应用的业务政策：最多8个带标签的输入，总共最多4096字节，保留原输入顺序；后面一项非法时返回具体项的标签和错误，不返回部分标记表。标签是展示身份，不代表电子签名。该本机构建路线不等于正式机器码或旧审批权限。

## 实测范围

- 原始 Core 上23组实际 Source 与23组独立运行的 checked IR，均与独立 Python HMAC 参考一致；覆盖 RFC 4231 全部7个公开输入，case5 只公开截断前缀，仍独立核对完整32字节结果。
- 正式请求标记工程7条独立 Gate、23组已接受 Pin 实际运行；本地源码批次工程6条独立 Gate、8组已接受 Pin 实际运行。共83条实际命令通过；这两个工程没有共享批准。
- 最大1024字节合成密钥+4096字节合成消息原 VM 实际1,741,997步；8×512字节批次2,196,914步，低于原15M预算。步数不等于原生速度或安全测量。

此处只证明实际有限用例和本地明确依赖锁路径。未进行该新库的正式原生编译、侧信道审核、任意输入或生产安全证明，也未收入正式安装标准库目录。
