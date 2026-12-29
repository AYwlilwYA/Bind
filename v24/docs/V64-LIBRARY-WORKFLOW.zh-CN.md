# V64 普通库工作流

源码入门只需安装新目录：

~~~sh
python3 v24/install-pure-starter-v64.py "$HOME/bind-learn" --pure-libraries
~~~

此选项实际按原普通库锁验证六个精确包、四合成练习，[具体操作](PURE-LIBRARY-STARTER-V64.zh-CN.md)。

若使用已验证的**实际 V64 完整安装或精简工具链**，另有当前原辅助Python脚本。显式指定当前安装CLI，精简包历史不完整时不使用auto：

~~~sh
ROOT="$HOME/Bind-V64"
B="$ROOT/bind-public-cli-release-v64-next/bind"
W="$ROOT/bind-v64-library-workflow-active/source/library_project.py"
python3 "$W" --root "$ROOT" --bind "$B" find CSV
python3 "$W" --root "$ROOT" --bind "$B" prepare --package "$ROOT/bind-v84-stdlib-csv/fixtures/matrix.json" --entry main --directory "$HOME/csv-project" --args-file "$ROOT/bind-v84-stdlib-csv/fixtures/demo-args.json"
python3 "$W" --root "$ROOT" --bind "$B" run --directory "$HOME/csv-project"
~~~

上述原往返应用具有真实CSV1+Std9两个精确库依赖；普通prepare并非业务批准。加入明确原独立政策后才形成实际受约束工程。

CLI精确小提交可指定 --next-pin 新文件路径：
~~~sh
"$B" project preview --request-file request.json
"$B" project commit --request-file request.json --preview-token '<人类核对的准确原token>' --next-pin next.pin.json
"$B" project run --pin next.pin.json
~~~
Pin只取本次实际接受的原结果，不在提交后猜测最新head；旧Pin保持不变。目标文件已存在不能覆盖。若确认原commit已接受却写pin失败，保留原真实返回的program，不能重复提交。真正文件宿主操作需另有明确独立批准和精确专门运行时；本普通入门/精简工具链不假称具有该功能。
