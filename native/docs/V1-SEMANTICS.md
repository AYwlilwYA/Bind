# Bind Native V1 语义、原生协作 ABI 与逐项验收缺口

## 核心决定（先说人话）

1. Bind 仍是项目结构/业务连线的唯一权威。C/C++/Rust 实现的能力只是
   受控底层 provider；同一实现机器码不因另一种调用语法而复制。
2. 解释器先翻译为 checked dense IR；编译器消费**同一 checked IR**，生成
   真正本机连续区域，并在外部/等待/任务/事务边界保存 continuation。
   两模式共享 Value/Heap/版本/错误/调度语义，不把 VM step 循环装进 ELF 冒充 AOT。
3. 本轮先把原生运行时和持久边界做实。完整自举、大型软件产品、视觉编辑和
   通用 C/C++ 源迁移器是后续阶段，不因实现样板而宣称全部完成。

## 共同 continuation / 调度 ABI 约定

- 每个已检查 Def 有稳定 ID、参数 PortID、明确求值顺序、密集局部槽、
  类型、exit、源定位。`Function.effect_mask/requires_atomic` 为推导产物
  不是用户注释或许可。
- 推导 EffectHeap、Activation、Clock、StateRead/Write、Atomic、Foreign、
  Dynamic、Context；同步调用传递传播；spawn 子任务效果另属孩子。动态
  invoke 保守可能暂停。Context ID 即使无外部效果也可被观察，不能随意
  消掉由语言规定的上下文身份。
- 统一运行内核保存 version/pinned Program、context/activation、typed slot、
  captured Ref、暂存计算栈、continuation label、步骤预算、请求/返回/
  trap 元数据；GC 根包括 active/suspended frame、checkpoint、pending
  request/event、retained result。版本切换只影响新入口，旧 continuation
  必须持有旧定义及相应已编译代码表。
- 解释路径读取低级 Op 指令；编译路径进入生成的 continuation 函数，
  **只在恢复入口按已保存 label 选择入口**，随后静态控制与本机 primitive
  运算，直到 Call/End、Pause 或 quantum 返回共同内核。恢复不是再次
  读 JSON/字节码 opcode。纯同步可直接 native 函数，递归/暂停可用显式帧。
- 同一调度的默认 quantum 与优先规则需保留可观察事件/超时/取消顺序；
  更大计算 quantum 若改变 interleaving，必须另标模式，不能混作等价结果。
  事务重试从 AtomicBegin checkpoint 恢复，不重置已消耗预算或身份分配；
  checkpoint 不含外部效果。直接/传递跨外效、heap、closure、wait/emit、
  spawn/join/time/嵌套 atomic 的区域不得重试。
- 可恢复的持久化边界是已提交业务状态、稳定 operation intent/outbox/receipt、
  已完成的结果和版本 pin；v1 不声称任意本机调用栈/Python栈序列化。
  未知外部结果不等于失败；过期上下文不得发起新的外部调用。旧版 reducer
  和 provider 证据须跨进程保留。

## 库、能力与调用表面是一回事的三个部分，不是三份业务定义

**Canonical Bind interface:** optional graph `imports` stable imported DefID,
每个声明只有精确 `package,version,operation,abi,params,returns`。
`abi="bind-c-v1"`；具体参数稳定 map，返回具体类型，无动态签名/任意
指针/host path/symbol/effect=pure 等字段。源代码仍用普通
`call(target=stableID,args=[{port,value},...])`；lower 为 ForeignCall
(a=import dense ID,b=argc,edges=实参顺序到稳定port index)，统一 typed
边界。所有 import 保守外效，atomic 直接/传递拒绝。声明不授予调用权限；同一provider坐标若有多个本地请求ID，其具体签名必须完全一致，否则E_ABI。多个源语法别名应指向同一稳定进口ID，不复制机器码或另定义类型。

**Trusted provider:** 通过用户授权的 registry/manifest 精确匹配 canonical
package/version/operation/abi 与 port 类型、结果类型；实际 C 头/布局/编译器
确定 ABI，host 另验证 C layout size/align/offset、数值范围、UTF8/bytes 长度、
opaque resource kind/owner/version/生命周期。不要猜任意 dlsym 函数指针类型，
不允许 JSON 伪造 raw pointer。当前具体运输类型 i64/bool/unit、
list<i64>（字节范围0..255由适配器验证）、平面 i64/bool record（C布局由
可信适配器固定）、{"resource":"BindC.Counter"} 等名义资源类型。资源 Ref
由运行时/registry发放、活性检查与显式释放/安全GC；不是可重导入的整数地址。
普通Bind text仍可用，但本ABI尚无text类型；当前必须显式提供byte list。预期已有编译库可由受控适配器复用原有机器码；用户自己编写的 C 底层函数可由
受控构建静态接入。两者都保留唯一业务图。本轮实际C provider为静态链接、固定生命周期的可信adapter；未实现任意动态装载/二进制ABI自动探测。未实现浮点/任意可变参数、任意 C++
mangled/对象布局/异常、其它语言完整运行时的直接 ABI，不可据“兼容C”宣称全包。

**Library alias/translation rule:** 由库声明提供多个来源表面映射至同一个稳定
能力ID，alias 含语言、源 selector / 唯一签名ID、有序源参数 -> PortID 映射；
不重复定义返回类型或 effect。C++ 同名重载须由已判定源签名/类型化前端选择，
不能按名字或位置猜业务目标；真实C++对象/iostream等需可信ABI adapter。
C `bindc_add(a,b)` 的最小保守翻译器只接受已知不易变动局部引用、精确
整数等无可观察先后歧义的子集；源表达式若可能产生 effect/trap，因C可能未指定
参数求值顺序必须拒绝或要求明确顺序证据，不能偷偷选一种。C++ 
`cout << a << b` 对应同一个库插入能力两次，下一次 stream 输入连前次
返回，数据流强制输出顺序，不将其看成无序参数集合。当前小型规则驱动演示
不是完整 C/C++ parser 或 overload resolver。

## 应用、包与文件

应用根精确引用 (PackageID, Version, DefID)，package 是稳定定义/资源的
命名和版本边界。module 与 file 是物理存储/组织分块，不能给同一 DefID
再造第二权威或让移动文件改变语义。原型 package linker 的输入是本地
`bind-bundle-v1`：`entry:{package,version,def}`，`packages:[{id,version,
exports:[DefID],defs?:map,imports?:map,modules?:{ModuleID:{defs?:map,imports?:map}}}]`。
包/版本 ASCII 安全坐标至128字节，局部稳定ID至1024字节。持有 exact package
版本（不是 latest）；相同PackageID不同Version可共存，坐标重复拒绝。
本地字符串引用只能解析本包；跨包明确对象 {package,version,def}，须 exported
的真实定义；能力导入应由本包 checked wrapper 使用，不能跨包偷取私有 import。
ModuleID仅分块，移同一Def到另一module不改变链接结果。真实语义位置解析，
const数据完全不改写。链接取根 reachable definitions/imports 依赖闭包，
用稳定不碰撞的 pkg@version::DefID 作为已链接 IDs，产出普通 checked graph，
再次走同一个 lower gate。包模块顺序不变，调用边数组顺序保留。
应用bundle是原始包结构权威；linked graph仅为可执行投影而非双份人工维护
源代码。原型snapshot可封存这一投影，但不承诺编辑flattened快照会反写
原包/模块文件；应用改动应修改原始稳定DefID后重新链接发布。
不联网、不扫描任意文件路径、不自动解决版本范围/导出资源文件、不声明
完成包管理器。真实资源文件以后由内容哈希锁定后打包，动态 provider 仍独立授权。

## 冻结VR 95项行为映射（逐项差距，不是95项已通过）

以下表全部测试名来自不可改的冻结VR。`近`表示 v0 有实际相近原生证据，
`部`仅部分覆盖，`缺`尚无对应本机证据。v0根冻结RESULT/日志保留，
v1需独立clean build与重测；未得到结论前，逐项右栏是验收门槛，不算通过。
冻结Python运行不能计为native pass。当前主要新差别是原生已经拒绝两种旧
动态any/closure和generic Ref错配（见DYNAMIC-BOUNDARY.md），是有意加严
而不是旧95项完全一致的证据。以下逐项编号95，便于独立验收汇报。


### test_checker.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 1. `test_stable_port_connections_no_parameter_position_dependency` | 近：test_frontend.py：逆序密集端口/结果5/缺重错端口 | 三端同图，端口身份及顺序不变 |
| 2. `test_local_bind_create_modify_and_unbind_initial_parameter` | 近：test_frontend、test_vm：解除与活捕获格重新绑定 | 解释/编译 continuation 同槽语义 |
| 3. `test_definite_connections_after_conditional_and_loop` | 近：test_frontend：条件/循环重新进入未绑定拒绝 | 保留旧14项前端回归 |
| 4. `test_end_targets_instance_and_declared_reason_coverage` | 近：test_frontend：错误目标、原因、返回覆盖 | 多出口在异步恢复后仍一致 |
| 5. `test_structural_types_inferred_from_dynamic_collections` | 近：core CLI/stdlib 差分：list/record/索引 | 旧完整集合向量及动态类型错误 |
| 6. `test_generic_types_infer_from_ports_not_names_or_list_position` | 近：test_frontend、test_vm：重复T，泛型记录/格 | 擦除动态边界与两条已知加严差异 |
| 7. `test_closure_remaining_port_inference_and_ref_capture` | 近：test_vm/legacy closure：剩余端口、活别名 | 跨暂停闭包+版本固定 |
| 8. `test_atomic_effect_analysis_transitive_nested_helper_and_dynamic_read_set` | 部：v0 原子闭包/调用限制；无完整派生读写键分析 | v1 派生effect mask，实际动态访问集收据；精确静态键图仍列缺口 |
| 9. `test_atomic_disallows_nonrollbackable_heap_and_external_work` | 近：test_frontend：直接/传递非重放安全操作 | ForeignCall外效直接/间接/atomic全部拒绝 |
| 10. `test_primitive_registry_and_malformed_graphs_fail_closed` | 部：v0 严格未知prim/畸形JSON；无任意host registry | v1 显式import/ABI/权限负对照，不兼容旧任意host语法 |
| 11. `test_spawn_wait_join_bindings_and_no_atomic_requirement_leak` | 近：test_frontend：spawn wait join槽及requires_atomic | 共同IR与编译调度同图 |
| 12. `test_atomic_closure_cannot_mutate_captured_cell_during_retry` | 近：test_frontend：transitive gate；test_vm事务checkpoint | 编译事务禁止捕获格副作用 |
| 13. `test_generic_projection_resource_rejection_and_real_generic_cell` | 近：test_frontend、test_vm：高阶代换预预算/泛型cell | 保留资源负对照 |
| 14. `test_transport_small_alias_dag_rejects_before_explosion` | 部：原生JSON value无输入alias DAG；native Value DAG预预算 | 直接Value DAG测试+JSON边界；不冒称Python对象传输接口兼容 |
| 15. `test_200_object_key_permutations_same_static_analysis` | 近：test_frontend：200随机键序译码完全相同 | v1逐项键序、包顺序及FFI绑定投影 |

### test_composite_oracle.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 16. `test_actual_cli_user_entry_dynamic_event_and_cells` | 部：test_scheduler_differential：同旧composite 270 workers；无该外部追加向量 | 真实旧图追加事件[4,5]、cells5、逐项值 |
| 17. `test_same_graph_closure_workers_and_explicit_durable_handoff` | 部：v0 真OS线程与composite虚拟分测，无持久handoff | 同图10k线程及durable handoff，恢复后值/余额/退出码 |

### test_concurrency.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 18. `test_10000_increments_multiple_worker_counts` | 部：test_scheduler：8 OS线程10k精确提交 | 1/多线程配置差分，逐一收据 |
| 19. `test_cancel_race_counts_exact_commit_receipts` | 部：test_scheduler：300跨cell取消竞赛 | 原规模/取消数与成功提交数一致 |
| 20. `test_independent_cell_commits_and_shared_reads_really_overlap` | 部：CellStore每格锁、真实冲突重试；独立格重叠未同原测试 | 实际两独立格/共享读并行证据 |
| 21. `test_cross_cell_atomicity_and_dynamic_access_set` | 近：test_scheduler跨格守恒/读写版本 | 动态访问集、rollback、编译模式 |
| 22. `test_dynamic_collection_updates_and_detached_root_scan` | 部：动态collection与Value COW分别通过 | 同图扫描根更新、独立快照 |
| 23. `test_nested_rollback_reentry_and_detached_values` | 部：test_vm retry快照，test_scheduler trap rollback | 内层调用、reentry、脱离值完整断言 |
| 24. `test_conflict_retries_and_cancellation_arbitration` | 近：CAS冲突重试及取消仲裁、实际线性化 | 共同调度器同收据 |
| 25. `test_negative_lost_update_without_transaction` | 缺：v0 未真实运行无事务丢失更新对照 | 独立故意非原子对照，证明门必要 |
| 26. `test_zero_one_100_and_dynamic_producer_seal` | 近：原生动态0/1/100/10k/100k固定图 | 零/一/大动态、注册封闭与峰值 |
| 27. `test_children_may_register_after_seal_before_parent_completion` | 近：test_scheduler：生产者seal后追加子项 | 编译暂停恢复同注册语义 |
| 28. `test_bounded_queue_reentrant_producer_cannot_deadlock` | 部：有界队列/组背压覆盖；重入生产者极限未同原向量 | 实际满队列无死锁、拒绝/背压清楚 |
| 29. `test_partial_failure_timeout_and_cooperative_cancellation` | 部：动态取消/超时/错误分测 | 独立混合故障向量全状态 |

### test_durability.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 30. `test_old_v2_timing_oracle_and_independent_balance` | 缺：无持久外部provider | 冻结V2时间轨迹与独立余额 |
| 31. `test_negative_control_operation_key_dedup_disabled` | 缺：无持久provider故意关闭operation key dedup对照 | 负对照确实重复扣费/错误 |
| 32. `test_distinct_paid_receipts_without_operation_dedup_are_conflict_not_duplicate` | 部：ReceiptLedger内存身份校验；无真实独立多收据provider | 不同paid收据冲突而非重复投递 |
| 33. `test_only_json_mutations_change_limit_late_priority_and_backoff` | 缺：无实际原支付图恢复运行 | 仅改JSON limit/priority/backoff 改结果 |
| 34. `test_duplicate_delivery_same_identity_cannot_duplicate_output_or_debit` | 部：ReceiptLedger内存重复投递被拒；未跨进程 | 同delivery去重、余额/输出一次 |
| 35. `test_interleaved_roots_keep_original_receipt_identity` | 缺：无跨进程多root关联 | interleaving保留原context/operation/receipt |
| 36. `test_expired_context_cannot_initiate_new_effect_even_if_graph_mutated` | 部：Scheduler expire后emit限制；未涵盖持久provider | 变异图也不得expired后新外效 |
| 37. `test_old_noncooperative_lease_is_quarantined_not_falsely_released` | 缺：无真实非合作lease隔离 | quarantine不能假释放 |
| 38. `test_isolated_stuck_lease_terminates_real_child_and_waits_for_ack` | 缺：无真实隔离子进程执行/结束确认 | 实际进程终止/等待ack/资源释放 |
| 39. `test_ttl_releases_old_context_and_preserves_unknown_reconciliation` | 部：Scheduler TTL清理；无unknown持久调和 | 到期收回上下文仍保留unknown |
| 40. `test_late_after_attempt_ttl_reconciles_without_new_retry` | 缺：无持久迟到回执调和 | TTL后late receipt确认且无新retry |
| 41. `test_200_key_order_permutations_use_same_graph_semantics` | 缺：无支付图原生200排列运行 | 200实际键序同轨迹/余额 |
| 42. `test_actual_process_killed_virtual_5000_and_third_receipt_at_11000` | 缺：无跨进程真正kill/resume | 5000点SIGKILL后11000第三回执 |
| 43. `test_actual_downtime_until_receipt_does_not_backdate_or_reissue_known_operation` | 缺：无持久恢复/虚拟时钟关机间隔 | downtime不倒填或已知operation重发 |
| 44. `test_single_dispatcher_lock_fails_closed_and_actual_kill_releases_it` | 缺：无持久单dispatcher进程锁 | 第二进程fail closed，kill释放锁 |
| 45. `test_real_exit_mid_local_write_rolls_back_event_and_intent` | 缺：无真实本地写窗口事务回滚 | mid-write真实exit后event/intent无半提交 |
| 46. `test_real_exit_after_external_effect_before_local_mark_retry_same_intent` | 缺：无外部effect与local mark窗口恢复 | 真实exit，重试同operation key |
| 47. `test_real_exit_ingress_before_commit_and_after_commit_before_ack` | 缺：无ingress commit/ack窗口恢复 | 两种进程退出窗口准确去重 |
| 48. `test_version_export_pin_survives_store_reclaim_and_process_reopen` | 缺：版本仅内存pin | 持久导出pin跨重启和store回收 |

### test_engine.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 49. `test_nonsymmetric_stable_port_bindings_and_explicit_reason` | 近：CLI stable diff/scan明确exit reason | 编译/解释reason值和端口 |
| 50. `test_asymmetric_once_keep_and_local_rebinding` | 近：native_core控制/重绑及GC | 同图一次/循环及live0 |
| 51. `test_event_wait_priority_reverses_winner_at_same_virtual_time` | 近：scheduler wait/cancel同deadline priority | compiled同优先序/late记录 |
| 52. `test_event_timeout_and_expired_context_authorization_and_ttl` | 近：scheduler expire/authorized late/TTL | compiled同context生命周期 |
| 53. `test_unknown_host_result_type_and_event_bridge` | 缺：v0无host registry | v1显式授权import，结果type guard+event bridge；旧任意host API不宣称兼容 |
| 54. `test_closed_group_waits_for_registered_worker_late_production` | 近：scheduler dynamic producer seal后child | compiled同注册序与完成条件 |
| 55. `test_dynamic_group_empty_partial_failure_cancel_and_backpressure` | 部：scheduler group/cancel/error/100k backpressure分项 | 空组/错误/取消/背压向量完整 |
| 56. `test_atomic_trap_no_commit_and_nested_def_carries_transaction` | 近：scheduler跨格事务及VM checkpoint/rollback | compiled helper carrying txn + trap |
| 57. `test_external_type_guard_and_runtime_trap_not_host_coercion` | 近：test_vm、AOT：bool非i64，overflow等 | 编译/解释错误路径/steps一致 |
| 58. `test_cancel_deep_recursive_chain_uses_iterative_context_cleanup` | 部：test_vm深递归、cancel paused；原深链取消未完整同图 | 取消>1000显式帧、独立root保留 |
| 59. `test_dynamic_expansion_preflight_fails_closed_without_host_allocation_explosion` | 近：test_vm Value DAG + 字符串等资源限额 | 共享值不可逃预算，AOT同错误 |
| 60. `test_unexpected_host_exception_marks_error_and_closes_context` | 缺：无自定义外部provider fault | C adapter受控错误/异常关闭context，任意C崩溃边界分开 |
| 61. `test_expired_ancestor_cannot_start_external_action_through_new_helper` | 部：expire自身后emit禁止；ancestor→新helper外效未覆盖 | 实际expired祖先+helper import拒绝，不调用provider |

### test_engine_concurrency.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 62. `test_unified_engine_nested_call_cross_cell_atomic_and_trap_rollback` | 近：test_scheduler nested/cross cell txn+trap | compiled实际提交和rollback |
| 63. `test_same_checked_json_graph_virtual_dynamic_collection` | 近：同composite270，固定图动态压力7/7 | VM和compiled 0/1/100/10k/100k |
| 64. `test_real_checked_graph_10000_per_thread_configuration` | 部：8真实OS线程10k；各worker配置未完整 | 共享同一checked graph，多配置真线程 |
| 65. `test_real_checked_graph_random_cancel_commit_count` | 部：300取消竞赛 exact commit；旧随机规模未完整 | 随机cancel/成功提交计数/余额 |

### test_engine_heap_versions.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 66. `test_host_and_public_result_cannot_mutate_lexical_snapshot` | 近：test_heap_versions Value COW；host输出脱离 | FFI span不得泄露写入lexical snapshot |
| 67. `test_5000_prior_roots_and_children_plus_5000_new_version_roots` | 近：5000旧+5000新实际VM=15000 | compiled暂停/版本pin；持久化恢复 |
| 68. `test_returned_self_callback_survives_creator_and_holds_old_version` | 近：test_heap_versions self callback旧版pin | compiled callback继续旧代码 |
| 69. `test_engine_cancellation_drops_recursive_contexts_not_independent_root` | 部：VM deep/cancel分测；独立root同链对照欠缺 | 新共同activation kernel取消隔离 |
| 70. `test_engine_shared_capture_one_closure_reclaimed_other_survives` | 近：shared capture/GC和old closure测试 | compiled roots含checkpoint、alias、result |
| 71. `test_explicit_layout_migration_uses_ordinary_checked_graph` | 缺：原生版本签名拒绝；无普通graph迁移完整负对照 | 显式layout迁移或明确拒绝/旧版本不动 |
| 72. `test_stable_cli_and_engine_error_codes` | 近：CLI/VM stable trap及root differential | 新import/ABI/链接错误码清楚 |

### test_heap_versioning.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 73. `test_internal_view_cow_cached_edges_and_old_snapshot_version_lease` | 近：COW共享、cached edge、版本pin test_heap_versions | 持久pin与compiled frame根 |
| 74. `test_cached_data_and_explicit_edges_update_transactionally` | 部：Value refs验证、cache更新；显式边事务接口差异 | 保留实际更新原子性，未支持同额外边接口列限制 |
| 75. `test_two_and_three_cycles_rooted_negative_control_then_reclaimed` | 近：2/3循环GC有根负对照 | compiled暂停/根；native heap显式GC |
| 76. `test_self_callback_and_shared_closure_capture_hold_version` | 近：old self callback共享捕获保留version | compiled闭包旧代码 |
| 77. `test_partial_context_roots_release_and_local_resource_cleanup` | 近：resource finalizer exactly once/v0；新显式C handle | 作用域根/释放/GC/关闭幂等 |
| 78. `test_mutation_detached_foreign_refs_fail_before_sweep` | 近：foreign Ref拒绝不破坏heap/root | C capability forged/foreign/stale handle负对照 |
| 79. `test_repeated_cycles_do_not_accumulate_logical_objects` | 近：20000/20000循环GC | 保留重复cycles与真实live0 |
| 80. `test_exact_local_override_unbind_shared_original_and_restore` | 近：VersionStore null解绑恢复原base | 持久overlays及跨重启 |
| 81. `test_created_binding_unbind_removes_local_not_other_keys` | 部：VersionStore新版本set/unbind部分测试 | 新本地创建/解绑不影响其他键 |
| 82. `test_fresh_revision_cas_incompatible_approval_rollback_and_reclamation` | 近：CAS错误/签名不兼容/rollback/reclaim部分 | 持久接入、import identity不可暗改 |
| 83. `test_transport_hash_binds_unbind_semantics_not_only_current_result` | 缺：v0无完整transport hash包含overlay semantics证据 | 持久内容哈希bind null/本地覆盖区别 |
| 84. `test_validator_cannot_mutate_or_publish_rejected_graph` | 部：lower先验证再publish；无自定义validator可变接口 | 拒绝候选不发布、版本不可变 |
| 85. `test_two_threads_cas_one_wins` | 部：mutex CAS理论与stale test；实际双线程CAS未同旧向量 | 两个线程同expected仅一成功 |

### test_legacy_payments.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 86. `test_legacy_core_temporal_and_financial_oracle` | 缺：旧支付graph仅native lower | 完整时间+独立余额oracle |
| 87. `test_legacy_stuck_resource_quarantine_and_isolated_confirmed_release` | 缺：无本地真实卡死隔离provider | quarantine、终止确认 |
| 88. `test_legacy_multi_root_isolation` | 缺：无真实持久多root支付 | operation/receipt及余额隔离 |
| 89. `test_legacy_config_mutations_and_independent_negative_dedup` | 缺：无实际JSON支付变异/负dedup | 旧oracle及负对照逐一复刻 |

### test_legacy_tooling.py

| # / 冻结测试 | v0原生证据/状态 | v1具体验收或缺口 |
|---|---|---|
| 90. `test_cli_real_check_map_bind_run_and_overlay_restore` | 部：native CLI check/run + C++ VersionStore bind；无同map/bind公共链 | 统一CLI或明确UI缺项，实际overlay恢复 |
| 91. `test_real_stdlib_generics_dynamic_collections` | 近：native stdlib同原图差分、generic cell tests | 保留全0/1/100、Box跨类型 |
| 92. `test_closures_recursion_cancellation_and_explicit_gc` | 近：legacy closure、10001显式帧、self GC | compiled深度上限/任务取消清楚 |
| 93. `test_scan_early_exit_errors_cancel_and_graph_change` | 部：native scan四真实旧输入；未完整图热改/取消 | scan故障/取消/绑定变异及value |
| 94. `test_recursive_json_key_shuffle_200_combined_graph` | 部：200前端键序；旧combined全case runtime permutation未原样 | 实际combined每次Demo+Scan值，含compiled |
| 95. `test_invalid_connections_rejected_by_new_checker` | 近：test_frontend缺/重/错线、作用域、Atomic等负例 | 完整旧14个变异与新FFI/pack负例 |

合计：95项逐一映射；v0近似证据 42，部分 29，缺失 24。这些是基线证据分类，绝非v1完整通过计数。

### 本组 v1 已实测（不是整体验收替代）

实际统一原生 CLI `build/bind` 的 `tests/test_v1_semantics.py` 7/7，
旧 `tests/test_frontend.py` 14/14。包准确版本、module移动、同名不猜、
私有/缺包/重复、根依赖闭包、closure中真正的跨包target与普通const中伪target
区分均通过；链接后真实运行逆序diff=5、跨包closure=9。ForeignCall密集边
逆序[1,0]，helper和main均派生Foreign effect64；故意source path/symbol/pure、
未知ABI、同provider签名冲突、传递atomic、资源角色错/伪造均被拒绝。
同图无授权调用 E_FFI_DENIED，显式允许builtin-c 后 actual native i64_add=9，
版本改成未授予的2仍E_FFI_DENIED。冻结Python未改。

实际 C++ Scheduler/VM 公共入口 `tests/test_v1_capability_expiry.cpp`
另验证 late 事件虽能让expired祖先进入新helper，却不能发起外部C能力：
有效正例实际counter资源分配1且释放；expired祖先E_EXPIRED、无授权
E_FFI_DENIED，实际C分配均0。此测试与旧test_expired_ancestor...的意义
一一对应（新语法显式import而非旧任意host注册）。

现有本机能力机器码复用：原生宿主构建将C provider编译为
`build/c_provider.o`，可信构建嵌入其 SHA-256；异步AOT链接该已编译对象，
不根据源的C/C++调用表面重新编译C实现。后端独立测试固定该哈希、篡改/缺失
负对照，比较实际 .o/宿主/ELF 中无重定位局部adapter指令字节。是否最终通过
以该组和根的冻结日志为准。此真实受控对象复用不同于任意DSO、Rust crate或
C++ ABI自动兼容；后者仍不是本轮完成事项。
