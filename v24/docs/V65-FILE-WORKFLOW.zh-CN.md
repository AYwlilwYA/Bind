# V65 普通文件工程：明确独立规则再处理新文件

**需要已验证完整 V65 或具备实际原 FileScope 的精简安装。** 本GitHub纯值源码入门不安装宿主文件core、原生file kit或真实独立许可；单有源码不表示能操作文件。真实业务规则由实际业务负责人独立确认，不从程序推导批准。下面是原独立合成库存练习；不使用真实客户数据。

在安装根目录打开终端，设置当前工具绝对路径；每行依次执行，已有目录请换新名字：

~~~sh
ROOT="$PWD"
B="$ROOT/bind-public-cli-release-v65-next/bind"
python3 "$ROOT/bind-v88-file-recipe/demo/prepare-demo.py" --bind "$B" --directory "$HOME/inventory-demo-v65"
"$B" project file review --recipe "$HOME/inventory-demo-v65/recipe.json"
~~~

prepare只复制原准确样例、未批准模板并形成recipe，review只显示 recipe_sha256、original_policy_sha256、独立规则与模板；不创建工作区、不发放权限。阅读合成规则内容和模板后，若你明确同意仅这个练习规则，才分别填入两个实际准确摘要：

~~~sh
"$B" project file start --recipe "$HOME/inventory-demo-v65/recipe.json" --directory "$HOME/my-inventory-v65" --approved-recipe-sha256 '<实际review的recipe摘要>' --approved-spec-sha256 '<明确接受的独立policy摘要>'
"$B" project file cases --directory "$HOME/my-inventory-v65"
~~~

原start真实跑11条独立业务门禁，创建唯一接受的工作区、版本Pin，另生成绑定该新版本的 property-contract.draft.json；返回 property_contract_approved=false、host_granted=false。旧规则没有授权未知内容。

先试精确已批准有限用例，只在自己明确接受上述合成练习时使用：

~~~sh
"$B" project file run --directory "$HOME/my-inventory-v65" --case normal --grant stdlib-stream --input "$HOME/inventory-demo-v65/finite-normal.csv" --output "$HOME/normal-result-v65.csv"
~~~

新文件另需独立规则。阅读实际 property-contract.draft.json、核对当前pin及规则，确认该明确属性合同确实适合你想处理的合成输入。只有明确接受它后才能提供实际原摘要：

~~~sh
"$B" project file run --directory "$HOME/my-inventory-v65" --minimum 17 --approved-contract-sha256 '<明确接受的实际草稿摘要>' --grant stdlib-stream --input "$HOME/inventory-demo-v65/new-small.csv" --output "$HOME/new-filtered-v65.csv"
~~~

原执行只读取调用方明确给的输入快照，在独立私有输出中执行，并独立校验完整UTF8 CSV与实际输出值及字节；通过才原子发布新的输出文件。拒覆盖、任意宿主授权、错误批准摘要、失效版本、不合独立规则的输入或输出。精确有限用例与额外独立属性合同不混淆。当前属性合同只支持有限CSV选择形式、独立界限，不是任意表达式或文件访问审批。合成演示的批准不是生产批准。

[原V88文件工程说明](../bind-v88-file-recipe/README.zh-CN.md) 与 [原V87有界独立合同设计](../bind-v87-property-file/README.zh-CN.md)。历史原业务Gate与冻结语言标准都不修改。
