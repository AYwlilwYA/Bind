# 根入口发布后实际复核（2027-01-02）

公开 Git 761bf2e90b0fecde5454a69e1af707a0216e8947
（tree dc516e4a245d0fc93bbb7345a46b4e8cc87cc2fb）
的真实根 bindlang 已修复此前旧库助手 SHA 漂移。
根 launcher/dispatcher 与该固定 Git 对象逐字节一致，旧
legacy/current/current-flow 三条注册记录与发布前一致，默认仍为
current。使用两个真实原学习环境的521/522 context，分别调用真实根
`libraries find Bind.Data`、`libraries find Bind.Text` 四次，全部
成功，且stdout/stderr与原真实库助手直接调用逐字节相同；全部无批准、
新程序或工作区。原库目录、原工具与旧Pin未变。

新版本 current-unified-525 入口也已发表源码，但实际应用层 setup
在当前环境受**原目录保护规则**拒绝（rc2，E_UNIFIED_525_LEARN，
output must be outside existing repository, installation or learning roots）。
没有生成新学习根或descriptor，本次未验收新525正式注册、CAS批次或
根O0/O2和新库prepare。合法外部新根可使用原公开setup命令，遵守
原保护、真实前驱与新目录要求；拒绝时停止，不以手工描述符或改保护
代替正规setup。公开候选源码不等于官方安装或完成验收。
