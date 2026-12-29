# 将普通 Bind 输出为真正的 Java JAR（V70）

这是可选的、源代码静态检查后的派生目标，不是工作区业务接受，不联网、不授予宿主权限。实测 Debian Linux x86-64 的原精确 OpenJDK 21.0.13.1 系统模块；即使 PATH 没有 javac，实际模块命令可用。三项固定 SHA 都要通过，不自动安装或放宽。Java 8 格式 classfile major52，**不是 Java 8 API 或运行时认证，不是 Android/Windows 认证**。只接受已检普通 i64/Bool、静态函数、普通有限控制流；无通用对象、任意 I/O、闭包、并发、动态调用或无限资源保证。

从公开仓库选择新目录：

```sh
java -m jdk.compiler/com.sun.tools.javac.Main -version
java -m jdk.jartool/sun.tools.jar.Main --version
python3 v24/install-pure-starter-v70.py "$HOME/bind-java-learn" --java-target
```

安装器真实调用原 public CLI、生成 Settlement.java 与 JAR、独立编译只引用 JAR 的 Java Consumer、运行166独立输入（含正常、错误和整数极值），逐项匹配原独立 oracle；安装中临时产物不发布为业务工程。可自行重复真实构建，选择还不存在的新输出目录：

```sh
B="$HOME/bind-java-learn/bind-public-cli-release-v24-next/bind"
python3 "$HOME/bind-java-learn/java-target-verify.py" --bind "$B" \
  --fixtures "$HOME/bind-java-learn/bind-java-execution-target-v85/tests" \
  --directory "$HOME/bind-java-demo"
```

预期166例全部匹配；其中142正常、24明确错误。查看生成的 JAR、Java 文件和原派生 manifest。真实业务仍需独立规则、已接受工作区与相应原Gate；本示例不发布任何原私有批准，也不把源静态检查说成业务批准。生成的 JAR 不依赖 Bind 解释器执行，但需要合法安装的 JVM，实际只验证原上述系统/JDK范围。
