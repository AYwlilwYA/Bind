# 第一次从公开源准备 TypeScript 兼容工具

在自己机器通过原教程安装准确源工具链。若想准备TypeScript兼容源，请选择一个不存在的新目录：

~~~sh
python3 v24/install-pure-starter-v80.py "$HOME/bind-ts-starter" --typescript-sdk-sources
D="$HOME/bind-ts-starter"
B="$D/bind-public-cli-release-v24-next/bind"
"$B" typescript-sdk status
~~~

安装器实际验证原13个项目适配器字节，官方归档和官方许可文件仍缺失，状态应明确 installed_dependency_ready=false。它不会联网下载或运行安装脚本；此时 status --verify 正确拒绝 E_ENGINE。源码仓库和源安装不提供 TypeScript 官方编译器、archive或官方许可证文本。请自己从正常官方渠道取得 TypeScript **5.9.3** 官方 npm 归档 typescript-5.9.3.tgz（4,377,468 字节，SHA256 10e108c9cf7d5f2879053dff18515fb405abf2ccef63eaaf017d9c571687a1d3，许可 Apache-2.0，许可原文在归档中），本机还需要 Node。

只有已明确获取并同意在自己可写安装副本使用该文件时，才运行：

~~~sh
"$B" typescript-sdk install --archive "$HOME/Downloads/typescript-5.9.3.tgz"
"$B" typescript-sdk status --verify
~~~

原精确工具将验证归档大小/SHA1/256/512、101 个官方文件以及实际本机编译器版本；不覆盖不同旧文件。看到 installed_dependency_ready 和 actual_compiler_verified_now 均为 true 才是该本机依赖验证通过。**本次源码安装验证没有提供或安装官方归档，只验证源码闭包和缺依赖正确拒绝。** 维护者的独立精简工具链试验另有其明确授权的本地归档实际验收。

创建一个自己全新的纯合成练习：

~~~sh
python3 "$D/bind-typescript-sdk-example/prepare-demo.py" --directory "$HOME/bind-ts-first"
cd "$HOME/bind-ts-first"
cat main.mts
cat policy.json
~~~

生成器只写示例主函数和原本地SDK、精确manifest、三条独立合成加法规章，**不创建工程、不批准**。实际生成器和重新计算 source manifest 已核对字节一致。准备官方依赖后，由本人直接按实际支持的 typescript-readonly-package-v1 或其他明确受限项目范围导入/逆投影；源码入门不保证原生工程编译。不要使用历史合成审批摘要。如果要建立真实工作区，独立审阅当前实际规则并明确批准实际摘要，原严格检查和原业务Gate仍必须通过。没有已验证的工作区、Pin或历史批准发生迁移。

现有 TypeScript bigint checked-i64 SDK 不等于 JavaScript 任意整数全兼容；新闭合 readonly typed list for-of 是明确子集。任意 TS/JS、动态容器、未检查number浮点、Android/Windows运行时不承诺。
