# 文本提交后直接得到新 Pin 文件
原 V146 text commit 默认用原 Project Gate/CAS，响应有准确的新 ProgramPin；现可选择额外输出新文件，不需手抄 JSON。
bind text commit --workspace WORKSPACE --pin OLD-PIN --definition DEF --text-file EDIT --preview-token TOKEN --next-pin NEW-PIN.json
成功时 program 仍是原 base，new_program 是这次实际接受的精确 Pin；next_pin_file 指新文件，pin_file_written:true。不要把旧 program 或稍后的当前 head 写成这次结果。
文件必须原本不存在、父目录真实且位于安装套件之外。现成文件、悬空链接、符号链接父目录拒绝；提交前再次核实路径身份和不存在。原 Gate 拒绝不创建 Pin。实际 CAS 接受后使用原 exclusive publisher 写新 Pin，不覆盖旧文件。
若 CAS 已接受但发生迟到的文件碰撞或输出无法核实，E_PIN_PUBLISH_AFTER_COMMIT 与 committed:true、准确 new_program、pin_file_written:false、requested_pin_file、retry_same_proposal:false 提示接受已经发生；保留原文件，不重复提交。若实际提交状态无法核实，committed:null，不写 Pin 或建议重试。原无 --next-pin 选项旧 semantic/新增 node/default 行为保持不变。数据库和文件不是一个事务。
## 实际计划（目前仅源候选）
用 V146 已验证自建同样独立归一化规则、新鲜 synthetic legacy semantic/node、默认 direct/locked 工程：实际原 Gate/CAS 后精确 new_program 写新 Pin，以实际原 Workspace 读取验明同 Store/新 rev。旧 base Pin raw 不变；存在文件、symlink、安装路径预拒且 head 不变；错业务原 E_VALIDATOR 无 Pin；实际注入晚碰撞（在实际 commit 返回后创建 sentinel，同样不改变旧权限），E_PIN_PUBLISH_AFTER_COMMIT committed:true/new_program 精确，原 sentinel 不覆盖。期望无选项旧 response 字段/行为保持。仅合成测试，执行待授权。
